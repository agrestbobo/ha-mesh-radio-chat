"""Jedne drzwi do radia. Każda wiadomość czatu, bota i próby wychodzi tędy, osobno dla każdego węzła.

Tu stanie kolejka z priorytetami. Dziś wiadomości na kanały idą po prostu po kolei, a prywatne od razu,
bo dwóch stanów wysyłki prywatnej nie da się pomylić.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

KINDS = ("person", "bot", "trial", "retry")  # kto nadaje: człowiek, bot, próba zasięgu, ponowienie prywatnej


def kind_of(author: dict[str, object]) -> str:
    """Skąd jest wiadomość, z opisu jej autora."""
    return "bot" if author.get("b") else "trial" if author.get("tr") else "person"


class Gate:
    """Kolej do nadawania przez jeden węzeł."""

    def __init__(self) -> None:
        """Nikt jeszcze nie nadaje."""
        self._lock = asyncio.Lock()
        self.now: list[str] = []  # kto nadaje w tej chwili

    @asynccontextmanager
    async def turn(self, kind: str, alone: bool = True) -> AsyncIterator[None]:
        """Poczekaj na swoją kolej i nadaj. alone=False: bez czekania na innych."""
        if kind not in KINDS:
            raise ValueError(kind)
        if alone:
            await self._lock.acquire()
        self.now.append(kind)
        try:
            yield
        finally:
            self.now.remove(kind)
            if alone:
                self._lock.release()
