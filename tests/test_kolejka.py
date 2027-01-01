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
        known = lambda conv: str(conv).startswith("mc:")  # noqa: E731
        rows = kolejka.clean_rows(
            {ALARM: {"convs": ["mc:c:A", "mc:c:A", "zły"], "mode": "coś", "limit": 900}, "zły rodzaj": {}, "automation": {}},
            known,
        )
        self.assertEqual(rows[ALARM], {"convs": ["mc:c:A"], "mode": "all", "limit": 200})
        self.assertEqual(list(rows), [ALARM, "automation"])
        order = kolejka.clean_order([ALARM, "bot", "bot", "zły rodzaj"], [])
        self.assertEqual(order, [ALARM, "bot", "direct", "channel", "trial", "forward"])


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
        rows = {**self.chat.settings["queue"]["rows"], kind: {"convs": ["mc:c:Rodzina"], **row}}
        await self.chat.async_set_settings({"queue": {"order": [kind, *self.chat.settings["queue"]["order"]], "rows": rows}})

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
        answer = self.chat.outbox.add(ALARM, "Ostrzeżenie", ref="a1")
        self.assertEqual(answer["state"], "waiting")
        # To samo zgłoszenie drugi raz nie nadaje drugi raz
        self.assertEqual(self.chat.outbox.add(ALARM, "Ostrzeżenie", ref="a1")["id"], answer["id"])
        await self.settle()
        self.assertEqual([text for _, text in self.node.sent], ["Ostrzeżenie"])
        msg = self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"][0]
        self.assertEqual((msg["n"], msg["ex"]), ("Ostrzeżenia", ALARM))
        self.repeat(self.node)
        await self.settle()
        self.assertEqual(self.states(), ["sent", "repeated", "delivered"])
        self.assertTrue(self.events[-1][1]["final"])
        self.assertEqual((self.events[-1][1]["ref"], self.chat.outbox.items), ("a1", {}))

    async def test_next_place_when_nobody_repeated(self):
        await self.allow(convs=["mc:c:Rodzina", "mt:c:Dom"], mode="next")
        self.chat.outbox.add(ALARM, "Ostrzeżenie")
        await self.settle()
        self.assertEqual(self.other.sent, [])
        self.repeat(self.node, False)
        await self.settle()
        self.assertEqual([text for _, text in self.other.sent], ["Ostrzeżenie"])
        self.other.on["delivery_update"]({"send_id": f"{self.other.ids}1", "message_type": "channel", "heard": True})
        await self.settle()
        self.assertEqual(self.states()[-1], "delivered")

    async def test_waits_for_a_node_and_expires(self):
        await self.allow()
        self.node.online = False
        with patch.object(kolejka, "EXPIRES", (0.05, 100, 0.1)):
            self.chat.outbox.add(ALARM, "za późno", expires=0)
            self.chat.outbox.add(ALARM, "jeszcze ważna", expires=5)
            await self.settle(0.15)
            self.assertEqual(self.states(), ["expired"])
            self.node.online = True
            await self.settle()
        self.assertEqual([text for _, text in self.node.sent], ["jeszcze ważna"])

    async def test_refusals(self):
        await self.allow(limit=2)
        add = self.chat.outbox.add
        self.assertEqual(add(ALARM, "a" * 300)["reason"], "too_long")
        self.assertEqual(add(ALARM, "   ")["reason"], "empty")
        self.assertEqual(add(ALARM, "hej", channel="#wlkp")["reason"], "not_allowed")
        self.assertEqual(add(ALARM, "hej", network="meshtastic", channel="Rodzina")["reason"], "not_allowed")
        self.assertEqual(add(ALARM, "hej", network="meshcore", channel="Rodzina")["state"], "waiting")
        self.assertEqual(add(ALARM, "hej 2")["state"], "waiting")
        self.assertEqual(add(ALARM, "hej 3")["reason"], "limit")

    async def test_private_person(self):
        await self.allow("automation", convs=[f"mc:d:{KEY}"])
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
        first, second = (self.chat.outbox.add(ALARM, text) for text in ("pierwsza", "druga"))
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
