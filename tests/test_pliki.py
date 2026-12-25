"""Zgodność plików: numer wersji, teksty i tłumaczenia."""

import importlib
import json
from pathlib import Path
import re
import sys
import types
import unittest

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
FRONT = ROOT / "frontend"


class FilesTest(unittest.TestCase):
    def test_version(self):
        # Bez zgodnego numeru przeglądarki trzymałyby stare skrypty
        code = re.search(r'VERSION = "(.+)"', (ROOT / "const.py").read_text()).group(1)
        self.assertEqual(json.loads((ROOT / "manifest.json").read_text())["version"], code)

    def test_translations(self):
        def keys(value, prefix=""):
            if not isinstance(value, dict):
                return {prefix}
            return set().union(*(keys(item, f"{prefix}.{key}") for key, item in value.items()))

        files = [
            json.loads((ROOT / name).read_text())
            for name in ("strings.json", "translations/en.json", "translations/pl.json")
        ]
        self.assertEqual(keys(files[0]), keys(files[1]))
        self.assertEqual(keys(files[0]), keys(files[2]))

    def test_frontend_texts(self):
        source = (FRONT / "wspolne.js").read_text()
        polish, english = (
            re.findall(r"(\w+): \"", source[source.index(f"const {name} = {{") :].split("\n};")[0])
            for name in ("pl", "en")
        )
        self.assertEqual({key for key in polish if polish.count(key) > 1}, set(), "powtórzona nazwa tekstu")
        polish, english = set(polish), set(english)
        self.assertEqual(polish, english)
        used = set()
        for file in FRONT.glob("*.js"):
            used |= set(re.findall(r"\bt\(\"(\w+)\"\)", file.read_text()))
        self.assertEqual(used - polish, set())

    def test_bot_lists_match(self):
        """Panel i serwer muszą znać te same czynności, a każdy typ ma jeden rodzaj."""
        sys.modules.setdefault("mrc", types.ModuleType("mrc")).__path__ = [str(ROOT)]
        actions = importlib.import_module("mrc.reguly").ACTIONS
        source = (FRONT / "bot.js").read_text()
        kinds = re.findall(r'"(\w+)"', re.search(r"const KINDS = (.*);", source)[1])
        self.assertEqual(sorted(kinds), sorted(actions))
        shown = re.search(r"const ACTIONS = \{(.*)\};", source)[1]
        self.assertEqual(set(re.findall(r"(\w+): ", shown)), set(actions))
        texts = (FRONT / "wspolne.js").read_text()
        for service in {name for names in actions.values() for name in names}:
            self.assertEqual(texts.count(f" s_{service}: "), 2, service)

    def test_no_map_in_tag_names(self):
        # Kiosk Satellite uznaje znacznik z „-map” za mapę i blokuje przesuwanie ekranów
        for file in FRONT.glob("*.js"):
            self.assertNotRegex(file.read_text(), r'"mesh-radio-chat[a-z-]*-map')


if __name__ == "__main__":
    unittest.main()
