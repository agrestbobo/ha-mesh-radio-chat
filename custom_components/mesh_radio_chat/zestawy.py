"""Zestawy ustawień: zapis z nazwą, porównanie i przywracanie. Bez kluczy, haseł, kanałów i kontaktów."""

from __future__ import annotations

from collections.abc import Callable
import secrets
import time
from typing import TYPE_CHECKING, Any

from .dziennik import LOGGED, changes, empty, joins, note
from .nastawy import RELAY_SETTINGS, same_value
from .podstawa import NetworkError

if TYPE_CHECKING:
    from .wezel import Nodes

KEPT = 10  # zestawów na jedno urządzenie, bez zapisanego samoczynnie
_NAME = 40
_LOOK = "radio"  # tylko do podglądu, bo zła wartość odcina od urządzenia
_NODE = ("name", "tx", "share", "auto", "region", "hash", "acks", "telemetry_base", "telemetry_loc", "telemetry_env")
_REGION = "region:"


def _late(name: str, value: Any) -> int:
    """Kolejność: moc na końcu, bo po niej przekaźnik może już nie słyszeć."""
    if name == "tx":
        return 4
    if name == "repeat":
        return 3
    if name in ("region.home", "region.default"):
        return 2
    return 1 if name.startswith(_REGION) else 0


def _same(name: str, one: Any, two: Any) -> bool:
    if isinstance(one, str) and isinstance(two, str) and name in RELAY_SETTINGS:
        return same_value(name, one, two)
    if name == "position" and one and two:
        return all(abs(float(a) - float(b)) < 0.0001 for a, b in zip(one, two, strict=True))
    return bool(one == two)


class Sets:
    """Zestawy jednego węzła i jego przekaźników. Klucz „” to sam węzeł."""

    def __init__(self, nodes: Nodes) -> None:
        """Zacznij od pustej listy."""
        self._nodes = nodes
        self.rows: dict[str, list[dict[str, Any]]] = {}
        self.left: dict[str, dict[str, Any]] = {}  # przerwane przywracanie

    def load(self, data: dict[str, Any]) -> None:
        """Z pliku węzła."""
        self.rows, self.left = data.get("rows") or {}, data.get("left") or {}

    def data(self) -> dict[str, Any]:
        """Do zapisu."""
        return {"rows": self.rows, "left": self.left}

    async def _now(self, key: str, antenna: Any) -> dict[str, Any]:
        """Obecne ustawienia."""
        extra = {"antenna": antenna} if antenna else {}
        if key:
            regions = {f"{_REGION}{row['name']}": "on" if row["on"] else "off" for row in self._nodes.regions(key)}
            return {**self._nodes.settings(key), **regions, **extra}
        info = await self._nodes.async_info()
        values = {name: info[name] for name in _NODE if info.get(name) is not None}
        if info.get("lat") is not None and info.get("lon") is not None:
            values["position"] = [info["lat"], info["lon"]]
        if None not in info["radio"]:
            values[_LOOK] = info["radio"]
        return {**values, **extra}

    @staticmethod
    def _diff(now: dict[str, Any], then: dict[str, Any]) -> list[dict[str, Any]]:
        """Co się różni. Ustawienie, którego urządzenie dziś nie podaje, pomijamy."""
        full = any(name.startswith(_REGION) for name in now)
        names = [name for name in then if name in now or (full and name.startswith(_REGION)) or name == "antenna"]
        if any(name.startswith(_REGION) for name in then):
            names += [name for name in now if name.startswith(_REGION) and name not in then]
        rows = [
            {"name": name, "now": now.get(name), "then": then.get(name)}
            for name in names
            if name != _LOOK and not _same(name, now.get(name), then.get(name))
        ]
        return sorted(rows, key=lambda row: _late(row["name"], row["then"]))

    async def async_listed(self, key: str, antenna: Any = None) -> dict[str, Any]:
        """Do działu „Zestawy ustawień”."""
        now = await self._now(key, antenna)
        rows = self.rows.get(key, [])
        # Bez żadnego zestawu zostaje samo „teraz”, więc listy mają różną długość
        later = [*(row["values"] for row in rows[1:]), now]
        return {
            "rows": [
                {
                    **{name: row[name] for name in ("id", "name", "at", "auto")},
                    "by": row.get("by", ""),
                    "changes": changes(row, after) if row["auto"] else [],
                    "diff": self._diff(now, row["values"]),
                    "radio": row["values"].get(_LOOK),
                }
                for row, after in zip(rows, later, strict=False)
                if not empty(row, after)
            ],
            "left": self.left.get(key),
            "stale": self._nodes.missing(key) if key else [],
        }

    def _find(self, key: str, ident: str) -> dict[str, Any]:
        found = next((row for row in self.rows.get(key, []) if row["id"] == ident), None)
        if found is None:
            raise NetworkError("bad_value")
        return found

    def _name(self, key: str, name: str, own: str = "") -> str:
        name = " ".join(name.split())[:_NAME]
        if not name or any(
            row["name"] == name and row["id"] != own and not row["auto"] for row in self.rows.get(key, [])
        ):
            raise NetworkError("set_name")
        return name

    async def async_add(self, key: str, name: str, antenna: Any, progress: Callable[[], None], auto: str = "") -> None:
        """Zapisz obecne ustawienia. Przekaźnik jest najpierw odczytany w całości."""
        rows = self.rows.setdefault(key, [])
        if not auto:
            name = self._name(key, name)
            if len([row for row in rows if not row["auto"]]) >= KEPT:
                raise NetworkError("set_full")
        if key and not auto:
            for part in self._nodes.missing(key):
                await self._nodes.async_relay_read(key, progress, part, True)
            if self._nodes.missing(key):
                raise NetworkError("set_partial")
        row = {"id": secrets.token_hex(4), "name": auto or name, "at": time.time(), "auto": bool(auto)}
        row["values"] = await self._now(key, antenna)
        if key:
            row["parents"] = self._nodes.parents(key)
        if auto:
            for old in [old for old in rows if old["auto"]][: -LOGGED + 1]:
                rows.remove(old)
        rows.append(row)
        await self._nodes.async_save()

    async def async_before(
        self, key: str, who: str, what: list[str], antenna: Any, name: str, known: dict[str, list[Any]] | None = None
    ) -> None:
        """Odłóż stan sprzed zmiany, z tego, co już wiadomo. Przekaźnika o nic nie pyta, więc nic nie nadaje."""
        rows = self.rows.setdefault(key, [])
        if joins(next((row for row in reversed(rows) if row["auto"]), None), who, what, known):
            await self._nodes.async_save()
            return
        old = list(rows)
        try:
            await self.async_add(key, "", antenna, lambda: None, name)
        except NetworkError:
            return  # brak odpowiedzi węzła pokaże sama zmiana
        row = rows[-1]
        if row["values"]:
            row["by"] = who
            note(row, what, known)
        else:
            rows[:] = old  # nic o przekaźniku nie wiadomo, więc poprzedni stan zostaje
        await self._nodes.async_save()

    async def async_rename(self, key: str, ident: str, name: str) -> None:
        """Zmień nazwę. Zestaw zapisany samoczynnie staje się wtedy zwykłym."""
        row = self._find(key, ident)
        row |= {"name": self._name(key, name, ident), "auto": False}
        for extra in ("by", "what", "last", "known"):
            row.pop(extra, None)
        await self._nodes.async_save()

    async def async_remove(self, key: str, ident: str) -> None:
        """Usuń zestaw."""
        self.rows[key].remove(self._find(key, ident))
        await self._nodes.async_save()

    def antenna(self, key: str, ident: str) -> dict[str, Any]:
        """Antena z zestawu. Trzyma ją czat, a nie urządzenie."""
        return self._find(key, ident)["values"].get("antenna") or {}

    async def async_restore(
        self,
        key: str,
        ident: str,
        names: list[str],
        antenna: Any,
        progress: Callable[[], None],
        auto: str,
        who: str = "",
    ) -> None:
        """Wyślij wybrane różnice. antenna = ta sprzed przywracania."""
        row = self._find(key, ident)
        diff = [item for item in self._diff(await self._now(key, antenna), row["values"]) if item["name"] in names]
        if not diff:
            raise NetworkError("bad_value")
        items = [[item["name"], item["then"]] for item in diff if item["name"] != "antenna"]
        await self.async_add(key, "", antenna, progress, auto)
        self.rows[key][-1] |= {"by": who, "what": [item["name"] for item in diff], "last": 0}
        self.left[key] = {"set": row["name"], "items": items, "total": len(items), "bad": []}
        self.left[key]["parents"] = row.get("parents") or {}
        await self.async_finish(key, progress)

    async def async_finish(self, key: str, progress: Callable[[], None]) -> None:
        """Dokończ przywracanie. Po każdej zmianie zapis, żeby po przerwie było wiadomo, czego brakuje."""
        left = self.left.get(key)
        if not left:
            return
        try:
            while left["items"]:
                name, value = left["items"][0]
                try:
                    await self._put(key, name, value, left.get("parents") or {})
                except NetworkError as err:
                    if err.code in ("no_reply", "unsure", "node_silent", "no_node", "traffic_policy", "failed"):
                        raise
                    left["bad"].append(name)  # urządzenie odmówiło, więc ponawianie nic nie da
                left["items"].pop(0)
                progress()
            if not left["bad"]:
                del self.left[key]
        finally:
            await self._nodes.async_save()

    async def async_drop(self, key: str) -> None:
        """Nie kończ przywracania."""
        self.left.pop(key, None)
        await self._nodes.async_save()

    async def _put(self, key: str, name: str, value: Any, parents: dict[str, str]) -> None:
        if not key:
            await self._nodes.async_set(name, {"lat": value[0], "lon": value[1]} if name == "position" else value)
        elif name.startswith(_REGION):
            region = name.removeprefix(_REGION)
            known = [row["name"] for row in self._nodes.regions(key)]
            if value is None:
                await self._nodes.async_relay_region(key, region, "remove")
                return
            if region not in known:
                above = parents.get(region, "")
                await self._nodes.async_relay_region(key, region, "add", above if above in known else "")
            await self._nodes.async_relay_region(key, region, value)
        else:
            if (await self._nodes.async_relay_set(key, name, value))["state"] == "other":
                raise NetworkError("not_saved")
