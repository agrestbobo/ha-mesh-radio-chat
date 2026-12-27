"""Ruch w sieci: co zajmuje eter, kto nadaje i co warto sprawdzić. Tylko to, co słyszy węzeł."""

from __future__ import annotations

from collections import Counter, deque
from collections.abc import Callable
import math
from typing import TYPE_CHECKING, Any

from . import odleglosc
from .logic import hops_of
from .zegar import since_reset

if TYPE_CHECKING:
    from .chat import Chat, Station

HOUR, DAY = 3600, 86400
BUSY = 25  # procent czasu, od którego jest tłok
_NOW = 600  # sekund, z tylu liczy się „teraz”
_SAME = 600  # sekund, w których wracają powtórki tego samego pakietu
_HOURS = 30 * 24  # tyle godzin zostają sumy
_PART = 6 * HOUR  # rankingi zbierają się w kawałkach, żeby doba przesuwała się z czasem
_PARTS = {"day": 4, "week": 28, "month": 120}
_TOP, _KEPT, _PAIRS = 10, 80, 200  # pozycji w rankingu i ile zostaje w jednym kawałku
_LIVE, _TRAILS = 200, 20000
_CLOCK = 300  # sekund, o tyle może się mylić zegar
_NEW, _QUIET, _FORGET = 7 * DAY, 2 * DAY, 30 * DAY
_NODES = 3000
_ADVERT, _TRACE = 4, 9
_LISTED = 100  # pozycji w raporcie dla administratorów
_OFTEN, _ENOUGH = 6 * HOUR, 6  # ogłoszenia częstsze niż co 6 godzin, policzone z co najmniej 6
_RELAYS = (2, 3)
_KINDS = {0: "poll", 1: "poll", 7: "poll", 2: "private", 4: "advert", 5: "chat", 6: "chat"}
RANKS = ("air", "advert", "poll", "talk", "channel", "work", "way")


def airtime(size: int, radio: list[Any] | None) -> float:
    """Sekundy w eterze: wzór LoRa dla rozmiaru pakietu i ustawień radia węzła."""
    _freq, width, spread, rate = radio or (0, 62.5, 8, 8)
    symbol = 2**spread / (width * 1000)
    slow = 1 if symbol > 0.016 else 0
    blocks = math.ceil((8 * size - 4 * spread + 44) / (4 * (spread - 2 * slow)))
    return symbol * (16 + 4.25 + 8 + max(blocks * rate, 0))


class Traffic:
    """Ruch słyszany przez jeden węzeł."""

    def __init__(self, known: Callable[[str], bool] = lambda _key: False) -> None:
        """Zacznij od zera. known mówi, czy czat znał to urządzenie wcześniej."""
        self._known = known
        self.since = 0.0  # od kiedy zbierają się dane
        self.started = 0.0  # pierwszy pakiet po uruchomieniu
        self.hours: dict[str, dict[str, Any]] = {}
        self.parts: dict[str, dict[str, Any]] = {}
        self.days: dict[str, dict[str, Any]] = {}  # starsze niż tydzień, zsumowane w dni
        self.nodes: dict[str, list[Any]] = {}  # klucz: nazwa, rodzaj, pierwszy raz, ostatnio, ogłoszeń, zegar, nowy
        self.live: deque[dict[str, Any]] = deque(maxlen=_LIVE)
        self.trails: deque[list[Any]] = deque(maxlen=_TRAILS)  # kiedy, trasa, rodzaj, kto, sekund w eterze
        self.recent: dict[Any, list[Any]] = {}  # pakiet: kiedy, ile razy, opis
        self._air: deque[tuple[float, float]] = deque()
        self._count = 0
        self.warned = 0.0
        self._crowded = 0

    # ---- zbieranie ----

    def add(self, event: dict[str, Any], now: float, radio: list[Any] | None) -> None:
        """Policz jeden odebrany pakiet."""
        packet = event.get("payload")
        if not str(event.get("event_type")).endswith("RX_LOG_DATA") or not isinstance(packet, dict):
            return
        number = packet.get("payload_type")
        if not isinstance(number, int) or number < 0:
            return
        self.since, self.started = self.since or now, self.started or now
        size = packet.get("payload_length")
        spent = airtime(size if isinstance(size, int) and size > 0 else 40, radio)
        kind = _KINDS.get(number, "other")
        path = [] if number == _TRACE or packet.get("path_len") == 0 else [code.lower() for code in hops_of(packet)]
        flood = "FLOOD" in str(packet.get("route_typename"))
        who = self._sender(packet, number)
        ident = packet.get("pkt_hash")
        fresh = ident is None or ident not in self.recent
        hour = self.hours.setdefault(str(int(now // HOUR)), {"air": 0, "n": 0, "again": 0, "kinds": {}})
        hour["air"] = round(hour["air"] + spent, 3)
        hour["n"] += 1
        hour["again"] += not fresh
        hour["kinds"][kind] = round(hour["kinds"].get(kind, 0) + spent, 3)
        self._air.append((now, spent))
        channel = self._channel(packet, number)
        # Pełne ranki tylko z tras, których kody wskazują jeden przekaźnik
        relays = path if flood and path and len(path[0]) >= 4 else []
        if relays:
            self._rank("air", f"f:{relays[-1]}", now, spent)
            for code in set(relays):
                self._rank("work", f"f:{code}", now)
            self._rank("way", f"{relays[0]}>{relays[-1]}", now)
            self.trails.append([round(now, 1), " ".join(relays), kind, who, round(spent, 3)])
        elif flood and not path and who and who[0] in "kr":
            self._rank("air", who, now, spent)
        if fresh:
            if number == _ADVERT:
                self._advert(packet, who, now, flood)
            elif number in (0, 7) and who:
                self._rank("poll", who, now)
            elif number in (5, 6):
                self._rank("channel", channel, now)
                if who:
                    self._rank("talk", who, now)
        self._count += 1
        row = {"id": self._count, "t": round(now, 1), "kind": kind, "type": number, "who": who, "hops": len(path)}
        row |= {"channel": channel} if channel else {}
        row |= {"to": self._target(packet, number)} if number in (0, 1, 2, 7) else {}
        row |= {"near": relays[0]} if relays else {}
        if isinstance(packet.get("snr"), int | float):
            row["snr"] = packet["snr"]
        self.live.append(row | ({} if fresh else {"again": True}))
        if ident is not None:
            if fresh:
                about = ("kind", "type", "who", "channel", "near")
                self.recent[ident] = [now, 1, {key: row[key] for key in about if key in row}]
            else:
                self.recent[ident][1] += 1

    @staticmethod
    def _body(packet: dict[str, Any]) -> str:
        return str(packet.get("pkt_payload") or "").lower()

    def _sender(self, packet: dict[str, Any], number: int) -> str:
        """Kto: k: cały klucz, b: tylko pierwszy bajt, n: podpis z kanału, pusty tekst: nie wiadomo."""
        body = self._body(packet)
        if number == _ADVERT:
            key = str(packet.get("adv_key") or body[:64]).lower()
            return f"k:{key[:12]}" if len(key) >= 12 else ""
        if number == 7:
            return f"k:{body[2:14]}" if len(body) >= 66 else ""
        if number in (0, 1, 2, 8):
            return f"b:{body[2:4]}" if len(body) >= 4 else ""
        data = packet.get("decrypted")
        text = data.get("text") if number == 5 and isinstance(data, dict) and data.get("decrypted") else None
        name, colon, _rest = str(text or "").partition(": ")
        return f"n:{name[:40]}" if colon and name else ""

    def _target(self, packet: dict[str, Any], number: int) -> str:
        body = self._body(packet)
        return f"b:{body[:2]}" if len(body) >= 4 else ""

    @staticmethod
    def _channel(packet: dict[str, Any], number: int) -> str:
        if number not in (5, 6):
            return ""
        data = packet.get("decrypted") if isinstance(packet.get("decrypted"), dict) else {}
        # Dziurę w treści dosyła integracja, a sam skrót kanału jest zawsze
        name = packet.get("chan_name") or data.get("channel_name")
        code = str(packet.get("chan_hash") or Traffic._body(packet)[:2])
        return f"#:{name}" if name else f"?:{code}"

    def _advert(self, packet: dict[str, Any], who: str, now: float, flood: bool) -> None:
        if not who:
            return
        key, body = who[2:], self._body(packet)
        row = self.nodes.get(key)
        if row is None:
            row = self.nodes[key] = ["", 0, now, now, 0, 0, 0 if self._known(key) else 1]
        name, sort = packet.get("adv_name"), packet.get("adv_type")
        row[0] = str(name)[:40] if name else row[0]
        row[1] = sort if isinstance(sort, int) else row[1]
        row[3], row[4] = now, row[4] + 1
        try:
            sent = int.from_bytes(bytes.fromhex(body[64:72]), "little") if len(body) >= 72 else packet["adv_timestamp"]
            row[5] = round(int(sent) - now)
        except (KeyError, TypeError, ValueError):
            pass
        if flood:
            self._rank("advert", who, now)  # ogłoszenie tylko dla sąsiadów nie obciąża sieci

    def _part(self, now: float) -> dict[str, Any]:
        return self.parts.setdefault(str(int(now // _PART)), {"again": [], "both": {}, "all": 0})

    def _rank(self, name: str, key: str, now: float, value: float = 1) -> None:
        if key:
            table = self._part(now).setdefault(name, {})
            table[key] = round(table.get(key, 0) + value, 3)

    # ---- porządki ----

    def finished(self, now: float) -> list[Any]:
        """Pakiety, których powtórki już nie przyjdą."""
        return [ident for ident, row in self.recent.items() if now - row[0] > _SAME]

    def close(self, idents: list[Any], others: dict[str, Traffic]) -> None:
        """Zapisz, ile razy wróciły i które inne węzły też je słyszały."""
        for ident in idents:
            at, count, about = self.recent[ident]
            part = self._part(at)
            part["all"] += 1
            for tag, other in others.items():
                part["both"][tag] = part["both"].get(tag, 0) + (ident in other.recent)
            if count > 2:
                part["again"] = sorted([*part["again"], [count, round(at), about]], key=lambda row: -row[0])[:_TOP]

    def forget(self, idents: list[Any]) -> None:
        """Po podsumowaniu, gdy żaden węzeł już ich nie potrzebuje."""
        for ident in idents:
            self.recent.pop(ident, None)

    def trim(self, now: float) -> None:
        """Zostaw tyle, ile widać w Czacie."""
        self.hours = {hour: row for hour, row in self.hours.items() if int(hour) > now // HOUR - _HOURS}
        oldest = now // _PART - _PARTS["week"]
        for part in sorted((part for part in self.parts if int(part) <= oldest), key=int):
            self._summarize(str(int(part) * _PART // DAY), self.parts.pop(part))
        self.days = {day: row for day, row in self.days.items() if int(day) > now // DAY - 30}
        for part, row in self.parts.items():
            if int(part) == now // _PART:
                continue
            self._best(row)
        while self.trails and now - self.trails[0][0] > DAY:
            self.trails.popleft()
        self.nodes = {key: row for key, row in self.nodes.items() if now - row[3] <= _FORGET}
        if len(self.nodes) > _NODES:
            self.nodes = dict(sorted(self.nodes.items(), key=lambda item: -item[1][3])[:_NODES])

    @staticmethod
    def _best(row: dict[str, Any]) -> None:
        """Zostaw początek każdego rankingu."""
        for name in RANKS:
            most = _PAIRS if name == "way" else _KEPT
            if len(row.get(name, {})) > most:
                row[name] = dict(sorted(row[name].items(), key=lambda item: -item[1])[:most])

    def _summarize(self, day: str, part: dict[str, Any]) -> None:
        """Dołóż kawałek starszy niż tydzień do sumy jego dnia."""
        row = self.days.setdefault(day, {"again": [], "both": {}, "all": 0})
        for name in (*RANKS, "both"):
            table = row.setdefault(name, {})
            for key, value in part.get(name, {}).items():
                table[key] = round(table.get(key, 0) + value, 3)
        row["all"] += part["all"]
        row["again"] = sorted([*row["again"], *part["again"]], key=lambda item: -item[0])[:_TOP]
        self._best(row)

    def data(self) -> dict[str, Any]:
        """Do zapisu."""
        return {
            "since": self.since,
            "hours": self.hours,
            "parts": self.parts,
            "days": self.days,
            "nodes": self.nodes,
            "trails": list(self.trails),
        }

    def load(self, data: dict[str, Any]) -> None:
        """Z zapisanego pliku."""
        self.since = data.get("since") or 0
        self.hours, self.parts, self.nodes = data.get("hours") or {}, data.get("parts") or {}, data.get("nodes") or {}
        self.days = data.get("days") or {}
        self.trails = deque(data.get("trails") or [], maxlen=_TRAILS)

    # ---- pokazywanie ----

    def busy(self, now: float) -> float | None:
        """Procent ostatnich 10 minut, w których węzeł słyszał nadawanie."""
        while self._air and now - self._air[0][0] > _NOW:
            self._air.popleft()
        if not self.started or now - self.started < 60:
            return None
        return min(100, round(100 * sum(spent for _at, spent in self._air) / min(_NOW, now - self.started), 1))

    def crowd(self, now: float) -> float | None:
        """Raz na 6 godzin: procent, gdy tłok trwa przy dwóch kolejnych sprawdzeniach."""
        level = self.busy(now) or 0
        self._crowded = self._crowded + 1 if level >= BUSY else 0
        if self._crowded < 2 or now - self.warned < 6 * HOUR:
            return None
        self.warned = now
        return level

    def _sums(self, span: str, now: float) -> dict[str, Any]:
        oldest = now // _PART - _PARTS[span]
        parts = [row for part, row in self.parts.items() if int(part) > oldest]
        if span == "month":
            parts += self.days.values()
        sums: dict[str, Any] = {name: Counter() for name in RANKS}
        for part in parts:
            for name in RANKS:
                sums[name].update(part.get(name, {}))
        again = [row for part in parts for row in part["again"]]
        both: Counter[str] = Counter()
        for part in parts:
            both.update(part["both"])
        return {**sums, "again": again, "both": dict(both), "all": sum(part["all"] for part in parts)}

    def shown(self, chat: Chat, station: Station, now: float) -> dict[str, Any]:
        """Cały widok „Ruch w sieci”."""
        names = Names(chat, station, self)
        this = int(now // HOUR)
        begun = max(self.since, this * HOUR)
        hours = []
        for hour, row in sorted(self.hours.items(), key=lambda item: int(item[0])):
            lasted = max(60, now - begun) if int(hour) == this else HOUR
            level = min(100, round(100 * row["air"] / lasted, 1))
            hours.append([int(hour) * HOUR, level, row["n"], row["again"], row["kinds"]])
        ranks: dict[str, Any] = {}
        for span in _PARTS:
            sums = self._sums(span, now)
            ranks[span] = {
                name: [{"who": names.who(key), "v": round(value)} for key, value in sums[name].most_common(_TOP)]
                for name in ("air", "advert", "poll", "talk", "work")
            }
            best = sums["channel"].most_common(_TOP)
            ranks[span]["channel"] = [{"channel": key, "v": round(value)} for key, value in best]
            ranks[span]["way"] = names.ways(sums["way"])
            ranks[span]["again"] = [
                {"t": at, "v": count, **names.about(about)}
                for count, at, about in sorted(sums["again"], key=lambda row: -row[0])[:_TOP]
            ]
            ranks[span]["both"], ranks[span]["all"] = sums["both"], sums["all"]
            start = (now // _PART - _PARTS[span] + 1) * _PART
            ranks[span]["from"] = max(self.since, start)
            ranks[span]["heard"] = round(
                sum(row["air"] for hour, row in self.hours.items() if int(hour) * HOUR >= start)
            )
        return {
            "node": station.tag,
            "since": self.since,
            "busy": self.busy(now),
            "limit": BUSY,
            "hours": hours,
            "ranks": ranks,
            "check": self._check(chat, station, now),
            "trails": self.trails[0][0] if self.trails else None,
        }

    def _check(self, chat: Chat, station: Station, now: float) -> dict[str, Any]:
        """Zegary, nowi, zamilkli i takie same skróty."""
        rows = [(key, row) for key, row in self.nodes.items() if row[0]]
        clock = [
            {
                "name": row[0],
                "code": key[:4],
                "off": row[5],
                "relay": row[1] in _RELAYS,
                "reset": since_reset(now + row[5]),
            }
            for key, row in rows
            if abs(row[5]) > _CLOCK and now - row[3] < _NEW
        ]
        often = [
            {"name": row[0], "code": key[:4], "every": every}
            for key, row in rows
            if row[1] in _RELAYS and (every := self._every(key, now)) and every < _OFTEN
        ]
        new = [{"name": row[0], "t": row[2]} for _key, row in rows if row[6] and now - row[2] < _NEW]

        def last(key: str, row: list[Any]) -> float:
            return max(row[3], *(station.network.seen.get(key[:size], 0) for size in (4, 6, 8)))

        quiet = [
            {"name": row[0], "code": key[:4], "t": last(key, row)}
            for key, row in rows
            if row[1] in _RELAYS and row[4] >= 3 and now - last(key, row) > _QUIET
        ]
        codes: dict[str, set[str]] = {}
        for key, (name, heard, *_spot) in chat.book.heard.items():
            if now - heard <= _NEW:
                codes.setdefault(key[:4], set()).add(name)
        same = [{"code": code, "names": sorted(found)[:4]} for code, found in codes.items() if len(found) > 1]
        return {
            "clock": sorted(clock, key=lambda row: -abs(row["off"]))[:_LISTED],
            "counts": {
                "clock": len(clock),
                "often": len(often),
                "same": len(same),
                "new": len(new),
                "quiet": len(quiet),
            },
            "often": sorted(often, key=lambda row: row["every"])[:_LISTED],
            "new": sorted(new, key=lambda row: -row["t"])[:_LISTED],
            "quiet": sorted(quiet, key=lambda row: -row["t"])[:_LISTED],
            "same": sorted(same, key=lambda row: row["code"])[:_LISTED],
        }

    def _every(self, key: str, now: float) -> float | None:
        """Co ile sekund urządzenie się ogłasza, średnio z ostatniego tygodnia."""
        oldest, row = now // _PART - _PARTS["week"], self.nodes.get(key)
        count = sum(part.get("advert", {}).get(f"k:{key}", 0) for n, part in self.parts.items() if int(n) > oldest)
        if not row or count < _ENOUGH:
            return None
        lasted = now - max(self.since, row[2], (oldest + 1) * _PART)
        return round(lasted / count) if lasted >= DAY else None

    def relay(self, chat: Chat, station: Station, key: str, now: float) -> dict[str, Any]:
        """Co z ostatniej doby przeszło przez jeden przekaźnik."""
        names, row = Names(chat, station, self), self.nodes.get(key[:12])
        kinds: Counter[str] = Counter()
        before: Counter[str] = Counter()
        after: Counter[str] = Counter()
        people: Counter[str] = Counter()
        count = total = 0
        spent = 0.0
        for _at, text, kind, who, air in self._day(now):
            total += 1
            path = text.split()
            found = [n for n, code in enumerate(path) if key.startswith(code)]
            if not found:
                continue
            count += 1
            spent += air
            kinds[kind] += air
            if who:
                people[who] += 1
            first, last = found[0], found[-1]
            # Pierwszy w trasie usłyszał samego nadawcę, ostatni podał pakiet węzłowi
            before[f"f:{path[first - 1]}" if first else ""] += 1
            after[f"f:{path[last + 1]}" if last + 1 < len(path) else ""] += 1

        def best(table: Counter[str]) -> list[dict[str, Any]]:
            return [{"who": names.who(code) if code else {}, "v": value} for code, value in table.most_common(5)]

        heard = chat.book.heard.items()
        same = {about[0] for full, about in heard if full[:4] == key[:4] and full[:12] != key[:12]}
        return {
            "count": count,
            "all": total,
            "air": round(spent),
            "kinds": {kind: round(value, 1) for kind, value in kinds.items()},
            "before": best(before),
            "after": best(after),
            "people": best(people),
            # Kod w trasie bywa wspólny, wtedy liczą się pakiety wszystkich
            "same": sorted(same)[:4],
            "clock": {"off": row[5], "t": row[3], "reset": since_reset(now + row[5])} if row and row[4] else None,
            "every": self._every(key[:12], now),
        }

    def _day(self, now: float) -> list[list[Any]]:
        return [row for row in self.trails if now - row[0] <= DAY]

    def latest(self, chat: Chat, station: Station, after: int) -> list[dict[str, Any]]:
        """Pakiety nowsze niż podany, od najnowszego."""
        names = Names(chat, station, self)
        if after > self._count:
            after = 0  # po restarcie numery idą od nowa
        return [
            {**row, **names.about(row), **({"to": names.who(row["to"])} if row.get("to") else {})}
            for row in reversed(self.live)
            if row["id"] > after
        ]

    def replay(self, chat: Chat, station: Station, start: float, relay: str = "") -> dict[str, Any]:
        """Trasy z jednej godziny: przekaźniki z położeniem i kolejne pakiety. relay: tylko przez ten jeden."""
        rows = [(row[0], row[1].split()) for row in self.trails if start <= row[0] < start + HOUR]
        if relay:
            rows = [(at, path) for at, path in rows if any(relay.startswith(code) for code in path)]
        keys = {code: chat.book.only(code) for _at, path in rows for code in path}
        spots = {key: spot for key in keys.values() if key and (spot := chat.book.place(key))}
        me = station.node.place
        far = {key for key, spot in spots.items() if me and odleglosc.km(spot, me) > 400}
        packets = []
        for at, path in rows:
            known = [key[:12] for code in path if (key := keys[code]) in spots and key not in far]
            known = [key for n, key in enumerate(known) if not n or known[n - 1] != key]
            if known:
                packets.append([round(at - start, 1), known])
        used = {key for _at, path in packets for key in path}
        return {
            "start": start,
            "me": {"name": station.node.node_name, "place": me},
            "relays": [
                {"key": key[:12], "name": self._name(chat, key), "place": spot}
                for key, spot in spots.items()
                if key[:12] in used
            ],
            "packets": packets,
        }

    @staticmethod
    def _name(chat: Chat, key: str) -> str:
        return chat.book.heard[key][0] if key in chat.book.heard else chat.book.map.get(key, key[:12])


class Names:
    """Nazwy do pokazania. Gdy wiadomo tylko tyle co nic, mówi to wprost."""

    def __init__(self, chat: Chat, station: Station, traffic: Traffic) -> None:
        """Zbierz znane urządzenia."""
        self._book = chat.book
        self._all = {key[:12].lower(): row[0] for key, row in chat.book.heard.items()}
        for item in chat.stations.values():
            contacts = {**item.node.contacts}
            self._all |= {key[:12].lower(): str(row.get("adv_name") or "") for key, row in contacts.items()}
            if item.node.key and item.node.node_name:
                self._all[item.node.key[:12].lower()] = item.node.node_name
        self._all |= {key: row[0] for key, row in traffic.nodes.items() if row[0]}
        self._first: dict[str, set[str]] = {}
        for key, name in self._all.items():
            if name:
                self._first.setdefault(key[:2], set()).add(name)

    def who(self, key: str) -> dict[str, Any]:
        """name: na pewno, maybe: jedna z podanych osób, code: nieznany."""
        kind, _, value = key.partition(":")
        if kind == "n":
            return {"name": value, "signed": True}
        if kind == "f":
            return {"name": self._book.name_of(value)}
        if kind == "k":
            return {"name": self._all[value]} if self._all.get(value) else {"code": value}
        found = sorted(self._first.get(value, ()))
        return {"maybe": found[:2], "count": len(found), "code": value} if value else {}

    def about(self, row: dict[str, Any]) -> dict[str, Any]:
        """Opis pakietu do pokazania."""
        shown = {key: row[key] for key in ("kind", "type", "channel") if key in row}
        if row.get("who"):
            shown["who"] = self.who(row["who"])
        if row.get("near"):
            shown["near"] = self._book.name_of(row["near"])
        return shown

    def ways(self, table: Counter[str]) -> list[dict[str, Any]]:
        """Skąd dokąd. Pary z tej samej okolicy (około 25 km) razem, pod nazwą najczęstszego przekaźnika."""
        areas: dict[Any, Counter[str]] = {}
        pairs: Counter[tuple[Any, Any]] = Counter()

        def area(code: str) -> Any:
            spot = self._book.place(self._book.only(code))
            return (round(spot[0] / 0.25), round(spot[1] / 0.4)) if spot else code

        for key, value in table.items():
            one, two = key.split(">")
            cells = area(one), area(two)
            for code, cell in ((one, cells[0]), (two, cells[1])):
                areas.setdefault(cell, Counter())[self._book.name_of(code)] += value
            if cells[0] != cells[1]:
                pairs[cells] += value

        def name(cell: Any) -> dict[str, Any]:
            return {"name": areas[cell].most_common(1)[0][0], "area": len(areas[cell]) > 1}

        best = pairs.most_common(_TOP)
        return [{"from": name(one), "to": name(two), "v": round(value)} for (one, two), value in best]
