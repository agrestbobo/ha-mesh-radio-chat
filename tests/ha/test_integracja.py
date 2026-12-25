"""Uruchomienie, uprawnienia i wysyłka przez prawdziwe połączenie przeglądarki."""

from homeassistant import config_entries


async def ask(client, name, **data):
    await client.send_json_auto_id({"type": f"mesh_radio_chat/{name}", **data})
    while (answer := await client.receive_json())["type"] == "event":
        pass
    return answer


async def test_adding(hass, radio):
    flow = await hass.config_entries.flow.async_init("mesh_radio_chat", context={"source": config_entries.SOURCE_USER})
    assert flow["type"] == "form"
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {"node": radio[0].entry_id})
    await hass.async_block_till_done()
    assert done["type"] == "create_entry"
    assert "mesh-radio-chat" in hass.data["frontend_panels"]


async def test_adding_without_meshcore(hass):
    flow = await hass.config_entries.flow.async_init("mesh_radio_chat", context={"source": config_entries.SOURCE_USER})
    assert (flow["type"], flow["reason"]) == ("abort", "no_meshcore")


async def test_chat(hass, chat, radio, hass_ws_client, hass_read_only_access_token, hass_read_only_user):
    admin = await hass_ws_client(hass)
    user = await hass_ws_client(hass, hass_read_only_access_token)
    await admin.send_json_auto_id({"type": "mesh_radio_chat/subscribe"})
    assert (await admin.receive_json())["success"]
    state = (await admin.receive_json())["event"]
    assert [conv["name"] for conv in state["convs"]] == ["Public", "Rodzina", "#okolica"]
    assert state["user"]["admin"]

    refused = await ask(user, "send", conv="mc:c:Rodzina", text="hej")
    assert refused["error"]["code"] == "not_allowed"
    for name, data in (
        ("accounts", {}),
        ("people", {}),
        ("settings", {"settings": {}}),
        ("delete", {"ids": ["x"]}),
        ("node", {"action": "advert"}),
    ):
        assert (await ask(user, name, **data))["error"]["code"] == "unauthorized", name

    accounts = {hass_read_only_user.id: {"channels": ["Rodzina"], "signature": "Ala:"}}
    saved = await ask(admin, "settings", settings={"accounts": accounts, "regions": {"Rodzina": "okolica"}})
    assert saved["success"]
    assert (await ask(user, "send", conv="mc:c:Rodzina", text="hej"))["success"]
    assert [(item["message"], item["scope"]) for item in radio[1]] == [("Ala: hej", "#okolica")]
    assert (await ask(user, "send", conv="mc:c:Rodzina", text="a" * 160))["error"]["code"] == "too_long"
    assert len(radio[1]) == 1

    direct = {
        "entry_id": radio[0].entry_id,
        "message_type": "direct",
        "pubkey_prefix": "abcdefabcdef",
        "message": "tajne",
    }
    hass.bus.async_fire("meshcore_message", direct)
    hass.bus.async_fire("meshcore_message", {**direct, "entry_id": "inny-wezel", "message": "nie nasze"})
    await hass.async_block_till_done()
    found = await ask(admin, "messages", conv="mc:d:abcdefabcdef")
    assert [msg["m"] for msg in found["result"]["messages"]] == ["tajne"]
    assert (await ask(user, "messages", conv="mc:d:abcdefabcdef"))["result"]["messages"] == []
    assert (await ask(user, "search", text="tajne"))["result"] == []
    people = (await ask(admin, "people"))["result"]
    assert people == [{"key": "abcdefabcdef", "name": "Kolega", "added": True}]
    assert (await ask(admin, "radio", hours=24))["result"] == []


async def test_files_and_unloading(hass, chat, hass_client):
    client = await hass_client()
    for name in ("panel", "karty", "rozmowa", "ustawienia", "wspolne", "ikonki"):
        assert (await client.get(f"/mesh_radio_chat_files/{name}.js")).status == 200
    assert await hass.config_entries.async_unload(chat.entry_id)
    assert "mesh-radio-chat" not in hass.data["frontend_panels"]
    assert await hass.config_entries.async_setup(chat.entry_id)


async def test_import(hass, chat):
    items = [{"t": "2099-01-01T10:00:00+01:00", "k": "channel", "n": "Rodzina", "s": "Ktoś", "m": "stara"}]
    hass.states.async_set("sensor.dawny", "x", {"wiadomosci": items})
    for expected in (1, 0):
        answer = await hass.services.async_call(
            "mesh_radio_chat", "importuj_historie", {"encje": ["sensor.dawny"]}, blocking=True, return_response=True
        )
        assert answer == {"dodane": expected}
