"""Czujka: powiadomienie, gdy wybrany przekaźnik ucichł, i gdy znów się odezwał.

Watch tylko słucha, więc nadaje się do cudzych przekaźników. Guard pyta własny przekaźnik.
"""

from __future__ import annotations

import logging
import math
import time
from typing import TYPE_CHECKING, Any

from .logic import WATCH_HOURS, relay_news
from .podstawa import NetworkError

if TYPE_CHECKING:
    from .chat import Chat, Station

_LOGGER = logging.getLogger(__name__)
_TRIES = 3  # tyle pytań bez odpowiedzi, co 10 minut, zanim przyjdzie powiadomienie
_SAME = 90  # sekund, o tyle może się różnić ta sama chwila startu z dwóch odczytów
_RISE = 0.1  # wolta, o tyle musi się podnieść bateria, żeby ostrzec o niej jeszcze raz
_AGAIN = 3600  # sekund, co tyle pyta przekaźnik, który zamilkł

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

    def name_of(self, key: str) -> str:
        """Nazwa z bazy albo sam klucz."""
        return self._known(key)[0]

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
            if key in settings["guard"]:
                continue  # o tym powie Guard, i to szybciej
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


class Guard:
    """Własny przekaźnik: czat pyta go co kilka godzin i mówi, gdy coś jest nie tak."""

    def __init__(self, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._chat = chat
        # przekaźnik: at, fails, from (pierwsze pytanie bez odpowiedzi), asked, quiet, up (start), boots, low, repeat
        self.rows: dict[str, dict[str, Any]] = {}

    def shown(self, key: str) -> dict[str, Any]:
        """Do działu „Pilnowanie i powiadomienia”."""
        row = self.rows.get(key, {})
        last = self._last(key)
        return {
            "hours": self._chat.settings["guard"].get(key),
            "last": last or None,
            "heard": self._heard(key) or None,
            "quiet": bool(row.get("quiet")),
            "fails": row.get("fails", 0),
            "from": row.get("from"),
            "news": relay_news(self._chat.settings, key),
        }

    def silent(self, station: Station, key: str) -> bool:
        """Czy przekaźnik milczy. Ta sama zasada co przy kafelku w zakładce „Przekaźniki”."""
        row, mute, fails = self.rows.get(key, {}), station.manager.mute.get(key) or 0, station.manager.fails(key)
        if row.get("quiet"):
            return self._heard(key) <= (mute or row.get("from") or 0)
        return fails >= 3 and self._heard(key) <= mute

    def _heard(self, key: str) -> float:
        """Ostatni advert. Baza zapisuje go rzadko, więc liczy się też to, co węzeł wie teraz."""
        book = [row[1] for full, row in self._chat.book.heard.items() if full.startswith(key)]
        nodes = [
            min(time.time(), moment)  # zegar nadawcy bywa z przyszłości
            for station in self._chat.stations.values()
            for full, moment in station.node.seen.items()
            if full.startswith(key)
        ]
        return max([*book, *nodes], default=0)

    def _last(self, key: str) -> float:
        """Kiedy ostatnio dał znak życia: odpowiedział albo ogłosił się w sieci."""
        return max(self.rows.get(key, {}).get("at", 0), self._heard(key))

    def restarted(self, key: str) -> None:
        """Restart na polecenie z czatu, więc bez powiadomienia."""
        self.rows.setdefault(key, {})["up"] = time.time()

    def answered(self, station: Station, key: str) -> None:
        """Przyszedł stan przekaźnika. Z czasu działania widać też restart."""
        row = self.rows.setdefault(key, {})
        row.update(at=time.time(), fails=0)
        row.pop("from", None)
        status = station.manager.status(key)
        started = station.manager.started(key)
        if started is not None:
            before, row["up"] = row.get("up"), started
            if before is not None and started > before + _SAME:
                row["boots"] = [*(moment for moment in row.get("boots", []) if started - moment < _DAY), started]
                self._chat.async_relay_news(station, key, "boot", len(row["boots"]))
            if self._chat.clocks.async_boot(station, key, started):
                self._chat.clocks.async_follow(station, key)
        if key in self._chat.settings.get("mains", []):
            row.pop("low", None)  # bez baterii to napięcie zasilania
            return
        volts, limit = (status.get("bat") or 0) / 1000, relay_news(self._chat.settings, key)["battery"]
        if volts and limit:
            if volts < limit and not row.get("low"):
                row["low"] = True
                self._chat.async_relay_news(station, key, "battery", volts)
            elif volts > limit + _RISE:
                row.pop("low", None)

    async def async_tick(self, now: float) -> list[tuple[str, float | None]]:
        """Co 10 minut. Zwraca nazwę i chwilę ostatniego znaku życia, a po powrocie None."""
        chosen, news, done = self._chat.settings["guard"], [], set()
        self.rows = {key: row for key, row in self.rows.items() if key in chosen}
        for station in self._chat.stations.values():
            if not chosen or not station.node.online:
                continue
            for relay in station.manager.relays():
                key = relay["key"]
                if key not in chosen or key in done or not self._chat.is_through(station, key):
                    continue
                if station.manager.trying(key):
                    continue
                done.add(key)
                row = self.rows.setdefault(key, {})
                if row.get("fails") and self._heard(key) > row.get("from", now):
                    row["fails"] = 0  # ogłosił się już po pierwszym pytaniu bez odpowiedzi, więc działa
                    row.pop("from", None)
                if self._due(key, row, chosen[key], now):
                    await self._ask(station, key, row, now)
                last, told = self._last(key), relay_news(self._chat.settings, key)["quiet"]
                if row.get("quiet") and last > row["quiet"]:
                    row["quiet"] = 0
                    news += [(relay["name"], None)] if told else []
                elif not row.get("quiet") and row.get("fails", 0) >= _TRIES:
                    row["quiet"] = now
                    news += [(relay["name"], last)] if told else []
                if not row.get("quiet") and not row.get("fails"):
                    await self._forwarding(station, key, row, now)
        return news

    async def _forwarding(self, station: Station, key: str, row: dict[str, Any], now: float) -> None:
        """Raz na dobę: czy przekaźnik podaje dalej wiadomości."""
        if not relay_news(self._chat.settings, key)["repeat"] or now - row.get("repeat", 0) < _DAY:
            return
        row["repeat"] = now
        try:
            if await station.manager.async_relay_ask(key, "repeat") == "off":
                self._chat.async_relay_news(station, key, "repeat", 0)
        except NetworkError as err:
            _LOGGER.debug("Przekazywanie %s: %s", key, err.code)

    def _due(self, key: str, row: dict[str, Any], hours: int, now: float) -> bool:
        """Czy pora zapytać. Kto odezwał się sam, tego nie trzeba pytać."""
        if row.get("quiet"):
            return now - row.get("asked", 0) >= _AGAIN
        return bool(row.get("fails")) or now - self._last(key) >= hours * 3600

    async def _ask(self, station: Station, key: str, row: dict[str, Any], now: float) -> None:
        row["asked"] = now
        try:
            try:
                await station.manager.async_relay_status(key, 1)
            except NetworkError as err:
                # Tylko cisza przekaźnika coś znaczy. Kłopot z własnym węzłem to co innego
                if err.code != "no_reply" or not station.node.online:
                    raise
                row["fails"] = row.get("fails", 0) + 1
                row.setdefault("from", now)
                if row["fails"] != _TRIES or not station.manager.has_way(key):
                    raise
                # Przekaźnik mógł zmienić miejsce, a pytania idą starą drogą
                await station.manager.async_relay_forget_way(key)
                await station.manager.async_relay_status(key, 1)
        except NetworkError as err:
            _LOGGER.debug("Pilnowanie %s: %s", key, err.code)
        else:
            self.answered(station, key)
