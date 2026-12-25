"""Uruchomienie, uprawnienia i wysyłka przez prawdziwe połączenie przeglądarki."""

from datetime import timedelta

from pytest_homeassistant_custom_component.common import async_fire_time_changed

from homeassistant import config_entries
from homeassistant.core import Context
from homeassistant.util import dt as dt_util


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


async def test_channels_arriving_late(hass, chat, radio, hass_ws_client):
    """Tuż po starcie MeshCore zna tylko część kanałów."""
    names = hass.data["test_channels"]
    data = hass.data["mesh_radio_chat"]
    names.append("#pozny")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done()
    assert data.node.channels["#pozny"] == 3
    # Kanał, którego jeszcze nie było: wysyłka sprawdza go od razu
    names.append("#nowszy")
    admin = await hass_ws_client(hass)
    assert (await ask(admin, "send", conv="mc:c:#nowszy", text="hej"))["success"]
    assert radio[1][-1]["channel_idx"] == 4
    assert (await ask(admin, "send", conv="mc:c:#brak", text="hej"))["error"]["code"] == "no_channel"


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


async def test_phone(hass, chat, radio, hass_read_only_user, hass_admin_user):
    """Powiadomienie tylko dla uprawnionych, odpowiedź zawsze w imieniu właściciela telefonu."""
    phone = []

    async def notify(call):
        phone.append((call.service, dict(call.data)))

    for name in ("mobile_app_ala", "mobile_app_admin"):
        hass.services.async_register("notify", name, notify)
    service = hass.data["mesh_radio_chat"]
    accounts = {
        hass_read_only_user.id: {"channels": ["Rodzina"], "signature": "Ala:", "phone": "mobile_app_ala"},
        hass_admin_user.id: {"channels": [], "phone": "mobile_app_admin"},
    }
    await service.async_set_settings({"accounts": accounts})
    base = {"entry_id": radio[0].entry_id, "message_type": "channel", "sender_name": "Kolega"}

    async def receive(channel, text, **more):
        phone.clear()
        hass.bus.async_fire("meshcore_message", {**base, "channel": channel, "message": text, **more})
        await hass.async_block_till_done()
        return {name for name, _ in phone}

    assert await receive("#okolica", "@[WEZEL] hej") == {"mobile_app_admin"}
    assert await receive("#okolica", "zwykła") == set()
    assert await receive("", "tajne", message_type="direct", pubkey_prefix="abcdefabcdef") == {"mobile_app_admin"}
    secret = phone[0][1]["data"]["actions"][0]["action"]
    assert await receive("Rodzina", "obiad") == {"mobile_app_admin", "mobile_app_ala"}
    action = next(data for name, data in phone if name == "mobile_app_ala")["data"]["actions"][0]["action"]

    async def reply(action, user, text):
        hass.bus.async_fire(
            "mobile_app_notification_action",
            {"action": action, "reply_text": text},
            context=Context(user_id=user and user.id),
        )
        await hass.async_block_till_done()

    await reply(action, None, "bez konta")
    await reply(secret, hass_read_only_user, "podszywam się")
    assert radio[1] == []
    await reply(action, hass_read_only_user, "już idę")
    assert [item["message"] for item in radio[1]] == ["Ala: @[Kolega] już idę"]
    assert {"mobile_app_admin"} <= {name for name, data in phone if "już idę" in data["message"]}
    phone.clear()
    await reply(action, hass_read_only_user, "a" * 200)
    assert len(radio[1]) == 1
    assert phone[-1][0] == "mobile_app_ala"
    assert "a" * 200 in phone[-1][1]["message"]
