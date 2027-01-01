"""Węzeł Meshtastic na udawanej integracji: nic nie wychodzi w radio."""

import asyncio
import base64
import types
import unittest
from unittest.mock import MagicMock

import test_chat
from test_chat import ADMIN, chat_module

mt = __import__("mrc.meshtastic", fromlist=["x"])
ME, ALA, OLEK = 0xA1B2C3D4, 0x0000BEEF, 0x12345678
LOADED = mt.ConfigEntryState.LOADED
DEFAULT, OWN = base64.b64encode(b"\x01").decode(), base64.b64encode(bytes(range(32))).decode()


class NoAck(Exception):
    def __init__(self, error):
        super().__init__("")
        self.translation_placeholders = {"error": error}


class Client:
    """Te same funkcje i zdarzenia, co w oficjalnej integracji."""

    def __init__(self, bus):
        self.bus, self.sent, self.number = bus, [], 100
        self.connection_state = "connected"
        self.links = []
        self.result = asyncio.Event()
        self.error = None
        self.takes = True
        self.rows = [
            {"index": 0, "role": "PRIMARY", "settings": {"name": "", "psk": DEFAULT}},
            {"index": 1, "role": "SECONDARY", "settings": {"name": "Dom", "psk": OWN}},
            {"index": 2, "role": "SECONDARY", "settings": {"name": "Goly", "psk": ""}},
            {"index": 3, "role": "DISABLED", "settings": {}},
        ]
        self.nodes = {
            ME: {"num": ME, "user": {"longName": "Baza", "shortName": "BAZA"}},
            ALA: {
                "num": ALA,
                "user": {"longName": "Ala", "shortName": "ALA"},
                "lastHeard": 50,
                "position": {"latitudeI": 522000000, "longitudeI": 180000000},
            },
            OLEK: {"num": OLEK, "user": {"longName": "Czujnik", "isUnmessagable": True}},
        }

    async def async_get_channels(self):
        return self.rows

    async def async_get_channel_ids(self):
        return {0: "LongFast", 1: "Dom", 2: "Goly"}

    async def async_get_all_nodes(self):
        return self.nodes

    def get_own_node(self):
        return self.nodes[ME]

    async def async_get_node_local_config(self):
        return {"lora": {"usePreset": True, "modemPreset": "MEDIUM_FAST"}}

    def add_connection_state_listener(self, listener):
        self.links.append(listener)
        return lambda: self.links.remove(listener)

    def new_packet_id(self):
        self.number += 1
        return self.number

    async def send_text(self, text, destination_id="^all", *, packet_id, channel_index=None, accept_repeat=None, **more):
        if not self.takes:
            return False
        self.sent.append({"text": text, "to": destination_id, "channel": channel_index, "accept_repeat": accept_repeat, **more})
        where = {"node": None, "channel": channel_index} if channel_index is not None else {"node": destination_id}
        self.bus.fire("text_message_out", {"from": ME, "to": where, "message": text}, packet_id)
        await self.result.wait()
        if self.error:
            raise NoAck(self.error)
        return True

    async def send_text_with_ack(self, text, destination_id="^all", **more):
        raise AssertionError("nowsza integracja ma send_text z potwierdzeniem")


class Older(Client):
    """Integracja 0.10: potwierdzenie zwraca tylko send_text_with_ack."""

    answer = (ALA, "NONE")

    async def send_text(self, text, destination_id="^all", *, want_ack=False, channel_index=None, packet_id=None):
        raise AssertionError("ta nie czeka na potwierdzenie")

    async def send_text_with_ack(self, text, destination_id=None, *, packet_id, channel_index=None, reply_id=None, on_sent):
        self.sent.append({"text": text, "to": destination_id, "channel": channel_index, "reply_id": reply_id})
        on_sent()
        return self.answer


class Bus:
    def __init__(self):
        self.on = {}

    def async_listen(self, name, handler):
        self.on[name] = handler
        return lambda: self.on.pop(name, None)

    def fire(self, name, data, number=None, entry="mt1", **more):
        event = {"config_entry_id": entry, "data": data, "message_id": number, **more}
        if handler := self.on.get(f"meshtastic_api_{name}"):
            handler(types.SimpleNamespace(data=event))


class MeshtasticTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        test_chat.saved.clear()
        self.bus, self.hass = Bus(), MagicMock()
        self.hass.bus, self.hass.loop = self.bus, asyncio.get_running_loop()
        self.hass.async_create_background_task = lambda job, name: asyncio.create_task(job)
        self.hass.async_create_task = lambda job: job.close()
        self.client = Client(self.bus)
        self.entry = types.SimpleNamespace(
            domain="meshtastic",
            state=LOADED,
            unique_id=str(ME),
            title="Radio",
            runtime_data=types.SimpleNamespace(client=self.client),
        )
        self.hass.config_entries.async_get_entry = lambda ident: self.entry
        self.node = mt.Meshtastic(self.hass, "mt1")
        self.chat = chat_module.Chat(self.hass, [self.node])
        await self.chat.async_start()
        self.station = self.chat.station()

    async def asyncTearDown(self):
        await self.chat.async_stop()

    def receive(self, text="hej", sender=ALA, channel=1, to=None, number=7, **more):
        data = {"from": sender, "to": {"node": to, "channel": channel}, "message": text, "hops_away": 2}
        data |= {"from_long_name": "Ala", "rx_snr": 5.5, "rx_rssi": -90, **more}
        self.bus.fire("text_message", data, number)

    def messages(self, conv):
        return self.chat.async_messages(ADMIN, conv, None)["messages"]

    async def settle(self):
        await asyncio.sleep(0.1)

    async def test_who_and_channels(self):
        self.assertEqual((self.node.tag, self.node.node_name, self.node.online), ("a1b2c3d4", "Baza", True))
        self.assertEqual(self.node.channels, {"LongFast": 0, "Dom": 1, "Goly": 2})
        self.assertEqual(self.node.spreading, 9)
        convs = {item["name"]: item for item in self.chat.async_state(ADMIN)["convs"]}
        # Kanał bez klucza używa głównego, a ten jest znany wszystkim
        self.assertEqual([convs[name]["public"] for name in ("LongFast", "Dom", "Goly")], [True, False, True])
        self.assertEqual(convs["Dom"]["limit"], 200)
        # Czujnik, który nie przyjmuje wiadomości, i własny węzeł nie są na liście osób
        self.assertEqual([(row["conv"], row["name"]) for row in self.chat.people()], [("mt:d:0000beef", "Ala")])

    async def test_private_secondary_follows_the_main_key(self):
        rows = [
            {"index": 0, "role": "PRIMARY", "settings": {"name": "Dom", "psk": OWN}},
            {"index": 1, "role": "SECONDARY", "settings": {"name": "Dom", "psk": ""}},
        ]
        self.assertEqual(mt.channels_of(rows, {}), ({"Dom": 0, "Dom (1)": 1}, {"Dom", "Dom (1)"}))
        # Klucz fabryczny wpisany w całości też zna każdy
        self.assertFalse(mt.is_closed(mt._DEFAULT_KEY))

    async def test_receiving(self):
        self.receive()
        self.receive("z netu", number=8, via_mqtt=True)
        self.receive("zaległa", number=9, store_forward=True)
        self.receive("blisko", number=10, hops_away=0)
        first, net, late, near = self.messages("mt:c:Dom")
        self.assertEqual((first["s"], first["k"], first["h"], first["d"], first["rs"]), ("Ala", "0000beef", 2, 5.5, -90))
        self.assertEqual((net["net"], "d" in net, late["late"], "d" in late), (1, False, 1, False))
        self.assertEqual((near["v"], "v" in first, "off" in first), (1, False, False))
        # Prywatna do nas i cudza, którą radio też podało
        self.receive("tajne", channel=None, to=ME, number=11)
        self.receive("nie nasze", channel=None, to=OLEK, number=12)
        self.bus.fire("text_message", {"from": ALA, "to": {"channel": 1}, "message": "inny węzeł"}, 13, entry="mt2")
        self.assertEqual([msg["m"] for msg in self.messages("mt:d:0000beef")], ["tajne"])
        self.assertEqual(len(self.messages("mt:c:Dom")), 4)
        # Ta sama treść drugi raz to nowa wiadomość, bo powtórki odrzuca radio
        self.receive("tajne", channel=None, to=ME, number=14)
        self.assertEqual(len(self.messages("mt:d:0000beef")), 2)

    async def test_new_channel_and_unknown_sender(self):
        self.client.rows[3] = {"index": 3, "role": "SECONDARY", "settings": {"name": "Nowy", "psk": OWN}}
        self.receive("hej", sender=0xCAFE, channel=3, from_long_name=None, from_short_name=None)
        await self.settle()
        self.assertEqual([msg["s"] for msg in self.messages("mt:c:Nowy")], ["!0000cafe"])
        self.receive("hej", channel=6)
        await self.settle()
        self.assertEqual(len(self.chat._messages), 1)

    async def test_replies_and_reactions(self):
        self.receive("Kto jedzie?")
        ident = self.messages("mt:c:Dom")[0]["i"]
        self.receive("Ja", sender=OLEK, number=8, reply_id=7, from_long_name="Olek")
        self.receive("do nieznanej", number=9, reply_id=999)
        for number in (10, 11):
            self.receive("👍", sender=OLEK, number=number, reply_id=7, is_reaction=True, from_long_name="Olek")
        self.receive("👍", number=12, reply_id=12345, is_reaction=True)
        first, answer, lost = self.messages("mt:c:Dom")
        self.assertEqual(first["rx"], [["👍", "Olek", "12345678"]])
        self.assertEqual((answer["re"], lost["re"]), ({"i": ident, "s": "Ala", "m": "Kto jedzie?"}, {}))

        self.client.result.set()
        await self.chat.async_send(ADMIN, "mt:c:Dom", "I ja", reply=ident)
        await self.settle()
        self.assertEqual(self.client.sent[-1]["reply_id"], 7)
        mine = self.messages("mt:c:Dom")[-1]
        self.assertEqual((mine["re"]["i"], mine["e"]), (ident, 101))

    async def test_sending_to_a_channel(self):
        await self.chat.async_send(ADMIN, "mt:c:Dom", "hej")
        msg = self.messages("mt:c:Dom")[0]
        self.assertEqual((msg["o"], msg["u"], msg["w"], msg["x"]), (True, "robert", "a1b2c3d4", {}))
        sent = self.client.sent[0]
        self.assertEqual((sent["channel"], sent["want_ack"], sent["accept_repeat"]), (1, True, True))
        self.client.result.set()
        await self.settle()
        self.assertEqual(self.messages("mt:c:Dom")[0]["x"], {"heard": True, "end": True})
        # Nikt nie powtórzył
        self.client.error = "Routing error: MAX_RETRANSMIT (no acknowledgement)"
        await self.chat.async_send(ADMIN, "mt:c:Dom", "cisza")
        await self.settle()
        self.assertEqual(
            self.messages("mt:c:Dom")[1]["x"], {"heard": False, "end": True, "why": "MAX_RETRANSMIT"}
        )

    async def test_sending_privately(self):
        self.client.result.set()
        await self.chat.async_send(ADMIN, "mt:d:0000beef", "hej")
        await self.settle()
        msg = self.messages("mt:d:0000beef")[0]
        self.assertEqual((msg["to"], msg["x"]), ("Ala", {"ack": True, "end": True}))
        self.assertEqual((self.client.sent[0]["to"], bool(self.client.sent[0]["accept_repeat"])), (ALA, False))
        for error, why in (
            ("another node repeated it, but the recipient did not confirm it", "RELAYED"),
            ("nothing arrived within 60 seconds", "TIMEOUT"),
            ("Routing error: PKI_UNKNOWN_PUBKEY (the node does not know)", "PKI_UNKNOWN_PUBKEY"),
        ):
            self.client.error = error
            await self.chat.async_send(ADMIN, "mt:d:0000beef", "hej")
            await self.settle()
            self.assertEqual(self.messages("mt:d:0000beef")[-1]["x"], {"ack": False, "end": True, "why": why})
        # Radio ponawia samo, czat nie nadaje drugi raz
        self.assertEqual(len(self.client.sent), 4)

    async def test_older_integration(self):
        """Ten sam wynik z wydaną integracją 0.10, która ma inne funkcje."""
        client = self.entry.runtime_data.client = Older(self.bus)
        for answer, state in (
            ((ALA, "NONE"), {"ack": True, "end": True}),
            ((ME, "NONE"), {"ack": False, "end": True, "why": "RELAYED"}),
            ((ME, "NO_CHANNEL"), {"ack": False, "end": True, "why": "NO_CHANNEL"}),
            ((None, None), {"ack": False, "end": True}),
        ):
            client.answer = answer
            await self.chat.async_send(ADMIN, "mt:d:0000beef", "hej")
            await self.settle()
            self.assertEqual(self.messages("mt:d:0000beef")[-1]["x"], state)
        client.answer = (ME, "NONE")
        await self.chat.async_send(ADMIN, "mt:c:Dom", "hej")
        await self.settle()
        self.assertEqual(self.messages("mt:c:Dom")[-1]["x"], {"heard": True, "end": True})

    async def test_radio_did_not_take_it(self):
        self.client.takes = False
        for conv in ("mt:c:Dom", "mt:d:0000beef"):
            with self.assertRaises(chat_module.NetworkError) as caught:
                await self.chat.async_send(ADMIN, conv, "hej")
            self.assertEqual(caught.exception.code, "not_taken")
        self.assertEqual(self.chat._messages, {})
        self.client.connection_state = "reconnecting"
        with self.assertRaises(chat_module.NetworkError) as caught:
            await self.chat.async_send(ADMIN, "mt:c:Dom", "hej")
        self.assertEqual(caught.exception.code, "node_down")

    async def test_sent_by_an_automation(self):
        self.bus.fire("text_message_out", {"from": ME, "to": {"channel": 1}, "message": "z automatyzacji"}, 55)
        self.bus.fire("text_message_out", {"to": {"channel": 1}, "message": "👍", "is_reaction": True}, 56)
        self.bus.fire("text_message_out", {"from": ME, "to": {"node": ALA, "channel": None}, "message": "pa"}, 57)
        msg = self.messages("mt:c:Dom")
        self.assertEqual([(item["m"], item["x"]) for item in msg], [("z automatyzacji", {"end": True, "old": True})])
        self.assertEqual(self.messages("mt:d:0000beef")[0]["to"], "Ala")

    async def test_reload_gives_a_new_client(self):
        old = self.client
        self.entry.state = "ponowna próba"
        self.node._attach()
        self.assertEqual((self.node.online, old.links), (False, []))
        # Znane kanały i nazwa zostają na czas przerwy
        self.assertEqual((list(self.node.channels)[1], self.node.node_name), ("Dom", "Baza"))
        new = Client(self.bus)
        self.entry.state, self.entry.runtime_data.client = LOADED, new
        await self.node.async_probe()
        self.assertEqual((self.node.online, len(new.links)), (True, 1))

    async def test_changed_integration(self):
        """Gdy po aktualizacji zabraknie funkcji, węzeł jest niedostępny, a czat działa dalej."""
        self.entry.runtime_data.client = types.SimpleNamespace(connection_state="connected")
        with self.assertLogs(mt._LOGGER, "ERROR"):
            self.assertFalse(self.node.online)
        await self.chat._async_tick(None)


if __name__ == "__main__":
    unittest.main()
