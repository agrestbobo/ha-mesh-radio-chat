"""Połączenie z integracją MeshCom (netscout2001/meshcom-ha): jej zdarzenia i jej akcja wysyłania.

MeshCom to sieć krótkofalarska. Wiadomości są jawne, także prywatne, i wychodzą pod znakiem węzła.
Dlatego czat nadaje wyłącznie akcją tamtej integracji: to ona pilnuje wyłącznika, uprawnień i limitu.
Jej wnętrze (entry.runtime_data) służy tylko do odczytu i jest osłonięte, bo nikt nie obiecał jego stałości.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Mapping
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError, Unauthorized

from . import odleglosc
from .podstawa import NetworkError, RadioNode
from .sieci import MESHCOM

_LOGGER = logging.getLogger(__name__)
ALL = "*"  # wiadomość do wszystkich
_ECHO = 20  # sekund, w których węzeł powinien pokazać, że przyjął wiadomość
_PACE = 5  # sekund między próbami, gdy integracja każe poczekać
_WAIT = 45  # tyle najdłużej czekamy na jej limit: jedna wiadomość na 30 sekund
_HEARD = 180  # sekund na powtórzenie wiadomości przez kogokolwiek
_ACK = 900  # sekund na potwierdzenie wiadomości prywatnej


class Meshcom(RadioNode):
    """Jeden węzeł MeshCom."""

    net = MESHCOM
    retries = False  # ponawia sam węzeł

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Przygotuj pamięć podręczną."""
        super().__init__(hass, entry_id)
        self._handlers: dict[str, Callable[[dict[str, Any]], None]] = {}
        self._mine: list[tuple[str, str, asyncio.Future[str]]] = []  # oddane węzłowi, jeszcze bez jego numeru
        self._ends: dict[str, asyncio.TimerHandle] = {}
        self._kinds: dict[str, str] = {}
        self._chat: Any = None
        self._unlink: CALLBACK_TYPE | None = None
        self._was: bool | None = None

    def manager(self) -> Any:
        """Stan i ustawienia. Wczytane tutaj, bo tamten moduł potrzebuje tego."""
        from .cm_wezel import Com

        return Com(self)

    # ---- kim jest i czy działa ----

    @property
    def _entry(self) -> Any:
        return self._hass.config_entries.async_get_entry(self.entry_id)

    @property
    def runtime(self) -> Any:
        """Wnętrze integracji albo None, gdy nie jest wczytana."""
        entry = self._entry
        return getattr(entry, "runtime_data", None) if entry and entry.state is ConfigEntryState.LOADED else None

    @property
    def _inner(self) -> Any:
        return getattr(self.runtime, "node", None)

    @property
    def callsign(self) -> str:
        """Znak węzła. Zapisany we wpisie, więc znany także przed połączeniem."""
        return str(((self._entry.data if self._entry else None) or {}).get("callsign") or "")

    @property
    def key(self) -> str:
        """Znak małymi literami."""
        return self.callsign.lower()

    @property
    def tag(self) -> str:
        """Cały znak, bo jest krótki, a początek bywa wspólny dla kilku węzłów."""
        return self.key or self.entry_id[-6:].lower()

    @property
    def node_name(self) -> str:
        """Znak węzła."""
        entry = self._entry
        return self.callsign or str(entry.title if entry else "")

    @property
    def online(self) -> bool:
        """Czy węzeł daje znak życia: pakietem, stroną albo połączeniem KISS."""
        runtime, node = self.runtime, self._inner
        if node is None:
            return False
        if (kiss := getattr(runtime, "kiss", None)) is not None:
            return bool(getattr(kiss, "connected", False))
        web = getattr(runtime, "web", None)
        if getattr(node, "active", False) or (getattr(web, "data", None) and getattr(web, "last_update_success", False)):
            return True
        # Po starcie Home Assistanta węzeł bez strony odzywa się dopiero przy następnej pozycji, zwykle do 30 minut
        return getattr(node, "last_packet", None) is None

    def contact(self, key: str) -> dict[str, Any] | None:
        """Tylko cały znak: SQ3I-1 to ktoś inny niż SQ3I-12."""
        return self.contacts.get(key.lower())

    # ---- zdarzenia ----

    @callback
    def async_listen(self, handlers: dict[str, Callable[[dict[str, Any]], None]]) -> None:
        """Podłącz obsługę zdarzeń tego węzła."""
        self._handlers = handlers
        for name, handler in {"message": self._on_message, "delivery_update": self._on_delivery}.items():

            @callback
            def forward(event: Event, handler: Callable = handler) -> None:
                if event.data.get("entry_id") == self.entry_id:
                    handler(event.data)

            self._unsubs.append(self._hass.bus.async_listen(f"meshcom_{name}", forward))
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
        for timer in self._ends.values():
            timer.cancel()
        self._ends.clear()

    @callback
    def _attach(self) -> None:
        """Po przeładowaniu integracja ma nową historię, a tylko tam widać powtórzenia własnych wiadomości."""
        chat = getattr(self.runtime, "chat", None)
        if chat is not self._chat:
            if self._unlink:
                self._unlink()
            self._chat = chat
            listen = getattr(chat, "async_subscribe", None)
            self._unlink = listen(self._on_history) if listen else None
        if (now := self.online) is not self._was:
            self._was = now
            self._emit("connected" if now else "disconnected", {})

    @callback
    def _emit(self, name: str, data: dict[str, Any]) -> None:
        if handler := self._handlers.get(name):
            handler(data)

    @callback
    def _on_message(self, data: Mapping[str, Any]) -> None:
        where, kind, text = str(data.get("destination")), data.get("destination_kind"), str(data.get("text") or "")
        if kind not in ("broadcast", "group", "direct"):
            return
        if data.get("is_own"):
            self._on_own(where, kind, text, str(data.get("msg_id") or ""))
            return
        sender = str(data.get("sender") or "")
        # Prywatne między innymi stacjami też słychać, ale to nie nasza rozmowa
        if not data.get("to_me") or not sender:
            return
        message: dict[str, Any] = {
            "message": text,
            "pubkey_prefix": sender.lower(),
            "sender_name": sender,
            "internet": bool(data.get("via_server")),
            "hop_count": len(data.get("path") or []),
        }
        if data.get("rssi") is not None and not message["internet"]:
            message |= {"snr": data.get("snr"), "rssi": data["rssi"]}
        if kind == "direct":
            self._emit("message", {**message, "message_type": "direct"})
        elif where in self.channels:
            self._emit("message", {**message, "message_type": "channel", "channel": where})

    @callback
    def _on_own(self, where: str, kind: str, text: str, number: str) -> None:
        """Węzeł przyjął wiadomość: naszą, z jego strony albo z automatyzacji."""
        ident = self._ident(number)
        self._kinds[ident] = "direct" if kind == "direct" else "channel"
        while len(self._kinds) > 200:
            self._kinds.pop(next(iter(self._kinds)))
        self._expect(ident)
        waiting = next((row for row in self._mine if row[:2] == (where, text) and not row[2].done()), None)
        if waiting:
            waiting[2].set_result(ident)
            return
        sent: dict[str, Any] = {"send_id": ident, "message": text}
        if kind == "direct":
            sent |= {"message_type": "direct", "contact_public_key": where.lower(), "receiver": where}
        elif where in self.channels:
            sent |= {"message_type": "channel", "channel_idx": self.channels[where]}
        else:
            return
        self._emit("message_sent", sent)

    @callback
    def _expect(self, ident: str) -> None:
        """Cisza też jest odpowiedzią. Późniejsze potwierdzenie i tak poprawi stan."""
        direct = self._kinds[ident] == "direct"
        answer = {"ack_received": False} if direct else {"heard": False}

        @callback
        def end() -> None:
            self._ends.pop(ident, None)
            self._emit("delivery_update", {"send_id": ident, "message_type": self._kinds.get(ident, ""), **answer})

        self._ends[ident] = self._hass.loop.call_later(_ACK if direct else _HEARD, end)

    @callback
    def _tell(self, ident: str, **answer: Any) -> None:
        if timer := self._ends.pop(ident, None):
            timer.cancel()
        self._emit("delivery_update", {"send_id": ident, "message_type": self._kinds[ident], **answer})

    @callback
    def _on_delivery(self, data: Mapping[str, Any]) -> None:
        ident, status = self._ident(str(data.get("msg_id") or "")), data.get("status")
        if ident not in self._kinds:
            return
        if self._kinds[ident] == "channel":
            if status in ("heard_by_node", "gateway", "delivered"):
                self._tell(ident, heard=True)
        elif status == "delivered":
            self._tell(ident, ack_received=True)
        elif status in ("failed", "rejected"):
            self._tell(ident, ack_received=False, why=f"CM_{status.upper()}")

    @callback
    def _on_history(self, kind: str, data: Mapping[str, Any]) -> None:
        """Własna wiadomość usłyszana z powrotem, czyli ktoś ją powtórzył."""
        ident = self._ident(str(data.get("id") or ""))
        if kind == "echo" and self._kinds.get(ident) == "channel":
            self._tell(ident, heard=True)

    # ---- grupy i stacje ----

    async def async_refresh(self, force: bool = False) -> bool:
        """Wczytaj grupy i stacje. Wszystko jest już w Home Assistancie."""
        self._attach()
        if (node := self._inner) is None:
            return False
        options = (self._entry.options if self._entry else None) or {}
        groups = [*getattr(node, "node_groups", []), *(options.get("groups") or [])]
        before = self.channels
        self.channels = {ALL: 0} | {str(group): int(group) for group in groups if str(group).isdigit() and int(group)}
        self.contacts = {
            name.lower(): _contact(name, info) for name, info in dict(getattr(node, "stations", {})).items()
        }
        return before != self.channels

    async def async_probe(self) -> None:
        """Integracja nie ogłasza, że węzeł zamilkł, więc sprawdzamy sami."""
        self._attach()

    def people(self) -> list[dict[str, Any]]:
        """Stacje, do których można napisać."""
        return sorted(
            (
                {"key": key, "name": item["adv_name"], "added": True, "heard": item["lastmod"]}
                for key, item in self.contacts.items()
                if key != self.key
            ),
            key=lambda item: item["name"],
        )

    @property
    def place(self) -> odleglosc.Place | None:
        """Własne położenie z ostatniej pozycji węzła."""
        spot = getattr(self._inner, "position", None)
        lat, lon = getattr(spot, "latitude", None), getattr(spot, "longitude", None)
        return odleglosc.place({"adv_lat": lat, "adv_lon": lon}) if lat is not None and lon is not None else None

    # ---- wysyłka ----

    @staticmethod
    def _ident(number: str) -> str:
        return f"cm{number}"

    async def async_send_channel(
        self, name: str, text: str, region: str | None, context: Context, reply: int | None = None
    ) -> None:
        """Nadaj do wszystkich albo do grupy."""
        index = self.channels[name]
        ident = await self._send(name, text, context)
        self._emit("message_sent", {"message_type": "channel", "channel_idx": index, "message": text, "send_id": ident})

    async def async_send_direct(
        self, key: str, text: str, stamp: int, attempt: int = 0, reply: int | None = None
    ) -> dict[str, Any]:
        """Wyślij do jednej stacji. Potwierdza odbiorca."""
        return {"send_id": await self._send(key.upper(), text, None), "number": None}

    async def _send(self, where: str, text: str, context: Context | None) -> str:
        if self.runtime is None:
            raise NetworkError("node_down", self.node_name)
        taken: asyncio.Future[str] = self._hass.loop.create_future()
        row = (where, text, taken)
        self._mine.append(row)
        try:
            await self._hand_over(where, text, context)
            async with asyncio.timeout(_ECHO):
                return await taken
        except TimeoutError as err:
            raise NetworkError("cm_unsure") from err
        finally:
            self._mine.remove(row)

    async def _hand_over(self, where: str, text: str, context: Context | None) -> None:
        """Oddaj wiadomość integracji. Gdy każe poczekać, czekamy, bo to jej limit dla całej instalacji."""
        data = {"config_entry_id": self.entry_id, "destination": where, "message": text}
        until = self._hass.loop.time() + _WAIT
        while True:
            try:
                await self._hass.services.async_call("meshcom", "send_message", data, blocking=True, context=context)
                return
            except Unauthorized as err:
                raise NetworkError("cm_account") from err
            except ServiceValidationError as err:
                code = getattr(err, "translation_key", "") or ""
                if code == "rate_limited" and self._hass.loop.time() + _PACE < until:
                    await asyncio.sleep(_PACE)
                    continue
                known = {"rate_limited": "cm_rate", "sending_disabled": "cm_off", "invalid_message": "cm_text"}
                raise NetworkError(known.get(code, "failed"), str(err)) from err
            except HomeAssistantError as err:
                raise NetworkError("failed", str(err)) from err


def _contact(name: str, info: Any) -> dict[str, Any]:
    """Stacja zapisana tak jak kontakt MeshCore, bo tego szuka reszta czatu."""
    heard = getattr(info, "last_heard", None)
    contact = {
        "public_key": name.lower(),
        "adv_name": name,
        "type": 1,
        "added_to_node": True,
        "lastmod": int(heard.timestamp()) if heard else None,
    }
    lat, lon = getattr(info, "latitude", None), getattr(info, "longitude", None)
    return contact | ({"adv_lat": lat, "adv_lon": lon} if lat is not None and lon is not None else {})
