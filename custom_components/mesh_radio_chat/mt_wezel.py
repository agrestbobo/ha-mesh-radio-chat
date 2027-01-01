"""Zarządzanie własnym węzłem Meshtastic: stan, lista węzłów, kanały i wszystkie ustawienia.

Zapis ustawień idzie przez wnętrze oficjalnej integracji, bo jej akcje go nie mają. Gdy po aktualizacji
czegoś zabraknie, te działy to powiedzą, a rozmowy działają dalej.
"""

from __future__ import annotations

import asyncio
import base64
from collections.abc import Callable
import logging
import time
from typing import Any

from . import mt_opis, odleglosc
from .meshtastic import Meshtastic, channels_of, is_closed, key_of
from .podstawa import NetworkError, Plain

_LOGGER = logging.getLogger(__name__)
NAME_MAX, SHORT_MAX, CHANNEL_MAX = 39, 4, 11  # bajtów
_TEXTS = {"canned": ("canned_message_module_messages", 200), "ringtone": ("ringtone", 230)}
_ACTIONS = {  # nazwa w panelu: pole polecenia i wartość
    "reboot": ("reboot_seconds", 5),
    "shutdown": ("shutdown_seconds", 5),
    "forget_nodes": ("nodedb_reset", True),
    "reset": ("factory_reset_config", 1),
}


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
        self._texts: dict[str, str] = {}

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

    def _configs(self) -> dict[str, Any]:
        """Ustawienia główne i modułów, tak jak trzyma je integracja."""
        inside = self._inside
        found = {"config": inside.connected_node_local_config(), "modules": inside.connected_node_module_config()}
        if None in found.values():
            raise NetworkError("node_down", self._node.node_name)
        return found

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

    async def _ask(self, message: Any, answer: bool = False) -> Any:
        try:
            packet = await self._inside.send_admin_message_await_response(
                node=None, message=message, expect_response=answer
            )
        except NetworkError:
            raise
        except Exception as err:
            raise _reason(err) from None  # „from err” wpisałoby do dziennika treść polecenia
        if packet is None:
            raise NetworkError("mt_no_answer")
        return getattr(packet, "app_payload", None)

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

    def nodes(self) -> list[dict[str, Any]]:
        """Wszystkie węzły, które radio zna."""
        if (client := self._node.client) is None:
            raise NetworkError("node_down", self._node.node_name)
        rows, me = [], self._node.place
        for number, info in client.get_nodes_view().items():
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
                raise NetworkError("mt_changed")
            try:
                await run(number, **value)
            except Exception as err:
                raise _reason(err) from err

    # ---- kanały ----

    def _rows(self) -> tuple[list[dict[str, Any]], dict[int, str]]:
        client = self._node.client
        if client is None or not self._node.online or not (answer := client.get_channels()):
            raise NetworkError("node_down", self._node.node_name)
        return answer

    def channels(self) -> list[dict[str, Any]]:
        """Osiem miejsc na kanały. Klucza nie ma, jest tylko jego rodzaj."""
        rows, names = self._rows()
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

    async def async_channel(self, index: int, change: dict[str, Any] | None) -> tuple[str, str]:
        """Zapisz kanał albo, bez zmian, wyłącz miejsce. Zwraca nazwę przed i po."""
        rows, _ = self._rows()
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

    # ---- ustawienia ----

    def settings(self) -> dict[str, Any]:
        """Opis i obecne wartości wszystkich ustawień."""
        configs = self._configs()
        fields: dict[str, Any] = {}
        values: dict[str, Any] = {}
        for part in configs.values():
            fields |= mt_opis.describe(part)
            values |= mt_opis.values(part)
        return {"fields": fields, "values": values}

    async def async_save(self, changes: dict[str, Any]) -> dict[str, Any]:
        """Wyślij zmienione działy. Kilka naraz idzie w jednej paczce, więc węzeł uruchamia się najwyżej raz."""
        async with self._lock:
            configs = self._configs()
            sections = {field.name for config in configs.values() for field in config.DESCRIPTOR.fields}
            if not changes or any(name.split(".")[0] not in sections for name in changes):
                raise NetworkError("bad_value")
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
                        raise NetworkError("mt_no_key")
                    jobs.append((config, section, getattr(copy, section), message))
            if len(jobs) > 1:
                await self._ask(self._admin(begin_edit_settings=True))
            for config, section, made, message in jobs:
                await self._ask(message)
                # Radio nie ogłasza zmian temu, kto je zrobił. Integracja bierze stąd na przykład liczbę hopów
                getattr(config, section).CopyFrom(made)
            if len(jobs) > 1:
                await self._ask(self._admin(commit_edit_settings=True))
        await self._node.async_refresh(True)
        return self.settings()

    async def async_owner(self, name: str, short: str, licensed: bool, unmessagable: bool) -> None:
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
            await self._ask(message)
        await self._remember(longName=name, shortName=short, isLicensed=licensed, isUnmessagable=unmessagable)

    async def _remember(self, **user: Any) -> None:
        """Nazwa w pamięci integracji, bo radio nie ogłasza jej temu, kto ją zmienił."""
        update = getattr(self._inside, "_node_database_update", None)
        me = dict((self._node.client.get_own_node() or {}).get("user") or {})
        if update is not None:
            try:
                await update(int(self._node.key, 16), user=me | user)
            except Exception as err:  # noqa: BLE001 - węzeł nazwę już ma, więc to nie błąd zapisu
                _LOGGER.debug("Nazwa w pamięci integracji: %s", err)

    async def async_position(self, place: dict[str, Any] | None) -> None:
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
            await self._ask(message)
            self._configs()["config"].position.fixed_position = place is not None

    async def async_text(self, name: str, text: str | None = None) -> str:
        """Gotowe odpowiedzi albo dzwonek. Bez treści tylko odczyt."""
        field, limit = _TEXTS[name]
        async with self._lock:
            if text is None:
                if name not in self._texts:
                    answer = await self._ask(self._admin(**{f"get_{field}_request": True}), True)
                    self._texts[name] = str(getattr(answer, f"get_{field}_response", ""))
                return self._texts[name]
            if len(text.encode()) > limit:
                raise NetworkError("bad_value", name)
            await self._ask(self._admin(**{f"set_{field}" if name == "canned" else "set_ringtone_message": text}))
            self._texts[name] = text
            return text

    async def async_action(self, name: str) -> None:
        """Ponowne uruchomienie, wyłączenie albo porządki."""
        field, value = _ACTIONS[name]
        async with self._lock:
            await self._ask(self._admin(**{field: value}))

    def backup_due(self, mine: Callable[[str], bool] | None = None) -> dict[str, bool]:
        """Kopia ustawień dopiero powstanie."""
        return {"node": False, "relays": False}
