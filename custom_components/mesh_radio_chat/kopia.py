"""Czy kopia węzła zrobiona w aplikacji MeshCore jest aktualna i czy jest klucz przekaźnika.

Czat nie robi kopii i nie zna tajnych kluczy. Pamięta tylko, jak węzeł wyglądał w dniu kopii.
"""

from __future__ import annotations

import time
from typing import Any

from .meshcore import MeshCore, NetworkError


class Backups:
    """Daty kopii jednego węzła i jego przekaźników."""

    def __init__(self, node: MeshCore) -> None:
        """Na start brak informacji o kopii."""
        self._node = node
        self.node: dict[str, Any] = {}
        self.keys: dict[str, dict[str, Any]] = {}

    def load(self, data: dict[str, Any]) -> None:
        """Z pliku węzła. Nowy klucz węzła to nowy plik, czyli kopii znów nie ma."""
        self.node, self.keys = data.get("node") or {}, data.get("keys") or {}

    def data(self) -> dict[str, Any]:
        """Do zapisu."""
        return {"node": self.node, "keys": self.keys}

    def _people(self) -> dict[str, str]:
        return {person["key"]: person["name"] for person in self._node.people() if person["added"]}

    def done(self) -> None:
        """Kopia zrobiona dzisiaj: zapamiętaj, co w niej jest."""
        # Bez połączenia lista kanałów bywa niepełna
        if not self._node.online or not self._node.channels or not self._node.own:
            raise NetworkError("node_down", self._node.node_name)
        self.node |= {
            "at": time.time(),
            "channels": sorted(self._node.channels),
            "people": sorted(self._people()),
            "own": dict(self._node.own),
        }

    def key_done(self, key: str) -> None:
        """Klucz prywatny przekaźnika jest zapisany."""
        self.keys.setdefault(key, {})["at"] = time.time()

    def remind(self, on: bool, key: str | None = None) -> None:
        """Czy przypominać na czerwono."""
        (self.node if key is None else self.keys.setdefault(key, {}))["remind"] = on

    def shown(self) -> dict[str, Any]:
        """Stan kopii węzła."""
        saved = self.node
        row: dict[str, Any] = {"at": saved.get("at"), "remind": saved.get("remind", True)}
        if not row["at"]:
            return row | {"due": True, "channels": [], "changed": [], "people": []}
        row["channels"] = [name for name in self._node.channels if name not in saved["channels"]]
        # Tylko to, co węzeł już podał. Zaraz po starcie jeszcze nic nie wiadomo
        row["changed"] = [name for name, value in self._node.own.items() if value != saved["own"].get(name)]
        row["people"] = [name for key, name in self._people().items() if key not in saved["people"]]
        return row | {"due": bool(row["channels"] or row["changed"])}

    def key_shown(self, key: str) -> dict[str, Any]:
        """Stan klucza przekaźnika."""
        saved = self.keys.get(key, {})
        return {"at": saved.get("at"), "remind": saved.get("remind", True), "due": not saved.get("at")}
