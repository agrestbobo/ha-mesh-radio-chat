"""Kolejność nadawania i wiadomości innych integracji. Nic nie wychodzi w radio."""

import asyncio
import sys
import time
import unittest
from unittest.mock import MagicMock, patch

import test_chat
from test_chat import ADMIN, KEY, Node, chat_module, sieci

kolejka = sys.modules["mrc.kolejka"]
NetworkError = chat_module.NetworkError
ALARM = "poland_alerts:p1"


class QueueTest(unittest.IsolatedAsyncioTestCase):
    async def go(self, queue, kind, log, until=None, hold=0.0):
        async with queue.turn(kind, until):
            log.append(kind)
            await asyncio.sleep(hold)

    async def test_order(self):
        order = ["direct", "channel", "bot", "trial", "forward"]
        queue, log = kolejka.Queue(lambda: order), []
        first = asyncio.create_task(self.go(queue, "trial", log, hold=0.05))
        await asyncio.sleep(0)
        rest = [asyncio.create_task(self.go(queue, kind, log)) for kind in ("bot", "channel", "bot", "direct")]
        await asyncio.sleep(0.01)
        self.assertEqual((queue.now, queue.waiting()), (["trial"], ["direct", "channel", "bot", "bot"]))
        # Zmiana tablicy w trakcie czekania działa od razu, ale trwającej nie przerywa
        order[:] = ["bot", "direct", "channel", "trial", "forward"]
        await asyncio.gather(first, *rest)
        self.assertEqual(log, ["trial", "bot", "bot", "direct", "channel"])
        self.assertEqual((queue.now, queue.waiting()), ([], []))

    async def test_error_late_and_cancel_free_the_queue(self):
        queue, log = kolejka.Queue(), []
        with self.assertRaises(RuntimeError):
            async with queue.turn("channel"):
                raise RuntimeError
        long = asyncio.create_task(self.go(queue, "channel", log, hold=0.1))
        await asyncio.sleep(0)
        late = asyncio.create_task(self.go(queue, "bot", log, until=time.time() + 0.02))
        gone = asyncio.create_task(self.go(queue, "direct", log))
        await asyncio.sleep(0.01)
        gone.cancel()
        with self.assertRaises(kolejka.Late):
            await late
        await long
        await self.go(queue, "bot", log)
        self.assertEqual((log, queue.now, queue.waiting()), (["channel", "bot"], [], []))
        with self.assertRaises(ValueError):
            await self.go(queue, "obcy rodzaj", log)

    async def test_gap_only_for_others(self):
        queue, log = kolejka.Queue(), []
        with patch.object(kolejka, "GAP", 0.1):
            queue.heard()
            start = time.monotonic()
            await self.go(queue, "channel", log)
            self.assertLess(time.monotonic() - start, 0.05)
            await self.go(queue, ALARM, log)
            self.assertGreater(time.monotonic() - start, 0.09)

    async def test_cleaning(self):
        change = {"rows": {ALARM: {"open": 1, "limit": 900, "convs": ["mc:c:A"], "mode": "next"}, "zły rodzaj": {}, "automation": {"open": True}}}
        queue = kolejka.clean_queue(change | {"order": [ALARM, "bot", "bot", "zły rodzaj"], "nodes": {"mc": ["b", "a"], "mt": "b"}}, {})
        self.assertEqual(queue["rows"], {ALARM: {"open": False, "limit": 200}, "automation": {"open": True, "limit": 20}})
        self.assertEqual(queue["order"], [ALARM, "bot", "direct", "channel", "trial", "forward", "automation"])
        self.assertEqual((queue["nodes"], queue["apart"]), ({"mc": ["b", "a"]}, []))
        # Zmiana jednej rzeczy nie rusza reszty
        self.assertEqual(kolejka.clean_queue({"apart": ["mc"]}, queue), {**queue, "apart": ["mc"]})

    def test_proposed_place(self):
        order = list(kolejka.OWN)
        for kind, place in (("a:p1", "urgent"), ("a:p2", "urgent"), ("a:p3", "normal"), ("u:net", "normal"), ("a:p4", "low")):
            order = kolejka.put(order, kind, place, set())
        self.assertEqual(order, ["a:p1", "a:p2", "direct", "channel", "a:p3", "u:net", "bot", "a:p4", "trial", "forward"])
        # Cudza pilna nie wejdzie nad naszą, nawet gdy ktoś postawił rozmowy na górze
        moved = ["direct", "a:p1", "channel", "bot", "trial", "forward"]
        self.assertEqual(kolejka.put(moved, "x:sos", "urgent", {"a:p1"})[:3], ["direct", "a:p1", "x:sos"])

    async def test_withdraw_and_rows(self):
        queue, log, moved = kolejka.Queue(changed=lambda: moved.append(1)), [], []
        long = asyncio.create_task(self.go(queue, "channel", log, hold=0.03))
        await asyncio.sleep(0)
        gone = asyncio.create_task(self.go(queue, "bot", log))
        await asyncio.sleep(0.01)
        self.assertEqual([(row["kind"], row["state"]) for row in queue.rows()], [("channel", "sending"), ("bot", "waiting")])
        first, second = (row["id"] for row in queue.rows())
        self.assertEqual((queue.withdraw(first), queue.withdraw(second), queue.withdraw(second)), (False, True, False))
        with self.assertRaises(kolejka.Withdrawn):
            await gone
        await long
        self.assertEqual((log, queue.rows()), (["channel"], []))
        self.assertTrue(moved)

    async def test_neighbours_take_turns(self):
        """Dwa węzły jednej sieci nigdy nie nadają naraz, a zawieszony nie blokuje drugiego na zawsze."""
        air, busy, most = kolejka.Air(), [], []

        async def go(queue, hold):
            async with queue.turn("channel"):
                busy.append(1)
                most.append(len(busy))
                await asyncio.sleep(hold)
                busy.pop()

        with patch.object(kolejka, "PAUSE", 0.02), patch.object(kolejka, "_STUCK", 0.1):
            one, two = (kolejka.Queue(air=lambda: air) for _ in range(2))
            start = time.monotonic()
            await asyncio.gather(go(one, 0.02), go(two, 0.02), go(one, 0.02))
            self.assertEqual(max(most), 1)
            self.assertGreater(time.monotonic() - start, 0.09)
            stuck = asyncio.create_task(go(one, 0.4))
            await asyncio.sleep(0)
            start = time.monotonic()
            await go(two, 0)
            self.assertLess(time.monotonic() - start, 0.3)
            await stuck
            # Kto zrezygnował w trakcie przerwy, oddaje częstotliwość
            await go(one, 0)
            with patch.object(kolejka, "PAUSE", 5):
                quit_ = asyncio.create_task(go(two, 0))
                await asyncio.sleep(0.01)
                quit_.cancel()
                await asyncio.gather(quit_, return_exceptions=True)
                await asyncio.wait_for(go(one, 0), 0.1)


class OutboxTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        test_chat.saved.clear()
        self.node, self.other = Node(), Node("cccccc", "INNY", sieci.MESHTASTIC)
        self.other.channels = {"Dom": 1}
        self.node.people = self.other.people = lambda: []
        self.events = []
        self.chat = await self.make()
        for name, value in (("GAP", 0), ("_POLL", 0.01), ("_CONFIRM", 0.3)):
            patcher = patch.object(kolejka, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    async def make(self):
        hass = MagicMock()
        hass.loop = asyncio.get_running_loop()
        hass.async_create_background_task = lambda job, name: asyncio.create_task(job)
        hass.async_create_task = lambda job: job.close()
        hass.bus.async_fire = lambda name, data: self.events.append((name, data))
        chat = chat_module.Chat(hass, [self.node, self.other])
        await chat.async_start()
        return chat

    async def asyncTearDown(self):
        await self.chat.async_stop()

    async def allow(self, kind=ALARM, **row):
        rows = {**self.chat.settings["queue"]["rows"], kind: {"limit": 20, **row}}
        await self.chat.async_set_settings({"queue": {"order": [kind, *self.chat.settings["queue"]["order"]], "rows": rows}})

    def add(self, text, kind=ALARM, channel="Rodzina", **more):
        return self.chat.outbox.add(kind, text, channel=channel, **more)

    async def settle(self, seconds=0.05):
        await asyncio.sleep(seconds)

    def repeat(self, node, by=True):
        """Ktoś powtórzył ostatnią wiadomość z tego węzła."""
        data = {"send_id": f"{node.ids}{len(node.sent)}", "message_type": "channel", "collecting": False}
        if by:
            data["rx_log_data"] = [{"path": "aa11", "path_hash_size": 2, "snr": 4}]
        else:
            data["rx_log_data"] = []
        node.on["delivery_update"](data)

    def states(self):
        return [data["state"] for name, data in self.events if name == kolejka.EVENT]

    async def test_nothing_without_a_row(self):
        answer = self.chat.outbox.add(ALARM, "Ostrzeżenie")
        self.assertEqual((answer["state"], answer["reason"]), ("failed", "not_allowed"))
        # Administrator widzi, kto się zgłosił
        self.assertIn(ALARM, self.chat.queue()["kinds"])
        self.assertEqual(self.chat.outbox.register("poland_alerts", "Ostrzeżenia", {"p1": "Alarm"}), [])
        await self.allow()
        self.assertEqual(self.chat.outbox.register("poland_alerts", "Ostrzeżenia", {"p1": "Alarm"}), [ALARM])
        self.assertEqual(self.chat.settings["queue"]["order"][0], ALARM)
        self.assertEqual((self.node.sent, self.other.sent), ([], []))

    async def test_sent_and_repeated(self):
        await self.allow()
        self.chat.outbox.register("poland_alerts", "Ostrzeżenia", {"p1": "Alarm"})
        answer = self.add("Ostrzeżenie", ref="a1")
        self.assertEqual(answer["state"], "waiting")
        # To samo zgłoszenie drugi raz nie nadaje drugi raz
        self.assertEqual(self.add("Ostrzeżenie", ref="a1")["id"], answer["id"])
        await self.settle()
        self.assertEqual([text for _, text in self.node.sent], ["Ostrzeżenie"])
        msg = self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"][0]
        self.assertEqual((msg["n"], msg["ex"]), ("Ostrzeżenia", ALARM))
        self.repeat(self.node)
        await self.settle()
        self.assertEqual(self.states(), ["sent", "repeated", "delivered"])
        self.assertTrue(self.events[-1][1]["final"])
        self.assertEqual((self.events[-1][1]["ref"], self.chat.outbox.items), ("a1", {}))

    async def test_region_from_the_integration(self):
        """Podany region ma pierwszeństwo przed ustawionym w czacie i nie zostaje w historii."""
        await self.allow()
        await self.chat.async_set_settings({"regions": {"Rodzina": "okolica"}})
        for given in ("PL!", ""):
            self.add("hej", region=given)
            await self.settle()
        self.assertEqual([data["scope"] for data, _ in self.node.sent], ["#pl", "#okolica"])
        self.assertNotIn("rg", self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"][0])

    async def test_every_network_has_its_own_queue(self):
        """Kanał o tej samej nazwie w dwóch sieciach: obie naraz, a wynik liczy się osobno."""
        self.other.channels = {"Rodzina": 1}
        await self.allow()
        self.add("Tylko prywatny")
        await self.settle()
        # Kanał Meshtastic bez własnego klucza czyta każdy. Nie idzie, ale widać dlaczego
        self.assertEqual(self.other.sent, [])
        self.assertEqual([row["reason"] for row in self.chat.recent.rows if row["conv"] == "mt:c:Rodzina"], ["not_open"])
        self.chat.recent.rows.clear()
        await self.allow(open=True)
        self.add("Ostrzeżenie")
        await self.settle()
        self.assertEqual([text for _, text in self.node.sent[1:] + self.other.sent], ["Ostrzeżenie"] * 2)
        self.repeat(self.node, False)
        self.other.on["delivery_update"]({"send_id": f"{self.other.ids}1", "message_type": "channel", "heard": True})
        await self.settle()
        self.assertEqual(self.states()[-1], "delivered")
        found = {row["conv"]: row["state"] for row in self.chat.queue()["recent"]}
        self.assertEqual(found, {"mc:c:Rodzina": "unconfirmed", "mt:c:Rodzina": "repeated"})

    async def test_open_channels_and_meshcom(self):
        self.node.channels = {**self.node.channels, "#wlkp": 5}
        await self.allow()
        self.assertEqual(self.add("hej", channel="#wlkp")["reason"], "not_open")
        await self.allow(open=True)
        self.assertEqual(self.add("hej", channel="#wlkp")["state"], "waiting")
        self.assertEqual(chat_module._bar("cm:c:260"), "blocked")
        self.assertEqual([row["reason"] for row in self.chat.queue()["recent"]][-1], "not_open")

    async def test_ours_join_by_themselves(self):
        kinds = {"p1": {"name": "P1", "place": "urgent"}, "p4": {"name": "P4", "place": "low"}}
        self.chat.hass.config_entries.async_entries = lambda domain: [] if domain == "unifi_network_guard" else [1]
        self.assertEqual(await self.chat.async_register("unifi_network_guard", "Sieć", {"net": "Internet"}), [])
        self.assertEqual(await self.chat.async_register("obca", "Obca", {"x": {"name": "X", "place": "urgent"}}), [])
        self.assertEqual(await self.chat.async_register("alarm_gov_pl", "Ostrzeżenia", kinds), ["alarm_gov_pl:p1", "alarm_gov_pl:p4"])
        await self.chat.async_queue_add("obca:x")
        queue = self.chat.settings["queue"]
        self.assertEqual(
            queue["order"],
            ["alarm_gov_pl:p1", "obca:x", "direct", "channel", "bot", "alarm_gov_pl:p4", "trial", "forward"],
        )
        self.assertEqual(queue["rows"]["alarm_gov_pl:p1"], {"open": True, "limit": 0, "new": True})
        self.assertEqual(queue["rows"]["obca:x"], {"open": False, "limit": 20, "new": True})
        # Po usunięciu naszej integracji wiersze znikają z widoku, ale nie z ustawień
        self.assertEqual(self.chat.queue()["gone"], ["unifi_network_guard:net"])
        self.chat.hass.config_entries.async_entries = lambda domain: []
        self.assertIn("alarm_gov_pl:p1", self.chat.queue()["gone"])
        self.assertIn("alarm_gov_pl:p1", self.chat.settings["queue"]["order"])

    async def test_order_of_nodes(self):
        """Nadaje pierwszy z listy, który działa i ma ten kanał."""
        await self.chat.async_stop()
        self.node, self.other = Node(), Node("cccccc", "DRUGI")
        self.node.people = self.other.people = lambda: []
        hass = self.chat.hass
        self.chat = chat_module.Chat(hass, [self.node, self.other])
        await self.chat.async_start()
        await self.allow()
        tags = {node.node_name: tag for tag, station in self.chat.stations.items() for node in [station.node]}
        await self.chat.async_set_settings({"queue": {"nodes": {"mc": [tags["DRUGI"]]}}})
        with patch.object(kolejka, "PAUSE", 0):
            self.add("pierwsza")
            await self.settle()
            self.other.online = False
            self.add("druga")
            await self.settle()
        self.assertEqual([text for _, text in self.other.sent], ["pierwsza"])
        self.assertEqual([text for _, text in self.node.sent], ["druga"])
        self.assertIsNotNone(self.chat._air("mc"))
        await self.chat.async_set_settings({"queue": {"apart": ["mc"]}})
        self.assertIsNone(self.chat._air("mc"))

    async def test_view_and_withdraw(self):
        """Podgląd mówi, co nadaje i co czeka, ale nigdy nie podaje treści."""
        await self.allow()
        station = self.chat.stations[self.node.tag] if hasattr(self.node, "tag") else next(iter(self.chat.stations.values()))
        async with station.gate.turn("channel"):
            person = asyncio.create_task(self.chat.async_transmit(station, f"mc:d:{KEY}", "sekret", {"u": "robert", "n": "Robert"}))
            self.add("Ostrzeżenie")
            await self.settle(0.02)
            shown = self.chat.queue()
            rows = next(node["rows"] for node in shown["nodes"] if node["node"] == station.tag)
            self.assertEqual([row["kind"] for row in rows], ["channel", ALARM, "direct"])
            self.assertEqual((rows[2]["who"], rows[2]["conv"]), ("Robert", f"mc:d:{KEY}"))
            self.assertEqual(shown["held"], [])
            self.assertNotIn("sekret", str(shown))
            self.assertTrue(self.chat.withdraw(rows[2]["id"]))
            with self.assertRaises(NetworkError) as caught:
                await person
            self.assertEqual(caught.exception.code, "withdrawn")
            self.assertTrue(self.chat.withdraw(rows[1]["id"]))
            await self.settle(0.02)
        self.assertEqual(self.node.sent, [])
        self.assertEqual([row["state"] for row in self.chat.queue()["recent"]], ["cancelled", "cancelled"])

    async def test_recent_survives_restart(self):
        await self.allow()
        self.add("Ostrzeżenie")
        await self.settle()
        self.repeat(self.node)
        self.add("Druga")
        await self.settle()
        await self.chat.async_stop()
        self.chat = await self.make()
        rows = self.chat.queue()["recent"]
        self.assertEqual([(row["state"], row.get("count"), len(row.get("by", []))) for row in rows], [("unknown", None, 0), ("repeated", 1, 1)])
        self.assertNotIn("Ostrzeżenie", str(rows))

    async def test_waits_for_a_node_and_expires(self):
        await self.allow()
        self.node.online = False
        with patch.object(kolejka, "EXPIRES", (0.05, 100, 0.1)):
            self.add("za późno", expires=0)
            self.add("jeszcze ważna", expires=5)
            await self.settle(0.15)
            self.assertEqual(self.states(), ["expired"])
            self.node.online = True
            await self.settle()
        self.assertEqual([text for _, text in self.node.sent], ["jeszcze ważna"])

    async def test_refusals(self):
        await self.allow(limit=2)
        add = self.add
        self.assertEqual(add("a" * 300)["reason"], "too_long")
        self.assertEqual(add("   ")["reason"], "empty")
        self.assertEqual(add("hej", channel="")["reason"], "no_place")
        self.assertEqual(add("hej", channel="nie ma")["reason"], "no_channel")
        self.assertEqual(add("hej", network="meshtastic")["reason"], "no_channel")
        self.assertEqual(add("hej", network="meshcore")["state"], "waiting")
        self.assertEqual(add("hej 2")["state"], "waiting")
        self.assertEqual(add("hej 3")["reason"], "limit")
        await self.allow(limit=0)
        self.assertEqual(add("hej 4")["state"], "waiting")

    async def test_private_person(self):
        await self.allow("automation")
        answer = self.chat.outbox.add("automation", "pranie gotowe", person=KEY)
        self.assertEqual(answer["state"], "waiting")
        await self.settle()
        self.assertEqual(self.node.sent[0][1], "pranie gotowe")
        self.chat.deliveries.async_ack(self.node.codes[0])
        await self.settle()
        self.assertEqual(self.states()[-1], "delivered")

    async def test_cancel_and_restart(self):
        await self.allow()
        self.node.online = False
        first, second = (self.add(text) for text in ("pierwsza", "druga"))
        self.assertTrue(self.chat.outbox.cancel(first["id"]))
        self.assertFalse(self.chat.outbox.cancel(first["id"]))
        self.assertEqual(self.states(), ["cancelled"])
        await self.chat.async_stop()
        # Po restarcie czeka dalej tylko ta ważna
        self.node.online = True
        self.chat = await self.make()
        await self.settle()
        self.assertEqual([text for _, text in self.node.sent], ["druga"])

    async def test_settings_and_restore(self):
        await self.allow()
        await self.chat.async_set_settings({"queue": {"order": ["bot", ALARM]}})
        queue = self.chat.settings["queue"]
        self.assertEqual(queue["order"][:3], ["bot", ALARM, "direct"])
        self.assertEqual(list(queue["rows"]), [ALARM])
        await self.chat.async_set_settings({"queue": {"order": queue["order"], "rows": {}}})
        self.assertNotIn(ALARM, self.chat.settings["queue"]["order"])


if __name__ == "__main__":
    unittest.main()
