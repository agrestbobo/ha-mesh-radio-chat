"""Ustawienia Meshtastic na prawdziwym protokole z oficjalnej integracji i udawanym radiu.

Ścieżka do integracji: zmienna MESHTASTIC. Bez niej test się pomija, a na GitHubie jest zawsze.
"""

import ast
import base64
import os
from pathlib import Path
import sys
import types
import unittest

ROOT = Path(os.environ.get("MESHTASTIC", "/home/claude/siatki/home-assistant"))
PROTO = ROOT / "custom_components/meshtastic/aiomeshtastic"
if not PROTO.exists():
    print("Pominięte: brak integracji Meshtastic")
    sys.exit(0)

from test_meshtastic import ALA, OWN, MeshtasticTest as Base, chat_module, mt as meshtastic  # noqa: E402

sys.path.insert(0, str(PROTO))
from protobuf import admin_pb2, localonly_pb2  # noqa: E402

opis = sys.modules["mrc.mt_opis"] if "mrc.mt_opis" in sys.modules else __import__("mrc.mt_opis", fromlist=["x"])
NetworkError = chat_module.NetworkError


class Inside:
    """Wnętrze integracji: ustawienia i polecenia administracyjne."""

    def __init__(self, nodes):
        self.config, self.modules = localonly_pb2.LocalConfig(), localonly_pb2.LocalModuleConfig()
        self.config.security.private_key = b"p" * 32
        self.config.lora.hop_limit = 3
        self._node_database, self.sent, self.fail = nodes, [], None

    def connected_node_local_config(self):
        return self.config

    def connected_node_module_config(self):
        return self.modules

    async def send_admin_message_await_response(self, node, message, expect_response):
        assert node is None
        if self.fail:
            raise RuntimeError(self.fail)
        # Radio widzi tylko to, co da się zapisać i odczytać
        got = admin_pb2.AdminMessage.FromString(message.SerializeToString())
        self.sent.append(got)
        answer = admin_pb2.AdminMessage()
        if got.get_ringtone_request:
            answer.get_ringtone_response = "dzwonek"
        return types.SimpleNamespace(app_payload=answer)

    async def _node_database_update(self, number, **data):
        self._node_database[number].update(data)


class SettingsTest(Base):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.inside = self.client._interface = Inside(self.client.nodes)
        self.client.written = []

        async def write(index, **data):
            self.client.written.append((index, data))
            rows = [row for row in self.client.rows if row["index"] != index]
            setup = {"name": data["name"], "psk": base64.b64encode(data["psk"]).decode()}
            setup |= {"uplinkEnabled": data["uplink_enabled"], "downlinkEnabled": data["downlink_enabled"]}
            setup["moduleSettings"] = {"positionPrecision": data["position_precision"]}
            self.client.rows = [*rows, {"index": index, "role": data["role"], "settings": setup}]

        self.client.async_write_channel = write
        self.client.metadata = {"firmwareVersion": "2.7.20", "hasWifi": True}
        self.mesh = self.station.manager

    async def refused(self, code, job):
        with self.assertRaises(NetworkError) as caught:
            await job
        self.assertEqual(caught.exception.code, code)
        return caught.exception

    async def test_every_setting_is_described(self):
        data = self.mesh.settings()
        ids = {row["id"] for rows in data["fields"].values() for row in rows}
        self.assertEqual(ids, set(data["values"]))
        self.assertGreater(len(ids), 200)
        # Każde pole protokołu, którego nie wycofano, ma swoje miejsce
        for part in (self.inside.config, self.inside.modules):
            for section in part.DESCRIPTOR.fields:
                for field in section.message_type.fields if section.message_type else ():
                    if not field.GetOptions().deprecated:
                        name = f"{section.name}.{field.name}"
                        self.assertTrue(any(item == name or item.startswith(f"{name}.") for item in ids), name)
        rows = {row["id"]: row for part in data["fields"].values() for row in part}
        hops = rows["lora.hop_limit"]
        self.assertEqual((hops["kind"], hops["min"], hops["max"]), ("int", 0, 7))
        self.assertIn("LONG_FAST", [item["id"] for item in rows["lora.modem_preset"]["options"]])

    async def test_secrets_stay_in_the_node(self):
        self.inside.config.network.wifi_psk = "hasło do sieci"
        self.inside.config.bluetooth.fixed_pin = 987654
        self.inside.modules.mqtt.password = "hasło mqtt"
        text = repr(self.mesh.settings())
        for secret in ("hasło do sieci", "987654", "hasło mqtt", base64.b64encode(b"p" * 32).decode()):
            self.assertNotIn(secret, text)
        values = self.mesh.settings()["values"]
        self.assertEqual((values["security.private_key"], values["network.wifi_psk"]), (True, True))
        for name in ("security.private_key", "security.public_key"):
            await self.refused("bad_value", self.mesh.async_save({name: OWN}))

    async def test_saving(self):
        before = self.inside.config.lora.hop_limit
        saved = await self.mesh.async_save({"lora.hop_limit": 5})
        self.assertEqual((before, saved["values"]["lora.hop_limit"]), (3, 5))
        self.assertEqual(len(self.inside.sent), 1)
        self.assertEqual(self.inside.sent[0].set_config.lora.hop_limit, 5)
        # Dwa działy: jedna paczka, więc jedno uruchomienie węzła
        self.inside.sent.clear()
        await self.mesh.async_save({"network.wifi_ssid": "Dom", "mqtt.enabled": True, "network.ipv4_config.ip": "10.0.0.5"})
        kinds = [item.WhichOneof("payload_variant") for item in self.inside.sent]
        self.assertEqual(kinds, ["begin_edit_settings", "set_config", "set_module_config", "commit_edit_settings"])
        self.assertEqual(self.mesh.settings()["values"]["network.ipv4_config.ip"], "10.0.0.5")
        # Wyłączenie jedynego ustawienia działu też dochodzi, choć wiadomość jest wtedy pusta
        self.inside.sent.clear()
        await self.mesh.async_save({"mqtt.enabled": False})
        self.assertEqual(self.inside.sent[0].set_module_config.WhichOneof("payload_variant"), "mqtt")
        # Klucz prywatny wraca do radia bez zmian, inaczej zrobiłoby nowy
        self.inside.sent.clear()
        await self.mesh.async_save({"security.admin_key": [OWN]})
        security = self.inside.sent[0].set_config.security
        self.assertEqual((security.private_key, len(security.admin_key)), (b"p" * 32, 1))
        self.inside.config.security.private_key = b""
        await self.refused("mt_no_key", self.mesh.async_save({"security.serial_enabled": True}))

    async def test_wrong_values(self):
        for name, value in (
            ("lora.hop_limit", 8),
            ("lora.hop_limit", "3"),
            ("lora.hop_limit", True),
            ("lora.hop_limit", 2.5),
            ("lora.region", "KSIĘŻYC"),
            ("lora.tx_enabled", 1),
            ("network.ipv4_config.ip", "300.1.1.1"),
            ("network.wifi_ssid", "a" * 33),
            ("security.admin_key", ["krótki"]),
            ("security.admin_key", [OWN] * 4),
            ("device.node_info_broadcast_secs", 60),
            ("lora.nie_ma", 1),
            ("nie_ma.wcale", 1),
            ("version", 1),
        ):
            err = await self.refused("bad_value", self.mesh.async_save({name: value}))
            self.assertNotIn(str(value), err.detail or "")
        self.assertEqual(self.inside.sent, [])
        # Jedna zła wartość zatrzymuje wszystko, zanim cokolwiek pójdzie do radia
        await self.refused("bad_value", self.mesh.async_save({"lora.hop_limit": 4, "mqtt.enabled": "tak"}))
        self.assertEqual((self.inside.sent, self.inside.config.lora.hop_limit), ([], 3))

    async def test_radio_refuses_or_is_gone(self):
        self.inside.fail = "Routing error: ADMIN_PUBLIC_KEY_UNAUTHORIZED"
        await self.refused("mt_refused", self.mesh.async_save({"lora.hop_limit": 4}))
        self.inside.fail = "No acknowledgement received within 30 seconds"
        await self.refused("mt_no_answer", self.mesh.async_save({"lora.hop_limit": 4}))
        self.assertEqual(self.mesh.settings()["values"]["lora.hop_limit"], 3)
        self.client._interface = object()
        await self.refused("mt_changed", self.mesh.async_save({"lora.hop_limit": 4}))
        self.receive()  # rozmowy działają dalej
        self.assertEqual(len(self.messages("mt:c:Dom")), 1)
        self.client.connection_state = "failed"
        await self.refused("node_down", self.mesh.async_save({"lora.hop_limit": 4}))

    async def test_lists_of_parts(self):
        pins = [{"gpio_pin": 4, "name": "drzwi", "type": "DIGITAL_READ"}]
        saved = await self.mesh.async_save({"remote_hardware.available_pins": pins})
        self.assertEqual(saved["values"]["remote_hardware.available_pins"], pins)
        await self.refused("bad_value", self.mesh.async_save({"remote_hardware.available_pins": [{"obce": 1}]}))

    async def test_channels(self):
        rows = await self.mesh.async_channels()
        self.assertEqual([row["key"] for row in rows[:4]], ["default", "own", "main", ""])
        self.assertEqual(([row["closed"] for row in rows[:3]], rows[0]["shown"]), ([False, True, False], "LongFast"))
        self.assertNotIn(OWN, repr(rows))
        await self.mesh.async_channel(1, {"up": True})
        written = self.client.written[-1][1]
        # Bez podania klucza i nazwy zostają poprzednie
        self.assertEqual((written["psk"], written["name"], written["uplink_enabled"]), (bytes(range(32)), "Dom", True))
        await self.refused("mt_main", self.mesh.async_channel(0, None))
        await self.refused("bad_value", self.mesh.async_channel(5, {"name": "Nowy"}))
        await self.refused("bad_value", self.mesh.async_channel(5, {"name": "a" * 12, "key": "default"}))
        await self.refused("bad_value", self.mesh.async_channel(5, {"name": "Nowy", "key": "own", "secret": "zły"}))
        self.assertEqual(await self.mesh.async_channel(5, {"name": "Nowy", "key": "own", "secret": OWN}), ("", "Nowy"))
        self.assertIn("Nowy", self.node.channels)

    async def test_renamed_channel_keeps_everything(self):
        self.receive("stara")
        accounts = {"ala": {"channels": ["mt:c:Dom"]}}
        await self.chat.async_set_settings({"accounts": accounts, "alarm": "mt:c:Dom"})
        names = await self.mesh.async_channel(1, {"name": "Rodzina"})
        self.assertEqual(names, ("Dom", "Rodzina"))
        await self.chat.async_renamed(self.station, *names)
        self.assertEqual([msg["m"] for msg in self.messages("mt:c:Rodzina")], ["stara"])
        settings = self.chat.settings
        self.assertEqual((settings["accounts"]["ala"]["channels"], settings["alarm"]), (["mt:c:Rodzina"],) + ("mt:c:Rodzina",))
        self.assertFalse(chat_module.logic.is_open("mt:c:Rodzina"))
        # Wyłączone miejsce: dostęp znika, historia tylko na życzenie
        old, new = await self.mesh.async_channel(1, None)
        await self.chat.async_channel_gone(self.station, old, False)
        self.assertEqual((new, self.chat.settings["accounts"]["ala"]["channels"]), ("", []))
        self.assertEqual(len(self.messages("mt:c:Rodzina")), 1)

    async def test_nodes(self):
        rows = {row["name"]: row for row in await self.mesh.async_nodes()}
        self.assertEqual((sorted(rows), rows["Czujnik"]["mute"]), (["Ala", "Czujnik"], True))
        calls = []

        async def favourite(number, *, favorite):
            calls.append((number, favorite))

        self.client.async_set_favorite = favourite
        await self.mesh.async_node("0000beef", "favourite")
        self.assertEqual(calls, [(ALA, True)])
        await self.refused("mt_newer", self.mesh.async_node("0000beef", "ignore"))
        await self.mesh.async_node("0000beef", "remove")
        self.assertEqual(self.inside.sent[-1].remove_by_nodenum, ALA)
        self.assertEqual([row["name"] for row in await self.mesh.async_nodes()], ["Czujnik"])

    async def test_owner_position_and_orders(self):
        await self.mesh.async_owner("SQ3I Dom", "S3I", True, False)
        owner = self.inside.sent[-1].set_owner
        self.assertEqual((owner.long_name, owner.short_name, owner.is_licensed), ("SQ3I Dom", "S3I", True))
        self.assertEqual(self.node.node_name, "SQ3I Dom")
        await self.refused("bad_value", self.mesh.async_owner("Dom", "ŁÓDŹ", False, False))  # 4 litery, 7 bajtów
        await self.refused("bad_value", self.mesh.async_owner("", "D", False, False))
        await self.mesh.async_position({"lat": 52.2, "lon": 18.0, "alt": 100})
        spot = self.inside.sent[-1].set_fixed_position
        self.assertEqual((spot.latitude_i, spot.longitude_i, spot.altitude), (522000000, 180000000, 100))
        self.assertTrue(self.mesh.settings()["values"]["position.fixed_position"])
        await self.refused("bad_value", self.mesh.async_position({"lat": 99, "lon": 0}))
        await self.mesh.async_position(None)
        self.assertTrue(self.inside.sent[-1].remove_fixed_position)
        self.assertEqual(await self.mesh.async_text("ringtone"), "dzwonek")
        await self.mesh.async_text("canned", "Tak|Nie")
        self.assertEqual(self.inside.sent[-1].set_canned_message_module_messages, "Tak|Nie")
        for name, field in (("reboot", "reboot_seconds"), ("forget_nodes", "nodedb_reset"), ("reset", "factory_reset_config")):
            await self.mesh.async_action(name)
            self.assertEqual(self.inside.sent[-1].WhichOneof("payload_variant"), field)

    async def test_info(self):
        info = await self.mesh.async_info()
        self.assertEqual((info["name"], info["key"], info["version"], info["net"]), ("Baza", "a1b2c3d4", "2.7.20", "mt"))
        self.assertEqual((info["nodes"], info["channels"], info["can"]["hasWifi"]), (2, 3, True))


class IntegrationTest(unittest.TestCase):
    """Czy integracja ma nadal wszystko, z czego korzysta czat. Inaczej dowiemy się tu, a nie od użytkownika."""

    def functions(self, name, kind):
        tree = ast.parse((ROOT / "custom_components/meshtastic" / name).read_text())
        found = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == kind)
        return {
            node.name: {arg.arg for arg in [*node.args.args, *node.args.kwonlyargs]}
            for node in found.body
            if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
        }

    def test_functions_and_events(self):
        client = self.functions("api.py", "MeshtasticApiClient")
        for name in (*meshtastic._NEEDED, "metadata", "connection_state", "add_connection_state_listener"):
            self.assertIn(name, client)
        send = {"text", "destination_id", "channel_index", "packet_id", "reply_id"}
        self.assertLessEqual(send | {"want_ack"}, client["send_text"])
        self.assertLessEqual(send | {"on_sent"}, client["send_text_with_ack"])
        channel = {"index", "role", "name", "psk", "uplink_enabled", "downlink_enabled", "position_precision"}
        self.assertLessEqual(channel, client["async_write_channel"])
        self.assertIn("favorite", client["async_set_favorite"])
        # Ignorowania nie ma jeszcze w wydanej wersji. Bez niego czat mówi, że ta integracja tego nie potrafi
        self.assertIn("ignored", client.get("async_set_ignored", {"ignored"}))
        inside = self.functions("aiomeshtastic/interface.py", "MeshInterface")
        self.assertLessEqual({"node", "message", "expect_response"}, inside["send_admin_message_await_response"])
        for name in ("connected_node_local_config", "connected_node_module_config", "_node_database_update"):
            self.assertIn(name, inside)
        source = (ROOT / "custom_components/meshtastic/api.py").read_text()
        for word in ("_text_message", "_text_message_out", "_node_updated", '"reply_id"', '"is_reaction"', '"via_mqtt"', '"hops_away"', '"rx_rssi"'):
            self.assertTrue(word in source, word)
        if "accept_repeat" in client["send_text"]:
            self.assertTrue(meshtastic._REPEATED in source and '"store_forward"' in source)


del Base
if __name__ == "__main__":
    unittest.main()
