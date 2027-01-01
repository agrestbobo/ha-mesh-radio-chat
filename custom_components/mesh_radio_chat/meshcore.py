"""Połączenie z integracją MeshCore, wyłącznie przez jej zdarzenia i akcje.

Opis: meshcore-ha, „Companion Integration API”.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import json
import logging
import time
from typing import Any

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

from . import odleglosc
from .const import NETWORK_MESHCORE
from .sieci import MESHCORE

_LOGGER = logging.getLogger(__name__)
_RELAY_TYPES = (2, 3)  # przekaźnik i serwer pokojów
_PERSON = 1
_REFRESH = 600
_NODE_KEYS = (
    "node_status",
    "battery_percentage",
    "noise_floor",
    "last_rssi",
    "last_snr",
    "nb_recv",
    "nb_sent",
)


PUBLIC = "Public"
_QUIET = 60  # sekund bez znaku życia, po których czat pyta węzeł
_MISSES = 2  # tyle pytań bez odpowiedzi i węzeł uchodzi za martwy
_PROBE = 8  # sekund na odpowiedź, to pytanie nie idzie w radio
_PUBLIC_KEY = bytes.fromhex("8b3387e9c5cdea6ac9e5edbaa115cd72")  # wspólny i jawny, taki sam w każdym węźle


class NetworkError(Exception):
    """Nie udało się. code trafia do przeglądarki i tam dostaje tłumaczenie."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Zapamiętaj kod i szczegóły."""
        super().__init__(detail or code)
        self.code = code
        self.detail = detail


class MeshCore:
    """Jeden węzeł MeshCore."""

    net = MESHCORE

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Przygotuj pamięć podręczną."""
        self._hass = hass
        self.entry_id = entry_id
        self.channels: dict[str, int] = {}
        self.contacts: dict[str, dict[str, Any]] = {}
        self.relays: dict[str, str] = {}
        self.seen: dict[str, float] = {}  # kiedy ostatnio słyszany
        self._read_at = 0.0
        self._name = ""
        self.own: dict[str, Any] = {}  # nazwa, moc i radio, dla przypomnienia o kopii
        self.spreading: int | None = None  # SF, od niego zależy najsłabszy możliwy odbiór
        self._place: tuple[float, odleglosc.Place | None] | None = None
        self.silent = False  # nie odpowiada, choć integracja MeshCore widzi go jako połączony
        self._sign = time.monotonic()  # ostatni znak życia
        self._missed = 0
        self.first: dict[str, float] = {}  # od kiedy czat widzi osobę, 0 = była już przy starcie
        self._answers = self._asked = False  # czy umie odpowiedzieć na pytanie kontrolne i czy już je dostał
        self._unsubs: list[CALLBACK_TYPE] = []

    @callback
    def async_listen(self, handlers: dict[str, Callable[[dict[str, Any]], None]]) -> None:
        """Podłącz obsługę zdarzeń tego węzła."""
        for name, handler in handlers.items():

            @callback
            def forward(event: Event, handler: Callable = handler) -> None:
                if event.data.get("entry_id") in (None, self.entry_id):
                    handler(dict(event.data))

            self._unsubs.append(self._hass.bus.async_listen(f"{NETWORK_MESHCORE}_{name}", forward))

    @callback
    def async_close(self) -> None:
        """Odłącz zdarzenia."""
        while self._unsubs:
            self._unsubs.pop()()

    @property
    def key(self) -> str:
        """Klucz publiczny węzła, jeśli jest znany."""
        entry = self._hass.config_entries.async_get_entry(self.entry_id)
        return str(entry.data.get("pubkey") or "").lower() if entry else ""

    @property
    def tag(self) -> str:
        """Krótki, stały znacznik węzła w historii. Z klucza, bo wpis MeshCore można dodać od nowa."""
        return self.key[:6] or self.entry_id[-6:].lower()

    @property
    def node_name(self) -> str:
        """Nazwa węzła w sieci."""
        if self._name:
            return self._name
        entry = self._hass.config_entries.async_get_entry(self.entry_id)
        return str(entry.data.get("name") or "") if entry else ""

    @callback
    def set_name(self, name: str) -> None:
        """Nazwa odczytana z węzła. Ta w integracji MeshCore nie zmienia się po zmianie w węźle."""
        self._name = name

    @callback
    def async_entities(self) -> dict[str, str]:
        """Encje węzła potrzebne na karcie."""
        found: dict[str, str] = {}
        for entity in er.async_entries_for_config_entry(er.async_get(self._hass), self.entry_id):
            for key in _NODE_KEYS:
                if entity.unique_id.startswith(f"{self.entry_id}_{key}"):
                    found.setdefault(key, entity.entity_id)
        return found

    @callback
    def heard(self) -> None:
        """Węzeł przysłał cokolwiek, więc działa."""
        self._sign, self._missed, self.silent = time.monotonic(), 0, False

    @property
    def quiet_for(self) -> float:
        """Ile sekund minęło od ostatniego znaku życia."""
        return time.monotonic() - self._sign

    async def async_probe(self) -> None:
        """Zapytaj węzeł o baterię, gdy dawno nic nie przysłał. Nic nie nadaje.

        Integracja MeshCore potrafi przez wiele minut pokazywać jako połączony węzeł, który stracił zasilanie.
        """
        # Pierwsze pytanie od razu, bo w ruchliwej sieci węzeł nigdy nie milczy przez minutę. Bez tego
        # nie byłoby wiadomo, czy umie odpowiedzieć, i martwy węzeł dalej uchodziłby za działający
        if not self._linked or (self.quiet_for < _QUIET and (self._answers or self._asked)):
            return
        self._asked = True
        answer: dict[str, Any] = {}
        try:
            async with asyncio.timeout(_PROBE):
                answer = await self.async_command("get_bat")
        except TimeoutError:
            pass
        except NetworkError as err:
            if err.code in ("no_node", "traffic_policy"):
                return
        if "level" in answer:
            self._answers = True
            self.heard()
        elif self._answers:
            self._missed += 1
            self.silent = self._missed >= _MISSES

    async def async_ready(self) -> None:
        """Przed wysłaniem: bez tego wiadomość czekałaby pół minuty na martwy węzeł."""
        for _ in range(_MISSES):
            if not self.silent:
                await self.async_probe()
        if self.silent:
            raise NetworkError("node_silent", self.node_name)

    @property
    def online(self) -> bool:
        """Czy węzeł odpowiada."""
        return self._linked and not self.silent

    @property
    def _linked(self) -> bool:
        """Czy integracja MeshCore jest z nim połączona."""
        entry = self._hass.config_entries.async_get_entry(self.entry_id)
        if entry is None or entry.state is not ConfigEntryState.LOADED:
            return False
        state = self._hass.states.get(self.async_entities().get("node_status", ""))
        return state is None or state.state == "online"

    async def _query(self, service: str) -> dict[str, Any]:
        if not self._hass.services.has_service(NETWORK_MESHCORE, service):
            return {}
        try:
            result = await self._hass.services.async_call(
                NETWORK_MESHCORE,
                service,
                {"entry_id": self.entry_id},
                blocking=True,
                return_response=True,
            )
        except Exception as err:  # noqa: BLE001 - brak danych nie może zatrzymać czatu
            _LOGGER.debug("%s: %s", service, err)
            return {}
        return result if isinstance(result, dict) and not result.get("error") else {}

    async def async_refresh(self, force: bool = False) -> bool:
        """Wczytaj kanały i kontakty. Zwraca True, gdy zmieniły się kanały."""
        if not force and time.monotonic() - self._read_at < _REFRESH and self.channels:
            return False
        self._read_at = time.monotonic()
        before = self.channels
        channels = {
            str(item["channel_name"]).strip(): int(item["channel_idx"])
            for item in (await self._query("get_channels")).get("channels", [])
            if item.get("channel_name") and item.get("channel_idx") is not None
        }
        # Pusta lista to zwykle węzeł w trakcie łączenia, więc zostaje poprzednia
        self.channels = channels or self.channels
        contacts = {
            str(item["public_key"]).lower(): item
            for item in (await self._query("get_contacts")).get("contacts", [])
            if item.get("public_key")
        }
        if contacts:
            self.contacts = contacts
            people = [key for key, item in contacts.items() if item.get("type") == _PERSON]
            fresh = time.time() if self.first else 0
            self.first |= {key: fresh for key in people if key not in self.first}
            self.relays = {
                key: str(item.get("adv_name") or key[:6])
                for key, item in contacts.items()
                if item.get("type") in _RELAY_TYPES
            }
            self.seen = {
                key: float(moment)
                for key in self.relays
                if isinstance(moment := contacts[key].get("lastmod") or contacts[key].get("last_advert"), int | float)
            }
        return self.channels != before

    def contact(self, key: str) -> dict[str, Any] | None:
        """Kontakt po początku klucza."""
        key = key.lower()
        return next((item for full, item in self.contacts.items() if key and full.startswith(key)), None)

    def people(self) -> list[dict[str, Any]]:
        """Osoby, do których można napisać, i te do dodania."""
        return sorted(
            (
                {
                    "key": key[:12],
                    "name": str(item.get("adv_name") or key[:12]),
                    "added": bool(item.get("added_to_node")),
                    "heard": item.get("lastmod") or item.get("last_advert") or None,
                }
                for key, item in self.contacts.items()
                if item.get("type") == _PERSON
            ),
            key=lambda item: (not item["added"], item["name"].lower()),
        )

    async def async_send_channel(self, name: str, text: str, region: str | None, context: Context) -> None:
        """Nadaj na kanał."""
        data: dict[str, Any] = {"channel_idx": self.channels[name], "message": text}
        if region:
            data["scope"] = region
        await self._send("send_channel_message", data, context)

    async def async_send_direct(self, key: str, text: str, stamp: int, attempt: int = 0) -> dict[str, Any]:
        """Jedna próba wysłania wiadomości prywatnej. Zwraca kod, którym odbiorca ją potwierdzi."""
        # Numer próby zmienia pakiet, inaczej przekaźniki pominęłyby go jako już słyszany
        more = f", {attempt}" if attempt else ""
        return await self.async_command(f'send_msg("{key}", {json.dumps(text, ensure_ascii=False)}, {stamp}{more})')

    async def async_forget_route(self, key: str) -> None:
        """Skasuj zapisaną trasę. Węzeł wyśle wtedy wszystkimi drogami i zapamięta nową."""
        await self.async_command(f"reset_path {key}")
        # Integracja MeshCore pokazuje starą trasę, dopóki nie wczyta kontaktów z węzła
        if (item := self.contact(key)) is not None:
            item |= {"out_path_len": -1, "out_path": "", "out_path_hash_mode": -1}

    async def async_use_route(self, key: str, codes: list[str]) -> None:
        """Zapisz w węźle drogę do przekaźnika: skróty od nas do niego, wszystkie tej samej długości."""
        path, mode = "".join(codes), len(codes[0]) // 2 - 1 if codes else 0
        await self.async_command(f'change_contact_path("{key}", "{path}:{mode}")')
        if (item := self.contact(key)) is not None:
            item |= {"out_path_len": len(codes), "out_path": path, "out_path_hash_mode": mode}

    @callback
    def firmware(self, key: str = "") -> dict[str, Any] | None:
        """Wersja działająca i najnowsza, z encji aktualizacji integracji MeshCore. key = przekaźnik."""
        want = f"{self.entry_id}_repeater_{key}" if key else f"{self.entry_id}_firmware_update"
        for entity in er.async_entries_for_config_entry(er.async_get(self._hass), self.entry_id):
            if entity.domain != "update" or not entity.unique_id.endswith("_firmware_update"):
                continue
            if not (entity.unique_id.startswith(want) if key else entity.unique_id == want):
                continue
            if (state := self._hass.states.get(entity.entity_id)) is None:
                return None
            own, new = state.attributes.get("installed_version"), state.attributes.get("latest_version")
            if not own or not new:
                return None
            return {
                "entity": entity.entity_id,
                "own": str(own),
                "new": str(new),
                "fresh": state.state == "on",  # pominięta wersja daje „off”
                "url": str(state.attributes.get("release_url") or ""),
            }
        return None

    async def _send(self, service: str, data: dict[str, Any], context: Context) -> None:
        if not self._hass.services.has_service(NETWORK_MESHCORE, service):
            raise NetworkError("no_node")
        await self._hass.services.async_call(
            NETWORK_MESHCORE,
            service,
            {"entry_id": self.entry_id, **data},
            blocking=True,
            context=context,
        )

    async def async_command(self, command: str) -> dict[str, Any]:
        if not self._hass.services.has_service(NETWORK_MESHCORE, "execute_command"):
            raise NetworkError("no_node")
        try:
            result = await self._hass.services.async_call(
                NETWORK_MESHCORE,
                "execute_command",
                {"entry_id": self.entry_id, "command": command},
                blocking=True,
                return_response=True,
            )
        except Exception as err:
            code = "traffic_policy" if getattr(err, "translation_key", "") == "traffic_deferred" else "failed"
            raise NetworkError(code, str(err)) from err
        if isinstance(result, dict) and result.get("error") == "no_response":
            raise NetworkError("no_reply")
        if result is None or (isinstance(result, dict) and result.get("error")):
            detail = result.get("detail") or result.get("error") if result else ""
            raise NetworkError("failed", str(detail or ""))
        return result if isinstance(result, dict) else {}

    @property
    def place(self) -> odleglosc.Place | None:
        """Ostatnio odczytane własne położenie."""
        return self._place[1] if self._place else None

    async def async_place(self) -> odleglosc.Place | None:
        """Położenie, które węzeł sam rozgłasza w advertach. Ukrytego nie używamy, bo odległość by je zdradzała."""
        now = time.monotonic()
        if self._place is None or now - self._place[0] > _REFRESH - 5:
            self.set_place(await self.async_command("send_appstart"))
        return self.place

    @callback
    def set_place(self, me: dict[str, Any]) -> None:
        """Położenie, SF i ustawienia z odpowiedzi węzła."""
        radio = [me.get(key) for key in ("radio_freq", "radio_bw", "radio_sf", "radio_cr")]
        if me.get("name") and me.get("tx_power") is not None and None not in radio:
            self.own = {"name": str(me["name"]), "tx": me["tx_power"], "radio": radio}
        self.spreading = me.get("radio_sf") if isinstance(me.get("radio_sf"), int) else self.spreading
        self._place = (time.monotonic(), odleglosc.place(me) if me.get("adv_loc_policy") else None)

    async def async_advert(self) -> None:
        """Ogłoś węzeł w całej sieci."""
        await self.async_command("send_advert true")

    async def async_reboot(self) -> None:
        """Uruchom węzeł ponownie. Węzeł może nie zdążyć odpowiedzieć."""
        try:
            await self.async_command("reboot")
        except NetworkError as err:
            if err.code == "no_node":
                raise
            _LOGGER.debug("Restart węzła: %s", err)

    async def async_add_channel(self, name: str, secret: bytes | None = None) -> None:
        """Dodaj kanał. Bez klucza to kanał z #, którego klucz wynika z nazwy."""
        used = set(self.channels.values())
        if not used:
            raise NetworkError("no_node")
        if name == PUBLIC:
            secret = _PUBLIC_KEY
        for index in range(0 if name == PUBLIC else 1, 40):
            if index in used:
                continue
            # Lista bywa niepełna, więc sprawdzamy w węźle, żeby niczego nie nadpisać
            answer = await self.async_command(f"get_channel {index}")
            if "channel_name" not in answer:
                raise NetworkError("failed")
            if str(answer["channel_name"] or "").strip("\x00 "):
                continue
            if secret is None:
                await self.async_command(f"set_channel({index}, {json.dumps(name, ensure_ascii=False)})")
            else:
                await self._set_secret(index, name, secret)
            await self.async_refresh(True)
            return
        raise NetworkError("no_slot")

    async def _set_secret(self, index: int, name: str, secret: bytes) -> None:
        """Zapisz kanał z kluczem prosto w węźle.

        Akcja Home Assistanta zostawiłaby klucz w zdarzeniach, a więc także w bazie i kopiach.
        """
        api = getattr((self._hass.data.get(NETWORK_MESHCORE) or {}).get(self.entry_id), "api", None)
        if not hasattr(api, "exchange"):
            raise NetworkError("key_in_app")
        failed = False
        try:
            answer = await api.exchange("set_channel", index, name, secret)
            failed = answer is None or str(getattr(answer, "type", "")).upper().endswith("ERROR")
            # Integracja MeshCore zapamięta kanał po tej odpowiedzi węzła
            await api.exchange("get_channel", index)
        except Exception:  # noqa: BLE001 - opis błędu mógłby zawierać klucz
            failed = True
        if failed:
            raise NetworkError("failed")

    async def async_remove_channel(self, name: str) -> None:
        """Usuń kanał z węzła, razem z kluczem."""
        if (index := self.channels.get(name)) is None:
            raise NetworkError("no_channel")
        # Numer mógł się zmienić w aplikacji, a pod nim może być już inny kanał
        answer = await self.async_command(f"get_channel {index}")
        if str(answer.get("channel_name") or "").strip("\x00 ") != name:
            await self.async_refresh(True)
            raise NetworkError("channel_moved")
        await self.async_command(f"set_channel {index} '' {'00' * 16}")
        self.channels = {key: value for key, value in self.channels.items() if key != name}
        await self.async_refresh(True)

    async def async_add_contact(self, key: str) -> None:
        """Dodaj usłyszany kontakt do węzła."""
        await self.async_command(f"add_contact {key}")
        await self.async_refresh(True)
