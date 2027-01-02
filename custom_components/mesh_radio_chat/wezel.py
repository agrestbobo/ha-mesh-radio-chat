"""Zakładka „Węzeł”: ustawienia własnego węzła, kontakty i przekaźniki.

Przekaźnik musi być dodany w integracji MeshCore. Tam jest jego hasło, tutaj go nie znamy.
Celowo nie ma: haseł, kluczy, kasowania i wyłączania przekaźnika.
"""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from copy import deepcopy
import json
import logging
import re
import secrets
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

from . import odleglosc
from .const import DOMAIN, NETWORK_MESHCORE, REPEATER
from .kopia import Backups
from .meshcore import PUBLIC, MeshCore, NetworkError
from .nastawy import (
    NAME_MAX,
    OWN,
    REGION,
    RELAY_PARTS,
    RELAY_SETTINGS,
    clean_name,
    clean_radio,
    clean_setting,
    fits_setting,
    is_error,
    order,
    question,
    radio_text,
    read_setting,
    same_value,
)
from .trasa import codes_of
from .zestawy import Sets

_LOGGER = logging.getLogger(__name__)
REPLY_TIMEOUT = 25  # sekundy, przez kilka przekaźników odpowiedź idzie długo
REPLY_NEAR = 10  # sekundy, gdy przekaźnik słychać wprost
TRIES = 3  # w radiu pojedyncze pytanie potrafi zginąć nawet przy dobrym sygnale
DRAIN = 2  # sekundy po ponowieniu, bo spóźniona pierwsza odpowiedź nie może trafić do następnego pytania
RELAY_ACTIONS = {"advert": "advert", "zerohop": "advert.zerohop", "reboot": "reboot"}
SEARCH = 62  # sekundy, przez minutę przekaźnik zbiera odpowiedzi sąsiadów
SEARCH_GAP = 120  # sekund, sąsiad odpowiada najwyżej cztery razy na dwie minuty
NEARBY, NEARBY_GAP = 20, 60  # to samo, gdy pyta nasz węzeł: odpowiedzi przychodzą od razu
_NEARBY_TYPES = 1 << 2 | 1 << 3  # przekaźniki i serwery pokojów, reszta nie odpowiada
_CONTROL, _DISCOVER = 11, 0x90  # rodzaj pakietu i pierwszy bajt odpowiedzi
_ADC_STEP = 0.3  # o tyle najwyżej może się mylić pomiar baterii, większa różnica to pomyłka przy wpisywaniu
TRIAL = 10  # minut, tyle trwa próba parametrów radia
_TELEMETRY = ("base", "loc", "env")  # bateria i czas pracy, położenie, czujniki
AUTO_ADD = {"all": None, "people": 0x02, "none": 0x00}  # bity typów w firmware MeshCore
AUTO_KINDS = {"people": 0x02, "relays": 0x04, "rooms": 0x08, "sensors": 0x10}
_AUTO_TYPES = 0x1E
STATUS = ("bat", "uptime", "noise_floor", "last_rssi", "last_snr", "nb_recv", "nb_sent", "airtime", "tx_queue_len")


def new_channel(name: str, secret: Any = None) -> tuple[str, bytes | None]:
    """Nazwa i klucz nowego kanału. Kanał z # i Public klucza nie potrzebują."""
    name = " ".join(name.split())
    if secret is not None and (name.startswith("#") or name.lower() == PUBLIC.lower()):
        raise NetworkError("bad_channel")  # powstałby kanał, który czyta każdy
    if name.lower() == PUBLIC.lower():
        return PUBLIC, None
    if name.startswith("#"):
        if not re.fullmatch(r"#[a-z0-9-]{1,30}", name):
            raise NetworkError("bad_channel")
        return name, None
    if not name or len(name.encode()) > NAME_MAX or re.search(r"[\x00-\x1f\x7f]", name):
        raise NetworkError("bad_channel")
    key = re.sub(r"\s", "", secret) if isinstance(secret, str) else ""
    if not re.fullmatch(r"[0-9a-fA-F]{32}", key) or not key.strip("0"):
        raise NetworkError("bad_key")
    return name, bytes.fromhex(key)


def read_regions(text: str) -> list[dict[str, Any]]:
    """Drzewo regionów z odpowiedzi na „region”. Odpowiedź ma najwyżej 160 znaków, więc bywa ucięta."""
    regions = []
    for line in text.replace("\r", "").split("\n"):
        if found := re.match(r"^( *)([^\s^]+)(\^?)( F)?\s*$", line):
            regions.append(
                {"name": found[2].lstrip("#"), "level": len(found[1]), "home": bool(found[3]), "on": bool(found[4])}
            )
    return regions


def parents_of(regions: list[dict[str, Any]]) -> dict[str, str]:
    """Region i ten, w którym leży. Wynika z wcięć w odpowiedzi przekaźnika."""
    found, trail = {}, []
    for row in regions:
        trail = [item for item in trail if item[0] < row["level"]]
        found[row["name"]] = trail[-1][1] if trail else ""
        trail.append((row["level"], row["name"]))
    return found


class Nodes:
    """Własny węzeł, kontakty i przekaźniki."""

    def __init__(self, hass: HomeAssistant, node: MeshCore) -> None:
        """Przygotuj pamięć."""
        self._hass = hass
        self._node = node
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.nodes.{node.tag}", private=True)
        self._saved: dict[str, dict[str, Any]] = {}
        self.backups = Backups(node)
        self.mute: dict[str, float] = {}  # przekaźnik: od kiedy nie odpowiada na pytania
        self._fails: dict[str, tuple[int, float]] = {}  # przekaźnik: ile razy z rzędu milczał i kiedy ostatnio
        self._trials: dict[str, dict[str, Any]] = {}  # próby parametrów radia, „” to nasz węzeł
        self.sets = Sets(self)
        self._searches: dict[str, dict[str, Any]] = {}  # przekaźnik szuka sąsiadów
        self._tasks: set[asyncio.Task[None]] = set()
        self._nearby: dict[str, Any] | None = None  # nasz węzeł szuka, kto jest w pobliżu
        self._lock = asyncio.Lock()
        self._pending: tuple[str, asyncio.Future[str], Callable[[str], bool]] | None = None

    async def async_start(self) -> None:
        """Wczytaj ostatnie odczyty przekaźników."""
        data = await self._store.async_load() or {}
        self._saved = data.get("relays", {})
        self.backups.load(data.get("backups") or {})
        self._trials = data.get("trials") or {}
        self.sets.load(data.get("sets") or {})

    async def async_stop(self) -> None:
        """Zapisz ostatnie odczyty."""
        for task in list(self._tasks):
            task.cancel()
        if self._saved or self.backups.node or self.backups.keys or self._trials or self.sets.rows:
            await self.async_save()

    def _data(self) -> dict[str, Any]:
        return {
            "relays": self._saved,
            "backups": self.backups.data(),
            "trials": self._trials,
            "sets": self.sets.data(),
        }

    async def async_save(self) -> None:
        """Zapisz od razu."""
        await self._store.async_save(self._data())

    def settings(self, key: str) -> dict[str, str]:
        """Ostatnio odczytane ustawienia przekaźnika, bez cech samej płytki."""
        values = self._saved.get(key, {}).get("settings", {}).get("v", {})
        return {name: value for name, value in values.items() if name in RELAY_SETTINGS and name not in OWN}

    def regions(self, key: str) -> list[dict[str, Any]]:
        """Ostatnio odczytane regiony."""
        return list((self._saved.get(key, {}).get("regions") or {}).get("v") or [])

    def parents(self, key: str) -> dict[str, str]:
        """Który region leży w którym."""
        return parents_of(self.regions(key))

    def missing(self, key: str) -> list[str]:
        """Działy, które trzeba doczytać: nieczytane, niepełne albo sprzed ponad pół godziny."""
        parts, now = self._saved.get(key, {}).get("parts", {}).get("v", {}), time.time()
        late = [
            part
            for part in RELAY_PARTS
            if part != "device" and (part not in parts or parts[part]["missing"] or now - parts[part]["t"] > 1800)
        ]
        regions = self._saved.get(key, {}).get("regions")
        return late + ([] if regions and now - regions["t"] <= 1800 else ["regions"])

    async def async_backup(self, action: str, value: bool, key: str | None) -> None:
        """Zapamiętaj kopię zrobioną dzisiaj albo włącz i wyłącz przypominanie."""
        if key is not None and key not in self.tracked():
            raise NetworkError("bad_value")
        if action == "remind":
            self.backups.remind(value, key)
        elif key is not None:
            self.backups.key_done(key)
        else:
            await self._node.async_refresh(True)
            await self.async_info()
            self.backups.done()
        await self.async_save()

    def take(self, other: Nodes, key: str, newer: bool) -> None:
        """Przejmij z innego węzła to, co czat wie o przekaźniku. newer: tamten łączył się z nim ostatnio."""
        if key in other._saved and (newer or key not in self._saved):
            self._saved[key] = deepcopy(other._saved[key])
        if other.sets.rows.get(key) and (newer or not self.sets.rows.get(key)):
            self.sets.rows[key] = deepcopy(other.sets.rows[key])
            self.sets.left.pop(key, None)
            if key in other.sets.left:
                self.sets.left[key] = deepcopy(other.sets.left[key])
        if key in other.backups.keys and (newer or key not in self.backups.keys):
            self.backups.keys[key] = dict(other.backups.keys[key])
        if key in other._trials:
            self._trials[key] = deepcopy(other._trials[key])
        self.mute.pop(key, None)
        self._fails.pop(key, None)

    def kept(self) -> dict[str, dict[str, Any]]:
        """Przekaźniki, o których coś zapisano, z ostatnimi odczytami."""
        places = (self._saved, self.backups.keys, self._trials, self.sets.rows, self.sets.left)
        return {key: self._saved.get(key, {}) for place in places for key in place if key}

    def drop(self, key: str) -> bool:
        """Zapomnij przekaźnik. Zwraca True, gdy było co usunąć."""
        places = (self._saved, self.backups.keys, self._trials, self.sets.rows, self.sets.left, self.mute, self._fails)
        return any([place.pop(key, None) is not None for place in places])

    def backup_due(self, mine: Callable[[str], bool] = lambda _key: True) -> dict[str, bool]:
        """Czy przy zakładce ma być kropka: węzeł, przekaźniki."""
        node = self.backups.shown()
        keys = [self.backups.key_shown(key) for key in self.tracked() if mine(key)]
        return {"node": node["due"] and node["remind"], "relays": any(row["due"] and row["remind"] for row in keys)}

    # ---- własny węzeł ----

    async def async_drift(self) -> float | None:
        """O ile sekund zegar węzła spieszy względem Home Assistanta."""
        moment = (await self._node.async_command("get_time")).get("time")
        return round(moment - time.time()) if isinstance(moment, int | float) else None

    async def async_info(self) -> dict[str, Any]:
        """Dane węzła. Tylko wybrane pola: w odpowiedziach jest też PIN Bluetooth."""
        me = await self._node.async_command("send_appstart")
        device = await self._node.async_command("send_device_query")
        clock = await self._node.async_command("get_time")
        if me.get("name"):
            self._node.set_name(str(me["name"]))
        self._node.set_place(me)
        auto = "all"
        if me.get("manual_add_contacts"):
            try:
                flags = int((await self._node.async_command("get_autoadd_config")).get("config") or 0) & _AUTO_TYPES
            except (NetworkError, TypeError, ValueError):
                flags = 0
            auto = "none" if not flags else "+".join(kind for kind, bit in AUTO_KINDS.items() if flags & bit)
        moment = clock.get("time")
        try:
            scope = await self._node.async_command("get_default_flood_scope")
            region = str(scope.get("scope_name") or "").lstrip("#")
        except NetworkError:
            region = None  # starsze firmware nie zna domyślnego regionu
        return {
            "name": me.get("name", ""),
            "key": str(me.get("public_key", ""))[:12],
            "tx": me.get("tx_power"),
            "tx_max": me.get("max_tx_power"),
            "lat": me.get("adv_lat"),
            "lon": me.get("adv_lon"),
            "share": bool(me.get("adv_loc_policy")),
            "radio": [me.get(key) for key in ("radio_freq", "radio_bw", "radio_sf", "radio_cr")],
            "model": device.get("model", ""),
            "version": device.get("ver", ""),
            "max_contacts": device.get("max_contacts"),
            "drift": round(moment - time.time()) if isinstance(moment, int | float) else None,
            "auto": auto,
            "region": region,
            "hash": device.get("path_hash_mode"),
            "acks": me.get("multi_acks"),
            **{f"telemetry_{part}": me.get(f"telemetry_mode_{part}") for part in _TELEMETRY},
            "trial": self._trials.get(""),
        }

    async def async_set(self, name: str, value: Any) -> None:
        """Zmień jedno ustawienie węzła."""
        command = self._node.async_command
        if name == "name":
            new = clean_name(value)
            await command(f"set_name({json.dumps(new, ensure_ascii=False)})")
            self._node.set_name(new)
        elif name == "tx":
            top = (await command("send_appstart")).get("max_tx_power") or 22
            if not isinstance(value, int) or not 1 <= value <= top:
                raise NetworkError("bad_value")
            await command(f"set_tx_power {value}")
        elif name == "position":
            if not isinstance(value, dict):
                raise NetworkError("bad_value")
            lat, lon = clean_setting("lat", value.get("lat")), clean_setting("lon", value.get("lon"))
            await command(f"set_coords({lat}, {lon})")
        elif name == "share":
            await command(f"set_advert_loc_policy {1 if value else 0}")
        elif name == "clock":
            await command(f"set_time {int(time.time())}")
        elif name == "region" and isinstance(value, str):
            value = value.strip().lstrip("#").lower()
            if value and (value == "*" or not REGION.match(value)):
                raise NetworkError("bad_value")
            await command(f'set_default_flood_scope("{value}")' if value else "reset_default_flood_scope")
        elif (
            name == "auto"
            and isinstance(value, str)
            and (value in AUTO_ADD or set(value.split("+")) <= AUTO_KINDS.keys())
        ):
            flags = AUTO_ADD[value] if value in AUTO_ADD else sum(AUTO_KINDS[kind] for kind in set(value.split("+")))
            if flags is not None:
                # Pozostałe bity, np. „nadpisuj najstarsze”, zostają bez zmian
                old = int((await command("get_autoadd_config")).get("config") or 0)
                await command(f"set_autoadd_config {(old & ~_AUTO_TYPES) | flags}")
            await command(f"set_manual_add_contacts {'false' if flags is None else 'true'}")
        elif name == "hash" and value in (0, 1, 2):
            await command(f"set_path_hash_mode {value}")
        elif name == "acks" and value in (0, 1):
            await command(f"set_multi_acks {value}")
        elif name in [f"telemetry_{part}" for part in _TELEMETRY] and value in (0, 1, 2):
            await command(f"set_{name.replace('_', '_mode_')} {value}")
        else:
            raise NetworkError("bad_value")

    # ---- parametry radia ----

    async def _set_radio(self, radio: list[float | int]) -> None:
        """Węzeł zapisuje parametry od razu i na stałe. Podaje dalej cudze pakiety tylko, gdy robił to wcześniej."""
        repeat = (await self._node.async_command("send_device_query")).get("repeat")
        more = "" if repeat is None else f", {int(bool(repeat))}"
        await self._node.async_command(f"set_radio({radio[0]}, {radio[1]}, {radio[2]}, {radio[3]}{more})")
        self._node.set_place(await self._node.async_command("send_appstart"))

    async def async_radio(self, action: str, value: Any = None) -> None:
        """Parametry radia węzła: try = na próbę, keep = na stałe, back = wróć do poprzednich.

        Węzeł nie umie sam wrócić, więc pilnuje tego czat, także po restarcie Home Assistanta.
        """
        if action == "back":
            if trial := self._trials.get(""):
                await self._set_radio(clean_radio(trial["old"]))
                self._trials.pop("", None)
                await self.async_save()
            return
        new = clean_radio(value)
        me = await self._node.async_command("send_appstart")
        now = [me.get(key) for key in ("radio_freq", "radio_bw", "radio_sf", "radio_cr")]
        if action == "try":
            old = self._trials.get("", {}).get("old") or now
            clean_radio(old)
            # Najpierw zapis, żeby stare parametry nie zginęły, gdyby Home Assistant właśnie teraz padł
            self._trials[""] = {"until": time.time() + TRIAL * 60, "old": old, "new": new}
            await self.async_save()
            try:
                await self._set_radio(new)
            except NetworkError:
                await self.async_trials(time.time() + TRIAL * 60)
                raise
            return
        await self._set_radio(new)
        self._trials.pop("", None)
        await self.async_save()

    async def async_trials(self, now: float) -> bool:
        """Zakończ próby, którym minął czas. True, gdy coś się zmieniło."""
        over = [key for key, trial in self._trials.items() if trial["until"] <= now]
        for key in over:
            if key:
                self._trials.pop(key)  # przekaźnik wraca sam, bez niczyjej pomocy
                self._spoke(key)
            elif self._node.online:
                try:
                    await self.async_radio("back")
                except NetworkError as err:
                    _LOGGER.debug("Powrót parametrów radia: %s", err)
        return bool(over)

    def trying(self, key: str) -> bool:
        """Czy przekaźnik albo nasz węzeł ma teraz inne parametry, więc i tak się nie słyszą."""
        return any(name in self._trials and self._trials[name]["until"] > time.time() for name in ("", key))

    async def async_relay_radio(self, key: str, action: str, value: Any, sure: str = "") -> None:
        """Parametry radia przekaźnika: na próbę (wraca sam) albo na stałe, z restartem."""
        self._check(key)
        text = radio_text(clean_radio(value))
        if action == "radio_try":
            await self._order(
                key, f"tempradio {text},{TRIAL}", lambda answer: "temp params" in answer or is_error(answer)
            )
            self._trials[key] = {"until": time.time() + TRIAL * 60 + 5, "new": clean_radio(value)}
            await self.async_save()
            return
        if sure.strip() != self._title(key):
            raise NetworkError("bad_name")
        await self._order(key, f"set radio {text}", lambda answer: answer.strip()[:1] != ">")
        answer = await self._ask_sure(key, "get radio", lambda answer: fits_setting("radio", answer))
        got = read_setting("radio", answer)
        if got is None or not same_value("radio", got, text):
            raise NetworkError("not_saved")
        self._keep(key, "settings", {**self._saved.get(key, {}).get("settings", {}).get("v", {}), "radio": got})
        self._trials.pop(key, None)
        # Nowe parametry działają dopiero po ponownym uruchomieniu
        await self._ask(key, RELAY_ACTIONS["reboot"], answer=False)

    def _title(self, key: str) -> str:
        return str((self._node.contact(key) or {}).get("adv_name") or self.tracked().get(key, ""))

    # ---- kontakty ----

    def contacts(self, relayed: dict[str, float] | None = None) -> list[dict[str, Any]]:
        """Kontakty zapisane w węźle i te, które tylko słyszał. relayed = kiedy przekaźnik podał dalej pakiet."""
        relayed = relayed or {}
        own, me = set(self.tracked()), self._node.place
        return sorted(
            (
                {
                    "key": key[:12],
                    "name": str(item.get("adv_name") or key[:12]),
                    "type": item.get("type"),
                    "heard": max(item.get("lastmod") or item.get("last_advert") or 0, int(relayed.get(key, 0))) or None,
                    "hops": hops if isinstance(hops := item.get("out_path_len"), int) and hops >= 0 else None,
                    "own": any(key.startswith(prefix) for prefix in own),
                    "added": bool(item.get("added_to_node")),
                    "first": self._node.first.get(key) or None,
                    "place": (spot := odleglosc.place(item)),
                    "km": round(odleglosc.km(spot, me), 1) if spot and me else None,
                }
                for key, item in self._node.contacts.items()
            ),
            key=lambda item: item["name"].lower(),
        )

    async def async_remove(self, keys: list[str]) -> int:
        """Usuń kontakty z węzła. Zwraca, ile się udało."""
        own = self.tracked()
        done = 0
        for key in keys:
            if any(prefix.startswith(key) or key.startswith(prefix) for prefix in own):
                continue  # przekaźnik dodany w MeshCore przestałby być odpytywany
            try:
                await self._node.async_command(f"remove_contact {key}")
                done += 1
            except NetworkError as err:
                if not self._node.online:
                    break
                _LOGGER.debug("Kontakt %s: %s", key, err)
        await self._node.async_refresh(True)
        return done

    async def async_share(self, key: str) -> None:
        """Nadaj advert tego kontaktu do sąsiadów, żeby mogli go dodać."""
        await self._node.async_command(f"share_contact {key}")

    async def async_link(self, key: str | None) -> str:
        """Odnośnik meshcore:// do kontaktu albo do naszego węzła. Nic nie nadaje."""
        answer = await self._node.async_command(f"export_contact {key}" if key else "export_contact")
        link = str(answer.get("uri") or "")
        if not link.startswith("meshcore://"):
            raise NetworkError("failed")
        return link

    async def async_nearby(self, start: bool, name_of: Callable[[str], str]) -> dict[str, Any] | None:
        """Kto odpowiada wprost naszemu węzłowi. Jedno pytanie przez radio, odpowiedzi łapie on_packet."""
        now = time.time()
        if start:
            if self._nearby and now < self._nearby["again"]:
                raise NetworkError("search_wait")
            found: dict[str, Any] = {"at": now, "until": now + NEARBY, "again": now + NEARBY_GAP, "rows": {}}
            # Numer losujemy sami, bo najszybsza odpowiedź mogłaby wyprzedzić odpowiedź węzła
            tag = secrets.randbits(32) or 1
            found["tag"], before = tag.to_bytes(4, "little").hex(), self._nearby
            self._nearby = found
            try:
                await self._node.async_command(f"send_node_discover_req({_NEARBY_TYPES}, True, {tag})")
            except NetworkError:
                self._nearby = before
                raise
        if self._nearby is None:
            return None
        rows = []
        for key, row in self._nearby["rows"].items():
            name = str((self._node.contact(key) or {}).get("adv_name") or "") or name_of(key[:8])
            rows.append({"key": key[:12], "name": name, **row})
        rows.sort(key=lambda row: -(-99 if row["snr"] is None else row["snr"]))
        return {**{name: self._nearby[name] for name in ("at", "until", "again")}, "rows": rows}

    @callback
    def on_packet(self, event: dict[str, Any]) -> None:
        """Odpowiedź na „kto jest w pobliżu”: rodzaj, jak nas słyszał, numer pytania i początek klucza."""
        packet = event.get("payload")
        if self._nearby is None or not isinstance(packet, dict) or packet.get("payload_type") != _CONTROL:
            return
        try:
            body = bytes.fromhex(str(packet.get("pkt_payload") or ""))
        except ValueError:
            return
        if len(body) < 14 or body[0] & 0xF0 != _DISCOVER or body[2:6].hex() != self._nearby["tag"]:
            return
        snr = packet.get("snr")
        self._nearby["rows"][body[6:14].hex()] = {
            "type": body[0] & 0x0F,
            "snr": snr if isinstance(snr, int | float) else None,
            "back": int.from_bytes(body[1:2], "little", signed=True) / 4,
        }

    # ---- przekaźniki ----

    def fails(self, key: str) -> int:
        """Ile pytań z rzędu zostało bez odpowiedzi."""
        return self._fails.get(key, (0, 0))[0]

    def tracked(self) -> dict[str, str]:
        """Przekaźniki dodane w integracji MeshCore: początek klucza i nazwa."""
        start = f"{self._node.entry_id}_repeater_"
        found = {}
        for device in dr.async_entries_for_config_entry(dr.async_get(self._hass), self._node.entry_id):
            for item in device.identifiers:
                if item[0] == NETWORK_MESHCORE and str(item[1]).startswith(start):
                    prefix = str(item[1])[len(start) :].lower()
                    if re.fullmatch(r"[0-9a-f]{6,64}", prefix):
                        found[prefix[:12]] = str(device.name_by_user or device.name or prefix)
        return found

    def relays(self) -> list[dict[str, Any]]:
        """Przekaźniki, którymi można zarządzać, z ostatnim odczytem."""
        rows = []
        for key, name in self.tracked().items():
            contact = self._node.contact(key) or {}
            hops = contact.get("out_path_len")
            rows.append(
                {
                    "key": key,
                    "name": str(contact.get("adv_name") or name),
                    "hops": hops if isinstance(hops, int) and hops >= 0 else None,
                    **self._saved.get(key, {}),
                    "copy": self.backups.key_shown(key),
                    "mute": self.mute.get(key),
                    "fails": self.fails(key),
                    "trial": self._trials.get(key),
                    "way": codes_of(contact, "out_path_hash_mode", 1) if contact else None,
                    "firmware": self._node.firmware(key),
                    "search": self._searches.get(key),
                }
            )
        return sorted(rows, key=lambda row: row["name"].lower())

    def status(self, key: str) -> dict[str, Any]:
        """Ostatnio odczytany stan przekaźnika."""
        return (self._saved.get(key, {}).get("status") or {}).get("v") or {}

    def has_way(self, key: str) -> bool:
        """Czy węzeł ma zapamiętaną drogę do przekaźnika."""
        hops = (self._node.contact(key) or {}).get("out_path_len")
        return isinstance(hops, int) and hops >= 0

    def started(self, key: str) -> float | None:
        """Kiedy przekaźnik ruszył, według ostatniego odczytu stanu."""
        status = self._saved.get(key, {}).get("status")
        uptime = status["v"].get("uptime") if status else None
        return status["t"] - uptime if uptime is not None else None

    def _silent(self, key: str) -> None:
        now = time.time()
        self.mute.setdefault(key, now)
        # Jedno pytanie idzie nawet trzy razy, a jeden dział to kilka pytań
        count, last = self._fails.get(key, (0, 0.0))
        if now - last > 60:
            self._fails[key] = (count + 1, now)

    def _spoke(self, key: str) -> None:
        self.mute.pop(key, None)
        self._fails.pop(key, None)

    async def async_relay_forget_way(self, key: str) -> None:
        """Skasuj drogę zapamiętaną w węźle. Nic nie nadaje."""
        self._check(key)
        await self._node.async_forget_route(key)

    async def async_relay_use_way(self, key: str, codes: list[str]) -> None:
        """Zapisz w węźle podaną drogę do przekaźnika. Nic nie nadaje."""
        self._check(key)
        if len({len(code) for code in codes}) > 1:
            raise NetworkError("bad_value")
        await self._node.async_use_route(key, codes)

    async def async_relay_ask(self, key: str, name: str) -> str | None:
        """Jedno ustawienie dla pilnowania."""
        self._check(key)
        value = read_setting(name, await self._ask_sure(key, question(name), lambda text: fits_setting(name, text)))
        if value is not None:
            values = self._saved.get(key, {}).get("settings", {}).get("v", {})
            self._keep(key, "settings", {**values, name: value})
        return value

    def _keep(self, key: str, part: str, value: Any) -> None:
        self._saved.setdefault(key, {})[part] = {"t": time.time(), "v": value}
        self._store.async_delay_save(self._data, 5)

    @callback
    def on_direct(self, key: str, text: str) -> bool:
        """Odpowiedź przekaźnika na polecenie. True = to nie jest wiadomość do czatu."""
        if self._pending and key and (self._pending[0].startswith(key) or key.startswith(self._pending[0])):
            # Spóźniona odpowiedź na poprzednie polecenie nie może udawać tej właściwej
            self._spoke(self._pending[0])
            if not self._pending[1].done() and self._pending[2](text):
                self._pending[1].set_result(text)
            return True
        # Przekaźnik nie rozmawia, więc spóźniona odpowiedź nie trafia do rozmów prywatnych
        return (self._node.contact(key) or {}).get("type") == REPEATER

    async def _ask(
        self, key: str, command: str, answer: bool = True, fits: Callable[[str], bool] = lambda _text: True
    ) -> str:
        """Wyślij polecenie i poczekaj na odpowiedź."""
        async with self._lock:
            done: asyncio.Future[str] = asyncio.get_running_loop().create_future()
            self._pending = (key, done, fits)
            try:
                text = json.dumps(command, ensure_ascii=False)
                await self._node.async_command(f'send_cmd("{key}", {text})')
                if not answer:
                    return ""
                near = (self._node.contact(key) or {}).get("out_path_len") == 0
                async with asyncio.timeout(min(REPLY_NEAR, REPLY_TIMEOUT) if near else REPLY_TIMEOUT):
                    return await done
            except TimeoutError as err:
                self._silent(key)
                raise NetworkError("no_reply") from err
            finally:
                self._pending = None

    async def _ask_sure(self, key: str, command: str, fits: Callable[[str], bool] = lambda _text: True) -> str:
        """Zapytaj kilka razy. Tylko polecenia, które wolno powtórzyć bez szkody."""
        for number in range(1, TRIES + 1):
            try:
                answer = await self._ask(key, command, fits=fits)
            except NetworkError as err:
                if err.code != "no_reply" or number == TRIES:
                    raise
                _LOGGER.debug("Przekaźnik %s nie odpowiedział na „%s”, próba %s", key, command, number)
                continue
            if number > 1:
                await asyncio.sleep(DRAIN)
            return answer
        raise NetworkError("no_reply")

    def _check(self, key: str) -> None:
        if key not in self.tracked():
            raise NetworkError("no_relay")

    async def async_relay_status(self, key: str, tries: int = 2) -> None:
        """Bateria, czas pracy i liczniki."""
        self._check(key)
        for number in range(1, tries + 1):
            try:
                async with self._lock:
                    answer = await self._node.async_command(f"req_status_sync {key}")
                break
            except NetworkError as err:
                if err.code == "no_reply":
                    self._silent(key)
                if err.code != "no_reply" or number == tries:
                    raise
        self._spoke(key)
        self._keep(key, "status", {name: answer[name] for name in STATUS if isinstance(answer.get(name), int | float)})

    async def async_relay_neighbours(self, key: str, fresh: bool = False) -> None:
        """Kogo przekaźnik słyszy bezpośrednio. fresh = zaznacz tych, których wcześniej nie było."""
        self._check(key)
        old = (self._saved.get(key, {}).get("neighbours") or {}).get("v") or []
        known = {row.get("key") for row in old} | {row["name"] for row in old}
        async with self._lock:
            answer = await self._node.async_command(f"fetch_all_neighbours {key}")
        rows = []
        for item in answer.get("neighbours") or []:
            prefix = str(item.get("pubkey") or "").lower()
            contact = self._node.contact(prefix) if len(prefix) >= 8 else None
            name = str((contact or {}).get("adv_name") or prefix)
            rows.append(
                {
                    "key": prefix,
                    "name": name,
                    "new": fresh and prefix not in known and name not in known,
                    "snr": item.get("snr"),
                    "ago": item.get("secs_ago"),
                }
            )
        self._keep(key, "neighbours", sorted(rows, key=lambda row: -(-99 if row["snr"] is None else row["snr"])))

    async def async_relay_search(self, key: str, changed: Callable[[], None]) -> None:
        """Przekaźnik pyta okolicę, kto go słyszy, i przez minutę zbiera odpowiedzi. Listę czat odczyta sam."""
        self._check(key)
        now = time.time()
        if (last := self._searches.get(key)) and now < last["again"]:
            raise NetworkError("search_wait")
        # Bez ponawiania, bo każde pytanie zużywa limit odpowiedzi sąsiadów
        answer = await self._ask(key, "discover.neighbors")
        if is_error(answer):
            raise NetworkError("refused", answer.strip()[:120])
        now = time.time()
        self._searches[key] = {"at": now, "until": now + SEARCH, "again": now + SEARCH_GAP, "state": "waiting"}
        task = self._hass.async_create_background_task(self._search_end(key, changed), f"{DOMAIN} neighbours {key}")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _search_end(self, key: str, changed: Callable[[], None]) -> None:
        await asyncio.sleep(SEARCH)
        state = "failed"
        for _ in range(TRIES):
            try:
                await self.async_relay_neighbours(key, True)
            except NetworkError as err:
                _LOGGER.debug("Lista sąsiadów: %s", err)
                if err.code != "no_reply":
                    break
                continue
            state = "done"
            break
        self._searches[key]["state"] = state
        changed()

    async def async_relay_forget_neighbour(self, key: str, other: str) -> None:
        """Usuń wpis z listy sąsiadów. Wróci, gdy przekaźnik znów go usłyszy wprost."""
        self._check(key)
        if not re.fullmatch(r"([0-9a-f]{2}){4,32}", other):
            raise NetworkError("bad_value")
        await self._order(key, f"neighbor.remove {other}")
        rows = (self._saved.get(key, {}).get("neighbours") or {"v": []})["v"]
        self._keep(key, "neighbours", [row for row in rows if row.get("key") != other])

    async def async_relay_access(self, key: str, mine: set[str]) -> None:
        """Kto zalogował się hasłem i jakie ma prawa. mine = klucze naszych węzłów."""
        self._check(key)
        async with self._lock:
            answer = await self._node.async_command(f"req_acl_sync {key}")
        rows = []
        for item in answer.get("result") or []:
            who, level = str(item.get("key") or "").lower(), int(item.get("perm") or 0) & 3
            if level:
                name = str((self._node.contact(who) or {}).get("adv_name") or "")
                own = any(full and full.startswith(who) for full in mine)
                rows.append({"key": who, "name": name, "level": level, "own": own})
        self._spoke(key)
        self._keep(key, "access", sorted(rows, key=lambda row: (not row["own"], -row["level"], row["name"].lower())))

    async def async_relay_revoke(self, key: str, who: str, mine: set[str]) -> None:
        """Odbierz dostęp. Kto zna hasło, może zalogować się ponownie."""
        self._check(key)
        if not re.fullmatch(r"[0-9a-f]{12}", who):
            raise NetworkError("bad_value")
        if any(full.startswith(who) for full in mine if full):
            raise NetworkError("own_access")  # czat straciłby przekaźnik
        try:
            await self._order(key, f"setperm {who} 0")
        except NetworkError as err:
            # Po zgubionej odpowiedzi powtórzone polecenie nie ma już kogo usunąć
            if "invalid params" not in err.detail.lower():
                raise
        await self.async_relay_access(key, mine)

    async def async_relay_sensors(self, key: str) -> None:
        """Telemetria na żądanie: napięcie, temperatura i podłączone czujniki."""
        self._check(key)
        async with self._lock:
            answer = await self._node.async_command(f"req_telemetry_sync {key}")
        self._spoke(key)
        rows = [
            {"channel": item.get("channel"), "type": str(item.get("type")), "value": item.get("value")}
            for item in answer.get("result") or []
            if isinstance(item, dict)
        ]
        self._keep(key, "sensors", rows)

    async def async_relay_battery(self, key: str, volts: Any) -> dict[str, str]:
        """Popraw pomiar baterii według miernika. 0 = mnożnik fabryczny płytki."""
        self._check(key)
        if isinstance(volts, bool) or not isinstance(volts, int | float) or volts < 0:
            raise NetworkError("bad_value")
        if (old := await self.async_relay_ask(key, "adc.multiplier")) is None:
            raise NetworkError("no_adc")
        if volts:
            await self.async_relay_status(key)
            shown = self.status(key).get("bat") or 0
            ratio = volts * 1000 / shown if shown else 0
            if not 1 - _ADC_STEP <= ratio <= 1 + _ADC_STEP:
                raise NetworkError("far_volts")
            result = await self.async_relay_set(key, "adc.multiplier", float(old) * ratio)
        else:
            await self._order(key, "set adc.multiplier 0")
            await self.async_relay_ask(key, "adc.multiplier")
            result = {"state": "same"}
        await self.async_relay_status(key)
        return result

    async def async_relay_clear(self, key: str) -> None:
        """Wyzeruj liczniki przekaźnika."""
        self._check(key)
        await self._order(key, "clear stats")
        await self.async_relay_status(key)

    async def async_relay_gps_place(self, key: str) -> None:
        """Zapisz w przekaźniku pozycję z jego GPS."""
        self._check(key)
        await self._order(key, "gps setloc")
        for name in ("lat", "lon"):
            await self.async_relay_ask(key, name)

    async def async_relay_ota(self, key: str) -> None:
        """Tryb aktualizacji. Plik wgrywa się telefonem, stojąc obok. Wyłącza go restart."""
        self._check(key)
        answer = (await self._ask(key, "start ota")).strip()[:120]
        if is_error(answer):
            raise NetworkError("refused", answer)
        self._keep(key, "ota", answer)

    async def async_relay_read(self, key: str, progress: Callable[[], None], part: str, rest: bool = False) -> None:
        """Odczytaj jeden dział. Każde ustawienie to osobne pytanie przez radio. rest = tylko to, czego brakuje."""
        self._check(key)
        if part == "regions":
            await self._read_regions(key)
            return
        if part not in RELAY_PARTS:
            raise NetworkError("bad_value")
        known = self._saved.get(key, {}).get("parts", {}).get("v", {})
        names = RELAY_PARTS[part]
        if rest and known.get(part, {}).get("missing"):
            names = tuple(name for name in names if name in known[part]["missing"])
        missing, asked, silence = list(names), 0, 0
        for name in names:
            asked += 1
            try:
                value = read_setting(
                    name, await self._ask_sure(key, question(name), lambda text, name=name: fits_setting(name, text))
                )
            except NetworkError as err:
                if err.code != "no_reply":
                    raise
                silence += 1
                # Dwa razy z rzędu cisza: przekaźnika nie słychać, dalsze pytania tylko zajmują eter
                if silence == 2 or len(names) == 1:
                    break
                continue
            silence = 0
            missing.remove(name)
            values = dict(self._saved.get(key, {}).get("settings", {}).get("v", {}))
            values.pop(name, None)
            self._keep(key, "settings", {**values, **({} if value is None else {name: value})})
            progress()
        if len(missing) < len(names):
            self._part(key, part, missing)
        else:
            raise NetworkError("no_reply")
        if part == "basic" and not missing and "version" not in self._saved.get(key, {}):
            await self._read_version(key)

    def _part(self, key: str, part: str, missing: list[str]) -> None:
        """Kiedy czytano dział i czego w nim brakuje."""
        parts = dict(self._saved.get(key, {}).get("parts", {}).get("v", {}))
        self._keep(key, "parts", {**parts, part: {"t": time.time(), "missing": missing}})

    async def _read_version(self, key: str) -> None:
        try:
            self._keep(key, "version", (await self._ask_sure(key, "ver", lambda text: text[:1] != ">")).strip()[:80])
        except NetworkError as err:
            _LOGGER.debug("Wersja przekaźnika: %s", err.code)

    async def _read_regions(self, key: str) -> None:
        answer = await self._ask_sure(key, "region", lambda text: is_error(text) or "*" in text)
        self._keep(key, "regions", [] if is_error(answer) else read_regions(answer))

    async def _order(self, key: str, command: str, fits: Callable[[str], bool] = lambda _text: True) -> str:
        answer = await self._ask_sure(key, command, fits)
        if is_error(answer):
            raise NetworkError("refused", answer.strip()[:120])
        return answer

    async def async_relay_set(self, key: str, name: str, value: Any) -> dict[str, str]:
        """Zmień ustawienie i odczytaj je z przekaźnika. Zapamiętana zostaje wartość, którą podał."""
        self._check(key)
        new, accepted, got = clean_setting(name, value), True, None
        try:
            await self._order(key, order(name, new), lambda text: text.strip()[:1] != ">")
        except NetworkError as err:
            if err.code != "no_reply":
                raise
            accepted = False  # mogła zginąć tylko odpowiedź
        try:
            if name == "region.home":
                await self._order(key, "region save")
            answer = await self._ask_sure(key, question(name), lambda text: fits_setting(name, text))
            got = read_setting(name, answer)
        except NetworkError as err:
            if err.code != "no_reply":
                raise
        if got is None and not accepted:
            raise NetworkError("unsure")
        old = self._saved.get(key, {}).get("settings", {}).get("v", {})
        self._keep(key, "settings", {**old, name: new if got is None else got})
        if got is None:
            return {"state": "unchecked"}
        if same_value(name, got, new):
            return {"state": "same"}
        if not accepted:
            raise NetworkError("not_saved")
        return {"state": "other", "got": got, "want": new}

    async def async_relay_region(self, key: str, region: str, change: str, parent: str = "") -> None:
        """Dodaj, przenieś, usuń, włącz albo wyłącz region i zapisz w przekaźniku. parent = region nadrzędny."""
        self._check(key)
        words = {"add": "put", "remove": "remove", "on": "allowf", "off": "denyf"}
        known, above = {row["name"]: row["on"] for row in self.regions(key)}, parents_of(self.regions(key))
        parent = "" if parent == "*" or change != "add" else parent
        if parent and (parent not in known or not REGION.match(parent)):
            raise NetworkError("bad_value")
        step = parent
        while step:  # region nie może trafić do samego siebie ani do tego, co w nim leży
            if step == region:
                raise NetworkError("region_loop")
            step = above.get(step, "")
        if not REGION.match(region) or change not in words or (region == "*" and change in ("add", "remove")):
            raise NetworkError("bad_value")
        try:
            try:
                await self._order(key, f"region {words[change]} {region}{f' {parent}' if parent else ''}")
                if change == "add" and known.get(region) is False:
                    await self._order(key, f"region denyf {region}")  # przeniesienie włącza region
            except NetworkError as err:
                # Po zgubionej odpowiedzi powtórzone usuwanie trafia już w pustkę
                if change != "remove" or "not found" not in err.detail.lower():
                    raise
            await self._order(key, "region save")
            await self._read_regions(key)
        except NetworkError as err:
            if err.code != "no_reply":
                raise
            raise NetworkError("unsure") from err

    async def async_relay_do(self, key: str, action: str) -> str:
        """Advert, zegar, restart. Po restarcie przekaźnik nie odpowiada."""
        self._check(key)
        if action == "reboot":
            self._saved.get(key, {}).pop("ota", None)
            return await self._ask(key, RELAY_ACTIONS[action], answer=False)
        # Bez ponawiania: każde powtórzenie to następne ogłoszenie w sieci
        answer = (await self._ask(key, RELAY_ACTIONS[action])).strip()[:120]
        if is_error(answer):
            raise NetworkError("refused", answer)
        return answer

    async def async_relay_text(self, key: str, command: str, answer: bool = True) -> str:
        """Polecenie zegara. Odpowiedź ocenia moduł zegarów. Powtarzać wolno tylko pytanie o czas."""
        self._check(key)
        return await (self._ask_sure(key, command) if command == "clock" else self._ask(key, command, answer=answer))

    async def async_relay_login(self, key: str) -> None:
        """Zaloguj ponownie hasłem zapisanym w integracji MeshCore, jej własnym przyciskiem."""
        self._check(key)
        registry = er.async_get(self._hass)
        start = f"{self._node.entry_id}_repeater_{key}"
        for entity in er.async_entries_for_config_entry(registry, self._node.entry_id):
            if (
                entity.domain == "button"
                and entity.unique_id.startswith(start)
                and entity.unique_id.endswith("_refresh_firmware")
            ):
                try:
                    await self._hass.services.async_call(
                        "button", "press", {"entity_id": entity.entity_id}, blocking=True
                    )
                except Exception as err:
                    raise NetworkError("no_login", str(err)[:120]) from err
                return
        raise NetworkError("no_relay")
