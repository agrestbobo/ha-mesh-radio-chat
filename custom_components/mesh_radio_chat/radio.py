"""Siła odbioru najczęściej słyszanych przekaźników, średnie godzinowe z 7 dni."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

KEEP_HOURS = 7 * 24


class Radio:
    """Sumy SNR według przekaźnika i godziny."""

    def __init__(self) -> None:
        """Zacznij od zera."""
        self.data: dict[str, dict[str, list[float]]] = {}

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
        relay, hour = str(path)[-2 * width :][:4].lower(), str(int(now // 3600))
        cell = self.data.setdefault(relay, {}).setdefault(hour, [0, 0])
        cell[0], cell[1] = round(cell[0] + snr, 2), cell[1] + 1
        return True

    def trim(self, now: float) -> None:
        """Zostaw 7 dni."""
        oldest = now // 3600 - KEEP_HOURS
        self.data = {
            relay: kept
            for relay, hours in self.data.items()
            if (kept := {hour: cell for hour, cell in hours.items() if int(hour) > oldest})
        }

    def average(self, code: str, now: float, hours: int) -> float | None:
        """Średni SNR przekaźnika z ostatnich godzin."""
        first = now // 3600 - hours
        cells = [cell for hour, cell in self.data.get(code[:4], {}).items() if int(hour) > first]
        packets = sum(cell[1] for cell in cells)
        return round(sum(cell[0] for cell in cells) / packets, 1) if packets else None

    def top(self, name_of: Callable[[str], str], now: float, hours: int, count: int = 5) -> list[dict[str, Any]]:
        """Najczęściej słyszane: nazwa, średnia i punkty [godzina, SNR]."""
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
                        "points": [[hour * 3600, round(c[0] / c[1], 1)] for hour, c in sorted(chosen.items())],
                    }
                )
        return sorted(rows, key=lambda row: -row["packets"])[:count]
