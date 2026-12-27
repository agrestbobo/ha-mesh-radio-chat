"""Mesh Radio Chat + Bot: czat radiowy w Home Assistancie (projekt nieoficjalny)."""

from __future__ import annotations

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service import async_register_admin_service
from homeassistant.helpers.typing import ConfigType

from .chat import Chat
from .const import CONF_NODE, CONF_NODES, DOMAIN
from .meshcore import MeshCore
from .panel import async_hide_panel, async_setup_panel, async_show_panel
from .stan import METER
from .zasob import async_add_resource, async_remove_resource

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Zarejestruj to, co wspólne."""
    await async_setup_panel(hass)

    async def import_history(call: ServiceCall) -> ServiceResponse:
        chat: Chat | None = hass.data.get(DOMAIN)
        if chat is None:
            raise ServiceValidationError("Czat radiowy nie jest uruchomiony")
        return {"dodane": await chat.async_import(call.data["encje"])}

    async_register_admin_service(
        hass,
        DOMAIN,
        "importuj_historie",
        import_history,
        schema=vol.Schema({vol.Required("encje"): cv.entity_ids}),
        supports_response=SupportsResponse.OPTIONAL,
    )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Uruchom czat dla wybranych węzłów."""
    # Do wersji 0.1.2 był tylko jeden węzeł
    nodes = entry.data.get(CONF_NODES) or [entry.data[CONF_NODE]]
    chat = Chat(hass, [MeshCore(hass, node) for node in nodes])
    await METER.setup(hass, METER.run(chat.async_start()))
    hass.data[DOMAIN] = chat
    await async_show_panel(hass)
    await async_add_resource(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Zatrzymaj czat. Historia zostaje."""
    async_hide_panel(hass)
    chat: Chat = hass.data.pop(DOMAIN)
    await chat.async_stop()
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Karty nie mają już czego pokazać. Historia zostaje."""
    await async_remove_resource(hass)
