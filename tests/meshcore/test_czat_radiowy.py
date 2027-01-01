"""Czat z prawdziwym kodem MeshCore i udawanym radiem.

Ten plik działa w kopii repozytorium meshcore-ha, bo korzysta z jego udawanego
radia. Kopiuje go tam .github/workflows/zgodnosc.yml.
"""

import asyncio
from datetime import timedelta
import logging
from pathlib import Path
import time

from custom_components.meshcore import button as meshcore_button
from custom_components.meshcore.const import DOMAIN
from custom_components.meshcore.coordinator import MeshCoreDataUpdateCoordinator
from custom_components.meshcore.events import fire_raw_event
from custom_components.meshcore.logbook import handle_channel_message, handle_contact_message, handle_outgoing_message
from custom_components.meshcore.radio import RadioSession
from custom_components.meshcore.services import async_setup_services
from custom_components.meshcore.utils import create_message_correlation_key
from meshcore.events import Event, EventType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from tests.support.fake_radio import FakeRadio

from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component

FRIEND, TOWER = "ab" * 32, "aa11" + "0" * 60


class Script(dict):
    """Odpowiedź według nazwy polecenia, bez względu na godzinę w argumentach."""

    def __getitem__(self, key):
        answer = super().__getitem__(key[0])
        return answer(*key[1:]) if callable(answer) else answer


@pytest.fixture
async def world(hass, enable_custom_integrations):
    """MeshCore z dwoma kanałami, jednym znajomym i jednym przekaźnikiem."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="WEZEL",
        data={"connection_type": "tcp", "tcp_host": "fixture.invalid", "name": "WEZEL", "pubkey": "cc" * 32},
        state=ConfigEntryState.LOADED,
    )
    entry.add_to_hass(hass)
    radio = FakeRadio()
    await radio.start()
    contacts = {
        FRIEND: {"adv_name": "Kolega", "public_key": FRIEND, "type": 1, "out_path_len": -1},
        TOWER: {
            "adv_name": "Wieża",
            "public_key": TOWER,
            "type": 2,
            "out_path_len": -1,
            "adv_lat": 50.0,
            "adv_lon": 20.0,
        },
    }
    radio.contacts = contacts
    ok = Event(EventType.OK, {})
    me = {"name": "WEZEL", "public_key": "cc" * 32, "adv_lat": 50.0, "adv_lon": 20.5, "adv_loc_policy": 1}
    radio.script = Script(
        send_appstart=Event(EventType.SELF_INFO, me),
        send_chan_msg=ok,
        set_flood_scope=ok,
        send_advert=ok,
        set_channel=ok,
        get_channel=lambda index: Event(EventType.CHANNEL_INFO, {"channel_idx": index, "channel_name": ""}),
    )
    api = RadioSession(hass=hass, connection_type="tcp", tcp_host="fixture.invalid", entry=entry)
    api._mesh_core = radio
    api._connected = True
    coordinator = MeshCoreDataUpdateCoordinator(
        hass, logging.getLogger(__name__), DOMAIN, timedelta(seconds=5), api, entry
    )
    names = ["Public", "Rodzina"]
    coordinator._channel_info = {i: {"channel_idx": i, "channel_name": name} for i, name in enumerate(names)}
    coordinator._contacts = contacts
    coordinator.tracked_contacts = set()
    hass.data[DOMAIN] = {entry.entry_id: coordinator}
    await async_setup_services(hass)

    async def sent(event):
        if not event.data.get("progressive"):
            await handle_outgoing_message(event.data, coordinator)

    hass.bus.async_listen("meshcore_message_sent", sent)
    assert await async_setup_component(hass, "http", {})
    chat = MockConfigEntry(domain="mesh_radio_chat", title="WEZEL", data={"node": entry.entry_id})
    chat.add_to_hass(hass)
    assert await hass.config_entries.async_setup(chat.entry_id)
    radio.calls.clear()
    try:
        yield hass.data["mesh_radio_chat"], coordinator, radio
    finally:
        await hass.config_entries.async_unload(chat.entry_id)
        await coordinator.async_shutdown()
        await api.disconnect()
        await radio.close()


def last(chat, user, conv):
    return chat.async_messages(user, conv, None)["messages"][-1]


async def test_channels_and_contacts(world):
    chat, _, _ = world
    assert chat.station().node.channels == {"Public": 0, "Rodzina": 1}
    assert chat.station().node.relays == {TOWER: "Wieża"}
    assert [person["name"] for person in chat.station().node.people()] == ["Kolega"]
    assert chat.station().node.node_name == "WEZEL"


async def test_status_without_an_event(hass, world, hass_admin_user, monkeypatch):
    """Po zerwaniu Wi-Fi MeshCore wczytuje się od nowa bez zdarzenia. Zostaje tylko zmiana czujnika."""
    chat, coordinator, _ = world
    entry_id = coordinator.config_entry.entry_id
    entry = hass.config_entries.async_get_entry(entry_id)
    status = er.async_get(hass).async_get_or_create(
        "sensor", DOMAIN, f"{entry_id}_node_status", config_entry=entry, suggested_object_id="stan_wezla"
    )
    hass.states.async_set(status.entity_id, "online")
    await chat._async_tick(None)
    seen, wait = [], asyncio.sleep
    chat.async_subscribe(hass_admin_user, seen.append)
    monkeypatch.setattr("custom_components.mesh_radio_chat.chat.asyncio.sleep", lambda _time: wait(0))
    for state, online in (("offline", False), ("unavailable", False), ("online", True)):
        hass.states.async_set(status.entity_id, state)
        await hass.async_block_till_done()
        assert [row["online"] for row in seen[-1]["nodes"]] == [online]


async def test_node_loses_power(hass, world, monkeypatch):
    """Węzeł bez prądu: MeshCore jeszcze pokazuje połączenie, a czat już wie i odlicza od ostatniego znaku życia."""
    chat, coordinator, radio = world
    node, entry, waits = chat.station().node, coordinator.config_entry, []
    monkeypatch.setattr(
        "custom_components.mesh_radio_chat.powiadomienia.async_call_later",
        lambda _hass, wait, _action: waits.append(wait) or (lambda: None),
    )
    radio.script["get_bat"] = Event(EventType.BATTERY, {"level": 4100})
    fire_raw_event(hass, entry, event_type="EventType.RX_LOG_DATA", payload={"snr": 5})
    await hass.async_block_till_done()
    await chat._async_probe(None)
    assert node.online and not waits
    radio.script["get_bat"] = Event(EventType.ERROR, {"reason": "no_event_received"})
    node._sign -= 100
    # Rozłączenie zgłasza biblioteka, a nie węzeł, więc nie jest znakiem życia
    fire_raw_event(hass, entry, event_type="EventType.DISCONNECTED", payload={})
    await hass.async_block_till_done()
    assert node.quiet_for > 99
    await chat._async_probe(None)
    await chat._async_probe(None)
    assert not node.online
    assert len(waits) == 1 and waits[0] < chat.settings["offline"] * 60 - 95


async def test_receiving(hass, world, hass_admin_user):
    chat, coordinator, _ = world
    now = 1700000000
    log = {"path": "aa11", "path_len": 1, "path_hash_size": 2, "snr": 4.5}
    coordinator._pending_rx_logs[create_message_correlation_key(1, now)] = [log]
    message = {"text": "Ktoś: hej: tam", "channel_idx": 1, "path_len": 1, "SNR": 4.5, "sender_timestamp": now}
    await handle_channel_message(Event(EventType.CHANNEL_MSG_RECV, message), coordinator)
    await hass.async_block_till_done()
    got = last(chat, hass_admin_user, "mc:c:Rodzina")
    assert (got["s"], got["m"], got["h"], got["d"], got["r"]) == ("Ktoś", "hej: tam", 1, 4.5, ["Wieża"])
    assert got["km"] == ["route", 35.7]
    assert chat.ranges.listed(chat.station().tag)["best"][0]["km"] == 35.7

    message = {"text": "prywatnie", "pubkey_prefix": FRIEND[:12], "path_len": 255, "SNR": 2.0}
    handle_contact_message(Event(EventType.CONTACT_MSG_RECV, message), coordinator)
    await hass.async_block_till_done()
    got = last(chat, hass_admin_user, f"mc:d:{FRIEND[:12]}")
    assert (got["s"], got["m"], got["h"]) == ("Kolega", "prywatnie", 0)


async def test_sending(hass, world, hass_admin_user):
    chat, coordinator, radio = world
    await chat.async_set_settings({"regions": {"Rodzina": "okolica"}})

    async def heard(event):
        key = create_message_correlation_key(1, event.data["send_timestamp"])
        log = {"path": "aa11", "path_len": 1, "path_hash_size": 2, "snr": 4.5}
        coordinator._pending_rx_logs[key] = [log]

    hass.bus.async_listen("meshcore_message_sent", heard)
    await chat.async_send(hass_admin_user, "mc:c:Rodzina", "zażółć 📻")
    # Przed pierwszą wiadomością czat pyta węzeł o baterię, żeby wiedzieć, czy odpowiada
    calls = [call for call in radio.calls if call[0] != "get_bat"]
    assert [call[0] for call in calls] == ["set_flood_scope", "send_chan_msg", "set_flood_scope"]
    assert calls[0][1] == "#okolica"
    assert calls[1][1:3] == (1, "zażółć 📻")
    # Powtórzenia zbierają się kilka sekund. Do tego czasu czat ma pisać, że czeka
    await asyncio.sleep(0.3)
    assert last(chat, hass_admin_user, "mc:c:Rodzina")["x"] == {"by": []}
    for _ in range(300):
        if last(chat, hass_admin_user, "mc:c:Rodzina")["x"].get("end"):
            break
        await asyncio.sleep(0.1)
    assert last(chat, hass_admin_user, "mc:c:Rodzina")["x"] == {"by": [["Wieża", 4.5, "aa11"]], "end": True}


async def test_direct_message(hass, world, hass_admin_user, monkeypatch):
    """Potwierdzenie przychodzi z węzła, a bez niego czat ponawia: na końcu bez zapisanej trasy."""
    chat, _, radio = world
    monkeypatch.setattr("custom_components.mesh_radio_chat.doreczanie._WAIT", (0.3, 0.3))
    monkeypatch.setattr("custom_components.mesh_radio_chat.doreczanie._SPREAD", 0)
    monkeypatch.setattr("custom_components.mesh_radio_chat.doreczanie._LATE", 0.1)
    conv = f"mc:d:{FRIEND[:12]}"
    codes = iter(range(1, 9))

    def answer(*_):
        ack = bytes([next(codes), 2, 3, 4])
        return Event(EventType.MSG_SENT, {"type": 0, "expected_ack": ack, "suggested_timeout": 1000})

    radio.script["send_msg"] = answer
    radio.script["reset_path"] = Event(EventType.OK, {})

    def heard(code):
        # Tak MeshCore przekazuje każde zdarzenie z węzła
        fire_raw_event(hass, chat_entry, event_type=str(EventType.ACK), payload={"code": code, "trip_time": 900})

    chat_entry = world[1].config_entry
    await chat.async_send(hass_admin_user, conv, 'hej "ty" ż \\ 📻')
    call = radio.calls[-1]
    assert (call[0], call[2]) == ("send_msg", 'hej "ty" ż \\ 📻')
    assert last(chat, hass_admin_user, conv)["x"] == {"n": 1, "of": 3}
    heard("01020304")
    await asyncio.sleep(0.1)
    assert last(chat, hass_admin_user, conv)["x"] == {"n": 1, "of": 3, "ack": True, "end": True}

    radio.calls.clear()
    await chat.async_send(hass_admin_user, conv, "drugi raz")
    await asyncio.sleep(1.5)
    assert [call[0] for call in radio.calls] == ["send_msg", "send_msg", "reset_path", "send_msg"]
    assert [call[4:] for call in radio.calls if call[0] == "send_msg"] == [(), (1,), (2,)]
    assert last(chat, hass_admin_user, conv)["x"] == {"n": 3, "of": 3, "all": True, "ack": False, "end": True}
    heard("03020304")
    await asyncio.sleep(0.1)
    assert last(chat, hass_admin_user, conv)["x"]["ack"]


async def test_limit_is_the_same(world, hass_admin_user):
    """Nasz licznik i MeshCore muszą liczyć tak samo."""
    chat, _, radio = world
    await chat.async_send(hass_admin_user, "mc:c:Rodzina", "a" * 153)
    assert [call for call in radio.calls if call[0] == "send_chan_msg" and "a" * 153 in call]
    from custom_components.meshcore.utils import channel_text_budget, direct_text_budget

    assert (channel_text_budget("WEZEL"), direct_text_budget()) == (153, 160)


async def test_failure_is_reported(world, hass_admin_user):
    chat, _, radio = world
    radio.script["send_chan_msg"] = Event(EventType.ERROR, {"reason": "test"})
    with pytest.raises(Exception, match="") as caught:
        await chat.async_send(hass_admin_user, "mc:c:Rodzina", "hej")
    assert caught.value.code == "rejected"
    assert chat.async_messages(hass_admin_user, "mc:c:Rodzina", None)["messages"] == []


async def test_node_commands(world):
    """Te polecenia MeshCore może zmienić bez zapowiedzi."""
    chat, _, radio = world
    await chat.station().node.async_advert()
    assert radio.calls[-1][:2] == ("send_advert", True)
    await chat.station().node.async_add_channel("#nowy")
    assert ("get_channel", 2) in radio.calls
    assert any(call[:3] == ("set_channel", 2, "#nowy") for call in radio.calls)
    assert str(EventType.RX_LOG_DATA).endswith("RX_LOG_DATA")


async def test_own_node(world):
    chat, _, radio = world
    info = {"name": "INNY", "tx_power": 16, "max_tx_power": 22, "public_key": "cc" * 32, "manual_add_contacts": False}
    radio.script |= {
        "send_appstart": Event(EventType.SELF_INFO, info),
        "send_device_query": Event(EventType.DEVICE_INFO, {"model": "Heltec", "ver": "1.19", "max_contacts": 350}),
        "get_time": Event(EventType.CURRENT_TIME, {"time": 1700000000}),
        "get_autoadd_config": Event(EventType.AUTOADD_CONFIG, {"config": 1}),
    }
    for name in ("set_name", "set_tx_power", "set_coords", "set_time", "set_advert_loc_policy"):
        radio.script[name] = Event(EventType.OK, {})
    for name in ("set_autoadd_config", "set_manual_add_contacts", "remove_contact"):
        radio.script[name] = Event(EventType.OK, {})
    data = await chat.station().manager.async_info()
    assert (data["name"], data["tx"], data["max_contacts"], data["auto"]) == ("INNY", 16, 350, "all")
    for name, value in (("name", "Żuk 1"), ("tx", 20), ("share", True), ("clock", None), ("auto", "people")):
        await chat.station().manager.async_set(name, value)
    await chat.station().manager.async_set("position", {"lat": 50.06, "lon": 19.94})
    calls = radio.calls
    assert ("set_name", "Żuk 1") in calls
    assert ("set_tx_power", 20) in calls
    assert ("set_coords", 50.06, 19.94) in calls
    assert ("set_advert_loc_policy", 1) in calls
    assert ("set_autoadd_config", 3) in calls
    assert ("set_manual_add_contacts", True) in calls
    radio.script |= {
        "get_default_flood_scope": Event(EventType.DEFAULT_FLOOD_SCOPE, {"scope_name": "#pl", "scope_key": "00"}),
        "export_contact": Event(EventType.CONTACT_URI, {"uri": "meshcore://00ff"}),
    }
    for name in ("set_default_flood_scope", "reset_default_flood_scope", "share_contact", "send_node_discover_req"):
        radio.script[name] = Event(EventType.OK, {})
    manager = chat.station().manager
    assert (await manager.async_info())["region"] == "pl"
    await manager.async_set("region", "wlkp")
    await manager.async_set("region", "")
    assert ("set_default_flood_scope", "wlkp") in calls
    assert ("reset_default_flood_scope",) in calls
    assert await manager.async_link(None) == "meshcore://00ff"
    assert await manager.async_link(FRIEND[:12]) == "meshcore://00ff"
    await manager.async_share(FRIEND[:12])
    await manager.async_nearby(True, str)
    assert calls[-1][:3] == ("send_node_discover_req", 12, True)
    assert await chat.station().manager.async_remove([FRIEND[:12]]) == 1
    assert calls[-1][0] == "remove_contact"


async def test_relay(hass, world, hass_admin_user):
    chat, coordinator, radio = world
    entry, key = coordinator.config_entry, TOWER[:12]
    dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, f"{entry.entry_id}_repeater_{key}")}, name="Wieża"
    )

    def answer(_contact, command, *_):
        reply = "OK" if command.startswith("set ") else "> 20"
        message = {"text": reply, "pubkey_prefix": key, "path_len": 255, "txt_type": 1}
        hass.loop.call_later(0.05, handle_contact_message, Event(EventType.CONTACT_MSG_RECV, message), coordinator)
        return Event(EventType.MSG_SENT, {"expected_ack": b"\x01\x02\x03\x04", "suggested_timeout": 1000})

    radio.script["send_cmd"] = answer
    radio.script["req_status_sync"] = {"bat": 4100, "uptime": 60, "last_snr": 5.5}
    near = [{"pubkey": FRIEND[:8], "snr": 3.5, "secs_ago": 10}]
    radio.script["fetch_all_neighbours"] = {"neighbours_count": 1, "neighbours": near}
    await chat.station().manager.async_relay_set(key, "tx", 20)
    await chat.station().manager.async_relay_status(key)
    await chat.station().manager.async_relay_neighbours(key)
    row = chat.station().manager.relays()[0]
    assert row["settings"]["v"] == {"tx": "20"}
    assert row["status"]["v"]["bat"] == 4100
    assert row["neighbours"]["v"] == [
        {"key": FRIEND[:8], "name": "Kolega", "new": False, "snr": 3.5, "ago": 10}
    ]
    # Odpowiedzi tych dwóch to listy, a nie słowniki
    radio.script["req_acl_sync"] = [{"key": FRIEND[:12], "perm": 3}]
    radio.script["req_telemetry_sync"] = [{"channel": 1, "type": "voltage", "value": 4.12}]
    await chat.station().manager.async_relay_access(key, set())
    await chat.station().manager.async_relay_sensors(key)
    row = chat.station().manager.relays()[0]
    assert row["access"]["v"] == [{"key": FRIEND[:12], "name": "Kolega", "level": 3, "own": False}]
    assert row["sensors"]["v"] == [{"channel": 1, "type": "voltage", "value": 4.12}]
    assert chat.async_messages(hass_admin_user, f"mc:d:{key}", None)["messages"] == []


async def test_bot(hass, world, hass_admin_user, monkeypatch):
    """Bot odpowiada na wiadomość usłyszaną na żywo, a na zaległą z węzła nie."""
    chat, coordinator, radio = world
    monkeypatch.setattr("custom_components.mesh_radio_chat.bot.random.uniform", lambda _low, _high: 0)
    hass.config.language = "pl"
    hass.states.async_set("sensor.ogrod", "3.46", {"unit_of_measurement": "°C"})
    rule = {"on": True, "chats": ["mc:c:Rodzina"], "words": ["test"], "limits": {"gap": 0, "person": 0}}
    rule["answer"] = "{nadawca}: {hopy} {trasa}, {snr}, {encja:sensor.ogrod:1}"
    await chat.async_set_bot({"on": True, "rules": [rule]})
    now = 1700000000
    message = {"text": "Ktoś: Test", "channel_idx": 1, "path_len": 1, "SNR": 4.5, "sender_timestamp": now}
    await handle_channel_message(Event(EventType.CHANNEL_MSG_RECV, message), coordinator)
    await hass.async_block_till_done()
    assert chat.bot.log[-1]["x"] == "old"
    log = {"path": "aa11", "path_len": 1, "path_hash_size": 2, "snr": 4.5}
    coordinator._pending_rx_logs[create_message_correlation_key(1, now + 5)] = [log]
    message = {**message, "sender_timestamp": now + 5}
    await handle_channel_message(Event(EventType.CHANNEL_MSG_RECV, message), coordinator)
    for _ in range(50):
        if chat.bot.log[-1].get("m"):
            break
        await asyncio.sleep(0.1)
    sent = [call for call in radio.calls if call[0] == "send_chan_msg"]
    assert [call[1:3] for call in sent] == [(1, "Ktoś: 1 hop przez Wieża, SNR 4,5 dB, 3,5 °C")]
    assert last(chat, hass_admin_user, "mc:c:Rodzina")["n"] == "Bot"


async def test_control(hass, world, monkeypatch):
    """Polecenie z kanału zapala światło tylko raz, nagranie już nie."""
    chat, coordinator, radio = world
    monkeypatch.setattr("custom_components.mesh_radio_chat.bot.random.uniform", lambda _low, _high: 0)
    hass.config.language = "pl"
    assert await async_setup_component(hass, "input_boolean", {"input_boolean": {"lampa": None}})
    rule = {"on": True, "chats": ["mc:c:Rodzina"], "words": ["włącz światło"], "limits": {"gap": 0, "person": 0}}
    rule |= {"answer": "Światło: {wynik}", "action": {"entity": "input_boolean.lampa", "service": "turn_on"}}
    await chat.async_set_bot({"on": True, "mode": "careful", "rules": [rule]})
    # Sekunda własnej odpowiedzi jest w MeshCore zarezerwowana, więc polecenie musi być z innej
    now = int(time.time()) - 30

    async def send():
        key = create_message_correlation_key(1, now)
        coordinator._pending_rx_logs[key] = [{"path": "", "path_len": 0, "timestamp": now}]
        message = {"text": "Ktoś: włącz światło", "channel_idx": 1, "path_len": 0, "sender_timestamp": now}
        await handle_channel_message(Event(EventType.CHANNEL_MSG_RECV, message), coordinator)
        for _ in range(50):
            if chat.bot.log[-1].get("m") or chat.bot.log[-1].get("x"):
                break
            await asyncio.sleep(0.1)

    await send()
    assert hass.states.get("input_boolean.lampa").state == "on"
    assert [call[2] for call in radio.calls if call[0] == "send_chan_msg"] == ["Światło: włączone"]
    await hass.services.async_call("input_boolean", "turn_off", {"entity_id": "input_boolean.lampa"}, blocking=True)
    await send()
    assert hass.states.get("input_boolean.lampa").state == "off"
    assert chat.bot.log[-1]["x"] == "again"


def test_login_button_is_still_there():
    """Ponowne logowanie używa przycisku MeshCore, bo hasło zna tylko ta integracja."""
    source = Path(meshcore_button.__file__).read_text()
    assert '_repeater_{self.pubkey_prefix}_refresh_firmware"' in source


async def test_trace(hass, world):
    """Prawdziwe polecenia MeshCore: pakiet z trasą i odpowiedź rozpoznana po numerze."""
    chat, coordinator, radio = world
    second = "bb22" + "0" * 60
    coordinator._contacts[second] = {"adv_name": "Komin", "public_key": second, "type": 2, "out_path_len": -1}
    station = chat.station()
    coordinator._merged_contacts = None  # MeshCore zapamiętuje połączoną listę
    await station.node.async_refresh(True)

    def answer(_auth, tag, flags, path):
        assert flags == 0
        path_back = [{"hash": f"{code:02x}", "snr": 3.5 - i} for i, code in enumerate(path)] + [{"snr": 7.25}]
        for number, back in ((tag + 1, []), (tag, path_back)):
            payload = {"tag": number, "path": back}
            fire_raw_event(hass, coordinator.config_entry, event_type=str(EventType.TRACE_DATA), payload=payload)
        return Event(EventType.MSG_SENT, {"type": 0, "suggested_timeout": 4000})

    radio.script["send_trace"] = answer
    got = await station.tracer.async_run(TOWER[:12], [second[:12]], chat.book, station.network)
    sent = next(call for call in radio.calls if call[0] == "send_trace")
    assert bytes(sent[4]) == bytes.fromhex("bbaabb")
    assert [stop["name"] for stop in got["stops"]] == ["Komin", "Wieża", "Komin"]
    assert got["snr"] == [3.5, 2.5, 1.5, 7.25]
    with pytest.raises(Exception, match="") as error:
        await station.tracer.async_run(TOWER[:12], [], chat.book, station.network)
    assert error.value.code == "trace_wait"

    # Automatycznie: droga zapamiętana w węźle, ze skrótami po 2 bajty
    station.tracer._last = -1000
    coordinator._contacts[TOWER] |= {
        "added_to_node": True,
        "out_path_len": 1,
        "out_path_hash_mode": 1,
        "out_path": "bb22",
    }
    coordinator._merged_contacts = None  # MeshCore zapamiętuje połączoną listę
    await station.node.async_refresh(True)
    radio.calls.clear()
    got = await station.tracer.async_run(TOWER[:12], None, chat.book, station.network)
    assert bytes(next(call for call in radio.calls if call[0] == "send_trace")[4]) == bytes.fromhex("bbaabb")
    assert got["stops"][0]["name"] == "Komin"

    # Cudzy, niezapisany przekaźnik: droga z jego ogłoszenia, najkrótsza z kopii
    coordinator._contacts[TOWER] |= {"out_path_len": -1}
    coordinator._merged_contacts = None
    await station.node.async_refresh(True)
    station.network.ways.clear()
    station.network.tails.clear()
    advert = {"route_typename": "FLOOD", "payload_type": 4, "adv_type": 2, "adv_key": TOWER, "path_hash_size": 2}
    for path in ("cc33bb22", "bb22"):
        fire_raw_event(
            hass,
            coordinator.config_entry,
            event_type=str(EventType.RX_LOG_DATA),
            payload=advert | {"path": path, "path_len": len(path) // 4},
        )
    await hass.async_block_till_done()
    assert station.network.ways[TOWER[:12]][1] == ["bb22"]
    radio.calls.clear()
    known = station.tracer.known(TOWER[:12], chat.book, station.network)
    assert (known["source"], known["codes"]) == ("heard", ["bb22"])
    assert known["stops"] == [{"name": "Komin", "key": second[:12]}]
    assert known["t"]
    assert radio.calls == []  # samo pokazanie drogi niczego nie nadaje
    station.tracer._last = -1000
    got = await station.tracer.async_run(TOWER[:12], None, chat.book, station.network)
    assert [stop["name"] for stop in got["stops"]] == ["Komin", "Wieża", "Komin"]
    # Droga pokazana na stronie obowiązuje, nawet gdy w międzyczasie przyszła inna
    station.tracer._last = -1000
    radio.calls.clear()
    await station.tracer.async_run(TOWER[:12], None, chat.book, station.network, shown=[])
    assert bytes(next(call for call in radio.calls if call[0] == "send_trace")[4]) == bytes.fromhex("aa")
    station.network.ways.clear()
    station.network.tails.clear()
    assert station.tracer.known(TOWER[:12], chat.book, station.network)["source"] == ""
    assert station.tracer.known(TOWER[:12], chat.book, station.network, True)["source"] == "ask"
    station.tracer._last = -1000
    with pytest.raises(Exception, match="") as error:
        await station.tracer.async_run(TOWER[:12], None, chat.book, station.network)
    assert error.value.code == "trace_no_way"


async def test_channel_with_key(hass, world, hass_admin_user):
    """Klucz idzie prosto do węzła i nie trafia do żadnego zdarzenia."""
    chat, coordinator, radio = world
    secret, slots = "ab" * 16, {0: "Public", 1: "Rodzina"}
    events = []
    hass.bus.async_listen("*", lambda event: events.append(repr(event.data)))

    def write(index, name, key=None):
        slots[index] = name
        return Event(EventType.OK, {})

    radio.script["set_channel"] = write
    radio.script["get_channel"] = lambda index: Event(
        EventType.CHANNEL_INFO, {"channel_idx": index, "channel_name": slots.get(index, "")}
    )
    station = chat.station()
    coordinator._setup_channel_info_listener()
    await station.node.async_add_channel("Sąsiedzi", bytes.fromhex(secret))
    sent = next(call for call in radio.calls if call[0] == "set_channel")
    assert sent[1:4] == (2, "Sąsiedzi", bytes.fromhex(secret))
    await hass.async_block_till_done()
    assert not any(secret in text or repr(bytes.fromhex(secret)) in text for text in events)

    station.node.channels = {"Public": 0, "Rodzina": 1, "Sąsiedzi": 2}
    await chat.async_set_settings({"accounts": {"ala": {"channels": ["Rodzina", "Sąsiedzi"]}}, "alarm": "Rodzina"})
    await chat.async_remove_channel(station, "Rodzina", True)
    assert [call for call in radio.calls if call[0] == "set_channel"][-1][1:4] == (1, "", bytes(16))
    assert chat.settings["accounts"]["ala"]["channels"] == ["Sąsiedzi"]
    assert chat.settings["alarm"] == ""
    # Pod tym numerem jest już inny kanał: nic nie kasujemy
    station.node.channels = {"Public": 0, "Rodzina": 2}
    count = len([call for call in radio.calls if call[0] == "set_channel"])
    with pytest.raises(Exception, match="") as error:
        await station.node.async_remove_channel("Rodzina")
    assert error.value.code == "channel_moved"
    assert len([call for call in radio.calls if call[0] == "set_channel"]) == count


async def test_forget_conversation(hass, world, hass_admin_user):
    """Cała rozmowa prywatna znika z historii, a kanału tak usunąć się nie da."""
    chat, coordinator, _ = world
    conv = f"mc:d:{FRIEND[:12]}"
    message = {"text": "prywatnie", "pubkey_prefix": FRIEND[:12], "path_len": 255, "SNR": 2.0}
    handle_contact_message(Event(EventType.CONTACT_MSG_RECV, message), coordinator)
    await hass.async_block_till_done()
    assert last(chat, hass_admin_user, conv)["m"] == "prywatnie"
    await chat.async_forget(conv)
    assert chat.async_messages(hass_admin_user, conv, None)["messages"] == []
    assert conv not in [item["id"] for item in chat.async_state(hass_admin_user)["convs"]]
    with pytest.raises(Exception, match="") as error:
        await chat.async_forget("mc:c:Rodzina")
    assert error.value.code == "not_allowed"
