"""Zgodność plików: numer wersji, teksty i tłumaczenia."""

import hashlib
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

    def test_every_question_has_an_answer(self):
        """Każde polecenie, które wysyła strona, musi być znane serwerowi."""
        source = (ROOT / "panel.py").read_text()
        known = set(re.findall(r'_command\(\s*"(\w+)"', source)) | set(re.findall(r'\{DOMAIN\}/(\w+)"', source))
        asked = set()
        for file in FRONT.glob("*.js"):
            code = file.read_text()
            asked |= set(re.findall(r'\bcall\("(\w+)"', code)) | set(re.findall(r'\b_call\("(\w+)"', code))
            asked |= set(re.findall(r'mesh_radio_chat/(\w+)"', code))
        self.assertGreater(len(asked), 30)
        self.assertEqual(asked - known, set())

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

    def test_help_covers_buttons(self):
        """Każdy przycisk ma opis w Pomocy, w obu językach. Nowy bez opisu zatrzymuje wydanie."""
        source = (FRONT / "wspolne.js").read_text()
        used = set()
        for file in set(FRONT.glob("*.js")) - {FRONT / "wspolne.js", FRONT / "podrecznik.js"}:
            code = file.read_text()
            for start in re.finditer(r'el\("button"', code):
                depth, end = 1, start.end()
                while depth:
                    depth += {"(": 1, ")": -1}.get(code[end], 0)
                    end += 1
                used |= set(re.findall(r'\bt\("(\w+)"\)', code[start.start() : end]))
        # Przyciski, które mówią same za siebie, dopiski i pytania o potwierdzenie
        obvious = set(
            [
                "back",
                "cancel",
                "sure",
                "cdSure",
                "cdChatSure",
                "cdHelp",
                "copySure",
                "lfSure",
                "trSure",
                "drCopied",
                "tfCopied",
                "tfCopySelf",
                "tfShortNone",
                "hidePersonHelp",
                "known",
                "kmFromMe",
                "notAdded",
                "noNew",
                "sending",
                "help",
                "menu",
                "reload",
                "retry",
                "modeClose",
                "modeAsk",
                "modeTip",
                "lessAccounts",
                "moreAccounts",
                "logOlder",
                "rbMore",
                "nmAll",
                "tfShowAll",
                "rtIn",
                "rtOut",
                "sortTitle",
                "riskMark",
                "ruleOff",
                "addToNode",
                "rwMany",
                "rwMap",
                "rwMore",
                "rwNone",
                "kpDot",
                "sureShort",
                "waitingRelay",
            ]
        )

        def clean(text):
            return re.sub(r"[*`„”“]", "", text).lower().rstrip(" .:…")

        parts = []
        for name in ("pl", "en"):
            texts = dict(re.findall(r'(\w+): "([^"]*)"', source[source.index(f"const {name} = {{") :].split("\n};")[0]))
            manual = (FRONT / f"pomoc/pomoc.{name}.md").read_text()
            missing = {texts[key] for key in used - obvious if key in texts and clean(texts[key]) not in clean(manual)}
            self.assertEqual(missing, set(), f"brak opisu w pomoc.{name}.md")
            parts.append(
                [
                    (line.split()[0], re.findall(r"\{.*?\}", line))
                    for line in manual.splitlines()
                    if line.startswith("#")
                ]
            )
        self.assertEqual(parts[0], parts[1], "pomoc po polsku i po angielsku ma inne działy")

    def test_no_map_in_tag_names(self):
        # Kiosk Satellite uznaje znacznik z „-map” za mapę i blokuje przesuwanie ekranów
        for file in FRONT.glob("*.js"):
            self.assertNotRegex(file.read_text(), r'"mesh-radio-chat[a-z-]*-map')

    def test_shared_files(self):
        """Te pliki są takie same w trzech integracjach. Zmiana jednego wymaga zmiany we wszystkich."""
        shared = json.loads(Path(__file__).with_name("wspolne.json").read_text())
        for name, digest in shared.items():
            data = (FRONT / name).read_bytes()
            self.assertEqual(hashlib.sha256(data).hexdigest(), digest, name)


if __name__ == "__main__":
    unittest.main()
