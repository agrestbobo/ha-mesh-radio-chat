"""Położenia nadawców i przekaźników: odległość, mapa trasy i rekordy zasięgu."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING, Any

from homeassistant.util import dt as dt_util

from . import odleglosc

if TYPE_CHECKING:
    from .chat import Chat, Station

PERIODS = ("day", "month", "best")
TOP = 5


class Ranges:
    """Jak daleko sięga sieć."""

    def __init__(self, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._chat = chat
        self._names: dict[str, list[dict[str, Any]]] = {}
        self.records: dict[str, Any] = {}

    def learn(self) -> None:
        """Osoby po nazwie, bo na kanale nie ma klucza."""
        people: dict[str, dict[str, dict[str, Any]]] = {}
        for station in self._chat.stations.values():
            for key, item in station.node.contacts.items():
                if key not in station.node.relays:
                    people.setdefault(str(item.get("adv_name") or ""), {})[key] = item
        self._names = {name: list(items.values()) for name, items in people.items() if name}

    def _sender(self, msg: dict[str, Any]) -> odleglosc.Place | None:
        if key := msg.get("k"):
            return odleglosc.place(self._chat.contact(key))
        same = self._names.get(msg["s"], [])
        return odleglosc.place(same[0]) if len(same) == 1 else None

    def _station(self, msg: dict[str, Any]) -> Station:
        return self._chat.stations.get(msg.get("w", "")) or self._chat.station()

    def _relays(self, msg: dict[str, Any]) -> tuple[list[str], list[odleglosc.Place | None]]:
        codes = msg.get("p") or msg.get("r") or []
        return codes, [self._chat.book.place(self._chat.book.only(code)) for code in codes]

    def measure(
        self, msg: dict[str, Any], station: Station | None = None, mode: str = "auto"
    ) -> tuple[str, float] | None:
        """Ile kilometrów przeszła wiadomość. Gdy nie wiadomo, None."""
        codes, places = self._relays(msg)
        # Były przekaźniki, ale nie wiadomo które
        if not codes and msg.get("h") != 0 and mode == "route":
            return None
        me = (station or self._station(msg)).node.place
        return odleglosc.measure(mode, self._sender(msg), codes, places, me)

    def shown(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Wiadomość z odległością dla ekranu."""
        if msg.get("o") or not (found := self.measure(msg)):
            return msg
        return {**msg, "km": [found[0], round(found[1], 1)]}

    def route(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Punkty na mapę, od nadawcy do nas. Bez położenia zostaje sama nazwa."""
        codes, places = self._relays(msg)
        station = self._station(msg)
        found = self.measure(msg)
        # Skrót wskazujący przekaźnik daleko od sąsiadów to pomyłka, na mapie też jej nie ma
        sure = odleglosc.sure(self._sender(msg), codes, places, station.node.place)
        return {
            "sender": {"name": msg["s"], "place": self._sender(msg)},
            "where": self._where(msg, codes, sure, station.node.place),
            "relays": [
                {"name": self._chat.book.name_of(code), "place": place} for code, place in zip(codes, sure, strict=True)
            ],
            "me": {"name": station.node.node_name, "place": station.node.place},
            "km": [found[0], round(found[1], 1)] if found else None,
            "snr": msg.get("d"),
            "node": station.tag,
        }

    def _where(
        self,
        msg: dict[str, Any],
        codes: list[str],
        places: list[odleglosc.Place | None],
        me: odleglosc.Place | None,
    ) -> dict[str, Any] | None:
        """Gdzie jest nadawca: z advertu albo w zasięgu pierwszego przekaźnika, bo ten słyszał go wprost."""
        kind, name, place = "exact", msg["s"], self._sender(msg)
        if place is None and codes and places[0] and self._chat.book.who(codes[0])["count"] == 1:
            kind, name, place = "near", self._chat.book.name_of(codes[0]), places[0]
        if place is None:
            return None
        return {"kind": kind, "name": name, "place": place, "km": round(odleglosc.km(place, me), 1) if me else None}

    # ---- rekordy ----

    def _keys(self, moment: float) -> dict[str, str]:
        day = dt_util.as_local(dt_util.utc_from_timestamp(moment)).date().isoformat()
        return {"day": day, "month": day[:7], "best": ""}

    def add(self, conv: str, msg: dict[str, Any]) -> dict[str, Any] | None:
        """Sprawdź, czy to rekord. Zwraca wpis, gdy pobity został rekord wszech czasów."""
        settings = self._chat.settings
        codes = msg.get("p") or []
        # Krótki skrót mógłby wskazać zły przekaźnik i zrobić fałszywy rekord
        if (
            not settings["records"]
            or conv in settings["records_skip"]
            or msg.get("o")
            or not codes
            or any(len(code) < 4 for code in codes)
            or msg["t"] < self.records.get("since", 0)
            or (found := self.measure(msg)) is None
            or found[0] != "route"
        ):
            return None
        row = {
            "km": round(found[1], 1),
            "c": conv,
            **{key: msg[key] for key in ("t", "s", "p", "h", "k", "w", "d") if key in msg},
        }
        best = self.records.get("best")
        before = best["rows"][0]["km"] if best else None
        who = self._who(row)
        for period, stamp in self._keys(msg["t"]).items():
            old = self.records.get(period)
            if old is None or stamp > old["for"]:
                self.records[period] = {"for": stamp, "rows": [row]}
            elif stamp == old["for"]:
                # Jeden nadawca ma jedno miejsce. Przy remisie zostaje ten, kto był pierwszy
                mine = next((item for item in old["rows"] if self._who(item) == who), None)
                if mine and mine["km"] >= row["km"]:
                    continue
                rows = [*(item for item in old["rows"] if item is not mine), row]
                old["rows"] = sorted(rows, key=lambda item: -item["km"])[:TOP]
        return row if before is not None and row["km"] > before else None

    @staticmethod
    def _who(row: dict[str, Any]) -> str:
        return row.get("k") or row["s"]

    def load(self, saved: dict[str, Any] | None) -> bool:
        """Wczytaj zapisane. Zwraca, czy trzeba dopełnić listę z historii."""
        self.records = dict(saved or {})
        # Do wersji 0.17 był jeden rekord na okres
        old = [period for period in PERIODS if "km" in self.records.get(period, {})]
        for period in old:
            row = self.records[period]
            self.records[period] = {"for": row["for"], "rows": [{k: v for k, v in row.items() if k != "for"}]}
        return bool(old) or not self.records

    def recount(self, messages: dict[str, list[dict[str, Any]]]) -> None:
        """Policz z historii, np. gdy mapa podała położenia. Zapisane rekordy zostają."""
        for conv, items in messages.items():
            for msg in items:
                self.add(conv, msg)

    def clear(self) -> None:
        """Od teraz liczy od nowa, bez wiadomości z historii."""
        self.records = {"since": time.time()}

    def listed(self) -> dict[str, Any]:
        """Do panelu. Wczorajszy rekord nie jest rekordem dnia."""
        now = self._keys(time.time())
        return {
            period: [{**row, "name": self._chat.name_of(row["c"]), "route": self.route(row)} for row in found["rows"]]
            for period in PERIODS
            if (found := self.records.get(period)) and found["for"] == now[period]
        }
