"""Uruchomienie, uprawnienia i wysyłka przez prawdziwe połączenie przeglądarki."""

import asyncio
from datetime import timedelta
import time
from unittest.mock import AsyncMock

from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.mesh_radio_chat.powiadomienia import phones
from homeassistant import config_entries
from homeassistant.core import Context
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import label_registry as lr
from homeassistant.setup import async_setup_component
from homeassistant.util import dt as dt_util


async def ask(client, command, **data):
    await client.send_json_auto_id({"type": f"mesh_radio_chat/{command}", **data})
    while (answer := await client.receive_json())["type"] == "event":
        pass
    return answer


async def test_adding(hass, radio):
    flow = await hass.config_entries.flow.async_init("mesh_radio_chat", context={"source": config_entries.SOURCE_USER})
    assert flow["type"] == "form"
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {"nodes": []})
    assert done["errors"] == {"nodes": "no_choice"}
    done = await hass.config_entries.flow.async_configure(flow["flow_id"], {"nodes": [radio[0].entry_id]})
    await hass.async_block_till_done()
    assert done["type"] == "create_entry"
    assert "mesh-radio-chat" in hass.data["frontend_panels"]


async def test_changing_nodes(hass, chat, radio):
    """Wpis z wersji 0.1.2 ma jeszcze jeden węzeł w polu „node”."""
    second = MockConfigEntry(domain="meshcore", title="DRUGI", data={"name": "DRUGI", "pubkey": "D" * 64})
    second.mock_state(hass, config_entries.ConfigEntryState.LOADED)
    second.add_to_hass(hass)
    flow = await chat.start_reconfigure_flow(hass)
    done = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"nodes": [radio[0].entry_id, second.entry_id]}
    )
    await hass.async_block_till_done()
    assert (done["type"], done["reason"]) == ("abort", "reconfigure_successful")
    assert chat.title == "WEZEL, DRUGI"
    assert [item.node.node_name for item in hass.data["mesh_radio_chat"].stations.values()] == ["WEZEL", "DRUGI"]
    assert list(hass.data["mesh_radio_chat"].stations)[1] == "dddddd"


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
    assert [(row["key"], row["name"], row["added"]) for row in people] == [("abcdefabcdef", "Kolega", True)]
    assert (await ask(admin, "radio", hours=24))["result"] == []


async def test_channels_arriving_late(hass, chat, radio, hass_ws_client):
    """Tuż po starcie MeshCore zna tylko część kanałów."""
    names = hass.data["test_channels"]
    data = hass.data["mesh_radio_chat"]
    names.append("#pozny")
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=6))
    await hass.async_block_till_done()
    assert data.station().node.channels["#pozny"] == 3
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


async def test_card_resource(hass, chat, hass_client):
    """Karta jest na liście zasobów, więc strona zna ją, zanim czat wstanie."""
    url = "/mesh_radio_chat_karta/karty.js"

    def urls():
        return [item["url"].split("?")[0] for item in hass.data["lovelace"].resources.async_items()]

    assert urls() == [url]
    answer = await (await hass_client()).get(url)
    assert answer.status == 200
    assert "max-age" in answer.headers["Cache-Control"]
    await hass.config_entries.async_reload(chat.entry_id)
    assert urls() == [url]
    await hass.config_entries.async_remove(chat.entry_id)
    assert urls() == []


async def test_import(hass, chat):
    items = [{"t": "2099-01-01T10:00:00+01:00", "k": "channel", "n": "Rodzina", "s": "Ktoś", "m": "stara"}]
    hass.states.async_set("sensor.dawny", "x", {"wiadomosci": items})
    for expected in (1, 0):
        answer = await hass.services.async_call(
            "mesh_radio_chat", "importuj_historie", {"encje": ["sensor.dawny"]}, blocking=True, return_response=True
        )
        assert answer == {"dodane": expected}


async def test_phone_names(hass, hass_admin_user):
    """Telefon ma nazwę z Home Assistanta, a nie nazwę usługi."""

    async def notify(call):
        pass

    entry = MockConfigEntry(
        domain="mobile_app",
        title="SM-S908B",
        data={"device_name": "SM-S908B", "user_id": hass_admin_user.id},
    )
    entry.add_to_hass(hass)
    for name in ("mobile_app_sm_s908b", "mobile_app_stary_telefon", "inne"):
        hass.services.async_register("notify", name, notify)
    assert await phones(hass) == [
        {"id": "mobile_app_sm_s908b", "name": f"SM-S908B ({hass_admin_user.name})"},
        {"id": "mobile_app_stary_telefon", "name": "stary telefon"},
    ]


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
    # Własne słowo: tylko dla tego konta, najwyżej raz na 5 minut z kanału. Nazwa węzła bez limitu
    await service.async_set_prefs(hass_admin_user, {"words": ["sq3i"]})
    assert await receive("#okolica", "Czy SQ31-ANA działa?") == {"mobile_app_admin"}
    assert phone[0][1]["message"].startswith("Kolega pisze o „sq3i”: ") or "writes about" in phone[0][1]["message"]
    state = service.async_state(hass_admin_user)
    assert next(row for row in state["convs"] if row["id"] == "mc:c:#okolica")["mention"]
    assert await receive("#okolica", "sq3i znowu") == set()
    assert await receive("#okolica", "@[WEZEL] i jeszcze") == {"mobile_app_admin"}
    # Przełącznik jednej osoby
    private = {"message_type": "direct", "pubkey_prefix": "abcdefabcdef"}
    choice = service.prefs(hass_admin_user)["notify"]
    await service.async_set_prefs(
        hass_admin_user, {"notify": {**choice, "convs": {"mc:d:abcdefabcdef": False}}}
    )
    assert await receive("", "cicho", **private) == set()
    await service.async_set_prefs(hass_admin_user, {"notify": choice})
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


async def test_node(hass, chat, hass_ws_client):
    admin = await hass_ws_client(hass)
    answer = await ask(admin, "node_info")
    info = answer["result"]
    assert (info["name"], info["tx"], info["tx_max"], info["auto"]) == ("NOWY WEZEL", 16, 22, "all")
    # PIN Bluetooth nie może trafić do przeglądarki
    assert "123456" not in str(answer)
    assert hass.data["mesh_radio_chat"].station().node.node_name == "NOWY WEZEL"
    commands = hass.data["test_commands"]
    commands.clear()
    assert (await ask(admin, "node_set", name="tx", value=20))["success"]
    assert "set_tx_power 20" in commands
    assert (await ask(admin, "node_set", name="tx", value=23))["error"]["code"] == "bad_value"
    assert (await ask(admin, "node_set", name="name", value='a") or ("'))["success"]
    assert 'set_name("a\\") or (\\"")' in commands
    assert (await ask(admin, "node_set", name="auto", value="people"))["success"]
    # Bit „nadpisuj najstarsze” zostaje
    assert "set_autoadd_config 3" in commands
    assert "set_manual_add_contacts true" in commands
    assert (await ask(admin, "node_set", name="set_radio", value=1))["error"]["code"] == "bad_value"


async def test_contacts(hass, chat, hass_ws_client):
    admin = await hass_ws_client(hass)
    rows = {row["name"]: row for row in (await ask(admin, "contacts"))["result"]}
    assert (rows["Kolega"]["own"], rows["Wieża"]["own"]) == (False, True)
    # Przekaźnik dodany w MeshCore jest pomijany
    assert (await ask(admin, "contacts_remove", keys=["abcdefabcdef", "aa1100000000"]))["result"] == 1
    removed = [command for command in hass.data["test_commands"] if command.startswith("remove_contact")]
    assert removed == ["remove_contact abcdefabcdef"]


async def test_relay(hass, chat, hass_ws_client, hass_read_only_access_token, monkeypatch):
    monkeypatch.setattr("custom_components.mesh_radio_chat.wezel.REPLY_TIMEOUT", 0.05)
    monkeypatch.setattr("custom_components.mesh_radio_chat.zegar.Clocks._ready", AsyncMock())  # bez serwera czasu
    admin, user = await hass_ws_client(hass), await hass_ws_client(hass, hass_read_only_access_token)
    answers, key = hass.data["test_answers"], "aa1100000000"
    for name, data in (
        ("relays", {}),
        ("relay", {"key": key, "action": "advert"}),
        ("contacts", {}),
        ("node_info", {}),
    ):
        assert (await ask(user, name, **data))["error"]["code"] == "unauthorized", name
    assert [row["name"] for row in (await ask(admin, "relays"))["result"]] == ["Wieża"]
    assert (await ask(admin, "relay", key=key, action="clock"))["error"]["code"] == "no_reply"

    answers |= {"set tx 20": "OK", "set tx 21": "Error, bad value", "region put wlkp": "OK", "region save": "OK"}
    answers["region"] = "* F\n pl F\n  wlkp^ F\n  inny"

    async def change(name, value):
        return await ask(admin, "relay", key=key, action="set", name=name, value=value)

    # Bez odczytu po zapisie zmiana jest przyjęta, ale niesprawdzona
    row = (await change("tx", 20))["result"][0]
    assert (row["settings"]["v"], row["result"]) == ({"tx": "20"}, {"state": "unchecked"})
    answers["get tx"] = "> 20"
    assert (await change("tx", 20))["result"][0]["result"] == {"state": "same"}
    assert "result" not in (await ask(admin, "relays"))["result"][0]
    # Przekaźnik zapisał inaczej, na ekranie jest prawdziwa wartość
    answers |= {"set advert.interval 61": "OK", "get advert.interval": "> 60"}
    row = (await change("advert.interval", 61))["result"][0]
    assert row["result"] == {"state": "other", "got": "60", "want": "61"}
    assert row["settings"]["v"]["advert.interval"] == "60"
    # Zginęła odpowiedź „OK”: o wyniku decyduje odczyt
    answers["get flood.max"] = "> 10"
    assert (await change("flood.max", 10))["result"][0]["result"] == {"state": "same"}
    assert (await change("flood.max", 12))["error"]["code"] == "not_saved"
    assert (await change("lat", 50.06))["error"]["code"] == "unsure"
    answers |= {"set lon 19.940000": "OK", "get lon": "> 19.94"}
    assert (await change("lon", 19.94))["result"][0]["result"] == {"state": "same"}
    assert (await ask(admin, "relay", key=key, action="set", name="tx", value=21))["error"]["code"] == "refused"
    for name in ("radio", "password", "freq", "prv.key"):
        assert (await ask(admin, "relay", key=key, action="set", name=name, value="1"))["error"]["code"] == "bad_value"
    regions = (await ask(admin, "relay", key=key, action="region", name="wlkp", value="add"))["result"][0]["regions"][
        "v"
    ]
    assert [(row["name"], row["on"]) for row in regions] == [("*", True), ("pl", True), ("wlkp", True), ("inny", False)]
    bad = await ask(admin, "relay", key=key, action="region", name="a; reboot", value="add")
    assert bad["error"]["code"] == "bad_value"
    assert (await ask(admin, "relay", key="bb1100000000", action="advert"))["error"]["code"] == "no_relay"
    # Odpowiedzi przekaźnika nie zaśmiecają rozmów prywatnych
    assert (await ask(admin, "messages", conv=f"mc:d:{key}"))["result"]["messages"] == []


async def test_relay_access(hass, chat, hass_ws_client, monkeypatch):
    """Dostęp, telemetria, liczniki i tryb aktualizacji. Własnego węzła nie da się odciąć."""
    monkeypatch.setattr("custom_components.mesh_radio_chat.wezel.REPLY_TIMEOUT", 0.05)
    admin = await hass_ws_client(hass)
    main, answers, key = hass.data["mesh_radio_chat"], hass.data["test_answers"], "aa1100000000"
    monkeypatch.setattr(type(main.station().node), "key", "c" * 64)
    rows = [{"key": "c" * 12, "perm": 3}, {"key": "abcdefabcdef", "perm": 2}, {"key": "1" * 12, "perm": 0}]
    answers |= {
        "req_acl_sync": {"result": rows},
        "req_telemetry_sync": {"result": [{"channel": 1, "type": "voltage", "value": 4.12}]},
        "req_status_sync": {"bat": 4120, "uptime": 100, "nb_recv": 0},
        "setperm abcdefabcdef 0": "OK",
        "clear stats": "(OK - stats reset)",
        "start ota": "OK - mac: 00:11:22:33:44:55",
        "neighbor.remove bb220000": "OK",
    }

    async def run(action, **data):
        return await ask(admin, "relay", key=key, action=action, **data)

    shown = (await run("access"))["result"][0]["access"]["v"]
    assert [(row["name"], row["level"], row["own"]) for row in shown] == [("", 3, True), ("Kolega", 2, False)]
    assert (await run("revoke", name="c" * 12))["error"]["code"] == "own_access"
    rows.pop(1)
    assert len((await run("revoke", name="abcdefabcdef"))["result"][0]["access"]["v"]) == 1
    assert (await run("revoke", name="abc; reboot"))["error"]["code"] == "bad_value"
    assert (await run("sensors"))["result"][0]["sensors"]["v"][0]["value"] == 4.12
    assert (await run("clear_stats"))["result"][0]["status"]["v"]["nb_recv"] == 0
    assert (await run("forget_neighbour", name="bb220000"))["success"]
    assert (await run("ota"))["result"][0]["ota"]["v"].startswith("OK - mac")
    assert "ota" not in (await run("reboot"))["result"][0]
    answers["start ota"] = "Error"
    assert (await run("ota"))["error"]["code"] == "refused"


async def test_node_more(hass, chat, hass_ws_client):
    """Domyślny region, rodzaje kontaktów, odnośnik i pytanie, kto jest w pobliżu."""
    admin = await hass_ws_client(hass)
    answers, commands = hass.data["test_answers"], hass.data["test_commands"]
    answers |= {
        "get_default_flood_scope": {"scope_name": "#pl", "scope_key": "00"},
        "export_contact": {"uri": "meshcore://00ff"},
    }
    answers["send_appstart"]["manual_add_contacts"] = True
    answers["get_autoadd_config"] = {"config": 0x15}
    info = (await ask(admin, "node_info"))["result"]
    assert (info["region"], info["auto"]) == ("pl", "relays+sensors")
    for name, value, wanted in (
        ("region", "#Wlkp", 'set_default_flood_scope("wlkp")'),
        ("region", "", "reset_default_flood_scope"),
        ("auto", "people+rooms", "set_autoadd_config 11"),
    ):
        commands.clear()
        assert (await ask(admin, "node_set", name=name, value=value))["success"], value
        assert wanted in commands
    for name, value in (("region", 'a") or ("'), ("region", "*"), ("auto", "people+x"), ("auto", "")):
        assert (await ask(admin, "node_set", name=name, value=value))["error"]["code"] == "bad_value"
    assert (await ask(admin, "contact_link"))["result"] == "meshcore://00ff"
    assert (await ask(admin, "contact_link", key="abcdefabcdef"))["success"]
    assert (await ask(admin, "node", action="share_contact", key="abcdefabcdef"))["success"]
    assert commands[-3:] == ["export_contact", "export_contact abcdefabcdef", "share_contact abcdefabcdef"]
    assert (await ask(admin, "nearby"))["result"] is None
    assert (await ask(admin, "nearby", start=True))["result"]["rows"] == []
    assert commands[-1].startswith("send_node_discover_req(12, True, ")


async def test_looking_inside(hass):
    """Bot widzi zamek także wtedy, gdy jest schowany w skrypcie, scenie, automatyzacji albo grupie."""
    from custom_components.mesh_radio_chat.sterowanie import contents

    unlock = {"action": "lock.unlock", "target": {"entity_id": "lock.dom"}}
    run_scene = {"action": "scene.turn_on", "target": {"entity_id": "scene.wieczor"}}
    template = {"action": "light.turn_on", "target": {"entity_id": "{{ 'light.' ~ 'a' }}"}}
    area = ar.async_get(hass).async_create("Hol")
    label = lr.async_get(hass).async_create("Wejście")
    registry = er.async_get(hass)
    lock = registry.async_get_or_create("lock", "test", "zamek").entity_id
    lamp = registry.async_get_or_create("light", "test", "lampa").entity_id
    registry.async_update_entity(lock, area_id=area.id, labels={label.label_id})
    registry.async_update_entity(lamp, area_id=area.id)
    placed = {
        "nazwa": {"sequence": [{"action": "script.zamek"}]},
        "hol": {"sequence": [{"action": "lock.unlock", "target": {"area_id": area.id}}]},
        "swiatla": {"sequence": [{"action": "light.turn_on", "target": {"area_id": area.id}}]},
        "etykieta": {"sequence": [{"action": "lock.unlock", "target": {"label_id": label.label_id}}]},
    }
    scripts = {
        "zamek": {"sequence": [unlock]},
        "scena": {"sequence": [run_scene]},
        "szablon": {"sequence": [template]},
        **placed,
    }
    assert await async_setup_component(hass, "script", {"script": scripts})
    scene = {"name": "wieczor", "entities": {"light.salon": "on", "cover.brama": "open"}}
    assert await async_setup_component(hass, "scene", {"scene": [scene]})
    rule = {"alias": "furtka", "triggers": [{"trigger": "event", "event_type": "x"}], "actions": [unlock]}
    assert await async_setup_component(hass, "automation", {"automation": [rule]})
    hass.states.async_set("light.grupa", "on", {"entity_id": ["light.a", "switch.b"]})
    await hass.async_block_till_done()
    assert contents(hass, "script.zamek") == ({"script.zamek", "lock.dom"}, True)
    assert contents(hass, "script.scena") == (
        {"script.scena", "scene.wieczor", "light.salon", "cover.brama"},
        True,
    )
    assert contents(hass, "automation.furtka")[0] == {"automation.furtka", "lock.dom"}
    assert contents(hass, "light.grupa") == ({"light.grupa", "light.a", "switch.b"}, True)
    assert contents(hass, "light.salon") == ({"light.salon"}, True)
    assert contents(hass, "script.nazwa")[0] == {"script.nazwa", "script.zamek", "lock.dom"}
    # Obszar: „odblokuj w holu” znajdzie zamek, a „włącz światła w holu” go nie ruszy
    assert contents(hass, "script.hol")[0] == {"script.hol", lock}
    assert contents(hass, "script.swiatla")[0] == {"script.swiatla", lamp}
    assert contents(hass, "script.etykieta")[0] == {"script.etykieta", lock}
    # Encji wyliczanej szablonem nie widać, więc bot ma o tym uprzedzić
    assert contents(hass, "script.szablon")[1] is False


async def test_distance(hass, chat, hass_ws_client, monkeypatch):
    """Odległość w odpowiedzi bota: położenia z mapy, własne tylko wtedy, gdy węzeł je rozgłasza."""
    main = hass.data["mesh_radio_chat"]
    admin = await hass_ws_client(hass)
    station = next(iter(main.stations.values()))
    main.book.map = {"cc44" + "0" * 60: "Góra", "dd55" + "0" * 60: "Las"}
    main.book.spots = {"cc44" + "0" * 60: [50.0, 20.0], "dd55" + "0" * 60: [50.0, 20.5]}
    main.book.use(main.settings)
    msg = {"s": "Ktoś", "h": 2, "p": ["cc44", "dd55"]}
    node = hass.data["test_answers"]["send_appstart"]
    node |= {"adv_lat": 50.0, "adv_lon": 21.0, "adv_loc_policy": 0}
    await ask(admin, "node_info")

    def measure(mode, item):
        return main.ranges.measure(item, station, mode)

    kind, value = measure("auto", msg)
    assert (kind, round(value)) == ("least", 36)
    node["adv_loc_policy"] = 1
    assert (await ask(admin, "node_set", name="share", value=True))["success"]
    kind, value = measure("auto", msg)
    assert (kind, round(value)) == ("route", 71)
    # Nadawca z podanym położeniem, wiadomość bez przekaźników
    friend = next(item for item in station.node.contacts.values() if item["adv_name"] == "Kolega")
    friend |= {"adv_lat": 50.0, "adv_lon": 21.5}
    main.ranges.learn()
    kind, value = measure("auto", {"s": "Kolega", "h": 0})
    assert (kind, round(value)) == ("line", 36)
    assert measure("route", {"s": "Kolega", "h": 3}) is None
    # Cała droga od wiadomości do odpowiedzi
    hass.config.language = "pl"
    monkeypatch.setattr("custom_components.mesh_radio_chat.bot.random.uniform", lambda _low, _high: 0)
    rule = {"id": "a", "on": True, "chats": ["mc:c:#okolica"], "words": ["test"], "answer": "{nadawca}: {odleglosc}"}
    await main.async_set_bot({"on": True, "rules": [rule]})
    main.bot.async_message(station, "mc:c:#okolica", {**msg, "m": "test"}, True)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert main.bot.log[-1]["m"] == "Ktoś: ok. 71 km trasą"
    shown = (await ask(admin, "bot_preview", rule={**rule, "dist": "line"}))["result"]
    assert shown["text"] == "Wędrowiec: ok. 62 km w linii prostej"
    # Mapa trasy, odległość na liście i rekordy
    conv = "mc:c:#okolica"
    main._add(conv, {"s": "Ktoś", "m": "daleko", "h": 2, "p": ["cc44", "dd55"], "r": ["x", "y"]}, station.tag)
    row = (await ask(admin, "messages", conv=conv))["result"]["messages"][-1]
    assert row["km"] == ["route", 71.5]
    route = (await ask(admin, "route", conv=conv, message=row["i"]))["result"]
    assert [item["name"] for item in route["relays"]] == ["Góra", "Las"]
    assert route["relays"][0]["place"] == [50.0, 20.0]
    records = (await ask(admin, "records"))["result"]
    assert {key: [row["km"] for row in rows] for key, rows in records.items()} == dict.fromkeys(
        ("day", "month", "best"), [71.5]
    )
    assert records["best"][0]["name"] == "#okolica"
    main._add(conv, {"s": "Ktoś", "m": "krótkie skróty", "h": 2, "p": ["cc", "dd"], "r": ["x", "y"]}, station.tag)
    assert (await ask(admin, "records", clear=True))["result"] == {}
    main.ranges.recount(main._messages)
    assert main.ranges.listed(station.tag) == {}
    who = (await ask(admin, "relay_who", code="dd55"))["result"]["found"][0]
    assert (who["name"], who["km"]) == ("Las", 35.7)


async def test_watch(hass, chat, hass_ws_client):
    """Czujka: cisza, powrót i przerwa w pracy Home Assistanta."""
    main = hass.data["mesh_radio_chat"]
    admin = await hass_ws_client(hass)
    key = "cc44" + "0" * 60
    now = time.time()
    main.book.heard[key] = ["Góra", now]
    saved = await ask(admin, "settings", settings={"watch": {key[:12]: 12, "zły": 12}})
    assert saved["success"]
    assert main.settings["watch"] == {key[:12]: 12}
    assert (await ask(admin, "watch"))["result"][0]["name"] == "Góra"
    assert (await ask(admin, "version"))["result"]["version"]
    usage = (await ask(admin, "usage"))["result"]
    assert usage["files"] > 300000
    assert usage["work"] > 0
    assert usage["messages"] >= 0
    assert usage["boot"] is None  # Home Assistant już działał, gdy dodano czat

    def run(hours, step=0.25):
        """Sprawdzaj co kwadrans, tak jak w pracy."""
        nonlocal now
        changes = []
        for _ in range(int(hours / step)):
            now += step * 3600
            changes += main.watch.check(now)
        return changes

    assert main.watch.check(now) == []
    assert run(11.5) == []
    assert run(1) == [("Góra", 12)]
    assert run(5) == []
    main.watch.data["rows"][key[:12]]["t"] = now
    assert run(0.5) == [("Góra", None)]
    now += 40 * 3600  # Home Assistant był wyłączony, więc nie wiadomo, czy milczał
    assert main.watch.check(now) == []
    assert run(11) == []
    assert run(2) == [("Góra", 12)]

    # Podpowiedź: dopiero po trzech dobach, z najdłuższej przerwy i z zapasem
    row = main.watch.data["rows"][key[:12]]
    assert "fit" not in main.watch.listed()[0]
    for hours in (0, 9, 9, 31, 9, 20):
        run(hours)
        row["t"] = now
        main.watch.check(now)
    listed = main.watch.listed()[0]
    assert (listed["longest"], listed["fit"], listed["hours"]) == (31, 40, 12)
    assert listed["usual"] == 15.9  # razem z 17,5 godz. z pierwszej ciszy
    run(31 * 24, 0.45)
    assert "fit" not in main.watch.listed()[0]


async def test_trial(hass, chat, radio, hass_ws_client, hass_read_only_access_token, monkeypatch):
    """Próba zasięgu: nigdy na Public, tylko administrator, wynik z powtórzeń."""
    main = hass.data["mesh_radio_chat"]
    admin = await hass_ws_client(hass)
    user = await hass_ws_client(hass, hass_read_only_access_token)
    start = {"action": "start", "conv": "mc:c:#okolica", "label": "maszt", "count": 3}
    assert (await ask(user, "trials", **start))["error"]["code"] == "unauthorized"
    public = await ask(admin, "trials", **{**start, "conv": "mc:c:Public"})
    assert public["error"]["code"] == "trial_public"
    wait = asyncio.sleep

    async def fast(_seconds):
        await wait(0)

    monkeypatch.setattr("custom_components.mesh_radio_chat.proba.asyncio.sleep", fast)
    monkeypatch.setattr("custom_components.mesh_radio_chat.proba._LISTEN", 2)
    assert (await ask(admin, "trials", **start))["result"][0]["state"] == "running"
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [item["message"] for item in radio[1]] == [f"Range test {i}/3" for i in (1, 2, 3)]
    row = main.trials.rows[0]
    assert (row["state"], row["sent"], row["heard"]) == ("done", 3, 0)
    for msg, by in zip(
        main.trial_messages(row["conv"], row["id"]), ([["Góra", -4, "cc44"]], [["Góra", -7, "cc44"]], []), strict=True
    ):
        msg["x"] = {"by": by, "end": True}
    assert main.trials.result(row) == {"heard": 2, "relays": [{"name": "Góra", "count": 2, "snr": -5.5}]}
    assert (await ask(admin, "trials", action="remove", trial=row["id"]))["result"] == []


async def test_relay_map(hass, chat, hass_ws_client, aioclient_mock):
    """Lista z mapy: tylko wybrany zakres, wyłączenie ją usuwa, a awaria nie szkodzi."""
    from custom_components.mesh_radio_chat.przekazniki import MAP_URL

    hass.config.country = "PL"
    admin = await hass_ws_client(hass)
    near = {"public_key": "AB12" + "0" * 60, "type": 2, "adv_name": "Góra", "adv_lat": 50.0, "adv_lon": 20.0}
    far = {**near, "public_key": "CD34" + "0" * 60, "adv_lat": 1.0}
    aioclient_mock.get(MAP_URL, json=[near, far])
    assert (await ask(admin, "relay_book"))["result"]["map"] == 0
    assert aioclient_mock.call_count == 0
    await ask(admin, "settings", settings={"relay_map": "country"})
    await hass.async_block_till_done(wait_background_tasks=True)
    status = (await ask(admin, "relay_book"))["result"]
    assert (status["map"], status["busy"], status["error"]) == (1, False, "")
    who = (await ask(admin, "relay_who", code="ab12"))["result"]
    assert who["found"] == [{"name": "Góra", "key": "ab1200000000", "heard": False, "km": None}]
    book = hass.data["mesh_radio_chat"].book
    assert list(book.spots.values()) == [[50.0, 20.0]]
    now = book.at + 2 * 86400
    assert not book.due(hass.data["mesh_radio_chat"].settings, now)
    kept, book.spots = book.spots, {}  # lista pobrana starszą wersją
    assert book.due(hass.data["mesh_radio_chat"].settings, now)
    book.spots = kept
    # Do serwera mapy nie trafia nic o domu
    assert "lat" not in str(aioclient_mock.mock_calls)
    aioclient_mock.clear_requests()
    aioclient_mock.get(MAP_URL, status=500)
    await ask(admin, "relay_book", download=True)
    await hass.async_block_till_done(wait_background_tasks=True)
    status = (await ask(admin, "relay_book"))["result"]
    assert (status["map"], status["error"]) == (1, "download")
    await ask(admin, "settings", settings={"relay_map": ""})
    assert (await ask(admin, "relay_book"))["result"]["map"] == 0


async def test_relay_database(hass, chat, hass_ws_client, hass_storage):
    """Usunięcie bazy kasuje też plik z danych Home Assistanta."""
    admin = await hass_ws_client(hass)
    name = "mesh_radio_chat.relays"
    rows = (await ask(admin, "relay_list"))["result"]
    assert [(row["name"], row["map"]) for row in rows["rows"]] == [("Wieża", False)]
    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=60))
    await hass.async_block_till_done()
    assert name in hass_storage
    await ask(admin, "relay_forget", what="all")
    assert name not in hass_storage
    assert (await ask(admin, "relay_list"))["result"]["count"] == 1  # integracja MeshCore nadal go zna
    await ask(admin, "relay_forget", what=rows["rows"][0]["key"])
    assert (await ask(admin, "relay_list"))["result"]["count"] == 0


async def test_sets_command(hass, chat, hass_ws_client, monkeypatch):
    """Prawdziwy Home Assistant odrzucał pytanie o zestawy, bo pole nazywało się tak, jak numer wiadomości."""
    from custom_components.mesh_radio_chat import zestawy

    async def nothing(*_args, **_more):
        return {}

    # Zastępujemy tylko odczyt z węzła. Dawna atrapa całej listy ukryła błąd przy węźle bez zestawów
    monkeypatch.setattr(zestawy.Sets, "_now", nothing)
    admin = await hass_ws_client(hass)
    for more in ({}, {"action": "drop"}, {"action": "list", "set_id": "z1"}):
        found = await ask(admin, "sets", **more)
        assert found["success"], found
        assert found["result"]["rows"] == []


async def test_leftovers(hass, chat, hass_ws_client):
    """Dane po usuniętym węźle i przekaźniku: lista i usuwanie w prawdziwym Home Assistancie."""
    admin = await hass_ws_client(hass)
    assert (await ask(admin, "leftovers"))["result"] == {"talks": [], "things": []}
    await ask(admin, "settings", settings={"mains": ["bbbbbb"], "guard": {"dd4400000000": 6}})
    rows = (await ask(admin, "leftovers"))["result"]["things"]
    assert [(row["kind"], row["id"]) for row in rows] == [("node", "bbbbbb"), ("relay", "dd4400000000")]
    left = (await ask(admin, "leftover_drop", kind="node", ident="bbbbbb"))["result"]["things"]
    assert [row["id"] for row in left] == ["dd4400000000"]
    assert (await ask(admin, "leftover_drop", kind="relay", ident="dd4400000000"))["result"]["things"] == []
    assert not (await ask(admin, "leftover_drop", kind="node", ident="bbbbbb"))["success"]
    assert not (await ask(admin, "forget", conv="mc:c:Public"))["success"]


async def test_every_command_is_registered(hass, chat, hass_ws_client):
    """Ruch wybranego przekaźnika przez kilka wydań nie był zgłoszony w Home Assistancie."""
    from custom_components.mesh_radio_chat import panel

    known = hass.data["websocket_api"]
    names = [f"mesh_radio_chat/{name}" for name in ("version", "subscribe", "traffic_relay", "relay", "node_info")]
    assert set(names) <= set(known)
    assert len([name for name in known if name.startswith("mesh_radio_chat/")]) == len(panel._COMMANDS) + 2
    admin = await hass_ws_client(hass)
    assert (await ask(admin, "traffic_relay", key="aa1100000000"))["success"]


async def test_queue_for_others(hass, chat, radio, hass_ws_client):
    """Inna integracja nadaje dopiero po zgodzie administratora, a stan dostaje zdarzeniem."""
    admin, states = await hass_ws_client(hass), []
    hass.bus.async_listen("mesh_radio_chat_delivery", lambda event: states.append(event.data["state"]))

    async def action(name, /, **data):
        return await hass.services.async_call("mesh_radio_chat", name, data, blocking=True, return_response=True)

    await action("register_messages", source="poland_alerts", name="Ostrzeżenia", kinds={"p1": {"name": "Alarm P1", "place": "urgent"}})
    refused = await action("send_message", source="poland_alerts", kind="p1", message="Burza")
    assert (refused["state"], refused["reason"], radio[1]) == ("failed", "not_allowed", [])
    shown = (await ask(admin, "queue"))["result"]
    assert shown["kinds"]["poland_alerts:p1"] == {"source": "Ostrzeżenia", "name": "Alarm P1", "place": "urgent"}

    assert (await ask(admin, "queue", add="poland_alerts:p1"))["success"]
    taken = await action("send_message", source="poland_alerts", kind="p1", message="Burza", channel="Rodzina", ref="1")
    assert taken["state"] in ("waiting", "sent")  # wolny węzeł nadaje od razu
    for _ in range(20):
        await asyncio.sleep(0.01)
    assert [row["message"] for row in radio[1]] == ["Burza"]
    assert "sent" in states
    found = (await ask(admin, "messages", conv="mc:c:Rodzina"))["result"]["messages"]
    assert found[-1]["m"] == "Burza"
    assert (await ask(admin, "queue"))["result"]["recent"][0]["kind"] == "poland_alerts:p1"
