"""Serce czatu: historia, uprawnienia i wysyłka."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
from functools import partial
import functools
import logging
import math
import time
from typing import Any
import uuid

from homeassistant.auth.models import User
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import logic, odleglosc
from .bot import Bot
from .const import DOMAIN, VERSION
from .czujka import Guard, Watch
from .doreczanie import Deliveries
from .kolejka import LIMIT, Air, Late, Outbox, Queue, Recent, Withdrawn, clean_queue, kind_of, put
from .kolejka import Radio as QueueRadio
from .kopie import Copies
from .nasluch import Overheard, channel_of
from .podstawa import NetworkError, RadioNode
from .porzadki import Leftovers
from .powiadomienia import Notifier
from .proba import Trials
from .przekazniki import Book
from .przekazywanie import Bridge
from .radio import Radio
from .ruch import Traffic
from .siec import Network
from .sieci import MESHCOM, NETS, net_of
from .stan import METER
from .trasa import Tracer
from .wezel import Nodes
from .wzmianka import plain
from .zasieg import Ranges
from .zegar import Clocks

_LOGGER = logging.getLogger(__name__)
_SAVE_DELAY = 30
_PAGE = 50
_CHANGES = ("x", "c", "st", "z", "p", "r", "km", "rx")  # co może się zmienić w pokazanej wiadomości
_SEARCH = 60
_OURS = ("alarm_gov_pl", "unifi_network_guard")  # nasze integracje mają własne zgody, więc drugiej nie trzeba
_FIND = 500  # w jednej rozmowie


SETTLE = (5, 10, 15, 30, 60, 120)  # sekundy między sprawdzeniami kanałów po starcie


def _without_history(config: dict[str, Any]) -> dict[str, Any] | None:
    """To, co warto zachować przed aktualizacją."""
    if not config:
        return None
    bot = (config.get("bot") or {}).get("settings") or {}
    return {"settings": config.get("settings", {}), "users": config.get("users", {}), "bot": {"settings": bot}}


_LATE = 60  # sekund, tyle po wiadomości może jeszcze dojść pakiet z trasą
_TICK = 600  # sekund, co tyle czat sprawdza węzeł
_PULSE = 60  # sekund, co tyle patrzy, czy węzeł daje znak życia
_HOURLY = 3600  # sekund, co tyle zapisuje się ruch w sieci
_BACKLOG = 60  # sekund po połączeniu, w których węzeł oddaje zaległe wiadomości


def _bar(conv: str) -> str:
    """Co nie pozwala automatom pisać w tej rozmowie."""
    if net_of(conv) is MESHCOM:
        return "blocked"  # pod czyimś znakiem może nadawać tylko jego właściciel
    return "open" if logic.is_open(conv) else ""


class Station:
    """Jeden węzeł razem z jego pomiarami i zarządzaniem."""

    def __init__(self, hass: HomeAssistant, node: RadioNode) -> None:
        """Połącz to, co dotyczy jednego węzła."""
        self.tag = node.tag
        self.node = node
        self.radio = Radio()
        self.overheard = Overheard()
        self.network = Network()
        self.traffic = Traffic()
        self.tracer = Tracer(node)
        self.manager = Nodes(hass, node) if node.net.tools else node.manager()
        self.linked = time.time()
        # Każdy węzeł nadaje po kolei, ale niezależnie od innych
        self.gate = Queue()
        self.pending: dict[str, Any] | None = None


class Chat:
    """Czat wspólny dla wszystkich węzłów i kont."""

    def __init__(self, hass: HomeAssistant, nodes: list[RadioNode]) -> None:
        """Przygotuj pamięć."""
        self.hass = hass
        self.stations = {station.tag: station for station in (Station(hass, node) for node in nodes)}
        # Domyślny jest węzeł MeshCore, bo starsze wiadomości bez znacznika i narzędzia dotyczą tej sieci
        every = list(self.stations.values())
        self._first = next((station for station in every if station.node.net.tools), every[0])
        self._heard: dict[str, set[str]] = {}
        for station in every:
            station.gate = Queue(
                lambda: self.settings["queue"]["order"],
                functools.partial(self._air, station.node.net.code),
                self._queue_moved,
            )
        self._airs: dict[str, Air] = {}
        self.recent = Recent()
        self.outbox = Outbox(
            hass,
            QueueRadio(self._outbox_send, self.outbox_size, self._outbox_find, _bar, self._outbox_lost),
            lambda: self.settings["queue"]["rows"],
        )
        self._queue: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.queue", private=True)
        self.packets = 0  # odebrane z radia od uruchomienia
        self.bot = Bot(hass, self)
        self.bridge = Bridge(hass, self)
        self.deliveries = Deliveries(hass, self)
        self.book = Book(hass)
        self.ranges = Ranges(self)
        self.watch = Watch(self)
        self.guard = Guard(self)
        self.trials = Trials(self)
        self.copies = Copies(hass)
        self.clocks = Clocks(self)
        self.leftovers = Leftovers(hass, self)
        self.settings: dict[str, Any] = dict(logic.DEFAULT_SETTINGS)
        self._users: dict[str, dict[str, Any]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}
        # Prywatne: tylko administrator Home Assistanta może odczytać pliki
        self._history: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.history", private=True)
        self._config: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.settings", private=True)
        # Osobno, bo zapisuje się raz na godzinę, a historia przy każdej wiadomości
        self._traffic: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.traffic", private=True)
        self._traffic_at = time.time()
        self._listeners: dict[Callable[[dict[str, Any]], None], User] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._notifier: Notifier | None = None
        self._settling: CALLBACK_TYPE | None = None
        self._followed: set[str] = set()  # czujniki stanu węzłów
        self._unfollow: CALLBACK_TYPE | None = None
        self._silent = False  # czy któryś przekaźnik milczy, tak jak widzą to strony
        self._links: dict[str, bool] = {}  # stan węzłów, który widzą strony
        self._told: dict[str, str] = {}  # encja aktualizacji: wersja, o której już było powiadomienie
        self._stopped = False

    # ---- węzły ----

    def station(self, tag: str | None = None) -> Station:
        """Węzeł o podanym znaczniku, a bez niego pierwszy."""
        if tag is None:
            return self._first
        if tag not in self.stations:
            raise NetworkError("no_node")
        return self.stations[tag]

    def tools(self, tag: str | None = None) -> Station:
        """Węzeł, który ma trasy, przekaźniki, regiony i ruch w sieci."""
        station = self.station(tag)
        if not station.node.net.tools:
            raise NetworkError("not_here")
        return station

    @property
    def _tooled(self) -> dict[str, Station]:
        return {tag: station for tag, station in self.stations.items() if station.node.net.tools}

    @property
    def names(self) -> tuple[str, ...]:
        """Nazwy własnych węzłów."""
        return tuple(station.node.node_name for station in self.stations.values() if station.node.node_name)

    @property
    def own_relays(self) -> tuple[str, ...]:
        """Nazwy przekaźników dodanych w integracji MeshCore."""
        found = {}
        for station in self.stations.values():
            for key, name in station.manager.tracked().items():
                found[str((station.node.contact(key) or {}).get("adv_name") or name)] = True
        return tuple(name for name in found if name not in self.names)

    def within(self, conv: str) -> list[Station]:
        """Węzły z sieci tej rozmowy."""
        return [station for station in self.stations.values() if station.node.net is net_of(conv)]

    def has(self, station: Station, conv: str) -> bool:
        """Czy węzeł ma ten kanał albo zna tę osobę. Ta sama nazwa w innej sieci to inny kanał."""
        if station.node.net is not net_of(conv):
            return False
        name = logic.channel_name(conv)
        return station.node.contact(conv[5:]) is not None if name is None else name in station.node.channels

    def contact(self, conv: str) -> dict[str, Any] | None:
        """Osoba z tej rozmowy prywatnej, o ile zna ją któryś węzeł."""
        return next((found for item in self.within(conv) if (found := item.node.contact(conv[5:]))), None)

    def _added(self, conv: str) -> bool:
        """Czy któryś węzeł ma tę osobę zapisaną, a nie tylko usłyszaną."""
        return any((item.node.contact(conv[5:]) or {}).get("added_to_node") for item in self.within(conv))

    def people(self) -> list[dict[str, Any]]:
        """Osoby ze wszystkich węzłów. node = gdzie dodać albo skąd pisać."""
        found: dict[str, dict[str, Any]] = {}
        for tag, station in self.stations.items():
            for person in station.node.people():
                conv = logic.direct_id(person["key"], station.node.net.code)
                if conv not in found or (person["added"] and not found[conv]["added"]):
                    found[conv] = {**person, "conv": conv, "node": tag, "knows": self._knows(conv)}
        return sorted(found.values(), key=lambda item: (not item["added"], item["name"].lower()))

    def _knows(self, conv: str) -> bool:
        """Czy ta osoba ma już nasz obecny węzeł, bo napisała do niego prywatnie."""
        return any(
            not msg.get("o") and msg.get("w", self._first.tag) in self.stations
            for msg in self._messages.get(conv, [])
        )

    def _able(self, user: User, conv: str) -> list[Station]:
        """Węzły, które mają ten kanał albo kontakt i przez które to konto może nadawać."""
        # Odłączony węzeł przestaje obowiązywać, inaczej konto nie mogłoby pisać wcale
        only = (self.settings["accounts"].get(user.id) or {}).get("node")
        only = only if only in self.stations else None
        return [
            station
            for station in self.stations.values()
            if only in (None, station.tag) and self.has(station, conv)
        ]

    def _pick(self, user: User, conv: str, wanted: str | None = None) -> Station:
        """Przez który węzeł nadać: wybrany, w prywatnej ten z ostatniej wiadomości, potem pierwszy działający."""
        able = self._able(user, conv) or self.within(conv) or [self._first]
        last = None
        if logic.channel_name(conv) is None:
            last = next((msg["w"] for msg in reversed(self._messages.get(conv, [])) if msg.get("w")), None)
        for tag in (wanted, self.prefs(user)["via"].get(conv), last):
            if found := next((station for station in able if station.tag == tag), None):
                return found
        return next((station for station in able if station.node.online), able[0])

    async def _refresh(self, force: bool = False) -> bool:
        changed = False
        for station in self.stations.values():
            changed = await station.node.async_refresh(force) or changed
            if not station.node.online:
                continue
            try:
                await station.node.async_place()
            except NetworkError as err:
                _LOGGER.debug("Położenie węzła: %s", err.code)
        self._learn()
        return changed

    def _learn(self) -> None:
        relays: dict[str, str] = {}
        seen: dict[str, float] = {}
        places: dict[str, tuple[float, float]] = {}
        for station in self.stations.values():
            relays |= station.node.relays
            for key, moment in station.node.seen.items():
                seen[key] = max(moment, seen.get(key, 0))
            for key in station.node.relays:
                if spot := odleglosc.place(station.node.contacts.get(key)):
                    places[key.lower()] = spot
        self.book.learn(relays, seen, self.settings, places)
        self.ranges.learn()
        logic.CLOSED.clear()
        logic.CLOSED.update(
            logic.channel_id(name, station.node.net.code)
            for station in self.stations.values()
            for name in station.node.closed
        )

    async def async_start(self) -> None:
        """Wczytaj dane i zacznij słuchać."""
        history = await self._history.async_load() or {}
        self._messages = history.get("messages", {})
        self._recount = self.ranges.load(history.get("records"))
        self.watch.data = history.get("watch") or self.watch.data
        self.trials.load(history.get("trials") or [])
        radios = history.get("radios") or {self._first.tag: history.get("radio", {})}
        for tag, station in self.stations.items():
            station.radio.load(radios.get(tag, {}), (history.get("radios_fine") or {}).get(tag) or {})
            if saved := (history.get("network") or {}).get(tag):
                station.network.load(saved)
            if not station.network.tails:
                for messages in self._messages.values():
                    station.network.learn(messages, tag, time.time())
        traffic = await self._traffic.async_load() or {}
        for tag, station in self.stations.items():
            station.traffic = Traffic(lambda key: any(full.startswith(key) for full in self.book.heard))
            station.traffic.load((traffic.get("nodes") or {}).get(tag) or {})
        self.clocks.load(traffic.get("clocks") or {})
        self.guard.rows = traffic.get("guard") or {}
        self._told = traffic.get("firmware") or {}
        config = await self._config.async_load() or {}
        await self.copies.async_start(_without_history(config))
        self.settings = logic.load_settings(config.get("settings", {}))
        await self.book.async_load(self.settings)
        self._users = config.get("users", {})
        self.bot.load(config.get("bot") or {})
        self.leftovers.load(config.get("leftovers") or {})
        for messages in self._messages.values():
            for msg in messages:
                # Po restarcie nikt już nie dośle stanu tej wiadomości
                if "x" in msg and not msg["x"].get("end"):
                    msg["x"] |= {"end": True, "old": True}
        for station in self.stations.values():
            await station.manager.async_start()
            station.node.async_listen(
                {
                    "message": METER.step(partial(self._on_message, station)),
                    "message_sent": METER.step(partial(self._on_sent, station)),
                    "message_send_failed": METER.step(partial(self._on_failed, station)),
                    "delivery_update": METER.step(self._on_delivery),
                    "raw_event": METER.step(partial(self._on_raw, station)),
                    "connected": METER.step(partial(self._on_link, station)),
                    "disconnected": METER.step(partial(self._on_link, station, up=False)),
                }
            )
        self._unsubs.append(async_track_time_interval(self.hass, self._async_tick, timedelta(seconds=_TICK)))
        self._unsubs.append(async_track_time_interval(self.hass, self._async_probe, timedelta(seconds=_PULSE)))
        await self._refresh(True)
        self._follow()
        self._links = {item.tag: item.node.online for item in self.stations.values()}
        if self._recount:
            self.ranges.recount(self._messages)
        self._settle()
        self._trim()
        self._notifier = Notifier(self.hass, self)
        self.settings["queue"] = clean_queue(self.settings["queue"], logic.DEFAULT_SETTINGS["queue"])
        kept = await self._queue.async_load() or {}
        self.outbox.load(kept)
        self.recent.load(kept.get("recent") or [])
        self.outbox.changed = self._outbox_changed
        self.outbox.start()
        self._traffic.async_delay_save(self._traffic_data, 2 * _HOURLY)

    async def async_stop(self) -> None:
        """Zapisz i odłącz."""
        self._stopped = True
        self.bot.async_close()
        self.bridge.async_close()
        self.deliveries.async_close()
        self.trials.close()
        waiting = self._queue_data()
        self.outbox.close()
        await self._queue.async_save(waiting)
        self.clocks.async_close()
        for station in self.stations.values():
            station.node.async_close()
        if self._settling:
            self._settling()
            self._settling = None
        if self._unfollow:
            self._unfollow()
            self._unfollow = None
        self._send_all({"type": "stopped"})
        if self._notifier:
            self._notifier.async_close()
        self._listeners.clear()
        while self._unsubs:
            self._unsubs.pop()()
        # Od razu, bo odłożony zapis po przeładowaniu nadpisałby nowsze ustawienia
        await self._history.async_save(self._history_data())
        await self._save_traffic()
        await self._save_config()
        await self.book.async_stop()
        for station in self.stations.values():
            await station.manager.async_stop()

    # ---- zdarzenia z sieci ----

    @callback
    def _on_message(self, station: Station, data: dict[str, Any]) -> None:
        if data.get("outgoing"):
            self._on_delivery(data)
            return
        direct = data.get("message_type") == "direct"
        key = str(data.get("pubkey_prefix") or "")
        if direct and not key or not direct and not data.get("channel"):
            return
        if direct and station.manager.on_direct(key, str(data.get("message") or "")):
            return
        net = station.node.net.code
        conv = logic.direct_id(key, net) if direct else logic.channel_id(str(data["channel"]), net)
        hops = data.get("hop_count")
        contact = self.contact(conv) if direct else None
        msg = {
            "s": str(data.get("author") or data.get("sender_name") or (contact or {}).get("adv_name") or key),
            "m": str(data.get("message") or "")[:1000],
        }
        if key:
            msg["k"] = key
        if isinstance(hops, int) and 0 <= hops < 64:
            msg["h"] = hops
        if isinstance(data.get("snr"), int | float):
            msg["d"] = data["snr"]
        if station.node.net.replies:
            if data.get("reaction"):
                self._reaction(conv, data["reply"], msg)
                return
            self._extras(conv, data, msg)
        path = logic.route(data.get("rx_log_data"), hops)
        if direct:
            path, straight = station.overheard.find(key, station.node.key, hops, data.get("snr"), time.time())
            if straight:
                msg["v"] = 1  # nadawcę słychać bez przekaźników
        elif not path:
            path = self._overheard(station, conv, msg)
        if path:
            msg |= {"p": path, "r": [self.book.name_of(code) for code in path]}
            self.watch.heard(path, time.time())
        elif station.node.net.tools and msg.get("h") and time.time() - station.linked < _BACKLOG:
            msg["off"] = 1  # węzeł oddaje to, co odebrał bez Home Assistanta, a trasy nie przechowuje
        self._stamp(station, conv, msg)
        if not direct and self._echo(conv, msg):
            return
        if not direct and self._again(station, conv, msg):
            # Druga kopia nie trafia do rozmowy, ale do tego węzła też doszła, i to własną drogą
            self._record(conv, {"t": time.time(), **msg, "w": station.tag})
            self._save()
            return
        if not (direct and self._repeated(conv, msg)):
            # O sterowaniu domem mówi osobne powiadomienie, więc zwykłe byłoby drugim o tym samym
            self._add(conv, msg, station.tag, self.bot.controls(conv, msg))
        heard = data.get("rx_log_data") or []
        sent = heard[0].get("timestamp") if heard and isinstance(heard[0], dict) else None
        if direct:
            sent = station.overheard.sent(key, msg["m"])
        if isinstance(data.get("sent_at"), int | float):
            sent = data["sent_at"]
        self.bot.async_message(station, conv, msg, bool(heard), sent)

    def _extras(self, conv: str, data: dict[str, Any], msg: dict[str, Any]) -> None:
        """To, co podaje sieć z numerami wiadomości."""
        if data.get("number"):
            msg["e"] = data["number"]
        if isinstance(data.get("rssi"), int):
            msg["rs"] = data["rssi"]
        if data.get("internet"):
            msg["net"] = 1
        if data.get("stored"):
            msg["late"] = 1
        if msg.get("h") == 0 and not msg.get("net"):
            msg["v"] = 1
        if data.get("reply"):
            old = self._numbered(conv, data["reply"])
            msg["re"] = logic.quoted(old) if old else {}

    def _numbered(self, conv: str, number: Any) -> dict[str, Any] | None:
        """Wiadomość o tym numerze. Numery powtarzają się po czasie, więc od najnowszej."""
        return next((msg for msg in reversed(self._messages.get(conv, [])) if msg.get("e") == number), None)

    def _reaction(self, conv: str, number: Any, msg: dict[str, Any]) -> None:
        """Dopisz reakcję do wiadomości. Na nieznaną nie ma gdzie, więc przepada."""
        if (old := self._numbered(conv, number)) is None:
            return
        rows = logic.reacted(old.get("rx", []), msg["m"], msg["s"], msg.get("k", ""))
        if rows != old.get("rx", []):
            old["rx"] = rows
            self.async_changed(conv, old)

    def _overheard(self, station: Station, conv: str, msg: dict[str, Any]) -> list[str]:
        """Trasa z kanału, gdy integracja MeshCore jej nie podała."""
        place = station.node.channels.get(logic.channel_name(conv))
        text = f"{msg['s']}: {msg['m']}"
        return station.overheard.on_channel(place, text, msg.get("h"), msg.get("d"), time.time())

    def _late_route(self, station: Station, place: Any) -> None:
        """Pakiet doszedł po wiadomości: dopisz trasę."""
        name = next((name for name, number in station.node.channels.items() if number == place), None)
        if name is None:
            return
        conv, now = logic.channel_id(name, station.node.net.code), time.time()
        for msg in self._messages.get(conv, [])[-10:]:
            if msg.get("o") or msg.get("p") or msg.get("w", station.tag) != station.tag or now - msg["t"] > _LATE:
                continue
            if path := self._overheard(station, conv, msg):
                msg |= {"p": path, "r": [self.book.name_of(code) for code in path]}
                msg.pop("off", None)
                self.watch.heard(path, now)
                self._record(conv, msg)
                self.async_changed(conv, msg)

    def _stamp(self, station: Station, conv: str, msg: dict[str, Any]) -> bool:
        """Godzina nadania zaległej wiadomości, a przy odebranej od razu: o ile myli się zegar nadawcy."""
        now = time.time()
        if "st" in msg or "z" in msg:
            return False
        name = logic.channel_name(conv)
        place = msg.get("k") if name is None else station.node.channels.get(name)
        sent = station.overheard.sent(place, msg["m"])
        if now - station.linked >= _BACKLOG:
            if (off := logic.clock_off(sent, msg.get("t", now), now)) is None:
                return False
            msg["z"] = off
            return True
        # Zegar nadawcy bywa zły. Zaległa wiadomość musi być z czasu przerwy
        if sent is None or not (self.watch.data["alive"] or now) - _TICK <= sent <= now - _BACKLOG:
            return False
        msg["st"] = int(sent)
        return True

    def _repeated(self, conv: str, msg: dict[str, Any]) -> bool:
        """Dopisz ponowną wysyłkę do pierwszej wiadomości, bez nowego powiadomienia."""
        if msg.get("e"):
            return False  # radio samo pomija powtórki, więc ta sama treść to nowa wiadomość
        now = time.time()
        old = logic.repeated(self._messages.get(conv, []), msg, now) if self.settings["merge"] else None
        if old is None:
            return False
        copy = {"t": round(now, 3), **{key: msg[key] for key in ("h", "d") if key in msg}}
        old["c"] = [*old.get("c", []), copy][-50:]
        self.async_changed(conv, old)
        return True

    def _echo(self, conv: str, msg: dict[str, Any]) -> bool:
        """Czy to wiadomość, którą właśnie nadaje inny nasz węzeł, a potwierdzenie jeszcze nie przyszło."""
        return any(
            item.pending and item.pending["conv"] == conv and item.pending["text"] == msg["m"]
            for item in self.stations.values()
            if item.node.node_name == msg["s"]
        )

    @callback
    def _unheard(self, conv: str, msg: dict[str, Any]) -> None:
        """Drugi węzeł usłyszał naszą wiadomość, zanim pierwszy ją potwierdził. Zostaje jedna."""
        now = time.time()
        for old in self._messages.get(conv, [])[-10:]:
            if not old.get("o") and old["s"] == msg["s"] and old["m"] == msg["m"] and now - old["t"] < _LATE:
                self._messages[conv].remove(old)
                self._send_all({"type": "delete", "ids": [old["i"]]})

    def sent_lately(self, text: str) -> bool:
        """Czy taką treść nadał przed chwilą sam czat albo bot."""
        now = time.time()
        return any(
            msg.get("o") and msg["m"] == text and now - msg["t"] < 3 * _LATE
            for messages in self._messages.values()
            for msg in messages[-20:]
        )

    def _again(self, station: Station, conv: str, msg: dict[str, Any]) -> bool:
        """Czy tę wiadomość podał już inny nasz węzeł."""
        if len(self.stations) < 2:
            return False
        now = time.time()
        for old in reversed(self._messages.get(conv, [])[-30:]):
            heard = self._heard.setdefault(old["i"], {old.get("w", self._first.tag)})
            if logic.same_message(old, {**msg, "t": now}, heard, station.tag):
                heard.add(station.tag)
                return True
        return False

    @callback
    def _on_sent(self, station: Station, data: dict[str, Any]) -> None:
        """Węzeł przyjął wiadomość: naszą, z automatyzacji albo ze starego czatu."""
        send_id = data.get("send_id")
        if not send_id:
            return
        if self._find(send_id):
            self._on_delivery(data)
            return
        text = str(data.get("message") or "")
        direct = data.get("message_type") == "direct"
        if direct:
            conv = logic.direct_id(str(data.get("contact_public_key") or ""), station.node.net.code)
        else:
            index = data.get("channel_idx")
            name = next((name for name, idx in station.node.channels.items() if idx == index), None)
            if name is None:
                return
            conv = logic.channel_id(name, station.node.net.code)
        msg: dict[str, Any] = {"o": True, "s": station.node.node_name, "m": text, "q": send_id, "x": {}}
        if direct:
            msg["to"] = str(data.get("receiver") or "")
        if data.get("number"):
            msg["e"] = data["number"]
        pending = station.pending
        if pending and pending["conv"] == conv and pending["text"] == text:
            msg |= pending["author"] | pending["more"]
            station.pending = None
        else:
            pending = None
            station.gate.heard()
            msg |= self._author_by_signature(text)
        if len(self.stations) > 1 and not direct:
            self._unheard(conv, msg)
        ident = self._add(conv, msg, station.tag)["i"]
        if pending:
            pending["done"].set_result(ident)

    @callback
    def _on_failed(self, station: Station, data: dict[str, Any]) -> None:
        pending = station.pending
        # W tym samym czasie mogła się nie udać cudza wysyłka, np. z automatyzacji
        target = (data.get("message_type"), data.get("channel_idx"))
        mine = pending is not None and pending["target"] == target
        if self._notifier and not (mine and self._notifier.replying):
            index = data.get("channel_idx")
            name = next((name for name, number in station.node.channels.items() if number == index), "")
            self.hass.async_create_task(self._notifier.async_failed(str(data.get("reason") or ""), name))
        if pending and mine:
            station.pending = None
            pending["done"].set_exception(
                NetworkError(str(data.get("reason") or "failed"), str(data.get("detail") or ""))
            )

    @callback
    def _on_delivery(self, data: dict[str, Any]) -> None:
        if not data.get("send_id") or not (found := self._find(data["send_id"])):
            return
        conv, msg = found
        state = logic.delivery(msg.get("x", {}), data, self.book.name_of)
        if state != msg.get("x"):
            msg["x"] = state
            self.watch.heard([row[2] for row in state.get("by") or []], time.time())
            self.async_changed(conv, msg)

    @callback
    def async_changed(self, conv: str, msg: dict[str, Any]) -> None:
        """Zapisz i pokaż nowy stan wiadomości."""
        if msg.get("ex"):
            self.outbox.state(msg["i"], msg.get("x") or {})
        if self.recent.update(msg["i"], msg.get("x") or {}):
            self._recent_changed()
        self._save()
        shown = self._shown(msg)
        change = {key: shown[key] for key in _CHANGES if key in shown}
        self._send(conv, {"type": "update", "conv": conv, "id": msg["i"], **change})

    @callback
    def async_who(self, code: str) -> dict[str, Any]:
        """Kto kryje się pod skrótem i jak daleko jest od naszego węzła."""
        me, found = self._first.node.place, self.book.who(code)
        for row in found["found"]:
            place = row.pop("place")
            row["km"] = round(odleglosc.km(place, me), 1) if place and me else None
        return found

    def pick(self, user: User, conv: str, wanted: str | None) -> Station:
        """Węzeł do nadania na tym kanale."""
        return self._pick(user, conv, wanted)

    def trial_messages(self, conv: str, ident: str) -> list[dict[str, Any]]:
        """Wiadomości jednej próby zasięgu."""
        return [msg for msg in self._messages.get(conv, []) if msg.get("tr") == ident]

    @callback
    def async_trials_changed(self) -> None:
        """Zapisz i pokaż postęp próby."""
        self._save()
        self._send_admins({"type": "trials", "trials": self.trials.listed()})

    @callback
    def async_clear_records(self, station: Station) -> None:
        """Rekordy jednego węzła od nowa."""
        self.ranges.clear(station.tag)
        self._save()

    def counts(self) -> dict[str, Any]:
        """Liczby do karty „Stan integracji”."""
        return {
            "messages": sum(map(len, self._messages.values())),
            "chats": len(self._messages),
            "packets": self.packets,
            **self.book.status(),
            "map_size": self.book.size,
        }

    @callback
    def async_exists(self, conv: str, ident: str) -> dict[str, Any] | None:
        """Wiadomość, o ile nikt jej nie usunął."""
        return next((msg for msg in reversed(self._messages.get(conv, [])) if msg["i"] == ident), None)

    @callback
    def async_sent(self, station: Station, conv: str, msg: dict[str, Any]) -> dict[str, Any]:
        """Dopisz wysłaną wiadomość prywatną."""
        return self._add(conv, {"o": True, "s": station.node.node_name, **msg}, station.tag)

    @callback
    def _on_raw(self, station: Station, data: dict[str, Any]) -> None:
        self.packets += str(data.get("event_type")).endswith("RX_LOG_DATA")
        # Bez zapisu: częste pakiety odkładałyby go w nieskończoność. Zapisuje _async_tick
        # „DISCONNECTED” i błędy wymyśla biblioteka MeshCore, a nie węzeł
        if not str(data.get("event_type")).endswith(("CONNECTED", "ERROR")):
            station.node.heard()
        station.radio.add(data, time.time())
        station.overheard.add(data, time.time())
        station.network.add(data, time.time())
        station.tracer.add(data)
        station.manager.on_packet(data)
        station.traffic.add(data, time.time(), (station.node.own or {}).get("radio"))
        if place := channel_of(data):
            self._late_route(station, place[0])
        # Godzina nadania bywa znana chwilę po samej wiadomości
        kind, payload = str(data.get("event_type")), data.get("payload")
        if kind.endswith(("CONTACT_MSG_RECV", "CHANNEL_MSG_RECV")) and isinstance(payload, dict):
            if kind.endswith("CONTACT_MSG_RECV"):
                conv = logic.direct_id(str(payload.get("pubkey_prefix") or ""))
            else:
                channels = station.node.channels.items()
                conv = logic.channel_id(next((name for name, idx in channels if idx == payload.get("channel_idx")), ""))
            for msg in self._messages.get(conv, [])[-10:]:
                if not msg.get("o") and self._stamp(station, conv, msg):
                    self.async_changed(conv, msg)
        self.deliveries.async_raw(data)

    @callback
    def _on_link(self, station: Station, _data: dict[str, Any], up: bool = True) -> None:
        station.linked = time.time()
        if up:
            station.node.heard()
        self.hass.async_create_task(self._async_link(station))

    @callback
    def _follow(self) -> None:
        """Czujnik stanu węzła. Po przerwie integracja MeshCore bywa wczytana od nowa i zdarzenie „connected” ginie."""
        found = {station.node.async_entities().get("node_status"): station for station in self.stations.values()}
        found.pop(None, None)
        if set(found) == self._followed:
            return
        if self._unfollow:
            self._unfollow()
        self._followed = set(found)

        @callback
        def changed(event: Any) -> None:
            state = event.data.get("new_state")
            self._on_link(found[event.data["entity_id"]], {}, up=bool(state) and state.state == "online")

        self._unfollow = async_track_state_change_event(self.hass, list(found), changed) if found else None

    @callback
    def _moved(self) -> bool:
        """Czy węzeł połączył się albo zniknął od ostatniego pokazanego stanu."""
        moved = [item for item in self.stations.values() if self._links.get(item.tag) != item.node.online]
        for station in moved:
            if self._notifier:
                self._notifier.async_link(station.node)
        return bool(moved)

    @callback
    def _settle(self, step: int = 0) -> None:
        """Po starcie MeshCore zna tylko 4 kanały, a resztę wczytuje z węzła, więc sprawdź kilka razy."""
        if self._settling:
            self._settling()
            self._settling = None
        if self._stopped or step >= len(SETTLE):
            return

        async def check(_now: Any) -> None:
            self._settling = None
            changed = await self._refresh(True)
            if self._moved() or changed:
                self.async_reset()
            if not self._settling:
                self._settle(step + 1)

        self._settling = async_call_later(self.hass, SETTLE[step], check)

    @METER.task
    async def _async_link(self, station: Station) -> None:
        # Czujnik stanu węzła zmienia się chwilę po zdarzeniu
        await asyncio.sleep(3)
        if self._stopped:
            return
        await station.node.async_refresh(True)
        self._learn()
        self._settle()
        if self._notifier:
            self._notifier.async_link(station.node)
        self.async_reset()

    @METER.task
    async def _async_probe(self, _now: Any) -> None:
        """Węzeł bez prądu integracja MeshCore potrafi długo pokazywać jako połączony."""
        await asyncio.gather(*(station.node.async_probe() for station in self.stations.values()))
        for station in self.stations.values():
            if not self._stopped and await station.manager.async_trials(time.time()):
                self.async_relays_changed(station)
                self.async_reset()
        if not self._stopped and self._moved():
            self.async_reset()

    @METER.task
    async def _async_tick(self, _now: Any) -> None:
        self._trim()
        self._sweep(time.time())
        if time.time() - self._traffic_at >= _HOURLY:
            await self._save_traffic()
        changed = await self._refresh()
        self._follow()
        if self._moved() or changed:
            self.async_reset()
        for name, hours in self.watch.check(time.time()):
            if self._notifier:
                await self._notifier.async_watch(name, hours)
        for station in self.stations.values():
            level = station.traffic.crowd(time.time())
            if level and self._notifier and self.settings["traffic_notify"]:
                await self._notifier.async_crowd(station.node.node_name, round(level))
        if self.book.due(self.settings, time.time()):
            self.async_download_relays()
        await self.async_settle()
        for name, last in await self.guard.async_tick(time.time()):
            if self._notifier:
                await self._notifier.async_guard(name, last)
        self._check_silent()
        before = self._without_node()
        if self.leftovers.look(list(self._messages)):
            await self._save_config()
        if before != self._without_node():
            self.async_reset()
        await self._async_firmware()
        for name, off in await self.clocks.async_tick(time.time()):
            if self._notifier:
                await self._notifier.async_clock(name, off)

    async def _async_firmware(self) -> None:
        """Jedno powiadomienie na wersję, dla wszystkich własnych urządzeń naraz."""
        found: dict[str, list[str]] = {}
        for station in self.stations.values():
            devices = [("", station.node.node_name), *((row["key"], row["name"]) for row in station.manager.relays())]
            for key, name in devices:
                if key and not self.is_through(station, key):
                    continue
                item = station.node.firmware(key)
                if item and item["fresh"] and self._told.get(item["entity"]) != item["new"]:
                    self._told[item["entity"]] = item["new"]
                    found.setdefault(item["new"], []).append(name)
        if self._notifier:
            for version, names in found.items():
                await self._notifier.async_firmware(version, list(dict.fromkeys(names)))
        if found:
            self.async_reset()

    async def async_skip_firmware(self, station: Station, key: str) -> None:
        """Pomiń tę wersję, tak samo jak przyciskiem w Home Assistancie."""
        if (item := station.node.firmware(key)) is None or not item["fresh"]:
            return
        try:
            await self.hass.services.async_call("update", "skip", {"entity_id": item["entity"]}, blocking=True)
        except HomeAssistantError as err:
            raise NetworkError("failed", str(err)) from err

    @callback
    def async_relay_news(self, station: Station, key: str, kind: str, value: float) -> None:
        """Coś się stało z własnym przekaźnikiem."""
        if self._notifier and key in self.settings["guard"] and logic.relay_news(self.settings, key)[kind]:
            name = next((row["name"] for row in station.manager.relays() if row["key"] == key), key)
            self.hass.async_create_task(self._notifier.async_relay(name, kind, value))

    @callback
    def async_control(self, sender: str, what: str, result: str) -> None:
        """Ktoś sterował domem przez radio."""
        if self._notifier:
            self.hass.async_create_task(self._notifier.async_control(sender, what, result))

    @callback
    def async_warn(self, kind: str, *facts: str) -> None:
        """Ktoś próbuje sterować: „wrong” to złe kody, „twin” to podobny klucz."""
        if self._notifier:
            self.hass.async_create_task(self._notifier.async_warn(kind, *facts))

    @callback
    def async_download_relays(self) -> None:
        """Pobierz nazwy z oficjalnej mapy w tle."""

        @callback
        def done() -> None:
            if self._stopped:
                return
            # W trakcie pobierania administrator mógł zmienić zakres albo go wyłączyć
            if self.book.outdated(self.settings):
                if self.settings["relay_map"]:
                    self.async_download_relays()
                else:
                    self.book.forget_map(self.settings)
            # Mapa podała nowe położenia
            self.ranges.recount(self._messages)
            self._send_admins({"type": "relay_book", "status": self.book.status()})
            self.async_reset()

        if not self.book.busy:
            self.hass.async_create_background_task(
                self.book.async_download(self.settings, done), "mesh_radio_chat relay map"
            )

    # ---- historia ----

    def _find(self, send_id: str) -> tuple[str, dict[str, Any]] | None:
        for conv, messages in self._messages.items():
            for msg in reversed(messages[-50:]):
                if msg.get("q") == send_id:
                    return conv, msg
        return None

    @callback
    def _add(self, conv: str, msg: dict[str, Any], tag: str, control: bool = False) -> dict[str, Any]:
        msg = {"i": uuid.uuid4().hex[:12], "t": round(time.time(), 3), "w": tag, **msg}
        new = conv not in self._messages
        messages = self._messages.setdefault(conv, [])
        messages.append(msg)
        self._messages[conv] = logic.trim(conv, messages, self.settings, time.time())
        self._save()
        if new:
            self.async_reset()
        else:
            self._send(conv, {"type": "message", "conv": conv, "msg": self._shown(msg)})
        self._record(conv, msg)
        if self._notifier:
            self.hass.async_create_task(self._notifier.async_message(conv, self.name_of(conv), msg, control))
        self.bridge.async_message(conv, msg)
        return msg

    def _record(self, conv: str, msg: dict[str, Any]) -> None:
        if (best := self.ranges.add(conv, msg)) and self._notifier and self.settings["records_notify"]:
            names = [self.name_of(conv)]
            if len(self.stations) > 1 and (station := self.stations.get(best.get("w", ""))):
                names.append(station.node.node_name)
            self.hass.async_create_task(self._notifier.async_record(best["km"], best["s"], ", ".join(names)))

    def _shown(self, msg: dict[str, Any]) -> dict[str, Any]:
        """Z obecnymi nazwami przekaźników i odległością."""
        return self.ranges.shown(logic.named(msg, self.book.name_of))

    def name_of(self, conv: str) -> str:
        """Nazwa kanału albo osoby."""
        name = logic.channel_name(conv)
        return name or str((self.contact(conv) or {}).get("adv_name") or conv[5:])

    def title_of(self, conv: str) -> str:
        """Nazwa rozmowy bez węzła: z kontaktów, a gdy ich nie ma, z ostatniej wiadomości."""
        if (name := logic.channel_name(conv)) is not None:
            return self._titled(conv, name)
        for station in self.within(conv):
            if station.node.key and conv == logic.direct_id(station.node.key, station.node.net.code):
                return station.node.node_name
        messages = reversed(self._messages.get(conv, []))
        old = next((m.get("to") or m["s"] for m in messages if m.get("to") or not m.get("o")), "")
        return str((self.contact(conv) or {}).get("adv_name") or old or conv[5:])

    def relay_name(self, key: str) -> str:
        """Nazwa przekaźnika, którego nie ma już w MeshCore."""
        found = next((item for station in self._tooled.values() if (item := station.node.contact(key))), {})
        return str(found.get("adv_name") or self.watch.name_of(key))

    def _author_by_signature(self, text: str) -> dict[str, Any]:
        for user_id, account in self.settings["accounts"].items():
            sign = account.get("signature")
            if sign and text.startswith(f"{sign} "):
                return {"u": user_id, "n": sign.rstrip(": "), "g": sign}
        return {}

    def _trim(self) -> None:
        now = time.time()
        for station in self.stations.values():
            station.radio.trim(now)
            station.network.trim(now)
        for conv in list(self._messages):
            self._messages[conv] = logic.trim(conv, self._messages[conv], self.settings, now)
            if not self._messages[conv]:
                del self._messages[conv]
        if self._heard:
            kept = {msg["i"] for messages in self._messages.values() for msg in messages[-30:]}
            self._heard = {ident: tags for ident, tags in self._heard.items() if ident in kept}
        self._save()

    def _sweep(self, now: float) -> None:
        """Podsumuj pakiety, których powtórki już nie przyjdą. Najpierw wszystkie węzły, bo się porównują."""
        stations = self._tooled
        done = {tag: station.traffic.finished(now) for tag, station in stations.items()}
        for tag, station in stations.items():
            others = {other: item.traffic for other, item in stations.items() if other != tag}
            station.traffic.close(done[tag], others)
        for tag, station in stations.items():
            station.traffic.forget(done[tag])
            station.traffic.trim(now)

    async def _save_traffic(self) -> None:
        self._traffic_at = time.time()
        await self._traffic.async_save(self._traffic_data())
        if not self._stopped:
            # Czekający zapis Home Assistant dokończy przy zamykaniu, więc restart niczego nie gubi
            self._traffic.async_delay_save(self._traffic_data, 2 * _HOURLY)

    def _traffic_data(self) -> dict[str, Any]:
        nodes = {tag: item.traffic.data() for tag, item in self._tooled.items()}
        return {"nodes": nodes, "clocks": self.clocks.data(), "guard": self.guard.rows, "firmware": self._told}

    def _tracking(self, key: str) -> list[Station]:
        """Węzły, przy których jest hasło tego przekaźnika."""
        return [station for station in self.stations.values() if key in station.manager.tracked()]

    def _through(self, key: str) -> tuple[Station | None, bool]:
        """Przez który węzeł łączyć się z przekaźnikiem i czy to już ustalone."""
        able = self._tracking(key)
        if len(able) < 2:
            return (able[0] if able else None), True
        chosen = self.settings["relay_node"].get(key)
        if found := next((station for station in able if station.tag == chosen), None):
            return found, True

        def far(station: Station) -> tuple[bool, int]:
            hops = (station.node.contact(key) or {}).get("out_path_len")
            return not station.node.online, hops if isinstance(hops, int) and hops >= 0 else 99

        return min(able, key=far), False

    def is_through(self, station: Station, key: str) -> bool:
        """Czy z tym przekaźnikiem łączy się ten węzeł. Pozostałe go wtedy nie pytają."""
        return self._through(key)[0] is station

    async def async_settle(self) -> None:
        """Wybór zrobiony samemu zostaje na stałe, żeby czat nie przeskakiwał między węzłami."""
        for key in {key for station in self.stations.values() for key in station.manager.tracked()}:
            station, settled = self._through(key)
            if not settled and station and station.node.online:
                await self.async_relay_through(station, key)

    async def async_relay_through(self, station: Station, key: str) -> None:
        """Od teraz łącz się przez ten węzeł. Ostatnie odczyty, zestawy i data kopii klucza idą za przekaźnikiem."""
        if key not in station.manager.tracked():
            raise NetworkError("no_relay")
        before = self._through(key)[0]
        # Najpierw ten, który łączył się ostatnio, bo ma najnowsze odczyty
        for item in sorted(self._tracking(key), key=lambda item: item is not before):
            if item is not station:
                station.manager.take(item.manager, key, item is before)
        await station.manager.async_save()
        await self.async_set_settings({"relay_node": {**self.settings["relay_node"], key: station.tag}})
        for item in self.stations.values():
            self.async_relays_changed(item)

    def relays(self, station: Station) -> list[dict[str, Any]]:
        """Przekaźniki jednego węzła razem z ich zegarami."""
        came = {key: station.network.came(key) for key in station.manager.tracked()}
        return [
            {
                **row,
                "way": None if row["way"] is None else [self.book.name_of(code) for code in row["way"]],
                "came": {
                    "at": came[row["key"]][0],
                    "way": [self.book.name_of(code) for code in came[row["key"]][1]],
                    # Tę samą drogę węzeł już ma, więc nie ma czego zapisywać
                    "same": came[row["key"]][1] == row["way"],
                }
                if came[row["key"]][0]
                else None,
                "clock": self.clocks.shown(station, row["key"]),
                "guard": self.guard.shown(row["key"]),
                "chosen": self.is_through(station, row["key"]),
                "ways": self._ways(row["key"]),
            }
            for row in station.manager.relays()
        ]

    def _ways(self, key: str) -> list[dict[str, Any]]:
        """Wszystkie węzły i droga z każdego. Przy jednym nie ma czego wybierać."""
        if len(stations := self._tooled.values()) < 2:
            return []
        rows = []
        for station in stations:
            hops = (station.node.contact(key) or {}).get("out_path_len")
            rows.append(
                {
                    "node": station.tag,
                    "added": key in station.manager.tracked(),
                    "hops": hops if isinstance(hops, int) and hops >= 0 else None,
                }
            )
        return rows

    @callback
    def _save(self) -> None:
        self._history.async_delay_save(self._history_data, _SAVE_DELAY)

    def _history_data(self) -> dict[str, Any]:
        return {
            "messages": self._messages,
            "radios": {tag: item.radio.data for tag, item in self._tooled.items()},
            "radios_fine": {
                tag: {"fine": item.radio.fine, "last": item.radio.last} for tag, item in self._tooled.items()
            },
            "network": {tag: item.network.data() for tag, item in self._tooled.items()},
            "records": self.ranges.saved(),
            "watch": self.watch.data,
            "trials": self.trials.rows,
        }

    async def _save_config(self) -> None:
        await self._config.async_save(self._config_data())

    def _config_data(self) -> dict[str, Any]:
        return {
            "settings": self.settings,
            "users": self._users,
            "bot": self.bot.data(),
            "leftovers": self.leftovers.data(),
        }

    async def async_restore(self, at: float) -> None:
        """Przywróć ustawienia z kopii. Historia rozmów i dziennik bota zostają."""
        now = _without_history(self._config_data())
        if (data := await self.copies.async_take(at, now or {})) is None:
            raise NetworkError("failed")
        self.settings = logic.load_settings(data.get("settings", {}))
        # Co kto przeczytał, zostaje obecne
        for user_id, saved in data.get("users", {}).items():
            kept = self._users.get(user_id, saved)
            self._users[user_id] = {**kept, "prefs": saved.get("prefs", {})}
        self.bot.restore(data.get("bot") or {})
        await self._save_config()
        self._learn()
        self.book.use(self.settings)
        if not self.settings["relay_map"]:
            self.book.forget_map(self.settings)
        self._trim()
        self.async_reset()
        self._send_admins({"type": "bot"})

    # ---- konta ----

    def allowed(self, user: User, conv: str) -> bool:
        """Czy konto może czytać i pisać w tej rozmowie."""
        return logic.allowed(self.settings, user.id, user.is_admin, conv)

    def _user(self, user: User) -> dict[str, Any]:
        # Pierwsze otwarcie: stare wiadomości nie są „nowe”
        if user.id not in self._users:
            self._users[user.id] = {"since": time.time(), "read": {}, "prefs": {}}
            self._config.async_delay_save(self._config_data, _SAVE_DELAY)
        return self._users[user.id]

    def prefs(self, user: User) -> dict[str, Any]:
        """Ustawienia „Mój czat” jednego konta."""
        return logic.full_prefs(self._user(user)["prefs"])

    def _since(self, user: User, conv: str) -> float:
        data = self._user(user)
        return data["read"].get(conv, data["since"])

    # ---- ekrany ----

    @callback
    def async_subscribe(self, user: User, send: Callable[[dict[str, Any]], None]) -> CALLBACK_TYPE:
        """Podłącz ekran. Od razu dostaje pełny stan."""
        self._listeners[send] = user
        send(self.async_state(user))
        return lambda: self._listeners.pop(send, None)

    @callback
    def _send(self, conv: str, event: dict[str, Any]) -> None:
        for send, user in list(self._listeners.items()):
            if self.allowed(user, conv):
                send(event)

    @callback
    def async_relay_changed(self, user: User, station: Station) -> None:
        """Postęp odczytu przekaźnika, tylko dla tego, kto go zaczął."""
        self._send_user(user.id, {"type": "relay", "node": station.tag, "relays": self.relays(station)})
        self._check_silent()

    @callback
    def async_relays_changed(self, station: Station) -> None:
        """Czat sam czegoś się o przekaźniku dowiedział."""
        self._send_admins({"type": "relay", "node": station.tag, "relays": self.relays(station)})
        self._check_silent()

    def _any_silent(self) -> bool:
        return any(
            self.guard.silent(station, key)
            for station in self._tooled.values()
            for key in station.manager.tracked()
            if self.is_through(station, key)
        )

    @callback
    def _check_silent(self) -> None:
        """Przekaźnik ucichł albo wrócił, więc kropka przy zakładce się zmienia."""
        if (now := self._any_silent()) != self._silent:
            self._silent = now
            self.async_reset()

    def own_keys(self) -> set[str]:
        """Klucze naszych węzłów."""
        return {station.node.key for station in self.stations.values() if station.node.key}

    def _without_node(self) -> set[str]:
        """Rozmowy, których nie ma na liście."""
        return {conv for conv in self._messages if self.leftovers.why(conv)}

    @callback
    def async_reset(self, user_id: str | None = None) -> None:
        """Wyślij pełny stan, gdy zmieniło się coś więcej niż jedna wiadomość."""
        if user_id is None:
            self._links = {item.tag: item.node.online for item in self.stations.values()}
        for send, user in list(self._listeners.items()):
            if user_id in (None, user.id):
                send(self.async_state(user))

    @callback
    def async_state(self, user: User) -> dict[str, Any]:
        """Wszystko, co konto może zobaczyć, bez treści starszych wiadomości."""
        channels = [
            logic.channel_id(name, item.node.net.code) for item in self.stations.values() for name in item.node.channels
        ]
        pins = [conv for conv in self.prefs(user)["pins"] if self._added(conv)]
        convs = list(dict.fromkeys([*channels, *self._messages, *pins]))
        state: dict[str, Any] = {
            "type": "state",
            "version": VERSION,
            "user": {"id": user.id, "name": user.name, "admin": user.is_admin},
            "signature": logic.signature(self.settings, user.id, user.name or "", user.is_admin),
            "nodes": [
                {
                    "tag": tag,
                    "net": station.node.net.code,
                    "name": station.node.node_name,
                    "online": station.node.online,
                    "sf": station.node.spreading,
                    "mains": tag in self.settings["mains"],
                    "entities": station.node.async_entities(),
                    "far": self._far(station) if user.is_admin else [],
                }
                for tag, station in self.stations.items()
            ],
            "alarm": {"channel": self.settings["alarm"], "hours": self.settings["alarm_hours"]},
            "prefs": self.prefs(user),
            "mentions": [*self.names, *self.own_relays],
            "phone": bool((self.settings["accounts"].get(user.id) or {}).get("phone")),
            "convs": [self._conv(user, conv) for conv in convs if self.allowed(user, conv) and not self.leftovers.why(conv)],
        }
        if user.is_admin:
            state["settings"] = self.settings
            due = {tag: item.manager.backup_due(partial(self.is_through, item)) for tag, item in self.stations.items()}
            state["backup"] = {part: any(row[part] for row in due.values()) for part in ("node", "relays")}
            state["backup"]["nodes"] = [tag for tag, row in due.items() if row["node"]]
            state["silent"] = self._any_silent()
            state["firmware"] = {
                "node": any((item.node.firmware() or {}).get("fresh") for item in self.stations.values()),
                "relays": any(
                    (item.node.firmware(key) or {}).get("fresh")
                    for item in self.stations.values()
                    for key in item.manager.tracked()
                    if self.is_through(item, key)
                ),
            }
        return state

    def _far(self, station: Station) -> list[dict[str, str]]:
        """Węzły zarządzane przez radio z tego węzła."""
        if (found := getattr(station.manager, "far", None)) is not None:
            return found()  # sieć, w której zdalne węzły dodaje się w jej integracji
        return [
            {"key": key, "name": str((station.node.contact(key) or {}).get("adv_name") or f"!{key}")}
            for key in self.settings["mt_far"].get(station.tag, [])
        ]

    def _unread(self, user: User, conv: str) -> int:
        prefs = self.prefs(user)
        messages = [msg for msg in self._messages.get(conv, []) if not logic.is_hidden(prefs, conv, msg)]
        return logic.unread(messages, user.id, self._since(user, conv))

    def _mentioned(self, user: User, conv: str) -> bool:
        """Czy wśród nieprzeczytanych jest wiadomość o tym koncie."""
        since, prefs = self._since(user, conv), self.prefs(user)
        fresh = [
            msg
            for msg in self._messages.get(conv, [])
            if msg["t"] > since and not msg.get("o") and not logic.is_hidden(prefs, conv, msg)
        ]
        if not fresh or logic.channel_name(conv) is None:
            return False
        names, relays = self.names, self.own_relays
        return any(logic.mentioned(prefs, conv, msg, names, relays) for msg in fresh)

    def _conv(self, user: User, conv: str) -> dict[str, Any]:
        prefs = self.prefs(user)
        messages = [msg for msg in self._messages.get(conv, []) if not logic.is_hidden(prefs, conv, msg)]
        name = logic.channel_name(conv)
        station, able = self._pick(user, conv), self._able(user, conv)
        data = {
            "id": conv,
            "limit": logic.limit_for(conv, station.node.node_name),
            "via": station.tag,
            "nodes": [item.tag for item in able],
            "unread": logic.unread(messages, user.id, self._since(user, conv)),
            "since": self._since(user, conv),
            "mention": self._mentioned(user, conv),
            "last": self._shown(messages[-1]) if messages else None,
        }
        if name is None:
            contact = self.contact(conv)
            old = next((m.get("to") or m["s"] for m in reversed(messages) if m.get("to") or not m.get("o")), "")
            return data | {
                "name": str((contact or {}).get("adv_name") or old or conv[5:]),
                "private": True,
                "open": net_of(conv) is MESHCOM,  # sieć bez szyfrowania: prywatna tylko z nazwy
                "writable": bool(able),
            }
        return data | {
            "name": self._titled(conv, name),
            "ref": logic.channel_ref(conv),
            "public": logic.is_open(conv),
            "region": (logic.region_for(self.settings, name, station.tag) or "")[1:],
            "small": logic.channel_ref(conv) in self.settings["small"],
            "writable": bool(able),
        }

    def _titled(self, conv: str, name: str) -> str:
        """W MeshCom kanały to numery grup i gwiazdka, więc dostają czytelną nazwę."""
        if net_of(conv) is not MESHCOM:
            return name
        polish = self.hass.config.language == "pl"
        if name == "*":
            return "Wszyscy" if polish else "Everyone"
        return f"{'Grupa' if polish else 'Group'} {name}"

    @callback
    def async_messages(
        self, user: User, conv: str, before: str | None, until: str | None = None, since: float | None = None
    ) -> dict[str, Any]:
        """Jedna strona rozmowy, od najnowszych. until i since: aż do tej wiadomości albo chwili."""
        messages = self._messages.get(conv, []) if self.allowed(user, conv) else []
        end = len(messages)
        if before:
            end = next((i for i, msg in enumerate(messages) if msg["i"] == before), 0)
        start = max(0, end - _PAGE)
        if until:
            start = max(0, min(start, next((i for i, msg in enumerate(messages) if msg["i"] == until), end) - 5))
        if since is not None:
            start = max(0, min(start, next((i for i, msg in enumerate(messages) if msg["t"] > since), end) - 5))
        page = [self._shown(msg) for msg in messages[start:end]]
        return {"messages": page, "more": start > 0}

    @callback
    def async_search(
        self,
        user: User,
        text: str,
        author: bool = False,
        since: float = 0,
        until: float = math.inf,
    ) -> list[dict[str, Any]]:
        """Szukaj w dostępnych rozmowach, od najnowszych. author = tylko wiadomości tej osoby.

        Bez tekstu, ale z datą: wszystko z tych dni.
        """
        text, prefs = text.strip().lower(), self.prefs(user)
        dated = since > 0 or until < math.inf
        found = [
            {"conv": conv, "msg": msg}
            for conv, messages in self._messages.items()
            if self.allowed(user, conv) and not self.leftovers.why(conv)
            for msg in messages
            if since <= msg["t"] < until
            and not logic.is_hidden(prefs, conv, msg)
            and (text or dated)
            and (
                not msg.get("o") and text == msg["s"].strip().lower()
                if author
                else text in msg["m"].lower() or text in msg["s"].lower()
            )
        ]
        newest = sorted(found, key=lambda item: -item["msg"]["t"])[:_SEARCH]
        return [{"conv": item["conv"], "msg": self._shown(item["msg"])} for item in newest]

    def async_find(self, user: User, conv: str, text: str) -> list[str]:
        """Numery wiadomości z tym tekstem w jednej rozmowie, od najstarszej. Wielkość liter i polskie znaki bez znaczenia."""
        if not self.allowed(user, conv) or len(text := plain(text.strip()).lower()) < 2:
            return []
        prefs = self.prefs(user)
        found = [
            msg["i"]
            for msg in self._messages.get(conv, ())
            if text in plain(msg["m"].removeprefix(f"{msg['g']} ") if msg.get("g") else msg["m"]).lower()
            and not logic.is_hidden(prefs, conv, msg)
        ]
        return found[-_FIND:]

    async def async_read(self, user: User, conv: str | None, until: float | None = None) -> None:
        """Oznacz jedną albo wszystkie rozmowy jako przeczytane. until = tylko do tej chwili."""
        now, data, left = time.time(), self._user(user), 0
        if conv is None:
            data["since"], data["read"] = now, {}
        else:
            # Drugie urządzenie mogło przeczytać już dalej
            now = data["read"][conv] = max(self._since(user, conv), min(now, until or now))
            left = self._unread(user, conv)
        if until is None:
            await self._save_config()
        else:
            self._config.async_delay_save(self._config_data, _SAVE_DELAY)  # przy przewijaniu to wiele razy na minutę
        if conv is None:
            self.async_reset(user.id)
        else:
            self._send_user(user.id, {
                    "type": "read",
                    "conv": conv,
                    "since": now,
                    "unread": left,
                    "mention": bool(left) and self._mentioned(user, conv),
                })
        if self._notifier and not left:
            await self._notifier.async_clear(user.id, conv)

    @callback
    def _send_user(self, user_id: str, event: dict[str, Any]) -> None:
        for send, user in list(self._listeners.items()):
            if user.id == user_id:
                send(event)

    async def async_set_prefs(self, user: User, change: dict[str, Any]) -> None:
        """Zapisz „Mój czat”."""
        data = self._user(user)
        data["prefs"] = logic.clean_prefs(data["prefs"], change)
        await self._save_config()
        if {"via", "hide", "words", "similar", "pins"} & set(change):
            # Inny węzeł to inny limit znaków, a ukryte osoby i własne słowa zmieniają liczniki i znaczki
            self.async_reset(user.id)
        self._send_user(user.id, {"type": "prefs", "prefs": self.prefs(user)})

    async def async_set_settings(self, change: dict[str, Any]) -> None:
        """Zapisz ustawienia wspólne."""
        before = self.settings["relay_map"], self.settings["relay_km"]
        kept = self.settings["relay_keep"], self.settings["relay_days"]
        clocks = set(self.settings["clock_relays"])
        self.settings = logic.clean_settings(self.settings, change)
        # Od razu po włączeniu, bo kto włącza pilnowanie, zwykle ma właśnie zły zegar
        for station in self.stations.values():
            for relay in station.manager.relays():
                if relay["key"] in self.settings["clock_relays"] and relay["key"] not in clocks and self.is_through(station, relay["key"]):
                    self.clocks.async_follow(station, relay["key"])
        await self._save_config()
        if kept != (self.settings["relay_keep"], self.settings["relay_days"]):
            self._learn()
            self.book.use(self.settings)
        if before != (self.settings["relay_map"], self.settings["relay_km"]):
            if self.settings["relay_map"]:
                self.async_download_relays()
            else:
                self.book.forget_map(self.settings)
        self._trim()
        self.async_reset()

    async def async_remove_channel(self, station: Station, name: str, history: bool) -> None:
        """Usuń kanał z węzła."""
        await station.node.async_remove_channel(name)
        await self.async_channel_gone(station, name, history)

    async def async_channel_gone(self, station: Station, name: str, history: bool) -> None:
        """Dostęp i ustawienia kanału znikają, gdy nie ma go już w żadnym węźle."""
        mine = logic.regions_of(self.settings, station.tag)
        if name in mine["channels"]:
            left = {key: value for key, value in mine["channels"].items() if key != name}
            await self.async_set_settings({"node_regions": {station.tag: {**mine, "channels": left}}})
        conv = logic.channel_id(name, station.node.net.code)
        if any(self.has(item, conv) for item in self.stations.values()):
            return
        if history and self._messages.pop(conv, None):
            self._save()
        elif conv in self._messages:
            self.leftovers.drop_channel(conv)
        await self._async_unset(conv)

    async def _async_unset(self, conv: str) -> None:
        """Dostęp i ustawienia kanału, którego nie ma już w żadnym węźle."""
        name, ref = logic.channel_name(conv), logic.channel_ref(conv)
        # Nowy kanał o tej samej nazwie może mieć inny klucz, więc znów najpierw widzi go tylko administrator
        accounts = {
            user: {**account, "channels": [item for item in account.get("channels", []) if item != ref]}
            for user, account in self.settings["accounts"].items()
        }
        change: dict[str, Any] = {"accounts": accounts, "small": [item for item in self.settings["small"] if item != ref]}
        if not any(name in station.node.channels for station in self._tooled.values()):
            change["regions"] = {key: value for key, value in self.settings["regions"].items() if key != name}
        if self.settings["alarm"] == ref:
            change["alarm"] = ""
        await self.async_set_settings(change)

    async def async_renamed(self, station: Station, old: str, new: str) -> None:
        """Kanał ma nową nazwę: historia, dostęp i ustawienia idą za nim, chyba że starą ma jeszcze inny węzeł."""
        net = station.node.net.code
        before, after = logic.channel_id(old, net), logic.channel_id(new, net)
        if before == after or any(self.has(item, before) for item in self.stations.values()):
            return
        if before in self._messages:
            self._messages[after] = sorted([*self._messages.pop(before), *self._messages.get(after, [])], key=lambda m: m["t"])
            self._save()
        for data in self._users.values():
            if before in data["read"]:
                data["read"][after] = max(data["read"].pop(before), data["read"].get(after, 0))
        was, now = logic.channel_ref(before), logic.channel_ref(after)
        swap = lambda names: list(dict.fromkeys(now if item == was else item for item in names))  # noqa: E731
        change: dict[str, Any] = {
            "accounts": {
                user: {**account, "channels": swap(account.get("channels", []))}
                for user, account in self.settings["accounts"].items()
            },
            "small": swap(self.settings["small"]),
        }
        if self.settings["alarm"] == was:
            change["alarm"] = now
        self._learn()
        await self.async_set_settings(change)

    async def async_accounts(self) -> list[dict[str, Any]]:
        """Konta, którym można nadać uprawnienia."""
        return [
            {
                "id": user.id,
                "name": user.name,
                "admin": user.is_admin,
                "channels": (self.settings["accounts"].get(user.id) or {}).get("channels", []),
                "signature": logic.signature(self.settings, user.id, user.name or "", user.is_admin),
                "phone": (self.settings["accounts"].get(user.id) or {}).get("phone", ""),
                "node": (self.settings["accounts"].get(user.id) or {}).get("node", ""),
                "nets_off": (self.settings["accounts"].get(user.id) or {}).get("nets_off", []),
            }
            for user in await self.hass.auth.async_get_users()
            if user.is_active and not user.system_generated
        ]

    async def async_delete(self, ids: list[str]) -> None:
        """Usuń wiadomości z historii w Home Assistancie."""
        for conv, messages in list(self._messages.items()):
            if left := [msg for msg in messages if msg["i"] not in ids]:
                self._messages[conv] = left
            else:
                del self._messages[conv]
        self._save()
        self._send_all({"type": "delete", "ids": ids})

    async def async_forget(self, conv: str) -> None:
        """Usuń całą rozmowę z historii, dla wszystkich kont. Kanał tylko wtedy, gdy nie ma go już żaden węzeł."""
        channel = logic.channel_name(conv) is not None
        if channel and not self.leftovers.why(conv):
            raise NetworkError("not_allowed")
        if self._messages.pop(conv, None):
            await self._history.async_save(self._history_data())
        for data in self._users.values():
            data["read"].pop(conv, None)
        if channel:
            self.leftovers.gone.pop(conv, None)
            await self._async_unset(conv)  # zapisuje i odświeża strony
            return
        await self._save_config()
        self.async_reset()

    async def async_leftovers(self) -> dict[str, Any]:
        """Do ramek na dole Ustawienia → Historia."""
        return {"talks": self.leftovers.talks(self._messages), "things": await self.leftovers.async_things()}

    async def async_drop_thing(self, kind: str, ident: str) -> None:
        """Usuń dane węzła albo przekaźnika, którego już nie ma."""
        await self.leftovers.async_drop(kind, ident)
        self.settings = logic.without(self.settings, ident)
        if kind == "relay":
            self.guard.rows.pop(ident, None)
            self.clocks.rows.pop(ident, None)
            await self._save_traffic()
        await self._save_config()
        self.async_reset()

    @callback
    def _send_all(self, event: dict[str, Any]) -> None:
        for send in list(self._listeners):
            send(event)

    # ---- wysyłka ----

    async def async_send(
        self,
        user: User,
        conv: str,
        text: str,
        again: str | None = None,
        wanted: str | None = None,
        reply: str | None = None,
    ) -> None:
        """Wyślij wiadomość. again = ta, którą zastępuje ponowna wysyłka, wanted = węzeł, reply = na którą odpowiada."""
        if not self.allowed(user, conv):
            raise NetworkError("not_allowed")
        author = {"u": user.id, "n": user.name or ""}
        old = None
        if again:
            old = next((m for m in self._messages.get(conv, []) if m["i"] == again and m.get("o")), None)
            if old is None or (old.get("u") != user.id and not user.is_admin):
                raise NetworkError("not_allowed")
            content = old["m"]
            reply = (old.get("re") or {}).get("i")
            author = {key: old[key] for key in ("u", "n", "g") if key in old}
        else:
            text = logic.clean(text)
            if not text:
                raise NetworkError("empty")
            sign = logic.signature(self.settings, user.id, user.name or "", user.is_admin)
            content = logic.compose(sign, text)
            if sign:
                author["g"] = sign
        if not self._able(user, conv) and await self._refresh(True):
            self.async_reset()
        name = logic.channel_name(conv)
        if not self._able(user, conv):
            raise NetworkError("no_contact" if name is None else "no_channel")
        quote = self.async_exists(conv, reply) if reply else None
        await self.async_transmit(self._pick(user, conv, wanted), conv, content, author, user.id, quote)
        if old is not None:
            await self.async_delete([old["i"]])

    async def async_transmit(
        self,
        station: Station,
        conv: str,
        content: str,
        author: dict[str, Any],
        user_id: str | None = None,
        reply: dict[str, Any] | None = None,
        until: float | None = None,
        mark: str = "",
    ) -> str:
        """Nadaj gotową treść i zwróć jej numer w historii. Uprawnienia sprawdza ten, kto to wywołuje.

        mark = numer wiadomości z innej integracji. O jej niepowodzeniu mówi Outbox.
        """
        direct = logic.channel_name(conv) is None
        spot: dict[str, Any] = {"conv": conv, "who": author.get("rn") or author.get("n") or "", "outside": bool(mark)}
        if mark:
            spot["id"] = mark
        ident, state, reason = "", "sent", ""
        try:
            ident = await self._transmit(station, conv, content, author, user_id, reply, until, spot)
        except Withdrawn:
            state = "cancelled"
            raise NetworkError("withdrawn") from None
        except Late:
            state = "expired"
            raise
        except NetworkError as err:
            state, reason = "failed", err.code
            raise
        finally:
            # Odrzuconych od razu, jeszcze przed kolejką, nie zapisujemy: kto pisał, widzi powód
            if "at" in spot and (ident or not mark) and (ident or state != "sent"):
                went = spot.get("went") or time.time()
                row = {"t": went, "kind": kind_of(author, direct), "conv": conv, "node": station.tag, "who": spot["who"]}
                row |= {"wait": round(went - spot["at"]), "msg": ident, "state": state, "reason": reason}
                self.recent.add(row, (self.async_exists(conv, ident) or {}).get("x") if ident else None)
                self._recent_changed()
        return ident

    async def _transmit(
        self,
        station: Station,
        conv: str,
        content: str,
        author: dict[str, Any],
        user_id: str | None,
        reply: dict[str, Any] | None,
        until: float | None,
        spot: dict[str, Any],
    ) -> str:
        node, name = station.node, logic.channel_name(conv)
        given = logic.clean_region(author.get("rg", ""))
        author = {key: value for key, value in author.items() if key != "rg"}
        if not node.net.replies or not (reply or {}).get("e"):
            reply = None
        if node.net is not net_of(conv) or (name is not None and name not in node.channels):
            raise NetworkError("no_contact" if name is None else "no_channel")
        if logic.size(content) > logic.limit_for(conv, node.node_name):
            raise NetworkError("too_long")
        if not node.online:
            raise NetworkError("node_silent" if node.silent else "node_down", node.node_name)
        await node.async_ready()
        if name is None:
            try:
                return await self.deliveries.async_send(station, conv, content, author, reply, until, spot)
            except NetworkError as err:
                code = err.detail if err.detail in ("rejected", "contact_not_found") else err.code
                if self._notifier and not self._notifier.replying:
                    self.hass.async_create_task(self._notifier.async_failed(code, ""))
                raise NetworkError(code, err.detail) from err

        # Po kolei, żeby stan jednej wiadomości nie trafił do drugiej
        async with station.gate.turn(kind_of(author, False), until, spot):
            done = self.hass.loop.create_future()
            station.pending = {"conv": conv, "text": content, "author": author, "done": done}
            station.pending["more"] = {"re": logic.quoted(reply)} if reply else {}
            station.pending["target"] = ("channel", node.channels[name])
            context = Context(user_id=user_id)
            try:
                # Integracja może podać własny region, a bez niego obowiązuje ustawiony w czacie
                region = f"#{given}" if given else logic.region_for(self.settings, name, station.tag)
                more = {"reply": reply["e"]} if reply else {}
                await node.async_send_channel(name, content, region, context, **more)
            except HomeAssistantError as err:
                # Powód bywa już w zdarzeniu, wtedy jest dokładniejszy
                if not (done.done() and done.exception()):
                    raise NetworkError("failed", str(err)) from err
            finally:
                station.pending = None
            if not done.done():
                raise NetworkError("failed")
            return str(await done)

    # ---- kolejka dla innych integracji ----

    def _ready(self, conv: str) -> list[Station]:
        """Węzły, które mają tę rozmowę, w kolejności z ustawień kolejki."""
        order = self.settings["queue"]["nodes"].get(net_of(conv).code, [])
        found = [item for item in self.within(conv) if self.has(item, conv)]
        return sorted(found, key=lambda item: order.index(item.tag) if item.tag in order else len(order))

    def _air(self, code: str) -> Air | None:
        """Węzły jednej sieci słyszą się nawzajem, więc nadają na zmianę, chyba że stoją daleko od siebie."""
        if code in self.settings["queue"]["apart"] or sum(s.node.net.code == code for s in self.stations.values()) < 2:
            return None
        return self._airs.setdefault(code, Air())

    async def async_forward(self, conv: str, text: str, until: float) -> bool:
        """Nadaj wiadomość z innej sieci. False = żaden węzeł tej rozmowy teraz nie działa."""
        station = next((item for item in self._ready(conv) if item.node.online), None)
        if station is None:
            return False
        await self.async_transmit(station, conv, text, {"fw": 1}, until=until)
        return True

    @callback
    def async_forward_changed(self) -> None:
        """Nowy stan reguł przekazywania."""
        self._send_admins({"type": "forward", "rules": self.bridge.shown()})

    async def _outbox_send(self, conv: str, text: str, item: dict[str, Any], until: float) -> str | None:
        """Nadaj cudzą wiadomość pierwszym działającym węzłem. None = trzeba poczekać."""
        station = next((item for item in self._ready(conv) if item.node.online), None)
        if station is None:
            return None
        names = self.outbox.kinds.get(item["kind"]) or {}
        author = {"n": names.get("source") or item["kind"], "ex": item["kind"]}
        if item.get("region"):
            author["rg"] = item["region"]
        try:
            return await self.async_transmit(station, conv, text, author, until=until, mark=item["id"])
        except NetworkError as err:
            if err.code in ("node_down", "node_silent", "not_connected"):
                return None
            raise

    def outbox_size(self, conv: str) -> int | None:
        """Ile bajtów zmieści się w tej rozmowie. None, gdy żaden węzeł jej nie ma."""
        found = [item for item in self.within(conv) if self.has(item, conv)]
        return min((logic.limit_for(conv, item.node.node_name) for item in found), default=None)

    def _outbox_find(self, network: str, channel: str, person: str) -> list[str]:
        """Rozmowy o tej nazwie. Osoba po nazwie albo po kluczu."""
        nets = [code for code, net in NETS.items() if network in ("", code, net.domain)]
        if channel:
            return [logic.channel_id(channel, code) for code in nets]
        key = person.removeprefix("!").lower()
        same = [item["conv"] for item in self.people() if person in (item["name"], item["key"])]
        return [conv for conv in [*same, *(logic.direct_id(key, code) for code in nets)] if conv[:2] in nets]

    @callback
    def _outbox_lost(self, item: dict[str, Any], conv: str, state: str, reason: str) -> None:
        """Cudza wiadomość nie wyszła. Po odmowie nie ma rozmowy, więc pokazujemy podany adres."""
        now, names = time.time(), self.outbox.kinds.get(item["kind"]) or {}
        row = {"t": now, "kind": item["kind"], "conv": conv, "to": "" if conv else item.get("to", ""), "node": ""}
        row |= {"who": names.get("source") or "", "wait": round(now - item["at"]), "msg": "", "state": state, "reason": reason}
        self.recent.add(row)
        self._recent_changed()

    def _queue_data(self) -> dict[str, Any]:
        return {**self.outbox.data(), "recent": list(self.recent.rows)}

    @callback
    def _outbox_changed(self) -> None:
        self._queue.async_delay_save(self._queue_data, _SAVE_DELAY)
        self._queue_moved()

    @callback
    def _queue_moved(self) -> None:
        """Ktoś stanął w kolejce albo z niej wyszedł."""
        self._send_admins({"type": "queue", **self._queue_now()})

    @callback
    def _recent_changed(self) -> None:
        self._queue.async_delay_save(self._queue_data, _SAVE_DELAY)
        self._send_admins({"type": "queue", **self.queue()})

    def _queue_now(self) -> dict[str, Any]:
        """Co nadaje i co czeka, osobno w każdym węźle. Treści nie ma, bo rozmowy prywatne należą do kont."""
        nodes = [{"node": tag, "rows": station.gate.rows()} for tag, station in self.stations.items()]
        placed = {(row["id"], row["conv"]) for node in nodes for row in node["rows"] if "conv" in row}
        held = [
            {"id": item["id"], "kind": item["kind"], "conv": conv, "at": item["at"], "state": "node", "outside": True}
            for item in self.outbox.items.values()
            if item["state"] == "waiting"
            for conv in item["convs"]
            if (item["id"], conv) not in placed and conv not in item["done"]
        ]
        # Po usunięciu naszej integracji jej wiersze znikają z listy, a po powrocie są na swoim miejscu
        away = {source for source in _OURS if not self.hass.config_entries.async_entries(source)}
        gone = [kind for kind in {**self.outbox.kinds, **self.settings["queue"]["rows"]} if kind.partition(":")[0] in away]
        return {"kinds": self.outbox.kinds, "gone": gone, "nodes": nodes, "held": held}

    def queue(self) -> dict[str, Any]:
        """Do panelu: zgłoszone rodzaje, co czeka i co ostatnio wyszło."""
        return {**self._queue_now(), "recent": list(self.recent.rows)}

    def withdraw(self, ident: str) -> bool:
        """Wycofaj wiadomość, która jeszcze czeka."""
        if ident in self.outbox.items:
            return self.outbox.cancel(ident)
        return any(station.gate.withdraw(ident) for station in self.stations.values())

    async def async_register(self, source: str, name: str, kinds: dict[str, Any]) -> list[str]:
        """Inna integracja zapowiada swoje wiadomości. Nasze własne stają w kolejce od razu."""
        allowed = self.outbox.register(source, name, kinds)
        if source not in _OURS or not self.hass.config_entries.async_entries(source):
            return allowed
        for key in kinds:
            if (kind := f"{source}:{key}") not in self.settings["queue"]["rows"]:
                await self.async_queue_add(kind, ours=True)
        return self.outbox.register(source, name, kinds)

    async def async_queue_add(self, kind: str, ours: bool = False) -> None:
        """Dodaj wiersz na miejscu, które proponuje integracja. Cudza nie wejdzie nad nasze pilne."""
        queue, place = self.settings["queue"], (self.outbox.kinds.get(kind) or {}).get("place", "normal")
        mine = {k for k in queue["rows"] if k.partition(":")[0] in _OURS and self.outbox.kinds.get(k, {}).get("place") == "urgent"}
        row = {"open": ours, "limit": 0 if ours and place == "urgent" else LIMIT, "new": True}
        order = put(queue["order"], kind, place, mine if place == "urgent" else set())
        await self.async_set_settings({"queue": {"order": order, "rows": {**queue["rows"], kind: row}}})

    # ---- bot ----

    @callback
    def async_bot_changed(self) -> None:
        """Zapisz dziennik i odśwież zakładkę „Bot”."""
        self._config.async_delay_save(self._config_data, _SAVE_DELAY)
        self._send_admins({"type": "bot"})

    async def async_set_bot(self, change: dict[str, Any]) -> None:
        """Zapisz ustawienia bota."""
        self.bot.set(change)
        await self._save_config()
        self._send_admins({"type": "bot"})

    async def async_clear_bot_log(self) -> None:
        """Wyczyść dziennik bota."""
        self.bot.clear()
        await self._save_config()
        self._send_admins({"type": "bot"})

    @callback
    def _send_admins(self, event: dict[str, Any]) -> None:
        for send, user in list(self._listeners.items()):
            if user.is_admin:
                send(event)

    # ---- dawna historia ----

    async def async_import(self, entity_ids: list[str]) -> int:
        """Przenieś wiadomości z czujników dawnego czatu. Można powtórzyć bez duplikatów."""
        count = 0
        for entity_id in entity_ids:
            state = self.hass.states.get(entity_id)
            for item in (state.attributes.get("wiadomosci") if state else None) or []:
                sent = dt_util.parse_datetime(str(item.get("t")))
                if sent is None or not (parsed := logic.old_message(item, sent.timestamp())):
                    continue
                conv, msg = parsed
                messages = self._messages.setdefault(conv, [])
                # Nowy czat zapisał tę samą wiadomość o ułamek sekundy inaczej
                if any(m["m"] == msg["m"] and abs(m["t"] - msg["t"]) < 15 for m in messages):
                    continue
                if msg.get("o"):
                    msg |= self._author_by_signature(msg["m"])
                messages.append({"i": uuid.uuid4().hex[:12], **msg})
                count += 1
        for messages in self._messages.values():
            messages.sort(key=lambda m: m["t"])
        self._trim()
        self.async_reset()
        return count
