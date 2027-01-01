"""Węzeł MeshCom na udawanej integracji i udawanej stronie węzła: nic nie wychodzi w radio."""

import asyncio
from datetime import UTC, datetime
import json
import pathlib
import sys
import types
import unittest
from unittest.mock import MagicMock
from urllib.parse import unquote

import test_chat
from test_chat import ADMIN, HomeAssistantError, chat_module

cm = __import__("mrc.meshcom", fromlist=["x"])
wezel = __import__("mrc.cm_wezel", fromlist=["x"])
opis = __import__("mrc.cm_opis", fromlist=["x"])
pomiary = __import__("mrc.pomiary", fromlist=["x"])
NetworkError = cm.NetworkError
LOADED = cm.ConfigEntryState.LOADED


MOCK = pathlib.Path(__file__).parent / "przegladarka/meshcom.js"


def mock():
    """Opis i przykładowe wartości wszystkich ustawień dla udawanego serwera."""
    values = {}
    for ident, row in opis.KINDS.items():
        sample = {"bool": False, "int": 5, "float": 1, "text": "", "secret": False, "groups": [260, 26012]}.get(row[1])
        values[ident] = row[2][0][0] if row[1] == "enum" else sample
    values |= {"radio.setctry": "15", "radio.txpower": 22, "radio.maxhop": 4, "radio.mesh": True, "who.setname": "Robert", "link.wifi": True, "link.extudp": True, "screen.maxv": 4.2, "sensors.bme": True}  # fmt: skip
    data = {"fields": wezel._by_section([opis.field(ident) for ident in opis.KINDS]), "values": values}
    return f"// Z test_meshcom.py, nie poprawiaj ręcznie\nexport const settings = {json.dumps(data, ensure_ascii=False)};\n"


class Refused(cm.ServiceValidationError):
    def __init__(self, key):
        super().__init__(key)
        self.translation_key = key


class Page:
    """Strona węzła: te same odpowiedzi, co w firmware."""

    def __init__(self):
        self.asked = []
        self.fail = None
        self.values = {
            "setname": "Robert", "setgrc": "260;26012;0;0;0;0;", "nomsgall": "off", "setctry": "15", "txpower": "22",
            "maxhop": "4", "mesh": "on", "gps": "off", "setalt": "90", "posprec": "0.1", "wifi": "on", "ble": "on",
            "tz": "CET-1CEST", "utcoffset": "1.0", "maxv": "4.240", "bme": "on", "beepmeldm": "0", "autime": "03:00",
            "aprswx": "off",
        }  # fmt: skip

    async def _fetch(self, paths):
        if self.fail:
            raise self.fail
        return [self.answer(path) for path in paths]

    def answer(self, path):
        self.asked.append(path)
        name, _, text = path.partition("?")[2].partition("=")
        if path.startswith("/callfunction"):
            return 200, "{}"
        if path.startswith("/setparam"):
            text = unquote(text).removesuffix(" confirm")
            if name in ("setlat", "setlon", "setpwd"):
                return 200, json.dumps({"returncode": 0, name: text})
            if name == "txpower" and int(text) > 22:
                return 422, json.dumps({"returncode": 1, name: self.values[name]})
            self.values[name] = f"{text};" if name == "setgrc" else text
        if name not in self.values:
            return 422, json.dumps({"returncode": 2, name: ""})
        return 200, json.dumps({"returncode": 0, name: self.values[name]})


class Remote:
    def __init__(self):
        status = types.SimpleNamespace(tx_power_min=2, tx_power_max=22)
        self.row = types.SimpleNamespace(
            callsign="SQ3I-99", switches={}, tx_power=None, led=None, status=status, status_read=None
        )
        self.remotes, self.orders, self.error = {"sub": self.row}, [], None

    async def async_command(self, ident, command, args=""):
        if self.error:
            raise self.error
        self.orders.append((ident, command, args))
        if command == "status":
            self.row.switches, self.row.tx_power = {"gps": True, "mesh": False}, 20
            self.row.status_read = datetime.now(UTC)
        elif command == "txpower":
            self.row.tx_power = int(args)
        elif args in ("on", "off"):
            self.row.switches[command] = args == "on"


class MeshcomTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        test_chat.saved.clear()
        self.on, self.sent, self.errors, self.echo = {}, [], [], True
        self.hass = MagicMock()
        self.hass.loop = asyncio.get_running_loop()
        self.hass.bus.async_listen = lambda name, handler: self.on.__setitem__(name, handler) or (lambda: None)
        self.hass.async_create_background_task = lambda job, name: asyncio.create_task(job)
        self.hass.async_create_task = lambda job: job.close()
        self.hass.services.async_call = self.call
        self.page, self.remote, self.history = Page(), Remote(), []
        heard = datetime.fromtimestamp(50, UTC)
        station = types.SimpleNamespace
        self.inner = station(
            active=True, last_packet=heard, node_groups=["260"], sending_enabled=True, web_firmware="4.42a",
            position=station(latitude=52.3, longitude=18.0), battery_level=90, battery_voltage=4.1,
            stations={
                "SP3ABC-12": station(last_heard=heard, latitude=52.2, longitude=18.1, hops=0, snr=7, path=[], battery=80),
                "SP3ABC-1": station(last_heard=heard, latitude=None, longitude=None, hops=2, snr=-3, path=["SP3ABC-12"]),
            },
        )  # fmt: skip
        self.web = station(client=self.page, data=station(info=None, radio=None), last_update_success=True)
        self.runtime = station(
            node=self.inner, web=self.web, kiss=None, remote=self.remote,
            chat=station(async_subscribe=lambda listener: self.history.append(listener) or (lambda: None)),
        )  # fmt: skip
        self.entry = station(
            domain="meshcom", state=LOADED, title="Dom", data={"callsign": "SQ3I-1"}, options={"groups": ["9"]},
            runtime_data=self.runtime,
        )  # fmt: skip
        self.hass.config_entries.async_get_entry = lambda ident: self.entry
        self.node = cm.Meshcom(self.hass, "cm1")
        self.chat = chat_module.Chat(self.hass, [self.node])
        await self.chat.async_start()
        self.station = self.chat.station()

    async def asyncTearDown(self):
        await self.chat.async_stop()

    def fire(self, name, entry="cm1", **data):
        self.on[f"meshcom_{name}"](types.SimpleNamespace(data={"entry_id": entry, **data}))

    async def call(self, domain, service, data, **more):
        self.sent.append((data["destination"], data["message"]))
        if self.errors:
            raise self.errors.pop(0)
        if self.echo:
            to = data["destination"]
            kind = "broadcast" if to == "*" else "group" if to.isdigit() else "direct"
            self.hass.loop.call_soon(
                lambda: self.fire("message", is_own=True, destination=to, destination_kind=kind, text=data["message"], msg_id=f"0000{len(self.sent)}")
            )  # fmt: skip

    def rows(self, conv):
        return self.chat._messages.get(conv, [])

    async def test_identity_and_groups(self):
        self.assertEqual((self.node.tag, self.node.node_name, self.node.online), ("sq3i-1", "SQ3I-1", True))
        self.assertEqual(self.node.channels, {"*": 0, "260": 260, "9": 9})
        # Podobny znak to ktoś inny
        self.assertEqual(self.node.contact("sp3abc-1")["adv_name"], "SP3ABC-1")
        self.assertIsNone(self.node.contact("sp3abc"))
        convs = {row["id"]: row for row in self.chat.async_state(ADMIN)["convs"]}
        self.assertTrue(convs["cm:c:260"]["public"])
        self.assertTrue(convs["cm:c:*"]["public"])

    async def test_receive(self):
        base = {"is_own": False, "to_me": True, "path": ["SP3ABC-12"], "rssi": -90, "snr": 5, "via_server": False}
        self.fire("message", sender="SP3ABC-1", destination="260", destination_kind="group", text="Cześć", msg_id="A", **base)
        self.fire("message", sender="SP3ABC-1", destination="SQ3I-1", destination_kind="direct", text="Hej", msg_id="B", **base)
        self.fire("message", sender="SP3ABC-1", destination="777", destination_kind="group", text="Obca", msg_id="C", **base)
        self.fire("message", entry="inny", sender="X", destination="260", destination_kind="group", text="Nie", **base)
        self.fire("message", sender="SP3ABC-1", destination="SP3XYZ", destination_kind="direct", text="Nie", **{**base, "to_me": False})
        ((group,), (direct,)) = self.rows("cm:c:260"), self.rows("cm:d:sp3abc-1")
        self.assertEqual((group["m"], group["s"], group["k"]), ("Cześć", "SP3ABC-1", "sp3abc-1"))
        self.assertEqual(direct["m"], "Hej")
        self.assertEqual({conv for conv in self.chat._messages if self.rows(conv)}, {"cm:c:260", "cm:d:sp3abc-1"})

    async def test_send_to_group(self):
        await self.chat.async_send(ADMIN, "cm:c:260", "Dzień dobry")
        (row,) = self.rows("cm:c:260")
        self.assertEqual((row["m"], self.sent), ("Dzień dobry", [("260", "Dzień dobry")]))
        self.assertNotIn("heard", row["x"] or {})
        # Ktoś ją powtórzył: integracja pokazuje to tylko w swojej historii
        self.history[0]("echo", {"id": "00001", "echoes": [{}]})
        self.assertTrue(self.rows("cm:c:260")[0]["x"]["heard"])

    async def test_send_direct(self):
        await self.chat.async_send(ADMIN, "cm:d:sp3abc-12", "Jesteś?")
        self.assertEqual(self.sent, [("SP3ABC-12", "Jesteś?")])
        (row,) = self.rows("cm:d:sp3abc-12")
        self.fire("delivery_update", msg_id="00001", status="heard_by_node")
        self.assertFalse(row["x"].get("end"))
        self.fire("delivery_update", msg_id="00001", status="rejected")
        self.assertEqual((row["x"]["ack"], row["x"]["why"]), (False, "CM_REJECTED"))
        self.fire("delivery_update", msg_id="00001", status="delivered")
        self.assertTrue(self.rows("cm:d:sp3abc-12")[0]["x"]["ack"])

    async def test_refusals(self):
        for key, code in (("sending_disabled", "cm_off"), ("invalid_message", "cm_text"), ("inne", "failed")):
            self.errors = [Refused(key)]
            with self.assertRaises(NetworkError) as caught:
                await self.chat.async_send(ADMIN, "cm:c:260", "x")
            self.assertEqual(caught.exception.code, code)
        self.errors = [cm.Unauthorized()]
        with self.assertRaises(NetworkError) as caught:
            await self.chat.async_send(ADMIN, "cm:c:260", "x")
        self.assertEqual(caught.exception.code, "cm_account")
        self.assertEqual(self.rows("cm:c:260"), [])

    async def test_waits_for_limit(self):
        old, cm._PACE = cm._PACE, 0.01
        self.addCleanup(setattr, cm, "_PACE", old)
        self.errors = [Refused("rate_limited"), Refused("rate_limited")]
        await self.chat.async_send(ADMIN, "cm:c:260", "Poczekam")
        self.assertEqual((len(self.sent), len(self.rows("cm:c:260"))), (3, 1))

    async def test_silent_node(self):
        old, cm._ECHO = cm._ECHO, 0.01
        self.addCleanup(setattr, cm, "_ECHO", old)
        self.echo = False
        with self.assertRaises(NetworkError) as caught:
            await self.chat.async_send(ADMIN, "cm:c:260", "x")
        self.assertEqual((caught.exception.code, self.node._mine), ("cm_unsure", []))

    async def test_sent_elsewhere(self):
        self.fire("message", is_own=True, destination="260", destination_kind="group", text="Ze strony", msg_id="F")
        await asyncio.sleep(0)
        (row,) = self.rows("cm:c:260")
        self.assertEqual((row["m"], row["o"]), ("Ze strony", 1))

    async def test_goes_silent(self):
        self.inner.active, self.web.last_update_success = False, False
        await self.node.async_probe()
        self.assertFalse(self.node.online)
        with self.assertRaises(NetworkError) as caught:
            await self.chat.async_send(ADMIN, "cm:c:260", "x")
        self.assertEqual((caught.exception.code, self.sent), ("node_down", []))

    # ---- ustawienia ----

    async def test_settings(self):
        com = self.station.manager
        data = await com.async_settings()
        self.assertEqual(data["values"]["groups.setgrc"], [260, 26012])
        self.assertEqual((data["values"]["radio.txpower"], data["values"]["place.posprec"]), (22, "0.1"))
        fields = {row["id"] for rows in data["fields"].values() for row in rows}
        self.assertNotIn("sensors.811", fields)  # ten węzeł go nie ma
        self.assertIs(data["values"]["link.setpwd"], False)
        # O hasła i nazwę Wi-Fi węzeł nie jest nawet pytany
        for word in ("setpwd", "setssid", "aprsispass", "config.json", "webpwd"):
            self.assertFalse([path for path in self.page.asked if word in path], word)
        self.page.asked.clear()
        await com.async_settings()
        self.assertEqual(self.page.asked, [])

    async def test_save(self):
        com = self.station.manager
        await com.async_settings()
        self.page.asked.clear()
        changes = {"link.wifi": False, "groups.setgrc": [260, 262], "who.setname": "Ala i Ola", "link.setpwd": "tajne hasło"}
        data = await com.async_save(changes, who="Robert")
        self.assertEqual(data["values"]["groups.setgrc"], [260, 262])
        self.assertEqual(
            self.page.asked,
            ["/setparam/?setgrc=260%3B262%3B0%3B0%3B0%3B0", "/setparam/?setname=Ala%20i%20Ola", "/setparam/?setpwd=tajne%20has%C5%82o", "/setparam/?wifi=off%20confirm"],
        )  # fmt: skip
        (row,) = await com.async_sets()
        self.assertEqual((row["by"], row["values"]["who.setname"]), ("Robert", "Robert"))
        found = {item["name"]: (item["before"], item["after"]) for item in row["changes"]}
        self.assertEqual(found["link.wifi"], (True, False))
        self.assertEqual(found["link.setpwd"], (None, None))
        self.assertNotIn("tajne", repr(test_chat.saved[com._store.key]))

    async def test_refused_value(self):
        com = self.station.manager
        await com.async_settings()
        with self.assertRaises(NetworkError) as caught:
            await com.async_save({"radio.txpower": 27}, who="Robert")
        self.assertEqual((caught.exception.code, caught.exception.detail), ("cm_refused", "radio.txpower"))
        self.assertEqual(com.settings()["values"]["radio.txpower"], 22)
        self.assertEqual(await com.async_sets(), [])  # nic się nie zmieniło, więc nie ma wpisu
        for wrong in ({"radio.txpower": 99}, {"radio.txpower": "1"}, {"who.setname": "x --reboot"}, {"who.setname": "a\nb"}, {"groups.setgrc": [0]}, {"sensors.811": True}, {"place.posprec": "5"}, {"obce": 1}):  # fmt: skip
            with self.assertRaises(NetworkError) as caught:
                await com.async_save(wrong)
            self.assertEqual(caught.exception.code, "bad_value", wrong)

    async def test_page_errors(self):
        class WebAuthError(Exception):
            pass

        for error, code in ((WebAuthError("x"), "cm_login"), (OSError("x"), "cm_no_page")):
            self.page.fail = error
            with self.assertRaises(NetworkError) as caught:
                await self.station.manager.async_settings()
            self.assertEqual(caught.exception.code, code)

    async def test_actions_and_place(self):
        com = self.station.manager
        await com.async_action("sendpos")
        await com.async_position({"lat": 52.25, "lon": 18.5})
        self.assertEqual(self.page.asked, ["/callfunction/?sendpos", "/setparam/?setlat=52.250000", "/setparam/?setlon=18.500000"])
        with self.assertRaises(NetworkError):
            await com.async_action("reset")

    async def test_info_and_nodes(self):
        info = await self.station.manager.async_info()
        self.assertEqual((info["net"], info["version"], info["battery"], info["link"]), ("cm", "4.42a", 90, "udp"))
        rows = {row["name"]: row for row in await self.station.manager.async_nodes()}
        self.assertEqual((rows["SP3ABC-12"]["hops"], rows["SP3ABC-12"]["snr"], rows["SP3ABC-1"]["snr"]), (0, 7, None))
        self.assertGreater(rows["SP3ABC-12"]["km"], 5)

    async def test_far_node(self):
        com = self.station.manager
        (node,) = [row for row in self.chat.async_state(ADMIN)["nodes"]]
        self.assertEqual(node["far"], [{"key": "sq3i-99", "name": "SQ3I-99"}])
        data = await com.async_settings("sq3i-99")
        self.assertEqual((data["values"], data["read"], self.remote.orders), ({}, {}, []))
        await com.async_read(["radio"], "sq3i-99")
        data = com.settings("sq3i-99")
        self.assertEqual(data["values"], {"radio.mesh": False, "place.gps": True, "radio.txpower": 20})
        await com.async_save({"radio.txpower": 14, "place.gps": False}, "sq3i-99", "Robert")
        self.assertEqual(self.remote.orders[1:], [("sub", "txpower", "14"), ("sub", "gps", "off")])
        self.assertEqual(self.page.asked, [])
        (row,) = await com.async_sets(far="sq3i-99")
        self.assertEqual({item["name"]: item["before"] for item in row["changes"]}, {"radio.txpower": 20, "place.gps": True})
        self.remote.error = HomeAssistantError("x")
        self.remote.error.translation_key = "rm_no_answer"
        with self.assertRaises(NetworkError) as caught:
            await com.async_action("reboot", "sq3i-99")
        self.assertEqual(caught.exception.code, "cm_no_answer")

    async def test_mock_for_browser(self):
        """Próby ekranu używają tych samych pól, co serwer. Plik odnawia: python tests/test_meshcom.py zapisz."""
        self.assertEqual(MOCK.read_text(encoding="utf-8"), mock())

    async def test_description(self):
        """Każde pole ma obie nazwy, a wartość przechodzi przez zapis i odczyt."""
        for ident, row in opis.KINDS.items():
            made = opis.field(ident)
            self.assertTrue(all(made["texts"][language][0] for language in ("pl", "en")), ident)
            sample = {"bool": True, "int": 5, "float": 1.5, "text": "A", "secret": "A", "groups": [7]}.get(row[1])
            if row[1] == "enum":
                sample = row[2][0][0]
            elif row[1] in ("int", "float") and row[2]:
                sample = row[2][1]
            text = opis.write(ident, sample)
            self.assertEqual(opis.read(ident, text), sample, ident)


if __name__ == "__main__":
    if "zapisz" in sys.argv:
        MOCK.write_text(mock(), encoding="utf-8")
    else:
        unittest.main()
