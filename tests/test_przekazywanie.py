"""Przekazywanie między sieciami: dwa węzły na niby, MeshCore i Meshtastic, oraz MeshCom jako źródło."""

import asyncio
import unittest
from unittest.mock import MagicMock

import test_chat
from test_chat import ADMIN, chat_module

logic = __import__("mrc.logic", fromlist=["x"])
bridge = __import__("mrc.przekazywanie", fromlist=["x"])
kolejka = __import__("mrc.kolejka", fromlist=["x"])
podstawa = __import__("mrc.podstawa", fromlist=["x"])
sieci = __import__("mrc.sieci", fromlist=["x"])


class Node(podstawa.RadioNode):
    """Węzeł, który od razu potwierdza nadanie."""

    online = True
    node_name = ""
    key = ""

    def __init__(self, hass, net, name, channels):
        super().__init__(hass, name)
        self.net, self.node_name, self.key, self.sent = net, name, name.lower(), []
        self.channels = {channel: index for index, channel in enumerate(channels)}

    def async_listen(self, handlers):
        self.handlers = handlers

    async def async_refresh(self, force=False):
        return False

    async def async_send_channel(self, name, text, region, context, reply=None):
        self.sent.append((name, text))
        data = {"message_type": "channel", "channel_idx": self.channels[name], "message": text}
        self.handlers["message_sent"]({**data, "send_id": f"{self.key}{len(self.sent)}"})

    async def async_send_direct(self, *args, **more):
        raise AssertionError("prywatnych nie przekazujemy")

    def hear(self, channel, sender, text, **more):
        self.handlers["message"]({"message_type": "channel", "channel": channel, "sender_name": sender, "message": text, **more})


class BridgeTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        test_chat.saved.clear()
        logic.CLOSED.clear()
        self.hass = MagicMock()
        self.hass.loop = asyncio.get_running_loop()
        self.hass.async_create_background_task = lambda job, name: asyncio.create_task(job)
        self.hass.async_create_task = lambda job: job.close()
        self.mc = Node(self.hass, sieci.MESHCORE, "WEZEL", ["Rodzina", "#okolica"])
        self.mt = Node(self.hass, sieci.MESHTASTIC, "Dom", ["Spacer"])
        self.cm = Node(self.hass, sieci.MESHCOM, "SQ3I-1", ["260"])
        # Liczy się tylko sieć i kanał, więc MeshCore jest tu bez przekaźników
        tools = chat_module.Nodes
        chat_module.Nodes = lambda hass, node: podstawa.Plain(node)
        self.addCleanup(setattr, chat_module, "Nodes", tools)
        self.chat = chat_module.Chat(self.hass, [self.mc, self.mt, self.cm])
        await self.chat.async_start()

    async def asyncTearDown(self):
        await self.chat.async_stop()

    async def rules(self, *rows):
        made = [{"id": f"r{i}", "on": True, "limit": 20, **row} for i, row in enumerate(rows)]
        await self.chat.async_set_settings({"forward": made})
        return self.chat.settings["forward"]

    async def settle(self):
        for _ in range(20):
            await asyncio.sleep(0)

    async def test_nothing_by_default(self):
        self.mc.hear("#okolica", "Ala", "hej")
        await self.settle()
        self.assertEqual((self.mt.sent, self.cm.sent), ([], []))

    async def test_one_way(self):
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer"})
        self.mc.hear("#okolica", "Ala", "hej")
        self.mc.hear("Rodzina", "Ala", "to nie")
        self.mt.hear("Spacer", "Jan", "w drugą stronę nie")
        await self.settle()
        self.assertEqual((self.mt.sent, self.mc.sent), ([("Spacer", "[MC] Ala: hej")], []))
        self.assertEqual(self.chat.bridge.shown()["r0"]["done"], 1)
        (row,) = [msg for msg in self.chat._messages["mt:c:Spacer"] if msg.get("o")]
        self.assertEqual(row["fw"], 1)

    async def test_no_loop(self):
        """W obie strony, a druga bramka w okolicy robi to samo: nic nie krąży."""
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer", "both": True})
        self.mc.hear("#okolica", "Ala", "hej")
        self.mt.hear("Spacer", "Inna bramka", "[MC] Ala: hej")
        self.mc.hear("#okolica", "Inna bramka", "[MT] Jan: cześć")
        self.mt.hear("Spacer", "Dom", "nasz węzeł słyszany z boku")
        await self.settle()
        self.assertEqual((self.mt.sent, self.mc.sent), ([("Spacer", "[MC] Ala: hej")], []))
        self.mt.hear("Spacer", "Jan", "cześć")
        await asyncio.sleep(0)
        await self.settle()
        self.assertEqual(self.mc.sent, [("#okolica", "[MT] Jan: cześć")])

    async def test_own_words(self):
        """Domownik tak, bot i cudza integracja nie."""
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer"})
        await self.chat.async_send(ADMIN, "mc:c:#okolica", "idziemy")
        await self.chat.async_transmit(self.chat.station("wezel"), "mc:c:#okolica", "odpowiedź", {"b": "r1", "u": "x"})
        await self.chat.async_transmit(self.chat.station("wezel"), "mc:c:#okolica", "alarm", {"ex": "a:b"})
        await self.settle()
        self.assertEqual(self.mt.sent, [("Spacer", "[MC] WEZEL: idziemy")])

    async def test_only_owner_to_meshcom(self):
        """Do MeshCom idzie tylko to, co właściciel znaku napisał sam ze swojego konta."""
        rule = {"from": "mc:c:#okolica", "to": "cm:c:260", "both": True}
        self.assertFalse((await self.rules(rule))[0]["on"])  # nie wiadomo, czyj jest znak
        self.assertTrue((await self.rules({**rule, "owner": ADMIN.id}))[0]["on"])
        self.mc.hear("#okolica", "Ala", "hej")
        self.mc.hear("#okolica", "SQ3I", "podpis właściciela, ale z radia")
        await self.chat.async_transmit(self.chat.station("wezel"), "mc:c:#okolica", "żona", {"n": "Ala", "u": "ala"})
        await self.settle()
        self.assertEqual(self.cm.sent, [])
        await self.chat.async_send(ADMIN, "mc:c:#okolica", "jestem na paśmie")
        await self.settle()
        self.assertEqual(self.cm.sent, [("260", "[MC] WEZEL: jestem na paśmie")])
        self.cm.hear("260", "SP3ABC-1", "73")
        await asyncio.sleep(0)
        self.assertEqual(self.chat.bridge.shown()["r0"]["done"], 1)

    async def test_from_meshcom(self):
        await self.rules({"from": "cm:c:260", "to": "mt:c:Spacer"})
        self.cm.hear("260", "SP3ABC-1", "73")
        await self.settle()
        self.assertEqual(self.mt.sent, [("Spacer", "[CM] SP3ABC-1: 73")])

    async def test_private_stays(self):
        rows = await self.rules({"from": "mc:d:abcdefabcdef", "to": "mt:c:Spacer"}, {"from": "mc:c:Rodzina", "to": "mc:c:#okolica"})
        self.assertEqual([row["on"] for row in rows], [False, False])

    async def test_closed_to_open(self):
        """Z kanału z kluczem tam, gdzie czyta każdy, dopiero po osobnej zgodzie."""
        rule = {"from": "mc:c:Rodzina", "to": "mt:c:Spacer"}
        await self.rules(rule)
        self.mc.hear("Rodzina", "Ala", "klucz pod wycieraczką")
        await self.settle()
        self.assertEqual(self.mt.sent, [])
        await self.rules({**rule, "sure": True})
        self.mc.hear("Rodzina", "Ala", "jedziemy")
        await self.settle()
        self.assertEqual(len(self.mt.sent), 1)
        logic.CLOSED.add("mt:c:Spacer")
        self.assertFalse(logic.leaks("mc:c:Rodzina", "mt:c:Spacer"))

    async def test_commands_stay(self):
        """Polecenie dla domu nie wychodzi do innej sieci, także ze złym kodem."""
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer"})
        self.chat.bot.orders = lambda text: text.startswith("zapal")
        self.mc.hear("#okolica", "Ala", "zapal lampę 1234")
        self.mc.hear("#okolica", "Ala", "ładna pogoda")
        await self.settle()
        self.assertEqual(self.mt.sent, [("Spacer", "[MC] Ala: ładna pogoda")])

    async def test_limit_and_length(self):
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer", "limit": 2})
        self.addCleanup(setattr, kolejka, "GAP", kolejka.GAP)
        kolejka.GAP = 0
        for index in range(4):
            self.mc.hear("#okolica", "Ala", f"{index} " + "ż" * 150)
        for _ in range(10):
            await self.settle()
        self.assertEqual(len(self.mt.sent), 2)
        self.assertTrue(self.mt.sent[0][1].endswith("ż…"))
        self.assertLessEqual(len(self.mt.sent[0][1].encode()), 200)
        state = self.chat.bridge.shown()["r0"]
        self.assertEqual((state["done"], state["lost"], state["hour"]), (2, 2, 2))

    async def test_node_down(self):
        await self.rules({"from": "mc:c:#okolica", "to": "mt:c:Spacer"})
        self.mt.online = False
        self.mc.hear("#okolica", "Ala", "hej")
        await self.settle()
        self.assertEqual(self.chat.bridge.shown()["r0"]["why"], "node_down")


if __name__ == "__main__":
    unittest.main()
