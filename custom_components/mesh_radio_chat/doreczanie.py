"""Wiadomości prywatne: wysyłka, ponawianie i potwierdzenia.

Trasę wybiera i zapamiętuje węzeł. Sam jednak nie ponawia i nie porzuca trasy, która
nie działa, bo to zadanie programu, który nim steruje. Robimy to jak aplikacja MeshCore:
zapisaną trasą, a ostatni raz po jej skasowaniu, czyli wszystkimi drogami.
"""

from __future__ import annotations

import asyncio
from collections import OrderedDict, deque
import logging
import random
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback

from .kolejka import Withdrawn, kind_of
from .logic import quoted
from .podstawa import NetworkError
from .stan import METER

if TYPE_CHECKING:
    from .chat import Chat, Station

_LOGGER = logging.getLogger(__name__)
_KEEP = 200
_WAIT = (5, 120)  # najmniej i najwięcej sekund na jedno potwierdzenie
_LATE = 60  # sekund. Po ostatniej próbie potwierdzenie bywa jeszcze w drodze
_SPREAD = 3  # losowy dodatek, żeby dwa węzły nie nadawały w kółko w tej samej chwili


class Deliveries:
    """Pilnuje wiadomości prywatnych, aż odbiorca potwierdzi albo skończą się próby."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._hass = hass
        self._chat = chat
        # Kod potwierdzenia -> (rozmowa, wiadomość, numer próby, kiedy wysłana).
        # Także po ostatniej próbie, bo bywa spóźnione
        self._codes: OrderedDict[str, tuple[str, str, int, float]] = OrderedDict()
        self._pace: dict[str, float] = {}  # ile naprawdę szło potwierdzenie w tej rozmowie
        self._early: deque[str] = deque(maxlen=20)
        self._waiting: dict[str, asyncio.Event] = {}
        self._tasks: set[asyncio.Task[None]] = set()

    @callback
    def async_close(self) -> None:
        """Nie nadawaj już niczego."""
        for task in self._tasks:
            task.cancel()

    async def async_send(
        self,
        station: Station,
        conv: str,
        text: str,
        author: dict[str, Any],
        reply: dict[str, Any] | None = None,
        until: float | None = None,
        spot: dict[str, Any] | None = None,
    ) -> str:
        """Pierwsza próba w swojej kolejce, następne w tle. Zwraca numer wiadomości w historii."""
        if not station.node.retries:
            return await self._send_once(station, conv, text, author, reply, until, spot)
        # Ta sama godzina w każdej próbie: po niej program odbiorcy może poznać powtórkę
        stamp = int(time.time())
        async with station.gate.turn(kind_of(author, True), until, spot):
            answer = await station.node.async_send_direct(conv[5:], text, stamp)
        flood, tries = answer.get("type") == 1, self._chat.settings["tries"]
        state = {"n": 1, "of": min(tries, 2) if flood else tries}
        receiver = str((self._chat.contact(conv) or {}).get("adv_name") or "")
        msg = self._chat.async_sent(station, conv, {"m": text, "to": receiver, "x": state, **author})
        self._waiting[msg["i"]] = asyncio.Event()
        self._expect(conv, msg, answer, 1)
        task = self._hass.async_create_background_task(
            self._follow(station, conv, msg, stamp, answer, flood), "mesh_radio_chat potwierdzenie"
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)
        return str(msg["i"])

    async def _send_once(
        self,
        station: Station,
        conv: str,
        text: str,
        author: dict[str, Any],
        reply: dict[str, Any] | None,
        until: float | None,
        spot: dict[str, Any] | None,
    ) -> str:
        """Radio samo ponawia i powie, czy odbiorca potwierdził."""
        async with station.gate.turn(kind_of(author, True), until, spot):
            answer = await station.node.async_send_direct(
                conv[5:], text, int(time.time()), reply=reply["e"] if reply else None
            )
        receiver = str((self._chat.contact(conv) or {}).get("adv_name") or "")
        msg = {"m": text, "to": receiver, "x": {}, "q": answer["send_id"], "e": answer["number"], **author}
        if reply:
            msg["re"] = quoted(reply)
        return str(self._chat.async_sent(station, conv, msg)["i"])

    @METER.task
    async def _follow(
        self, station: Station, conv: str, msg: dict[str, Any], stamp: int, answer: dict[str, Any], flood: bool
    ) -> None:
        ident, last = msg["i"], msg["x"]["of"]
        try:
            for number in range(1, last + 1):
                if number > 1:
                    if number == last and not flood:
                        await self._forget_route(station, conv)
                        flood = True
                    # Skasowana w czacie albo potwierdzona w czasie kasowania trasy
                    if not self._chat.async_exists(conv, ident) or self._waiting[ident].is_set():
                        return
                    self._change(conv, msg, {"n": number, "of": last, **({"all": True} if flood else {})})
                    async with station.gate.turn("direct", None, {"conv": conv, "who": msg.get("n") or "", "again": number}):
                        answer = await station.node.async_send_direct(conv[5:], msg["m"], stamp, number - 1)
                    self._expect(conv, msg, answer, number)
                if not answer.get("expected_ack"):
                    break  # bez kodu nie da się poznać potwierdzenia
                try:
                    async with asyncio.timeout(_patience(answer, self._pace.get(conv, 0)) + random.uniform(0, _SPREAD)):
                        await self._waiting[ident].wait()
                    return
                except TimeoutError:
                    if number < last:
                        continue
                # Bez tego „brak potwierdzenia” migałby tuż przed „dostarczono”
                try:
                    async with asyncio.timeout(_LATE):
                        await self._waiting[ident].wait()
                    return
                except TimeoutError:
                    pass
        except Withdrawn:
            _LOGGER.debug("Ponowienie wycofane")
        except NetworkError as err:
            _LOGGER.debug("Ponowienie: %s %s", err.code, err.detail)
        finally:
            self._waiting.pop(ident, None)
        if not msg["x"].get("ack"):
            self._change(conv, msg, {**msg["x"], "ack": False, "end": True})

    async def _forget_route(self, station: Station, conv: str) -> None:
        try:
            await station.node.async_forget_route(conv[5:])
        except NetworkError as err:
            _LOGGER.debug("Kasowanie trasy: %s %s", err.code, err.detail)

    def _change(self, conv: str, msg: dict[str, Any], state: dict[str, Any]) -> None:
        msg["x"] = state
        self._chat.async_changed(conv, msg)

    def _expect(self, conv: str, msg: dict[str, Any], answer: dict[str, Any], number: int) -> None:
        if not (code := str(answer.get("expected_ack") or "")):
            return
        self._codes[code] = (conv, msg["i"], number, time.monotonic())
        while len(self._codes) > _KEEP:
            self._codes.popitem(last=False)
        if code in self._early:
            self.async_ack(code)

    @callback
    def async_raw(self, data: dict[str, Any]) -> None:
        """Potwierdzenie z węzła."""
        if str(data.get("event_type") or "").rpartition(".")[2].lower() not in ("ack", "acknowledgement"):
            return
        if code := str((data.get("payload") or {}).get("code") or ""):
            self.async_ack(code)

    @callback
    def async_ack(self, code: str) -> None:
        """Odbiorca dostał wiadomość, choćby potwierdził którąś z wcześniejszych prób."""
        if code not in self._codes:
            self._early.append(code)  # bywa szybsze niż odpowiedź na polecenie wysłania
            return
        conv, ident, number, sent = self._codes[code]
        # Następnym razem czekamy tyle, ile trzeba, zamiast za wcześnie nadawać drugi raz
        self._pace[conv] = max(time.monotonic() - sent, self._pace.get(conv, 0) * 0.7)
        if waiting := self._waiting.get(ident):
            waiting.set()
        msg = self._chat.async_exists(conv, ident)
        if msg and not msg["x"].get("ack"):
            state = {key: msg["x"][key] for key in ("of", "all") if key in msg["x"]}
            self._change(conv, msg, {**state, "n": number, "ack": True, "end": True})


def _patience(answer: dict[str, Any], pace: float = 0) -> float:
    """Ile czekać. Węzeł szacuje czas według długości trasy, ale bywa, że za krótko."""
    told = answer.get("suggested_timeout")
    seconds = told / 1000 * 1.2 if isinstance(told, int | float) else 12
    return max(_WAIT[0], min(_WAIT[1], max(seconds, pace * 1.3)))
