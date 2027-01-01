"""Czat z prawdziwą integracją MeshCom. Węzła nie ma: pakiety podajemy sami i nic nie wychodzi w radio."""

import json

from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.meshcom.aiomeshcom.webapi import MeshComWebClient

from .conftest import INCOMING_MESSAGE, OWN_POSITION, datagram, inject

NODE = {"node": "qx1yz-12"}


async def ask(client, command, **data):
    await client.send_json_auto_id({"type": f"mesh_radio_chat/{command}", **data})
    return await client.receive_json()


@pytest.fixture
async def talk(hass, init_integration):
    """Czat na węźle QX1YZ-12. Węzeł odpowiada na każdą oddaną wiadomość tak jak prawdziwy."""
    entry, sent = init_integration, []
    inject(entry, OWN_POSITION)

    def send(host, data):
        message = json.loads(data)
        sent.append(message)
        number = f"63CF32{0xE0 + len(sent):02X}"
        text = message["msg"] + ("" if message["dst"] in ("*", "262") else "{724")
        own = datagram(src_type="node", type="msg", src="QX1YZ-12", dst=message["dst"], msg=text, msg_id=number, firmware="4.40", fw_sub="a", rssi=0, snr=0, hw_id=12, lora_mod=8, max_hop=4)  # fmt: skip
        hass.loop.call_soon(inject, entry, own)

    entry.runtime_data.hub.send = send
    assert await async_setup_component(hass, "http", {})
    chat = MockConfigEntry(domain="mesh_radio_chat", title="x", data={"nodes": [entry.entry_id]})
    chat.add_to_hass(hass)
    assert await hass.config_entries.async_setup(chat.entry_id)
    await hass.async_block_till_done()
    return entry, sent, hass.data["mesh_radio_chat"]


async def test_talking(hass, talk, hass_ws_client):
    entry, sent, chat = talk
    admin = await hass_ws_client(hass)
    station = chat.stations["qx1yz-12"]
    assert (station.node.online, station.node.place) == (True, (50.5, 9.0))
    assert "262" in station.node.channels

    inject(entry, INCOMING_MESSAGE)
    await hass.async_block_till_done()
    found = (await ask(admin, "messages", conv="cm:c:262"))["result"]["messages"]
    assert [(row["s"], row["m"], row["h"]) for row in found] == [("TST1-12", "Hallo <b>Welt</b>", 1)]

    answer = await ask(admin, "send", conv="cm:c:262", text="cześć")
    assert answer["success"], answer
    answer = await ask(admin, "send", conv="cm:d:tst1-12", text="prywatnie")
    assert answer["success"], answer
    assert [(row["dst"], row["msg"]) for row in sent] == [("262", "cześć"), ("TST1-12", "prywatnie")]

    # Powtórzona przez inną stację wraca do integracji jako własna wiadomość usłyszana z powrotem
    back = datagram(src_type="lora", type="msg", src="QX1YZ-12,TST2-12", dst="262", msg="cześć", msg_id="63CF32E1", firmware=40, fw_sub="a", rssi=-90, snr=3, hw_id=3, lora_mod=8, max_hop=3)  # fmt: skip
    inject(entry, back)
    ack = datagram(src_type="lora", type="msg", src="TST1-12", dst="QX1YZ-12", msg="QX1YZ-12 :ack724", msg_id="43758258", firmware=40, fw_sub="a", rssi=-92, snr=10, hw_id=3, lora_mod=8, max_hop=4)  # fmt: skip
    inject(entry, ack)
    await hass.async_block_till_done()
    group = (await ask(admin, "messages", conv="cm:c:262"))["result"]["messages"]
    assert (len(group), group[-1]["x"]["heard"]) == (2, True)
    direct = (await ask(admin, "messages", conv="cm:d:tst1-12"))["result"]["messages"]
    assert (len(direct), direct[-1]["x"]["ack"]) == (1, True)


async def test_rules_of_the_integration(hass, talk, hass_ws_client):
    """Wyłącznik nadawania w MeshCom zatrzymuje też czat."""
    entry, sent, _ = talk
    entry.runtime_data.node.sending_enabled = False
    admin = await hass_ws_client(hass)
    assert (await ask(admin, "send", conv="cm:c:262", text="nie"))["error"]["code"] == "cm_off"
    assert sent == []


async def test_node_page(hass, talk, hass_ws_client):
    """Ustawienia idą przez prawdziwego klienta strony, tylko bez sieci."""
    entry, _, _ = talk
    asked, values = [], {"txpower": "22", "setgrc": "262;0;0;0;0;0;"}

    class Client(MeshComWebClient):
        async def _get(self, path, token=None, **more):
            asked.append(path)
            name, _, text = path.partition("?")[2].partition("=")
            if path.startswith("/setparam"):
                values[name] = text
            known = name in values
            return (200 if known else 422), json.dumps({"returncode": 0 if known else 2, name: values.get(name, "")}), None

    entry.runtime_data.web.client = Client(None, "192.168.1.50", None)
    admin = await hass_ws_client(hass)
    info = (await ask(admin, "node_info", **NODE))["result"]
    assert (info["net"], info["name"], info["battery"]) == ("cm", "QX1YZ-12", 96)
    data = (await ask(admin, "mt_settings", **NODE))["result"]
    assert data["values"] == {"radio.txpower": 22, "groups.setgrc": [262]}
    answer = await ask(admin, "mt_settings", changes={"radio.txpower": 14}, **NODE)
    assert answer["result"]["values"]["radio.txpower"] == 14
    assert asked[-1] == "/setparam/?txpower=14"
    (row,) = (await ask(admin, "mt_sets", **NODE))["result"]
    assert row["changes"] == [{"name": "radio.txpower", "before": 22, "after": 14}]
    assert (await ask(admin, "mt_channels", **NODE))["error"]["code"] == "not_here"
    assert (await ask(admin, "measures", **NODE))["success"]
    assert not [path for path in asked if "pwd" in path or "ssid" in path]
