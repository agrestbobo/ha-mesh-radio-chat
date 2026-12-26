"""Czujka: powiadomienie, gdy wybrany przekaźnik ucichł, i gdy znów się odezwał."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Any

from .logic import WATCH_HOURS

if TYPE_CHECKING:
    from .chat import Chat

_GAP = 1800  # sekund. Po takiej przerwie w nasłuchu cisza liczy się od nowa
_DAY = 86400
_KEPT = 30  # dni, z których czat podpowiada czas
_ENOUGH = 3  # tyle dób nasłuchu i tyle przerw trzeba, żeby coś podpowiedzieć


class Watch:
    """Kiedy ostatnio słychać było każdy z pilnowanych przekaźników."""

    def __init__(self, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._chat = chat
        self.data: dict[str, Any] = {"alive": 0, "rows": {}}

    def heard(self, codes: list[str], now: float) -> None:
        """Przekaźnik podał dalej czyjąś wiadomość, więc działa."""
        for code in codes:
            # Krótki skrót mógłby należeć do kogoś innego
            key = self._chat.book.only(code) if len(code) >= 4 else None
            if key and (row := self.data["rows"].get(key[:12])) is not None:
                row["t"] = now

    def _known(self, key: str) -> tuple[str, float]:
        """Nazwa i chwila ostatniego advertu."""
        for full, row in self._chat.book.heard.items():
            if full.startswith(key):
                return row[0], row[1]
        return next((name for full, name in self._chat.book.map.items() if full.startswith(key)), key), 0

    def _last(self, key: str) -> float:
        return max(self._known(key)[1], self.data["rows"].get(key, {}).get("t", 0))

    def check(self, now: float) -> list[tuple[str, int | None]]:
        """Co się zmieniło: nazwa i czas, po którym ucichł, albo None po powrocie.

        Bez działającego węzła nic nie wiadomo.
        """
        if not any(station.node.online for station in self._chat.stations.values()):
            return []
        rows, settings = self.data["rows"], self._chat.settings
        fresh = now - self.data["alive"] > _GAP
        self.data["alive"] = now
        for key in [key for key in rows if key not in settings["watch"]]:
            del rows[key]
        changed = []
        for key, hours in settings["watch"].items():
            row = rows.setdefault(key, {"from": now})
            if fresh:
                row["from"] = now
                row.pop("seen", None)
            last = self._last(key)
            self._count(row, last, now)
            silence, limit = now - last, hours * 3600
            if row.get("quiet") and silence <= limit:
                row["quiet"] = False
                changed.append((self._known(key)[0], None))
            elif not row.get("quiet") and min(silence, now - row["from"]) > limit:
                row["quiet"] = True
                changed.append((self._known(key)[0], hours))
        return changed

    @staticmethod
    def _count(row: dict[str, Any], last: float, now: float) -> None:
        """Zapisz długość przerwy: na każdy dzień liczba, suma i najdłuższa, w godzinach."""
        if last < row["from"]:
            return  # wtedy nie było nasłuchu, więc nie wiadomo, ile trwała
        seen, row["seen"] = row.get("seen", last), last
        days = row.setdefault("days", {})
        today = int(now // _DAY)
        if last > seen:
            gap = (last - seen) / 3600
            count, total, longest = days.get(str(today), (0, 0, 0))
            days[str(today)] = [count + 1, round(total + gap, 2), round(max(longest, gap), 2)]
        for day in [day for day in days if int(day) <= today - _KEPT]:
            del days[day]

    @staticmethod
    def _advice(row: dict[str, Any]) -> dict[str, Any]:
        """Jak często go słychać i jaki czas z tego wynika: najdłuższa przerwa i ćwierć zapasu."""
        days = list(row.get("days", {}).values())
        count, total = sum(day[0] for day in days), sum(day[1] for day in days)
        if count < _ENOUGH or total < _ENOUGH * 24:
            return {}
        longest = max(day[2] for day in days)
        low, high = WATCH_HOURS
        fit = max(low, min(high, math.ceil(longest * 1.25 / 2) * 2))
        return {"usual": round(total / count, 1), "longest": round(longest, 1), "fit": fit}

    def listed(self) -> list[dict[str, Any]]:
        """Do panelu."""
        return [
            {
                "key": key,
                "name": self._known(key)[0],
                "heard": self._last(key) or None,
                "quiet": bool(self.data["rows"].get(key, {}).get("quiet")),
                "hours": hours,
                **self._advice(self.data["rows"].get(key, {})),
            }
            for key, hours in self._chat.settings["watch"].items()
        ]
