"""Uprawnienia, wysyłka i historia, bez instalowania HA i bez nadawania."""

import asyncio
from datetime import datetime
import importlib
import json
from pathlib import Path
import sys
import tempfile
import time
import types
import unittest
import unittest.mock
from unittest.mock import MagicMock

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
saved = {}


class Fake(types.ModuleType):
    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        return MagicMock()


class FakeStore:
    def __class_getitem__(cls, _item):
        return cls

    def __init__(self, _hass, _version, key, private=False):
        assert private, "historia rozmów nie może być czytelna dla innych"
        self.key = key

    async def async_load(self):
        return saved.get(self.key)

    async def async_save(self, data):
        saved[self.key] = data

    async def async_remove(self):
        saved.pop(self.key, None)

    def async_delay_save(self, data, _delay):
        saved[self.key] = data()


for name in (
    "homeassistant",
    "homeassistant.auth",
    "homeassistant.auth.models",
    "homeassistant.config_entries",
    "homeassistant.core",
    "homeassistant.exceptions",
    "homeassistant.helpers",
    "homeassistant.helpers.aiohttp_client",
    "homeassistant.helpers.area_registry",
    "homeassistant.helpers.device_registry",
    "homeassistant.helpers.entity_registry",
    "homeassistant.helpers.event",
    "homeassistant.helpers.storage",
    "homeassistant.util",
):
    sys.modules[name] = Fake(name)
sys.modules["homeassistant.core"].callback = lambda function: function
sys.modules["homeassistant.core"].Context = lambda user_id: user_id
sys.modules["homeassistant.helpers.storage"].Store = FakeStore
sys.modules["homeassistant.exceptions"].HomeAssistantError = type("HomeAssistantError", (Exception,), {})
for name in ("ServiceValidationError", "Unauthorized"):
    base = sys.modules["homeassistant.exceptions"].HomeAssistantError
    setattr(sys.modules["homeassistant.exceptions"], name, type(name, (base,), {}))
sys.modules["homeassistant.util"].dt = types.SimpleNamespace(
    parse_datetime=datetime.fromisoformat,
    now=datetime.now,
    start_of_local_day=lambda: datetime.now().replace(hour=0, minute=0, second=0, microsecond=0),
)
sys.modules["mrc"] = types.ModuleType("mrc")
sys.modules["mrc"].__path__ = [str(ROOT)]
chat_module = importlib.import_module("mrc.chat")
meshcore = importlib.import_module("mrc.meshcore")
sieci = importlib.import_module("mrc.sieci")
HomeAssistantError = sys.modules["homeassistant.exceptions"].HomeAssistantError
KEY = "abcdefabcdef"


class Node:
    """Węzeł na niby: zapamiętuje, co poszłoby w radio."""

    online = True
    silent = False
    entry_id = "wpis"

    def __init__(self, tag="aaaaaa", name="WEZEL", net=sieci.MESHCORE):
        self.net = net
        self.tag, self.node_name = tag, name
        self.key = tag
        self.ids = "s" if tag == "aaaaaa" else tag
        self.channels = {"Public": 0, "Rodzina": 1, "#wlkp": 2}
        self.relays = {"aa11" + "0" * 60: "Wieża"}
        self.seen = {}
        self.sent = []
        self.answer = "ok"
        self.flood = False
        self.contacts = {}
        self.place = None
        self.closed = set()
        self.retries = net is sieci.MESHCORE
        self.spreading = 8
        self.versions = {}
        self.first = {}
        self.own = {"name": name, "tx": 16, "radio": [869.6, 62.5, 8, 8]}

    def manager(self):
        return sys.modules["mrc.podstawa"].Plain(self)

    def async_listen(self, handlers):
        self.on = handlers

    def async_close(self):
        pass

    def async_entities(self):
        return {}

    def firmware(self, key=""):
        return self.versions.get(key)

    async def async_refresh(self, force=False):
        return False

    def heard(self):
        self.silent = False

    async def async_probe(self):
        self.probes = getattr(self, "probes", 0) + 1

    async def async_ready(self):
        if self.silent:
            raise meshcore.NetworkError("node_silent", self.node_name)

    async def async_place(self):
        return self.place

    def contact(self, key):
        return {"adv_name": "Kolega"} if key == KEY else None

    async def async_send_channel(self, name, text, region, context):
        await self._out({"message_type": "channel", "channel_idx": self.channels[name], "scope": region}, text)

    async def async_send_direct(self, key, text, stamp, attempt=0):
        await asyncio.sleep(0)
        if self.answer != "ok":
            raise meshcore.NetworkError("failed", "rejected")
        self.sent.append(({"message_type": "direct", "stamp": stamp, "attempt": attempt}, text))
        self.codes = [*getattr(self, "codes", []), f"kod{len(self.sent)}"]
        return {"type": int(self.flood), "expected_ack": self.codes[-1], "suggested_timeout": 10}

    async def async_forget_route(self, key):
        self.sent.append(("reset", key))
        self.flood = True

    async def _out(self, data, text):
        await asyncio.sleep(0)
        if self.answer == "ok":
            self.sent.append((data, text))
            self.on["message_sent"]({**data, "message": text, "send_id": f"{self.ids}{len(self.sent)}"})
        elif self.answer == "event":
            self.on["message_send_failed"]({**data, "reason": "not_connected"})
        elif self.answer == "raise":
            raise HomeAssistantError("polityka")


def user(ident, admin=False):
    return types.SimpleNamespace(id=ident, name=ident.title(), is_admin=admin)


ADMIN, ALA, OBCY = user("robert", True), user("ala"), user("obcy")


class ChatTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        saved.clear()
        self.node = Node()
        self.hass = MagicMock()
        self.hass.loop = asyncio.get_running_loop()
        self.chat = chat_module.Chat(self.hass, [self.node])
        await self.chat.async_start()
        await self.chat.async_set_settings(
            {"accounts": {"ala": {"channels": ["Rodzina"]}}, "regions": {"#wlkp": "wlkp"}}
        )
        self.got = {}
        for who in (ADMIN, ALA, OBCY):
            self.got[who.id] = []
            self.chat.async_subscribe(who, self.got[who.id].append)
            self.got[who.id].clear()

    def receive(self, channel="Rodzina", text="hej", **more):
        self.node.on["message"](
            {
                "message_type": "channel",
                "channel": channel,
                "message": text,
                "sender_name": "Ktoś",
                "hop_count": 0,
                **more,
            }
        )

    def direct(self, text="tajne"):
        self.node.on["message"]({"message_type": "direct", "pubkey_prefix": KEY, "message": text, "hop_count": 0})

    def convs(self, who):
        return {conv["name"] for conv in self.chat.async_state(who)["convs"]}

    async def test_names_come_with_time(self):
        """Nieznany przekaźnik dostaje nazwę także w starej wiadomości."""
        log = [{"path_len": 2, "path": "aa11cc33", "path_hash_size": 2}]
        self.receive("Rodzina", "hej", hop_count=2, rx_log_data=log)
        page = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]
        self.assertEqual((page[-1]["r"], page[-1]["p"]), (["Wieża", "cc33"], ["aa11", "cc33"]))
        self.node.relays["cc33" + "0" * 60] = "Las"
        self.chat._learn()
        page = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]
        self.assertEqual(page[-1]["r"], ["Wieża", "Las"])
        # Po usunięciu bazy zostaje nazwa zapisana przy wiadomości
        self.node.relays = {}
        await self.chat.book.async_clear(self.chat.settings)
        self.chat._learn()
        page = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]
        self.assertEqual(page[-1]["r"], ["Wieża", "cc33"])

    async def test_lost_link_without_an_event(self):
        """MeshCore wczytany od nowa nie zgłasza połączenia, a strona i tak ma pokazać prawdę."""
        told, seen = [], self.got["ala"]
        self.chat._notifier.async_link = lambda node: told.append(node.online)
        for online in (False, True):
            self.node.online = online
            await self.chat._async_tick(None)
            self.assertEqual([row["online"] for row in seen[-1]["nodes"]], [online])
        self.assertEqual((told, len(seen)), ([False, True], 2))
        await self.chat._async_tick(None)
        self.assertEqual(len(seen), 2)  # bez zmian nic nie wysyła

    async def test_admin_hears_about_failed_messages(self):
        told = []

        async def failed(reason, channel):
            told.append((reason, channel))

        self.chat._notifier.async_failed = failed
        self.hass.async_create_task = lambda coro: asyncio.ensure_future(coro)
        # Cudza wysyłka, np. alert z automatyzacji
        self.node.on["message_send_failed"]({"message_type": "channel", "channel_idx": 2, "reason": "rejected"})
        await asyncio.sleep(0)
        self.assertEqual(told, [("rejected", "#wlkp")])
        self.node.answer = "event"
        await self.refused("not_connected", ALA, "mc:c:Rodzina", "hej")
        await asyncio.sleep(0)
        self.assertEqual(told[1:], [("not_connected", "Rodzina")])
        # O nieudanej odpowiedzi z telefonu mówi już inne powiadomienie
        self.chat._notifier.replying = True
        await self.refused("not_connected", ALA, "mc:c:Rodzina", "hej")
        await asyncio.sleep(0)
        self.assertEqual(len(told), 2)

    async def bot(self, **change):
        """Włączony bot z jedną regułą, bez czekania przed odpowiedzią."""
        self.hass.config.language = "pl"
        self.hass.async_create_background_task = lambda coro, _name: asyncio.create_task(coro)
        self.hass.states.get = lambda _entity: None
        rule = {
            "on": True,
            "chats": ["mc:c:Rodzina", "mc:c:#wlkp"],
            "words": ["test"],
            "answer": "🤖 {nadawca}: {hopy}",
        }
        rule |= {"name": "Test", "limits": {"gap": 0, "person": 0}} | change
        sys.modules["mrc.bot"].random = types.SimpleNamespace(uniform=lambda _low, _high: 0)
        await self.chat.async_set_bot({"on": True, "rules": [rule]})

    async def heard(self, *args, **more):
        self.receive(*args, **{"rx_log_data": [{"path_len": 0}], **more})
        for _ in range(8):
            await asyncio.sleep(0)

    def out(self):
        return [text for _data, text in self.node.sent]

    async def test_bot_answers(self):
        await self.bot()
        await self.heard("#wlkp", "Test!")
        self.assertEqual(self.out(), ["🤖 Ktoś: bezpośrednio"])
        self.assertEqual(self.node.sent[0][0]["scope"], "#wlkp")
        last = self.chat.async_messages(ADMIN, "mc:c:#wlkp", None)["messages"][-1]
        self.assertEqual((last["n"], last.get("u"), last["b"], last["w"]), ("Bot", None, True, "aaaaaa"))
        self.assertEqual(last["rn"], "Test")
        self.assertEqual(self.chat.bot.log[-1]["m"], "🤖 Ktoś: bezpośrednio")
        self.assertEqual(saved[next(key for key in saved if "bot" in saved[key])]["bot"]["log"], self.chat.bot.log)
        self.assertNotIn({"type": "bot"}, self.got["ala"])

    async def test_bot_stays_quiet(self):
        await self.bot()
        await self.heard("#wlkp", "test", rx_log_data=[])
        self.assertEqual(self.chat.bot.log[-1]["x"], "old")
        await self.heard("#wlkp", "test", hop_count=11)
        self.assertEqual(self.chat.bot.log[-1]["x"], "hops")
        for channel, text, sender in (
            ("Public", "test", "Ola"),
            ("#wlkp", "hej", "Ola"),
            ("#wlkp", "test", "MiejskiBot"),
        ):
            await self.heard(channel, text, sender_name=sender)
        # Echo własnej wiadomości, usłyszane drugim węzłem
        await self.chat.async_send(ADMIN, "mc:c:#wlkp", "test")
        await self.heard("#wlkp", "test", sender_name="WEZEL")
        self.node.sent.clear()
        await self.chat.async_set_bot({"on": False})
        await self.heard("#wlkp", "test")
        self.assertEqual(self.out(), [])
        self.assertEqual(len(self.chat.bot.log), 2)

    async def test_bot_limits_and_switch_while_waiting(self):
        await self.bot(limits={"gap": 60})
        self.receive("#wlkp", "test", rx_log_data=[1])
        await self.heard("#wlkp", "test", sender_name="Ola")
        self.assertEqual(len(self.out()), 1)
        self.assertEqual([row.get("x") for row in self.chat.bot.log], [None, "gap"])
        self.receive("Rodzina", "test", rx_log_data=[1])
        await self.chat.async_set_bot({"on": False})
        for _ in range(5):
            await asyncio.sleep(0)
        self.assertEqual(len(self.out()), 1)
        self.assertIn("off", [row.get("x") for row in self.chat.bot.log])

    async def test_bot_private(self):
        await self.bot(chats=[], direct=True)
        self.direct("test")
        await asyncio.sleep(0)
        self.assertEqual(self.chat.bot.log[-1]["x"], "old")  # tuż po połączeniu węzeł oddaje zaległości
        self.chat.station().linked = 0
        self.direct("test")
        for _ in range(8):
            await asyncio.sleep(0)
        self.assertEqual(self.out(), ["🤖 Kolega: bezpośrednio"])

    async def test_bot_refuses_bad_rule_and_long_answer(self):
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.bot(answer="{encja:lock.dom}")
        self.assertEqual(caught.exception.code, "bot_secret")
        self.assertEqual(self.chat.bot.settings["rules"], [])
        await self.bot(answer="a" * 200)
        await self.heard("#wlkp", "test")
        self.assertEqual((self.out(), self.chat.bot.log[-1]["x"]), ([], "too_long"))

    async def test_bot_log(self):
        """Wyczyszczenie dziennika nie zeruje limitów, a stare „bez limitu” zostaje bez limitu."""
        bot = self.chat.bot
        rule = {"id": "a", "name": "A", "chats": [], "words": ["x"], "answer": "y", "limits": {"hops": 20}}
        now = time.time()
        log = [
            {"t": now - 5, "r": "a", "c": "k", "s": "Ola", "m": "y"},
            {"t": now, "r": "a", "c": "k", "s": "Ela", "x": "hops"},
        ]
        bot.load({"settings": {"rules": [rule]}, "log": log})
        self.assertEqual(bot.settings["rules"][0]["limits"]["hops"], 21)
        bot.load({"settings": {"rules": [rule | {"limits": {"hops": 20}}], "keep": 200}, "log": log})
        self.assertEqual(bot.settings["rules"][0]["limits"]["hops"], 20)
        self.assertEqual([row["s"] for row in bot.entries("", "", 20)["rows"]], ["Ela", "Ola"])
        self.assertEqual([row["s"] for row in bot.entries("a", "done", 20)["rows"]], ["Ola"])
        self.assertEqual(bot.entries("", "", 1)["count"], 2)
        await self.chat.async_clear_bot_log()
        self.assertEqual(bot.entries("", "", 20), {"rows": [], "count": 0})
        self.assertEqual([(row["s"], "m" in row) for row in bot.log], [("Ola", False)])

    async def test_bot_failed_send(self):
        await self.bot()
        self.node.online = False
        await self.heard("#wlkp", "test")
        self.assertEqual(self.chat.bot.log[-1]["x"], "node_down")

    async def control(self, works=True, **change):
        """Reguła, która zapala lampę. works=False: lampa nie reaguje."""
        lamp = {"light.salon": "off"}

        async def call(domain, service, data, blocking):
            if works:
                lamp[data["entity_id"]] = service.removeprefix("turn_")

        self.hass.services.async_call = call
        await self.chat.async_set_bot({"mode": "careful"})
        rule = {"chats": ["mc:c:Rodzina"], "words": ["włącz światło"], "answer": "{nadawca}: {wynik}"}
        await self.bot(**rule, action={"entity": "light.salon", "service": "turn_on"}, **change)
        self.hass.states.get = lambda entity: (
            types.SimpleNamespace(state=lamp[entity], attributes={}) if entity in lamp else None
        )
        return lamp

    async def command(self, text="włącz światło", sent=None, **more):
        log = [{"path_len": 0, "timestamp": time.time() if sent is None else sent}]
        await self.heard("Rodzina", text, rx_log_data=log, **more)

    def why(self):
        return self.chat.bot.log[-1].get("x")

    async def test_control(self):
        lamp = await self.control()
        # Tryb bez sterowania wyłącza regułę, ale jej nie kasuje
        await self.chat.async_set_bot({"mode": "reply"})
        await self.command()
        self.assertEqual((lamp["light.salon"], self.out()), ("off", []))
        shown = self.chat.bot.public()["settings"]["rules"][0]
        self.assertEqual((shown["on"], shown["why"]), (False, "control_mode"))
        with self.assertRaises(meshcore.NetworkError):
            await self.chat.async_set_bot({"rules": [{**shown, "on": True}]})
        self.assertEqual(self.chat.bot.settings["mode"], "reply")
        await self.chat.async_set_bot({"mode": "careful"})
        await self.chat.async_set_bot({"rules": [{**shown, "on": True}]})
        now = time.time()
        await self.command(sent=now)
        self.assertEqual((lamp["light.salon"], self.out()), ("on", ["Ktoś: włączone"]))
        # To samo nagranie puszczone jeszcze raz i polecenie sprzed kwadransa
        lamp["light.salon"] = "off"
        await self.command(sent=now)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "again"))
        await self.command(sent=now - 900)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "clock"))
        await self.command("czy ktoś włącz światło")
        self.assertEqual((lamp["light.salon"], len(self.out())), ("off", 1))
        self.assertIn(["mc:c:Rodzina", now, "włącz światło"], self.chat.bot.data()["used"])

    async def test_refused_command_is_used_up(self):
        """Drugie wysłanie zatrzymał limit, więc jego nagranie też nie może zadziałać."""
        lamp = await self.control(limits={"gap": 60, "person": 0})
        first, second = time.time() - 30, time.time()
        await self.command(sent=first)
        lamp["light.salon"] = "off"
        await self.command(sent=second)
        self.assertEqual(self.why(), "gap")
        self.chat.bot.log[0]["t"] -= 120  # przerwa minęła
        await self.command(sent=second)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "again"))

    async def test_copy_before_update(self):
        await self.bot(code="")
        await self.chat.async_set_settings({"months": 3})
        await self.heard("#wlkp", "test")
        module = sys.modules["mrc.kopie"]
        module.VERSION = "9.9"
        copies = self.chat.copies = module.Copies(self.hass)
        await copies.async_start(chat_module._without_history(self.chat._config_data()))
        self.assertEqual(len(copies.listed()), 1)
        self.assertNotIn("log", repr(copies._items))
        await self.chat.async_set_settings({"months": 9})
        await self.chat.async_set_bot({"rules": []})
        await self.chat.async_restore(copies.listed()[0]["at"])
        self.assertEqual((self.chat.settings["months"], len(self.chat.bot.settings["rules"])), (3, 1))
        self.assertEqual(self.chat.bot.log[-1]["m"], "🤖 Ktoś: bezpośrednio")
        await self.chat.async_restore(copies.listed()[0]["at"])
        self.assertEqual((self.chat.settings["months"], self.chat.bot.settings["rules"]), (9, []))
        with self.assertRaises(meshcore.NetworkError):
            await self.chat.async_restore(1)

    async def test_who_is_home_stays_secret(self):
        """Grupa osób i adres z telefonu to też dane o domu."""
        await self.bot()
        group = types.SimpleNamespace(state="home", attributes={"entity_id": ["person.ola"]})
        self.hass.states.get = lambda entity: group if entity == "group.rodzina" else None
        with self.assertRaises(meshcore.NetworkError) as caught:
            rule = {**self.chat.bot.settings["rules"][0], "answer": "{encja:group.rodzina}"}
            await self.chat.async_set_bot({"rules": [rule]})
        self.assertEqual(caught.exception.code, "bot_secret")

    async def test_stop_saves_everything(self):
        """Po przeładowaniu nie może przyjść spóźniony zapis."""
        await self.bot()
        saved.clear()
        await self.chat.async_stop()
        self.assertTrue(any("bot" in data for data in saved.values()))
        self.assertTrue(any("heard" in data for data in saved.values()))

    async def test_script_changed_after_saving(self):
        """Do zapisanego skryptu ktoś dopisał zamek."""
        await self.control()
        module = sys.modules["mrc.sterowanie"]
        before = module.contents
        module.contents = lambda _hass, entity: ({entity, "lock.dom"}, True)
        try:
            await self.command()
            self.assertEqual((self.out(), self.why()), ([], "risk"))
            shown = self.chat.bot.public()["settings"]["rules"][0]
            self.assertEqual((shown["risk"], shown["why"]), (True, "control_locked"))
        finally:
            module.contents = before

    async def test_script_deeds(self):
        """Ostrzeżenie mówi o zamku, alarmie i bramie, także gdy cel wylicza szablon."""
        module = sys.modules["mrc.sterowanie"]
        config = {
            "sequence": [
                {"action": "lock.unlock", "target": {"entity_id": "{{ drzwi }}"}},
                {"if": [], "then": [{"action": "alarm_control_panel.alarm_disarm", "target": {"entity_id": "all"}}]},
                {"action": "light.turn_on"},
            ]
        }
        scripts = {"script.noc": config, "script.inny": {"sequence": [{"action": "{{ akcja }}"}]}}
        part = types.SimpleNamespace(get_entity=lambda name: types.SimpleNamespace(raw_config=scripts.get(name)))
        hass = types.SimpleNamespace(data={"script": part})
        self.assertEqual(module.deeds(hass, {"script.noc", "light.salon"}), (["disarm", "unlock"], False))
        self.assertEqual(module.deeds(hass, {"script.inny"}), ([], True))

    async def test_control_failure_is_told(self):
        await self.control(works=False)
        module = sys.modules["mrc.sterowanie"]
        before, module._WAIT = module._WAIT, 0.001
        try:
            await self.command()
            await asyncio.sleep(0.4)
        finally:
            module._WAIT = before
        self.assertEqual(self.out(), ["Ktoś: nie udało się"])
        self.assertEqual(self.chat.bot.log[-1]["a"], "failed")

    async def test_check_the_effect(self):
        """Przycisk bramy nic nie mówi, więc o skutku decyduje czujnik."""
        gate = {"button.brama": "unknown", "binary_sensor.brama": "off"}
        works = True

        async def call(_domain, _service, _data, blocking):
            assert blocking
            if works:
                gate["binary_sensor.brama"] = "off" if gate["binary_sensor.brama"] == "on" else "on"

        await self.chat.async_set_bot({"mode": "careful"})
        self.hass.services.async_call = call
        check = {"entity": "binary_sensor.brama", "state": "on", "wait": 5, "skip": False}
        await self.bot(
            chats=["mc:c:Rodzina"],
            words=["włącz światło"],
            answer="{nadawca}: {wynik}",
            action={"entity": "button.brama", "service": "press"},
            check=check,
        )
        self.hass.states.get = lambda entity: (
            types.SimpleNamespace(state=gate[entity], attributes={"device_class": "gate"}) if entity in gate else None
        )
        preview = self.chat.bot.preview(self.chat.bot.settings["rules"][0])
        self.assertEqual(preview["text"], "Wędrowiec: potwierdzone: otwarte")
        await self.command()
        self.assertEqual(self.out(), ["Ktoś: potwierdzone: otwarte"])
        # Brama była już otwarta, a impuls ją zamknął
        await self.command(sent=time.time() + 1)
        self.assertEqual(self.out()[1], "Ktoś: brak potwierdzenia: zamknięte")
        self.assertEqual(self.chat.bot.log[-1]["a"], "unconfirmed")
        # Z włączonym „nic nie rób” impuls na otwartą bramę w ogóle nie wychodzi
        gate["binary_sensor.brama"] = "on"
        self.chat.bot.settings["rules"][0]["check"]["skip"] = True
        await self.command(sent=time.time() + 3)
        self.assertEqual((self.out()[2], gate["binary_sensor.brama"]), ("Ktoś: bez zmian: otwarte", "on"))
        gate["binary_sensor.brama"] = "off"
        works = False
        module = sys.modules["mrc.sterowanie"]
        self.chat.bot.settings["rules"][0]["check"]["wait"] = 0.1
        await self.command(sent=time.time() + 2)
        await asyncio.sleep(0.4)
        self.assertEqual(self.out()[3], "Ktoś: brak potwierdzenia: zamknięte")
        self.assertEqual(module.word("done", True), "uruchomione")

    async def test_long_automation_is_not_stopped(self):
        """Automatyzacja z opóźnieniem trwa dłużej niż cierpliwość bota."""
        seen = []

        async def call(domain, service, _data, blocking):
            seen.append((domain, service, blocking))

        await self.control()
        self.hass.services.async_call = call
        self.hass.states.get = lambda _entity: types.SimpleNamespace(state="on", attributes={})
        rule = {**self.chat.bot.settings["rules"][0], "action": {"entity": "automation.noc", "service": "trigger"}}
        module = sys.modules["mrc.sterowanie"]
        before, module.contents = module.contents, lambda _hass, entity: ({entity}, True)
        try:
            self.assertEqual(await self.chat.bot.async_try(rule), "uruchomione")
        finally:
            module.contents = before
        self.assertEqual(seen, [("automation", "trigger", False)])

    async def test_control_code(self):
        lamp = await self.control(code="4321")
        shown = self.chat.bot.public()
        self.assertNotIn("4321", repr(shown))
        # Zapis z panelu bez zmiany kodu go nie kasuje
        await self.chat.async_set_bot({"rules": shown["settings"]["rules"]})
        self.assertEqual(self.chat.bot.settings["rules"][0]["code"], "4321")
        await self.command()
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "code"))
        await self.command("włącz światło 4321")
        self.assertEqual(lamp["light.salon"], "on")
        lamp["light.salon"] = "off"
        for number in range(4):
            await self.command(f"włącz światło 000{number}")
        await self.command("włącz światło 4321")
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "locked"))
        self.assertNotIn("4321", repr(self.chat.bot.log))

    async def test_control_is_told_to_administrators(self):
        """Osobne powiadomienie zamiast zwykłego. Gdy reguła milknie po złych kodach, jedno ostrzeżenie."""
        await self.control(code="4321", limits={"gap": 0, "person": 0, "tries": 3}, name="Światło")
        told, plain, warned = [], [], []
        self.chat.async_warn = lambda *news: warned.append(news)
        self.chat.async_control = lambda *news: told.append(news)

        def message(_conv, _name, msg, control=False):
            plain.append((msg["m"], control))
            return asyncio.sleep(0)

        self.chat._notifier.async_message = message
        await self.command("włącz światło 4321")
        self.assertEqual((told, plain[0]), ([("Ktoś", "light.salon", "włączone")], ("włącz światło 4321", True)))
        for number in range(3):
            await self.command(f"włącz światło 000{number}", sender_name=f"Ktoś{number}")
        self.assertEqual((told[1:], warned, plain[-1][1]), ([], [("wrong", "Światło", "3", "Ktoś2")], False))
        await self.command("włącz światło 0009")
        self.assertEqual((len(warned), self.why()), (1, "locked"))
        await self.chat.async_set_bot({"notify": False})
        self.assertFalse(self.chat.bot.controls("mc:c:Rodzina", {"m": "włącz światło 4321", "s": "Ktoś"}))

    async def test_bot_and_a_phone_on_the_own_node(self):
        """Wiadomość z aplikacji przez drugi własny węzeł to zwykłe pytanie do bota."""
        await self.bot()
        await self.heard("#wlkp", "test", sender_name="WEZEL")
        self.assertEqual(len(self.out()), 1)

    async def test_control_in_private(self):
        lamp = await self.control(direct=True, people=["111111111111"])
        self.chat.station().linked = 0
        heard = self.chat.station().overheard

        def ask(sent, text="włącz światło"):
            if sent:
                packet = {"pubkey_prefix": KEY, "text": text, "sender_timestamp": sent}
                heard.add({"event_type": "CONTACT_MSG_RECV", "payload": packet}, time.time())
            self.direct(text)

        ask(time.time())
        await asyncio.sleep(0)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "who"))
        await self.chat.async_set_bot({"rules": [{**self.chat.bot.settings["rules"][0], "people": [KEY]}]})
        first = time.time()
        ask(first)
        for _ in range(8):
            await asyncio.sleep(0)
        self.assertEqual((lamp["light.salon"], self.out()), ("on", ["Kolega: włączone"]))
        # Ponowione, bo do nadawcy nie doszło potwierdzenie
        lamp["light.salon"] = "off"
        ask(first + 1)
        for _ in range(8):
            await asyncio.sleep(0)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "again"))
        bot = self.chat.bot
        module = sys.modules["mrc.bot"]
        module._PATIENCE, patience = 0.5, module._PATIENCE
        self.addCleanup(setattr, module, "_PATIENCE", patience)
        # Nagranie puszczone po przerwie i polecenie bez znanej godziny
        for row in bot.log:
            row["t"] -= 300
        ask(first)
        await asyncio.sleep(0.7)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "again"))
        ask(first - 7200)
        await asyncio.sleep(0.7)
        self.assertEqual((lamp["light.salon"], self.why()), ("off", "clock"))
        # Godzina przychodzi chwilę po wiadomości, a znana jest tylko z poprzedniego polecenia
        ask(None)
        await asyncio.sleep(0.1)
        packet = {"pubkey_prefix": KEY, "text": "włącz światło", "sender_timestamp": time.time()}
        heard.add({"event_type": "CONTACT_MSG_RECV", "payload": packet}, time.time())
        await asyncio.sleep(0.5)
        self.assertEqual(lamp["light.salon"], "on")
        self.assertIn(["mc:d:" + KEY, first, "włącz światło"], bot.data()["used"])

    async def test_same_key_prefix(self):
        """Ktoś dobrał klucz o tym samym początku: bot odmawia i mówi o tym raz."""
        lamp = await self.control(direct=True, people=[KEY])
        self.chat.station().linked = 0
        contacts, warned = self.node.contacts, []
        self.chat.async_warn = lambda *news: warned.append(news)
        self.node.contacts = {**contacts, KEY + "1" * 52: {"adv_name": "Kolega"}}
        self.assertFalse(self.chat.bot._twin(KEY))
        self.node.contacts = {**contacts, KEY + "2" * 52: {"adv_name": "Kolega"}}
        for ago in (2, 1):
            packet = {"pubkey_prefix": KEY, "text": "włącz światło", "sender_timestamp": time.time() - ago}
            self.chat.station().overheard.add({"event_type": "CONTACT_MSG_RECV", "payload": packet}, time.time())
            self.direct("włącz światło")
            await asyncio.sleep(0)
        self.assertEqual((lamp["light.salon"], self.why(), warned), ("off", "twin", [("twin", "Kolega")]))
        self.node.contacts = contacts

    async def test_notifications_have_a_limit(self):
        """Seria wiadomości to pięć powiadomień i jedno zbiorcze."""
        module = sys.modules["mrc.powiadomienia"]
        later, sent = [], []
        module.async_call_later, old = (
            lambda _hass, wait, run: later.append((wait, run)) or (lambda: None),
            module.async_call_later,
        )
        self.addCleanup(setattr, module, "async_call_later", old)
        notifier = self.chat._notifier

        async def notify(_phone, message, title, data):
            sent.append((message, title, data["tag"]))

        notifier._notify, notifier._phone = notify, lambda _user: "mobile_app_x"
        self.assertEqual([notifier._flood("ala", "mc:d:1", "Kolega") for _ in range(8)], [False] * 5 + [True] * 3)
        self.assertFalse(notifier._flood("ala", "mc:d:2", "Ola"))
        [(wait, run)] = later
        await run(None)
        self.assertEqual((wait, len(sent), sent[0][1:]), (60, 1, ("Kolega", "mesh_radio_chat_mc:d:1")))
        self.assertFalse(notifier._flood("ala", "mc:d:1", "Kolega"))

    def test_made_up_routes_have_a_limit(self):
        module = sys.modules["mrc.siec"]
        network = module.Network()
        for number in range(6000):
            path = f"{number:06x}" + f"{number + 500000:06x}"
            packet = {"route_typename": "FLOOD", "path": path, "path_len": 2, "path_hash_size": 3}
            network.add({"event_type": "RX_LOG_DATA", "payload": packet}, 1000 + number)
        most = module._MOST * 1.1 + 2
        self.assertTrue(
            all(len(rows) <= most for rows in (network.seen, network.direct, network.tails, network._links))
        )
        self.assertIn(f"{5999:06x}", network.seen)

    async def test_try_without_radio(self):
        lamp = await self.control()
        rule = self.chat.bot.public()["settings"]["rules"][0]
        self.assertEqual(await self.chat.bot.async_try(rule), "włączone")
        self.assertEqual((lamp["light.salon"], self.out()), ("on", []))
        with self.assertRaises(meshcore.NetworkError):
            await self.chat.bot.async_try({**rule, "action": {"entity": "lock.dom", "service": "unlock"}})

    async def refused(self, code, *args):
        with self.assertRaises(meshcore.NetworkError) as caught:
            await self.chat.async_send(*args)
        self.assertEqual(caught.exception.code, code)

    async def test_everyone_sees_only_own_conversations(self):
        self.receive("#wlkp", "publicznie")
        self.direct()
        self.receive()
        self.assertEqual(self.convs(ADMIN), {"Public", "Rodzina", "#wlkp", "Kolega"})
        self.assertEqual(self.convs(ALA), {"Rodzina"})
        self.assertEqual(self.convs(OBCY), set())
        for who in (ALA, OBCY):
            text = repr(self.got[who.id]) + repr(self.chat.async_state(who))
            self.assertNotIn("tajne", text)
            self.assertNotIn("publicznie", text)
            self.assertNotIn("settings", self.chat.async_state(who))
            self.assertEqual(self.chat.async_messages(who, f"mc:d:{KEY}", None)["messages"], [])
            self.assertEqual(self.chat.async_search(who, "tajne"), [])
        self.assertEqual(len(self.chat.async_search(ADMIN, "TAJNE")), 1)
        self.assertEqual(self.chat.async_search(ADMIN, "tajne", True), [])
        self.assertEqual(self.chat.async_search(who, "Kolega", True), [])
        self.assertEqual(len(self.chat.async_find(ADMIN, f"mc:d:{KEY}", "TAJNE")), 1)
        self.assertEqual(self.chat.async_find(who, f"mc:d:{KEY}", "tajne"), [])

    async def test_find_in_one_conversation(self):
        for text in ("Zażółć gęślą", "nic", "ZAZOLC jeszcze raz"):
            self.receive("#wlkp", text)
        found = self.chat.async_find(ADMIN, "mc:c:#wlkp", "zażółć")
        messages = self.chat.async_messages(ADMIN, "mc:c:#wlkp", None)["messages"]
        self.assertEqual(found, [messages[0]["i"], messages[2]["i"]])
        self.assertEqual(self.chat.async_find(ADMIN, "mc:c:#wlkp", "z"), [])
        self.assertEqual(self.chat.async_find(ADMIN, "mc:c:#wlkp", "Kolega"), [])  # tylko w treści

    async def test_new_channel_is_hidden_from_users(self):
        self.node.channels["#nowy"] = 3
        self.assertIn("#nowy", self.convs(ADMIN))
        self.assertNotIn("#nowy", self.convs(ALA))

    async def test_taking_away_access_works_at_once(self):
        await self.chat.async_set_settings({"accounts": {}})
        self.assertEqual(self.got["ala"][-1]["convs"], [])
        self.got["ala"].clear()
        self.receive()
        self.assertEqual([e for e in self.got["ala"] if e["type"] != "state" or e["convs"]], [])

    async def test_send_permissions(self):
        await self.refused("not_allowed", ALA, "mc:c:#wlkp", "hej")
        await self.refused("not_allowed", ALA, f"mc:d:{KEY}", "hej")
        await self.refused("not_allowed", OBCY, "mc:c:Rodzina", "hej")
        await self.refused("no_channel", ADMIN, "mc:c:#brak", "hej")
        await self.refused("no_contact", ADMIN, "mc:d:000000000000", "hej")
        await self.refused("empty", ADMIN, "mc:c:Rodzina", " \n ")
        self.assertEqual(self.node.sent, [])

    async def test_signature_region_and_owner(self):
        await self.chat.async_send(ALA, "mc:c:Rodzina", "hej")
        await self.chat.async_send(ADMIN, "mc:c:#wlkp", "cześć")
        self.assertEqual([text for _, text in self.node.sent], ["Ala: hej", "cześć"])
        self.assertEqual([data["scope"] for data, _ in self.node.sent], [None, "#wlkp"])
        msg = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"][0]
        self.assertEqual((msg["u"], msg["n"], msg["g"]), ("ala", "Ala", "Ala:"))

    async def test_too_long_is_never_sent(self):
        limit = 160 - len("WEZEL: ")
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "a" * limit)
        await self.refused("too_long", ADMIN, "mc:c:Rodzina", "a" * (limit + 1))
        await self.refused("too_long", ALA, "mc:c:Rodzina", "a" * limit)
        await self.refused("too_long", ADMIN, "mc:c:Rodzina", "ą" * 80)
        self.assertEqual(len(self.node.sent), 1)

    async def test_failures_keep_history_clean(self):
        for answer, code in (("event", "not_connected"), ("raise", "failed"), ("nic", "failed")):
            self.node.answer = answer
            await self.refused(code, ADMIN, "mc:c:Rodzina", "hej")
        self.assertEqual(self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"], [])
        self.node.answer = "ok"
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "hej")

    async def test_pinned_person(self):
        """Przypięta osoba jest na liście bez wiadomości, tylko na tym koncie i dopóki węzeł ją ma."""
        conv, key = "mc:d:ab12cd34ef56", "ab12cd34ef56"
        ids = lambda who: [item["id"] for item in self.chat.async_state(who)["convs"]]  # noqa: E731
        person = {"adv_name": "Kolega", "type": 1, "added_to_node": True}
        self.node.contact = lambda asked: person if asked == key else None
        await self.chat.async_set_prefs(ADMIN, {"pins": [conv]})
        self.assertEqual(ids(ADMIN).count(conv), 1)
        item = next(item for item in self.chat.async_state(ADMIN)["convs"] if item["id"] == conv)
        self.assertEqual((item["name"], item["last"], item["unread"], item["private"]), ("Kolega", None, 0, True))
        self.assertEqual(self.chat.async_messages(ADMIN, conv, None)["messages"], [])
        # Zwykłe konto nie widzi cudzej rozmowy prywatnej, nawet gdy samo ją wpisze
        await self.chat.async_set_prefs(ALA, {"pins": [conv]})
        self.assertNotIn(conv, ids(ALA))
        person["added_to_node"] = False
        self.assertNotIn(conv, ids(ADMIN))

    async def test_two_people_at_once(self):
        await asyncio.gather(
            self.chat.async_send(ALA, "mc:c:Rodzina", "raz"), self.chat.async_send(ADMIN, "mc:c:Rodzina", "dwa")
        )
        messages = self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"]
        self.assertEqual([(m["u"], m["m"]) for m in messages], [("ala", "Ala: raz"), ("robert", "dwa")])

    async def test_delivery_and_sending_again(self):
        await self.chat.async_send(ALA, "mc:c:Rodzina", "hej")
        update = {"message_type": "channel", "send_id": "s1", "progressive": False}
        self.node.on["delivery_update"]({**update, "rx_log_data": []})
        old = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"][0]
        self.assertEqual(old["x"], {"by": [], "end": True})
        await self.refused("not_allowed", OBCY, "mc:c:Rodzina", "", old["i"])
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "", old["i"])
        messages = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]
        self.assertEqual([(m["m"], m["u"]) for m in messages], [("Ala: hej", "ala")])
        log = {"path": "aa11", "path_len": 1, "path_hash_size": 2, "snr": 4.5}
        self.node.on["delivery_update"]({**update, "send_id": "s2", "rx_log_data": [log]})
        self.assertEqual(self.got["ala"][-1]["x"], {"by": [["Wieża", 4.5, "aa11"]], "end": True})

    async def test_only_own_message_can_be_sent_again(self):
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "hej")
        mine = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"][0]
        await self.refused("not_allowed", ALA, "mc:c:Rodzina", "", mine["i"])

    def private(self):
        return self.chat.async_messages(ADMIN, f"mc:d:{KEY}", None)["messages"]

    def ack(self, code):
        self.node.on["raw_event"]({"event_type": "EventType.ACK", "payload": {"code": code}})

    async def patience(self, seconds, late=0.001):
        """Krótkie czekanie i prawdziwe zadania w tle."""
        module = importlib.import_module("mrc.doreczanie")
        before = module._patience, module._SPREAD, module._LATE
        module._patience, module._SPREAD, module._LATE = lambda *_: seconds, 0, late
        self.addCleanup(
            lambda: [setattr(module, *item) for item in zip(("_patience", "_SPREAD", "_LATE"), before, strict=True)]
        )
        self.hass.async_create_background_task = lambda coro, _name: asyncio.ensure_future(coro)

    async def test_direct_message(self):
        await self.patience(0.03)
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "hej")
        self.assertEqual(self.private()[-1]["x"], {"n": 1, "of": 3})
        self.assertEqual(self.private()[-1]["to"], "Kolega")
        self.ack("kod1")
        self.assertEqual(self.private()[-1]["x"], {"n": 1, "of": 3, "ack": True, "end": True})
        await asyncio.sleep(0.1)
        self.assertEqual(len(self.node.sent), 1)

    async def test_direct_message_is_repeated(self):
        """Dwa razy zapisaną trasą, potem jej skasowanie i wszystkimi drogami."""
        await self.patience(0.03)
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "hej")
        await asyncio.sleep(0.045)
        self.assertEqual(self.private()[-1]["x"], {"n": 2, "of": 3})
        await asyncio.sleep(0.2)
        self.assertEqual(
            [item[0] if item[0] == "reset" else item[0]["attempt"] for item in self.node.sent], [0, 1, "reset", 2]
        )
        self.assertEqual(len({item[0]["stamp"] for item in self.node.sent if item[0] != "reset"}), 1)
        self.assertEqual(self.private()[-1]["x"], {"n": 3, "of": 3, "all": True, "ack": False, "end": True})
        # Spóźnione potwierdzenie pierwszej próby też się liczy
        self.ack("kod1")
        self.assertEqual(self.private()[-1]["x"], {"n": 1, "of": 3, "all": True, "ack": True, "end": True})
        self.assertEqual(len(self.private()), 1)

    async def test_late_answer_does_not_flicker(self):
        """Po ostatniej próbie czat jeszcze chwilę czeka, więc nie miga „brak potwierdzenia”."""
        await self.patience(0.03, 0.2)
        self.node.flood = True
        seen = []
        changed = self.chat.async_changed
        self.chat.async_changed = lambda conv, msg: (seen.append(dict(msg["x"])), changed(conv, msg))
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "daleko")
        await asyncio.sleep(0.12)
        self.ack("kod1")
        await asyncio.sleep(0.01)
        self.assertEqual([item.get("ack") for item in seen], [None, True])
        # Następna wiadomość czeka dłużej, bo wiadomo, ile naprawdę idzie potwierdzenie
        self.assertGreater(self.chat.deliveries._pace[f"mc:d:{KEY}"], 0.1)

    async def test_private_route(self):
        """Trasę wiadomości prywatnej daje pakiet z nasłuchu, ale tylko gdy pasuje dokładnie jeden."""

        def packet(path, snr, route="FLOOD", body="aaab1234", kind=2):
            data = {"payload_type": kind, "pkt_payload": body, "route_typename": route, "path_hash_size": 2}
            payload = {**data, "path": path, "path_len": len(path) // 4, "snr": snr}
            self.node.on["raw_event"]({"event_type": "EventType.RX_LOG_DATA", "payload": payload})

        def message(text, hops, snr):
            data = {"message_type": "direct", "pubkey_prefix": KEY, "message": text}
            self.node.on["message"]({**data, "hop_count": hops, "snr": snr})
            return self.private()[-1]

        packet("aa11bb22", 4)
        packet("cc33bb22", -7)  # ta sama wiadomość inną drogą, słabiej
        packet("dd44bb22", 4, body="aaff1234")  # od kogoś innego
        packet("dd44bb22", 4, body="ffab1234")  # do kogoś innego
        packet("dd44bb22", 4, kind=5)  # z kanału
        first = message("raz", 2, 4)
        self.assertEqual((first["p"], first["r"][0]), (["aa11", "bb22"], "Wieża"))
        self.assertNotIn("p", message("dwa", 3, 4))
        packet("ee55bb22", 4)
        self.assertNotIn("p", message("trzy", 2, 4))
        self.assertNotIn("v", message("cztery", 0, 9))
        packet("", 9, "DIRECT")
        self.assertNotIn("v", message("pięć", 0, 9))
        packet("", 11)
        self.assertEqual(message("sześć", 0, 11)["v"], 1)

    async def test_channel_route_from_packets(self):
        """Gdy integracja MeshCore nie poda trasy, daje ją usłyszany pakiet, także spóźniony."""

        def packet(text, path, snr=4, channel=2, **more):
            data = {"channel_idx": channel, "text": f"Ola: {text}", "path": path, "path_hash_size": 2, **more}
            payload = {"payload_type": 5, "snr": snr, "decrypted": {"decrypted": True, **data}}
            self.node.on["raw_event"]({"event_type": "EventType.RX_LOG_DATA", "payload": payload})

        def last():
            return self.chat.async_messages(ADMIN, "mc:c:#wlkp", None)["messages"][-1]

        def message(text, hops=2, snr=4):
            data = {"message_type": "channel", "channel": "#wlkp", "sender_name": "Ola", "message": text}
            self.node.on["message"]({**data, "hop_count": hops, "snr": snr})
            return last()

        packet("raz", "aa11bb22")
        packet("raz", "aa11bb22cc33")  # to samo dłuższą drogą
        self.assertEqual(message("raz")["p"], ["aa11", "bb22"])
        packet("dwa", "aa11bb22", 4)
        packet("dwa", "dd44bb22", -8)
        self.assertEqual(message("dwa")["p"], ["aa11", "bb22"])
        packet("trzy", "aa11bb22")
        packet("trzy", "dd44bb22")  # dwie tak samo dobre
        self.assertNotIn("p", message("trzy"))
        packet("cztery", "aa11bb22", channel=1)
        self.assertNotIn("p", message("cztery"))
        self.assertNotIn("p", message("wprost", 0))
        seen = []
        self.chat.async_subscribe(ADMIN, seen.append)
        self.assertEqual(message("późno")["off"], 1)
        packet("późno", "aa11bb22")
        self.assertEqual((last()["p"], last()["r"][0]), (["aa11", "bb22"], "Wieża"))
        self.assertNotIn("off", last())
        self.assertEqual((seen[-1]["type"], seen[-1]["p"]), ("update", ["aa11", "bb22"]))
        # Wiadomość z czasów jednego węzła nie ma jego znacznika
        message("bez znacznika")
        del self.chat._messages["mc:c:#wlkp"][-1]["w"]  # noqa: SLF001
        packet("bez znacznika", "aa11bb22")
        self.assertEqual(last()["p"], ["aa11", "bb22"])
        # Pakiet bez odszyfrowanej treści niczego nie psuje
        payload = {"payload_type": 5, "decrypted": {"channel_hash": "aa"}}
        self.node.on["raw_event"]({"event_type": "EventType.RX_LOG_DATA", "payload": payload})

    async def test_who_already_has_our_node(self):
        """Advert jest zbędny tylko przy kimś, kto pisał prywatnie do obecnego węzła."""
        self.node.people = lambda: [{"key": KEY, "name": "Kolega", "added": True}]
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "hej")
        self.assertFalse(self.chat.people()[0]["knows"])
        self.direct("cześć")
        self.assertTrue(self.chat.people()[0]["knows"])
        # Pisał do poprzedniego węzła, z innym kluczem
        for msg in self.chat._messages[f"mc:d:{KEY}"]:
            msg["w"] = "ffffff"
        self.assertFalse(self.chat.people()[0]["knows"])

    async def test_backup_reminder(self):
        """Czat wie, co zmieniło się od kopii zrobionej w aplikacji."""
        people = [
            {"key": KEY, "name": "Kolega", "added": True},
            {"key": "111111111111", "name": "Obcy", "added": False},
        ]
        self.node.people = lambda: people
        copies = importlib.import_module("mrc.kopia").Backups(self.node)
        self.assertEqual((copies.shown()["due"], copies.shown()["remind"]), (True, True))
        copies.done()
        self.assertFalse(copies.shown()["due"])
        # Sama nowa osoba to tylko informacja, a usunięty kanał niczego nie psuje
        people[1]["added"] = True
        del self.node.channels["#wlkp"]
        self.assertEqual((copies.shown()["due"], copies.shown()["people"]), (False, ["Obcy"]))
        self.node.channels["#krakow"] = 5
        self.node.own = {**self.node.own, "tx": 20}
        found = copies.shown()
        self.assertEqual((found["due"], found["channels"], found["changed"]), (True, ["#krakow"], ["tx"]))
        # Zaraz po starcie ustawienia nie są jeszcze znane
        self.node.own = {}
        self.assertEqual(copies.shown()["changed"], [])
        with self.assertRaises(meshcore.NetworkError):
            copies.done()
        copies.remind(False)
        copies.key_done("aa1100000000")
        fresh = type(copies)(self.node)
        fresh.load(json.loads(json.dumps(copies.data())))
        self.assertEqual((fresh.shown()["remind"], fresh.shown()["channels"]), (False, ["#krakow"]))
        self.assertEqual([fresh.key_shown(key)["due"] for key in ("aa1100000000", "bb2200000000")], [False, True])

    async def test_network_map(self):
        """Mapa sieci: słyszane wprost, z tras, milczące, bez położenia i niemożliwie dalekie."""
        now, station = time.time(), self.chat.station()
        self.node.place = (50.06, 19.94)
        names = {"bb22": ("Komin", 50.0, 19.7), "cc33": ("Las", 49.9, 19.4), "dd44": ("Daleko", 54.4, 18.6)}
        self.chat.book.map = {code + "0" * 60: name for code, (name, *_) in names.items()}
        self.chat.book.spots = {code + "0" * 60: [lat, lon] for code, (_, lat, lon) in names.items()}
        self.chat.book._rebuild()

        def packet(path, snr=4, route="FLOOD", size=2, **more):
            payload = {"route_typename": route, "path": path, "path_len": 1, "path_hash_size": size, "snr": snr}
            self.node.on["raw_event"]({"event_type": "EventType.RX_LOG_DATA", "payload": payload | more})

        packet("cc33bb22", 4)
        packet("cc33bb22", 6)
        packet("dd44", 1)  # ponad 400 km wprost
        packet("9999bb22", 5)
        packet("cc33", 9, "DIRECT")
        packet("cc", 9, size=1)
        found = station.network.shown(self.chat, station, now)
        rows = {row["name"]: row for row in found["relays"]}
        self.assertEqual(set(rows), {"Komin", "Las"})
        self.assertEqual((rows["Komin"]["snr"], rows["Las"]["snr"], rows["Las"]["direct"]), (5, None, 0))
        self.assertAlmostEqual(rows["Komin"]["km"], 18.4, 0)
        self.assertCountEqual(found["links"], [["cc3300000000", "bb2200000000"], ["bb2200000000", ""]])
        # Wieża bez położenia, Daleko i nieznany 9999
        self.assertEqual(found["missing"], 3)
        packet("", 7, payload_type=4, adv_type=2, adv_key="cc33" + "0" * 60)
        found = station.network.shown(self.chat, station, now)
        self.assertEqual(next(row for row in found["relays"] if row["name"] == "Las")["snr"], 7)
        # „Słyszany” na liście kontaktów liczy też podane dalej pakiety
        heard = station.network.heard(self.chat.book)
        self.assertEqual(heard["cc33" + "0" * 60], max(station.network.seen[code] for code in ("cc33", "cc330000")))
        self.assertTrue(all(len(key) == 64 for key in heard))
        self.node.contacts["cc33" + "0" * 60] = {"adv_name": "Las", "type": 2, "lastmod": 5}
        row = next(row for row in station.manager.contacts(heard) if row["name"] == "Las")
        self.assertEqual(row["heard"], int(heard["cc33" + "0" * 60]))
        self.assertEqual(next(row for row in station.manager.contacts() if row["name"] == "Las")["heard"], 5)
        del self.node.contacts["cc33" + "0" * 60]
        # Trasy znikają po godzinie, a przekaźniki po tygodniu
        self.assertEqual(station.network.shown(self.chat, station, now + 2 * 3600)["links"], [])
        kept = station.network.data()
        fresh = type(station.network)()
        fresh.load(kept)
        self.assertEqual(set(fresh.seen), {"cc33", "bb22", "dd44", "9999", "cc330000"})
        fresh.trim(now + 8 * 86400)
        self.assertEqual(fresh.data(), {"seen": {}, "direct": {}, "ways": {}, "tails": {}})
        # Pierwsze uruchomienie bierze trasy z historii
        fresh.learn([{"t": now, "p": ["cc33", "bb22"], "d": 3, "w": "aaaaaa"}, {"t": now, "o": True}], "aaaaaa", now)
        self.assertEqual((set(fresh.seen), fresh.direct), ({"cc33", "bb22"}, {"bb22": [now, 3]}))
        # Droga do przekaźnika z dowolnego pakietu. Słyszany wprost nie ma nikogo po drodze
        las, komin = "cc33" + "0" * 60, "bb22" + "0" * 60
        self.assertEqual((fresh.way(las, self.chat.book), fresh.way(komin, self.chat.book)), (["bb22"], []))
        self.assertIsNone(fresh.way("dd44" + "0" * 60, self.chat.book))
        fresh.learn([{"t": now + 9, "p": ["cc33", "dd44", "bb22"], "w": "aaaaaa"}], "aaaaaa", now + 9)
        self.assertEqual(fresh.way(las, self.chat.book), ["bb22"], "kopia dłuższą drogą")
        fresh.learn([{"t": now + 300, "p": ["cc33", "dd44", "bb22"], "w": "aaaaaa"}], "aaaaaa", now + 300)
        self.assertEqual(fresh.way(las, self.chat.book), ["bb22", "dd44"])

    async def test_traffic(self):
        """Ruch w sieci: tłok, nadawcy, powtórki, zegary, odtwarzanie i zapis."""
        now, station = time.time(), self.chat.station()
        self.node.place = (50.06, 19.94)
        self.node.contacts = {"a4" + "1" * 62: {"adv_name": "Kolega"}}
        names = {"bb22": ("Komin", 50.0, 19.7), "cc33": ("Las", 49.6, 19.0)}
        self.chat.book.map = {code + "0" * 60: name for code, (name, *_) in names.items()}
        self.chat.book.spots = {code + "0" * 60: [lat, lon] for code, (_, lat, lon) in names.items()}
        self.chat.book._rebuild()
        traffic = station.traffic

        def packet(number, ident, path="cc33bb22", at=now, **more):
            payload = {
                "payload_type": number,
                "pkt_hash": ident,
                "route_typename": "FLOOD",
                "path": path,
                "path_len": len(path) // 4,
                "path_hash_size": 2,
                "payload_length": 64,
                "snr": 5,
            }
            traffic.add({"event_type": "EventType.RX_LOG_DATA", "payload": payload | more}, at, self.node.own["radio"])

        # Prawdziwa droga: zdarzenie z integracji MeshCore
        self.node.on["raw_event"](
            {"event_type": "EventType.RX_LOG_DATA", "payload": {"payload_type": 3, "pkt_hash": 1}}
        )
        self.assertEqual(len(traffic.live), 1)
        key = "dd44" + "5" * 60
        late = int(now - 7200).to_bytes(4, "little").hex()
        packet(4, 2, "", adv_key=key, adv_name="Wieża Nowa", adv_type=2, pkt_payload=key + late + "00" * 70)
        packet(7, 3, pkt_payload="aa" + key + "0000")
        packet(0, 4, pkt_payload="bba4" + "00" * 20)
        packet(2, 5, pkt_payload="a4ff" + "00" * 20)
        said = {"decrypted": {"decrypted": True, "text": "Ola: tajne: słowo", "channel_idx": 2}, "chan_name": "#wlkp"}
        for _ in range(4):
            packet(5, 6, **said)
        packet(5, 7, "cc", path_hash_size=1, path_len=1, chan_hash="4c", pkt_payload="4c" + "00" * 20)
        packet(9, 8, "bb22")
        found = traffic.shown(self.chat, station, now + 1)
        ranks = found["ranks"]["week"]
        self.assertEqual({row["who"].get("name") for row in ranks["air"]}, {"Komin", "Wieża Nowa"})
        self.assertEqual(ranks["advert"], [{"who": {"name": "Wieża Nowa"}, "v": 1}])
        self.assertEqual(
            [row["who"] for row in ranks["poll"]],
            [{"name": "Wieża Nowa"}, {"maybe": ["Kolega"], "count": 1, "code": "a4"}],
        )
        self.assertEqual(ranks["talk"], [{"who": {"name": "Ola", "signed": True}, "v": 1}])
        self.assertEqual({row["channel"] for row in ranks["channel"]}, {"#:#wlkp", "?:4c"})
        self.assertEqual(
            [(row["from"]["name"], row["to"]["name"], row["v"]) for row in ranks["way"]], [("Las", "Komin", 7)]
        )
        self.assertIsNone(found["busy"])  # po kilku sekundach nasłuchu jeszcze nie wiadomo
        self.assertEqual(found["hours"][-1][2:4], [11, 3])
        self.assertEqual((found["check"]["counts"]["clock"], found["check"]["clock"][0]["name"]), (1, "Wieża Nowa"))
        self.assertAlmostEqual(found["check"]["clock"][0]["off"], -7200, delta=2)
        self.assertEqual(found["check"]["new"][0]["name"], "Wieża Nowa")
        # Treść wiadomości nigdzie nie zostaje
        kept = json.dumps([traffic.data(), list(traffic.live), list(traffic.recent.values())], ensure_ascii=False)
        self.assertNotIn("tajne", kept)
        rows = traffic.latest(self.chat, station, 0)
        self.assertEqual((rows[0]["id"], rows[2]["who"]["name"], rows[2]["again"]), (11, "Ola", True))
        self.assertEqual(len(traffic.latest(self.chat, station, 9)), 2)
        self.assertEqual(len(traffic.latest(self.chat, station, 500)), 11)  # numery sprzed restartu
        private = next(row for row in rows if row["type"] == 2)
        self.assertEqual((private["who"]["count"], private["to"]["maybe"]), (0, ["Kolega"]))
        # Odtwarzanie: tylko przekaźniki ze znanym położeniem
        replay = traffic.replay(self.chat, station, now - 5)
        self.assertEqual({row["name"] for row in replay["relays"]}, {"Komin", "Las"})
        self.assertEqual(replay["packets"][0][1], ["cc3300000000", "bb2200000000"])
        # Po 10 minutach powtórki się podsumowują
        self.chat._sweep(now + 700)
        self.assertEqual(traffic.recent, {})
        found = traffic.shown(self.chat, station, now + 700)["ranks"]["week"]
        self.assertEqual((found["all"], found["again"][0]["v"], found["again"][0]["who"]["name"]), (8, 4, "Ola"))
        fresh = type(traffic)()
        fresh.load(json.loads(json.dumps(traffic.data())))
        self.assertEqual(fresh.data(), traffic.data())
        fresh.trim(now + 40 * 86400)
        self.assertEqual((fresh.hours, fresh.parts, fresh.nodes), ({}, {}, {}))

    async def test_traffic_relay(self):
        """Ruch przez jeden przekaźnik, także po ponownym uruchomieniu."""
        station, now = self.chat.station(), int(time.time())
        paths = (("aa11cc33", 5), ("cc33aa11", 5), ("bb22cc33", 4))
        for ident, (path, number) in enumerate(paths):
            packet = {
                "payload_type": number,
                "pkt_hash": ident,
                "route_typename": "FLOOD",
                "path": path,
                "path_len": 2,
                "path_hash_size": 2,
                "payload_length": 64,
            }
            station.traffic.add({"event_type": "RX_LOG_DATA", "payload": packet}, now, None)
        await self.chat._save_traffic()
        stored = json.loads(json.dumps(saved["mesh_radio_chat.traffic"]))
        station.traffic.load(stored["nodes"][station.tag])
        found = station.traffic.relay(self.chat, station, "aa1100000000", now + 5)
        self.assertEqual((found["count"], found["all"]), (2, 3))
        self.assertEqual(list(found["kinds"]), ["chat"])
        self.assertEqual([row["who"] for row in found["before"]], [{}, {"name": "cc33"}])
        self.assertEqual([row["who"] for row in found["after"]], [{"name": "cc33"}, {}])
        self.assertEqual(station.traffic.relay(self.chat, station, "ff0000000000", now)["count"], 0)

    async def test_traffic_month(self):
        """Kawałki starsze niż tydzień łączą się w dni i zostają przez miesiąc."""
        station, start = self.chat.station(), 1_800_000_000 // 86400 * 86400
        traffic = station.traffic
        for hour in (1, 7, 13):
            packet = {"payload_type": 4, "adv_key": "aa" * 32, "adv_name": "Wieża", "route_typename": "FLOOD"}
            packet |= {"pkt_hash": hour, "path_len": 0}
            traffic.add({"event_type": "RX_LOG_DATA", "payload": packet}, start + hour * 3600, None)
        later = start + 9 * 86400
        traffic.trim(later)
        self.assertEqual((traffic.parts, len(traffic.days)), ({}, 1))
        traffic.load(json.loads(json.dumps(traffic.data())))
        traffic.trim(later)
        ranks = traffic.shown(self.chat, station, later)["ranks"]
        self.assertEqual([ranks[span]["advert"] for span in ("day", "week")], [[], []])
        self.assertEqual([row["v"] for row in ranks["month"]["advert"]], [3])
        traffic.trim(start + 31 * 86400)
        self.assertEqual(traffic.days, {})

    async def test_traffic_adverts(self):
        """Za częste są tylko ogłoszenia na całą sieć, liczone co najmniej przez dobę."""
        station, now = self.chat.station(), int(time.time())
        traffic = station.traffic
        for number in range(30):
            for start, route in (("aa", "FLOOD"), ("bb", "DIRECT")):
                packet = {"payload_type": 4, "adv_key": start * 32, "adv_name": start, "adv_type": 2, "path_len": 0}
                packet |= {"route_typename": route, "pkt_hash": f"{start}{number}"}
                traffic.add({"event_type": "RX_LOG_DATA", "payload": packet}, now - (30 - number) * 3600, None)
        often = traffic.shown(self.chat, station, now)["check"]["often"]
        self.assertEqual([(row["name"], row["every"]) for row in often], [("aa", 3600)])

    async def test_traffic_crowd(self):
        """Tłok zgłasza się dopiero, gdy trwa, i nie częściej niż co 6 godzin."""
        now, traffic = 1_800_000_000, self.chat.station().traffic
        packet = {"payload_type": 3, "payload_length": 200, "route_typename": "DIRECT", "path": ""}

        def flood(start):
            for second in range(0, 1200, 4):
                traffic.add({"event_type": "RX_LOG_DATA", "payload": packet}, start + second, [869.6, 62.5, 8, 8])

        flood(now)
        self.assertGreater(traffic.busy(now + 1200), 25)
        self.assertIsNone(traffic.crowd(now + 1200))
        self.assertGreater(traffic.crowd(now + 1200), 25)
        self.assertIsNone(traffic.crowd(now + 1200))
        self.assertEqual(traffic.busy(now + 3000), 0)
        self.assertIsNone(traffic.crowd(now + 3000))
        flood(now + 7 * 3600)
        traffic.crowd(now + 7 * 3600 + 1200)
        self.assertGreater(traffic.crowd(now + 7 * 3600 + 1200), 25)

    async def test_traffic_two_nodes(self):
        """Ile pakietów słyszały oba węzły."""
        ruch = sys.modules[type(self.chat.station().traffic).__module__]
        one, two, now = ruch.Traffic(), ruch.Traffic(), 1_800_000_000
        for traffic, idents in ((one, (1, 2, 3, 4)), (two, (3, 4, 5))):
            for ident in idents:
                payload = {"payload_type": 3, "pkt_hash": ident, "route_typename": "FLOOD"}
                traffic.add({"event_type": "RX_LOG_DATA", "payload": payload}, now, None)
        one.close(one.finished(now + 700), {"b": two})
        self.assertEqual(next(iter(one.parts.values())) | {"again": 0}, {"again": 0, "both": {"b": 2}, "all": 4})

    async def test_message_received_without_home_assistant(self):
        """Po starcie węzeł oddaje zaległe wiadomości, już bez trasy."""
        station = self.chat.station(None)
        data = {"message_type": "channel", "channel": "#wlkp", "sender_name": "Ola", "message": "a", "hop_count": 3}
        log = {"path": "aa11bb22cc33", "path_len": 3, "path_hash_size": 2, "snr": 4}

        def receive(**more):
            self.node.on["message"]({**data, **more})
            return self.chat.async_messages(ADMIN, "mc:c:#wlkp", None)["messages"][-1]

        self.assertEqual(receive()["off"], 1)
        self.assertNotIn("off", receive(message="b", rx_log_data=[log]))
        self.assertNotIn("off", receive(message="c", hop_count=0))
        station.linked -= 120
        self.assertNotIn("off", receive(message="d"))

    async def test_time_of_stored_message(self):
        """Zaległa wiadomość ma godzinę nadania, o ile zegar nadawcy pasuje do przerwy."""
        now = time.time()
        self.chat.watch.data["alive"] = now - 3600

        def raw(kind, text, sent, **place):
            payload = {"text": text, "sender_timestamp": int(sent), **place}
            self.node.on["raw_event"]({"event_type": f"EventType.{kind}_MSG_RECV", "payload": payload})

        def channel(text):
            data = {"message_type": "channel", "channel": "#wlkp", "sender_name": "Ola", "message": text}
            self.node.on["message"]({**data, "hop_count": 3})
            return self.chat.async_messages(ADMIN, "mc:c:#wlkp", None)["messages"][-1]

        for text, sent, fits in (
            ("w przerwie", now - 1500, True),
            ("na żywo", now - 5, False),
            ("zły zegar", now - 5 * 86400, False),
            ("zegar z przyszłości", now + 900, False),
        ):
            raw("CHANNEL", f"Ola: {text}", sent, channel_idx=2)
            self.assertEqual(channel(text).get("st"), int(sent) if fits else None, text)
        raw("CHANNEL", "Ola: inny kanał", now - 1500, channel_idx=1)
        self.assertNotIn("st", channel("inny kanał"))
        # Prywatna: najpierw wiadomość, potem jej surowa wersja z godziną
        self.direct("hej")
        raw("CONTACT", "hej", now - 1200, pubkey_prefix=KEY)
        self.assertEqual(self.private()[-1]["st"], int(now - 1200))
        self.chat.station(None).linked -= 120
        raw("CHANNEL", "Ola: później", now - 1500, channel_idx=2)
        self.assertNotIn("st", channel("później"))

    async def test_meter(self):
        """Czas pracy liczy się bez czekania i tylko raz, a błędy przechodzą dalej."""
        meter = importlib.import_module("mrc.stan").Meter()

        def busy(seconds):
            end = time.perf_counter() + seconds
            while time.perf_counter() < end:
                pass

        inner = meter.step(busy)

        @meter.task
        async def work(fail=False):
            inner(0.02)
            await asyncio.sleep(0.1)
            if fail:
                raise ValueError("celowo")
            busy(0.02)
            return "gotowe"

        self.assertEqual(await work(), "gotowe")
        self.assertTrue(0.04 <= meter.work < 0.08, meter.work)
        with self.assertRaises(ValueError):
            await work(True)
        waiting = asyncio.ensure_future(work())
        await asyncio.sleep(0.05)
        waiting.cancel()
        with self.assertRaises(asyncio.CancelledError):
            await waiting
        self.assertFalse(meter._inside)
        with self.assertRaises(TimeoutError):
            async with asyncio.timeout(0.05):
                await work()

    async def test_pace(self):
        module = importlib.import_module("mrc.doreczanie")
        answer = {"suggested_timeout": 10000}
        self.assertEqual([module._patience(answer, pace) for pace in (0, 5, 40, 500)], [12, 12, 52, 120])

    async def test_repeating_stops(self):
        await self.patience(0.03)
        self.node.flood = True
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "bez trasy")
        await asyncio.sleep(0.15)
        self.assertEqual([item[0]["attempt"] for item in self.node.sent], [0, 1])
        self.node.sent.clear()
        await self.chat.async_set_settings({"tries": 1})
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "raz")
        await asyncio.sleep(0.1)
        self.assertEqual((len(self.node.sent), self.private()[-1]["x"]["ack"]), (1, False))
        # Usunięta w czacie nie nadaje się dalej
        self.node.sent.clear()
        await self.chat.async_set_settings({"tries": 3})
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "pomyłka")
        await self.chat.async_delete([self.private()[-1]["i"]])
        await asyncio.sleep(0.1)
        self.assertEqual(len(self.node.sent), 1)
        # Błąd w trakcie ponawiania kończy próby
        self.node.sent.clear()
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "awaria")
        self.node.answer = "event"
        await asyncio.sleep(0.1)
        self.assertEqual((len(self.node.sent), self.private()[-1]["x"]["ack"]), (1, False))
        await self.refused("rejected", ADMIN, f"mc:d:{KEY}", "hej")

    async def test_repeated_private_message(self):
        """Nadawca ponawia, gdy nie dostał potwierdzenia: jedna wiadomość z liczbą kopii."""
        told = []
        self.chat._notifier.async_message = lambda *args: told.append(args)
        long = "Ale to za jakiś czas poprawię"
        self.direct(long)
        self.direct("ok")
        self.direct(long)
        self.direct(long)
        self.assertEqual([msg["m"] for msg in self.private()], [long, "ok"])
        self.assertEqual((len(self.private()[0]["c"]), len(told)), (2, 2))
        self.assertEqual(self.got["robert"][-1]["c"], self.private()[0]["c"])
        # Krótka po innej wiadomości to nowa odpowiedź, a zaraz po sobie powtórka
        self.direct("tak")
        self.direct("ok")
        self.direct("ok")
        self.assertEqual([msg["m"] for msg in self.private()], [long, "ok", "tak", "ok"])
        self.chat._messages[f"mc:d:{KEY}"][0]["c"][-1]["t"] -= 1801
        self.direct(long)
        self.assertEqual(len(self.private()), 5)
        await self.chat.async_set_settings({"merge": False})
        self.direct(long)
        self.assertEqual(len(self.private()), 6)
        # Na kanale powtórka może być celowa
        await self.chat.async_set_settings({"merge": True})
        self.receive()
        self.receive()
        self.assertEqual(len(self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]), 2)

    async def test_message_from_another_place(self):
        self.node.on["message_sent"](
            {"message_type": "channel", "channel_idx": 1, "message": "z automatyzacji", "send_id": "x"}
        )
        self.node.on["message"](
            {
                "outgoing": True,
                "message_type": "channel",
                "send_id": "x",
                "rx_log_data": [],
                "progressive": False,
                "collecting": True,
            }
        )
        messages = self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"]
        self.assertEqual(len(messages), 1)
        self.assertNotIn("u", messages[0])

    async def test_unread_and_reading(self):
        await asyncio.sleep(0.01)
        self.receive()
        self.receive(text="drugi")
        unread = lambda who: self.chat.async_state(who)["convs"][0 if who is ALA else 1]["unread"]  # noqa: E731
        self.assertEqual((unread(ALA), unread(ADMIN)), (2, 2))
        await asyncio.sleep(0.12)
        await self.chat.async_read(ALA, "mc:c:Rodzina")
        self.assertEqual((unread(ALA), unread(ADMIN)), (0, 2))
        await self.chat.async_read(ADMIN, None)
        self.assertEqual(unread(ADMIN), 0)

    async def test_reading_step_by_step(self):
        """Przeczytane jest tylko to, do czego ktoś doszedł, i nigdy się nie cofa."""
        await asyncio.sleep(0.01)
        for number in range(80):
            self.receive(text=str(number))
        conv = "mc:c:Rodzina"
        state = lambda: next(c for c in self.chat.async_state(ADMIN)["convs"] if c["id"] == conv)  # noqa: E731
        since = state()["since"]
        page = self.chat.async_messages(ADMIN, conv, None, None, since)
        self.assertEqual((len(page["messages"]), page["more"]), (80, False))
        moment = page["messages"][29]["t"]
        await self.chat.async_read(ADMIN, conv, moment)
        left = sum(msg["t"] > moment for msg in page["messages"])
        self.assertEqual((state()["unread"], state()["since"]), (left, moment))
        await self.chat.async_read(ADMIN, conv, page["messages"][3]["t"])
        self.assertEqual(state()["since"], moment)
        page = self.chat.async_messages(ADMIN, conv, None, None, page["messages"][75]["t"])
        self.assertEqual(len(page["messages"]), 50)
        await self.chat.async_read(ADMIN, conv, time.time() + 900)
        self.assertLessEqual(state()["since"], time.time())
        self.assertEqual(state()["unread"], 0)

    async def test_sender_clock(self):
        """Zły zegar nadawcy widać w szczegółach, dobrego i zaległej wiadomości nie oznaczamy."""
        station = self.chat.station()
        station.linked = time.time() - 600
        for text, off, wanted in (("zły", -3 * 3600, -3 * 3600), ("dobry", -20, None)):
            payload = {"channel_idx": 1, "text": f"Ola: {text}", "sender_timestamp": int(time.time()) + off}
            self.node.on["raw_event"]({"event_type": "CHANNEL_MSG_RECV", "payload": payload})
            self.receive(text=text)
            msg = self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"][-1]
            self.assertEqual(None if "z" not in msg else round(msg["z"] / 60) * 60, wanted)
        # Godzina nadania poznana chwilę po wiadomości
        self.receive(text="później")
        payload = {"channel_idx": 1, "text": "Ola: później", "sender_timestamp": int(time.time()) + 7200}
        self.node.on["raw_event"]({"event_type": "CHANNEL_MSG_RECV", "payload": payload})
        self.assertGreater(self.chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"][-1]["z"], 7000)

    async def test_mine_group(self):
        """Stary zapis grup dostaje „Moje” na początku."""
        await self.chat.async_set_prefs(ADMIN, {"mine": ["mc:c:Rodzina"]})
        self.chat._users[ADMIN.id]["prefs"]["groups"] = ["public", "private", "test"]
        prefs = self.chat.prefs(ADMIN)
        self.assertEqual((prefs["mine"], prefs["groups"]), (["mc:c:Rodzina"], ["mine", "public", "private", "test"]))

    async def test_own_message_heard_first_by_the_other_node(self):
        """Drugi węzeł usłyszał wiadomość, zanim pierwszy potwierdził jej wysłanie."""
        first, second = Node(), Node("bbbbbb", "DRUGI")
        chat = chat_module.Chat(self.hass, [first, second])
        await chat.async_start()
        heard = {"message_type": "channel", "channel": "Rodzina", "message": "próba", "sender_name": "WEZEL"}
        find = lambda: [m["m"] for m in chat.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"]]  # noqa: E731
        real = first._out

        async def early(data, text):
            second.on["message"](heard)
            await real(data, text)

        first._out = early
        await chat.async_send(ADMIN, "mc:c:Rodzina", "próba")
        self.assertEqual(find(), ["próba"])
        # Nadane z automatyzacji: czat dowiaduje się o tym dopiero z potwierdzenia
        second.on["message"]({**heard, "message": "z domu"})
        sent = {"message_type": "channel", "channel_idx": 1, "message": "z domu", "send_id": "x1"}
        first.on["message_sent"](sent)
        self.assertEqual(find(), ["próba", "z domu"])

    async def test_one_relay_in_two_nodes(self):
        """Hasło przy dwóch węzłach: łączy się jeden, a wybór nie zmienia się sam."""
        relay, first, second = "aa1100000000", Node(), Node("bbbbbb", "DRUGI")
        for node, hops in ((first, 3), (second, 0)):
            node.contact = lambda _key, hops=hops: {"out_path_len": hops}
        chat = chat_module.Chat(self.hass, [first, second])
        await chat.async_start()
        one, two = chat.stations.values()
        one.manager.tracked = lambda: {relay: "Wieża", "bb2200000000": "Komin"}
        two.manager.tracked = lambda: {relay: "Wieża"}
        through = lambda: [chat.is_through(item, relay) for item in (one, two)]  # noqa: E731
        one.manager._saved = {relay: {"status": {"t": 1, "v": {"bat": 4000}}}}
        one.manager.sets.rows = {relay: [{"id": "m1", "name": "Maszt"}]}
        first.online = second.online = False
        await chat.async_settle()
        self.assertEqual(chat.settings["relay_node"], {})  # po starcie jeszcze nic nie wiadomo
        first.online = second.online = True
        await chat.async_settle()
        self.assertEqual((through(), chat.settings["relay_node"]), ([False, True], {relay: "bbbbbb"}))
        self.assertEqual(two.manager.status(relay), {"bat": 4000})
        self.assertEqual(two.manager.sets.rows[relay][0]["name"], "Maszt")
        second.online = False
        await chat.async_settle()
        self.assertEqual(through(), [False, True])
        self.assertTrue(chat.is_through(one, "bb2200000000"))
        two.manager._saved[relay]["status"]["v"]["bat"] = 3900
        await chat.async_relay_through(one, relay)
        self.assertEqual((through(), one.manager.status(relay)), ([True, False], {"bat": 3900}))
        with self.assertRaises(meshcore.NetworkError):
            await chat.async_relay_through(two, "bb2200000000")
        two.manager.tracked = dict  # hasło usunięte z wybranego węzła
        self.assertTrue(chat.is_through(one, relay))

    async def test_firmware_is_told_once(self):
        told = []

        async def firmware(version, names):
            told.append((version, names))

        self.chat._notifier.async_firmware = firmware
        item = {"entity": "update.x", "own": "1.19.0", "new": "1.20.0", "fresh": True, "url": ""}
        self.node.versions[""] = item
        self.assertTrue(self.chat.async_state(ADMIN)["firmware"]["node"])
        await self.chat._async_firmware()
        await self.chat._async_firmware()
        self.assertEqual(told, [("1.20.0", ["WEZEL"])])
        self.node.versions[""] = {**item, "fresh": False}
        self.assertFalse(self.chat.async_state(ADMIN)["firmware"]["node"])

    async def test_pages(self):
        for number in range(70):
            self.receive(text=str(number))
        page = self.chat.async_messages(ALA, "mc:c:Rodzina", None)
        self.assertEqual((page["messages"][0]["m"], page["more"]), ("20", True))
        page = self.chat.async_messages(ALA, "mc:c:Rodzina", page["messages"][0]["i"])
        self.assertEqual((len(page["messages"]), page["more"]), (20, False))

    async def test_restart_and_delete(self):
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "hej")
        again = chat_module.Chat(self.hass, [Node()])
        await again.async_start()
        msg = again.async_messages(ALA, "mc:c:Rodzina", None)["messages"][0]
        self.assertEqual(msg["x"], {"end": True, "old": True})
        await again.async_delete([msg["i"]])
        self.assertEqual(again.async_messages(ADMIN, "mc:c:Rodzina", None)["messages"], [])

    async def test_two_nodes(self):
        first, second = Node(), Node("bbbbbb", "DRUGI")
        second.channels = {"Rodzina": 4, "#daleko": 5}
        chat = chat_module.Chat(self.hass, [first, second])
        await chat.async_start()
        find = lambda conv: chat.async_messages(ADMIN, conv, None)["messages"]  # noqa: E731
        heard = {"message_type": "channel", "channel": "Rodzina", "message": "hej", "sender_name": "Ktoś"}
        for node in (first, second):
            node.on["message"](heard)
        self.assertEqual([msg["w"] for msg in find("mc:c:Rodzina")], ["aaaaaa"])
        # Ten sam tekst jeszcze raz to nowa wiadomość, a drugi węzeł znów ją tylko powtarza
        for node in (second, first):
            node.on["message"](heard)
        self.assertEqual([msg["w"] for msg in find("mc:c:Rodzina")], ["aaaaaa", "bbbbbb"])
        # Własnej wiadomości usłyszanej drugim węzłem też nie powtarzamy
        await chat.async_send(ADMIN, "mc:c:Rodzina", "moja")
        second.on["message"]({**heard, "message": "moja", "sender_name": "WEZEL"})
        self.assertEqual([msg["m"] for msg in find("mc:c:Rodzina")], ["hej", "hej", "moja"])

        convs = {conv["name"]: conv for conv in chat.async_state(ADMIN)["convs"]}
        self.assertEqual((convs["Rodzina"]["nodes"], convs["Rodzina"]["via"]), (["aaaaaa", "bbbbbb"], "aaaaaa"))
        self.assertEqual((convs["#daleko"]["via"], convs["#daleko"]["limit"]), ("bbbbbb", 160 - len("DRUGI: ")))
        await chat.async_send(ADMIN, "mc:c:#daleko", "hej")
        await chat.async_send(ADMIN, "mc:c:Rodzina", "przez drugi", None, "bbbbbb")
        await chat.async_set_prefs(ADMIN, {"via": {"mc:c:Rodzina": "bbbbbb"}})
        await chat.async_send(ADMIN, "mc:c:Rodzina", "zapamiętany")
        self.assertEqual([text for _, text in second.sent], ["hej", "przez drugi", "zapamiętany"])
        self.assertEqual(second.sent[1][0]["channel_idx"], 4)
        # Wybrany węzeł bez tego kanału: nadaje ten, który go ma
        await chat.async_send(ADMIN, "mc:c:Public", "hej", None, "bbbbbb")
        self.assertEqual(first.sent[-1][1], "hej")

    async def test_dead_node_does_not_stop_the_other(self):
        """Wysyłka czekająca na jeden węzeł nie może wstrzymać drugiego."""
        first, second = Node(), Node("bbbbbb", "DRUGI")
        chat = chat_module.Chat(self.hass, [first, second])
        await chat.async_start()
        gate, real = asyncio.Event(), first._out

        async def stuck(data, text):
            await gate.wait()
            await real(data, text)

        first._out = stuck
        waiting = asyncio.ensure_future(chat.async_send(ADMIN, "mc:c:Rodzina", "utknęła", None, "aaaaaa"))
        await asyncio.sleep(0)
        queue = sys.modules["mrc.kolejka"]
        with unittest.mock.patch.object(queue, "_STUCK", 0.05):
            async with asyncio.timeout(1):
                await chat.async_send(ADMIN, "mc:c:Rodzina", "idzie", None, "bbbbbb")
        self.assertEqual((first.sent, second.sent[0][1]), ([], "idzie"))
        gate.set()
        await waiting
        self.assertEqual(first.sent[0][1], "utknęła")
        # Węzeł, który przestał odpowiadać: jasny powód i nic nie idzie drugim
        first.silent = True
        with self.assertRaises(meshcore.NetworkError) as caught:
            await chat.async_send(ADMIN, "mc:c:Rodzina", "hej", None, "aaaaaa")
        self.assertEqual((caught.exception.code, len(second.sent)), ("node_silent", 1))

    async def test_account_with_its_own_node(self):
        first, second = Node(), Node("bbbbbb", "DRUGI")
        second.channels = {"Rodzina": 4}
        chat = chat_module.Chat(self.hass, [first, second])
        await chat.async_start()
        account = {"channels": ["Rodzina", "Public"], "node": "bbbbbb"}
        await chat.async_set_settings({"accounts": {"ala": account}})
        convs = {conv["name"]: conv for conv in chat.async_state(ALA)["convs"]}
        self.assertEqual((convs["Rodzina"]["nodes"], convs["Rodzina"]["via"]), (["bbbbbb"], "bbbbbb"))
        self.assertFalse(convs["Public"]["writable"])
        # Ani wybór w przeglądarce, ani awaria nie przełączą na inny węzeł
        second.online = False
        with self.assertRaises(meshcore.NetworkError) as caught:
            await chat.async_send(ALA, "mc:c:Rodzina", "hej", None, "aaaaaa")
        self.assertEqual((caught.exception.code, len(first.sent), len(second.sent)), ("node_down", 0, 0))
        second.online = True
        await chat.async_send(ALA, "mc:c:Rodzina", "hej", None, "aaaaaa")
        self.assertEqual((len(first.sent), len(second.sent)), (0, 1))
        with self.assertRaises(meshcore.NetworkError):
            await chat.async_send(ALA, "mc:c:Public", "hej")
        # Po odłączeniu tego węzła konto pisze przez pozostałe
        await chat.async_set_settings({"accounts": {"ala": {**account, "node": "cccccc"}}})
        await chat.async_send(ALA, "mc:c:Public", "hej")
        self.assertEqual(len(first.sent), 1)

    async def test_two_networks(self):
        """Kanał o tej samej nazwie w drugiej sieci to osobna rozmowa, z osobnym dostępem i własnym węzłem."""
        first, other = Node(), Node("cccccc", "INNY", sieci.MESHTASTIC)
        other.channels = {"Rodzina": 0, "LongFast": 1}
        chat = chat_module.Chat(self.hass, [first, other])
        await chat.async_start()
        await chat.async_set_settings({"accounts": {"ala": {"channels": ["Rodzina", "LongFast"]}}})
        ids = lambda who: {item["id"] for item in chat.async_state(who)["convs"]}  # noqa: E731
        every = {"mc:c:Public", "mc:c:Rodzina", "mc:c:#wlkp", "mt:c:Rodzina", "mt:c:LongFast"}
        self.assertEqual(ids(ADMIN), every)
        # Dostęp nadany w MeshCore nie otwiera niczego w innej sieci
        self.assertEqual(ids(ALA), {"mc:c:Rodzina"})
        state = chat.async_state(ADMIN)
        self.assertEqual([item["net"] for item in state["nodes"]], ["mc", "mt"])
        convs = {item["id"]: item for item in state["convs"]}
        self.assertEqual((convs["mc:c:Rodzina"]["nodes"], convs["mt:c:Rodzina"]["nodes"]), (["aaaaaa"], ["cccccc"]))
        self.assertEqual((convs["mc:c:Rodzina"]["ref"], convs["mt:c:Rodzina"]["ref"]), ("Rodzina", "mt:c:Rodzina"))
        self.assertEqual((convs["mt:c:Rodzina"]["limit"], convs["mt:c:Rodzina"]["public"]), (200, True))
        # Ta sama treść usłyszana w dwóch sieciach to dwie wiadomości
        for node in (first, other):
            node.on["message"](
                {"message_type": "channel", "channel": "Rodzina", "message": "hej", "sender_name": "Ktoś"}
            )
        for conv, tag in (("mc:c:Rodzina", "aaaaaa"), ("mt:c:Rodzina", "cccccc")):
            self.assertEqual([m["w"] for m in chat.async_messages(ADMIN, conv, None)["messages"]], [tag])
        # Wybór węzła z innej sieci nic nie zmienia, a wiadomość nie wychodzi nie tą drogą
        await chat.async_send(ADMIN, "mt:c:Rodzina", "do innej", None, "aaaaaa")
        self.assertEqual(([t for _, t in first.sent], [t for _, t in other.sent]), ([], ["do innej"]))
        for station, conv in (("aaaaaa", "mt:c:Rodzina"), ("cccccc", "mc:c:Rodzina")):
            with self.assertRaises(meshcore.NetworkError) as caught:
                await chat.async_transmit(chat.stations[station], conv, "hej", {})
            self.assertEqual(caught.exception.code, "no_channel")
        # Narzędzia MeshCore: druga sieć ich nie ma i nic się przez to nie psuje
        plain = chat.stations["cccccc"]
        self.assertEqual((plain.manager.relays(), chat.relays(plain)), ([], []))
        with self.assertRaises(meshcore.NetworkError) as caught:
            chat.tools("cccccc")
        self.assertEqual((caught.exception.code, chat.tools().tag), ("not_here", "aaaaaa"))
        await chat._async_tick(None)
        self.assertEqual(list(chat._history_data()["radios"]), ["aaaaaa"])
        self.assertEqual(list(chat._traffic_data()["nodes"]), ["aaaaaa"])
        # Osoba z tym samym kluczem w dwóch sieciach to dwie osoby
        person = {"key": KEY, "name": "Kolega", "added": True, "heard": None}
        first.people = other.people = lambda: [dict(person)]
        self.assertEqual([item["conv"] for item in chat.people()], [f"mc:d:{KEY}", f"mt:d:{KEY}"])
        # Dostęp i kanał alarmowy w drugiej sieci zapisuje pełny numer rozmowy
        change = {"accounts": {"ala": {"channels": ["mt:c:Rodzina"]}}, "alarm": "mt:c:Rodzina"}
        await chat.async_set_settings(change)
        self.assertEqual(ids(ALA), {"mt:c:Rodzina"})
        prefs = {**chat.prefs(ALA), "notify": {**chat.prefs(ALA)["notify"], "alarm": True}}
        msg = {"s": "Ktoś", "m": "hej"}
        reason = [chat_module.logic.notify_reason(prefs, conv, msg, (), "mt:c:Rodzina") for conv in convs]
        self.assertEqual(reason.count("alarm"), 1)
        # Usunięcie kanału w jednej sieci nie rusza drugiej
        other.async_remove_channel = lambda name: asyncio.sleep(0, other.channels.pop(name))
        await chat.async_remove_channel(chat.stations["cccccc"], "Rodzina", True)
        self.assertEqual((chat.settings["accounts"]["ala"]["channels"], chat.settings["alarm"]), ([], ""))
        self.assertTrue({"mc:c:Rodzina"} <= ids(ADMIN) and "mt:c:Rodzina" not in ids(ADMIN))

    async def test_conversation_with_the_only_node(self):
        """Rozmowa między własnymi węzłami znika z listy, gdy drugiego już nie ma. Historia zostaje i wraca z węzłem."""
        keys = {"aaaaaa": "aaaaaa" + "1" * 58, "bbbbbb": "bbbbbb" + "2" * 58, "cccccc": "aaaaaa111111"}
        itself, other = "mc:d:aaaaaa111111", "mc:d:bbbbbb222222"

        async def start(*tags):
            nodes = [Node(tag, tag.upper(), sieci.MESHTASTIC if tag == "cccccc" else sieci.MESHCORE) for tag in tags]
            for node in nodes:
                node.key = keys[node.tag]
            chat = chat_module.Chat(self.hass, nodes)
            await chat.async_start()
            return chat

        chat = await start("aaaaaa", "bbbbbb")
        for conv, tag in ((itself, "bbbbbb"), (other, "aaaaaa")):
            chat._add(conv, {"s": "Robert", "m": "test łącza", "o": True}, tag)
        listed = lambda: {item["id"] for item in chat.async_state(ADMIN)["convs"]} & {itself, other}  # noqa: E731
        found = lambda: {item["conv"] for item in chat.async_search(ADMIN, "test łącza")}  # noqa: E731
        self.assertEqual((listed(), found()), ({itself, other}, {itself, other}))
        await chat.async_stop()
        # Węzeł innej sieci tu nie pomaga, nawet gdy jego numer wygląda tak samo
        for tags in (("aaaaaa",), ("aaaaaa", "cccccc")):
            chat = await start(*tags)
            self.assertEqual((listed(), found()), ({other}, {other}))
            await chat.async_stop()
        chat = await start("aaaaaa", "bbbbbb")
        self.assertEqual((listed(), found()), ({itself, other}, {itself, other}))
        await chat.async_stop()

    async def test_channel_without_a_node(self):
        """Brak kanału musi potrwać, bo po starcie MeshCore podaje je po kolei. Usunąć można tylko osierocony."""
        conv, chat = "mc:c:#stary", self.chat
        self.node.channels["#stary"] = 7
        await chat.async_set_settings({"accounts": {"ala": {"channels": ["#stary"]}}, "small": ["#stary"], "alarm": "#stary"})
        await chat.async_send(ADMIN, conv, "hej")
        listed = lambda who: conv in {item["id"] for item in chat.async_state(who)["convs"]}  # noqa: E731
        await self.assertRaisesCode("not_allowed", chat.async_forget(conv))
        del self.node.channels["#stary"]
        look = lambda: chat.leftovers.look(list(chat._messages))  # noqa: E731
        self.node.online = False
        look()
        self.assertEqual(chat.leftovers.gone, {})  # bez połączenia nic nie wiadomo
        self.node.online = True
        self.assertTrue(look())
        self.assertTrue(listed(ADMIN) and listed(ALA))
        chat.leftovers.gone[conv] -= 600
        self.assertFalse(listed(ADMIN) or listed(ALA))
        self.assertEqual(chat.async_search(ADMIN, "hej"), [])
        row = chat.leftovers.talks(chat._messages)[0]
        self.assertEqual((row["conv"], row["name"], row["why"], row["count"]), (conv, "#stary", "channel", 1))
        self.assertEqual(len(chat.async_messages(ADMIN, conv, None)["messages"]), 1)
        # Kanał wrócił
        self.node.channels["#stary"] = 7
        self.assertTrue(listed(ADMIN))
        look()
        self.assertEqual(chat.leftovers.gone, {})
        # Usunięty w czacie z zachowaniem historii znika z listy od razu
        del self.node.channels["#stary"]
        await chat.async_channel_gone(chat.station(), "#stary", False)
        self.assertFalse(listed(ADMIN))
        self.assertEqual(chat.settings["accounts"]["ala"]["channels"], [])
        await chat.async_forget(conv)
        self.assertEqual((chat.leftovers.talks(chat._messages), chat.leftovers.gone), ([], {}))
        self.assertTrue("#stary" not in chat.settings["small"] and chat.settings["alarm"] == "")

    async def assertRaisesCode(self, code, action):
        with self.assertRaises(chat_module.NetworkError) as caught:
            await action
        self.assertEqual(caught.exception.code, code)

    async def test_leftovers_of_devices(self):
        """Lista usuniętych węzłów i przekaźników. Obecnego nie da się usunąć, a dane usuniętego znikają wszędzie."""
        folder = tempfile.mkdtemp()
        for tag in ("aaaaaa", "bbbbbb"):
            Path(folder, f"mesh_radio_chat.nodes.{tag}").write_text("{}")
        self.hass.config.path = lambda _name: folder
        self.hass.async_add_executor_job = lambda run, *data: asyncio.sleep(0, run(*data))
        chat, here, old = self.chat, "aa1100000000", "dd4400000000"
        kept = {here: {}, old: {"status": {"t": 5, "v": {}}, "settings": {"t": 9, "v": {}}}}
        dropped = []
        manager = chat.station().manager
        manager.tracked = lambda: {here: "Wieża"}
        manager.kept = lambda: kept
        manager.drop = lambda key: dropped.append(key) or bool(kept.pop(key, None))
        manager.async_save = lambda: asyncio.sleep(0)
        await chat.async_set_settings(
            {
                "guard": {here: 6, old: 6},
                "clock_relays": [here, old],
                "mains": ["bbbbbb", old, "aaaaaa"],
                "relay_node": {here: "bbbbbb", old: "aaaaaa"},
                "node_regions": {"bbbbbb": {"default": "pl"}, "aaaaaa": {"default": "pl"}},
                "accounts": {"ala": {"channels": [], "node": "bbbbbb"}},
                "queue": {"nodes": {"mc": ["bbbbbb", "aaaaaa"]}},
            }
        )
        chat.leftovers.names["bbbbbb"] = "DRUGI"
        rows = [(row["kind"], row["id"], row["name"]) for row in (await chat.async_leftovers())["things"]]
        self.assertEqual(rows, [("node", "bbbbbb", "DRUGI"), ("relay", old, old)])
        self.assertEqual((await chat.async_leftovers())["things"][1]["at"], 9)
        for kind, ident in (("node", "aaaaaa"), ("relay", here), ("node", "../x"), ("relay", "bbbbbb")):
            await self.assertRaisesCode("not_allowed", chat.async_drop_thing(kind, ident))
        await chat.async_drop_thing("relay", old)
        self.assertEqual((dropped, list(chat.settings["guard"]), chat.settings["clock_relays"]), ([old], [here], [here]))
        saved["mesh_radio_chat.nodes.bbbbbb"] = {}
        await chat.async_drop_thing("node", "bbbbbb")
        self.assertNotIn("mesh_radio_chat.nodes.bbbbbb", saved)
        settings = chat.settings
        self.assertEqual((settings["relay_node"], settings["mains"], list(settings["node_regions"])), ({}, ["aaaaaa"], ["aaaaaa"]))
        self.assertEqual((settings["accounts"]["ala"].get("node"), settings["queue"]["nodes"]), (None, {"mc": ["aaaaaa"]}))
        Path(folder, "mesh_radio_chat.nodes.bbbbbb").unlink()
        self.assertEqual((await chat.async_leftovers())["things"], [])

    async def test_default_node_is_meshcore(self):
        """Starsze wiadomości nie mają znacznika węzła, więc domyślny musi być z MeshCore, bez względu na kolejność."""
        nodes = [Node("cccccc", "INNY", sieci.MESHTASTIC), Node()]
        self.assertEqual(chat_module.Chat(self.hass, nodes).station().tag, "aaaaaa")
        # Sama nowa sieć też wystarczy do uruchomienia
        alone = chat_module.Chat(self.hass, nodes[:1])
        await alone.async_start()
        self.assertEqual({item["id"][:2] for item in alone.async_state(ADMIN)["convs"]}, {"mt"})
        await alone._async_tick(None)
        await alone.async_stop()

    async def test_every_message_goes_through_the_gate(self):
        """Kanał, prywatna, bot i ponowienie mają zapisane, skąd są, bo od tego zależy miejsce w kolejce."""
        gate, seen = self.chat.station().gate, []
        turn = gate.turn
        gate.turn = lambda kind, until=None, spot=None: (seen.append(kind), turn(kind, until, spot))[1]
        await self.chat.async_send(ADMIN, "mc:c:Rodzina", "hej")
        await self.chat.async_send(ADMIN, f"mc:d:{KEY}", "hej")
        await self.chat.async_transmit(self.chat.station(), "mc:c:Rodzina", "bot", {"n": "Bot", "b": True})
        self.assertEqual(seen[:3], ["channel", "direct", "bot"])
        self.assertEqual(gate.now, [])
        with self.assertRaises(ValueError):
            async with turn("obcy"):
                pass

    async def test_no_control_from_a_new_network(self):
        """Nowa sieć nie steruje domem, nawet gdy reguła słucha prywatnie osoby z tym samym kluczem."""
        lamp = await self.control(direct=True, people=[KEY])
        station = chat_module.Station(self.hass, Node("cccccc", "INNY", sieci.MESHTASTIC))
        station.linked = 0
        msg, before = {"s": "Kolega", "m": "włącz światło", "k": KEY}, len(self.chat.bot.log)
        self.assertTrue(self.chat.bot.controls(f"mc:d:{KEY}", msg))
        self.assertFalse(self.chat.bot.controls(f"mt:d:{KEY}", msg))
        self.chat.bot.async_message(station, f"mt:d:{KEY}", msg, True, time.time())
        for _ in range(8):
            await asyncio.sleep(0)
        self.assertEqual((lamp["light.salon"], len(self.chat.bot.log)), ("off", before))

    async def test_old_history_goes_to_the_first_node(self):
        hour = str(int(time.time() // 3600))
        saved["mesh_radio_chat.history"] = {"messages": {}, "radio": {"aa11": {hour: [2.0, 1]}}}
        chat = chat_module.Chat(self.hass, [Node(), Node("bbbbbb", "DRUGI")])
        await chat.async_start()
        self.assertEqual([len(item.radio.data) for item in chat.stations.values()], [1, 0])

    async def test_import_twice(self):
        now = datetime.now().astimezone().isoformat(timespec="seconds")
        items = [
            {"t": now, "k": "channel", "n": "Rodzina", "s": "Ktoś", "m": "stara", "h": 1},
            {"t": now, "k": "direct", "p": KEY, "s": "Kolega", "m": "prywatna"},
            {"t": now, "k": "channel", "n": "Rodzina", "o": True, "m": "Ala: moja"},
        ]
        await self.chat.async_set_settings({"accounts": {"ala": {"channels": ["Rodzina"], "signature": "Ala:"}}})
        self.hass.states.get.return_value = types.SimpleNamespace(attributes={"wiadomosci": items})
        self.assertEqual(await self.chat.async_import(["sensor.x"]), 3)
        self.assertEqual(await self.chat.async_import(["sensor.x"]), 0)
        messages = self.chat.async_messages(ALA, "mc:c:Rodzina", None)["messages"]
        self.assertEqual([m.get("u") for m in messages], [None, "ala"])


if __name__ == "__main__":
    unittest.main()
