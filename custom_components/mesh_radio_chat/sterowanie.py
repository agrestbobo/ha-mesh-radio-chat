"""Sterowanie domem przez bota: czego dotyczy czynność, wykonanie i sprawdzenie skutku."""

from __future__ import annotations

import asyncio
import logging

from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)
_WAIT = 10  # tyle sekund urządzenie ma na zmianę stanu
_DEPTH = 5  # skrypt może uruchamiać scenę, a ona kolejną

# Stan w odpowiedzi: po polsku i po angielsku
STATES = {
    "on": ("włączone", "on"),
    "off": ("wyłączone", "off"),
    "open": ("otwarte", "open"),
    "opening": ("otwiera się", "opening"),
    "closed": ("zamknięte", "closed"),
    "closing": ("zamyka się", "closing"),
    "locked": ("zamknięte na klucz", "locked"),
    "locking": ("zamyka się", "locking"),
    "unlocked": ("otwarte", "unlocked"),
    "unlocking": ("otwiera się", "unlocking"),
    "armed_home": ("uzbrojony, w domu", "armed home"),
    "armed_away": ("uzbrojony", "armed away"),
    "armed_night": ("uzbrojony na noc", "armed night"),
    "arming": ("uzbraja się", "arming"),
    "disarmed": ("rozbrojony", "disarmed"),
    "done": ("wykonane", "done"),
    "failed": ("nie udało się", "failed"),
}
# Stany, które potwierdzają czynność. Pierwszy służy do podglądu odpowiedzi
EXPECTED = {
    "turn_on": ("on",),
    "turn_off": ("off",),
    "open_cover": ("open", "opening"),
    "close_cover": ("closed", "closing"),
    "open_valve": ("open", "opening"),
    "close_valve": ("closed", "closing"),
    "lock": ("locked", "locking"),
    "unlock": ("unlocked", "unlocking"),
    "open": ("open", "opening", "unlocked"),
    "alarm_arm_home": ("armed_home", "arming"),
    "alarm_arm_away": ("armed_away", "arming"),
    "alarm_arm_night": ("armed_night", "arming"),
    "alarm_disarm": ("disarmed",),
}
_NO_STATE = {"scene", "script"}  # po włączeniu nie zostają „włączone”
_MANY_ON = {"climate", "water_heater", "media_player"}  # włączone to np. „heat” albo „playing”


def word(state: str, polish: bool) -> str:
    """Stan zrozumiały dla człowieka."""
    return STATES[state][0 if polish else 1] if state in STATES else state


def expected(action: dict[str, str]) -> tuple[str, ...]:
    """Stany potwierdzające czynność. Pusto, gdy nie ma jak jej potwierdzić."""
    return () if action["entity"].partition(".")[0] in _NO_STATE else EXPECTED.get(action["service"], ())


def _inside(hass: HomeAssistant, entity: str) -> set[str] | None:
    """Encje używane przez skrypt, scenę, automatyzację albo grupę. None = to nie jest nic złożonego."""
    domain = entity.partition(".")[0]
    devices: list[str] = []
    if domain == "script":
        from homeassistant.components import script

        found = set(script.entities_in_script(hass, entity))
        devices = script.devices_in_script(hass, entity)
    elif domain == "automation":
        from homeassistant.components import automation

        found = set(automation.entities_in_automation(hass, entity))
        devices = automation.devices_in_automation(hass, entity)
    elif domain == "scene":
        from homeassistant.components.homeassistant.scene import entities_in_scene

        state = hass.states.get(entity)
        listed = state.attributes.get("entity_id") if state else None
        found = set(entities_in_scene(hass, entity)) | set(listed if isinstance(listed, list | tuple) else ())
    else:
        state = hass.states.get(entity)
        listed = state.attributes.get("entity_id") if state else None
        return set(listed) if isinstance(listed, list | tuple) else None
    registry = er.async_get(hass)
    for device in devices:
        found |= {entry.entity_id for entry in er.async_entries_for_device(registry, device)}
    return found


def contents(hass: HomeAssistant, entity: str) -> tuple[set[str], bool]:
    """Wszystko, czego dotknie czynność, i czy udało się zajrzeć do środka."""
    seen, queue, clear = {entity}, [entity], True
    for _ in range(_DEPTH):
        following: list[str] = []
        for item in queue:
            inside = _inside(hass, item)
            if inside is not None and not inside - {item}:
                clear = False  # np. encja wyliczana szablonem
            following += [found for found in inside or () if found not in seen]
            seen |= inside or set()
        if not (queue := following):
            break
    return seen, clear


async def act(hass: HomeAssistant, action: dict[str, str]) -> str:
    """Wykonaj i sprawdź, czy urządzenie naprawdę zmieniło stan."""
    entity, service = action["entity"], action["service"]
    domain = entity.partition(".")[0]
    state = hass.states.get(entity)
    if state is None or state.state == "unavailable":
        return "failed"
    try:
        async with asyncio.timeout(_WAIT):
            await hass.services.async_call(domain, service, {"entity_id": entity}, blocking=True)
    except Exception as err:  # noqa: BLE001 - nadawca ma dostać odpowiedź także wtedy, gdy się nie uda
        _LOGGER.warning("Bot: %s %s: %s", service, entity, err)
        return "failed"
    if not (good := expected(action)):
        return "done"
    for _ in range(round(_WAIT * 4)):
        state = hass.states.get(entity)
        if state is not None:
            if state.state in good:
                return str(state.state)
            if domain in _MANY_ON and service == "turn_on" and state.state not in ("off", "unavailable", "unknown"):
                return "on"
        await asyncio.sleep(0.25)
    return "failed"
