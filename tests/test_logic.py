"""Reguły czatu i siła odbioru."""

import importlib
import json
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(__file__).parents[1] / "custom_components/mesh_radio_chat"
sys.modules["mrc"] = types.ModuleType("mrc")
sys.modules["mrc"].__path__ = [str(ROOT)]
logic = importlib.import_module("mrc.logic")
radio = importlib.import_module("mrc.radio")
wzmianka = importlib.import_module("mrc.wzmianka")

RELAYS = {"aa11" + "0" * 60: "Wieża", "aa22" + "0" * 60: "Komin", "bb33" + "0" * 60: "Las"}


def name_of(code):
    return next((name for key, name in RELAYS.items() if key.startswith(code)), code)


class LogicTest(unittest.TestCase):
    def test_hidden_person(self):
        """Ukryty nadawca znika tylko na kanałach i nigdy nie dotyczy własnych wiadomości."""
        prefs = logic.clean_prefs({}, {"hide": [" Natręt ", "", 5], "enter": True})
        self.assertEqual((prefs["hide"], prefs["enter"]), (["Natręt", "5"], True))
        message = {"s": "Natręt", "m": "x", "t": 1}
        self.assertTrue(logic.is_hidden(prefs, "mc:c:#test", message))
        self.assertFalse(logic.is_hidden(prefs, "mc:d:abcdef", message))
        self.assertFalse(logic.is_hidden(prefs, "mc:c:#test", {**message, "o": True}))
        self.assertFalse(logic.is_hidden({}, "mc:c:#test", message))

    def test_watch_from_older_version(self):
        """Do 0.7.0 była lista ze wspólnym czasem."""
        old = {"watch": ["aa11" + "0" * 8, "bb22" + "0" * 8], "watch_hours": 48}
        new = logic.load_settings(old)
        self.assertEqual(new["watch"], {"aa1100000000": 48, "bb2200000000": 48})
        self.assertNotIn("watch_hours", new)
        self.assertEqual(logic.load_settings(new), new)
        self.assertEqual(logic.load_settings({})["watch"], {})

    def test_size_counts_bytes(self):
        self.assertEqual(logic.size("ą"), 2)
        self.assertEqual(logic.size("📻"), 4)

    def test_limits(self):
        self.assertEqual(logic.limit_for(logic.channel_id("Rodzina"), "WEZEL-PL"), 150)
        self.assertEqual(logic.limit_for(logic.direct_id("ab" * 32), "WEZEL-PL"), 160)

    def test_antenna(self):
        given = {"device": "heltec4", "gain": "5,5", "cable": "rg58", "metres": "6", "loss": "", "boost": 99, "x": 1}
        saved = logic.clean_settings(logic.DEFAULT_SETTINGS, {"antennas": {"aaaaaa": given, "zly": "tekst"}})[
            "antennas"
        ]
        self.assertEqual(saved, {"aaaaaa": {"device": "heltec4", "unit": "dbi", "cable": "rg58", "metres": 6.0}})
        self.assertEqual(logic.clean_antenna({"gain": "nan"}).get("gain"), None)

    def test_access(self):
        settings = {**logic.DEFAULT_SETTINGS, "accounts": {"a": {"channels": ["Rodzina"]}}}
        self.assertTrue(logic.allowed(settings, "a", False, "mc:c:Rodzina"))
        for conv in ("mc:c:#wlkp", "mc:c:rodzina", "mc:d:abcdefabcdef", "Rodzina", ""):
            self.assertFalse(logic.allowed(settings, "a", False, conv), conv)
        self.assertFalse(logic.allowed(settings, "obcy", False, "mc:c:Rodzina"))
        # Ukryta sieć zabiera swoje kanały, a zaznaczenia zostają. Nieznane nazwy sieci odpadają
        account = logic.clean_account({"channels": ["Rodzina", "mt:c:Dom"], "nets_off": ["mt", "xx", "mt"]})
        self.assertEqual(account, {"channels": ["Rodzina", "mt:c:Dom"], "nets_off": ["mt"]})
        settings["accounts"] = {"a": account}
        self.assertTrue(logic.allowed(settings, "a", False, "mc:c:Rodzina"))
        self.assertFalse(logic.allowed(settings, "a", False, "mt:c:Dom"))
        self.assertTrue(logic.allowed(settings, "a", True, "mt:c:Dom"))
        self.assertTrue(logic.allowed(settings, "admin", True, "mc:d:abcdefabcdef"))

    def test_signature(self):
        settings = {**logic.DEFAULT_SETTINGS, "accounts": {"t": {"channels": [], "signature": "Kuchnia:"}}}
        self.assertEqual(logic.signature(settings, "t", "Tablet", False), "Kuchnia:")
        self.assertEqual(logic.signature(settings, "x", "Ala", False), "Ala:")
        self.assertEqual(logic.signature(settings, "x", "Ala", True), "")
        self.assertEqual(logic.compose("Ala:", "hej"), "Ala: hej")

    def test_route_and_repeats(self):
        logs = [
            {"path": "aa11", "path_len": 1, "path_hash_size": 2, "snr": 3},
            {"path": "aa11bb33", "path_len": 2, "path_hash_size": 2, "snr": 5},
            {"path": "bb33", "path_len": 1, "path_hash_size": 2, "snr": 7},
            "śmieć",
        ]
        self.assertEqual(logic.route(logs, 2), ["aa11", "bb33"])
        self.assertEqual(logic.route(logs, 0), [])
        self.assertEqual(logic.route(None, 2), [])
        self.assertEqual(logic.repeated_by(logs, name_of), [["Wieża", 3, "aa11"], ["Las", 7, "bb33"]])

    def test_names_filled_in_later(self):
        """Stare wiadomości mają samą nazwę albo sam skrót, nowe zawsze skrót."""
        old = {"m": "a", "r": ["Wieża", "bb33"], "x": {"by": [["bb33", 1], ["Komin", None]]}}
        new = logic.named(old, name_of)
        self.assertEqual((new["r"], new["p"]), (["Wieża", "Las"], ["Wieża", "bb33"]))
        self.assertEqual(new["x"]["by"], [["Las", 1, "bb33"], ["Komin", None, "Komin"]])
        self.assertEqual(old["r"], ["Wieża", "bb33"])
        self.assertEqual(logic.named({"p": ["aa11"], "r": ["aa11"]}, name_of)["r"], ["Wieża"])
        self.assertEqual(logic.named({"m": "a"}, name_of), {"m": "a"})

    def test_delivery(self):
        direct = {"message_type": "direct", "ack_received": False}
        self.assertEqual(logic.delivery({}, {**direct, "progressive": True}, {}), {})
        self.assertEqual(logic.delivery({}, direct, {}), {"ack": False, "end": True})
        self.assertEqual(logic.delivery({}, {**direct, "ack_received": True}, {}), {"ack": True, "end": True})
        channel = {"message_type": "channel", "rx_log_data": [], "progressive": True, "collecting": True}
        self.assertEqual(logic.delivery({}, channel, {}), {"by": []})
        self.assertEqual(logic.delivery({}, {**channel, "progressive": False}, {}), {"by": []})
        last = {"message_type": "channel", "rx_log_data": [], "progressive": False}
        self.assertEqual(logic.delivery({"by": []}, last, {}), {"by": [], "end": True})
        self.assertTrue(logic.delivery({}, {**channel, "repeats_observable": False}, {})["blind"])

    def test_unread(self):
        messages = [
            {"t": 1},
            {"t": 5},
            {"t": 6, "o": True, "u": "ja"},
            {"t": 7, "o": True, "u": "ona"},
            {"t": 8, "o": True},
        ]
        self.assertEqual(logic.unread(messages, "ja", 1), 2)

    def test_notifications(self):
        def why(conv, msg, **choice):
            prefs = {**logic.DEFAULT_PREFS, "notify": {**logic.DEFAULT_PREFS["notify"], **choice}}
            return logic.notify_reason(prefs, conv, {"m": "hej", "s": "x", **msg}, ("WEZEL",), "#emergency")

        self.assertEqual(why("mc:d:abc", {}), "direct")
        self.assertIsNone(why("mc:d:abc", {}, direct=False))
        self.assertEqual(why("mc:c:Rodzina", {}), "channel")
        self.assertIsNone(why("mc:c:Rodzina", {}, convs={"mc:c:Rodzina": False}))
        self.assertIsNone(why("mc:c:Rodzina", {"o": True}))
        self.assertEqual(why("mc:c:Rodzina", {"o": True, "u": "ala"}), "channel")
        self.assertIsNone(why("mc:c:#wlkp", {}))
        self.assertEqual(why("mc:c:#wlkp", {"m": "@[wezel] hej"}), "mention")
        self.assertEqual(why("mc:c:#wlkp", {"m": "Halo Wezel, słychać?"}), "mention")
        self.assertIsNone(why("mc:c:#wlkp", {"m": "stary wezelek"}))
        self.assertEqual(why("mc:c:#emergency", {}), "alarm")
        self.assertNotIn("phone", logic.clean_account({"phone": "persistent_notification"}))
        # Każda rozmowa ma własny przełącznik, a nowa osoba ma tak, jak wszystkie prywatne
        self.assertIsNone(why("mc:d:abc", {}, convs={"mc:d:abc": False}))
        self.assertEqual(why("mc:d:abc", {}, direct=False, convs={"mc:d:abc": True}), "direct")
        self.assertIsNone(why("mc:c:#emergency", {}, alarm=False))
        self.assertEqual(why("mc:c:#emergency", {"m": "wezel?"}, alarm=False), "mention")

    def test_own_words(self):
        """Przekaźnik i własne słowo też powiadamiają. Bez własnych wiadomości i rozmów prywatnych."""
        prefs = logic.clean_prefs(logic.DEFAULT_PREFS, {"words": [" sq3i ", "SQ3I", "ab", 5, "Smolniki"]})
        self.assertEqual(prefs["words"], ["sq3i", "Smolniki"])

        def why(text, conv="mc:c:#wlkp", **more):
            msg = {"m": text, "s": "x", **more}
            return logic.notify_reason(prefs, conv, msg, ("WEZEL",), "#emergency", ("Wieża 1",))

        self.assertEqual(why("Czy SQ31-ANA działa?"), "word")
        self.assertEqual(why("wieza 1 padła"), "word")
        self.assertEqual(why("wezel i sq3i"), "mention")
        self.assertIsNone(why("sq3i", o=True, u="ala"))
        self.assertEqual(why("sq3i", conv="mc:d:abc"), "direct")
        prefs = logic.clean_prefs(prefs, {"similar": False})
        self.assertIsNone(why("SQ31"))
        prefs = logic.clean_prefs(prefs, {"notify": {**prefs["notify"], "mention": False}})
        self.assertIsNone(why("wezel i sq3i"))
        self.assertEqual(len(logic.clean_prefs({}, {"words": [f"slowo{i}" for i in range(30)]})["words"]), 10)

    def test_similar_signs(self):
        """Te same przykłady sprawdza strona w przeglądarce."""
        cases = json.loads((Path(__file__).parent / "wzmianka.json").read_text())
        for kind, similar, whole in (("words", True, False), ("names", True, True), ("plain", False, False)):
            for word, text, expected in cases[kind]:
                with self.subTest(f"{word}: {text}"):
                    found = wzmianka.spot(text, word, similar, whole)
                    self.assertEqual(found and text[slice(*found)], expected)

    def test_trim(self):
        settings = {**logic.DEFAULT_SETTINGS, "limit": 3, "limit_small": 2, "months": 1}
        now = 100 * 86400
        messages = [{"t": now - day * 86400} for day in (40, 4, 3, 2, 1)]
        self.assertEqual(len(logic.trim("mc:c:#wlkp", messages, settings, now)), 3)
        self.assertEqual(len(logic.trim("mc:c:#test", messages, settings, now)), 2)
        self.assertEqual(len(logic.trim("mc:d:abc", messages, settings, now)), 4)

    def test_mains(self):
        new = logic.clean_settings(logic.DEFAULT_SETTINGS, {"mains": ["aaaaaa", "000000000000", "zly", "aaaaaa"]})
        self.assertEqual(new["mains"], ["aaaaaa", "000000000000"])
        self.assertEqual(logic.load_settings({"months": 3})["mains"], [])

    def test_settings_are_checked(self):
        new = logic.clean_settings(
            logic.DEFAULT_SETTINGS,
            {
                "months": 999,
                "limit": "dużo",
                "obce": 1,
                "regions": {"#wlkp": "#WLKP; reboot"},
                "node_regions": {"bbbbbb": {"default": "#PL", "channels": {"Rodzina": "Dom!"}}, "zly": 5},
                "accounts": {"a": {"channels": ["x", "x"], "signature": "ą" * 40, "admin": True}},
            },
        )
        self.assertEqual(new["months"], 24)
        self.assertEqual(new["limit"], 200)
        self.assertNotIn("obce", new)
        self.assertEqual(logic.region_for(new, "#wlkp", "aaaaaa"), "#wlkpreboot")
        self.assertIsNone(logic.region_for(new, "#inny", "aaaaaa"))
        # Węzeł z własnymi regionami nie patrzy już na wspólne
        self.assertEqual(list(new["node_regions"]), ["bbbbbb"])
        self.assertEqual(logic.region_for(new, "Rodzina", "bbbbbb"), "#dom")
        self.assertEqual(logic.region_for(new, "#wlkp", "bbbbbb"), "#pl")
        more = logic.clean_settings(new, {"node_regions": {"cccccc": {}}})
        self.assertEqual(set(more["node_regions"]), {"bbbbbb", "cccccc"})
        self.assertIsNone(logic.region_for(more, "#wlkp", "cccccc"))
        self.assertEqual(new["accounts"]["a"], {"channels": ["x"], "signature": "ą" * 15})

    def test_prefs_are_checked(self):
        new = logic.clean_prefs(
            {},
            {
                "size": 99,
                "colors": {"mine": "red", "new": "#FF0000", "x": "#000000"},
                "modes": {"c": "zły", "d": "muted"},
            },
        )
        self.assertEqual(new, {"size": 28, "colors": {"new": "#ff0000"}, "modes": {"d": "muted"}})
        pins = ["mc:d:0123456789ab", "mc:c:Public", "mc:d:x", 5]
        self.assertEqual(logic.clean_prefs({}, {"pins": pins}), {"pins": ["mc:d:0123456789ab"]})
        self.assertEqual(logic.full_prefs({})["pins"], [])

    def test_networks(self):
        """Nieznany początek numeru to nie kanał, a kanał innej sieci nie udaje kanału MeshCore."""
        self.assertIsNone(logic.channel_name("xx:c:Rodzina"))
        self.assertEqual((logic.channel_name("mt:c:Rodzina"), logic.channel_ref("mt:c:Rodzina")), ("Rodzina", "mt:c:Rodzina"))
        self.assertEqual((logic.channel_ref("mc:c:Rodzina"), logic.channel_ref("mt:d:!a1b2")), ("Rodzina", None))
        settings = {"accounts": {"ala": {"channels": ["Rodzina"]}}}
        seen = [logic.allowed(settings, "ala", False, f"{net}:c:Rodzina") for net in ("mc", "mt", "cm", "xx")]
        self.assertEqual(seen, [True, False, False, False])
        self.assertEqual([logic.is_open(f"{net}:c:Rodzina") for net in ("mc", "mt")], [False, True])
        self.assertEqual(logic.direct_id("!A1B2C3D4", "mt"), "mt:d:!a1b2c3d4")
        self.assertTrue(logic.CONV.match("mt:d:!a1b2c3d4") and not logic.CONV.match("xx:c:Rodzina"))

    def test_clean(self):
        self.assertEqual(logic.clean(" a\x00b\r\nc \n"), "ab\nc")

    def test_old_message(self):
        conv, msg = logic.old_message({"k": "channel", "n": "#wlkp", "s": "Ktoś", "m": "hej", "h": 2, "c": "A → B"}, 5)
        self.assertEqual((conv, msg["r"], msg["h"]), ("mc:c:#wlkp", ["A", "B"], 2))
        self.assertIsNone(logic.old_message({"k": "direct", "m": "bez klucza"}, 5))


class RadioTest(unittest.TestCase):
    def packet(self, path, snr, **more):
        payload = {"path": path, "path_len": 1, "path_hash_size": 2, "snr": snr, "route_typename": "FLOOD"}
        return {"event_type": "EventType.RX_LOG_DATA", "payload": payload | more}

    def test_average(self):
        data, now = radio.Radio(), 200 * 3600.0
        self.assertTrue(data.add(self.packet("aa11", 4), now))
        self.assertTrue(data.add(self.packet("bb33aa11", 8), now))
        self.assertFalse(data.add(self.packet("aa", 8, path_hash_size=1), now))
        self.assertFalse(data.add({"event_type": "EventType.ACK", "payload": None}, now))
        top = data.top(name_of, now, 24)
        self.assertEqual((top[0]["name"], top[0]["snr"], top[0]["packets"]), ("Wieża", 6.0, 2))
        # Kwadranse w ostatniej dobie, a godziny sprzed ich zapisywania dalej jako jeden punkt
        data.data["aa11"][str(int(now // 3600) - 2)] = [-10, 2]
        data.add(self.packet("aa11", 10), now + 1000)
        points = data.top(name_of, now + 1000, 24)[0]["points"]
        self.assertEqual(points, [[now - 5400, -5.0, 3600], [now + 450, 6.0, 900], [now + 1000, 10.0, 900]])
        self.assertEqual(data.top(name_of, now + 1000, 24)[0]["last"], now + 1000)
        self.assertEqual([row[2] for row in data.top(name_of, now + 1000, 72)[0]["points"]], [3600, 3600])
        saved = radio.Radio()
        saved.load(data.data, {"fine": data.fine, "last": data.last})
        self.assertEqual(saved.top(name_of, now + 1000, 24), data.top(name_of, now + 1000, 24))
        data.trim(now + 2 * 86400)
        self.assertEqual((data.fine, len(data.data)), ({}, 1))
        data.trim(now + 8 * 86400)
        self.assertEqual((data.data, data.last), ({}, {}))


if __name__ == "__main__":
    unittest.main()
