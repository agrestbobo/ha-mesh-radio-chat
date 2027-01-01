"""Kolejka nadawania: kto pierwszy, gdy kilka wiadomości czeka na jeden węzeł, i nadawanie za inne integracje.

Ten plik nie zna czatu. Dostaje od niego funkcje (Radio) i mógłby stać się osobną integracją.
Opis dla autorów innych integracji: docs/kolejka.md.
"""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
import logging
import re
import time
from typing import TYPE_CHECKING, Any
import uuid

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

# Rodzaje wiadomości samego czatu, od najważniejszej. Kolejność zmienia administrator
OWN = ("direct", "channel", "bot", "trial", "forward")
AUTOMATION = "automation"  # akcja bez podanego źródła
GAP = 8  # sekund ciszy na węźle przed wiadomością, której nie pisał człowiek ani bot
EXPIRES = (30, 86400, 600)  # najkrócej, najdłużej i zwykle
KEEP = 50  # tyle czeka najwyżej z jednego źródła
MODES = ("all", "next")  # wszędzie albo w następnym miejscu, gdy poprzednie nie potwierdzi
LIMIT = 20  # na godzinę, dopóki administrator nie zmieni
_KIND = re.compile(r"[a-z0-9_]{1,40}:[a-z0-9_]{1,40}")
_POLL = 5  # sekund między próbami, gdy żaden węzeł nie działa
_CONFIRM = 300  # sekund. Dłużej na potwierdzenie nie czekamy
FINAL = ("delivered", "unconfirmed", "failed", "expired", "cancelled")
EVENT = "mesh_radio_chat_delivery"


class Late(Exception):
    """Termin minął, zanim przyszła kolej."""


def kind_of(author: dict[str, Any], direct: bool) -> str:
    """Rodzaj wiadomości z opisu jej autora."""
    if kind := author.get("ex"):
        return str(kind)
    own = {"b": "bot", "tr": "trial", "fw": "forward"}
    return next((kind for key, kind in own.items() if author.get(key)), "direct" if direct else "channel")


def is_outside(kind: str) -> bool:
    """Czy to rodzaj zgłoszony przez inną integrację albo automatyzację."""
    return kind not in OWN


class Queue:
    """Kolej do nadawania przez jeden węzeł. Trwającego nadawania nic nie przerywa."""

    def __init__(self, order: Callable[[], list[str]] = lambda: list(OWN)) -> None:
        """Order podaje obecną kolejność rodzajów."""
        self._order = order
        self._waiting: list[tuple[int, int, str, asyncio.Future[None]]] = []
        self._count = 0
        self.now: list[str] = []  # kto nadaje w tej chwili
        self.last = 0.0  # kiedy węzeł ostatnio nadawał

    def _rank(self, kind: str) -> int:
        order = self._order()
        return order.index(kind) if kind in order else len(order)

    def heard(self) -> None:
        """Przez ten węzeł nadał ktoś inny."""
        self.last = time.monotonic()

    def waiting(self) -> list[str]:
        """Rodzaje czekających, od pierwszego w kolejce."""
        return [row[2] for row in sorted(self._waiting, key=lambda row: row[:2])]

    def _next(self) -> None:
        if self.now or not self._waiting:
            return
        # Kolejność liczymy teraz, bo w trakcie czekania mogła się zmienić
        self._waiting = [(self._rank(row[2]), *row[1:]) for row in self._waiting]
        first = min(self._waiting, key=lambda row: row[:2])
        self._waiting.remove(first)
        if first[3].done():
            self._next()
            return
        self.now.append(first[2])
        first[3].set_result(None)

    @asynccontextmanager
    async def turn(self, kind: str, until: float | None = None) -> AsyncIterator[None]:
        """Poczekaj na swoją kolej i nadaj. until = godzina, po której już nie warto."""
        if kind not in OWN and not _KIND.fullmatch(kind) and kind != AUTOMATION:
            raise ValueError(kind)
        self._count += 1
        ticket: asyncio.Future[None] = asyncio.get_running_loop().create_future()
        row = (self._rank(kind), self._count, kind, ticket)
        self._waiting.append(row)
        self._next()
        ready = False
        try:
            async with asyncio.timeout(None if until is None else max(0.0, until - time.time())):
                await ticket
                # Przerwa dla sieci. Kto pisze sam, ten nie czeka
                if (is_outside(kind) or kind == "forward") and (rest := self.last + GAP - time.monotonic()) > 0:
                    await asyncio.sleep(rest)
            ready = True
        except TimeoutError as err:
            raise Late from err
        finally:
            if not ticket.done():
                ticket.cancel()
            self._waiting = [item for item in self._waiting if item[3] is not ticket]
            if not ready:
                self._leave(kind, ticket)
        try:
            yield
        finally:
            self.last = time.monotonic()
            self._leave(kind, ticket)

    def _leave(self, kind: str, ticket: asyncio.Future[None]) -> None:
        if ticket.done() and not ticket.cancelled() and kind in self.now:
            self.now.remove(kind)
        self._next()


@dataclass
class Radio:
    """Czego kolejka potrzebuje od tego, kto ma radio."""

    # Nadaj treść w tej rozmowie. Zwraca numer wiadomości, None = żaden węzeł teraz nie działa
    send: Callable[[str, str, dict[str, Any], float], Awaitable[str | None]]
    size: Callable[[str], int | None]  # ile bajtów mieści się w tej rozmowie, None = nie ma takiej
    find: Callable[[str, str, str], list[str]]  # rozmowy, które pasują do sieci, kanału i osoby


def clean_rows(value: Any, known: Callable[[Any], bool]) -> dict[str, dict[str, Any]]:
    """Wiersze tablicy dla cudzych wiadomości: dokąd, jak i ile na godzinę."""
    rows = {}
    for kind, row in list(value.items())[:50] if isinstance(value, dict) else ():
        if not isinstance(row, dict) or not (_KIND.fullmatch(str(kind)) or kind == AUTOMATION):
            continue
        limit = row.get("limit")
        rows[str(kind)] = {
            "convs": [conv for conv in dict.fromkeys(row.get("convs") or []) if known(conv)][:20],
            "mode": row["mode"] if row.get("mode") in MODES else MODES[0],
            "limit": max(1, min(200, limit)) if isinstance(limit, int) and not isinstance(limit, bool) else LIMIT,
        }
    return rows


def clean_order(value: Any, old: list[str]) -> list[str]:
    """Kolejność bez powtórzeń i ze wszystkimi rodzajami czatu."""
    if not isinstance(value, list):
        return old
    order = [kind for kind in dict.fromkeys(map(str, value)) if kind in (*OWN, AUTOMATION) or _KIND.fullmatch(kind)][:60]
    return [*order, *(kind for kind in OWN if kind not in order)]


class Outbox:
    """Wiadomości innych integracji i automatyzacji. Bez wiersza w tablicy nic nie wychodzi."""

    def __init__(self, hass: HomeAssistant, radio: Radio, rows: Callable[[], dict[str, dict[str, Any]]]) -> None:
        """Rows podaje obecną tablicę."""
        self._hass = hass
        self._radio = radio
        self._rows = rows
        self.kinds: dict[str, dict[str, str]] = {}  # zgłoszone rodzaje: nazwa źródła i nazwa rodzaju
        self.items: dict[str, dict[str, Any]] = {}
        self.changed: Callable[[], None] = lambda: None
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._sent: dict[str, deque[float]] = {}
        self._marks: dict[str, asyncio.Event] = {}  # wiadomości, których potwierdzenia ktoś wypatruje
        self._states: dict[str, dict[str, Any]] = {}

    # ---- pamięć ----

    def load(self, data: dict[str, Any]) -> None:
        """Po restarcie idą tylko jeszcze ważne i te, których nadawania nie zaczęto."""
        self.kinds = data.get("kinds") or {}
        now = time.time()
        for item in data.get("items") or []:
            if item["state"] == "waiting" and item["until"] > now and not item["done"]:
                self.items[item["id"]] = item

    def start(self) -> None:
        """Dokończ to, co czekało."""
        for item in self.items.values():
            self._run(item)

    def data(self) -> dict[str, Any]:
        """Do zapisania."""
        return {"kinds": self.kinds, "items": [item for item in self.items.values() if item["state"] not in FINAL]}

    def close(self) -> None:
        """Przerwij czekanie, ale zostaw wiadomości na po restarcie."""
        for task in self._tasks.values():
            task.cancel()

    # ---- dla innych integracji ----

    def register(self, source: str, name: str, kinds: dict[str, str]) -> list[str]:
        """Zapowiedz rodzaje wiadomości. Zwraca te, które administrator już dopuścił."""
        rows, mine = self._rows(), []
        for key, title in list(kinds.items())[:20]:
            kind = f"{source}:{key}"
            if not _KIND.fullmatch(kind):
                raise ValueError(kind)
            self.kinds[kind] = {"source": name[:40], "name": str(title)[:60]}
            mine.append(kind)
        self.changed()
        return [kind for kind in mine if (rows.get(kind) or {}).get("convs")]

    def add(
        self,
        kind: str,
        text: str,
        expires: int = EXPIRES[2],
        ref: str = "",
        network: str = "",
        channel: str = "",
        person: str = "",
    ) -> dict[str, Any]:
        """Przyjmij wiadomość. Odmowa przychodzi od razu, a dalsze stany zdarzeniem."""
        now, row = time.time(), self._rows().get(kind)
        item = {
            "id": uuid.uuid4().hex[:12],
            "ref": ref[:60],
            "kind": kind,
            "text": text.strip(),
            "at": now,
            "until": now + max(EXPIRES[0], min(EXPIRES[1], expires)),
            "state": "waiting",
            "done": {},
        }
        if kind not in self.kinds:
            source, _, name = kind.partition(":")
            self.kinds[kind] = {"source": source, "name": name or source}
            self.changed()
        # Ten sam numer drugi raz to powtórzone zgłoszenie, a nie druga wiadomość
        if ref and (same := next((i for i in self.items.values() if i["ref"] == ref and i["kind"] == kind), None)):
            return self.shown(same)
        if not row or not row["convs"]:
            return self._refuse(item, "not_allowed")
        convs = row["convs"]
        if channel or person:
            convs = [conv for conv in self._radio.find(network, channel, person) if conv in convs]
        elif network:
            convs = [conv for conv in convs if conv.startswith(f"{network}:")]
        item["convs"], item["mode"] = list(convs), row["mode"]
        if not convs:
            return self._refuse(item, "not_allowed")
        if not item["text"]:
            return self._refuse(item, "empty")
        sizes = [size for conv in convs if (size := self._radio.size(conv)) is not None]
        if not sizes:
            return self._refuse(item, "no_channel")
        if len(item["text"].encode()) > max(sizes):
            return self._refuse(item, "too_long")
        times = self._sent.setdefault(kind, deque())
        while times and now - times[0] > 3600:
            times.popleft()
        if len(times) >= row["limit"]:
            return self._refuse(item, "limit")
        if sum(i["kind"] == kind and i["state"] not in FINAL for i in self.items.values()) >= KEEP:
            return self._refuse(item, "queue_full")
        times.append(now)
        self.items[item["id"]] = item
        self._run(item)
        self.changed()
        return self.shown(item)

    def cancel(self, ident: str) -> bool:
        """Wycofaj, jeśli jeszcze czeka."""
        item = self.items.get(ident)
        if item is None or item["state"] != "waiting":
            return False
        if task := self._tasks.get(ident):
            task.cancel()
        self._tell(item, "cancelled")
        return True

    def _refuse(self, item: dict[str, Any], reason: str) -> dict[str, Any]:
        item |= {"state": "failed", "reason": reason}
        return self.shown(item)

    @staticmethod
    def shown(item: dict[str, Any]) -> dict[str, Any]:
        """To, co dostaje zgłaszający."""
        return {key: item[key] for key in ("id", "ref", "kind", "state", "reason") if item.get(key)}

    # ---- nadawanie ----

    def _run(self, item: dict[str, Any]) -> None:
        task = self._hass.async_create_background_task(self._carry(item), "mesh_radio_chat kolejka")
        self._tasks[item["id"]] = task
        task.add_done_callback(lambda _: self._tasks.pop(item["id"], None))

    async def _carry(self, item: dict[str, Any]) -> None:
        best, reason = "", ""
        for conv in item["convs"]:
            state, why = await self._one(item, conv)
            reason = why or reason
            if state != "expired" or not best:
                best = state if _better(state, best) else best
            item["done"][conv] = state
            if item["mode"] == "next" and state == "delivered":
                break
            if item["mode"] == "next" and state == "repeated":
                break
        if reason:
            item["reason"] = reason
        self._tell(item, {"repeated": "delivered"}.get(best, best), final=True)

    async def _one(self, item: dict[str, Any], conv: str) -> tuple[str, str]:
        """Jedna rozmowa: czekaj na węzeł i na kolej, nadaj i poczekaj na potwierdzenie."""
        if len(item["text"].encode()) > (self._radio.size(conv) or 0):
            return "failed", "too_long"
        number = None
        while number is None:
            if time.time() >= item["until"]:
                return "expired", ""
            try:
                number = await self._radio.send(conv, item["text"], item, item["until"])
            except Late:
                return "expired", ""
            except Exception as err:  # noqa: BLE001 - powód trafia do zgłaszającego, a nie do dziennika
                return "failed", str(getattr(err, "code", "") or "failed")
            if number is None:
                await asyncio.sleep(min(_POLL, max(0.0, item["until"] - time.time())))
        self._tell(item, "sent", conv=conv)
        return await self._confirmed(item, conv, number), ""

    async def _confirmed(self, item: dict[str, Any], conv: str, number: str) -> str:
        mark = self._marks.setdefault(number, asyncio.Event())
        try:
            async with asyncio.timeout(_CONFIRM):
                while True:
                    state = self._states.get(number, {})
                    if state.get("by"):
                        self._tell(item, "repeated", conv=conv, count=len(state["by"]))
                    if state.get("ack"):
                        return "delivered"
                    if state.get("end"):
                        return "repeated" if state.get("by") or state.get("heard") else "unconfirmed"
                    mark.clear()
                    await mark.wait()
        except TimeoutError:
            return "repeated" if self._states.get(number, {}).get("by") else "unconfirmed"
        finally:
            self._marks.pop(number, None)
            self._states.pop(number, None)

    def state(self, number: str, state: dict[str, Any]) -> None:
        """Nowy stan nadanej wiadomości."""
        self._states[number] = state
        while len(self._states) > 200:
            self._states.pop(next(iter(self._states)))
        if mark := self._marks.get(number):
            mark.set()

    def _tell(self, item: dict[str, Any], state: str, final: bool = False, **more: Any) -> None:
        item["state"] = state
        self._hass.bus.async_fire(EVENT, {**self.shown(item), **more, "final": final or state == "cancelled"})
        if final or state == "cancelled":
            self.items.pop(item["id"], None)
        self.changed()


_ORDER = ("expired", "failed", "unconfirmed", "repeated", "delivered")


def _better(state: str, than: str) -> bool:
    return not than or _ORDER.index(state) > _ORDER.index(than)
