"""Mapa sieci: które przekaźniki słychać wprost, które tylko z tras i które zamilkły."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING, Any

from . import odleglosc
from .logic import hops_of

if TYPE_CHECKING:
    from .chat import Chat, Station
    from .przekazniki import Book

DAY = 86400
_KEPT = 7 * DAY  # tyle dni przekaźnik zostaje na mapie po ostatnim znaku życia
_LINKS = 3600  # sekund, z tylu są pokazane trasy
_FAR = 150  # km. Dalszy skok to raczej ten sam skrót innego przekaźnika
_ADVERT = 4  # rodzaj pakietu
_SAME = 120  # sekund, w których dochodzą kopie jednego pakietu
_RELAYS = (2, 3)  # przekaźnik i serwer pokojów
_MOST = 5000  # tyle przekaźników pamiętamy. Zmyślone trasy nie mogą zapchać pamięci ani pliku


def _shorter(ways: dict[str, list[Any]], key: str, now: float, codes: list[str]) -> None:
    """Zapisz drogę. Ten sam pakiet dochodzi kilkoma, zostaje najkrótsza."""
    old = ways.get(key)
    if old is None or now - old[0] > _SAME or (now >= old[0] - _SAME and len(codes) < len(old[1])):
        ways[key] = [now, codes]


class Network:
    """Przekaźniki z pakietów, które słyszy jeden węzeł."""

    def __init__(self) -> None:
        """Zacznij od pustej."""
        self.seen: dict[str, float] = {}
        self.direct: dict[str, list[Any]] = {}  # skrót: [kiedy, SNR]
        self.ways: dict[str, list[Any]] = {}  # początek klucza: [kiedy, skróty od przekaźnika do nas]
        self.tails: dict[str, list[Any]] = {}  # skrót: [kiedy, następne przekaźniki aż do nas], z każdego pakietu
        self._links: dict[tuple[str, str], float] = {}  # „” to nasz węzeł

    def add(self, event: dict[str, Any], now: float) -> None:
        """Zapamiętaj przekaźniki z jednego pakietu."""
        packet = event.get("payload")
        if not str(event.get("event_type")).endswith("RX_LOG_DATA") or not isinstance(packet, dict):
            return
        if "FLOOD" not in str(packet.get("route_typename")):
            return
        self._way(packet, now)
        if max(len(self.seen), len(self.ways), len(self._links)) > _MOST * 1.1:
            self._cut()
        snr = packet.get("snr") if isinstance(packet.get("snr"), int | float) else None
        if not packet.get("path"):
            key = str(packet.get("adv_key") or "").lower()
            if packet.get("payload_type") == _ADVERT and packet.get("adv_type") in _RELAYS and len(key) >= 8:
                self._note([key[:8]], now, snr)
            return
        # Skrót jednobajtowy pasuje do wielu przekaźników, więc nic nie mówi
        if (packet.get("path_hash_size") or 1) >= 2:
            self._note([code.lower() for code in hops_of(packet)], now, snr)

    def _cut(self) -> None:
        """Zostaw najświeższe."""

        def fresh(rows: dict[Any, Any], at: Callable[[Any], float]) -> dict[Any, Any]:
            return dict(sorted(rows.items(), key=lambda item: -at(item[1]))[:_MOST])

        self.seen, self._links = fresh(self.seen, float), fresh(self._links, float)
        self.direct, self.ways, self.tails = (
            fresh(rows, lambda row: row[0]) for rows in (self.direct, self.ways, self.tails)
        )

    def _way(self, packet: dict[str, Any], now: float) -> None:
        """Droga, którą przyszło ogłoszenie. Cudzy przekaźnik nie odpowiada na pytanie o trasę, a ogłasza się sam."""
        key = str(packet.get("adv_key") or "").lower()[:12]
        if packet.get("payload_type") != _ADVERT or packet.get("adv_type") not in _RELAYS or len(key) < 12:
            return
        _shorter(self.ways, key, now, [code.lower() for code in hops_of(packet)])

    def came(self, key: str) -> tuple[float, list[str]]:
        """Ostatnie ogłoszenie przekaźnika: kiedy i którędy, w kolejności od nas do niego."""
        at, codes = self.ways.get(key[:12]) or (0, [])
        return at, list(reversed(codes))

    def way(self, key: str, book: Book) -> list[str] | None:
        """Skróty od nas do przekaźnika."""
        found = self.way_at(key, book)
        return found[1] if found else None

    def way_at(self, key: str, book: Book) -> tuple[float, list[str]] | None:
        """Kiedy i którędy. Każdy pakiet, który przeszedł przez przekaźnik, pokazał drogę od niego do nas."""
        found = [row for code, row in self.tails.items() if key.startswith(code) and book.only(code) == key]
        if key[:12] in self.ways:
            found.append(self.ways[key[:12]])
        if not found:
            return None
        newest = max(row[0] for row in found)
        best = min((row for row in found if newest - row[0] <= DAY), key=lambda row: len(row[1]))
        return best[0], list(reversed(best[1]))

    def heard(self, book: Book) -> dict[str, float]:
        """Kiedy ostatnio słychać było pakiet podany przez przekaźnik. Skrót pasujący do kilku nic nie mówi."""
        found: dict[str, float] = {}
        for code, at in self.seen.items():
            if key := book.only(code):
                found[key] = max(at, found.get(key, 0))
        return found

    def _note(self, codes: list[str], now: float, snr: float | None) -> None:
        for code in codes:
            self.seen[code] = now
        self._tails(codes, now)
        self.direct[codes[-1]] = [now, snr]
        for pair in zip(codes, [*codes[1:], ""], strict=True):
            self._links[pair] = now

    def _tails(self, codes: list[str], now: float) -> None:
        for i, code in enumerate(codes):
            _shorter(self.tails, code, now, codes[i + 1 :])

    def learn(self, messages: Iterable[dict[str, Any]], tag: str, now: float) -> None:
        """Pierwszy raz: weź trasy z historii, żeby mapa i drogi nie były puste."""
        for msg in messages:
            codes = [] if msg.get("o") or msg.get("w", tag) != tag else msg.get("p") or []
            if not codes or any(len(code) < 4 for code in codes) or now - msg["t"] > _KEPT:
                continue
            self._tails(codes, msg["t"])
            for code in codes:
                self.seen[code] = max(msg["t"], self.seen.get(code, 0))
            if msg["t"] >= self.direct.get(codes[-1], [0])[0]:
                self.direct[codes[-1]] = [msg["t"], msg.get("d")]

    def load(self, data: dict[str, Any]) -> None:
        """Z zapisanej historii."""
        self.seen, self.direct = data.get("seen") or {}, data.get("direct") or {}
        self.ways, self.tails = data.get("ways") or {}, data.get("tails") or {}
        self._cut()

    def data(self) -> dict[str, Any]:
        """Do zapisu. Trasy z ostatniej godziny zbierają się od nowa."""
        return {"seen": self.seen, "direct": self.direct, "ways": self.ways, "tails": self.tails}

    def trim(self, now: float) -> None:
        """Usuń dawno niesłyszane."""
        self.seen = {code: at for code, at in self.seen.items() if now - at <= _KEPT}
        self.direct = {code: row for code, row in self.direct.items() if now - row[0] <= _KEPT}
        self.ways = {key: row for key, row in self.ways.items() if now - row[0] <= _KEPT}
        self.tails = {code: row for code, row in self.tails.items() if now - row[0] <= _KEPT}
        self._links = {pair: at for pair, at in self._links.items() if now - at <= _LINKS}

    def shown(self, chat: Chat, station: Station, now: float) -> dict[str, Any]:
        """Wszystko do narysowania mapy."""
        self.trim(now)
        book, me = chat.book, station.node.place
        keys = {code: book.only(code) for code in self.seen}
        rows: dict[str, dict[str, Any]] = {}
        for code, key in keys.items():
            if key:
                row = rows.setdefault(key, {"seen": 0, "direct": 0, "snr": None})
                row["seen"] = max(row["seen"], self.seen[code])
                if code in self.direct and self.direct[code][0] > row["direct"]:
                    row["direct"] = self.direct[code][0]
                    average = station.radio.average(code, now, 24)
                    row["snr"] = self.direct[code][1] if average is None else average
        for key, (_name, heard, *_spot) in book.heard.items():
            if now - heard <= _KEPT:
                row = rows.setdefault(key, {"seen": 0, "direct": 0, "snr": None})
                row["seen"] = max(row["seen"], heard)
        links = {(keys.get(one), keys.get(two) if two else "") for one, two in self._links}
        pairs = [(one, two) for one, two in links if one and two is not None and one != two]
        spots = {key: book.place(key) for key in rows}
        for key in [key for key, spot in spots.items() if spot and self._wrong(key, spots, pairs, rows[key], me)]:
            spots[key] = None
        relays = [
            {
                "key": key[:12],
                "name": book.heard[key][0] if key in book.heard else book.map.get(key, key[:12]),
                "place": spots[key],
                "km": round(odleglosc.km(spots[key], me), 1) if me else None,
                **row,
            }
            for key, row in rows.items()
            if spots[key]
        ]
        return {
            "node": station.tag,
            "me": {"name": station.node.node_name, "place": me},
            "relays": sorted(relays, key=lambda row: (not row["direct"], -row["seen"])),
            "links": [[one[:12], two[:12]] for one, two in pairs if spots[one] and (spots[two] if two else me)],
            "missing": len(rows) - len(relays) + len({code for code, key in keys.items() if not key}),
        }

    @staticmethod
    def _wrong(
        key: str,
        spots: dict[str, odleglosc.Place | None],
        pairs: list[tuple[str, str]],
        row: dict[str, Any],
        me: odleglosc.Place | None,
    ) -> bool:
        """Czy położenie jest niemożliwie daleko od wszystkich, z którymi przekaźnik się słyszy."""
        near = [spots[two] if two else me for one, two in pairs if one == key]
        near += [spots[one] for one, two in pairs if two == key]
        if row["direct"]:
            near = [me]
        known = [spot for spot in near if spot]
        return bool(known) and all(odleglosc.km(spots[key], spot) > _FAR for spot in known)  # type: ignore[arg-type]
