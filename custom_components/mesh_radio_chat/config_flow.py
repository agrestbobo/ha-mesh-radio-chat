"""Dodawanie czatu: wybór węzła MeshCore."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import (
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
)

from .const import CONF_NODE, DOMAIN, NETWORK_MESHCORE


class MeshRadioChatConfigFlow(ConfigFlow, domain=DOMAIN):
    """Jedyne pytanie: który węzeł."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Wybierz węzeł z integracji MeshCore."""
        nodes = {
            entry.entry_id: entry.title
            for entry in self.hass.config_entries.async_entries(NETWORK_MESHCORE)
            if entry.disabled_by is None
        }
        if not nodes:
            return self.async_abort(reason="no_meshcore")
        if user_input is not None:
            return self.async_create_entry(title=nodes[user_input[CONF_NODE]], data=user_input)
        options = [SelectOptionDict(value=key, label=title) for key, title in nodes.items()]
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_NODE, default=next(iter(nodes))): SelectSelector(
                        SelectSelectorConfig(options=options)
                    )
                }
            ),
        )
