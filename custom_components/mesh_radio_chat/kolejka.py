"""Kolejka nadawania: kto pierwszy, gdy kilka wiadomości czeka na jeden węzeł, i nadawanie za inne integracje.

Ten plik nie zna czatu. Dostaje od niego funkcje (Radio) i mógłby stać się osobną integracją.
Opis dla autorów innych integracji: docs/kolejka.md.
"""

from __future__ import annotations

import asyncio
from collections import deque
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from dataclasses import dataclass, field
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
LIMIT = 20  # na godzinę, dopóki administrator nie zmieni. 0 = bez limitu
PLACES = ("urgent", "normal", "low")  # gdzie integracja proponuje postawić swój rodzaj
RECENT = 50  # tyle ostatnich wiadomości widać w tablicy
PAUSE = 3  # sekund między nadawaniem dwóch węzłów jednej sieci
_STUCK = 4  # sekundy. Węzeł przyjmuje wiadomość od razu, więc dłużej trzyma ją tylko zawieszony
_KIND = re.compile(r"[a-z0-9_]{1,40}:[a-z0-9_]{1,40}")
_POLL = 5  # sekund między próbami, gdy żaden węzeł nie działa
_CONFIRM = 300  # sekund. Dłużej na potwierdzenie nie czekamy
FINAL = ("delivered", "unconfirmed", "failed", "expired", "cancelled")
EVENT = "mesh_radio_chat_delivery"


class Late(Exception):
    """Termin minął, zanim przyszła kolej."""


class Withdrawn(Exception):
    """Administrator wycofał wiadomość, zanim przyszła jej kolej."""


def kind_of(author: dict[str, Any], direct: bool) -> str:
    """Rodzaj wiadomości z opisu jej autora."""
    if kind := author.get("ex"):
        return str(kind)
    own = {"b": "bot", "tr": "trial", "fw": "forward"}
    return next((kind for key, kind in own.items() if author.get(key)), "direct" if direct else "channel")


def is_outside(kind: str) -> bool:
    """Czy to rodzaj zgłoszony przez inną integrację albo automatyzację."""
    return kind not in OWN


class Air:
    """Częstotliwość wspólna dla węzłów jednej sieci: nadaje jeden naraz."""

    def __init__(self) -> None:
        """Na początku wolna."""
        self._owner: Queue | None = None
        self._free = asyncio.Event()
        self._last: tuple[Queue | None, float] = (None, 0.0)

    async def take(self, queue: Queue) -> None:
        """Poczekaj, aż sąsiedni węzeł skończy."""
        end = time.monotonic() + _STUCK
        while self._owner not in (None, queue) and (left := end - time.monotonic()) > 0:
            self._free.clear()
            with suppress(TimeoutError):
                async with asyncio.timeout(left):
                    await self._free.wait()
        self._owner = queue
        who, at = self._last
        if who not in (None, queue) and (rest := at + PAUSE - time.monotonic()) > 0:
            await asyncio.sleep(rest)

    def leave(self, queue: Queue, sent: bool) -> None:
        """Skończone, może nadawać następny."""
        if self._owner is queue:
            if sent:
                self._last = queue, time.monotonic()
            self._owner = None
            self._free.set()


@dataclass(eq=False)
class Entry:
    """Jedno miejsce w kolejce."""

    number: int
    kind: str
    ticket: asyncio.Future[None]
    spot: dict[str, Any]  # dokąd, kto i od kiedy, do podglądu
    sending: bool = field(default=False)


class Queue:
    """Kolej do nadawania przez jeden węzeł. Trwającego nadawania nic nie przerywa."""

    def __init__(
        self,
        order: Callable[[], list[str]] = lambda: list(OWN),
        air: Callable[[], Air | None] = lambda: None,
        changed: Callable[[], None] = lambda: None,
    ) -> None:
        """Order podaje obecną kolejność rodzajów, a air częstotliwość dzieloną z innym węzłem."""
        self._order = order
        self._air = air
        self._changed = changed
        self._waiting: list[Entry] = []
        self._count = 0
        self._now: list[Entry] = []  # kto nadaje w tej chwili
        self.last = 0.0  # kiedy węzeł ostatnio nadawał

    def _rank(self, entry: Entry) -> tuple[int, int]:
        order = self._order()
        return (order.index(entry.kind) if entry.kind in order else len(order), entry.number)

    def heard(self) -> None:
        """Przez ten węzeł nadał ktoś inny."""
        self.last = time.monotonic()

    @property
    def now(self) -> list[str]:
        """Rodzaj, który właśnie nadaje."""
        return [entry.kind for entry in self._now]

    def waiting(self) -> list[str]:
        """Rodzaje czekających, od pierwszego w kolejce."""
        return [entry.kind for entry in sorted(self._waiting, key=self._rank)]

    def rows(self) -> list[dict[str, Any]]:
        """Podgląd: najpierw ta, która nadaje, potem czekające po kolei."""
        rows = [{"kind": e.kind, **e.spot, "state": "sending" if e.sending else "next"} for e in self._now]
        return rows + [{"kind": e.kind, **e.spot, "state": "waiting"} for e in sorted(self._waiting, key=self._rank)]

    def withdraw(self, ident: str) -> bool:
        """Wycofaj czekającą. Tej, na którą przyszła kolej, już nie."""
        entry = next((entry for entry in self._waiting if entry.spot["id"] == ident and not entry.ticket.done()), None)
        if entry is None:
            return False
        entry.ticket.set_exception(Withdrawn())
        return True

    def _next(self) -> None:
        # Kolejność liczymy teraz, bo w trakcie czekania mogła się zmienić
        self._waiting = [entry for entry in self._waiting if not entry.ticket.done()]
        if not self._now and self._waiting:
            first = min(self._waiting, key=self._rank)
            self._waiting.remove(first)
            self._now.append(first)
            first.ticket.set_result(None)

    @asynccontextmanager
    async def turn(self, kind: str, until: float | None = None, spot: dict[str, Any] | None = None) -> AsyncIterator[None]:
        """Poczekaj na swoją kolej i nadaj. until = godzina, po której już nie warto.

        Do spot trafia, od kiedy wiadomość czekała i kiedy zaczęła nadawać.
        """
        if kind not in OWN and not _KIND.fullmatch(kind) and kind != AUTOMATION:
            raise ValueError(kind)
        self._count += 1
        spot = {} if spot is None else spot
        spot |= {"at": time.time()}
        spot.setdefault("id", uuid.uuid4().hex[:12])
        entry = Entry(self._count, kind, asyncio.get_running_loop().create_future(), spot)
        self._waiting.append(entry)
        self._next()
        self._changed()
        air = self._air()
        try:
            async with asyncio.timeout(None if until is None else max(0.0, until - time.time())):
                await entry.ticket
                # Przerwa dla sieci. Kto pisze sam, ten nie czeka
                if (is_outside(kind) or kind == "forward") and (rest := self.last + GAP - time.monotonic()) > 0:
                    await asyncio.sleep(rest)
                if air:
                    await air.take(self)
        except BaseException as err:
            self._leave(entry, air)
            if isinstance(err, TimeoutError):
                raise Late from err
            raise
        entry.sending, spot["went"] = True, time.time()
        self._changed()
        try:
            yield
        finally:
            self.last = time.monotonic()
            self._leave(entry, air)

    def _leave(self, entry: Entry, air: Air | None) -> None:
        if not entry.ticket.done():
            entry.ticket.cancel()
        if entry in self._waiting:
            self._waiting.remove(entry)
        if entry in self._now:
            self._now.remove(entry)
            if air:
                air.leave(self, entry.sending)
        self._next()
        self._changed()


class Recent:
    """Ostatnie wiadomości z tego czatu i ich wynik. Bez treści."""

    def __init__(self) -> None:
        """Pusto do wczytania."""
        self.rows: deque[dict[str, Any]] = deque(maxlen=RECENT)

    def load(self, rows: list[dict[str, Any]]) -> None:
        """Po restarcie nikt już nie czeka na potwierdzenie."""
        self.rows.extend({**row, "state": "unknown"} if row["state"] == "sent" else row for row in rows)

    def add(self, row: dict[str, Any], state: dict[str, Any] | None = None) -> None:
        """Dopisz na początek."""
        self.rows.appendleft(row | (_result(state) if state else {}))

    def update(self, ident: str, state: dict[str, Any]) -> bool:
        """Nowy stan nadanej wiadomości. Mówi, czy coś się zmieniło."""
        row = next((row for row in self.rows if row.get("msg") == ident), None)
        found = _result(state)
        if row is None or found.items() <= row.items():
            return False
        row |= found
        return True


def _result(state: dict[str, Any]) -> dict[str, Any]:
    if state.get("ack"):
        return {"state": "delivered"}
    if state.get("by") or state.get("heard"):
        by = state.get("by") or []
        return {"state": "repeated", "count": len(by), "by": [str(row[0]) for row in by][:12]}
    return {"state": "unconfirmed" if state.get("end") else "sent"}


@dataclass
class Radio:
    """Czego kolejka potrzebuje od tego, kto ma radio."""

    # Nadaj treść w tej rozmowie. Zwraca numer wiadomości, None = żaden węzeł teraz nie działa
    send: Callable[[str, str, dict[str, Any], float], Awaitable[str | None]]
    size: Callable[[str], int | None]  # ile bajtów mieści się w tej rozmowie, None = nie ma takiej
    find: Callable[[str, str, str], list[str]]  # rozmowy, które pasują do sieci, kanału i osoby
    closed: Callable[[str], str]  # "open" = czyta ją każdy, "blocked" = nie dla automatów, "" = można
    lost: Callable[[dict[str, Any], str, str, str], None]  # wiadomość, rozmowa, stan i powód, gdy nie wyszła


def clean_queue(value: dict[str, Any], old: dict[str, Any]) -> dict[str, Any]:
    """Ustawienia kolejki: kolejność, wiersze cudzych wiadomości i kolejność węzłów w każdej sieci."""
    rows = {}
    given = value.get("rows", old.get("rows"))
    for kind, row in list(given.items())[:50] if isinstance(given, dict) else ():
        if not isinstance(row, dict) or not (_KIND.fullmatch(str(kind)) or kind == AUTOMATION):
            continue
        limit = row.get("limit")
        rows[str(kind)] = {
            "open": row.get("open") is True,
            "limit": max(0, min(200, limit)) if isinstance(limit, int) and not isinstance(limit, bool) else LIMIT,
            **({"new": True} if row.get("new") is True else {}),
        }
    order = value.get("order") if isinstance(value.get("order"), list) else old.get("order") or []
    order = [kind for kind in dict.fromkeys(map(str, order)) if kind in OWN or kind in rows]
    order += [kind for kind in (*OWN, *rows) if kind not in order]
    nodes = value.get("nodes", old.get("nodes"))
    nodes = nodes if isinstance(nodes, dict) else {}
    apart = value.get("apart", old.get("apart"))
    return {
        "order": order,
        "rows": rows,
        "nodes": {str(net)[:4]: [str(tag)[:12] for tag in tags][:20] for net, tags in nodes.items() if isinstance(tags, list)},
        "apart": [str(net)[:4] for net in apart][:5] if isinstance(apart, list) else [],
    }


def put(order: list[str], kind: str, place: str, above: set[str]) -> list[str]:
    """Wstaw nowy rodzaj tam, gdzie proponuje integracja, ale nigdy nad tymi z above."""
    order = [item for item in order if item != kind]
    before = {"urgent": "direct", "low": "trial"}.get(place, "bot")
    index = order.index(before) if before in order else len(order)
    index = max([index, *(order.index(item) + 1 for item in above if item in order)])
    return [*order[:index], kind, *order[index:]]


class Outbox:
    """Wiadomości innych integracji i automatyzacji. Bez wiersza w tablicy nic nie wychodzi."""

    def __init__(self, hass: HomeAssistant, radio: Radio, rows: Callable[[], dict[str, dict[str, Any]]]) -> None:
        """Rows podaje obecną tablicę."""
        self._hass = hass
        self._radio = radio
        self._rows = rows
        self.kinds: dict[str, dict[str, str]] = {}  # zgłoszone rodzaje: nazwa źródła, nazwa rodzaju i proponowane miejsce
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

    def register(self, source: str, name: str, kinds: dict[str, Any]) -> list[str]:
        """Zapowiedz rodzaje wiadomości. Zwraca te, które administrator już dopuścił."""
        rows, mine = self._rows(), []
        for key, title in list(kinds.items())[:20]:
            kind = f"{source}:{key}"
            if not _KIND.fullmatch(kind):
                raise ValueError(kind)
            about = title if isinstance(title, dict) else {"name": title}
            place = about.get("place") if about.get("place") in PLACES else PLACES[1]
            self.kinds[kind] = {"source": name[:40], "name": str(about.get("name") or key)[:60], "place": place}
            mine.append(kind)
        self.changed()
        return [kind for kind in mine if kind in rows]

    def add(
        self,
        kind: str,
        text: str,
        expires: int = EXPIRES[2],
        ref: str = "",
        network: str = "",
        channel: str = "",
        person: str = "",
        region: str = "",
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
            self.kinds[kind] = {"source": source, "name": name or source, "place": PLACES[1]}
            self.changed()
        # Ten sam numer drugi raz to powtórzone zgłoszenie, a nie druga wiadomość
        if ref and (same := next((i for i in self.items.values() if i["ref"] == ref and i["kind"] == kind), None)):
            return self.shown(same)
        if row is None:
            return self._refuse(item, "not_allowed")
        if not channel and not person:
            return self._refuse(item, "no_place")
        item["to"] = (channel or person)[:80]
        if region:
            item["region"] = region
        if not item["text"]:
            return self._refuse(item, "empty")
        # Adres podaje ten, kto wysyła. Tu sprawdzamy tylko, czy istnieje i czy wolno tam pisać
        found = [conv for conv in self._radio.find(network, channel, person) if self._radio.size(conv) is not None]
        if not found:
            return self._refuse(item, "no_channel")
        bars = {conv: self._radio.closed(conv) for conv in found}
        convs = [conv for conv, bar in bars.items() if not bar or (bar == "open" and row["open"])]
        if not convs:
            return self._refuse(item, "blocked" if "blocked" in bars.values() and "open" not in bars.values() else "not_open")
        item["convs"] = convs
        sizes = [self._radio.size(conv) or 0 for conv in convs]
        if len(item["text"].encode()) > max(sizes):
            return self._refuse(item, "too_long")
        times = self._sent.setdefault(kind, deque())
        while times and now - times[0] > 3600:
            times.popleft()
        if row["limit"] and len(times) >= row["limit"]:
            return self._refuse(item, "limit")
        if sum(i["kind"] == kind and i["state"] not in FINAL for i in self.items.values()) >= KEEP:
            return self._refuse(item, "queue_full")
        times.append(now)
        for conv in found:
            if conv not in convs:  # reszta idzie, ale administrator ma wiedzieć, czego zabrakło
                self._radio.lost(item, conv, "failed", "blocked" if bars[conv] == "blocked" else "not_open")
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
        for conv in item["convs"]:
            self._radio.lost(item, conv, "cancelled", "")
        self._tell(item, "cancelled")
        return True

    def _refuse(self, item: dict[str, Any], reason: str) -> dict[str, Any]:
        item |= {"state": "failed", "reason": reason}
        # Powód widzi też administrator. Limit pomijamy, bo zapętlona automatyzacja zapchałaby listę
        if reason in ("no_place", "no_channel", "not_open", "blocked", "too_long"):
            self._radio.lost(item, "", "failed", reason)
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
        # Każda rozmowa osobno, bo jedna sieć nie ma na co czekać w drugiej
        results = await asyncio.gather(*(self._one(item, conv) for conv in item["convs"]))
        best, reason = max((_ORDER.index(state), state) for state, _ in results)[1], next((why for _, why in results if why), "")
        if reason:
            item["reason"] = reason
        self._tell(item, {"repeated": "delivered"}.get(best, best), final=True)

    async def _one(self, item: dict[str, Any], conv: str) -> tuple[str, str]:
        """Jedna rozmowa: czekaj na węzeł i na kolej, nadaj i poczekaj na potwierdzenie."""
        state, why = await self._deliver(item, conv)
        item["done"][conv] = state
        if state in ("failed", "expired"):
            self._radio.lost(item, conv, state, why)
        return state, why

    async def _deliver(self, item: dict[str, Any], conv: str) -> tuple[str, str]:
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
