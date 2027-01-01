"""Które integracje Home Assistanta czat umie obsłużyć i jak z ich wpisu zrobić węzeł."""

from __future__ import annotations

from homeassistant.core import HomeAssistant

from .meshcom import Meshcom
from .meshcore import MeshCore
from .meshtastic import Meshtastic
from .podstawa import RadioNode

# Nowa sieć to jeden wiersz tutaj i jej własny moduł
ADAPTERS: dict[str, type[RadioNode]] = {kind.net.domain: kind for kind in (MeshCore, Meshtastic, Meshcom)}


def nodes_of(hass: HomeAssistant) -> dict[str, str]:
    """Węzły do wyboru: wpis integracji i nazwa. Sieć dopisana dopiero, gdy jest ich więcej niż jedna."""
    found = [
        (kind, entry)
        for domain, kind in ADAPTERS.items()
        for entry in hass.config_entries.async_entries(domain)
        if entry.disabled_by is None
    ]
    many = len({kind.net.code for kind, _ in found}) > 1
    return {entry.entry_id: f"{entry.title} ({kind.net.name})" if many else entry.title for kind, entry in found}


def make_node(hass: HomeAssistant, entry_id: str) -> RadioNode:
    """Węzeł właściwej sieci. Usunięty wpis mógł być tylko w MeshCore, bo od niego czat zaczynał."""
    entry = hass.config_entries.async_get_entry(entry_id)
    return ADAPTERS.get(entry.domain if entry else "", MeshCore)(hass, entry_id)
