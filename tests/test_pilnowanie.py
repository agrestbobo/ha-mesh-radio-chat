"""Martwy węzeł, pytania do przekaźnika i pilnowanie, bez radia."""

import sys
import time
import types
import unittest
from unittest.mock import patch

from test_chat import meshcore

czujka, wezel = sys.modules["mrc.czujka"], sys.modules["mrc.wezel"]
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
        self.assertEqual(self.asked, 0)  # niedawno dał znak życia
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
        self.values = {name: "1" for name in wezel.RELAY_SETTINGS} | {
            "name": "Wieża",
            "repeat": "on",
            "loop.detect": "off",
            "advert.interval": "60",
            "flood.advert.interval": "12",
        }
        node = types.SimpleNamespace(tag="aaaaaa", entry_id="wpis", contact=lambda _key: {"out_path_len": 0})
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
            return f"> {self.values[words[1]]}"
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
        self.lost = {f"get {name}": 9 for name in wezel.RELAY_SETTINGS}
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
            self.assertEqual(wezel.fits_setting(name, text), good, (name, text))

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

        self.moved = False
        manager = types.SimpleNamespace(
            relays=lambda: [{"key": KEY, "name": "Wieża"}],
            async_relay_status=status,
            started=lambda _key: self.start,
            status=lambda _key: self.state,
            has_way=lambda _key: self.way,
            async_relay_forget_way=forget,
            async_relay_ask=ask,
        )
        clocks = types.SimpleNamespace(
            async_boot=lambda _station, _key, moment: moment == 5 and not self.followed,
            async_follow=lambda _station, key: self.followed.append(key),
        )
        self.book = types.SimpleNamespace(heard={})
        self.guard = czujka.Guard(
            types.SimpleNamespace(
                settings={"guard": {KEY: 3}, "relay_news": {}},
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
        await self.tick(220)
        self.assertEqual(self.asked, 4)  # kto zamilkł, tego pyta raz na godzinę
        self.error = None
        with patch.object(czujka.time, "time", lambda: self.now + 280 * 60):
            self.assertEqual(await self.tick(280), [("Wieża", None)])
        self.assertFalse(self.guard.shown(KEY)["quiet"])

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
