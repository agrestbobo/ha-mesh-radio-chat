"""Węzeł Meshtastic obok MeshCore w prawdziwym Home Assistancie. Radio jest na niby."""

import asyncio
import types

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry, MockModule, mock_integration

from homeassistant.config_entries import ConfigEntryState
from homeassistant.setup import async_setup_component

from test_integracja import ask

ME, ALA = 0xA1B2C3D4, 0xBEEF


class Client:
    """Tyle z klienta oficjalnej integracji, ile używa czat."""

    def __init__(self, hass, entry_id):
        self.hass, self.entry_id, self.number, self.links = hass, entry_id, 100, []
        self.connection_state, self.sent = "connected", []

    async def async_get_channels(self):
        return [{"index": 0, "role": "PRIMARY", "settings": {"name": "", "psk": "AQ=="}}]

    async def async_get_channel_ids(self):
        return {0: "LongFast"}

    async def async_get_all_nodes(self):
        return {
            ME: {"num": ME, "user": {"longName": "Baza", "shortName": "BAZA"}},
            ALA: {"num": ALA, "user": {"longName": "Ala", "shortName": "ALA"}},
        }

    def get_own_node(self):
        return {"num": ME, "user": {"longName": "Baza", "shortName": "BAZA"}}

    def add_connection_state_listener(self, listener):
        self.links.append(listener)
        return lambda: self.links.remove(listener)

    def new_packet_id(self):
        self.number += 1
        return self.number

    async def send_text(self, text, destination_id="^all", *, packet_id, channel_index=None, accept_repeat=False, **more):
        self.sent.append(text)
        where = {"node": None, "channel": channel_index} if channel_index is not None else {"node": destination_id}
        data = {"from": ME, "to": where, "message": text}
        event = {"config_entry_id": self.entry_id, "node": ME, "data": data, "message_id": packet_id}
        self.hass.bus.async_fire("meshtastic_api_text_message_out", event)
        await asyncio.sleep(0)
        return True

    async def send_text_with_ack(self, *args, **more):
        raise AssertionError


@pytest.fixture
async def mesh(hass, radio):
    """Czat z dwoma węzłami: MeshCore i Meshtastic."""
    mock_integration(hass, MockModule("meshtastic"))
    entry = MockConfigEntry(
        domain="meshtastic", title="Baza", unique_id=str(ME), data={}, state=ConfigEntryState.LOADED
    )
    entry.add_to_hass(hass)
    client = Client(hass, entry.entry_id)
    entry.runtime_data = types.SimpleNamespace(client=client)
    assert await async_setup_component(hass, "http", {})
    chat = MockConfigEntry(domain="mesh_radio_chat", title="x", data={"nodes": [radio[0].entry_id, entry.entry_id]})
    chat.add_to_hass(hass)
    assert await hass.config_entries.async_setup(chat.entry_id)
    await hass.async_block_till_done()
    return entry, client, chat


async def test_talking(hass, mesh, hass_ws_client):
    entry, client, chat = mesh
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id({"type": "mesh_radio_chat/subscribe"})
    assert (await admin.receive_json())["success"]
    state = (await admin.receive_json())["event"]
    assert [(node["net"], node["name"], node["online"]) for node in state["nodes"]][1] == ("mt", "Baza", True)
    assert "mt:c:LongFast" in [conv["id"] for conv in state["convs"]]

    data = {"from": ALA, "from_long_name": "Ala", "to": {"node": None, "channel": 0}, "message": "hej", "hops_away": 1}
    event = {"config_entry_id": entry.entry_id, "node": ALA, "data": data, "message_id": 7}
    hass.bus.async_fire("meshtastic_api_text_message", event)
    await hass.async_block_till_done()
    found = (await ask(admin, "messages", conv="mt:c:LongFast"))["result"]["messages"]
    assert [(msg["s"], msg["m"], msg["e"]) for msg in found] == [("Ala", "hej", 7)]

    sent = await ask(admin, "send", conv="mt:c:LongFast", text="cześć", reply=found[0]["i"])
    assert sent["success"], sent
    assert (await ask(admin, "send", conv="mt:d:0000beef", text="prywatnie"))["success"]
    await asyncio.sleep(0.1)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert client.sent == ["cześć", "prywatnie"]
    mine = (await ask(admin, "messages", conv="mt:c:LongFast"))["result"]["messages"][-1]
    assert (mine["x"], mine["re"]["m"]) == ({"heard": True, "end": True}, "hej")
    direct = (await ask(admin, "messages", conv="mt:d:0000beef"))["result"]["messages"][-1]
    assert direct["x"] == {"ack": True, "end": True}


async def test_node_page(hass, mesh, hass_ws_client):
    _, _, chat = mesh
    admin = await hass_ws_client(hass)
    node = {"node": "a1b2c3d4"}
    info = (await ask(admin, "node_info", **node))["result"]
    assert (info["net"], info["name"], info["nodes"]) == ("mt", "Baza", 1)
    assert [row["name"] for row in (await ask(admin, "mt_nodes", **node))["result"]] == ["Ala"]
    assert (await ask(admin, "mt_channels", **node))["result"][0]["shown"] == "LongFast"
    # Tej integracji brakuje wnętrza, więc ustawienia mówią to wprost, a narzędzia MeshCore nie dotykają tego węzła
    assert (await ask(admin, "mt_settings", **node))["error"]["code"] == "mt_changed"
    assert (await ask(admin, "mt_nodes"))["error"]["code"] == "not_here"
    assert (await ask(admin, "backup", **node))["error"]["code"] == "not_here"
    assert (await ask(admin, "measures", **node))["result"]["groups"] == []
    assert await hass.config_entries.async_unload(chat.entry_id)


async def test_integration_reloads(hass, mesh):
    """Po przeładowaniu integracja ma nowego klienta. Czat to zauważa."""
    entry, client, _ = mesh
    station = hass.data["mesh_radio_chat"].stations["a1b2c3d4"]
    entry.mock_state(hass, ConfigEntryState.SETUP_RETRY)
    assert (station.node.online, client.links) == (False, [])
    fresh = Client(hass, entry.entry_id)
    entry.runtime_data = types.SimpleNamespace(client=fresh)
    entry.mock_state(hass, ConfigEntryState.LOADED)
    assert (station.node.online, len(fresh.links)) == (True, 1)
