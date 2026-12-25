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

from .const import CONF_NODE, CONF_NODES, DOMAIN, NETWORK_MESHCORE


class MeshRadioChatConfigFlow(ConfigFlow, domain=DOMAIN):
    """Jedyne pytanie: które węzły."""

    VERSION = 1

    def _nodes(self) -> dict[str, str]:
        return {
            entry.entry_id: entry.title
            for entry in self.hass.config_entries.async_entries(NETWORK_MESHCORE)
            if entry.disabled_by is None
        }

    def _form(self, step: str, nodes: dict[str, str], chosen: list[str], errors: dict[str, str]) -> ConfigFlowResult:
        options = [SelectOptionDict(value=key, label=title) for key, title in nodes.items()]
        selector = SelectSelector(SelectSelectorConfig(options=options, multiple=True))
        schema = vol.Schema({vol.Required(CONF_NODES, default=chosen): selector})
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors)

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Wybierz węzły z integracji MeshCore."""
        nodes = self._nodes()
        if not nodes:
            return self.async_abort(reason="no_meshcore")
        chosen = (user_input or {}).get(CONF_NODES, [])
        if chosen:
            return self.async_create_entry(title=", ".join(nodes[key] for key in chosen), data={CONF_NODES: chosen})
        errors = {} if user_input is None else {CONF_NODES: "no_choice"}
        return self._form("user", nodes, [next(iter(nodes))], errors)

    async def async_step_reconfigure(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Dodaj albo odłącz węzeł. Historia zostaje."""
        entry = self._get_reconfigure_entry()
        nodes = self._nodes()
        chosen = (user_input or {}).get(CONF_NODES, [])
        if chosen:
            title = ", ".join(nodes[key] for key in chosen)
            return self.async_update_reload_and_abort(entry, title=title, data={CONF_NODES: chosen})
        old = [key for key in entry.data.get(CONF_NODES) or [entry.data[CONF_NODE]] if key in nodes]
        errors = {} if user_input is None else {CONF_NODES: "no_choice"}
        return self._form("reconfigure", nodes, old, errors)
