"""Martwy węzeł, pytania do przekaźnika i pilnowanie, bez radia."""

import asyncio
import sys
import time
import types
import unittest
from unittest.mock import patch

from test_chat import meshcore

czujka, wezel, nastawy = (sys.modules[f"mrc.{name}"] for name in ("czujka", "wezel", "nastawy"))
KEY = "aa1100000000"


class DeadNode(unittest.IsolatedAsyncioTestCase):
    """Węzeł bez prądu, który integracja MeshCore dalej pokazuje jako połączony."""

    def setUp(self):
        class Linked(meshcore.MeshCore):
            _linked = True
            node_name = "WEZEL"

        self.node = Linked(None, "wpis")
        self.answers, self.asked = [{"level": 4100}], 0

        async def command(text):
            self.assertEqual(text, "get_bat")
            self.asked += 1
            answer = self.answers[0]
            if isinstance(answer, Exception):
                raise answer
            return answer

        self.node.async_command = command

    def quiet(self):
        self.node._sign = time.monotonic() - 100

    async def test_silent_and_back(self):
        await self.node.async_probe()
        await self.node.async_probe()
        self.assertEqual(self.asked, 1)  # niedawno dał znak życia
        self.quiet()
        await self.node.async_probe()
        self.answers = [meshcore.NetworkError("failed")]
        self.quiet()
        await self.node.async_probe()
        self.assertTrue(self.node.online)  # jedna zgubiona odpowiedź nic nie znaczy
        await self.node.async_probe()
        self.assertEqual((self.node.online, self.node.silent), (False, True))
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.node.async_ready()
        self.assertEqual(caught.exception.code, "node_silent")
        self.node.heard()
        self.assertTrue(self.node.online)

    async def test_busy_network(self):
        """Węzeł w ruchliwej sieci nie milczał ani minuty, a potem stracił prąd (30.12.2026)."""
        self.node.heard()
        for _ in range(3):
            await self.node.async_probe()  # pakiety idą cały czas, pytamy tylko raz, na początku
        self.assertEqual(self.asked, 1)
        self.answers = [meshcore.NetworkError("no_reply")]
        self.quiet()
        await self.node.async_probe()
        await self.node.async_probe()
        self.assertFalse(self.node.online)
        self.assertGreater(self.node.quiet_for, 99)

    async def test_send_checks_first(self):
        """Tuż po zaniku prądu wysyłanie samo sprawdza węzeł, zamiast czekać pół minuty."""
        self.quiet()
        await self.node.async_ready()
        self.answers = [meshcore.NetworkError("no_reply")]
        self.quiet()
        with self.assertRaises(meshcore.NetworkError):
            await self.node.async_ready()
        self.assertEqual(self.asked, 3)

    async def test_node_that_cannot_answer(self):
        """Gdy pytania kontrolnego nie da się zadać, zostaje to, co mówi integracja MeshCore."""
        self.answers = [{"event": "command_ok"}]
        for answer in (*self.answers, meshcore.NetworkError("no_node"), meshcore.NetworkError("traffic_policy")):
            self.answers = [answer]
            for _ in range(4):
                self.quiet()
                await self.node.async_probe()
            self.assertTrue(self.node.online)


class Questions(unittest.IsolatedAsyncioTestCase):
    """Pytania przez radio, w którym giną odpowiedzi."""

    def setUp(self):
        self.lost, self.sent = {}, []
        self.values = {name: "1" for name in nastawy.RELAY_SETTINGS} | {
            "name": "Wieża",
            "repeat": "on",
            "loop.detect": "off",
            "advert.interval": "60",
            "flood.advert.interval": "12",
            "dutycycle": "50.0%",
            "radio": "869.618,62.5,8,8",
            "radio.rxgain": "on",
            "radio.fem.rxgain": "on",
            "radio.fem.txgain": "off",
            "cad": "off",
            "txdelay": "0.5",
            "direct.txdelay": "0.300000012",
            "rxdelay": "0.0",
            "owner.info": "",
            "advert.loc": "prefs",
        }
        self.extra = {
            "powersaving": "off",
            "region home": " home is #wlkp",
            "region default": " default scope is <null>",
        }
        node = types.SimpleNamespace(tag="aaaaaa", entry_id="wpis", contact=lambda _key: {"out_path_len": 0})
        self.saved = []

        class Store:
            def __init__(_self, *_args, **_more):
                pass

            async def async_save(_self, data):
                self.saved.append(data)

            def async_delay_save(_self, *_args):
                pass

        patcher = patch.object(wezel, "Store", Store)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.nodes = wezel.Nodes(None, node)
        self.nodes.tracked = lambda: {KEY: "Wieża"}
        self.regions = ["*"]

        async def command(text):
            order = text.split(", ", 1)[1].strip(')"')
            self.sent.append(order)
            if self.lost.get(order, 0) > 0:
                self.lost[order] -= 1
                return {}
            self.nodes.on_direct(KEY, self.reply(order))
            return {}

        node.async_command = command
        for name, value in (("REPLY_TIMEOUT", 0.02), ("DRAIN", 0)):
            patcher = patch.object(wezel, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def reply(self, order):
        words = order.split(" ")
        if words[0] == "get":
            return f"> {self.values[words[1]]}" if words[1] in self.values else f"??: {words[1]}"
        if words[0] == "set":
            self.values[words[1]] = f"{words[2]}.0%" if words[1] == "dutycycle" else " ".join(words[2:])
            return "OK"
        if order in self.extra:
            return self.extra[order]
        if words[0] == "tempradio":
            return "OK - temp params for 10 mins"
        if words[0] == "powersaving":
            self.extra["powersaving"] = words[1]
            return f"{words[1]} - Immediate effect"
        if order == "region":
            return "\n".join(f"{' ' * (name != '*')}{name} F" for name in self.regions)
        if words[:2] == ["region", "put"]:
            self.regions = [*dict.fromkeys([*self.regions, words[2]])]
        if words[:2] == ["region", "remove"]:
            if words[2] not in self.regions:
                return "Err - not found"
            self.regions.remove(words[2])
        return "v1.19.0" if order == "ver" else "OK"

    def row(self):
        return self.nodes._saved[KEY]

    async def read(self, part, rest=False):
        await self.nodes.async_relay_read(KEY, lambda: None, part, rest)

    async def test_lost_answer_is_asked_again(self):
        self.lost = {"get tx": 2}
        await self.read("basic")
        self.assertEqual(self.sent.count("get tx"), 3)
        self.assertEqual(self.row()["parts"]["v"]["basic"]["missing"], [])
        self.assertEqual((self.row()["settings"]["v"]["name"], self.row()["version"]["v"]), ("Wieża", "v1.19.0"))
        self.assertNotIn("get repeat", self.sent)  # dział czyta tylko swoje

    async def test_missing_and_finish(self):
        self.lost = {"get loop.detect": 3}
        await self.read("forward")
        self.assertEqual(self.row()["parts"]["v"]["forward"]["missing"], ["loop.detect"])
        self.assertEqual(self.row()["settings"]["v"]["advert.interval"], "60")  # brak jednego nie przerwał reszty
        self.sent.clear()
        await self.read("forward", True)
        self.assertEqual((self.sent, self.row()["parts"]["v"]["forward"]["missing"]), (["get loop.detect"], []))

    async def test_out_of_range(self):
        """Po dwóch ustawieniach bez odpowiedzi dalsze pytania tylko zajmowałyby eter."""
        self.lost = {f"get {name}": 9 for name in nastawy.RELAY_SETTINGS}
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.read("forward")
        self.assertEqual((caught.exception.code, len(self.sent)), ("no_reply", 6))
        self.assertNotIn(KEY, self.nodes._saved)

    async def test_late_answer_does_not_fit(self):
        """Przekaźnik nie pisze, o które ustawienie chodzi, więc odpowiedź musi pasować do pytania."""
        for name, text, good in (
            ("repeat", "> 64", False),
            ("repeat", "> off", True),
            ("tx", "> on", False),
            ("tx", "OK", False),
            ("path.hash.mode", "> 64", False),
            ("tx", "Error, unknown", True),
        ):
            self.assertEqual(nastawy.fits_setting(name, text), good, (name, text))

    async def test_advanced(self):
        """Odpowiedzi firmware 1.19: procenty, ułamki, opisy zamiast „> wartość” i nieznane ustawienia."""
        for name in ("radio.fem.rxgain", "radio.fem.txgain"):
            del self.values[name]  # ta płytka nie ma wzmacniacza
        await self.read("advanced")
        found = self.row()["settings"]["v"]
        self.assertEqual(self.row()["parts"]["v"]["advanced"]["missing"], [])
        self.assertNotIn("radio.fem.rxgain", found)
        wanted = {"dutycycle": "50", "direct.txdelay": "0.3", "rxdelay": "0", "powersaving": "off", "owner.info": ""}
        wanted |= {"region.home": "wlkp", "region.default": "<null>", "radio": "869.618,62.5,8,8"}
        self.assertEqual({name: found[name] for name in wanted}, wanted)
        for name, value, sent in (
            ("dutycycle", 10, "set dutycycle 10"),
            ("txdelay", 0.75, "set txdelay 0.750000"),
            ("powersaving", "on", "powersaving on"),
            ("owner.info", " SQ3I \n Poznań ", "set owner.info SQ3I|Poznań"),
        ):
            self.assertEqual((await self.nodes.async_relay_set(KEY, name, value))["state"], "same", name)
            self.assertIn(sent, self.sent)
        for name, value in (("dutycycle", 0), ("radio", "869.6,62.5,8,8"), ("owner.info", "a" * 101), ("cad", "x")):
            with self.assertRaises(meshcore.NetworkError):
                await self.nodes.async_relay_set(KEY, name, value)

    async def test_device(self):
        """Dane płytki: każda odpowiedź ma własny wzór, a czego płytka nie zna, tego nie ma."""
        self.values |= {
            "bootloader.ver": "0.9.2",
            "pwrmgt.source": "battery",
            "pwrmgt.bootreason": "Reset: Cold Boot; Shutdown: Low Voltage",
            "pwrmgt.bootmv": "4074 mV",
            "adc.multiplier": "1.752",
        }
        del self.values["gps"]
        self.extra |= {"board": "RAK 4631", "gps": "Error, gps provider not found"}
        await self.read("device")
        found = self.row()["settings"]["v"]
        self.assertEqual(self.row()["parts"]["v"]["device"]["missing"], [])
        self.assertEqual((found["board"], found["pwrmgt.source"]), ("RAK 4631", "battery"))
        self.assertEqual(found["pwrmgt.bootmv"], "4074 mV")
        self.assertNotIn("gps", found)
        # Cechy egzemplarza nie trafiają do zestawów i nie są do nich potrzebne
        self.assertEqual(self.nodes.settings(KEY), {})
        self.assertNotIn("device", self.nodes.missing(KEY))
        for name, text, good in (
            ("board", "> 20", False),
            ("board", "OK", False),
            ("gps", "> on, active, 7 sats 3s ago, continuous", True),
            ("gps", "gps provider not found", True),
            ("pwrmgt.source", "> 20", False),
            ("pwrmgt.bootmv", "ERROR: Power management not supported", True),
        ):
            self.assertEqual(nastawy.fits_setting(name, text), good, (name, text))

    async def test_battery(self):
        self.values["adc.multiplier"] = "1.700"

        async def status(key, tries=2):
            self.nodes._keep(key, "status", {"bat": 4000})

        self.nodes.async_relay_status = status
        for volts, code in ((9, "far_volts"), (0.4, "far_volts"), (True, "bad_value"), ("4", "bad_value")):
            with self.assertRaises(meshcore.NetworkError) as caught:
                await self.nodes.async_relay_battery(KEY, volts)
            self.assertEqual(caught.exception.code, code, volts)
        self.assertEqual((await self.nodes.async_relay_battery(KEY, 4.2))["state"], "same")
        self.assertIn("set adc.multiplier 1.785000", self.sent)
        await self.nodes.async_relay_battery(KEY, 0)
        self.assertIn("set adc.multiplier 0", self.sent)
        del self.values["adc.multiplier"]
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.nodes.async_relay_battery(KEY, 4.2)
        self.assertEqual(caught.exception.code, "no_adc")

    async def test_parent_region(self):
        self.extra["region"] = "* F\n pl F\n  wlkp^ F\n   poznan\n  maz F"
        await self.read("regions")
        above = {"*": "", "pl": "*", "wlkp": "pl", "poznan": "wlkp", "maz": "pl"}
        self.assertEqual(self.nodes.parents(KEY), above)
        self.sent.clear()
        await self.nodes.async_relay_region(KEY, "konin", "add", "wlkp")
        self.assertEqual(self.sent[:2], ["region put konin wlkp", "region save"])
        # Przeniesiony region zostaje wyłączony, choć firmware go przy tym włącza
        self.sent.clear()
        await self.nodes.async_relay_region(KEY, "poznan", "add", "maz")
        self.assertEqual(self.sent[:3], ["region put poznan maz", "region denyf poznan", "region save"])
        for region, parent, code in (("pl", "poznan", "region_loop"), ("pl", "pl", "region_loop"), ("x", "brak", "")):
            with self.assertRaises(meshcore.NetworkError) as caught:
                await self.nodes.async_relay_region(KEY, region, "add", parent)
            self.assertEqual(caught.exception.code, code or "bad_value")

    async def test_search_for_neighbours(self):
        lists = [["bb220000"], ["bb220000", "cc330000"]]

        async def command(text):
            if text.startswith("fetch_all_neighbours"):
                return {"neighbours": [{"pubkey": key, "snr": 5, "secs_ago": 3} for key in lists.pop(0)]}
            self.sent.append(text.split(", ", 1)[1].strip(')"'))
            self.nodes.on_direct(KEY, "OK - Discover sent")
            return {}

        self.nodes._node.async_command = command
        self.nodes._hass = types.SimpleNamespace(
            async_create_background_task=lambda job, _name: asyncio.get_running_loop().create_task(job)
        )
        await self.nodes.async_relay_neighbours(KEY)
        told = []
        with patch.object(wezel, "SEARCH", 0):
            await self.nodes.async_relay_search(KEY, lambda: told.append(1))
            self.assertEqual(self.nodes._searches[KEY]["state"], "waiting")
            with self.assertRaises(meshcore.NetworkError) as caught:
                await self.nodes.async_relay_search(KEY, lambda: None)
            self.assertEqual(caught.exception.code, "search_wait")
            await asyncio.gather(*self.nodes._tasks)
        self.assertEqual((told, self.nodes._searches[KEY]["state"]), ([1], "done"))
        rows = self.row()["neighbours"]["v"]
        self.assertEqual({row["key"]: row["new"] for row in rows}, {"bb220000": False, "cc330000": True})
        await self.nodes.async_relay_forget_neighbour(KEY, "bb220000")
        self.assertEqual(self.sent, ["discover.neighbors", "neighbor.remove bb220000"])
        self.assertEqual([row["key"] for row in self.row()["neighbours"]["v"]], ["cc330000"])
        for key in ("", "bb", "bb220000 x"):
            with self.assertRaises(meshcore.NetworkError):
                await self.nodes.async_relay_forget_neighbour(KEY, key)

    async def test_who_is_nearby(self):
        asked = []

        async def command(text):
            asked.append(text)
            return {}

        self.nodes._node.async_command = command
        self.assertIsNone(await self.nodes.async_nearby(False, str))
        await self.nodes.async_nearby(True, str)
        tag = int(asked[0].rstrip(")").rsplit(", ", 1)[1]).to_bytes(4, "little").hex()

        def packet(body, kind=11):
            self.nodes.on_packet({"payload": {"payload_type": kind, "pkt_payload": body, "snr": 7.5}})

        packet(f"92f6{tag}bb22000000000000")
        packet(f"92f600000000cc33000000000000")  # odpowiedź na cudze pytanie
        packet(f"92f6{tag}dd44000000000000", 2)
        packet("nie hex")
        found = await self.nodes.async_nearby(False, lambda code: f"?{code}")
        (row,) = found["rows"]
        self.assertEqual((row["name"], row["snr"], row["back"], row["type"]), ("?bb220000", 7.5, -2.5, 2))
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.nodes.async_nearby(True, str)
        self.assertEqual((caught.exception.code, len(asked)), ("search_wait", 1))

    async def test_radio(self):
        """Na próbę przekaźnik wraca sam, a na stałe trzeba wpisać jego nazwę."""
        await self.nodes.async_relay_radio(KEY, "radio_try", "869.525,250,11,5")
        self.assertIn("tempradio 869.525,250,11,5,10", self.sent)
        self.assertTrue(self.nodes.trying(KEY))
        self.assertFalse(await self.nodes.async_trials(time.time()))
        self.assertTrue(await self.nodes.async_trials(time.time() + 700))
        self.assertFalse(self.nodes.trying(KEY))
        for value in ("869.525,251,11,5", "1,250,11,5", "869.525,250,13,5", "bzdura"):
            with self.assertRaises(meshcore.NetworkError):
                await self.nodes.async_relay_radio(KEY, "radio_try", value)
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.nodes.async_relay_radio(KEY, "radio_keep", "869.525,250,11,5", "Inna")
        self.assertEqual(caught.exception.code, "bad_name")
        self.assertNotIn("reboot", self.sent)
        await self.nodes.async_relay_radio(KEY, "radio_keep", "869.525,250,11,5", "Wieża")
        self.assertEqual(self.sent[-3:], ["set radio 869.525,250,11,5", "get radio", "reboot"])

    async def test_sets(self):
        sets, progress = self.nodes.sets, lambda: None
        await sets.async_add(KEY, "Dom", {"gain": "2"}, progress)
        self.assertEqual(self.nodes.missing(KEY), [])
        self.sent.clear()
        with self.assertRaises(meshcore.NetworkError):
            await sets.async_add(KEY, "Dom", None, progress)  # nazwa zajęta
        for name, value in (("tx", 22), ("repeat", "off"), ("cad", "on")):
            await self.nodes.async_relay_set(KEY, name, value)
        await self.nodes.async_relay_region(KEY, "nowy", "add")
        listed = await sets.async_listed(KEY, {"gain": "5.5"})
        ((ident, diff),) = [(row["id"], [item["name"] for item in row["diff"]]) for row in listed["rows"]]
        self.assertEqual(diff, ["cad", "antenna", "region:nowy", "repeat", "tx"])  # moc na końcu
        # Przekaźnik milknie przy ostatnim: reszta zostaje, a czat wie, czego brakuje
        self.lost = {"set tx 1": 99, "get tx": 99}
        self.sent.clear()
        with self.assertRaises(meshcore.NetworkError):
            await sets.async_restore(KEY, ident, diff, {"gain": "5.5"}, progress, "Przed zmianą")
        self.assertEqual((sets.left[KEY]["items"], sets.left[KEY]["total"]), ([["tx", "1"]], 4))
        self.assertIn("region remove nowy", self.sent)
        self.assertEqual([row["name"] for row in sets.rows[KEY]], ["Dom", "Przed zmianą"])
        self.lost = {}
        await sets.async_finish(KEY, progress)
        self.assertEqual((sets.left, self.values["tx"]), ({}, "1"))
        self.assertEqual((await sets.async_listed(KEY, {"gain": "2"}))["rows"][0]["diff"], [])
        # Zmieniona nazwa chroni zestaw przed nadpisaniem przy następnym przywracaniu
        await sets.async_rename(KEY, sets.rows[KEY][1]["id"], "Maszt")
        self.assertFalse(sets.rows[KEY][1]["auto"])
        await sets.async_remove(KEY, ident)
        self.assertEqual([row["name"] for row in sets.rows[KEY]], ["Maszt"])

    async def test_new_node_has_no_sets(self):
        """Bez żadnego zestawu lista jest pusta, a nie błędna."""
        self.assertEqual((await self.nodes.sets.async_listed(KEY))["rows"], [])

    async def test_state_before_changes(self):
        """Kilka zmian jednej osoby to jeden stan, sprzed pierwszej. Przekaźnik nie jest o nic pytany."""
        sets = self.nodes.sets
        await sets.async_before(KEY, "Ala", ["tx"], None, "Przed zmianą")
        self.assertEqual((sets.rows[KEY], self.sent), ([], []))  # jeszcze nic nie odczytano
        await self.read("basic")
        self.sent.clear()
        before = self.nodes.settings(KEY)["tx"]
        await sets.async_before(KEY, "Ala", ["tx"], None, "Przed zmianą")
        self.assertEqual(self.sent, [])
        await self.nodes.async_relay_set(KEY, "tx", 7)
        await sets.async_before(KEY, "Ala", ["name"], None, "Przed zmianą")
        (row,) = sets.rows[KEY]
        self.assertEqual((row["by"], row["what"], row["values"]["tx"]), ("Ala", ["tx", "name"], before))
        await sets.async_before(KEY, "Ola", ["tx"], None, "Przed zmianą")
        row = sets.rows[KEY][-1]
        self.assertEqual((len(sets.rows[KEY]), row["by"], row["what"], row["values"]["tx"]), (2, "Ola", ["tx"], "7"))
        # Dziennik: wartość przed i po, także tego, czego nie ma w zapisanych ustawieniach
        await self.nodes.async_relay_set(KEY, "tx", 9)
        await sets.async_before(KEY, "Ola", ["password"], None, "Przed zmianą", {"channel:Dom": [False, True]})
        one, two = (row["changes"] for row in (await sets.async_listed(KEY))["rows"])
        self.assertEqual(one[0], {"name": "tx", "before": before, "after": "7"})
        self.assertEqual([(row["name"], row["before"], row["after"]) for row in two], [("tx", "7", "9"), ("password", None, None), ("channel:Dom", False, True)])
        for index in range(15):
            await sets.async_before(KEY, f"Osoba {index}", ["tx"], None, "Przed zmianą")
        self.assertEqual(len(sets.rows[KEY]), 10)

    async def test_silence_counts_questions(self):
        """Jeden nieudany odczyt to kilka prób, ale jedno milczenie."""
        self.lost = {f"get {name}": 99 for name in nastawy.RELAY_SETTINGS}
        with self.assertRaises(meshcore.NetworkError):
            await self.read("basic")
        self.assertEqual(self.nodes._fails[KEY][0], 1)
        self.lost = {}
        await self.read("basic")
        self.assertEqual((self.nodes._fails, self.nodes.mute), ({}, {}))

    async def test_region(self):
        self.lost = {"region put okolica": 1, "region save": 1, "region": 1}
        await self.nodes.async_relay_region(KEY, "okolica", "add")
        self.assertEqual([row["name"] for row in self.row()["regions"]["v"]], ["*", "okolica"])
        # Zginęło „OK” po usunięciu, a powtórka już nie ma czego usuwać
        real, self.reply_lost = self.reply, True

        def reply(order):
            text = real(order)
            if order == "region remove okolica" and self.reply_lost:
                self.reply_lost = False
                return ""
            return text

        self.reply = reply
        done, self.nodes.on_direct = self.nodes.on_direct, lambda key, text: text and done(key, text)
        await self.nodes.async_relay_region(KEY, "okolica", "remove")
        self.assertEqual([row["name"] for row in self.row()["regions"]["v"]], ["*"])
        self.lost = {"region save": 9}
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.nodes.async_relay_region(KEY, "okolica", "add")
        self.assertEqual(caught.exception.code, "unsure")

    async def test_advert_is_not_repeated(self):
        self.lost = {"advert": 1}
        with self.assertRaises(meshcore.NetworkError):
            await self.nodes.async_relay_do(KEY, "advert")
        self.assertEqual(self.sent, ["advert"])


class GuardTest(unittest.IsolatedAsyncioTestCase):
    """Pilnowanie własnego przekaźnika."""

    def setUp(self):
        self.error, self.asked, self.followed = None, 0, []
        self.node = types.SimpleNamespace(online=True, seen={})
        self.way, self.forgotten, self.state, self.start, self.news = False, 0, {}, 5, []
        self.repeat = "on"

        async def status(key, tries):
            self.assertEqual((key, tries), (KEY, 1))
            self.asked += 1
            if self.error:
                raise meshcore.NetworkError(self.error)

        async def forget(key):
            self.way, self.forgotten = False, self.forgotten + 1
            if self.moved:
                self.error = None

        async def ask(key, name):
            return self.repeat

        self.moved, self.through = False, True
        manager = types.SimpleNamespace(
            relays=lambda: [{"key": KEY, "name": "Wieża"}],
            async_relay_status=status,
            started=lambda _key: self.start,
            status=lambda _key: self.state,
            has_way=lambda _key: self.way,
            trying=lambda _key: False,
            async_relay_forget_way=forget,
            async_relay_ask=ask,
            mute={},
            fails=lambda _key: self.fails,
        )
        self.fails = 0
        clocks = types.SimpleNamespace(
            async_boot=lambda _station, _key, moment: moment == 5 and not self.followed,
            async_follow=lambda _station, key: self.followed.append(key),
        )
        self.book = types.SimpleNamespace(heard={})
        self.guard = czujka.Guard(
            types.SimpleNamespace(
                settings={"guard": {KEY: 3}, "relay_news": {}},
                is_through=lambda _station, _key: self.through,
                async_relay_news=lambda _station, key, kind, value: self.news.append((kind, value)),
                stations={"a": types.SimpleNamespace(node=self.node, manager=manager)},
                book=self.book,
                clocks=clocks,
            )
        )
        self.now = time.time()

    async def tick(self, minutes):
        return await self.guard.async_tick(self.now + minutes * 60)

    async def test_works(self):
        self.assertEqual((await self.tick(0), self.asked, self.followed), ([], 1, [KEY]))
        await self.tick(60)
        self.assertEqual(self.asked, 1)
        # Odezwał się sam w sieci, więc nie trzeba pytać
        self.book.heard[KEY + "0" * 52] = ["Wieża", self.now + 170 * 60]
        await self.tick(190)
        self.assertEqual(self.asked, 1)
        await self.tick(360)
        self.assertEqual(self.asked, 2)

    async def test_dies_and_returns(self):
        await self.tick(0)
        self.error = "no_reply"
        self.assertEqual([await self.tick(190), await self.tick(200)], [[], []])
        ((name, last),) = await self.tick(210)
        self.assertEqual((name, round(last - self.now) < 5), ("Wieża", True))
        self.assertTrue(self.guard.shown(KEY)["quiet"])
        # Od tego zależy kropka przy zakładce: cisza, a po ogłoszeniu w sieci już nie
        station = next(iter(self.guard._chat.stations.values()))
        self.assertTrue(self.guard.silent(station, KEY))
        self.book.heard[KEY + "0" * 52] = ["Wieża", self.now + 215 * 60]
        self.assertFalse(self.guard.silent(station, KEY))
        self.book.heard.clear()
        await self.tick(220)
        self.assertEqual(self.asked, 4)  # kto zamilkł, tego pyta raz na godzinę
        self.error = None
        with patch.object(czujka.time, "time", lambda: self.now + 280 * 60):
            self.assertEqual(await self.tick(280), [("Wieża", None)])
        self.assertFalse(self.guard.shown(KEY)["quiet"])
        # Niepilnowany: liczą się trzy pytania bez odpowiedzi
        for self.fails, silent in ((2, False), (3, True)):
            self.assertEqual(self.guard.silent(station, KEY), silent)

    async def test_moved_relay_is_found_again(self):
        """Przed alarmem czat raz kasuje starą drogę i pyta jeszcze raz."""
        await self.tick(0)
        self.error, self.way, self.moved = "no_reply", True, True
        self.assertEqual([await self.tick(190), await self.tick(200), await self.tick(210)], [[], [], []])
        self.assertEqual((self.forgotten, self.guard.shown(KEY)["quiet"]), (1, False))

    async def test_advert_is_a_sign_of_life(self):
        """Nie odpowiada, ale ogłosił się w sieci, więc nie ma alarmu."""
        await self.tick(0)
        self.error = "no_reply"
        await self.tick(190)
        await self.tick(200)
        with patch.object(czujka.time, "time", lambda: self.now + 206 * 60):
            self.node.seen[KEY + "0" * 52] = self.now + 205 * 60
            self.assertEqual(await self.tick(210), [])
            self.assertEqual((self.guard.shown(KEY)["fails"], self.guard.shown(KEY)["quiet"]), (0, False))

    async def test_other_node_asks(self):
        """Przekaźnika dodanego w dwóch węzłach pyta tylko wybrany."""
        self.through, self.error = False, "no_reply"
        self.assertEqual([await self.tick(0), await self.tick(190), await self.tick(200), await self.tick(210)], [[]] * 4)
        self.assertEqual(self.guard.shown(KEY)["fails"], 0)

    async def test_no_battery(self):
        """Przekaźnik bez baterii podaje napięcie zasilania, więc nie ma o czym ostrzegać."""
        self.guard._chat.settings["mains"] = [KEY]
        self.state = {"bat": 3400}
        await self.tick(0)
        self.assertEqual(self.news, [])

    async def test_news(self):
        """Restart, bateria i przekazywanie. Każde raz, a restart na polecenie wcale."""
        self.state = {"bat": 3400}
        await self.tick(0)
        self.assertEqual(self.news, [("battery", 3.4)])
        self.start = self.now + 100
        await self.tick(190)
        self.assertEqual(self.news[1:], [("boot", 1)])
        self.guard.restarted(KEY)
        self.start = time.time() + 5
        self.guard.answered(next(iter(self.guard._chat.stations.values())), KEY)
        self.assertEqual(len(self.news), 2)
        self.guard._chat.settings["relay_news"] = {KEY: {"repeat": True, "quiet": False}}
        self.repeat = "off"
        await self.tick(400)
        await self.tick(420)
        self.assertEqual(self.news[2:], [("repeat", 0)])
        self.error = "no_reply"
        self.assertEqual([await self.tick(at) for at in (700, 710, 720)], [[], [], []])
        self.assertTrue(self.guard.shown(KEY)["quiet"])  # w czacie widać, telefon milczy

    async def test_own_node_trouble_is_not_silence(self):
        self.error = "failed"
        for step in range(5):
            self.assertEqual(await self.tick(step * 10), [])
        self.node.online, asked = False, self.asked
        await self.tick(100)
        self.assertEqual(self.asked, asked)


if __name__ == "__main__":
    unittest.main()
