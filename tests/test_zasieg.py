"""Rekordy zasięgu: pięć miejsc w okresie, jeden nadawca raz."""

from datetime import datetime
import importlib
from pathlib import Path
import sys
import time
import types
import unittest

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
util = types.ModuleType("homeassistant.util")
util.dt = types.SimpleNamespace(utc_from_timestamp=datetime.fromtimestamp, as_local=lambda value: value)
sys.modules.update({"homeassistant": types.ModuleType("homeassistant"), "homeassistant.util": util})
sys.modules["mrc"] = types.ModuleType("mrc")
sys.modules["mrc"].__path__ = [str(ROOT)]
zasieg = importlib.import_module("mrc.zasieg")
NOW = time.time()


class RecordTest(unittest.TestCase):
    def setUp(self):
        chat = types.SimpleNamespace(
            settings={"records": True, "records_skip": ["#test"]},
            name_of=lambda conv: conv,
            stations={"dom": None, "las": None},
            station=lambda: types.SimpleNamespace(tag="dom"),
        )
        self.ranges = zasieg.Ranges(chat)
        self.ranges.measure = lambda msg: ("route", msg["km"])
        self.ranges.route = lambda row: "trasa"

    def add(self, sender, km, conv="#wlkp", moment=NOW, **more):
        return self.ranges.add(conv, {"s": sender, "km": km, "t": moment, "p": ["aa11"], **more})

    def shown(self, period="best", tag="dom"):
        return [(row["s"], row["km"]) for row in self.ranges.listed(tag).get(period, [])]

    def test_five_places_one_per_sender(self):
        for number in range(7):
            self.add(f"Stacja {number}", 10.0 * number + 10)
        self.add("Stacja 6", 65.0)  # gorszy wynik niczego nie zmienia
        self.add("Stacja 3", 90.0)  # lepszy przesuwa na górę, a nie dokłada drugiego miejsca
        want = [("Stacja 3", 90.0), ("Stacja 6", 70.0), ("Stacja 5", 60.0), ("Stacja 4", 50.0), ("Stacja 2", 30.0)]
        for period in zasieg.PERIODS:
            self.assertEqual(self.shown(period), want)

    def test_notice_only_for_the_first_place(self):
        self.assertIsNone(self.add("Ala", 50.0))
        self.assertIsNone(self.add("Ola", 40.0))
        self.assertEqual(self.add("Ola", 60.0)["km"], 60.0)
        self.assertIsNone(self.add("Ela", 60.0))
        self.assertIsNone(self.add("Ela", 99.0, conv="#test"))

    def test_same_name_but_other_key(self):
        self.add("Ala", 50.0, k="a" * 12)
        self.add("Ala", 40.0, k="b" * 12)
        self.assertEqual(len(self.shown()), 2)

    def test_yesterday(self):
        self.add("Ala", 50.0, moment=NOW - 40 * 86400)
        self.assertEqual((self.shown("day"), self.shown("month"), len(self.shown())), ([], [], 1))
        self.add("Ola", 10.0)
        self.assertEqual((self.shown("day"), self.shown()), ([("Ola", 10.0)], [("Ala", 50.0), ("Ola", 10.0)]))

    def test_old_file(self):
        """Do 0.17 był jeden rekord. Zostaje, a reszta miejsc wraca z historii."""
        old = {"s": "Ala", "km": 50.0, "t": NOW, "p": ["aa11"], "c": "#wlkp", "for": ""}
        self.assertTrue(self.ranges.load({"best": old, "since": 5}))
        self.assertEqual(old["for"], "")
        history = {
            "#wlkp": [{"s": name, "km": km, "t": NOW, "p": ["aa11"]} for name, km in (("Ala", 50.0), ("Ola", 20.0))]
        }
        for _ in range(2):
            self.ranges.recount(history)
        self.assertEqual(self.shown(), [("Ala", 50.0), ("Ola", 20.0)])
        self.assertNotIn("for", self.ranges.records["dom"]["best"]["rows"][0])
        self.assertFalse(self.ranges.load(self.ranges.saved()))
        self.assertEqual(len(self.shown()), 2)
        self.ranges.clear("dom")
        self.assertFalse(self.ranges.load(self.ranges.saved()))
        self.assertEqual(self.shown(), [])
        self.assertTrue(self.ranges.load(None))

    def test_each_node_has_its_own(self):
        self.add("Ala", 50.0, w="dom")
        self.assertIsNone(self.add("Ala", 90.0, w="las"))  # pierwszy wpis węzła to jeszcze nie pobity rekord
        self.assertEqual((self.shown(), self.shown(tag="las")), ([("Ala", 50.0)], [("Ala", 90.0)]))
        self.assertEqual(self.add("Ola", 60.0, w="dom")["w"], "dom")
        self.ranges.clear("las")
        self.assertIsNone(self.add("Ela", 95.0, w="las", moment=NOW - 60))
        self.assertEqual((len(self.shown()), self.shown(tag="las")), (2, []))

    def test_shared_records_are_split(self):
        """Do 0.24 rekordy były wspólne. Każdy trafia do węzła, który go usłyszał."""
        rows = [
            {"s": s, "km": km, "t": NOW, "p": ["aa11"], "c": "#wlkp", **w}
            for s, km, w in (("Ala", 90.0, {"w": "las"}), ("Ola", 50.0, {}))
        ]
        self.assertTrue(self.ranges.load({"best": {"for": "", "rows": rows}, "since": NOW - 10}))
        self.assertEqual((self.shown(), self.shown(tag="las")), ([("Ola", 50.0)], [("Ala", 90.0)]))
        self.assertIsNone(self.add("Ela", 99.0, w="las", moment=NOW - 20))  # sprzed czyszczenia
        self.assertEqual(len(self.shown(tag="las")), 1)


class WhereTest(unittest.TestCase):
    """Gdzie jest nadawca: advert, pierwszy przekaźnik albo nic."""

    def where(self, codes, places, count=1, sender=None):
        book = types.SimpleNamespace(who=lambda code: {"count": count}, name_of=lambda code: "Las")
        ranges = zasieg.Ranges(types.SimpleNamespace(book=book))
        ranges._sender = lambda msg: sender
        found = ranges._where({"s": "Ola"}, codes, places, (52.0, 17.0))
        return found and (found["kind"], found["name"])

    def test_where(self):
        spot = (52.1, 17.1)
        self.assertEqual(self.where(["aa11"], [spot], sender=spot), ("exact", "Ola"))
        self.assertEqual(self.where(["aa11", "bb22"], [spot, None]), ("near", "Las"))
        self.assertIsNone(self.where(["aa"], [spot], count=2), "kod pasuje do kilku")
        self.assertIsNone(self.where(["aa11", "bb22"], [None, spot]), "drugi przekaźnik nadawcy nie słyszał")
        self.assertIsNone(self.where([], []))


if __name__ == "__main__":
    unittest.main()
