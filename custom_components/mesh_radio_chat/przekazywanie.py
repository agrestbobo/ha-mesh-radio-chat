"""Przekazywanie wiadomości między sieciami. Tylko według reguł administratora, na początku nie ma żadnej.

Zasady: para kanałów i kierunek; na początku znak sieci i autor; przekazana wiadomość nie idzie dalej; limit na godzinę.
Nigdy: wiadomości prywatne, polecenia dla domu i odpowiedzi bota. Do MeshCom idzie tylko to, co właściciel znaku
napisał sam ze swojego konta: to sieć krótkofalarska, a wszystko wychodzi tam pod jego znakiem.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Coroutine
import re
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback

from . import logic
from .kolejka import Late
from .podstawa import NetworkError
from .sieci import NETS, net_of

if TYPE_CHECKING:
    from .chat import Chat

_FRESH = 600  # sekund. Starszej wiadomości nie warto już przekazywać
_MARK = re.compile(rf"\[(?:{'|'.join(code.upper() for code in NETS)})\] ")


def compose(source: str, author: str, text: str, room: int) -> str:
    """Treść z pochodzeniem. Za długa kończy się wielokropkiem."""
    full = f"[{net_of(source).code.upper()}] {author}: {text}"
    if logic.size(full) <= room:
        return full
    return f"{full.encode()[: room - 3].decode(errors='ignore').rstrip()}…"


class Bridge:
    """Przekazuje to, co przyszło na wybrane kanały."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Liczniki są tylko w pamięci. Po restarcie nic zaległego nie idzie."""
        self._hass = hass
        self._chat = chat
        self._sent: dict[str, deque[float]] = {}
        self._state: dict[str, dict[str, Any]] = {}
        self._tasks: set[Any] = set()

    @callback
    def async_close(self) -> None:
        """Nie nadawaj niczego po zatrzymaniu."""
        for task in list(self._tasks):
            task.cancel()

    def _way(self, rule: dict[str, Any], conv: str) -> str | None:
        """Dokąd ta reguła przekazuje z tej rozmowy."""
        if not rule["on"]:
            return None
        target = rule["to"] if rule["from"] == conv else rule["from"] if rule["both"] and rule["to"] == conv else None
        if target is None or not logic.may_forward(conv, target) or (logic.leaks(conv, target) and not rule["sure"]):
            return None
        return target

    @staticmethod
    def _licensed(rule: dict[str, Any], target: str, msg: dict[str, Any]) -> bool:
        """Konto pewne jest tylko przy wiadomości napisanej w czacie. Nazwę w radiu może wpisać każdy."""
        return not logic.needs_owner(target) or bool(msg.get("o") and rule["owner"] and msg.get("u") == rule["owner"])

    def _skip(self, conv: str, msg: dict[str, Any]) -> bool:
        """Co nie idzie dalej, niezależnie od reguł."""
        if msg.get("o"):
            # Własne tylko te, które napisał domownik, a nie bot, próba, przekazywanie czy inna integracja
            if not msg.get("u") or any(msg.get(name) for name in ("b", "tr", "fw", "ex")):
                return True
        elif msg["s"] in self._chat.names:
            return True  # nasz węzeł usłyszany drugim węzłem
        return bool(_MARK.match(msg["m"])) or msg.get("off") == 1 or self._chat.bot.orders(msg["m"])

    @callback
    def async_message(self, conv: str, msg: dict[str, Any]) -> None:
        """Nowa wiadomość na kanale."""
        targets: dict[str, dict[str, Any]] = {}
        for rule in self._chat.settings["forward"]:
            if (target := self._way(rule, conv)) is not None and self._licensed(rule, target, msg):
                targets.setdefault(target, rule)
        if not targets or self._skip(conv, msg):
            return
        for target, rule in targets.items():
            times, now = self._sent.setdefault(rule["id"], deque()), time.time()
            while times and now - times[0] > 3600:
                times.popleft()
            if len(times) >= rule["limit"]:
                self._note(rule, lost="limit")
                continue
            times.append(now)
            self._run(self._forward(rule, conv, target, msg))

    def _run(self, job: Coroutine[Any, Any, None]) -> None:
        task = self._hass.async_create_background_task(job, "mesh_radio_chat przekazywanie")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _forward(self, rule: dict[str, Any], conv: str, target: str, msg: dict[str, Any]) -> None:
        room = self._chat.outbox_size(target)
        if room is None:
            self._note(rule, lost="no_channel")
            return
        text = compose(conv, msg["s"], msg["m"], room)
        try:
            sent = await self._chat.async_forward(target, text, time.time() + _FRESH)
        except Late:
            self._note(rule, lost="late")
        except NetworkError as err:
            self._note(rule, lost=err.code)
        else:
            self._note(rule, lost="" if sent else "node_down")

    @callback
    def _note(self, rule: dict[str, Any], lost: str) -> None:
        row = self._state.setdefault(rule["id"], {"done": 0, "lost": 0, "why": "", "at": 0.0})
        row["at"], row["why"] = time.time(), lost
        row["lost" if lost else "done"] += 1
        self._chat.async_forward_changed()

    def shown(self) -> dict[str, dict[str, Any]]:
        """Stan reguł do panelu."""
        now, known = time.time(), {rule["id"] for rule in self._chat.settings["forward"]}
        return {
            ident: {**row, "hour": sum(now - at < 3600 for at in self._sent.get(ident, ()))}
            for ident, row in self._state.items()
            if ident in known
        }
