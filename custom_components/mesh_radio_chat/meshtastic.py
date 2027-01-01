"""Połączenie z oficjalną integracją Meshtastic: jej zdarzenia i jej klient radia.

Zdarzenia są opisane dla automatyzacji. Klient (entry.runtime_data.client) nie ma obietnicy stałości,
więc każde wywołanie jest osłonięte, a brak potrzebnej funkcji daje jasny komunikat.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable, Mapping
import inspect
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback

from . import odleglosc
from .podstawa import NetworkError, RadioNode
from .sieci import MESHTASTIC

_LOGGER = logging.getLogger(__name__)
_API = "meshtastic_api_"
_NEEDED = (
    "async_get_channels",
    "async_get_channel_ids",
    "async_get_all_nodes",
    "get_own_node",
    "new_packet_id",
    "send_text",
    "send_text_with_ack",
)
_READY = 5  # sekund na odpowiedź z pamięci integracji, gdy radio właśnie się łączy
_HANDOVER = 45  # sekund, w których radio musi przyjąć wiadomość. Integracja sama czeka 30
_MODEMS = {  # SF, od niego zależy najsłabszy możliwy odbiór
    "VERY_LONG_SLOW": 12,
    "LONG_SLOW": 12,
    "LONG_MODERATE": 11,
    "LONG_FAST": 11,
    "LONG_TURBO": 11,
    "MEDIUM_SLOW": 10,
    "MEDIUM_FAST": 9,
    "SHORT_SLOW": 8,
    "SHORT_FAST": 7,
    "SHORT_TURBO": 7,
}
_DEFAULT_KEY = bytes.fromhex("d4f1bb3a20290759f0bcffabcf4e6901")
_REPEATED = "another node repeated it"  # tak integracja mówi, że doszło tylko do sąsiada


def key_of(num: Any) -> str:
    """Numer węzła w zapisie, którego używa aplikacja, bez wykrzyknika."""
    return f"{num:08x}" if isinstance(num, int) else ""


def is_closed(key: bytes) -> bool:
    """Czy kanał ma własny klucz. Pusty, jednobajtowy i fabryczny zna każdy."""
    return len(key) > 1 and key[:-1] != _DEFAULT_KEY[:-1]


def channels_of(rows: list[Mapping[str, Any]], names: Mapping[int, str]) -> tuple[dict[str, int], set[str]]:
    """Włączone kanały po nazwie i te z własnym kluczem. Kanał bez nazwy nazywa się jak ustawienie radia."""
    found: dict[str, int] = {}
    closed: set[str] = set()
    rows = [row for row in rows if row.get("role") in ("PRIMARY", "SECONDARY")]
    keys = {row["index"]: base64.b64decode((row.get("settings") or {}).get("psk") or "") for row in rows}
    main = next((keys[row["index"]] for row in rows if row["role"] == "PRIMARY"), b"")
    for row in sorted(rows, key=lambda row: row["index"]):
        index = row["index"]
        name = str((row.get("settings") or {}).get("name") or names.get(index) or index).strip()
        if name in found:
            name = f"{name} ({index})"
        found[name] = index
        # Kanał dodatkowy bez klucza używa klucza głównego
        if is_closed(keys[index] or main):
            closed.add(name)
    return found, closed


def contact_of(info: Mapping[str, Any]) -> dict[str, Any]:
    """Węzeł z bazy radia zapisany tak jak kontakt MeshCore, bo tego szuka reszta czatu."""
    user, spot = info.get("user") or {}, info.get("position") or {}
    key = key_of(info.get("num"))
    contact = {
        "public_key": key,
        "adv_name": str(user.get("longName") or user.get("shortName") or f"!{key}"),
        "short": str(user.get("shortName") or ""),
        "type": 1,
        "added_to_node": True,
        "lastmod": info.get("lastHeard") or None,
        "closed": bool(user.get("isUnmessagable")),
    }
    if spot.get("latitudeI") and spot.get("longitudeI"):
        contact |= {"adv_lat": spot["latitudeI"] / 1e7, "adv_lon": spot["longitudeI"] / 1e7}
    return contact


def failure(err: BaseException) -> str:
    """Kod niepowodzenia: nazwa błędu z radia, „RELAYED” albo „TIMEOUT”."""
    text = str((getattr(err, "translation_placeholders", None) or {}).get("error") or err)
    if _REPEATED in text:
        return "RELAYED"
    word = text.partition("Routing error: ")[2].split(" ")[0]
    return word if word.replace("_", "").isalnum() else "TIMEOUT"


class _Refused(Exception):
    """Wysłana, ale bez potwierdzenia od tego, od kogo trzeba."""


class Meshtastic(RadioNode):
    """Jeden węzeł Meshtastic."""

    net = MESHTASTIC
    retries = False

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Przygotuj pamięć podręczną."""
        super().__init__(hass, entry_id)
        self.closed: set[str] = set()
        self._handlers: dict[str, Callable[[dict[str, Any]], None]] = {}
        self._client: Any = None
        self._unlink: CALLBACK_TYPE | None = None
        self._mine: dict[int, asyncio.Future[None]] = {}  # wiadomości czatu, na które radio jeszcze nie odpowiedziało
        self._tasks: set[asyncio.Task[None]] = set()
        self._told = False

    def manager(self) -> Any:
        """Stan, kanały i ustawienia. Wczytane tutaj, bo tamten moduł potrzebuje tego."""
        from .mt_wezel import Mesh

        return Mesh(self)

    # ---- kim jest i czy działa ----

    @property
    def _entry(self) -> Any:
        return self._hass.config_entries.async_get_entry(self.entry_id)

    @property
    def client(self) -> Any:
        """Klient radia albo None, gdy integracja nie jest wczytana."""
        entry = self._entry
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return None
        client = getattr(getattr(entry, "runtime_data", None), "client", None)
        missing = [name for name in _NEEDED if not hasattr(client, name)]
        if missing and not self._told:
            self._told = True
            _LOGGER.error("Integracja Meshtastic zmieniła się i czat jej nie obsłuży. Brakuje: %s", ", ".join(missing))
        return None if missing else client

    @property
    def key(self) -> str:
        """Numer węzła. Zapisany we wpisie integracji, więc znany także przed połączeniem."""
        number = str(getattr(self._entry, "unique_id", None) or "")
        return key_of(int(number)) if number.isdigit() else ""

    @property
    def tag(self) -> str:
        """Cały numer, bo jest krótki."""
        return self.key or self.entry_id[-6:].lower()

    @property
    def _me(self) -> Mapping[str, Any]:
        return (client.get_own_node() if (client := self.client) else None) or {}

    @property
    def node_name(self) -> str:
        """Długa nazwa węzła."""
        name = (self._me.get("user") or {}).get("longName") or (self.contact(self.key) or {}).get("adv_name")
        entry = self._entry
        return str(name or (entry.title if entry else ""))

    @property
    def online(self) -> bool:
        """Czy radio jest połączone."""
        client = self.client
        return client is not None and str(getattr(client, "connection_state", "connected")) == "connected"

    # ---- zdarzenia ----

    @callback
    def async_listen(self, handlers: dict[str, Callable[[dict[str, Any]], None]]) -> None:
        """Podłącz obsługę zdarzeń tego węzła."""
        self._handlers = handlers
        events = {
            "text_message": self._on_text,
            "text_message_out": self._on_out,
            "node_updated": self._on_node,
        }
        for name, handler in events.items():

            @callback
            def forward(event: Event, handler: Callable = handler) -> None:
                if event.data.get("config_entry_id") == self.entry_id:
                    handler(event.data)

            self._unsubs.append(self._hass.bus.async_listen(f"{_API}{name}", forward))
        entry = self._entry
        if entry is not None and hasattr(entry, "async_on_state_change"):
            self._unsubs.append(entry.async_on_state_change(self._attach))
        self._attach()

    @callback
    def async_close(self) -> None:
        """Odłącz zdarzenia i nie czekaj na potwierdzenia."""
        super().async_close()
        if self._unlink:
            self._unlink()
            self._unlink = None
        for task in list(self._tasks):
            task.cancel()

    @callback
    def _attach(self) -> None:
        """Po przeładowaniu integracja ma nowego klienta, więc trzeba słuchać od nowa."""
        client = self.client
        if client is self._client:
            return
        if self._unlink:
            self._unlink()
            self._unlink = None
        before, self._client = self._client, client
        if client is not None and hasattr(client, "add_connection_state_listener"):
            self._unlink = client.add_connection_state_listener(
                lambda state: self._emit("connected" if str(state) == "connected" else "disconnected", {})
            )
        if before is not None or client is not None:
            self._emit("connected" if self.online else "disconnected", {})

    @callback
    def _emit(self, name: str, data: dict[str, Any]) -> None:
        if handler := self._handlers.get(name):
            handler(data)

    def _channel(self, index: Any) -> str | None:
        return next((name for name, number in self.channels.items() if number == index), None)

    @callback
    def _on_text(self, event: Mapping[str, Any], again: bool = False) -> None:
        data = event.get("data") or {}
        where, sender = data.get("to") or {}, data.get("from")
        # Prywatną do kogoś innego radio też potrafi podać, a to nie nasza rozmowa
        if sender is None or (where.get("channel") is None and key_of(where.get("node")) != self.key):
            return
        if where.get("channel") is not None and self._channel(where["channel"]) is None and not again:
            # Kanał dodany przed chwilą w aplikacji: najpierw wczytaj listę
            async def later() -> None:
                await self._read_channels()
                self._on_text(event, True)

            self._run(later(), "kanały")
            return
        key = key_of(sender)
        name = data.get("from_long_name") or data.get("from_short_name") or (self.contact(key) or {}).get("adv_name")
        message: dict[str, Any] = {
            "message": str(data.get("message") or ""),
            "pubkey_prefix": key,
            "sender_name": str(name or f"!{key}"),
            "number": event.get("message_id"),
            "reply": data.get("reply_id"),
            "reaction": bool(data.get("is_reaction")),
            "internet": bool(data.get("via_mqtt")),
            "stored": bool(data.get("store_forward")),
            "hop_count": data.get("hops_away"),
        }
        # Z internetu i z magazynu nie ma pomiaru, a zero wyglądałoby jak prawdziwy wynik
        if data.get("rx_rssi") and not message["internet"] and not message["stored"]:
            message |= {"snr": data.get("rx_snr"), "rssi": data["rx_rssi"]}
        if where.get("channel") is None:
            self._emit("message", {**message, "message_type": "direct"})
        elif name := self._channel(where["channel"]):
            self._emit("message", {**message, "message_type": "channel", "channel": name})

    @callback
    def _on_out(self, event: Mapping[str, Any]) -> None:
        """Radio przyjęło wiadomość: naszą albo z automatyzacji."""
        number, data = event.get("message_id"), event.get("data") or {}
        if (waiting := self._mine.get(number)) is not None:  # type: ignore[arg-type]
            if not waiting.done():
                waiting.set_result(None)
            return
        # Cudza reakcja to nie wiadomość
        if data.get("is_reaction"):
            return
        where = data.get("to") or {}
        sent = {"send_id": self._ident(number), "message": str(data.get("message") or "")}
        if where.get("channel") is not None:
            sent |= {"message_type": "channel", "channel_idx": where["channel"]}
        else:
            key = key_of(where.get("node"))
            name = (self.contact(key) or {}).get("adv_name") or ""
            sent |= {"message_type": "direct", "contact_public_key": key, "receiver": name}
        self._emit("message_sent", sent)
        # O potwierdzeniu wie tylko ten, kto wysłał
        self._emit("delivery_update", {"send_id": sent["send_id"], "unknown": True})

    @callback
    def _on_node(self, event: Mapping[str, Any]) -> None:
        number, info = event.get("node"), event.get("data") or {}
        if isinstance(number, int) and info.get("user"):
            self.contacts[key_of(number)] = contact_of({**info, "num": number})

    # ---- kanały i osoby ----

    async def async_slots(self) -> tuple[list[Mapping[str, Any]], dict[int, str]] | None:
        """Kanały i ich nazwy z pamięci integracji, bez pytania radia. None, gdy radio nie jest gotowe."""
        client = self.client
        if client is None or not self.online:
            return None
        try:
            async with asyncio.timeout(_READY):
                return await client.async_get_channels(), await client.async_get_channel_ids()
        except Exception as err:  # noqa: BLE001 - w trakcie łączenia zostają poprzednie kanały
            _LOGGER.debug("Kanały: %s", err)
            return None

    async def _read_channels(self) -> bool:
        if (answer := await self.async_slots()) is None:
            return False
        before = (self.channels, self.closed)
        self.channels, self.closed = channels_of(*answer)
        return before != (self.channels, self.closed)

    async def async_nodes(self) -> Mapping[int, Mapping[str, Any]]:
        """Węzły, które zna radio. Nowsza integracja daje podgląd bez kopiowania całej listy."""
        client = self.client
        if client is None or not self.online:
            return {}
        if hasattr(client, "get_nodes_view"):
            return client.get_nodes_view()
        try:
            async with asyncio.timeout(_READY):
                return await client.async_get_all_nodes()
        except Exception as err:  # noqa: BLE001
            _LOGGER.debug("Węzły: %s", err)
            return {}

    async def async_refresh(self, force: bool = False) -> bool:
        """Wczytaj kanały i osoby. Wszystko jest już w Home Assistancie, więc za każdym razem."""
        self._attach()
        if (client := self.client) is None:
            return False
        if nodes := await self.async_nodes():
            self.contacts = {key_of(number): contact_of(info) for number, info in nodes.items()}
        await self._read_radio(client)
        return await self._read_channels()

    async def _read_radio(self, client: Any) -> None:
        if not self.online or not hasattr(client, "async_get_node_local_config"):
            return
        try:
            lora = (await client.async_get_node_local_config()).get("lora") or {}
        except Exception as err:  # noqa: BLE001 - brak ustawień nie może zatrzymać czatu
            _LOGGER.debug("Ustawienia radia: %s", err)
            return
        # Starsze radio podaje pominięte pole zamiast wartości domyślnej
        own = lora.get("spreadFactor") or None
        self.spreading = _MODEMS.get(lora.get("modemPreset", "LONG_FAST")) if lora.get("usePreset", True) else own

    async def async_probe(self) -> None:
        """Zajrzyj, czy integracja nie ma nowego klienta."""
        self._attach()

    def people(self) -> list[dict[str, Any]]:
        """Węzły, do których można napisać. W Meshtastic nikogo nie trzeba dodawać."""
        return sorted(
            (
                {"key": key, "name": item["adv_name"], "added": True, "heard": item["lastmod"]}
                for key, item in self.contacts.items()
                if key != self.key and not item["closed"]
            ),
            key=lambda item: item["name"].lower(),
        )

    @property
    def place(self) -> odleglosc.Place | None:
        """Własne położenie, o ile radio je zna."""
        return odleglosc.place(contact_of(me)) if (me := self._me) else None

    # ---- wysyłka ----

    @staticmethod
    def _ident(number: Any) -> str:
        return f"mt{key_of(number)}"

    async def async_send_channel(
        self, name: str, text: str, region: str | None, context: Context, reply: int | None = None
    ) -> None:
        """Nadaj na kanał. Zakres regionu jest tylko w MeshCore."""
        index = self.channels[name]
        number = await self._send(text, "channel", reply, channel_index=index, accept_repeat=True)
        sent = {"message_type": "channel", "channel_idx": index, "message": text, "number": number}
        self._emit("message_sent", {**sent, "send_id": self._ident(number)})

    async def async_send_direct(
        self, key: str, text: str, stamp: int, attempt: int = 0, reply: int | None = None
    ) -> dict[str, Any]:
        """Wyślij prywatnie. Radio samo ponawia, a potwierdza odbiorca."""
        number = await self._send(text, "direct", reply, destination_id=int(key, 16))
        return {"send_id": self._ident(number), "number": number}

    async def _send(self, text: str, kind: str, reply: int | None, **where: Any) -> int:
        """Oddaj wiadomość radiu. Na potwierdzenie czeka już zadanie w tle."""
        if (client := self.client) is None:
            raise NetworkError("node_down", self.node_name)
        number = client.new_packet_id()
        taken = self._mine[number] = self._hass.loop.create_future()
        if "accept_repeat" in inspect.signature(client.send_text).parameters:
            job = client.send_text(text, want_ack=True, packet_id=number, reply_id=reply, **where)
        else:
            job = self._send_older(client, text, number, reply, taken, where)
        task = self._run(self._confirm(job, number, kind, taken), "potwierdzenie")
        try:
            async with asyncio.timeout(_HANDOVER):
                await taken
        except TimeoutError as err:
            task.cancel()
            raise NetworkError("not_taken") from err
        finally:
            self._mine.pop(number, None)
        return number

    def _run(self, job: Any, name: str) -> asyncio.Task[None]:
        task = self._hass.async_create_background_task(job, f"mesh_radio_chat meshtastic {name}")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return task

    async def _send_older(
        self, client: Any, text: str, number: int, reply: int | None, taken: asyncio.Future[None], where: dict[str, Any]
    ) -> bool:
        """Integracja do 0.10 zwraca, kto potwierdził, a nie sprawdza, czy to był odbiorca."""
        where.pop("accept_repeat", None)
        who, error = await client.send_text_with_ack(
            text,
            packet_id=number,
            reply_id=reply,
            on_sent=lambda: None if taken.done() else taken.set_result(None),
            **where,
        )
        if error not in (None, "NONE"):
            raise _Refused(f"Routing error: {error}")
        if error and "destination_id" in where and who != where["destination_id"]:
            raise _Refused(_REPEATED)
        return error == "NONE"

    async def _confirm(self, job: Any, number: int, kind: str, taken: asyncio.Future[None]) -> None:
        got, why = False, ""
        try:
            got = await job
        except Exception as err:  # noqa: BLE001 - klasy błędów należą do cudzej integracji
            why = failure(err)
            if not taken.done():
                taken.set_exception(NetworkError("failed", str(err)))
                return
        if not taken.done():
            # Radio nie przyjęło wiadomości na czas
            taken.set_exception(NetworkError("not_taken"))
            return
        await asyncio.sleep(0.05)  # odpowiedź nie może wyprzedzić wpisu w historii
        answer = {"ack_received": got} if kind == "direct" else {"heard": got}
        self._emit(
            "delivery_update",
            {"send_id": self._ident(number), "message_type": kind, **answer, **({"why": why} if why else {})},
        )
