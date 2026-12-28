"""Pamięć przekaźników i czytanie listy z mapy, bez sieci."""

import importlib
import json
from pathlib import Path
import sys
import time
import types
import unittest
from unittest.mock import MagicMock

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
for name in ("homeassistant", "homeassistant.core", "homeassistant.helpers"):
    sys.modules[name] = MagicMock()
for name in ("homeassistant.helpers.aiohttp_client", "homeassistant.helpers.storage"):
    sys.modules[name] = MagicMock()
sys.modules.setdefault("mrc", types.ModuleType("mrc")).__path__ = [str(ROOT)]
R = importlib.import_module("mrc.przekazniki")
HOME = (50.06, 19.94)
SET = {"relay_keep": True, "relay_days": 180, "relay_every": "week", "relay_map": "", "relay_km": 200}


def key(start):
    return start + "0" * (64 - len(start))


def node(start, name, lat=50.1, lon=20.0, kind=2):
    return {"public_key": key(start).upper(), "type": kind, "adv_name": name, "adv_lat": lat, "adv_lon": lon}


class RelayTest(unittest.TestCase):
    def setUp(self):
        self.book = R.Book(MagicMock())
        self.saves = []
        self.book._save = lambda: self.saves.append(1)

    def learn(self, relays, ago=None, **change):
        """ago = ile dni temu słyszany."""
        moments = {key: time.time() - days * 86400 for key, days in (ago or {}).items()}
        self.book.learn(relays, moments, {**SET, **change})

    def test_names(self):
        self.learn({key("aa11"): "Wieża", key("aa22"): "Komin", key("bb33"): "Las"})
        self.book.map = {key("cc4455"): "Góra", key("dd0011"): "A", key("dd0022"): "B", key("ee"): "Sam"}
        self.book._rebuild()
        name = self.book.name_of
        self.assertEqual([name("aa11"), name("aa"), name("BB33")], ["Wieża", "Komin / Wieża", "Las"])
        self.assertEqual([name("cc4455"), name("cc44")], ["Góra", "Góra"])
        # Niejednoznaczne i jednobajtowe z mapy zostają kodem
        self.assertEqual([name("dd00"), name("ee"), name("ffff")], ["dd00", "ee", "ffff"])
        self.assertEqual(self.book.who("dd00")["count"], 2)
        self.assertEqual(self.book.who("ffff"), {"code": "ffff", "count": 0, "found": []})
        one = self.book.who("Wieża")["found"]
        self.assertEqual(one, [{"name": "Wieża", "key": "aa1100000000", "heard": True, "place": None}])

    def test_places(self):
        """Najpierw to, co podał sam przekaźnik, potem mapa."""
        tower = key("aa11")
        self.book.map, self.book.spots = {tower: "Wieża", key("cc4455"): "Góra"}, {tower: [1, 1], key("cc4455"): [2, 2]}
        self.book.learn({tower: "Wieża"}, {}, SET, {tower: (50.123456, 20.0)})
        self.assertEqual(self.book.place(tower), (50.1235, 20.0))
        self.assertEqual(self.book.place(self.book.only("cc4455")), (2, 2))
        self.learn({tower: "Wieża"})  # advert bez położenia
        self.learn({})  # zniknął z kontaktów
        self.assertEqual(self.book.place(self.book.only("aa11")), (50.1235, 20.0))
        self.assertEqual(self.book.only("Wieża"), tower)
        self.assertIsNone(self.book.place(None))

    def test_remembering(self):
        self.learn({key("aa11"): "Wieża"})
        self.learn({key("aa11"): "Wieża"})
        self.assertEqual(len(self.saves), 1)
        self.learn({key("bb22"): "Las"})
        self.learn({key("aa11"): "Nowa Wieża"})
        self.assertEqual([self.book.name_of("aa11"), self.book.name_of("bb22")], ["Nowa Wieża", "Las"])

    def test_memory_can_be_off(self):
        self.learn({key("aa11"): "Wieża"})
        self.learn({key("bb22"): "Las"}, relay_keep=False)
        self.assertEqual([self.book.name_of("aa11"), self.book.name_of("bb22")], ["aa11", "Las"])
        # Zebrane czeka na ponowne włączenie, a to z czasu wyłączenia nie zostało zapisane
        self.learn({}, relay_keep=True)
        self.book.use(SET)
        self.assertEqual([self.book.name_of("aa11"), self.book.name_of("bb22")], ["Wieża", "bb22"])

    def test_old_ones_go_away(self):
        both = {key("aa11"): "Wieża", key("bb22"): "Las"}
        self.learn(both, {key("aa11"): 100, key("bb22"): 10})
        self.learn({}, relay_days=0)
        self.assertEqual(len(self.book.heard), 2)
        self.learn({}, relay_days=90)
        self.assertEqual([row[0] for row in self.book.heard.values()], ["Las"])
        # Integracja nadal go zna, więc nazwa działa, ale do pamięci nie wraca
        self.learn(both, {key("aa11"): 100, key("bb22"): 10}, relay_days=90)
        self.assertEqual((self.book.name_of("aa11"), len(self.book._memory)), ("Wieża", 1))

    def test_list_and_forgetting(self):
        self.learn({key("aa11"): "Wieża", key("bb22"): "Las"}, {key("aa11"): 5, key("bb22"): 1})
        self.book.map = {key("cc33"): "Góra", key("bb22"): "Las"}
        self.book.use(SET)
        found = self.book.rows("", 0)
        self.assertEqual([row["name"] for row in found["rows"]], ["Las", "Wieża", "Góra"])
        self.assertEqual([row["map"] for row in found["rows"]], [True, False, True])
        self.assertEqual([self.book.rows(text, 0)["count"] for text in ("wie", "CC33", "zzz")], [1, 1, 0])
        self.book.forget(key("bb22")[:12], SET)
        self.assertEqual([row["name"] for row in self.book.rows("", 0)["rows"]], ["Wieża", "Góra"])

    def test_list_order(self):
        """Czego nie wiadomo, to na końcu, niezależnie od kolejności."""
        near, far, silent = key("aa11"), key("bb22"), key("cc33")
        self.book.learn({near: "Wieża", far: "Las"}, {near: 1, far: 5}, SET, {near: (50.1, 20.0), far: (52.0, 20.0)})
        self.book.map = {silent: "Góra"}
        order = lambda name: [row["name"] for row in self.book.rows("", 0, name, (50.0, 20.0))["rows"]]  # noqa: E731
        self.assertEqual(order("new"), ["Las", "Wieża", "Góra"])
        self.assertEqual(order("old"), ["Wieża", "Las", "Góra"])
        self.assertEqual(order("name"), ["Góra", "Las", "Wieża"])
        self.assertEqual(order("near"), ["Wieża", "Las", "Góra"])
        rows = self.book.rows("", 0, "near", (50.0, 20.0))["rows"]
        self.assertEqual((rows[0]["km"], "km" in rows[2]), (11.1, False))
        self.assertNotIn("km", self.book.rows("", 0)["rows"][0])

    def test_areas(self):
        krakow, berlin, warsaw, prague, paris = (50.06, 19.94), (52.5, 13.4), (52.2, 21.0), (50.1, 14.4), (48.9, 2.3)

        def has(kind, country="PL", km=100):
            area = R.Area(kind, km, country, HOME)
            return [area.has(*place) for place in (krakow, warsaw, berlin, prague, paris)]

        self.assertEqual(has("near"), [True, False, False, False, False])
        self.assertEqual(has("near", km=300), [True, True, False, False, False])
        self.assertEqual(has("country")[:3], [True, True, False])
        self.assertEqual(has("neighbours"), [True, True, True, True, False])
        # Nieznany kraj: okolica domu, najdalej 500 km
        self.assertEqual(has("country", None), [True, True, False, True, False])

    def test_reading_in_pieces(self):
        nodes = [
            node("aa01", "Żółta wieża"),
            node("aa02", "Osoba", kind=1),
            node("aa03", "Daleko", lat=10, lon=10),
            node("aa04", "Bez pozycji", lat=0, lon=0),
            {"type": 2, "adv_name": "bez klucza"},
            node("aa05", "Pokój", kind=3),
        ]
        for top in (nodes, {"nodes": nodes}):
            for size in (1, 7, 5000):
                raw = json.dumps(top, ensure_ascii=False).encode()
                reader = R.Reader(R.Area("country", 200, "PL", HOME))
                for start in range(0, len(raw), size):
                    reader.feed(raw[start : start + size])
                self.assertEqual(reader.found, {key("aa01"): "Żółta wieża", key("aa05"): "Pokój"})
                self.assertEqual(reader.seen, 6)

    def test_when_to_download(self):
        self.book._hass.config.country = "PL"
        settings = dict(SET)
        self.assertFalse(self.book.due(settings, 1e9))
        settings["relay_map"] = "country"
        self.assertTrue(self.book.due(settings, 1e9))
        self.book.at, self.book._area = 1e9, ["country", 0, "PL"]
        self.assertFalse(self.book.due(settings, 1e9 + 86400))
        self.assertTrue(self.book.due(settings, 1e9 + 8 * 86400))
        self.assertTrue(self.book.due({**settings, "relay_map": "near"}, 1e9 + 86400))
        self.assertTrue(self.book.due({**settings, "relay_every": "day"}, 1e9 + 2 * 86400))
        self.assertFalse(self.book.due({**settings, "relay_every": "manual"}, 1e9 + 900 * 86400))
        self.book._tried = 1e9 + 8 * 86400 - 60
        self.assertFalse(self.book.due(settings, 1e9 + 8 * 86400))


class BadMapTest(unittest.TestCase):
    def test_broken_answer(self):
        reader = R.Reader(R.Area("near", 100, None, HOME))
        row = f'{{"public_key": "{key("aa")}", "type": 2, "adv_name": "A", "adv_lat": 1{"0" * 400}, "adv_lon": 1}}'
        huge = f'[{row}, "'
        reader.feed(huge.encode())
        self.assertEqual((reader.seen, reader.found), (1, {}))
        with self.assertRaises(ValueError):
            reader.feed(b"x" * 1_100_000)


if __name__ == "__main__":
    unittest.main()
