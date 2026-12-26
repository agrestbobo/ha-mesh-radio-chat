"""Czujka: powiadomienie, gdy wybrany przekaźnik ucichł, i gdy znów się odezwał."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .chat import Chat

_GAP = 1800  # sekund. Po takiej przerwie w nasłuchu cisza liczy się od nowa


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

    def check(self, now: float) -> list[tuple[str, bool]]:
        """Co się zmieniło: nazwa i czy ucichł. Bez działającego węzła nic nie wiadomo."""
        if not any(station.node.online for station in self._chat.stations.values()):
            return []
        rows, settings = self.data["rows"], self._chat.settings
        fresh = now - self.data["alive"] > _GAP
        self.data["alive"] = now
        for key in [key for key in rows if key not in settings["watch"]]:
            del rows[key]
        changed = []
        for key in settings["watch"]:
            row = rows.setdefault(key, {"from": now})
            if fresh:
                row["from"] = now
            silence = now - self._last(key)
            limit = settings["watch_hours"] * 3600
            if row.get("quiet") and silence <= limit:
                row["quiet"] = False
                changed.append((self._known(key)[0], False))
            elif not row.get("quiet") and min(silence, now - row["from"]) > limit:
                row["quiet"] = True
                changed.append((self._known(key)[0], True))
        return changed

    def listed(self) -> list[dict[str, Any]]:
        """Do panelu."""
        return [
            {
                "key": key,
                "name": self._known(key)[0],
                "heard": self._last(key) or None,
                "quiet": bool(self.data["rows"].get(key, {}).get("quiet")),
            }
            for key in self._chat.settings["watch"]
        ]
