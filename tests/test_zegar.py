"""Zegary przekaźników, na udawanym radiu i udawanym serwerze czasu."""

import asyncio
import struct
import sys
import time
import types
import unittest
from unittest.mock import patch

from test_chat import meshcore

zegar = sys.modules["mrc.zegar"]
KEY = "aa1100000000"


class Manager:
    """Węzeł i przekaźnik. ahead: o ile sekund spieszy ich zegar."""

    def __init__(self):
        self.node = self.relay = 0
        self.sent, self.deaf = [], 0

    async def async_drift(self):
        return self.node

    async def async_set(self, name, _value):
        self.sent.append(f"node {name}")
        if self.node > 0:  # firmware nie cofa
            raise meshcore.NetworkError("refused")
        self.node = 0

    def relays(self):
        return [{"key": KEY, "name": "Wieża"}]

    async def async_relay_text(self, key, command, answer=True):
        assert key == KEY
        self.sent.append(command)
        if command == "clkreboot":
            self.relay = zegar._RESET - time.time()
            return ""
        if self.deaf:
            self.deaf -= 1
            raise meshcore.NetworkError("no_reply")
        if command == "clock":
            return time.strftime("%H:%M - %-d/%-m/%Y UTC", time.gmtime(time.time() + self.relay))
        if self.relay > self.node:
            return "ERR: clock cannot go backwards"
        self.relay = self.node
        return "OK - clock set: 12:00 - 27/12/2026 UTC"


class ClockTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.radio, self.asked, self.off = Manager(), [], 0.2
        self.station = types.SimpleNamespace(
            manager=self.radio, node=types.SimpleNamespace(online=True), traffic=types.SimpleNamespace(nodes={})
        )
        self.chat = types.SimpleNamespace(
            settings={"clock_relays": [KEY], "time_server": "", "relay_news": {}},
            guard=types.SimpleNamespace(restarted=lambda _key: None),
            hass=types.SimpleNamespace(
                config=types.SimpleNamespace(country="PL"),
                async_create_background_task=lambda task, _name: asyncio.ensure_future(task),
            ),
            stations={"a": self.station},
            async_relays_changed=lambda _station: None,
            is_through=lambda _station, _key: True,
        )

        async def offset(server):
            self.asked.append(server)
            if self.off is None:
                raise OSError("brak sieci")
            return self.off

        self.clocks = zegar.Clocks(self.chat, offset)
        self.now = time.time()

    def advert(self, off, ago=0):
        self.radio.relay = off
        self.station.traffic.nodes[KEY] = ["Wieża", 2, 0, time.time() - ago, 5, off, 0]

    def shown(self):
        return self.clocks.shown(self.station, KEY)

    async def test_good_and_slow(self):
        self.advert(-90)
        self.assertEqual((await self.clocks.async_tick(self.now), self.radio.sent), ([], []))
        self.advert(-300)
        self.assertEqual(await self.clocks.async_tick(self.now), [])
        self.assertEqual((self.radio.sent, self.radio.relay), (["clock sync"], 0))
        self.assertEqual((self.shown()["off"], self.shown()["bad"]), (0, False))
        self.assertEqual(self.asked, ["tempus1.gum.gov.pl"])  # raz na dobę
        # Dalej się spóźnia: druga próba dopiero następnego dnia
        self.station.traffic.nodes[KEY][3] = time.time() + 5
        await self.clocks.async_tick(self.now + 600)
        self.assertEqual(len(self.radio.sent), 1)
        self.station.traffic.nodes[KEY][3] = self.now + 89000
        await self.clocks.async_tick(self.now + 90000)
        self.assertEqual(len(self.radio.sent), 2)

    async def test_restart_is_repaired_at_once(self):
        """Po restarcie zegar cofa się o lata. Wcześniejsze ręczne ustawienie nie może wstrzymać naprawy."""
        self.radio.relay = 0
        await self.clocks.async_set(self.station, KEY)
        self.assertEqual(self.shown()["off"], 0)
        self.radio.sent, self.radio.relay = [], round(zegar._RESET - time.time())
        moment = time.time() + 5
        with patch.object(zegar.time, "time", lambda: moment + 30):
            self.assertTrue(self.clocks.async_boot(self.station, KEY, moment))
            self.assertIsNone(self.shown()["off"])  # stary odczyt już nic nie mówi
            self.assertFalse(self.clocks.async_boot(self.station, KEY, moment + 2))  # ten sam restart
            self.clocks.async_follow(self.station, KEY)
            await asyncio.gather(*self.clocks._tasks)
        self.assertEqual(self.radio.sent, ["clock", "clock sync"])
        self.assertEqual(self.shown()["off"], 0)

    async def test_restarts_have_a_limit(self):
        """Ciągłe restarty to kłopot z zasilaniem, więc czat nie nadaje w nieskończoność."""
        for step in range(9):
            self.advert(round(zegar._RESET - time.time()), -step)
            self.clocks.rows.get(KEY, {}).pop("at", None)
            await self.clocks.async_tick(self.now + step)
        self.assertEqual(self.radio.sent.count("clock sync"), 6)

    async def test_restart_of_unwatched_relay(self):
        self.chat.settings["clock_relays"] = []
        self.radio.relay = -500
        self.clocks.async_boot(self.station, KEY, time.time() - 1)
        self.clocks.async_follow(self.station, KEY)
        await asyncio.gather(*self.clocks._tasks)
        self.assertEqual((self.radio.sent, self.shown()["bad"]), (["clock"], True))

    async def test_lost_answer_to_sync(self):
        """Przekaźnik ustawił zegar, zginęła tylko odpowiedź."""
        real = self.radio.async_relay_text

        async def lost(key, command, answer=True):
            text = await real(key, command, answer)
            if command == "clock sync":
                raise meshcore.NetworkError("no_reply")
            return text

        self.radio.relay = -300
        self.radio.async_relay_text = lost
        await self.clocks.async_set(self.station, KEY)
        self.assertEqual((self.radio.sent, self.shown()["bad"]), (["clock sync", "clock"], False))

    async def test_only_chosen(self):
        self.chat.settings["clock_relays"] = []
        self.advert(-300)
        self.assertEqual(await self.clocks.async_tick(self.now), [])
        self.assertEqual((self.radio.sent, self.asked), ([], []))

    async def test_fast_is_told_once(self):
        # Podrobione ogłoszenie: przekaźnik zapytany wprost ma dobry czas, a kolejne pytanie dopiero po godzinie
        self.advert(4000)
        self.radio.relay = 0
        for later in (0, 600):
            self.assertEqual(await self.clocks.async_tick(self.now + later), [])
            self.station.traffic.nodes[KEY] = ["Wieża", 2, 0, time.time() + 1, 5, 4000, 0]
        self.assertEqual(self.radio.sent, ["clock"])
        self.radio.sent, self.clocks.rows = [], {}
        self.advert(4000)
        [(name, off)] = await self.clocks.async_tick(self.now)
        self.assertEqual((name, round(off, -2)), ("Wieża", 4000))
        self.assertEqual(await self.clocks.async_tick(self.now + 600), [])
        self.assertEqual(self.radio.sent, ["clock"])
        self.assertTrue(self.shown()["ahead"])
        self.advert(0)
        await self.clocks.async_tick(self.now + 1200)
        self.advert(4000)
        self.assertEqual(len(await self.clocks.async_tick(self.now + 4200)), 1)

    async def test_wrong_home(self):
        """Zły zegar Home Assistanta: nic nie jest ustawiane i jest jedno powiadomienie."""
        self.off = -40
        self.advert(-300)
        self.assertEqual(await self.clocks.async_tick(self.now), [("", -40)])
        self.assertEqual(await self.clocks.async_tick(self.now + 600), [])
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.clocks.async_set(self.station, KEY, True)
        self.assertEqual((caught.exception.code, self.radio.sent), ("clock_home", []))

    async def test_no_internet(self):
        self.off = None
        self.advert(-300)
        await self.clocks.async_tick(self.now)
        self.assertEqual(self.radio.sent, [])
        self.assertEqual(self.asked, ["tempus1.gum.gov.pl", "tempus2.gum.gov.pl", "pool.ntp.org"])
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.clocks.async_set(self.station, KEY)
        self.assertEqual(caught.exception.code, "clock_unsure")
        # Dobre sprawdzenie sprzed kilku dni wystarcza
        self.clocks.home = {"at": self.now - 5 * 86400, "off": 0.1, "tried": self.now - 5 * 86400}
        await self.clocks.async_tick(self.now)
        self.assertEqual(self.radio.sent, ["clock sync"])
        # Z przycisku wolno też bez pewności
        self.clocks.home = {}
        await self.clocks.async_set(self.station, KEY, True)
        self.assertEqual(len(self.radio.sent), 2)

    async def test_own_server(self):
        self.chat.settings["time_server"] = "192.168.1.1"
        self.advert(0)
        await self.clocks.async_tick(self.now)
        self.assertEqual(self.asked, ["192.168.1.1"])

    async def test_node_first(self):
        self.advert(-300)
        self.radio.node = -60
        await self.clocks.async_set(self.station, KEY)
        self.assertEqual(self.radio.sent, ["node clock", "clock sync"])
        self.radio.node, self.radio.sent = 60, []
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.clocks.async_set(self.station, KEY)
        self.assertEqual((caught.exception.code, self.radio.sent), ("clock_node", ["node clock"]))

    async def test_silent_relay_is_asked_once(self):
        self.advert(0, 8 * 86400)
        for step in range(3):
            await self.clocks.async_tick(self.now + step * 600)
        self.assertEqual(self.radio.sent, ["clock"])
        self.assertEqual(self.shown()["off"], 0)

    async def test_repair(self):
        self.advert(90000)
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.clocks.async_set(self.station, KEY)
        self.assertEqual(caught.exception.code, "clock_ahead")
        self.radio.sent = []
        self.radio.relay = 0  # ogłoszenie było podrobione, więc obejdzie się bez restartu
        await self.clocks.async_repair(self.station, KEY)
        self.assertEqual(self.radio.sent, ["clock"])
        self.clocks.rows = {KEY: {"at": time.time() + 1, "off": 90000}}
        self.radio.relay = 90000
        self.radio.sent, self.radio.deaf = [], 1
        with patch.object(zegar, "_BOOT", (0, 0, 0)):
            await self.clocks.async_repair(self.station, KEY)
            self.assertEqual(self.radio.sent, ["clkreboot", "clock sync", "clock", "clock sync"])
            self.assertEqual((self.radio.relay, self.shown()["bad"], self.shown()["why"]), (0, False, ""))
            # Nie odezwał się: wiadomo, że teraz się spóźnia, więc wystarczy „Ustaw zegar”
            self.radio.deaf = 6
            with self.assertRaises(meshcore.NetworkError) as caught:
                await self.clocks.async_repair(self.station, KEY)
        self.assertEqual(
            (caught.exception.code, self.shown()["ahead"], self.shown()["bad"]), ("clock_reset", False, True)
        )

    def test_since_reset(self):
        self.assertEqual(zegar.since_reset(zegar._RESET + 6 * 86400), 6 * 86400)
        self.assertIsNone(zegar.since_reset(zegar._RESET - 10))
        # Inne płytki zaczynają od 1970 albo 2000 roku
        self.assertEqual(zegar.since_reset(4 * 3600), 4 * 3600)
        self.assertEqual(zegar.since_reset(310 * 86400), 310 * 86400)
        self.assertEqual(zegar.since_reset(946684800 + 7 * 3600), 7 * 3600)
        self.assertIsNone(zegar.since_reset(1500000000))
        self.assertIsNone(zegar.since_reset(zegar._RESET + 660 * 86400))
        self.advert(round(zegar._RESET + 3600 - time.time()))
        self.assertEqual(round(self.shown()["reset"], -1), 3600)
        self.advert(0)
        self.assertIsNone(self.shown()["reset"])

    def test_read_clock(self):
        self.assertEqual(zegar.read_clock("12:05 - 27/12/2026 UTC"), 1798373130)
        self.assertIsNone(zegar.read_clock("Unknown command"))
        self.assertIsNone(zegar.read_clock("12:05 - 31/2/2026 UTC"))

    async def test_time_server(self):
        """Prawdziwe pytanie NTP do serwera na tym samym komputerze, którego zegar jest o 30 s do przodu."""

        class Server(asyncio.DatagramProtocol):
            def connection_made(self, transport):
                self.transport = transport

            def datagram_received(self, data, addr):
                stamp = struct.pack("!II", int(time.time() + 30) + zegar._EPOCH, int((time.time() % 1) * 2**32))
                self.transport.sendto(bytes([0x24, 1]) + bytes(22) + data[40:48] + stamp * 2, addr)

        loop = asyncio.get_running_loop()
        transport, _ = await loop.create_datagram_endpoint(Server, local_addr=("127.0.0.1", 0))
        real, port = loop.create_datagram_endpoint, transport.get_extra_info("sockname")[1]
        with patch.object(
            loop, "create_datagram_endpoint", lambda make, remote_addr: real(make, remote_addr=("127.0.0.1", port))
        ):
            self.assertAlmostEqual(await zegar.async_offset("x"), -30, delta=0.5)
        transport.close()
        with self.assertRaises(ValueError):
            zegar.read_reply(bytes(48), bytes(8), 0, 0)


if __name__ == "__main__":
    unittest.main()
