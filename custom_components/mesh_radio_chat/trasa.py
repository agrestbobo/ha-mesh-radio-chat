"""Sprawdzenie trasy: pakiet idzie przez wybrane przekaźniki do celu i wraca tą samą drogą.

Nadaje, więc tylko na żądanie administratora i z przerwą między próbami.
"""

from __future__ import annotations

import asyncio
import math
import random
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import callback

from . import odleglosc
from .const import REPEATER
from .meshcore import MeshCore, NetworkError

if TYPE_CHECKING:
    from .przekazniki import Book
    from .siec import Network

PAUSE = 30  # sekund między próbami
HOPS = 8  # tyle przekaźników można wybrać po drodze
_WAIT = (8, 45)  # sekund na powrót pakietu, od i do


def _codes(data: dict[str, Any], size: str, more: int) -> list[str] | None:
    """Skróty kolejnych przekaźników. None, gdy drogi nie ma albo jest uszkodzona."""
    count, width = data.get("out_path_len"), 2 * ((data.get(size) or 0) + more or 1)
    if not isinstance(count, int) or count < 0:
        return None
    path = str(data.get("out_path") or "").lower()
    codes = [path[i : i + width] for i in range(0, width * count, width)]
    return codes if all(len(code) == width for code in codes) else None


class Tracer:
    """Próby trasy z jednego węzła."""

    def __init__(self, node: MeshCore) -> None:
        """Zacznij bez prób."""
        self._node = node
        self._last = -math.inf
        self._waiting: dict[int, asyncio.Future[dict[str, Any]]] = {}

    @callback
    def add(self, event: dict[str, Any]) -> None:
        """Odpowiedź rozpoznajemy po numerze próby."""
        data = event.get("payload")
        if not str(event.get("event_type")).endswith("TRACE_DATA") or not isinstance(data, dict):
            return
        waiting = self._waiting.get(data.get("tag"))  # type: ignore[arg-type]
        if waiting and not waiting.done():
            waiting.set_result(data)

    def _relay(self, key: str) -> str:
        """Pełny klucz przekaźnika, który węzeł zna."""
        found = next((full for full, item in self._node.contacts.items() if full.startswith(key)), None)
        if found is None:
            raise NetworkError("contact_not_found")
        if self._node.contacts[found].get("type") != REPEATER:
            raise NetworkError("trace_relay")
        return found

    async def _find(self, key: str, book: Book, network: Network, own: bool) -> list[str]:
        """Droga do celu: zapamiętana w węźle, z ostatnich pakietów albo znaleziona teraz."""
        contact = self._node.contacts[key]
        if contact.get("added_to_node") and (codes := _codes(contact, "out_path_hash_mode", 1)) is not None:
            return codes
        if (way := network.way(key, book)) is not None:
            return way
        # Odpowie tylko przekaźnik, do którego węzeł jest zalogowany. Pytanie idzie przez całą sieć
        if own and contact.get("added_to_node"):
            try:
                found = await self._node.async_command(f"send_path_discovery_sync {key}")
            except NetworkError as err:
                raise NetworkError("trace_no_way") if err.code == "no_reply" else err from err
            # Węzeł nie mówi, na które pytanie to odpowiedź
            codes = _codes(found, "out_path_hash_len", 0)
            if codes is not None and key.startswith(str(found.get("pubkey_pre") or "-")):
                return codes
        raise NetworkError("trace_no_way")

    async def async_run(
        self, key: str, chosen: list[str] | None, book: Book, network: Network, own: bool = False
    ) -> dict[str, Any]:
        """Wyślij próbę i poczekaj na jej powrót."""
        left = self._last + PAUSE - time.monotonic()
        if left > 0:
            raise NetworkError("trace_wait", str(math.ceil(left)))
        target = self._relay(key)
        keys = None if chosen is None else [self._relay(item) for item in chosen]
        self._last = time.monotonic()
        codes = await self._find(target, book, network, own) if keys is None else keys
        # Jeden bajt na przekaźnik: dłuższe skróty w tym pakiecie zawodzą w prawdziwych sieciach
        way = [code[:2] for code in codes]
        tried = " → ".join(book.name_of(code) for code in [*codes, target])
        tag = random.randint(1, 0x7FFFFFFF)
        waiting = self._waiting[tag] = asyncio.get_running_loop().create_future()
        start = time.monotonic()
        try:
            sent = await self._node.async_command(f"send_trace 0 {tag} 0 {''.join([*way, target[:2], *reversed(way)])}")
            hint = sent.get("suggested_timeout")
            limit = hint / 800 if isinstance(hint, int | float) else 20
            data = await asyncio.wait_for(waiting, min(max(limit, _WAIT[0]), _WAIT[1]))
        except TimeoutError as err:
            raise NetworkError("trace_lost", tried) from err
        finally:
            del self._waiting[tag]
            self._last = time.monotonic()

        def stop(code: str) -> dict[str, Any]:
            # Najpierw kontakty węzła: baza poznaje nowy przekaźnik dopiero po chwili
            known = [full for full in self._node.relays if full.startswith(code)]
            full = known[0] if len(known) == 1 else book.only(code)
            contact = self._node.contacts.get(full or "") or {}
            place = odleglosc.place(contact) or book.place(full)
            return {"name": str(contact.get("adv_name") or book.name_of(code)), "place": place}

        snr = [row.get("snr") for row in data.get("path") or [] if isinstance(row, dict)]
        if len(snr) != 2 * len(way) + 2 or any(not isinstance(value, int | float) for value in snr):
            raise NetworkError("trace_lost", tried)
        relays = [stop(code) for code in codes]
        return {
            "stops": [*relays, stop(target), *reversed(relays)],
            "snr": snr,
            "ms": int((time.monotonic() - start) * 1000),
            "t": time.time(),
            "me": {"name": self._node.node_name, "place": self._node.place},
        }
