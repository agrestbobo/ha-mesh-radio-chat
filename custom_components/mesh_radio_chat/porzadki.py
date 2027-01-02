"""Co zostało po usuniętych węzłach, kanałach i przekaźnikach. Nic nie kasuje się samo, bo urządzenie może wrócić."""

from __future__ import annotations

from pathlib import Path
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.storage import Store

from . import logic
from .const import DOMAIN
from .podstawa import NetworkError

if TYPE_CHECKING:
    from .chat import Chat

GRACE = 540  # sekund. Po starcie MeshCore podaje kanały po kolei, więc brak kanału musi potrwać
_FILE = f"{DOMAIN}.nodes."


def _files(folder: str) -> dict[str, float]:
    """Pliki węzłów w danych Home Assistanta: znacznik i chwila ostatniego zapisu."""
    return {path.name[len(_FILE) :]: path.stat().st_mtime for path in Path(folder).glob(f"{_FILE}*") if path.is_file()}


def _told(rows: Any) -> float | None:
    """Najnowsza chwila zapisana przy odczytach przekaźnika."""
    times = [row["t"] for row in rows.values() if isinstance(row, dict) and isinstance(row.get("t"), int | float)]
    return max(times, default=None)


class Leftovers:
    """Rozmowy bez węzła oraz dane po usuniętych węzłach i przekaźnikach."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Zacznij bez zapisanych braków."""
        self._hass = hass
        self._chat = chat
        self.gone: dict[str, float] = {}  # kanał, którego nie ma żaden węzeł: od kiedy
        self.names: dict[str, str] = {}  # węzeł: nazwa, bo po usunięciu nie ma kogo o nią zapytać

    def load(self, data: dict[str, Any]) -> None:
        """Z pliku ustawień."""
        self.gone, self.names = data.get("gone") or {}, data.get("names") or {}

    def data(self) -> dict[str, Any]:
        """Do zapisu."""
        return {"gone": self.gone, "names": self.names}

    # ---- rozmowy ----

    def why(self, conv: str) -> str | None:
        """Czemu rozmowy nie ma na liście: nie ma węzła tej sieci, kanału albo drugiego własnego węzła."""
        near = self._chat.within(conv)
        if not near:
            return "net"
        if logic.channel_name(conv) is None:
            key = near[0].node.key
            return "own" if len(near) == 1 and key and conv == logic.direct_id(key, near[0].node.net.code) else None
        since = self.gone.get(conv)
        if since is None or time.time() - since < GRACE or any(self._chat.has(item, conv) for item in near):
            return None
        return "channel"

    def look(self, convs: list[str]) -> bool:
        """Co 10 minut: zapamiętaj nazwy węzłów i brakujące kanały. Zwraca True, gdy jest co zapisać."""
        before, now = (dict(self.gone), dict(self.names)), time.time()
        for tag, station in self._chat.stations.items():
            if station.node.node_name:
                self.names[tag] = station.node.node_name
        for conv in convs:
            if logic.channel_name(conv) is None or not (near := self._chat.within(conv)):
                continue
            if any(self._chat.has(item, conv) for item in near):
                self.gone.pop(conv, None)
            elif all(item.node.online and item.node.channels for item in near):
                self.gone.setdefault(conv, now)
        self.gone = {conv: since for conv, since in self.gone.items() if conv in convs}
        return before != (self.gone, self.names)

    def drop_channel(self, conv: str) -> None:
        """Kanał usunięto w czacie, więc nie ma na co czekać."""
        self.gone[conv] = 0

    def talks(self, messages: dict[str, list[dict[str, Any]]]) -> list[dict[str, Any]]:
        """Rozmowy do ramki „Rozmowy bez węzła”, od najnowszej."""
        rows = [
            {
                "conv": conv,
                "name": self._chat.title_of(conv),
                "why": why,
                "count": len(found),
                "last": found[-1]["t"] if found else None,
            }
            for conv, found in messages.items()
            if (why := self.why(conv))
        ]
        return sorted(rows, key=lambda row: -(row["last"] or 0))

    # ---- urządzenia ----

    def _node_name(self, tag: str) -> str:
        for station in self._chat.stations.values():
            if found := station.node.contact(tag):
                return str(found.get("adv_name") or tag)
        return self.names.get(tag, tag)

    def _relays(self) -> dict[str, float | None]:
        """Przekaźniki, których nie ma już przy żadnym węźle, a czat coś o nich pamięta."""
        managers = [station.manager for station in self._chat.stations.values()]
        here = {key for manager in managers for key in manager.tracked()}
        found: dict[str, float | None] = dict.fromkeys(logic.relays_in(self._chat.settings) - here)
        for manager in managers:
            for key, rows in manager.kept().items():
                if key not in here:
                    found[key] = max(found.get(key) or 0, _told(rows) or 0) or None
        return found

    async def async_things(self) -> list[dict[str, Any]]:
        """Węzły i przekaźniki do ramki „Usunięte węzły i przekaźniki”."""
        files = await self._hass.async_add_executor_job(_files, self._hass.config.path(".storage"))
        tags = (set(files) | logic.nodes_in(self._chat.settings)) - set(self._chat.stations)
        nodes = [{"kind": "node", "id": tag, "name": self._node_name(tag), "at": files.get(tag)} for tag in tags]
        relays = [
            {"kind": "relay", "id": key, "name": self._chat.relay_name(key), "at": at} for key, at in self._relays().items()
        ]
        return sorted(nodes, key=lambda row: row["name"].lower()) + sorted(relays, key=lambda row: row["name"].lower())

    async def async_drop(self, kind: str, ident: str) -> None:
        """Usuń dane urządzenia, którego już nie ma. Tylko z listy, więc nigdy obecnego."""
        if not any((row["kind"], row["id"]) == (kind, ident) for row in await self.async_things()):
            raise NetworkError("not_allowed")
        if kind == "node":
            await Store(self._hass, 1, f"{_FILE}{ident}", private=True).async_remove()
            self.names.pop(ident, None)
            return
        for station in self._chat.stations.values():
            if station.manager.drop(ident):
                await station.manager.async_save()
