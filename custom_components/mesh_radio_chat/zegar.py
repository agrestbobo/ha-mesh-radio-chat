"""Zegary: wzorzec czasu → Home Assistant → węzeł → przekaźnik.

Każdy krok rusza tylko wtedy, gdy poprzedni jest dobry. Sam czat poprawia jedynie przekaźniki,
które się spóźniają i które wybrał administrator. Cofnąć zegar można tylko z ponownym uruchomieniem
przekaźnika, więc robi to wyłącznie przycisk.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
import logging
import os
import re
import struct
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback

from .logic import relay_news
from .podstawa import NetworkError

if TYPE_CHECKING:
    from .chat import Chat, Station

_LOGGER = logging.getLogger(__name__)
DAY = 86400
LIMIT = 120  # sekund, od tylu zegar przekaźnika jest zły
_EXACT = 5  # sekund, o tyle może się różnić Home Assistant od wzorca i węzeł od Home Assistanta
_TRUST = 7 * DAY  # tyle starczy dobre sprawdzenie, gdy nie ma internetu
_OLD = 7 * DAY  # starszy odczyt zegara przekaźnika już nic nie mówi
_ASK = (DAY, DAY / 4)  # sekund: tak stary odczyt trzeba odnowić, a tyle odczekać po nieudanym pytaniu
_AUTO = (1, 6)  # tyle razy na dobę czat sam ustawia zegar: spóźniony i cofnięty po restarcie
_RETRY = 3600  # po nieudanym sprawdzeniu wzorca
_DOUBT = 3600  # sekund między pytaniami, gdy ogłoszenie podaje zły czas
_WAIT = 4  # sekund na odpowiedź serwera czasu
_BOOT = (45, 20, 20)  # sekund, po których przekaźnik po restarcie powinien już odpowiadać
_SAME = 90  # sekund, o tyle może się różnić ta sama chwila startu z dwóch odczytów
_RESET = 1715770351  # 15 maja 2024, od tej chwili MeshCore liczy czas, gdy straci zegar
_FRESH = 200 * DAY  # tyle po tej dacie zegar wygląda jeszcze na wyzerowany
# Od czego jeszcze zaczynają zegary różnych płytek: 1970 (układ bez pamięci czasu) i 2000 (kostka zegara
# bez baterii). Takich dat nikt nie ustawia, więc poznajemy je także po latach pracy bez restartu
_STARTS = ((_RESET, _FRESH), (946684800, 1000 * DAY), (0, 1000 * DAY))
_EPOCH = 2208988800  # NTP liczy od 1900 roku
# Tempus to urzędowy wzorzec czasu Głównego Urzędu Miar
SERVERS = {"PL": ("tempus1.gum.gov.pl", "tempus2.gum.gov.pl", "pool.ntp.org")}
_OTHER = ("pool.ntp.org", "time.cloudflare.com")


class _Ask(asyncio.DatagramProtocol):
    """Jedno pytanie do serwera czasu."""

    def __init__(self) -> None:
        self.done: asyncio.Future[tuple[bytes, float]] = asyncio.get_running_loop().create_future()

    def datagram_received(self, data: bytes, _addr: Any) -> None:
        if not self.done.done():
            self.done.set_result((data, time.time()))

    def error_received(self, exc: Exception) -> None:
        if not self.done.done():
            self.done.set_exception(exc)


def read_reply(data: bytes, mark: bytes, sent: float, got: float) -> float:
    """O ile sekund zegar Home Assistanta spieszy. Dodatnia liczba: spieszy."""
    if len(data) < 48 or data[24:32] != mark or data[0] & 7 != 4 or not 1 <= data[1] <= 15 or data[0] >> 6 == 3:
        raise ValueError("zła odpowiedź serwera czasu")
    came, went = (
        whole - _EPOCH + part / 2**32 for whole, part in (struct.unpack("!II", data[i : i + 8]) for i in (32, 40))
    )
    return ((sent - came) + (got - went)) / 2


async def async_offset(server: str) -> float:
    """Zapytaj serwer czasu (NTP)."""
    transport, asked = await asyncio.get_running_loop().create_datagram_endpoint(_Ask, remote_addr=(server, 123))
    try:
        mark = os.urandom(8)
        sent = time.time()
        transport.sendto(b"\x23" + bytes(39) + mark)
        async with asyncio.timeout(_WAIT):
            data, got = await asked.done
        return read_reply(data, mark, sent, got)
    finally:
        transport.close()


def since_reset(moment: float) -> int | None:
    """Ile sekund temu zegar zaczął od zera. None, gdy wskazuje inną datę."""
    return next((round(moment - start) for start, fresh in _STARTS if 0 <= moment - start < fresh), None)


def read_clock(text: str) -> float | None:
    """Czas z odpowiedzi przekaźnika „12:05 - 27/12/2026 UTC”. Podaje tylko minuty, więc bierzemy środek."""
    found = re.search(r"(\d{1,2}):(\d{2}) - (\d{1,2})/(\d{1,2})/(\d{4}) UTC", text)
    if not found:
        return None
    hour, minute, day, month, year = map(int, found.groups())
    try:
        return datetime(year, month, day, hour, minute, 30, tzinfo=UTC).timestamp()
    except ValueError:
        return None


class Clocks:
    """Zegary przekaźników dodanych w integracji MeshCore."""

    def __init__(self, chat: Chat, offset: Callable[[str], Awaitable[float]] = async_offset) -> None:
        """Przygotuj pamięć."""
        self._chat = chat
        self._offset = offset
        self.home: dict[str, Any] = {}  # sprawdzenie Home Assistanta: at, off, server, tried
        self.rows: dict[str, dict[str, Any]] = {}  # przekaźnik: at, off, asked, did, told, why
        self._lock = asyncio.Lock()
        self._tasks: set[asyncio.Task[None]] = set()

    def load(self, data: dict[str, Any]) -> None:
        """Z zapisanego pliku."""
        self.home, self.rows = data.get("home") or {}, data.get("rows") or {}

    def data(self) -> dict[str, Any]:
        """Do zapisu."""
        return {"home": self.home, "rows": self.rows}

    # ---- Home Assistant ----

    def _servers(self) -> tuple[str, ...]:
        if own := self._chat.settings["time_server"]:
            return (own,)
        return SERVERS.get(self._chat.hass.config.country, _OTHER)

    async def async_home(self, now: float, force: bool = False) -> str:
        """Czy czas Home Assistanta zgadza się ze wzorcem: ok, wrong albo unsure."""
        wait = _RETRY if self.home.get("failed") else DAY
        if force or not 0 <= now - self.home.get("tried", 0) < wait:
            self.home |= {"tried": now, "failed": True}
            for server in self._servers():
                try:
                    off = await self._offset(server)
                except (OSError, TimeoutError, ValueError) as err:
                    _LOGGER.debug("Serwer czasu %s: %s", server, err)
                    continue
                self.home |= {"at": now, "off": round(off, 1), "server": server, "failed": False}
                break
        return self.state(now)

    def state(self, now: float) -> str:
        """Wynik ostatniego sprawdzenia."""
        if not 0 <= now - self.home.get("at", 0) <= _TRUST:
            return "unsure"
        return "ok" if abs(self.home["off"]) <= _EXACT else "wrong"

    # ---- przekaźniki ----

    def reading(self, station: Station, key: str) -> tuple[float, float] | None:
        """Ostatnio poznana różnica i kiedy: z ogłoszenia albo z odpowiedzi."""
        row, found = self.rows.get(key, {}), station.traffic.nodes.get(key)
        best = (row["off"], row["at"]) if "at" in row else None
        if found and found[4] and (best is None or found[3] > best[1]):
            best = (found[5], found[3])
        # Zegar płytki bez podtrzymania rusza po restarcie od nowa, więc wcześniejszy odczyt nic nie mówi
        return None if best and best[1] < row.get("boot", 0) else best

    @callback
    def async_boot(self, station: Station, key: str, moment: float) -> bool:
        """Przekaźnik uruchomił się ponownie. True, gdy trzeba na nowo sprawdzić zegar."""
        row = self._row(key)
        # Czas działania ma sekundę dokładności, a odpowiedź idzie przez radio
        if moment <= row.get("boot", 0) + _SAME:
            return False
        row["boot"] = moment
        return self.reading(station, key) is None

    @callback
    def async_follow(self, station: Station, key: str, wait: bool = False) -> None:
        """Po restarcie sprawdź zegar, a pilnowany od razu ustaw."""
        task = self._chat.hass.async_create_background_task(
            self._after_boot(station, key, _BOOT if wait else (0,)), "mesh_radio_chat zegar"
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    @callback
    def async_close(self) -> None:
        """Przerwij czekanie na przekaźniki."""
        for task in self._tasks:
            task.cancel()

    async def _after_boot(self, station: Station, key: str, waits: tuple[int, ...]) -> None:
        for wait in waits:
            await asyncio.sleep(wait)
            try:
                await self.async_ask(station, key)
            except NetworkError as err:
                _LOGGER.debug("Zegar po restarcie %s: %s", key, err)
                continue
            if key in self._chat.settings["clock_relays"]:
                await self._watch(station, key, time.time(), await self.async_home(time.time()))
            self._chat.async_relays_changed(station)
            return

    def shown(self, station: Station, key: str) -> dict[str, Any]:
        """Do karty „Zegar”."""
        row, now, found = self.rows.get(key, {}), time.time(), self.reading(station, key)
        return {
            "on": key in self._chat.settings["clock_relays"],
            "off": found[0] if found else None,
            "at": found[1] if found else None,
            "reset": since_reset(now + found[0]) if found else None,
            "did": row.get("did"),
            "why": row.get("why", ""),
            "spent": self._spent(row, found, now) if key in self._chat.settings["clock_relays"] else None,
            "bad": bool(found) and abs(found[0]) > LIMIT,
            "ahead": bool(found) and found[0] > LIMIT,
            "home": {"state": self.state(now), **{key: self.home.get(key) for key in ("at", "off", "server", "tried")}},
        }

    @staticmethod
    def _spent(row: dict[str, Any], found: tuple[float, float] | None, now: float) -> int | None:
        """Ile razy czat już dziś ustawił zegar, jeśli wyczerpał limit, a zegar dalej się spóźnia."""
        if not found or found[0] >= -LIMIT:
            return None
        limit = _AUTO[since_reset(now + found[0]) is not None]
        return limit if len([moment for moment in row.get("autos", []) if now - moment < DAY]) >= limit else None

    def _row(self, key: str) -> dict[str, Any]:
        return self.rows.setdefault(key, {})

    async def _ready(self, station: Station, force: bool) -> None:
        """Czy czas, który dostanie przekaźnik, będzie dobry."""
        state = await self.async_home(time.time())
        if state == "wrong" or (state == "unsure" and not force):
            raise NetworkError("clock_home" if state == "wrong" else "clock_unsure")
        # Przekaźnik dostaje czas węzła, a nie Home Assistanta
        drift = await station.manager.async_drift()
        if drift is not None and abs(drift) > _EXACT:
            try:
                await station.manager.async_set("clock", None)
            except NetworkError as err:
                _LOGGER.debug("Zegar węzła: %s", err)
            drift = await station.manager.async_drift()
        if drift is None or abs(drift) > _EXACT:
            raise NetworkError("clock_node")

    async def async_ask(self, station: Station, key: str) -> None:
        """Zapytaj przekaźnik o czas przez radio."""
        row = self._row(key)
        row["asked"] = time.time()
        moment = read_clock(await station.manager.async_relay_text(key, "clock"))
        if moment is None:
            raise NetworkError("no_reply")
        off = round(moment - time.time())
        # Odpowiedź ma tylko minuty, więc mniejszej różnicy nie widać
        row |= {"off": 0 if abs(off) <= 60 else off, "at": time.time()}

    async def _sync(self, station: Station, key: str) -> None:
        try:
            answer = await station.manager.async_relay_text(key, "clock sync")
        except NetworkError as err:
            if err.code != "no_reply":
                raise
            # Mogła zginąć sama odpowiedź, więc decyduje zegar przekaźnika
            await self.async_ask(station, key)
            if abs(self._row(key)["off"]) > _EXACT:
                raise
            answer = "OK"
        if not answer.strip().upper().startswith("OK"):
            raise NetworkError("clock_ahead" if "backward" in answer.lower() else "refused", answer.strip()[:120])
        self._row(key).update({"off": 0, "at": time.time(), "why": ""})

    async def async_set(self, station: Station, key: str, force: bool = False) -> None:
        """Ustaw zegar, który się spóźnia."""
        async with self._lock:
            await self._ready(station, force)
            self._row(key)["did"] = time.time()
            await self._sync(station, key)

    async def async_repair(self, station: Station, key: str, force: bool = False) -> None:
        """Wyzeruj zegar, uruchom przekaźnik ponownie i ustaw go od nowa. Tylko z przycisku."""
        async with self._lock:
            await self._ready(station, force)
            row, found = self._row(key), self.reading(station, key)
            if found and row.get("at") != found[1]:
                # Podrobione ogłoszenie nie może doprowadzić do zbędnego restartu
                try:
                    await self.async_ask(station, key)
                except NetworkError as err:
                    _LOGGER.debug("Zegar przekaźnika %s: %s", key, err)
                else:
                    if row["off"] <= LIMIT:
                        return
            await station.manager.async_relay_text(key, "clkreboot", answer=False)
            row["boot"] = time.time()
            self._chat.guard.restarted(key)
            # Gdyby dalej się nie udało, wiadomo już, że się spóźnia, a nie spieszy
            row |= {"did": time.time(), "off": round(_RESET - time.time()), "at": time.time(), "why": "clock_reset"}
            for number, wait in enumerate(_BOOT, 1):
                await asyncio.sleep(wait)
                try:
                    await self._sync(station, key)
                    return
                except NetworkError as err:
                    if number == len(_BOOT):
                        raise NetworkError("clock_reset") from err

    async def async_tick(self, now: float) -> list[tuple[str, float | None]]:
        """Co 10 minut. Zwraca to, o czym trzeba powiedzieć: nazwa i różnica, a „” to Home Assistant."""
        chosen, news = self._chat.settings["clock_relays"], []
        self.rows = {key: row for key, row in self.rows.items() if key in chosen or now - row.get("at", now) < 30 * DAY}
        if not chosen:
            return []
        state = await self.async_home(now)
        if state == "wrong" and not self.home.get("told"):
            news.append(("", self.home["off"]))
        if state != "unsure":
            self.home["told"] = state == "wrong"
        for station in self._chat.stations.values():
            if not station.node.online or self._lock.locked():
                continue
            for relay in station.manager.relays():
                key = relay["key"]
                if key not in chosen or not self._chat.is_through(station, key):
                    continue
                if not (off := await self._watch(station, key, now, state)):
                    continue
                if relay_news(self._chat.settings, key)["clock"]:
                    news.append((relay["name"], off))
        return news

    async def _watch(self, station: Station, key: str, now: float, state: str) -> float | None:
        """Jeden przekaźnik. Zwraca różnicę, gdy zegar spieszy i trzeba o tym powiedzieć."""
        row, found = self._row(key), self.reading(station, key)
        if (found is None or now - found[1] > _ASK[0]) and now - max(row.get("asked", 0), 0) > (
            _ASK[1] if row.get("asked", 0) >= row.get("boot", 0) else 0
        ):
            try:
                await self.async_ask(station, key)
            except NetworkError as err:
                _LOGGER.debug("Zegar przekaźnika %s: %s", key, err)
            found = self.reading(station, key)
        # Bez pewnego czasu Home Assistanta nie wiadomo, kto się myli
        if found is None or now - found[1] > _OLD or state != "ok":
            return None
        if abs(found[0]) <= LIMIT:
            row.pop("told", None)
            row.pop("told_late", None)
            row["why"] = ""
            return None
        if found[0] > 0:
            if row.get("told"):
                return None
            # Ogłoszenie może nadać każdy, także z cudzym kluczem, więc przed alarmem pytamy sam przekaźnik
            if row.get("at") != found[1]:
                if 0 <= now - row.get("doubt", 0) < _DOUBT:
                    return None
                row["doubt"] = now
                try:
                    await self.async_ask(station, key)
                except NetworkError as err:
                    _LOGGER.debug("Zegar przekaźnika %s: %s", key, err)
                    return None
                if row["off"] <= LIMIT:
                    return None
            row["told"] = True
            return row["off"]
        # Ręczne ustawienie nie zajmuje miejsca w limicie. Częste restarty to kłopot z zasilaniem, stąd granica
        row["autos"] = [moment for moment in row.get("autos", []) if now - moment < DAY]
        late = True  # limit prób wyczerpany, a zegar dalej zły
        if len(row["autos"]) < _AUTO[since_reset(now + found[0]) is not None]:
            row["autos"].append(now)
            try:
                await self.async_set(station, key)
            except NetworkError as err:
                row["why"] = err.code
                _LOGGER.debug("Zegar przekaźnika %s: %s", key, err)
                # O ciszy przekaźnika mówi pilnowanie, a nie zegar
                late = err.code != "no_reply"
            else:
                return None
        if not late or row.get("told_late"):
            return None
        row["told_late"] = True
        return found[0]
