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
        self.assertEqual(clean["chats"], ["mc:c:#test"])
        self.assertEqual((clean["limits"]["gap"], clean["limits"]["delay"], clean["limits"]["day"]), (0, 5, 300))
        self.assertEqual(clean["words"], ["test", "ping"])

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

    def test_refused_rows_do_not_push_out_answers(self):
        log = [{"t": 1}] + [{"t": i + 2, "x": "gap"} for i in range(500)]
        self.assertEqual(R.trim_log(log)[0], {"t": 1})
        self.assertEqual(len(R.trim_log(log)), 101)


if __name__ == "__main__":
    unittest.main()
