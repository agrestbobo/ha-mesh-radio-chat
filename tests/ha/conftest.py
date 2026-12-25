"""Prawdziwy Home Assistant z MeshCore na niby. Nic nie wychodzi w radio."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockModule, mock_integration

# Wczytane przed startem, inaczej Home Assistant weźmie pusty pakiet z biblioteki testowej
import custom_components.mesh_radio_chat  # noqa: F401
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import SupportsResponse
from homeassistant.setup import async_setup_component

KEY = "abcdefabcdef"


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations):
    return


@pytest.fixture
async def radio(hass):
    """Akcje i zdarzenia takie jak w meshcore-ha 3.0."""
    mock_integration(hass, MockModule("meshcore"))
    entry = MockConfigEntry(domain="meshcore", title="WEZEL", data={"name": "WEZEL"}, state=ConfigEntryState.LOADED)
    entry.add_to_hass(hass)
    sent = []

    names = hass.data["test_channels"] = ["Public", "Rodzina", "#okolica"]

    async def channels(call):
        return {"channels": [{"channel_idx": i, "channel_name": name} for i, name in enumerate(names)]}

    async def contacts(call):
        return {"contacts": [{"public_key": KEY + "0" * 52, "adv_name": "Kolega", "type": 1, "added_to_node": True}]}

    async def send(call):
        sent.append(dict(call.data))
        data = {"entry_id": entry.entry_id, "message_type": "channel", "send_id": f"s{len(sent)}"}
        data |= {"channel_idx": call.data["channel_idx"], "message": call.data["message"]}
        hass.bus.async_fire("meshcore_message_sent", data)

    only = SupportsResponse.ONLY
    hass.services.async_register("meshcore", "get_channels", channels, supports_response=only)
    hass.services.async_register("meshcore", "get_contacts", contacts, supports_response=only)
    hass.services.async_register("meshcore", "send_channel_message", send)
    return entry, sent


@pytest.fixture
async def chat(hass, radio):
    """Uruchomiony czat."""
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(domain="mesh_radio_chat", title="WEZEL", data={"node": radio[0].entry_id})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry
