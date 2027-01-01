"""Pomiary węzła i przekaźnika: które encje integracji MeshCore pokazać. Czat niczego dodatkowo nie nadaje."""

from __future__ import annotations

import re
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er

# Dział, pomiar, możliwe nazwy w integracji MeshCore, rodzaj: gauge = wprost, count = licznik na godzinę,
# share = jaka część odebranych, air = minuty nadawania albo odbioru jako procent czasu
_ROWS = (
    ("power", "voltage", ("battery_voltage", "bat"), "gauge"),
    ("power", "level", ("battery_percentage",), "gauge"),
    ("radio", "noise", ("noise_floor",), "gauge"),
    ("radio", "snr", ("last_snr",), "gauge"),
    ("radio", "rssi", ("last_rssi",), "gauge"),
    ("traffic", "received", ("nb_recv",), "count"),
    ("traffic", "sent", ("nb_sent",), "count"),
    ("traffic", "errors", ("recv_errors",), "share"),
    ("traffic", "repeats", ("flood_dups",), "count"),
    ("traffic", "rx_time", ("rx_airtime",), "air"),
    ("traffic", "tx_time", ("tx_airtime", "airtime"), "air"),
    ("traffic", "queue", ("tx_queue_len",), "gauge"),
    ("work", "uptime", ("uptime",), "gauge"),
    ("work", "contacts", ("node_count",), "gauge"),
)
# Te same pomiary w integracji Meshtastic. Nazwa encji kończy się numerem węzła i jednym z tych słów
_MESHTASTIC = (
    ("power", "voltage", "device_voltage", "gauge"),
    ("power", "level", "device_battery_level", "gauge"),
    ("radio", "busy", "device_channel_utilization", "gauge"),
    ("radio", "air", "device_airtime", "gauge"),
    ("radio", "noise", "stats_noise_floor", "gauge"),
    ("traffic", "received", "stats_packets_rx", "count"),
    ("traffic", "sent", "stats_packets_tx", "count"),
    ("traffic", "bad", "stats_packets_rx_bad", "count"),
    ("env", "temperature", "environment_temperature", "gauge"),
    ("env", "humidity", "environment_relative_humidity", "gauge"),
    ("env", "pressure", "environment_barometric_pressure", "gauge"),
    ("work", "uptime", "device_uptime", "gauge"),
    ("work", "nodes", "stats_nodes_online", "gauge"),
)
# I w integracji MeshCom, według końcówki numeru encji
_MESHCOM = (
    ("power", "voltage", "battery_voltage", "gauge"),
    ("power", "level", "battery", "gauge"),
    ("radio", "snr", "last_snr", "gauge"),
    ("radio", "rssi", "last_rssi", "gauge"),
    ("radio", "busy", "channel_rx", "gauge"),
    ("radio", "air", "channel_tx", "gauge"),
    ("traffic", "received", "messages_received", "count"),
    ("traffic", "sent", "messages_sent", "count"),
    ("traffic", "queue", "tx_queue", "gauge"),
    ("env", "temperature", "temperature_1", "gauge"),
    ("env", "humidity", "humidity", "gauge"),
    ("env", "pressure", "pressure_qnh", "gauge"),
    ("work", "nodes", "stations_heard", "gauge"),
)
_ORDER = ("power", "radio", "traffic", "env", "work")
# Czujniki podłączone do płytki przychodzą jako telemetria: kanał i rodzaj według Cayenne LPP
_SENSORS = {
    "temperature": "temperature",
    "humidity": "humidity",
    "relative_humidity": "humidity",
    "barometer": "pressure",
    "barometric_pressure": "pressure",
    "pressure": "pressure",
    "gas_resistance": "gas",
}


@callback
def async_mesh_measures(hass: HomeAssistant, entry_id: str, number: int) -> dict[str, Any]:
    """Encje własnego węzła Meshtastic w działach."""
    known = {
        entity.unique_id.partition(f"_{number}_")[2]: entity.entity_id
        for entity in er.async_entries_for_config_entry(er.async_get(hass), entry_id)
        if entity.domain == "sensor" and not entity.disabled_by and hass.states.get(entity.entity_id) is not None
    }
    return {"groups": _grouped(_MESHTASTIC, known), "uptime": known.get("device_uptime")}


@callback
def async_ham_measures(hass: HomeAssistant, entry_id: str) -> dict[str, Any]:
    """Encje własnego węzła MeshCom. Encje stacji i węzłów zdalnych mają w numerze znak, więc odpadają."""
    known = {}
    for entity in er.async_entries_for_config_entry(er.async_get(hass), entry_id):
        found = re.fullmatch(r"[0-9a-f]{6}_([a-z0-9_]+)", entity.unique_id)
        if found and entity.domain == "sensor" and not entity.disabled_by and hass.states.get(entity.entity_id):
            known[found[1]] = entity.entity_id
    return {"groups": _grouped(_MESHCOM, known), "uptime": None}


def _grouped(rows: tuple[tuple[str, str, str, str], ...], known: dict[str, str]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {}
    for group, ident, name, kind in rows:
        if name in known:
            groups.setdefault(group, []).append({"id": ident, "entity": known[name], "kind": kind})
    return [{"id": group, "rows": groups[group]} for group in _ORDER if group in groups]


@callback
def async_measures(hass: HomeAssistant, entry_id: str, tag: str, relay: str = "") -> dict[str, Any]:
    """Encje w działach. Wyłączonych i nieobecnych nie ma na liście."""
    start = f"{entry_id}_repeater_{relay}" if relay else f"{entry_id}_"
    known: dict[str, str] = {}
    sensors: list[tuple[str, str]] = []
    for entity in er.async_entries_for_config_entry(er.async_get(hass), entry_id):
        if entity.domain != "sensor" or entity.disabled_by or hass.states.get(entity.entity_id) is None:
            continue
        name = entity.unique_id.removeprefix(f"{entry_id}_")
        if found := re.fullmatch(r"([0-9a-f]{6,64})_(\d+)_(\w+?)_telemetry", name):
            # Napięcie z telemetrii to ta sama bateria, co wyżej
            if found[1].startswith((relay or tag)[:6]) and found[3] in _SENSORS:
                sensors.append((_SENSORS[found[3]], entity.entity_id))
            continue
        if entity.unique_id.startswith(start) and (relay or not name.startswith(("repeater_", "client_"))):
            rest = entity.unique_id.removeprefix(start).lstrip("_") if relay else name
            # Na początku bywa reszta klucza, a na końcu jego skrót
            rest = re.sub(r"^[0-9a-f]*_(?=[a-z])", "", rest) if relay and re.match(r"^[0-9a-f]+_", rest) else rest
            known.setdefault(re.sub(r"_[0-9a-f]{6,12}$", "", rest), entity.entity_id)
    groups: dict[str, list[dict[str, Any]]] = {}
    for group, ident, names, kind in _ROWS:
        if (entity_id := next((known[name] for name in names if name in known), None)) is None:
            continue
        row = {"id": ident, "entity": entity_id, "kind": kind}
        if kind == "share":
            if "nb_recv" not in known:
                continue
            row["with"] = known["nb_recv"]
        groups.setdefault(group, []).append(row)
    for kind, entity_id in sorted(sensors):
        # Temperatura samej płytki węzła mówi o jego zasilaniu, a nie o pogodzie
        alone = not relay and {name for name, _ in sensors} == {"temperature"}
        groups.setdefault("power" if alone else "env", []).append({"id": kind, "entity": entity_id, "kind": "gauge"})
    return {
        "groups": [{"id": group, "rows": groups[group]} for group in _ORDER if group in groups],
        "uptime": known.get("uptime"),
    }
