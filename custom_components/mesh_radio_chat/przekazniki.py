"""Pamięć przekaźników: usłyszane przez nasze węzły i, na życzenie, z oficjalnej mapy MeshCore."""

from __future__ import annotations

import codecs
from collections.abc import Iterator
import json
import logging
import math
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from . import odleglosc
from .const import DOMAIN, VERSION
from .stan import METER

_LOGGER = logging.getLogger(__name__)
MAP_URL = "https://map.meshcore.io/api/v1/nodes"
DAY = 86400
EVERY = {"day": DAY, "week": 7 * DAY, "month": 30 * DAY}  # „manual” nigdy samo
KEEP_DAYS = (30, 90, 180, 365, 0)  # 0 = nie usuwaj
_PAGE = 50
_RETRY = 6 * 3600  # po nieudanym pobraniu nie próbuj co 10 minut
_HEARD_MAX = 10000
_LONGEST = 1_000_000  # znaków, jeden wpis ma kilkaset
_BIGGEST = 300_000_000  # bajtów, zabezpieczenie przed pomyłką po drugiej stronie
_TYPES = (2, 3)  # przekaźnik i serwer pokojów
_MARGIN = 0.3  # stopnia, około 20–30 km za granicą
RANGES = ("", "near", "country", "neighbours")

# Uproszczone granice: [zachód, południe, wschód, północ]
COUNTRIES: dict[str, tuple[float, float, float, float]] = {
    "AL": (19.3, 39.6, 21.1, 42.7),
    "AT": (9.5, 46.4, 17.2, 49.1),
    "AU": (113.3, -43.7, 153.6, -10.6),
    "BA": (15.7, 42.5, 19.7, 45.3),
    "BE": (2.5, 49.5, 6.4, 51.5),
    "BG": (22.3, 41.2, 28.7, 44.3),
    "BY": (23.2, 51.2, 32.8, 56.2),
    "CA": (-141.0, 41.7, -52.6, 83.1),
    "CH": (5.9, 45.8, 10.5, 47.9),
    "CY": (32.2, 34.5, 34.6, 35.7),
    "CZ": (12.1, 48.5, 18.9, 51.1),
    "DE": (5.9, 47.2, 15.1, 55.1),
    "DK": (8.0, 54.5, 15.2, 57.8),
    "EE": (21.7, 57.5, 28.2, 59.7),
    "ES": (-9.4, 35.9, 4.4, 43.8),
    "FI": (19.5, 59.7, 31.6, 70.1),
    "FR": (-5.2, 41.3, 9.6, 51.1),
    "GB": (-8.7, 49.8, 1.8, 60.9),
    "GR": (19.3, 34.8, 28.3, 41.8),
    "HR": (13.4, 42.3, 19.5, 46.6),
    "HU": (16.1, 45.7, 22.9, 48.6),
    "IE": (-10.6, 51.4, -5.9, 55.4),
    "IS": (-24.6, 63.3, -13.4, 66.6),
    "IT": (6.6, 36.6, 18.6, 47.1),
    "LT": (20.9, 53.9, 26.9, 56.5),
    "LU": (5.7, 49.4, 6.6, 50.2),
    "LV": (20.9, 55.6, 28.3, 58.1),
    "MD": (26.6, 45.4, 30.2, 48.5),
    "ME": (18.4, 41.8, 20.4, 43.6),
    "MK": (20.4, 40.8, 23.1, 42.4),
    "MT": (14.1, 35.8, 14.6, 36.1),
    "NL": (3.3, 50.7, 7.3, 53.6),
    "NO": (4.5, 57.9, 31.2, 71.2),
    "NZ": (166.4, -47.3, 178.6, -34.3),
    "PL": (14.1, 49.0, 24.2, 54.9),
    "PT": (-9.6, 36.9, -6.1, 42.2),
    "RO": (20.2, 43.6, 29.8, 48.3),
    "RS": (18.8, 42.2, 23.1, 46.2),
    "SE": (10.9, 55.3, 24.2, 69.1),
    "SI": (13.3, 45.4, 16.7, 46.9),
    "SK": (16.8, 47.7, 22.6, 49.7),
    "UA": (22.1, 44.3, 40.3, 52.4),
    "US": (-125.0, 24.4, -66.9, 49.5),
    "ZA": (16.4, -34.9, 32.9, -22.1),
}


class Area:
    """Czy przekaźnik leży w wybranym zakresie."""

    def __init__(self, kind: str, km: int, country: str | None, home: tuple[float, float]) -> None:
        """Bez znanego kraju zostaje okolica domu."""
        self._home, self._km = home, km
        self._boxes: list[tuple[float, float, float, float]] = []
        if kind != "near" and (box := COUNTRIES.get(country or "")):
            wide = (box[0] - _MARGIN, box[1] - _MARGIN, box[2] + _MARGIN, box[3] + _MARGIN)
            self._boxes = [wide]
            if kind == "neighbours":
                self._boxes += [
                    other
                    for other in COUNTRIES.values()
                    if other[0] <= wide[2] and other[2] >= wide[0] and other[1] <= wide[3] and other[3] >= wide[1]
                ]
        elif kind != "near":
            self._km = 500

    def has(self, lat: float, lon: float) -> bool:
        """Położenie w stopniach."""
        if self._boxes:
            return any(west <= lon <= east and south <= lat <= north for west, south, east, north in self._boxes)
        a, b = math.radians(self._home[0]), math.radians(lat)
        turn = math.sin((b - a) / 2) ** 2
        turn += math.cos(a) * math.cos(b) * math.sin(math.radians(lon - self._home[1]) / 2) ** 2
        return 12742 * math.asin(math.sqrt(min(1, turn))) <= self._km


class Reader:
    """Czyta długą tablicę JSON po kawałku, żeby cała lista świata nie zajęła pamięci."""

    def __init__(self, area: Area) -> None:
        """Zostają tylko przekaźniki z zakresu."""
        self._area = area
        self._text = ""
        self._open = False
        self._utf = codecs.getincrementaldecoder("utf-8")("replace")
        self._json = json.JSONDecoder()
        self.seen = 0
        self.found: dict[str, str] = {}
        self.spots: dict[str, list[float]] = {}

    def _items(self) -> Iterator[Any]:
        if not self._open:
            start = self._text.find("[")
            if start < 0:
                return
            self._text, self._open = self._text[start + 1 :], True
        at = 0
        while True:
            while at < len(self._text) and self._text[at] in " \r\n\t,":
                at += 1
            try:
                item, at = self._json.raw_decode(self._text, at)
            except json.JSONDecodeError:
                break  # koniec kawałka w środku wpisu, reszta przyjdzie zaraz
            yield item
        self._text = self._text[at:]

    def feed(self, chunk: bytes) -> None:
        """Kolejny kawałek odpowiedzi."""
        self._text += self._utf.decode(chunk)
        for item in self._items():
            self.seen += 1
            if not isinstance(item, dict) or item.get("type") not in _TYPES:
                continue
            key, name = str(item.get("public_key") or "").lower(), " ".join(str(item.get("adv_name") or "").split())
            try:
                lat, lon = float(item["adv_lat"]), float(item["adv_lon"])
                int(key, 16)
            except (KeyError, TypeError, ValueError, OverflowError):
                continue
            if len(key) == 64 and name and (lat or lon) and self._area.has(lat, lon):
                self.found[key] = name[:40]
                self.spots[key] = [round(lat, 4), round(lon, 4)]
        if len(self._text) > _LONGEST:
            raise ValueError("uszkodzona lista")


class Book:
    """Nazwy przekaźników po skrócie klucza, którym podpisują się w trasie."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Pusta, dopóki nie wczyta się plik."""
        self._hass = hass
        self._store: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.relays", private=True)
        self.size = 0  # ile bajtów miała ostatnio pobrana mapa
        self._memory: dict[str, list[Any]] = {}  # klucz: [nazwa, kiedy ostatnio słyszany, ew. położenie z advertu]
        self._now: dict[str, list[Any]] = {}  # to, co teraz zna integracja MeshCore
        self.heard: dict[str, list[Any]] = {}
        self.map: dict[str, str] = {}
        self.spots: dict[str, list[float]] = {}  # położenia z mapy, dla odległości w odpowiedziach bota
        self.at: float | None = None  # kiedy pobrano mapę
        self._area: list[Any] = []  # dla jakiego zakresu
        self._tried = 0.0
        self.error = ""
        self.busy = self._stopped = False
        self._index: dict[str, tuple[list[str], list[str]]] = {}

    async def async_load(self, settings: dict[str, Any]) -> None:
        """Wczytaj zapamiętane."""
        data = await self._store.async_load() or {}
        self.size = data.get("size") or 0
        self._memory, self.map = data.get("heard") or {}, data.get("map") or {}
        self.at, self._area, self.spots = data.get("at"), data.get("area") or [], data.get("spots") or {}
        self._rebuild(settings["relay_keep"])

    def _data(self) -> dict[str, Any]:
        return {
            "heard": self._memory,
            "map": self.map,
            "spots": self.spots,
            "at": self.at,
            "area": self._area,
            "size": self.size,
        }

    def _save(self) -> None:
        self._store.async_delay_save(self._data, 30)

    async def async_stop(self) -> None:
        """Zapisz od razu, żeby spóźniony zapis nie nadpisał nowszych danych po przeładowaniu."""
        self._stopped = True
        if self._memory or self.map:
            await self._store.async_save(self._data())

    def _rebuild(self, keep: bool = True) -> None:
        self.heard = {**self._memory, **self._now} if keep else dict(self._now)
        index: dict[str, tuple[list[str], list[str]]] = {}
        for place, keys in enumerate((self.heard, self.map)):
            for key in keys:
                if place and key in self.heard:
                    continue
                for size in (2, 4, 6, 8):
                    index.setdefault(key[:size], ([], []))[place].append(key)
        self._index = index

    def learn(
        self,
        relays: dict[str, str],
        seen: dict[str, float],
        settings: dict[str, Any],
        places: dict[str, tuple[float, float]] | None = None,
    ) -> None:
        """Weź to, co zna integracja, zapamiętaj i usuń dawno niesłyszane."""
        now, keep, days = time.time(), settings["relay_keep"], settings["relay_days"]
        # Zegar nadawcy bywa z przyszłości
        fresh = {key.lower(): [name, min(now, seen.get(key) or now)] for key, name in relays.items()}
        for key, row in fresh.items():
            # Bez położenia w ostatnim advercie obowiązuje poprzednie
            row += [round(value, 4) for value in (places or {}).get(key, ())] or self._memory.get(key, [])[2:]
        names_changed = {k: (v[0], v[2:]) for k, v in fresh.items()} != {k: (v[0], v[2:]) for k, v in self._now.items()}
        self._now = fresh
        changed = False
        if keep:
            oldest = now - days * DAY if days else 0
            for key, row in fresh.items():
                old = self._memory.get(key)
                # Sama godzina nie jest warta zapisu na dysk co kilka minut
                if row[1] >= oldest and (
                    old is None or old[0] != row[0] or old[2:] != row[2:] or row[1] - old[1] > DAY / 4
                ):
                    self._memory[key] = row
                    changed = True
            stale = [key for key, row in self._memory.items() if row[1] < oldest]
            if len(self._memory) - len(stale) > _HEARD_MAX:
                newest = sorted(self._memory, key=lambda key: -self._memory[key][1])
                stale = newest[_HEARD_MAX:]
            for key in stale:
                del self._memory[key]
                changed = True
        if changed:
            self._save()
        if changed or names_changed:
            self._rebuild(keep)

    def use(self, settings: dict[str, Any]) -> None:
        """Po włączeniu albo wyłączeniu pamięci."""
        self._rebuild(settings["relay_keep"])

    def forget(self, key: str, settings: dict[str, Any]) -> None:
        """Usuń jeden wpis. Wróci, gdy węzeł znów go usłyszy."""
        for place in (self._memory, self._now, self.map, self.spots):
            for full in [item for item in place if item.startswith(key)]:
                del place[full]
        self._rebuild(settings["relay_keep"])
        self._save()

    async def async_clear(self, settings: dict[str, Any], only_heard: bool = False) -> None:
        """Usuń bazę razem z plikiem w danych Home Assistanta."""
        self._memory = {}
        if not only_heard:
            self.map, self.spots, self.at, self._area, self.error = {}, {}, None, [], ""
        self._rebuild(settings["relay_keep"])
        if self.map:
            self._save()
        else:
            await self._store.async_remove()

    def rows(self, text: str, start: int, order: str = "new", me: tuple[float, float] | None = None) -> dict[str, Any]:
        """Jedna strona listy. Szuka w nazwie i na początku klucza."""
        text = text.strip().lower()
        everything = [(key, row[0], row[1]) for key, row in self.heard.items()]
        everything += [(key, name, None) for key, name in self.map.items() if key not in self.heard]
        found = [item for item in everything if text in item[1].lower() or item[0].startswith(text)]

        def far(key: str) -> float | None:
            return round(odleglosc.km(spot, me), 1) if me and (spot := self.place(key)) else None

        # Czego nie wiadomo (nigdy nie słyszany, bez położenia), to na końcu
        if order == "name":
            found.sort(key=lambda item: item[1].lower())
        elif order == "near":
            away = {item[0]: far(item[0]) for item in found}
            found.sort(key=lambda item: (away[item[0]] is None, away[item[0]] or 0, item[1].lower()))
        else:
            sign = 1 if order == "old" else -1
            found.sort(key=lambda item: (item[2] is None, sign * (item[2] or 0), item[1].lower()))
        page = [
            {"key": key[:12], "name": name, "heard": heard, "map": key in self.map}
            | ({"km": away} if (away := far(key)) is not None else {})
            for key, name, heard in found[start : start + _PAGE]
        ]
        return {"rows": page, "count": len(found)}

    def _found(self, code: str) -> tuple[list[str], list[str]]:
        code = code.lower()
        if len(code) in (2, 4, 6, 8):
            return self._index.get(code, ([], []))
        return [key for key in self.heard if key.startswith(code)], []

    def name_of(self, code: str) -> str:
        """Nazwa albo sam kod, gdy nie wiadomo, kto to."""
        heard, listed = self._found(code)
        names = sorted({self.heard[key][0] for key in heard})
        if 0 < len(names) <= 2:
            return " / ".join(names)
        # Skrót jednobajtowy pasuje na mapie do wielu, więc nazwa byłaby zgadywaniem
        if not names and len(code) >= 4 and len(listed) == 1:
            return self.map[listed[0]]
        return code.lower()

    def only(self, code: str) -> str | None:
        """Klucz przekaźnika, gdy skrót pasuje tylko do jednego. Te same zasady co przy nazwie."""
        if not _is_code(code):  # stara wiadomość, w której zapisała się sama nazwa
            same = [key for key, row in self.heard.items() if row[0] == code]
            return same[0] if len(same) == 1 else None
        heard, listed = self._found(code)
        if heard:
            return heard[0] if len(heard) == 1 else None
        return listed[0] if len(code) >= 4 and len(listed) == 1 else None

    def place(self, key: str | None) -> tuple[float, float] | None:
        """Położenie: najpierw usłyszane od przekaźnika, dopiero potem z mapy."""
        spot = self.heard.get(key or "", [])[2:] or self.spots.get(key or "")
        return (spot[0], spot[1]) if spot else None

    def who(self, code: str) -> dict[str, Any]:
        """Do okienka po kliknięciu. Zamiast kodu może przyjść nazwa ze starej wiadomości."""
        heard, listed = self._found(code) if _is_code(code) else ([], [])
        if not heard and not listed:
            names = set(code.split(" / "))
            heard = [key for key, row in self.heard.items() if row[0] in names]
            listed = [key for key, name in self.map.items() if name in names and key not in self.heard]
        rows = [{"name": self.heard[key][0], "key": key[:12], "heard": True, "place": self.place(key)} for key in heard]
        rows += [{"name": self.map[key], "key": key[:12], "heard": False, "place": self.place(key)} for key in listed]
        return {"code": code, "count": len(rows), "found": rows[:8]}

    def examples(self) -> list[str]:
        """Dwie nazwy do podglądu odpowiedzi bota."""
        return [row[0] for row in list(self.heard.values())[:2]]

    def status(self) -> dict[str, Any]:
        """Dla karty w Ustawieniach."""
        return {"heard": len(self.heard), "map": len(self.map), "at": self.at, "error": self.error, "busy": self.busy}

    # ---- oficjalna mapa ----

    def _wanted(self, settings: dict[str, Any]) -> list[Any]:
        kind = settings["relay_map"]
        return [kind, settings["relay_km"] if kind == "near" else 0, self._hass.config.country]

    def outdated(self, settings: dict[str, Any]) -> bool:
        """Czy pobrana lista jest dla innego zakresu niż wybrany."""
        return bool(self._area) and self._wanted(settings) != self._area

    def due(self, settings: dict[str, Any], now: float) -> bool:
        """Czy pora pobrać. Przy „tylko ręcznie” nigdy samo."""
        every = EVERY.get(settings["relay_every"])
        if not settings["relay_map"] or not every or self.busy or now - self._tried < _RETRY:
            return False
        # Lista sprzed 0.6.0 nie ma położeń
        if self.map and not self.spots:
            return True
        return self._wanted(settings) != self._area or now - (self.at or 0) > every

    def forget_map(self, settings: dict[str, Any]) -> None:
        """Wyłączone pobieranie usuwa pobrane nazwy, usłyszane zostają."""
        self.map, self.spots, self.at, self._area, self.error, self._tried = {}, {}, None, [], "", 0.0
        self._rebuild(settings["relay_keep"])
        self._save()

    async def async_download(self, settings: dict[str, Any], changed: CALLBACK_TYPE) -> None:
        """Pobierz listę świata i zostaw tylko wybrany zakres."""
        if self.busy or not settings["relay_map"]:
            return
        self.busy, self.error, self._tried = True, "", time.time()
        wanted = self._wanted(settings)
        config = self._hass.config
        area = Area(wanted[0], settings["relay_km"], config.country, (config.latitude, config.longitude))
        reader, size = Reader(area), 0
        try:
            session = async_get_clientsession(self._hass)
            agent = f"ha-mesh-radio-chat/{VERSION} (+https://github.com/agrestbobo/ha-mesh-radio-chat)"
            async with session.get(MAP_URL, headers={"User-Agent": agent}, timeout=_timeout()) as answer:
                answer.raise_for_status()
                async for chunk in answer.content.iter_chunked(262144):
                    size += len(chunk)
                    if size > _BIGGEST:
                        raise ValueError("za duża odpowiedź")
                    await self._hass.async_add_executor_job(METER.aside, reader.feed, chunk)
            if not reader.seen:
                raise ValueError("pusta lista")
        except Exception as err:  # noqa: BLE001 - brak mapy nie może zatrzymać czatu
            _LOGGER.warning("Nie pobrano listy przekaźników z mapy: %s", err)
            self.error = "download"
        else:
            if self._stopped:
                return
            self.map, self.spots, self.at, self._area = reader.found, reader.spots, time.time(), wanted
            self.size = size
            self._rebuild(settings["relay_keep"])
            self._save()
        finally:
            self.busy = False
            changed()


def _timeout() -> Any:
    from aiohttp import ClientTimeout

    return ClientTimeout(total=900, sock_read=60)


def _is_code(text: str) -> bool:
    return len(text) in (2, 4, 6, 8) and all(char in "0123456789abcdefABCDEF" for char in text)
