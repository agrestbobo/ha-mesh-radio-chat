"""Prawdziwy Home Assistant z MeshCore na niby. Nic nie wychodzi w radio."""

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockModule, mock_integration

# Wczytane przed startem, inaczej Home Assistant weźmie pusty pakiet z biblioteki testowej
import custom_components.mesh_radio_chat  # noqa: F401
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import SupportsResponse
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component

KEY = "abcdefabcdef"
RELAY = "aa11" + "0" * 60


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
        person = {"public_key": KEY + "0" * 52, "adv_name": "Kolega", "type": 1, "added_to_node": True}
        return {"contacts": [person, {"public_key": RELAY, "adv_name": "Wieża", "type": 2, "added_to_node": True}]}

    async def send(call):
        sent.append(dict(call.data))
        data = {"entry_id": entry.entry_id, "message_type": "channel", "send_id": f"s{len(sent)}"}
        data |= {"channel_idx": call.data["channel_idx"], "message": call.data["message"]}
        hass.bus.async_fire("meshcore_message_sent", data)

    # Polecenia węzła i przekaźnika. Odpowiedź przekaźnika przychodzi jako wiadomość prywatna
    commands = hass.data["test_commands"] = []
    answers = hass.data["test_answers"] = {
        "send_appstart": {"name": "NOWY WEZEL", "tx_power": 16, "max_tx_power": 22, "public_key": "c" * 64},
        "send_device_query": {"model": "Heltec", "ver": "1.19", "max_contacts": 350, "ble_pin": 123456},
        "get_time": {"time": 1},
        "get_autoadd_config": {"config": 5},
    }

    async def execute(call):
        command = call.data["command"]
        commands.append(command)
        if command.startswith("send_cmd("):
            text = answers.get(command.split(", ", 1)[1].strip(')"'))
            if text is not None:
                reply = {"entry_id": entry.entry_id, "message_type": "direct", "pubkey_prefix": RELAY[:12]}
                hass.bus.async_fire("meshcore_message", {**reply, "message": text})
            return {"expected_ack": "00"}
        return answers.get(command.split(" ")[0].split("(")[0], {"event": "command_ok"})

    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={("meshcore", f"{entry.entry_id}_repeater_{RELAY[:12]}")},
        name="Wieża",
    )
    assert device
    hass.services.async_register("meshcore", "execute_command", execute, supports_response=SupportsResponse.OPTIONAL)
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
