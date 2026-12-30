"""Siła odbioru najczęściej słyszanych przekaźników, średnie z godzin (7 dni) i z kwadransów (doba)."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

KEEP_HOURS = 7 * 24
_STEP = 900  # sekund, dokładność ostatniej doby
_FINE = 25 * 4  # kwadransów


class Radio:
    """Sumy SNR według przekaźnika i godziny."""

    def __init__(self) -> None:
        """Zacznij od zera."""
        self.data: dict[str, dict[str, list[float]]] = {}
        self.fine: dict[str, dict[str, list[float]]] = {}  # to samo z kwadransów
        self.last: dict[str, float] = {}  # kiedy ostatnio słyszany

    def add(self, event: dict[str, Any], now: float) -> bool:
        """Policz jeden odebrany pakiet."""
        packet = event.get("payload")
        if not str(event.get("event_type")).endswith("RX_LOG_DATA") or not isinstance(packet, dict):
            return False
        width, path, snr = packet.get("path_hash_size") or 1, packet.get("path"), packet.get("snr")
        # Skrót jednobajtowy pasuje do wielu przekaźników, więc nic nie mówi
        if width < 2 or not path or not packet.get("path_len") or not isinstance(snr, int | float):
            return False
        if "FLOOD" not in str(packet.get("route_typename")):
            return False
        relay = str(path)[-2 * width :][:4].lower()
        for table, size in ((self.data, 3600), (self.fine, _STEP)):
            cell = table.setdefault(relay, {}).setdefault(str(int(now // size)), [0, 0])
            cell[0], cell[1] = round(cell[0] + snr, 2), cell[1] + 1
        self.last[relay] = now
        return True

    def load(self, data: dict[str, Any], more: dict[str, Any]) -> None:
        """Z zapisanej historii. Przed wersją 0.23 były same godziny."""
        self.data, self.fine, self.last = data, more.get("fine") or {}, more.get("last") or {}

    def trim(self, now: float) -> None:
        """Zostaw 7 dni, a kwadransów dobę."""

        def fresh(table: dict[str, dict[str, list[float]]], oldest: float) -> dict[str, dict[str, list[float]]]:
            return {
                relay: kept
                for relay, cells in table.items()
                if (kept := {at: cell for at, cell in cells.items() if int(at) > oldest})
            }

        self.data = fresh(self.data, now // 3600 - KEEP_HOURS)
        self.fine = fresh(self.fine, now // _STEP - _FINE)
        self.last = {relay: at for relay, at in self.last.items() if relay in self.data}

    def average(self, code: str, now: float, hours: int) -> float | None:
        """Średni SNR przekaźnika z ostatnich godzin."""
        first = now // 3600 - hours
        cells = [cell for hour, cell in self.data.get(code[:4], {}).items() if int(hour) > first]
        packets = sum(cell[1] for cell in cells)
        return round(sum(cell[0] for cell in cells) / packets, 1) if packets else None

    def top(self, name_of: Callable[[str], str], now: float, hours: int, count: int = 5) -> list[dict[str, Any]]:
        """Najczęściej słyszane: nazwa, średnia, kiedy ostatnio i punkty [środek przedziału, SNR, sekundy]."""
        first = now // 3600 - hours
        rows = []
        for relay, cells in self.data.items():
            chosen = {int(hour): cell for hour, cell in cells.items() if int(hour) > first}
            packets = sum(cell[1] for cell in chosen.values())
            if packets:
                rows.append(
                    {
                        "name": name_of(relay),
                        "packets": packets,
                        "snr": round(sum(cell[0] for cell in chosen.values()) / packets, 1),
                        "last": self.last.get(relay) or max(chosen) * 3600 + 1800,
                        "points": self._points(relay, chosen, now, hours),
                    }
                )
        return sorted(rows, key=lambda row: -row["packets"])[:count]

    def _points(self, relay: str, hours: dict[int, list[float]], now: float, span: int) -> list[list[float]]:
        """Doba z kwadransów. Godziny sprzed ich zapisywania zostają średnimi z całej godziny."""
        fine = {}
        if span <= 24:
            first = int((now - span * 3600) // _STEP)
            fine = {int(at): cell for at, cell in self.fine.get(relay, {}).items() if int(at) > first}
        known = {at * _STEP // 3600 for at in fine}
        rows = [[at * _STEP + _STEP / 2, cell, _STEP] for at, cell in fine.items()]
        rows += [[hour * 3600 + 1800, cell, 3600] for hour, cell in hours.items() if hour not in known]
        return [
            [min(at, now), round(cell[0] / cell[1], 1), size] for at, cell, size in sorted(rows, key=lambda r: r[0])
        ]
