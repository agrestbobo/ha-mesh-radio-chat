"""Zarządzanie własnym węzłem Meshtastic: stan, lista węzłów, kanały i wszystkie ustawienia.

Zapis ustawień idzie przez wnętrze oficjalnej integracji, bo jej akcje go nie mają. Gdy po aktualizacji
czegoś zabraknie, te działy to powiedzą, a rozmowy działają dalej.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable
import logging
import math
import time
from typing import Any
import uuid

from homeassistant.helpers.storage import Store

from . import mt_opis, odleglosc
from .const import DOMAIN
from .meshtastic import Meshtastic, channels_of, is_closed, key_of
from .podstawa import LOGGED, NetworkError, Plain, changes, empty, joins, note

_LOGGER = logging.getLogger(__name__)
NAME_MAX, SHORT_MAX, CHANNEL_MAX = 39, 4, 11  # bajtów
_TEXTS = {"canned": ("canned_message_module_messages", 200), "ringtone": ("ringtone", 230)}
_ACTIONS = {  # nazwa w panelu: pole polecenia i wartość
    "reboot": ("reboot_seconds", 5),
    "shutdown": ("shutdown_seconds", 5),
    "forget_nodes": ("nodedb_reset", True),
    "reset": ("factory_reset_config", 1),
}


_KINDS = {  # działy, które w poleceniu odczytu mają inną pisownię
    "external_notification": "EXTNOTIF",
    "canned_message": "CANNEDMSG",
}
_SESSION = 240  # sekund. Zdalny węzeł unieważnia hasło sesji po 300
_PAUSE = 30  # sekund między sprawdzeniami trasy
_KEPT = 10  # zestawów na urządzenie, bez zapisanego samoczynnie
_UNKNOWN = -128  # tak firmware zapisuje brak pomiaru


class Far:
    """Co czat wie o węźle zarządzanym przez radio. Tylko to, o co zapytał."""

    def __init__(self, configs: dict[str, Any]) -> None:
        """Puste ustawienia tej samej budowy, co własne."""
        self.configs = {kind: type(config)() for kind, config in configs.items()}
        self.read: dict[str, float] = {}
        self.channels: dict[int, Any] = {}
        self.key, self.key_at = b"", -math.inf


def _reason(err: Exception) -> NetworkError:
    text = str(err)
    if "ADMIN" in text or "NOT_AUTHORIZED" in text:
        return NetworkError("mt_refused", text)
    return NetworkError("mt_no_answer", text)


class Mesh(Plain):
    """Jeden własny węzeł Meshtastic."""

    def __init__(self, node: Meshtastic) -> None:
        """Zapamiętaj węzeł. Zapisy idą po kolei, bo radio przyjmuje je pojedynczo."""
        super().__init__(node)
        self._node: Meshtastic = node
        self._lock = asyncio.Lock()
        self._texts: dict[tuple[str, str], str] = {}
        self._far: dict[str, Far] = {}
        self._traced = -math.inf
        self._store: Store[dict[str, Any]] = Store(
            node._hass, 1, f"{DOMAIN}.meshtastic_{node.entry_id}", private=True
        )
        self._sets: dict[str, list[dict[str, Any]]] = {}

    async def async_start(self) -> None:
        """Wczytaj zestawy ustawień."""
        self._sets = (await self._store.async_load() or {}).get("sets", {})

    # ---- dostęp do wnętrza integracji ----

    @property
    def _inside(self) -> Any:
        if (client := self._node.client) is None or not self._node.online:
            raise NetworkError("node_down", self._node.node_name)
        inside = getattr(client, "_interface", None)
        needed = ("send_admin_message_await_response", "connected_node_local_config", "connected_node_module_config")
        if any(not hasattr(inside, name) for name in needed):
            raise NetworkError("mt_changed")
        return inside

    def _configs(self, far: str = "") -> dict[str, Any]:
        """Ustawienia główne i modułów: własne, tak jak trzyma je integracja, albo odczytane ze zdalnego węzła."""
        if far:
            return self._remote(far).configs
        inside = self._inside
        found = {"config": inside.connected_node_local_config(), "modules": inside.connected_node_module_config()}
        if None in found.values():
            raise NetworkError("node_down", self._node.node_name)
        return found

    def _remote(self, far: str) -> Far:
        if far not in self._far:
            self._far[far] = Far(self._configs())
        return self._far[far]

    def _admin(self, **fields: Any) -> Any:
        """Puste polecenie administracyjne. Jego klasę zna protokół, z którego są ustawienia."""
        from google.protobuf.message_factory import GetMessageClass

        file = self._configs()["config"].DESCRIPTOR.file
        made = GetMessageClass(file.pool.FindMessageTypeByName(f"{file.package}.AdminMessage"))()
        for name, value in fields.items():
            if not hasattr(made, name):
                raise NetworkError("mt_changed")
            setattr(made, name, value)
        return made

    async def _ask(self, message: Any, answer: bool = False, far: str = "") -> Any:
        if far and not answer:
            await self._session(far, message)
        try:
            packet = await self._inside.send_admin_message_await_response(
                node=int(far, 16) if far else None, message=message, expect_response=answer
            )
        except NetworkError:
            raise
        except Exception as err:
            raise _reason(err) from None  # „from err” wpisałoby do dziennika treść polecenia
        if packet is None:
            raise NetworkError("mt_no_answer")
        payload = getattr(packet, "app_payload", None)
        if far and (key := getattr(payload, "session_passkey", b"")):
            self._remote(far).key, self._remote(far).key_at = key, time.monotonic()
        return payload

    async def _session(self, far: str, message: Any) -> None:
        """Zdalny węzeł przyjmuje zmiany tylko z hasłem, które sam podał w ostatniej odpowiedzi."""
        known = self._remote(far)
        if time.monotonic() - known.key_at > _SESSION:
            kind = type(message).DESCRIPTOR.enum_types_by_name["ConfigType"].values_by_name["SESSIONKEY_CONFIG"]
            await self._ask(self._admin(get_config_request=kind.number), True, far)
        message.session_passkey = known.key

    async def async_read(self, sections: list[str], far: str = "") -> None:
        """Odczytaj działy z węzła: po zmianie w aplikacji albo ze zdalnego."""
        async with self._lock:
            configs = self._configs(far)
            for name in sections:
                kind = next((kind for kind, item in configs.items() if name in item.DESCRIPTOR.fields_by_name), None)
                if kind is None:
                    raise NetworkError("bad_value")
                message = self._admin()
                enum = type(message).DESCRIPTOR.enum_types_by_name["ConfigType" if kind == "config" else "ModuleConfigType"]
                word = f"{_KINDS.get(name, name.replace('_', '') if kind == 'modules' else name).upper()}_CONFIG"
                if (number := enum.values_by_name.get(word)) is None:
                    raise NetworkError("mt_changed")
                setattr(message, "get_config_request" if kind == "config" else "get_module_config_request", number.number)
                answer = await self._ask(message, True, far)
                got = getattr(answer, "get_config_response" if kind == "config" else "get_module_config_response")
                if got.WhichOneof("payload_variant") != name:
                    raise NetworkError("mt_no_answer")
                getattr(configs[kind], name).CopyFrom(getattr(got, name))
                if far:
                    self._remote(far).read[name] = time.time()

    # ---- stan ----

    async def async_info(self) -> dict[str, Any]:
        """Kim jest węzeł i co mierzy. Z pamięci integracji, bez nadawania."""
        node, client = self._node, self._node.client
        me = (client.get_own_node() if client else None) or {}
        user, measured = me.get("user") or {}, me.get("deviceMetrics") or {}
        meta = getattr(client, "metadata", None) or {}
        entry = node._hass.config_entries.async_get_entry(node.entry_id)
        nodes = [row for row in node.contacts if row != node.key]
        return {
            "net": node.net.code,
            "name": node.node_name,
            "short": str(user.get("shortName") or ""),
            "key": node.key,
            "model": str(user.get("hwModel") or "").replace("_", " "),
            "role": str(user.get("role") or "CLIENT"),
            "licensed": bool(user.get("isLicensed")),
            "unmessagable": bool(user.get("isUnmessagable")),
            "version": str(meta.get("firmwareVersion") or ""),
            "can": {name: bool(meta.get(name)) for name in ("canShutdown", "hasWifi", "hasBluetooth", "hasEthernet")},
            "link": str((getattr(entry, "data", None) or {}).get("connection_type") or ""),
            "battery": measured.get("batteryLevel"),
            "voltage": measured.get("voltage"),
            "busy": measured.get("channelUtilization"),
            "air": measured.get("airUtilTx"),
            "uptime": measured.get("uptimeSeconds"),
            "nodes": len(nodes),
            "channels": len(node.channels),
            "place": node.place,
            "read": time.time(),
        }

    # ---- węzły w sieci ----

    async def async_nodes(self) -> list[dict[str, Any]]:
        """Wszystkie węzły, które radio zna."""
        if not self._node.online:
            raise NetworkError("node_down", self._node.node_name)
        rows, me = [], self._node.place
        for number, info in (await self._node.async_nodes()).items():
            key = key_of(number)
            if key == self._node.key:
                continue
            user, measured = info.get("user") or {}, info.get("deviceMetrics") or {}
            place = odleglosc.place(self._node.contacts.get(key))
            rows.append(
                {
                    "key": key,
                    "name": str(user.get("longName") or f"!{key}"),
                    "short": str(user.get("shortName") or ""),
                    "model": str(user.get("hwModel") or "").replace("_", " "),
                    "role": str(user.get("role") or "CLIENT"),
                    "heard": info.get("lastHeard") or None,
                    "hops": info.get("hopsAway"),
                    "snr": info.get("snr") if info.get("hopsAway") == 0 and not info.get("viaMqtt") else None,
                    "internet": bool(info.get("viaMqtt")),
                    "battery": measured.get("batteryLevel"),
                    "favourite": bool(info.get("isFavorite")),
                    "ignored": bool(info.get("isIgnored")),
                    "mute": bool(user.get("isUnmessagable")),
                    "secure": bool(user.get("publicKey")),
                    "place": place,
                    "km": round(odleglosc.km(place, me), 1) if place and me else None,
                }
            )
        return rows

    async def async_node(self, key: str, action: str) -> None:
        """Ulubiony, ignorowany albo usunięty z pamięci radia."""
        client, number = self._node.client, int(key, 16)
        if client is None or not self._node.online:
            raise NetworkError("node_down", self._node.node_name)
        async with self._lock:
            if action == "remove":
                await self._ask(self._admin(remove_by_nodenum=number))
                nodes = getattr(self._inside, "_node_database", None)
                if isinstance(nodes, dict):
                    nodes.pop(number, None)
                self._node.contacts.pop(key, None)
                return
            name, value = {
                "favourite": ("async_set_favorite", {"favorite": True}),
                "plain": ("async_set_favorite", {"favorite": False}),
                "ignore": ("async_set_ignored", {"ignored": True}),
                "listen": ("async_set_ignored", {"ignored": False}),
            }[action]
            if (run := getattr(client, name, None)) is None:
                raise NetworkError("mt_newer")
            try:
                await run(number, **value)
            except Exception as err:
                raise _reason(err) from err

    # ---- kanały ----

    async def async_read_channels(self, far: str) -> None:
        """Kanały zdalnego węzła. Pytanie o każdy osobno, aż do pierwszego wolnego miejsca."""
        from google.protobuf.json_format import MessageToDict

        async with self._lock:
            found: dict[int, Any] = {}
            for index in range(8):
                answer = await self._ask(self._admin(get_channel_request=index + 1), True, far)
                row = MessageToDict(answer.get_channel_response, always_print_fields_with_no_presence=True)
                found[index] = {**row, "index": index}
                if row.get("role") == "DISABLED":
                    break
            self._remote(far).channels = found

    async def _rows(self, far: str = "") -> tuple[list[Any], dict[int, str]]:
        if far:
            return list(self._remote(far).channels.values()), {}
        if (answer := await self._node.async_slots()) is None:
            raise NetworkError("node_down", self._node.node_name)
        return answer

    async def async_channels(self, far: str = "") -> list[dict[str, Any]]:
        """Osiem miejsc na kanały. Klucza nie ma, jest tylko jego rodzaj. Ze zdalnego tylko odczytane."""
        rows, names = await self._rows(far)
        if far and not rows:
            return []
        shown, closed = channels_of(rows, names)
        by_index = {index: name for name, index in shown.items()}
        found = []
        for index in range(8):
            row = next((item for item in rows if item["index"] == index), {})
            used, setup = row.get("role") in ("PRIMARY", "SECONDARY"), row.get("settings") or {}
            key = base64.b64decode(setup.get("psk") or "")
            found.append(
                {
                    "index": index,
                    "used": used,
                    "main": row.get("role") == "PRIMARY",
                    "name": str(setup.get("name") or ""),
                    "shown": by_index.get(index, ""),
                    "key": ("own" if is_closed(key) else "default" if key else "main" if index else "none") if used else "",
                    "closed": by_index.get(index) in closed,
                    "up": bool(setup.get("uplinkEnabled")),
                    "down": bool(setup.get("downlinkEnabled")),
                    "precision": int((setup.get("moduleSettings") or {}).get("positionPrecision") or 0),
                }
            )
        return found

    async def async_channel(self, index: int, change: dict[str, Any] | None, far: str = "") -> tuple[str, str]:
        """Zapisz kanał albo, bez zmian, wyłącz miejsce. Zwraca nazwę przed i po."""
        rows, _ = await self._rows(far)
        if far and not rows:
            raise NetworkError("mt_read_first")
        row = next((item for item in rows if item["index"] == index), {})
        old = next((name for name, number in self._node.channels.items() if number == index), "")
        used, setup = row.get("role") in ("PRIMARY", "SECONDARY"), row.get("settings") or {}
        if change is None:
            if index == 0:
                raise NetworkError("mt_main")  # bez głównego radio nie działa
            new = {"role": "DISABLED", "name": "", "psk": b"", "up": False, "down": False, "precision": 0}
        else:
            name = str(change.get("name", setup.get("name") or "")).strip()
            if len(name.encode()) > CHANNEL_MAX or "\x00" in name or (not name and index):
                raise NetworkError("bad_value", "name")
            key, kind = base64.b64decode(setup.get("psk") or ""), change.get("key")
            if kind == "own":
                key = mt_opis.key_bytes("secret", change.get("secret"), (16, 32))
            elif kind == "default":
                key = b"\x01"
            elif kind == "none":
                key = b""
            elif not used:
                raise NetworkError("bad_value", "key")
            precision = change.get("precision", (setup.get("moduleSettings") or {}).get("positionPrecision") or 0)
            if not isinstance(precision, int) or not 0 <= precision <= 32:
                raise NetworkError("bad_value", "precision")
            new = {
                "role": "SECONDARY" if index else "PRIMARY",
                "name": name,
                "psk": key,
                "up": bool(change.get("up", setup.get("uplinkEnabled"))),
                "down": bool(change.get("down", setup.get("downlinkEnabled"))),
                "precision": precision,
            }
        if far:
            await self._write_far_channel(index, new, far)
            return "", ""
        if (write := getattr(self._node.client, "async_write_channel", None)) is None:
            raise NetworkError("mt_changed")
        async with self._lock:
            try:
                await write(
                    index,
                    role=new["role"],
                    name=new["name"],
                    psk=new["psk"],
                    uplink_enabled=new["up"],
                    downlink_enabled=new["down"],
                    position_precision=new["precision"],
                )
            except Exception as err:
                raise _reason(err) from None  # opis mógłby zawierać klucz
        await self._node.async_refresh(True)
        return old, next((name for name, number in self._node.channels.items() if number == index), "")

    async def _write_far_channel(self, index: int, new: dict[str, Any], far: str) -> None:
        from google.protobuf.json_format import MessageToDict

        message = self._admin()
        channel = message.set_channel
        channel.index = index
        channel.role = type(channel).DESCRIPTOR.fields_by_name["role"].enum_type.values_by_name[new["role"]].number
        setup = channel.settings
        setup.name, setup.psk = new["name"], new["psk"]
        setup.uplink_enabled, setup.downlink_enabled = new["up"], new["down"]
        setup.module_settings.position_precision = new["precision"]
        async with self._lock:
            await self._ask(message, far=far)
        row = MessageToDict(channel, always_print_fields_with_no_presence=True)
        self._remote(far).channels[index] = {**row, "index": index}

    # ---- ustawienia ----

    def settings(self, far: str = "") -> dict[str, Any]:
        """Opis i obecne wartości wszystkich ustawień, a ze zdalnego węzła odczytanych działów."""
        configs = self._configs(far)
        fields: dict[str, Any] = {}
        values: dict[str, Any] = {}
        for part in configs.values():
            fields |= mt_opis.describe(part)
            values |= mt_opis.values(part)
        if not far:
            return {"fields": fields, "values": values}
        read = self._remote(far).read
        known = {name: value for name, value in values.items() if name.split(".")[0] in read}
        return {"fields": fields, "values": known, "read": read}

    async def async_save(self, changes: dict[str, Any], far: str = "", who: str = "") -> dict[str, Any]:
        """Wyślij zmienione działy. Kilka naraz idzie w jednej paczce, więc węzeł uruchamia się najwyżej raz."""
        async with self._lock:
            configs = self._configs(far)
            sections = {field.name for config in configs.values() for field in config.DESCRIPTOR.fields}
            if not changes or any(name.split(".")[0] not in sections for name in changes):
                raise NetworkError("bad_value")
            if far and any(name.split(".")[0] not in self._remote(far).read for name in changes):
                raise NetworkError("mt_read_first")  # wysłalibyśmy puste pola zamiast jego ustawień
            jobs = []
            for kind, config in configs.items():
                names = {field.name for field in config.DESCRIPTOR.fields}
                mine = {name: value for name, value in changes.items() if name.split(".")[0] in names}
                if not mine:
                    continue
                copy = type(config)()
                copy.CopyFrom(config)
                for section in mt_opis.change(copy, mine):
                    message = self._admin()
                    holder = message.set_config if kind == "config" else message.set_module_config
                    if not hasattr(holder, section):
                        raise NetworkError("mt_changed")
                    getattr(holder, section).CopyFrom(getattr(copy, section))
                    getattr(holder, section).SetInParent()
                    if section == "security" and not copy.security.private_key:
                        # Radio wzięłoby pusty klucz za prośbę o nowy, a znajomi przestaliby nas rozpoznawać
                        raise NetworkError("mt_far_key" if far else "mt_no_key")
                    jobs.append((config, section, getattr(copy, section), message))
            self._keep(far, who, list(changes))
            if len(jobs) > 1:
                await self._ask(self._admin(begin_edit_settings=True), far=far)
            for config, section, made, message in jobs:
                await self._ask(message, far=far)
                # Radio nie ogłasza zmian temu, kto je zrobił. Integracja bierze stąd na przykład liczbę hopów
                getattr(config, section).CopyFrom(made)
            if len(jobs) > 1:
                await self._ask(self._admin(commit_edit_settings=True), far=far)
        await self._store.async_save({"sets": self._sets})
        await self._node.async_refresh(True)
        return self.settings(far)

    async def async_owner(self, name: str, short: str, licensed: bool, unmessagable: bool, far: str = "") -> None:
        """Nazwa długa i krótka."""
        name, short = name.strip(), short.strip()
        if not name or len(name.encode()) > NAME_MAX:
            raise NetworkError("bad_value", "name")
        if not short or len(short.encode()) > SHORT_MAX:
            raise NetworkError("bad_value", "short")
        message = self._admin()
        owner = message.set_owner
        owner.long_name, owner.short_name, owner.is_licensed = name, short, licensed
        if hasattr(owner, "is_unmessagable"):
            owner.is_unmessagable = unmessagable
        async with self._lock:
            await self._ask(message, far=far)
        await self._remember(
            far or self._node.key, longName=name, shortName=short, isLicensed=licensed, isUnmessagable=unmessagable
        )

    async def async_owner_name(self, far: str = "") -> str | None:
        """Nazwa długa i krótka, jak do dziennika zmian."""
        nodes = await self._node.async_nodes()
        user = (nodes.get(int(far or self._node.key, 16)) or {}).get("user") or {}
        return f"{user['longName']} ({user.get('shortName', '')})" if user.get("longName") else None

    async def _remember(self, key: str, **user: Any) -> None:
        """Nazwa w pamięci integracji, bo radio nie ogłasza jej temu, kto ją zmienił."""
        update = getattr(self._inside, "_node_database_update", None)
        me = dict(((await self._node.async_nodes()).get(int(key, 16)) or {}).get("user") or {})
        if update is not None:
            try:
                await update(int(key, 16), user=me | user)
            except Exception as err:  # noqa: BLE001 - węzeł nazwę już ma, więc to nie błąd zapisu
                _LOGGER.debug("Nazwa w pamięci integracji: %s", err)

    async def async_position(self, place: dict[str, Any] | None, far: str = "") -> None:
        """Stała pozycja węzła albo, bez niej, powrót do GPS."""
        if place is None:
            message = self._admin(remove_fixed_position=True)
        else:
            try:
                lat, lon, alt = float(place["lat"]), float(place["lon"]), int(place.get("alt") or 0)
            except (KeyError, TypeError, ValueError, OverflowError):
                raise NetworkError("bad_value", "position") from None
            if not (-90 <= lat <= 90 and -180 <= lon <= 180 and -500 <= alt <= 9000):
                raise NetworkError("bad_value", "position")
            message = self._admin()
            spot = message.set_fixed_position
            spot.latitude_i, spot.longitude_i, spot.altitude = round(lat * 1e7), round(lon * 1e7), alt
            spot.time = int(time.time())
        async with self._lock:
            await self._ask(message, far=far)
            self._configs(far)["config"].position.fixed_position = place is not None

    async def async_text(self, name: str, text: str | None = None, far: str = "") -> str:
        """Gotowe odpowiedzi albo dzwonek. Bez treści tylko odczyt."""
        field, limit = _TEXTS[name]
        async with self._lock:
            if text is None:
                if (far, name) not in self._texts:
                    answer = await self._ask(self._admin(**{f"get_{field}_request": True}), True, far)
                    self._texts[far, name] = str(getattr(answer, f"get_{field}_response", ""))
                return self._texts[far, name]
            if len(text.encode()) > limit:
                raise NetworkError("bad_value", name)
            await self._ask(self._admin(**{f"set_{field}" if name == "canned" else "set_ringtone_message": text}), far=far)
            self._texts[far, name] = text
            return text

    async def async_action(self, name: str, far: str = "") -> None:
        """Ponowne uruchomienie, wyłączenie albo porządki."""
        field, value = _ACTIONS[name]
        async with self._lock:
            await self._ask(self._admin(**{field: value}), far=far)
            if far and name == "reset":
                self._far.pop(far, None)

    # ---- trasa i pytania przez radio ----

    async def async_trace(self, key: str) -> dict[str, Any]:
        """Przez kogo idzie pakiet do węzła i z powrotem, z siłą odbioru każdego odcinka."""
        client, now = self._node.client, time.monotonic()
        if client is None or not self._node.online:
            raise NetworkError("node_down", self._node.node_name)
        if now - self._traced < _PAUSE:
            raise NetworkError("trace_wait")
        self._traced = now
        try:
            got = await client.request_traceroute(int(key, 16))
        except Exception as err:
            raise NetworkError("mt_no_trace", str(err)) from err

        def way(nums: Any, signals: Any, start: str, end: str) -> list[dict[str, Any]]:
            keys = [key_of(num) for num in nums or []]
            values = [*(signals or []), *([_UNKNOWN] * 9)]
            return [{"key": start, "name": self._name(start), "snr": None}] + [
                {"key": item, "name": self._name(item), "snr": None if snr == _UNKNOWN else snr / 4}
                for item, snr in zip([*keys, end], values, strict=False)
            ]

        me, back = self._node.key, got.get("snrBack") or got.get("routeBack")
        return {
            "there": way(got.get("route"), got.get("snrTowards"), me, key),
            # Firmware sprzed 2.5 nie podaje drogi powrotnej
            "back": way(got.get("routeBack"), got.get("snrBack"), key, me) if back else None,
            "at": time.time(),
        }

    def _name(self, key: str) -> str:
        if key == self._node.key:
            return self._node.node_name
        return str((self._node.contact(key) or {}).get("adv_name") or ("?" if key == "ffffffff" else f"!{key}"))

    async def async_ask(self, key: str, what: str) -> None:
        """Poproś węzeł o pozycję albo stan. Odpowiedź integracja zapisuje sama."""
        client = self._node.client
        if client is None or not self._node.online:
            raise NetworkError("node_down", self._node.node_name)
        try:
            if what == "position":
                await client.request_position(int(key, 16))
            else:
                await client.request_telemetry(int(key, 16), "device_metrics")
        except Exception as err:
            raise NetworkError("mt_no_answer", str(err)) from err
        await self._node.async_refresh(True)

    # ---- zestawy ustawień ----

    def _keep(self, far: str, who: str, what: list[str], known: dict[str, list[Any]] | None = None) -> None:
        """Dziennik zmian: stan sprzed zapisu, kto i co zmienił."""
        old = self._sets.get(far, [])
        if joins(next((row for row in old if row.get("auto")), None), who, what, known):
            return
        row = self._snapshot("", far) | {"auto": True, "by": who}
        note(row, what, known)
        gone = [item["id"] for item in old if item.get("auto")][LOGGED - 1 :]
        self._sets[far] = [row, *(item for item in old if item["id"] not in gone)]

    async def async_note(self, who: str, name: str, before: Any, after: Any, far: str = "") -> None:
        """Dopisz do dziennika udaną zmianę spoza zwykłych ustawień: nazwę, pozycję albo kanał."""
        if before == after is not None:
            return
        self._keep(far, who, [], {name: [before, after]})
        await self._store.async_save({"sets": self._sets})

    def _snapshot(self, name: str, far: str) -> dict[str, Any]:
        """Wartości bez haseł i kluczy."""
        data = self.settings(far)
        skip = {row["id"] for rows in data["fields"].values() for row in rows if row.get("secret") or row.get("fixed")}
        values = {key: value for key, value in data["values"].items() if key not in skip}
        for rows in data["fields"].values():
            for row in rows:
                # Lista z hasłem w środku też nie trafia do pliku
                if any(item.get("secret") for item in row.get("fields", [])):
                    values.pop(row["id"], None)
        return {"id": uuid.uuid4().hex[:8], "name": name, "at": time.time(), "values": values}

    async def async_sets(self, action: str = "list", ident: str = "", name: str = "", far: str = "") -> list[dict[str, Any]]:
        """Zestawy: lista, zapis obecnych ustawień, zmiana nazwy i usunięcie. Porównuje i przywraca przeglądarka."""
        rows = self._sets.setdefault(far, [])
        name = " ".join(name.split())[:40]
        if action == "add":
            if len([row for row in rows if not row.get("auto")]) >= _KEPT:
                raise NetworkError("set_full")
            if not name:
                raise NetworkError("bad_value", "name")
            new = self._snapshot(name, far)
            if not new["values"]:
                raise NetworkError("mt_read_first")
            rows.insert(0, new)
        elif action == "remove":
            self._sets[far] = [row for row in rows if row["id"] != ident]
        elif action == "rename" and name:
            for row in rows:
                if row["id"] == ident:
                    row["name"] = name
                    for key in ("auto", "by", "what", "last", "known"):
                        row.pop(key, None)
        if action != "list":
            await self._store.async_save({"sets": self._sets})
        rows = self._sets[far]
        later = [self._snapshot("", far)["values"], *(row["values"] for row in rows)]
        return [
            {
                **{key: value for key, value in row.items() if key not in ("what", "last", "known")},
                "changes": changes(row, after) if row.get("auto") else [],
            }
            for row, after in zip(rows, later, strict=False)
            if not empty(row, after)
        ]

    def backup_due(self, mine: Callable[[str], bool] | None = None) -> dict[str, bool]:
        """Kopia ustawień dopiero powstanie."""
        return {"node": False, "relays": False}
