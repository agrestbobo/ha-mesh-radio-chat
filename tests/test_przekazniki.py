"""Pamięć przekaźników i czytanie listy z mapy, bez sieci."""

import importlib
import json
from pathlib import Path
import sys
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


def key(start):
    return start + "0" * (64 - len(start))


def node(start, name, lat=50.1, lon=20.0, kind=2):
    return {"public_key": key(start).upper(), "type": kind, "adv_name": name, "adv_lat": lat, "adv_lon": lon}


class RelayTest(unittest.TestCase):
    def setUp(self):
        self.book = R.Book(MagicMock())

    def test_names(self):
        self.book.learn({key("aa11"): "Wieża", key("aa22"): "Komin", key("bb33"): "Las"})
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
        self.assertEqual(one, [{"name": "Wieża", "key": "aa1100000000", "heard": True}])

    def test_remembering(self):
        self.assertTrue(self.book.learn({key("aa11"): "Wieża"}))
        self.assertFalse(self.book.learn({key("aa11"): "Wieża"}))
        self.assertTrue(self.book.learn({key("bb22"): "Las"}))
        self.assertTrue(self.book.learn({key("aa11"): "Nowa Wieża"}))
        self.assertEqual([self.book.name_of("aa11"), self.book.name_of("bb22")], ["Nowa Wieża", "Las"])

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
        settings = {"relay_map": "", "relay_km": 200}
        self.assertFalse(self.book.due(settings, 1e9))
        settings["relay_map"] = "country"
        self.assertTrue(self.book.due(settings, 1e9))
        self.book.at, self.book._area = 1e9, ["country", 0, "PL"]
        self.assertFalse(self.book.due(settings, 1e9 + 86400))
        self.assertTrue(self.book.due(settings, 1e9 + 8 * 86400))
        self.assertTrue(self.book.due({**settings, "relay_map": "near"}, 1e9 + 86400))
        self.book._tried = 1e9 + 8 * 86400 - 60
        self.assertFalse(self.book.due(settings, 1e9 + 8 * 86400))


if __name__ == "__main__":
    unittest.main()
