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
from .kolejka import AUTOMATION, PLACES
from .panel import async_hide_panel, async_setup_panel, async_show_panel
from .stan import METER
from .wezly import make_node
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
    _register_queue(hass)
    return True


def _register_queue(hass: HomeAssistant) -> None:
    """Akcje dla innych integracji i automatyzacji. Opis: docs/kolejka.md."""

    def chat() -> Chat:
        if (found := hass.data.get(DOMAIN)) is None:
            raise ServiceValidationError("Mesh Radio Chat is not running")
        return found

    def kind_of(data: dict[str, str]) -> str:
        return f"{data['source']}:{data.get('kind') or 'message'}" if data.get("source") else AUTOMATION

    async def send(call: ServiceCall) -> ServiceResponse:
        data = call.data
        more = {key: data[key] for key in ("expires", "ref", "network", "channel", "person", "region") if key in data}
        return chat().outbox.add(kind_of(data), data["message"], **more)

    async def register(call: ServiceCall) -> ServiceResponse:
        data = call.data
        return {"allowed": await chat().async_register(data["source"], data["name"], data["kinds"])}

    async def cancel(call: ServiceCall) -> ServiceResponse:
        return {"cancelled": chat().outbox.cancel(call.data["id"])}

    word = vol.All(cv.string, vol.Match(r"^[a-z0-9_]{1,40}$"))
    actions = {
        "send_message": (
            send,
            {
                vol.Required("message"): vol.All(cv.string, vol.Length(min=1, max=500)),
                vol.Optional("source"): word,
                vol.Optional("kind"): word,
                vol.Optional("network"): vol.In(("meshcore", "meshtastic", "meshcom")),
                vol.Exclusive("channel", "target"): vol.All(cv.string, vol.Length(max=80)),
                vol.Exclusive("person", "target"): vol.All(cv.string, vol.Length(max=80)),
                vol.Optional("region"): vol.All(cv.string, vol.Length(max=40)),
                vol.Optional("expires"): vol.Coerce(int),
                vol.Optional("ref"): vol.All(cv.string, vol.Length(max=60)),
            },
        ),
        "register_messages": (
            register,
            {
                vol.Required("source"): word,
                vol.Required("name"): cv.string,
                vol.Required("kinds"): {
                    word: vol.Any(cv.string, {vol.Required("name"): cv.string, vol.Optional("place"): vol.In(PLACES)})
                },
            },
        ),
        "cancel_message": (cancel, {vol.Required("id"): cv.string}),
    }
    for name, (run, schema) in actions.items():
        # Zwykłe konto ominęłoby tędy dostęp do kanałów, więc ręcznie tylko administrator
        async_register_admin_service(
            hass, DOMAIN, name, run, schema=vol.Schema(schema), supports_response=SupportsResponse.OPTIONAL
        )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Uruchom czat dla wybranych węzłów."""
    # Do wersji 0.1.2 był tylko jeden węzeł
    nodes = entry.data.get(CONF_NODES) or [entry.data[CONF_NODE]]
    chat = Chat(hass, [make_node(hass, node) for node in nodes])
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
