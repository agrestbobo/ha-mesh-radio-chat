"""Ustawienia Meshtastic odczytane z opisu protokołu, który ma w sobie oficjalna integracja.

Dzięki temu nowe ustawienie firmware pojawia się samo, gdy integracja je pozna. Bez zależności od Home Assistanta
i bez wczytywania plików integracji: wszystko jest dostępne z samej wiadomości protobuf.
"""

from __future__ import annotations

import base64
import binascii
from collections.abc import Iterator
import ipaddress
import math
from typing import Any

from .podstawa import NetworkError

# Długości, których radio nie przekroczy. Dłuższy napis odrzuciłoby bez wyjaśnienia
LIMITS = {
    "device.tzdef": 64,
    "network.wifi_ssid": 32,
    "network.wifi_psk": 64,
    "network.ntp_server": 32,
    "network.rsyslog_server": 32,
    "mqtt.address": 63,
    "mqtt.username": 63,
    "mqtt.password": 31,
    "mqtt.root": 31,
    "detection_sensor.name": 19,
    "statusmessage.node_status": 79,
    "mesh_beacon.broadcast_message": 60,
}
COUNTS = {"security.admin_key": 3, "lora.ignore_incoming": 3, "remote_hardware.available_pins": 4}
FIXED = {"security.public_key"}  # radio liczy go samo z klucza prywatnego
HIDDEN = {"security.private_key"}  # nie pokazujemy i nie zmieniamy, tylko mówimy, że jest
_FLAGS = {"position.position_flags", "network.enabled_protocols", "mesh_beacon.flags"}
_ADDRESS = "network.ipv4_config."
_BOOL, _TEXT, _MESSAGE, _BYTES, _ENUM = 8, 9, 11, 12, 14
_FLOATS = (1, 2)
_SIZES = {5: (-(2**31), 2**31 - 1), 15: (-(2**31), 2**31 - 1), 13: (0, 2**32 - 1), 7: (0, 2**32 - 1)}


def _about(options: Any) -> Any:
    """Opis z rozszerzenia protokołu: nazwa, granice, jednostka. None, gdy go nie ma."""
    return next((value for field, value in options.ListFields() if field.name.endswith("_metadata")), None)


def _options(kind: Any) -> list[dict[str, Any]]:
    rows = []
    for item in kind.values:
        about = _about(item.GetOptions())
        row = {"id": item.name, "label": getattr(about, "label", "") or item.name}
        if text := getattr(about, "description", ""):
            row["help"] = text
        if item.GetOptions().deprecated:
            row["old"] = True
        rows.append(row)
    return rows


def _flags(field: Any) -> list[dict[str, Any]]:
    """Nazwy kolejnych bitów leżą obok pola, w tej samej wiadomości."""
    kind = next((item for item in field.containing_type.enum_types if "Flags" in item.name), None)
    return [] if kind is None else [{**row, "bit": kind.values_by_name[row["id"]].number} for row in _options(kind)]


def _leaves(kind: Any, start: str) -> Iterator[tuple[str, Any]]:
    """Pola bez wycofanych, także z części zagnieżdżonych."""
    for field in kind.fields:
        name = f"{start}{field.name}"
        if field.GetOptions().deprecated:
            continue
        if field.type == _MESSAGE and not field.is_repeated:
            yield from _leaves(field.message_type, f"{name}.")
        else:
            yield name, field


def _kind(name: str, field: Any) -> str:
    if name.startswith(_ADDRESS):
        return "ip"
    if name in _FLAGS:
        return "flags"
    if field.type in _FLOATS:
        return "float"
    return {_BOOL: "bool", _TEXT: "text", _MESSAGE: "rows", _BYTES: "bytes", _ENUM: "enum"}.get(field.type, "int")


def _describe(name: str, field: Any) -> dict[str, Any]:
    about, kind = _about(field.GetOptions()), _kind(name, field)
    row: dict[str, Any] = {"id": name, "kind": kind}
    for key, source in (("label", "label"), ("help", "description"), ("unit", "unit"), ("since", "since_firmware")):
        if value := getattr(about, source, None):
            row[key] = str(value)
    for key, source in (("min", "min_value"), ("max", "max_value")):
        if about is not None and about.HasField(source):
            row[key] = getattr(about, source)
    if name in LIMITS:
        row["size"] = LIMITS[name]
    if getattr(about, "sensitive", False) or name in HIDDEN:
        row["secret"] = True
    if name in FIXED or name in HIDDEN:
        row["fixed"] = True
    if getattr(about, "diy_only", False):
        row["diy"] = True
    if kind == "enum":
        row["options"] = _options(field.enum_type)
    if kind == "flags":
        row["options"] = [item for item in _flags(field) if item["bit"]]
    if field.is_repeated:
        row["many"] = COUNTS.get(name, 8)
    if kind == "rows":
        row["fields"] = [_describe(f"{name}.{item.name}", item) for item in field.message_type.fields]
    return row


def describe(message: Any) -> dict[str, list[dict[str, Any]]]:
    """Działy z opisem pól, w kolejności z protokołu."""
    found = {}
    for field in message.DESCRIPTOR.fields:
        if field.type == _MESSAGE and not field.GetOptions().deprecated:
            found[field.name] = [_describe(name, item) for name, item in _leaves(field.message_type, f"{field.name}.")]
    return found


def _plain(name: str, field: Any, value: Any) -> Any:
    """Wartość dla przeglądarki. Z hasła i klucza prywatnego zostaje tylko to, czy jest."""
    about = _about(field.GetOptions())
    if getattr(about, "sensitive", False) or name in HIDDEN:
        return bool(value)
    kind = _kind(name, field)
    if kind == "ip":
        return str(ipaddress.IPv4Address(value.to_bytes(4, "little"))) if value else ""
    if kind == "bytes":
        return base64.b64encode(value).decode()
    if kind == "enum":
        known = field.enum_type.values_by_number.get(value)
        return known.name if known else str(value)
    if kind == "rows":
        return {item.name: _plain(f"{name}.{item.name}", item, getattr(value, item.name)) for item in value.DESCRIPTOR.fields}
    return round(value, 6) if kind == "float" else value


def _holder(message: Any, name: str) -> tuple[Any, str]:
    *path, last = name.split(".")
    for part in path:
        message = getattr(message, part)
    return message, last


def values(message: Any) -> dict[str, Any]:
    """Obecne wartości wszystkich pól."""
    found = {}
    for section in message.DESCRIPTOR.fields:
        if section.type != _MESSAGE or section.GetOptions().deprecated:
            continue
        for name, field in _leaves(section.message_type, f"{section.name}."):
            holder, last = _holder(message, name)
            value = getattr(holder, last)
            found[name] = [_plain(name, field, item) for item in value] if field.is_repeated else _plain(name, field, value)
    return found


def _wrong(name: str) -> NetworkError:
    return NetworkError("bad_value", name)  # bez wartości, bo mogła być hasłem


def _number(name: str, field: Any, value: Any) -> int | float:
    if isinstance(value, bool) or not isinstance(value, int | float) or not math.isfinite(value):
        raise _wrong(name)
    about = _about(field.GetOptions())
    low, high = _SIZES.get(field.type, (0, 2**64 - 1))
    if about is not None:
        low = about.min_value if about.HasField("min_value") else low
        high = about.max_value if about.HasField("max_value") else high
    if field.type in _FLOATS:
        return float(value)
    # Zero znaczy „domyślnie”, także przy interwałach z granicą
    if value != int(value) or not (value == 0 or low <= value <= high):
        raise _wrong(name)
    return int(value)


def _value(name: str, field: Any, value: Any) -> Any:
    """Sprawdź i zamień na to, co rozumie protobuf."""
    kind = _kind(name, field)
    if kind == "bool":
        if not isinstance(value, bool):
            raise _wrong(name)
        return value
    if kind == "enum":
        if value not in field.enum_type.values_by_name:
            raise _wrong(name)
        return field.enum_type.values_by_name[value].number
    if kind == "ip":
        try:
            return int.from_bytes(ipaddress.IPv4Address(value or "0.0.0.0").packed, "little")
        except ValueError as err:
            raise _wrong(name) from err
    if kind == "text":
        if not isinstance(value, str) or len(value.encode()) > LIMITS.get(name, 200) or "\x00" in value:
            raise _wrong(name)
        return value
    if kind == "bytes":
        return key_bytes(name, value, (32,))
    return _number(name, field, value)


def key_bytes(name: str, value: Any, sizes: tuple[int, ...]) -> bytes:
    """Klucz w zapisie base64. Bez „from”, bo opis błędu mógłby zawierać klucz."""
    try:
        key = base64.b64decode(str(value).strip(), validate=True)
    except (binascii.Error, ValueError):
        raise _wrong(name) from None
    if len(key) not in sizes:
        raise _wrong(name)
    return key


def change(message: Any, changes: dict[str, Any]) -> list[str]:
    """Wpisz zmiany do kopii ustawień. Zwraca działy, które trzeba wysłać."""
    known = {
        name: field
        for section in message.DESCRIPTOR.fields
        if section.type == _MESSAGE and not section.GetOptions().deprecated
        for name, field in _leaves(section.message_type, f"{section.name}.")
    }
    touched: dict[str, None] = {}
    for name, value in changes.items():
        if (field := known.get(name)) is None or name in FIXED or name in HIDDEN:
            raise _wrong(name)
        holder, last = _holder(message, name)
        if not field.is_repeated:
            setattr(holder, last, _value(name, field, value))
        else:
            if not isinstance(value, list) or len(value) > COUNTS.get(name, 8):
                raise _wrong(name)
            _fill(name, field, getattr(holder, last), value)
        touched[name.split(".")[0]] = None
    return list(touched)


def _fill(name: str, field: Any, place: Any, rows: list[Any]) -> None:
    if field.type != _MESSAGE:
        made = [_value(name, field, item) for item in rows]
        del place[:]
        place.extend(made)
        return
    fields = {item.name: item for item in field.message_type.fields}
    made = []
    for row in rows:
        if not isinstance(row, dict) or set(row) - set(fields):
            raise _wrong(name)
        made.append({key: _value(f"{name}.{key}", fields[key], item) for key, item in row.items()})
    del place[:]
    for row in made:
        place.add(**row)
