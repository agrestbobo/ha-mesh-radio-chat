"""Dziennik zmian ustawień: kto, kiedy i co zmienił, oraz stan sprzed zmiany. Taki sam w każdej sieci.

MeshCore ma własne zestawy (zestawy.py), bo przywraca je po kawałku przez radio. Korzysta stąd z reguł wpisów.
"""

from __future__ import annotations

import time
from typing import Any
import uuid

from homeassistant.helpers.storage import Store

from .const import DOMAIN
from .podstawa import NetworkError, Plain, RadioNode

_KEPT = 10  # zestawów na urządzenie, bez dziennika
SAME = 600  # sekund. Kilka zmian tej samej osoby w tym czasie ma jeden stan sprzed pierwszej z nich


LOGGED = 10  # tyle wpisów dziennika zmian na jedno urządzenie


def note(row: dict[str, Any], what: list[str], known: dict[str, list[Any]] | None) -> None:
    """Dopisz do wpisu, co zmieniono. known = [przed, po] tego, czego nie ma wśród zapisanych ustawień."""
    row["what"] = list(dict.fromkeys([*row.get("what", []), *what, *(known or {})]))
    row["last"] = time.time()
    for name, (before, after) in (known or {}).items():
        row.setdefault("known", {}).setdefault(name, [before, after])[1] = after


def changes(row: dict[str, Any], later: dict[str, Any]) -> list[dict[str, Any]]:
    """Co zmieniono: wartość przed i po. later = stan następny po tym wpisie. Brak obu = nie pokazujemy, np. hasło."""
    found = []
    for name in row.get("what", []):
        before, after = row.get("known", {}).get(name) or (row["values"].get(name), later.get(name))
        if before is None or before != after:  # odrzuconej zmiany nie ma w dzienniku
            found.append({"name": name, "before": before, "after": after})
    return found


def empty(row: dict[str, Any], later: dict[str, Any]) -> bool:
    """Wpis dziennika, po którym nic się nie zmieniło, bo urządzenie odmówiło."""
    return bool(row.get("auto") and row.get("what") and not changes(row, later))


def joins(
    row: dict[str, Any] | None, who: str, what: list[str], known: dict[str, list[Any]] | None = None
) -> bool:
    """Dopisz zmianę do ostatniego stanu „przed zmianą”, jeśli to ciąg dalszy. Wspólne dla wszystkich sieci."""
    now = time.time()
    if not row or not row.get("what") or row.get("by") != who or now - row.get("last", 0) > SAME:
        return False
    note(row, what, known)
    return True


class Diary(Plain):
    """Zestawy i dziennik sieci, w której ustawienia to zwykły słownik. Przywraca je przeglądarka zwykłym zapisem."""

    def __init__(self, node: RadioNode) -> None:
        """Każdy węzeł ma własny plik."""
        super().__init__(node)
        self._store: Store[dict[str, Any]] = Store(
            node._hass, 1, f"{DOMAIN}.{node.net.domain}_{node.entry_id}", private=True
        )
        self._sets: dict[str, list[dict[str, Any]]] = {}

    async def async_start(self) -> None:
        """Wczytaj zestawy ustawień."""
        self._sets = (await self._store.async_load() or {}).get("sets", {})

    def kept_values(self, far: str = "") -> dict[str, Any]:
        """Obecne ustawienia bez haseł i kluczy."""
        raise NotImplementedError

    def _keep(self, far: str, who: str, what: list[str], known: dict[str, list[Any]] | None = None) -> None:
        """Dziennik zmian: stan sprzed zapisu, kto i co zmienił."""
        old = self._sets.get(far, [])
        if joins(next((row for row in old if row.get("auto")), None), who, what, known):
            return
        row = self._snapshot("", far) | {"auto": True, "by": who}
        note(row, what, known)
        gone = [item["id"] for item in old if item.get("auto")][LOGGED - 1 :]
        self._sets[far] = [row, *(item for item in old if item["id"] not in gone)]

    async def async_note(self, who: str, name: str, before: Any, after: Any, far: str = "") -> None:
        """Dopisz do dziennika udaną zmianę spoza zwykłych ustawień: nazwę, pozycję albo kanał."""
        if before == after is not None:
            return
        self._keep(far, who, [], {name: [before, after]})
        await self._store.async_save({"sets": self._sets})

    def _snapshot(self, name: str, far: str) -> dict[str, Any]:
        return {"id": uuid.uuid4().hex[:8], "name": name, "at": time.time(), "values": self.kept_values(far)}

    async def async_sets(self, action: str = "list", ident: str = "", name: str = "", far: str = "") -> list[dict[str, Any]]:
        """Zestawy: lista, zapis obecnych ustawień, zmiana nazwy i usunięcie. Porównuje i przywraca przeglądarka."""
        rows = self._sets.setdefault(far, [])
        name = " ".join(name.split())[:40]
        if action == "add":
            if len([row for row in rows if not row.get("auto")]) >= _KEPT:
                raise NetworkError("set_full")
            if not name:
                raise NetworkError("bad_value", "name")
            new = self._snapshot(name, far)
            if not new["values"]:
                raise NetworkError("mt_read_first")
            rows.insert(0, new)
        elif action == "remove":
            self._sets[far] = [row for row in rows if row["id"] != ident]
        elif action == "rename" and name:
            for row in rows:
                if row["id"] == ident:
                    row["name"] = name
                    for key in ("auto", "by", "what", "last", "known"):
                        row.pop(key, None)
        if action != "list":
            await self._store.async_save({"sets": self._sets})
        rows = self._sets[far]
        later = [self._snapshot("", far)["values"], *(row["values"] for row in rows)]
        return [
            {
                **{key: value for key, value in row.items() if key not in ("what", "last", "known")},
                "changes": changes(row, after) if row.get("auto") else [],
            }
            for row, after in zip(rows, later, strict=False)
            if not empty(row, after)
        ]
