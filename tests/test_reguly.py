"""Reguły bota: dopasowanie, limity, składanie odpowiedzi i zakazy."""

import importlib
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
sys.modules.setdefault("mrc", types.ModuleType("mrc")).__path__ = [str(ROOT)]
R = importlib.import_module("mrc.reguly")

ANSWER = "🤖 @[{nadawca}] ACK {godzina}, {hopy} {trasa}, {snr}"
FACTS = {"sender": "Ola", "time": "12:01", "hops": 3, "snr": 5.5, "route": ["Wieża 📡", "Las", "Komin"]}


def rule(**change):
    return R.clean_rule({"id": "a", "chats": ["mc:c:#test"], "words": ["Test", "ping"], "answer": ANSWER, **change})


class RulesTest(unittest.TestCase):
    def test_matching(self):
        for text in ("test", "TEST!", " ping ", "@[WEZEL] test?"):
            self.assertTrue(R.matches(rule(), text, ("WEZEL",)), text)
        for text in ("to jest test", "testy", "@[Inny] test"):
            self.assertFalse(R.matches(rule(), text, ("WEZEL",)), text)
        self.assertTrue(R.matches(rule(match="contains"), "to jest test, halo"))
        self.assertFalse(R.matches(rule(match="contains"), "protest"))
        self.assertTrue(R.matches(rule(match="start"), "test z Krakowa"))
        self.assertFalse(R.matches(rule(match="start"), "mój test"))

    def test_other_bots(self):
        self.assertTrue(R.skipped(["bot"], "MiejskiBOT", "test"))
        self.assertTrue(R.skipped([], "Ola", "🤖 test"))
        self.assertFalse(R.skipped(["bot"], "Ola", "test"))

    def test_cleaning(self):
        clean = rule(
            chats=["mc:c:Public", "mc:c:public", "mc:c:#test", "mc:d:abc"], limits={"gap": -5, "delay": 1, "day": 9999}
        )
        self.assertEqual(clean["chats"], ["mc:c:Public", "mc:c:public", "mc:c:#test"])
        self.assertEqual((clean["limits"]["gap"], clean["limits"]["delay"], clean["limits"]["day"]), (0, 5, 300))
        self.assertEqual(clean["words"], ["test", "ping"])

    def test_public_needs_consent(self):
        """Public tylko po zgodzie, rzadziej i nigdy ze sterowaniem."""
        self.assertEqual(R.problem(rule(chats=["mc:c:Public"]), lambda _: None), "public_ack")
        agreed = rule(chats=["mc:c:Public", "mc:c:#test"], open=True, limits={"gap": 0, "person": 0})
        self.assertIsNone(R.problem(agreed, lambda _: None))
        self.assertFalse(rule(chats=["mc:c:#test"], open=True)["open"])
        self.assertEqual(R.problem({**agreed, "answer": "{encja:person.ola}"}, lambda _: None), "secret")
        for conv, result in (("mc:c:Public", "gap"), ("mc:c:#test", None)):
            log = [{"r": agreed["id"], "c": conv, "s": "Ola", "t": 1000}]
            self.assertEqual(R.allowed_now(agreed, log, conv, "Ala", 1200, 0), result)
            self.assertIsNone(R.allowed_now(agreed, log, conv, "Ala", 1301, 0))
        steer = rule(chats=["mc:c:Public"], open=True, action={"entity": "light.a", "service": "turn_on"})
        self.assertEqual(R.action_problem(steer, "full", {"light"}), "control_public")

    def test_problems(self):
        classes = {"binary_sensor.drzwi": "door", "sensor.t": "temperature"}.get
        self.assertIsNone(R.problem(rule(), classes))
        self.assertEqual(R.problem(rule(words=[]), classes), "no_words")
        self.assertEqual(R.problem(rule(answer=" "), classes), "no_answer")
        self.assertEqual(R.problem(rule(chats=[]), classes), "no_chats")
        self.assertEqual(R.problem(rule(answer="{pogoda}"), classes), "bad_insert")
        self.assertIsNone(R.problem(rule(answer="{encja:sensor.t:1}"), classes))
        for secret in ("person.ola", "lock.dom", "alarm_control_panel.dom", "binary_sensor.drzwi", "device_tracker.x"):
            answer = f"{{encja:{secret}}}"
            self.assertEqual(R.problem(rule(answer=answer), classes), "secret", secret)
            # Prywatnie może napisać każdy, nie tylko domownik
            self.assertEqual(R.problem(rule(answer=answer, chats=[], direct=True), classes), "secret")
            self.assertEqual(R.problem(rule(answer=answer, chats=["mc:c:Rodzina", "mc:c:#test"]), classes), "secret")
            self.assertIsNone(R.problem(rule(answer=answer, chats=["mc:c:Rodzina"]), classes))

    def test_control_rules(self):
        def why(mode="careful", inside=(), **change):
            base = {"chats": ["mc:c:Rodzina"], "action": {"entity": "light.salon", "service": "turn_on"}}
            one = rule(**{**base, **change})
            return R.action_problem(one, mode, {one["action"]["entity"].partition(".")[0], *inside})

        def act(entity, service="turn_on"):
            return {"action": {"entity": entity, "service": service}}

        self.assertIsNone(why())
        for mode in ("", "reply"):
            self.assertEqual(why(mode), "control_mode")
        for mode in ("careful", "full"):
            self.assertEqual(why(mode, chats=["mc:c:Rodzina", "mc:c:#test"]), "control_public")
            self.assertEqual(why(mode, direct=True), "control_who")
            self.assertIsNone(why(mode, direct=True, people=["abcdefabcdef"]))
            for entity, service in (("light.salon", "toggle"), ("recorder.x", "purge"), ("", "")):
                self.assertEqual(why(mode, **act(entity, service)), "action", entity)
        gate, lock = act("cover.brama", "open_cover"), act("lock.dom", "unlock")
        # Ostrożnie: brama z kodem na kanale, zamków nie ma, także schowanych w skrypcie
        self.assertEqual(why(**gate), "control_code")
        self.assertIsNone(why(**gate, code="1234"))
        self.assertEqual(why(**gate, code="1234", direct=True, people=["abcdefabcdef"]), "control_code")
        self.assertEqual(why(**lock, code="1234"), "control_locked")
        self.assertEqual(why(**act("script.x"), inside=("lock",)), "control_locked")
        self.assertEqual(why(**act("script.x"), inside=("cover",)), "control_code")
        # Bez ograniczeń: wystarczy zgoda, ale tylko na tę jedną czynność
        self.assertEqual(why("full", **lock), "control_ack")
        self.assertIsNone(why("full", **lock, ack="unlock lock.dom"))
        self.assertEqual(why("full", **act("lock.dom", "open"), ack="unlock lock.dom"), "control_ack")
        self.assertEqual(why("full", **act("script.x"), inside=("alarm_control_panel",)), "control_ack")
        self.assertIsNone(why("full", **gate, ack="open_cover cover.brama", direct=True, people=["abcdefabcdef"]))
        self.assertEqual(R.problem(rule(**act("light.x"), chats=["mc:c:Rodzina"], code="•"), None), "code_again")
        # Polecenie zawsze jest całą wiadomością, a kod bez sterowania nie ma sensu
        self.assertEqual(rule(**act("light.x"), match="contains")["match"], "whole")
        self.assertEqual((rule(code="1234")["code"], rule(**act("light.x"), code="12")["code"]), ("", ""))

    def test_check(self):
        def one(check):
            return rule(chats=["mc:c:Rodzina"], action={"entity": "button.x", "service": "press"}, check=check)

        good = {"entity": "binary_sensor.x", "state": " on ", "wait": 500}
        self.assertEqual(one(good)["check"], {"entity": "binary_sensor.x", "state": "on", "wait": 120, "skip": True})
        self.assertIsNone(R.problem(one(good), None))
        self.assertEqual(R.problem(one({"entity": "binary_sensor.x"}), None), "check")
        self.assertEqual(R.problem(one({}), None), "check")
        self.assertIsNone(rule(check=good)["check"])

    def test_levels(self):
        self.assertEqual([R.level({name}) for name in ("light", "switch", "lock")], ["", "notice", "risk"])
        self.assertEqual(R.level({"script", "light", "cover"}), "risk")
        self.assertEqual(R.level({"script"}, clear=False), "notice")

    def test_code(self):
        one = rule(chats=["mc:c:Rodzina"], action={"entity": "light.x", "service": "turn_on"}, code="1234")
        for text, result in (
            ("Test 1234", "ok"),
            ("test 1234.", "ok"),
            ("test", "code"),
            ("test 9999", "code"),
            ("hej 1234", None),
            ("1234", None),
        ):
            self.assertEqual(R.matches_code(one, text), result, text)

    def test_repeated_and_old_commands(self):
        one = rule(chats=["mc:c:Rodzina"], action={"entity": "light.x", "service": "turn_on"})
        mark = ["mc:c:Rodzina", 1000, "test"]
        self.assertIsNone(R.command_problem(one, [], [], mark, 1010))
        self.assertEqual(R.command_problem(one, [], [mark], mark, 1010), "again")
        self.assertEqual(R.command_problem(one, [], [], mark, 2000), "clock")
        self.assertEqual(R.command_problem(one, [], [], ["k", None, "test"], 1010), "old")
        wrong = [{"t": 900 + i, "r": "a", "x": "code"} for i in range(5)]
        self.assertEqual(R.command_problem(one, wrong, [], mark, 1010), "locked")
        self.assertIsNone(R.command_problem(one, wrong, [], ["k", 9000, "test"], 9000))
        soft = rule(limits={"tries": 99}) | {"id": one["id"]}
        self.assertEqual(soft["limits"]["tries"], 10)
        self.assertIsNone(R.command_problem(soft, wrong, [], mark, 1010))

    def test_answer(self):
        text = R.compose(ANSWER, FACTS, True, 130)
        self.assertEqual(text, "🤖 @[Ola] ACK 12:01, 3 hopy przez Wieża … Komin, SNR 5,5 dB")
        near = R.compose(ANSWER, {**FACTS, "hops": 0, "route": [], "snr": None}, True, 130)
        self.assertEqual(near, "🤖 @[Ola] ACK 12:01, bezpośrednio")
        self.assertEqual(R.compose("{sender} {hops} {route}", FACTS, False, 130), "Ola 3 hops via Wieża … Komin")

    def test_answer_gets_shorter(self):
        sizes = [R.compose(ANSWER, FACTS, True, limit) for limit in (60, 50, 40)]
        self.assertEqual(sizes[0], "🤖 @[Ola] ACK 12:01, 3 hopy przez Komin, SNR 5,5 dB")
        self.assertEqual(sizes[1], "🤖 @[Ola] ACK 12:01, 3 hopy, SNR 5,5 dB")
        self.assertEqual(sizes[2], "🤖 @[Ola] ACK 12:01, 3 hopy")
        self.assertIsNone(R.compose("a" * 100, FACTS, True, 60))

    def test_sender_cannot_use_inserts(self):
        text = R.compose("{nadawca}", {**FACTS, "sender": "{encja:lock.dom}"}, True, 130)
        self.assertEqual(text, "{encja:lock.dom}")

    def test_distance(self):
        """Trasa po przekaźnikach, luki, prosta i zaokrąglanie."""
        D = importlib.import_module("mrc.odleglosc")
        a, b, c, me = (50.0, 20.0), (50.0, 20.5), (50.0, 21.0), (50.0, 21.5)
        codes = ["aa11", "bb22", "cc33"]

        def say(mode, sender, codes, places, me):
            return D.text(D.measure(mode, sender, codes, places, me), True)

        self.assertEqual(say("auto", None, codes, [a, b, c], me), "ok. 107 km trasą")
        self.assertEqual(say("auto", None, codes, [a, None, c], me), "co najmniej 107 km trasą")
        self.assertEqual(say("auto", None, codes, [a, b, c], None), "co najmniej 71 km trasą")
        self.assertEqual(say("line", None, codes, [a, (49.0, 20.5), c], me), "ok. 107 km w linii prostej")
        self.assertEqual(say("auto", a, codes, [None] * 3, me), "ok. 107 km w linii prostej")
        self.assertEqual(say("route", a, codes, [None] * 3, me), "")
        self.assertEqual(say("auto", None, codes, [None] * 3, me), "")
        self.assertEqual(say("route", a, [], [], me), "ok. 107 km w linii prostej")
        self.assertEqual(say("auto", me, [], [], me), "poniżej 1 km w linii prostej")
        self.assertEqual(say("auto", None, [], [], me), "")
        # Własne położenie jest ukryte: bez prostej, a z jednym przekaźnikiem nie ma czego liczyć
        self.assertEqual(say("line", a, codes, [a, b, c], None), "")
        self.assertEqual(say("auto", None, ["aa11"], [a], None), "")
        # Krótki skrót wskazał przekaźnik na drugim końcu kraju
        self.assertEqual(say("auto", None, ["aa", "bb", "cc"], [a, (54.0, 18.0), c], me), "co najmniej 107 km trasą")
        self.assertIsNone(D.place({"adv_lat": 0, "adv_lon": 0}))
        self.assertIsNone(D.place(None))
        self.assertEqual(D.text(("route", 12.4), False), "about 12 km along the route")

    def test_distance_in_answer(self):
        answer = "{nadawca} {hopy}, {odleglosc}, {snr}"
        far = {**FACTS, "distance": ("route", 86.2)}
        self.assertEqual(R.compose(answer, far, True, 130), "Ola 3 hopy, ok. 86 km trasą, SNR 5,5 dB")
        self.assertEqual(R.compose(answer, far, True, 35), "Ola 3 hopy, ok. 86 km trasą")
        self.assertEqual(R.compose(answer, far, True, 20), "Ola 3 hopy")
        self.assertEqual(R.compose(answer, FACTS, True, 130), "Ola 3 hopy, SNR 5,5 dB")
        self.assertIsNone(R.problem(rule(answer=answer), lambda _: None))
        self.assertEqual([rule(dist=x)["dist"] for x in ("line", "x", None)], ["line", "auto", "auto"])

    def test_limits(self):
        one = rule(limits={"gap": 60, "person": 2, "day": 3})
        row = {"r": "a", "c": "k", "s": "Ola"}

        def check(times, sender="Ola", conv="k"):
            return R.allowed_now(one, [{**row, "t": t} for t in times], conv, sender, 1000, 500)

        self.assertIsNone(check([]))
        self.assertEqual(check([950]), "gap")
        self.assertIsNone(check([950], conv="inny"))
        self.assertEqual(check([900]), "person")
        self.assertIsNone(check([900], "Jan"))
        self.assertEqual(check([510, 520, 530]), "day")
        self.assertIsNone(check([400, 520, 530]))

    def test_no_pause_means_no_pause(self):
        """Czas w dzienniku jest zaokrąglony, więc bywa minimalnie z przyszłości."""
        one = rule(limits={"gap": 0, "person": 0})
        self.assertIsNone(R.allowed_now(one, [{"r": "a", "c": "k", "s": "Ola", "t": 1000.04}], "k", "Ola", 1000, 500))

    def test_log_is_short_but_limits_still_count(self):
        now = 1_000_000
        log = [{"t": now - 90 * 3600, "s": "dawno"}, {"t": now - 700, "s": "Ola", "r": "a", "c": "k", "m": "tak"}]
        log += [{"t": now - 600, "x": "code"}, {"t": now - 599, "x": "hops"}]
        log += [{"t": now - 500 + i, "x": "gap"} for i in range(60)]
        left = R.trim_log(log, 50, now)
        self.assertEqual(sum(not row.get("z") for row in left), 50)
        # Ukryte: odpowiedź bez treści i zły kod, bo z nich liczą się limity
        self.assertEqual([(row.get("x"), "m" in row) for row in left if row.get("z")], [(None, False), ("code", False)])
        one = rule(limits={"gap": 0, "person": 60})
        self.assertEqual(R.allowed_now(one | {"id": "a"}, [r for r in left if "r" in r], "k", "Ola", now, 0), "person")
        self.assertEqual(R.trim_log(left, 0, now + 27 * 3600), [])

    def test_shared_limits(self):
        """Nowy klucz to nowa rozmowa, ale nie nowy limit. Zły kod liczy się każdej regule o tej frazie."""
        one = rule(limits={"gap": 60, "person": 0}) | {"id": "a", "people": []}
        log = [{"r": "a", "c": "mc:d:111", "s": "Ola", "t": 990}]
        self.assertEqual(R.allowed_now(one, log, "mc:d:222", "Ela", 1000, 0), "gap")
        self.assertIsNone(R.allowed_now(one, log, "mc:c:Dom", "Ela", 1000, 0))
        self.assertIsNone(R.allowed_now(one | {"people": ["111", "222"]}, log, "mc:d:222", "Ela", 1000, 0))
        wrong = [{"r": "b", "rs": ["b", "a"], "x": "code", "t": 990}] * 5
        self.assertEqual(R.command_problem(one, wrong, [], ["k", 1000, "x"], 1000), "locked")

    def test_outcome(self):
        rows = [{"m": "a"}, {"x": "hops"}, {"x": "node_down"}, {"m": "a", "a": "failed"}, {"m": "a", "a": "confirmed"}]
        self.assertEqual([R.outcome(row) for row in rows], ["done", "skipped", "error", "error", "done"])
        self.assertEqual([R.clean_bot({}, {"keep": value})["keep"] for value in (500, 7, None)], [500, 200, 200])


if __name__ == "__main__":
    unittest.main()
