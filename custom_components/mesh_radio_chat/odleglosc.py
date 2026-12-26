"""Przybliżona odległość do nadawcy: po kolei między przekaźnikami albo w linii prostej."""

from __future__ import annotations

import math
from typing import Any

MODES = ("auto", "route", "line")
_LONG = 70  # km. Skrót jednobajtowy pasuje do wielu przekaźników, więc dłuższy skok to raczej pomyłka
type Place = tuple[float, float]


def place(item: dict[str, Any] | None) -> Place | None:
    """Położenie z advertu. Zera oznaczają, że nadawca go nie podaje."""
    try:
        lat, lon = float(item["adv_lat"]), float(item["adv_lon"])  # type: ignore[index]
    except (KeyError, TypeError, ValueError):
        return None
    return (lat, lon) if (lat or lon) and abs(lat) <= 90 and abs(lon) <= 180 else None


def km(one: Place, two: Place) -> float:
    """Odległość po powierzchni Ziemi."""
    a, b = math.radians(one[0]), math.radians(two[0])
    turn = math.sin((b - a) / 2) ** 2 + math.cos(a) * math.cos(b) * math.sin(math.radians(two[1] - one[1]) / 2) ** 2
    return 12742 * math.asin(math.sqrt(min(1, turn)))


def _length(points: list[Place | None]) -> float:
    known = [spot for spot in points if spot]
    return sum(km(one, two) for one, two in zip(known, known[1:], strict=False))


def _sure(sender: Place | None, codes: list[str], places: list[Place | None], me: Place | None) -> list[Place | None]:
    """Usuń krótkie skróty, które wypadły daleko od obu sąsiadów, zaczynając od najbardziej podejrzanego."""
    points = [sender, *places, me]

    def far(i: int) -> bool:
        before = next((j for j in range(i - 1, -1, -1) if points[j]), None)
        after = next((j for j in range(i + 1, len(points)) if points[j]), None)
        near = [j for j in (before, after) if j is not None]
        # Nieznane przekaźniki pomiędzy tłumaczą dłuższy skok
        return bool(near) and all(km(points[i], points[j]) > _LONG * abs(i - j) for j in near)  # type: ignore[arg-type]

    while wrong := [i for i, code in enumerate(codes, 1) if len(code) == 2 and points[i] and far(i)]:
        worst = min(wrong, key=lambda i: _length([*points[:i], *points[i + 1 :]]))
        points[worst] = None
    return points[1:-1]


def measure(
    mode: str, sender: Place | None, codes: list[str], places: list[Place | None], me: Place | None
) -> tuple[str, float] | None:
    """Jak policzono i ile kilometrów: „route”, „least” (brakuje części trasy) albo „line”."""
    relays = _sure(sender, codes, places, me)
    if mode != "line" and any(relays):
        points = [spot for spot in (sender, *relays, me) if spot]
        if len(points) > 1:
            return ("route" if all(relays) and me else "least"), _length([sender, *relays, me])
    # Bez położenia nadawcy najbliżej niego jest pierwszy przekaźnik. Bez przekaźników prosta to cała trasa
    start = sender or (relays[0] if relays else None)
    if start and me and (mode != "route" or not codes and sender):
        return "line", km(start, me)
    return None


def text(found: tuple[str, float] | None, polish: bool) -> str:
    """Do odpowiedzi bota. Bez dokładności, której nie ma."""
    if found is None:
        return ""
    kind, value = found
    if kind == "least":
        number = math.floor(value)
        if number < 1:
            return ""
        return f"co najmniej {number} km trasą" if polish else f"at least {number} km along the route"
    number = f"ok. {round(value)} km" if polish else f"about {round(value)} km"
    if value < 1:
        number = "poniżej 1 km" if polish else "under 1 km"
    if kind == "route":
        return f"{number} trasą" if polish else f"{number} along the route"
    return f"{number} w linii prostej" if polish else f"{number} in a straight line"
