"""Sterowanie domem przez bota: czego dotyczy czynność, wykonanie i sprawdzenie skutku."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
import logging
import re
from typing import Any

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

_LOGGER = logging.getLogger(__name__)
_WAIT = 10  # tyle sekund urządzenie ma na zmianę stanu
_MOST = 2000  # więcej encji naraz to już nie jest zwykły skrypt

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
    "done": ("uruchomione", "started"),
    "sent": ("wysłano polecenie", "command sent"),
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
_STARTED = {"scene", "script", "automation", "button", "input_button"}  # nie mają stanu „udało się”
_LONG = {"script", "automation"}  # mogą trwać minutami, więc nie czekamy na koniec
# Czujnik drzwi ma stan „on”, a człowiek chce przeczytać „otwarte”
_OPENS = {"door", "garage_door", "gate", "window", "opening", "lock"}
_CHECK = {
    "confirmed": ("potwierdzone", "confirmed"),
    "unconfirmed": ("brak potwierdzenia", "not confirmed"),
    "same": ("bez zmian", "no change"),
}
_MANY_ON = {"climate", "water_heater", "media_player"}  # włączone to np. „heat” albo „playing”


def word(state: str, polish: bool) -> str:
    """Stan zrozumiały dla człowieka."""
    return STATES[state][0 if polish else 1] if state in STATES else state


def describe(value: str, device_class: str | None, polish: bool) -> str:
    """Stan słowami, z uwzględnieniem rodzaju czujnika."""
    if value in ("unknown", "unavailable"):
        return "brak danych" if polish else "no data"
    if device_class in _OPENS and value in ("on", "off"):
        value = "open" if value == "on" else "closed"
    return word(value, polish)


def state_word(state: State | None, polish: bool) -> str:
    """Obecny stan encji słowami."""
    if state is None:
        return describe("unknown", None, polish)
    return describe(str(state.state), state.attributes.get("device_class"), polish)


def expected(action: dict[str, str]) -> tuple[str, ...]:
    """Stany potwierdzające czynność. Pusto, gdy nie ma jak jej potwierdzić."""
    return () if action["entity"].partition(".")[0] in _STARTED else EXPECTED.get(action["service"], ())


def _orders(config: Any) -> set[str]:
    """Nazwy akcji zapisane w skrypcie albo automatyzacji, np. „lock.unlock”."""
    if isinstance(config, dict):
        names = {str(config[key]) for key in ("action", "service") if isinstance(config.get(key), str)}
        return names.union(*(_orders(item) for item in config.values()))
    return set().union(*(_orders(item) for item in config)) if isinstance(config, list | tuple) else set()


def deeds(hass: HomeAssistant, entities: set[str]) -> tuple[list[str], bool]:
    """Co robią skrypty i automatyzacje z zamkami, alarmem i bramami, także gdy cel wylicza szablon.

    Drugie: czy jest tam akcja, której nazwy nie znamy, bo też powstaje z szablonu.
    """
    found, hidden = set(), False
    for entity in entities:
        domain = entity.partition(".")[0]
        component = hass.data.get(domain) if domain in ("script", "automation") else None
        item = component.get_entity(entity) if component else None
        for name in _orders(getattr(item, "raw_config", None)):
            kind, _, service = name.partition(".")
            if not re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", name):
                hidden = True
            elif kind == "lock":
                found.add("lock" if service == "lock" else "unlock")
            elif kind == "alarm_control_panel":
                found.add("disarm" if service == "alarm_disarm" else "arm")
            elif kind == "cover":
                found.add("cover")
    return sorted(found), hidden


def _placed(hass: HomeAssistant, areas: set[str], floors: set[str], labels: set[str]) -> tuple[set[str], set[str]]:
    """Encje i urządzenia z obszarów, pięter i etykiet."""
    registry, devices, places = er.async_get(hass), dr.async_get(hass), ar.async_get(hass)
    for floor in floors:
        areas |= {area.id for area in ar.async_entries_for_floor(places, floor)}
    for label in labels:
        areas |= {area.id for area in ar.async_entries_for_label(places, label)}
    found = {entry.entity_id for area in areas for entry in er.async_entries_for_area(registry, area)}
    found |= {entry.entity_id for label in labels for entry in er.async_entries_for_label(registry, label)}
    inside = {device.id for area in areas for device in dr.async_entries_for_area(devices, area)}
    inside |= {device.id for label in labels for device in dr.async_entries_for_label(devices, label)}
    return found, inside


def _inside(hass: HomeAssistant, entity: str) -> set[str] | None:
    """Encje używane przez skrypt, scenę, automatyzację albo grupę. None = to nie jest nic złożonego."""
    domain = entity.partition(".")[0]
    if domain == "scene":
        from homeassistant.components.homeassistant.scene import entities_in_scene

        state = hass.states.get(entity)
        listed = state.attributes.get("entity_id") if state else None
        return set(entities_in_scene(hass, entity)) | set(listed if isinstance(listed, list | tuple) else ())
    if domain not in ("script", "automation"):
        state = hass.states.get(entity)
        listed = state.attributes.get("entity_id") if state else None
        return set(listed) if isinstance(listed, list | tuple) else None

    if domain == "script":
        from homeassistant.components import script as part
    else:
        from homeassistant.components import automation as part

    def used(what: str) -> set[str]:
        return set(getattr(part, f"{what}_in_{domain}")(hass, entity))

    found = used("entities")
    registry = er.async_get(hass)

    def of_devices(devices: set[str]) -> set[str]:
        return {
            entry.entity_id
            for device in devices
            for entry in er.async_entries_for_device(registry, device, include_disabled_entities=False)
        }

    found |= of_devices(used("devices"))
    component = hass.data.get(domain)
    item = component.get_entity(entity) if component else None
    orders = _orders(getattr(item, "raw_config", None))
    # Skrypt uruchomiony swoją nazwą, np. „action: script.brama”
    found |= {name for name in orders if name.startswith("script.") and hass.states.get(name)}
    entities, devices = _placed(hass, used("areas"), used("floors"), used("labels"))
    placed = entities | of_devices(devices)
    kinds = {name.partition(".")[0] for name in orders}
    if (
        orders
        and "homeassistant" not in kinds
        and all(re.fullmatch(r"[a-z0-9_]+\.[a-z0-9_]+", name) for name in orders)
    ):
        # „Włącz światła w salonie” nie rusza zamka w tym samym obszarze
        placed = {name for name in placed if name.partition(".")[0] in kinds}
    return found | placed


def contents(hass: HomeAssistant, entity: str) -> tuple[set[str], bool]:
    """Wszystko, czego dotknie czynność, i czy udało się zajrzeć do środka."""
    seen, queue, clear = {entity}, [entity], True
    while queue:
        item = queue.pop()
        inside = _inside(hass, item)
        if inside is not None and not inside - {item}:
            clear = False  # np. encja wyliczana szablonem
        queue += [found for found in inside or () if found not in seen]
        seen |= inside or set()
        if len(seen) > _MOST:
            raise ValueError(f"{entity}: za dużo encji")
    return seen, clear


async def _call(hass: HomeAssistant, action: dict[str, str]) -> bool:
    """Wydaj polecenie. False = Home Assistant go nie przyjął."""
    entity, service = action["entity"], action["service"]
    domain = entity.partition(".")[0]
    state = hass.states.get(entity)
    if state is None or state.state == "unavailable":
        return False
    try:
        async with asyncio.timeout(_WAIT):
            await hass.services.async_call(domain, service, {"entity_id": entity}, blocking=domain not in _LONG)
    except Exception as err:  # noqa: BLE001 - nadawca ma dostać odpowiedź także wtedy, gdy się nie uda
        _LOGGER.warning("Bot: %s %s: %s", service, entity, err)
        return False
    return True


async def _until(seconds: float, ready: Callable[[], bool]) -> bool:
    """Poczekaj, aż warunek się spełni, ale nie dłużej niż podany czas."""
    for _ in range(max(1, round(seconds * 4))):
        if ready():
            return True
        await asyncio.sleep(0.25)
    return ready()


async def act(
    hass: HomeAssistant, action: dict[str, str], check: dict[str, Any] | None, polish: bool
) -> tuple[str, str]:
    """Wykonaj i sprawdź skutek. Zwraca rodzaj wyniku i słowa do odpowiedzi."""
    if check:
        return await _checked(hass, action, check, polish)
    if not await _call(hass, action):
        return "failed", word("failed", polish)
    entity, service = action["entity"], action["service"]
    domain, good = entity.partition(".")[0], expected(action)
    if not good:
        kind = "done" if domain in _STARTED else "sent"
        return kind, word(kind, polish)
    seen = ""

    def ready() -> bool:
        nonlocal seen
        state = hass.states.get(entity)
        if state is None:
            return False
        if state.state in good:
            seen = str(state.state)
        elif domain in _MANY_ON and service == "turn_on" and state.state not in ("off", "unavailable", "unknown"):
            seen = "on"
        return bool(seen)

    if await _until(_WAIT, ready):
        return "ok", word(seen, polish)
    return "failed", word("failed", polish)


async def _checked(hass: HomeAssistant, action: dict[str, str], check: dict[str, Any], polish: bool) -> tuple[str, str]:
    """O skutku decyduje inna encja, np. czujnik otwarcia bramy."""

    def reached() -> bool:
        state = hass.states.get(check["entity"])
        return state is not None and str(state.state).lower() == check["state"].lower()

    before = reached()
    if before and check["skip"]:
        # Impuls na otwartą bramę by ją zamknął
        return "same", f"{_CHECK['same'][0 if polish else 1]}: {state_word(hass.states.get(check['entity']), polish)}"
    if not await _call(hass, action):
        return "failed", word("failed", polish)
    if before:
        # Oczekiwany stan był już wcześniej, więc niczego nie potwierdza. Impuls mógł nawet zadziałać odwrotnie
        await _until(check["wait"], lambda: not reached())
        kind = "same" if reached() else "unconfirmed"
    else:
        kind = "confirmed" if await _until(check["wait"], reached) else "unconfirmed"
    now = state_word(hass.states.get(check["entity"]), polish)
    return kind, f"{_CHECK[kind][0 if polish else 1]}: {now}"


def example(hass: HomeAssistant, action: dict[str, str], check: dict[str, Any] | None, polish: bool) -> str:
    """Wynik do podglądu odpowiedzi."""
    if check:
        state = hass.states.get(check["entity"])
        kind = state.attributes.get("device_class") if state else None
        return f"{_CHECK['confirmed'][0 if polish else 1]}: {describe(check['state'], kind, polish)}"
    good = expected(action)
    return word(good[0] if good else "done" if action["entity"].partition(".")[0] in _STARTED else "sent", polish)
