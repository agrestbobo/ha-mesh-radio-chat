"""Próba zasięgu: seria krótkich wiadomości i porównanie, kto je powtórzył."""

from __future__ import annotations

import asyncio
import time
from typing import TYPE_CHECKING, Any
import uuid

from . import logic
from .podstawa import NetworkError

if TYPE_CHECKING:
    from homeassistant.auth.models import User

    from .chat import Chat

_KEEP = 20
_LISTEN = 60  # sekund. Tyle najdłużej czekamy na powtórzenia ostatniej wiadomości


class Trials:
    """Wyniki prób, od najnowszej."""

    def __init__(self, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._chat = chat
        self.rows: list[dict[str, Any]] = []
        self._task: asyncio.Task[None] | None = None

    def load(self, rows: list[dict[str, Any]]) -> None:
        """Wczytaj wyniki. Próby przerwanej restartem nie dokańczamy."""
        self.rows = rows
        for row in rows:
            if row["state"] == "running":
                row["state"] = "stopped"

    def close(self) -> None:
        """Nie nadawaj już nic więcej."""
        if self._task:
            self._task.cancel()

    def start(self, user: User, conv: str, label: str, count: int, gap: int, wanted: str | None) -> None:
        """Zacznij próbę. Na Public nigdy, bo czytają go wszyscy."""
        name = logic.channel_name(conv)
        if name is None or name.lower() == "public":
            raise NetworkError("trial_public")
        if self._task and not self._task.done():
            raise NetworkError("trial_busy")
        station = self._chat.pick(user, conv, wanted)
        if name not in station.node.channels:
            raise NetworkError("no_channel")
        # Poza MeshCore kanałem wszystkich jest główny, jeśli nie ma własnego klucza
        if logic.net_of(conv) is not logic.MESHCORE and not station.node.channels[name] and logic.is_open(conv):
            raise NetworkError("trial_public")
        if not station.node.online:
            raise NetworkError("not_connected")
        row = {
            "id": uuid.uuid4().hex[:8],
            "label": " ".join(label.split())[:40],
            "conv": conv,
            "t": time.time(),
            "count": count,
            "sent": 0,
            "state": "running",
            "relays": [],
            "heard": 0,
        }
        self.rows = [row, *self.rows][:_KEEP]
        self._task = self._chat.hass.async_create_background_task(
            self._run(row, station, user, gap), "mesh_radio_chat trial"
        )

    def stop(self) -> None:
        """Przerwij, a z tego, co wyszło, policz wynik."""
        self.close()

    def remove(self, ident: str) -> None:
        """Usuń wynik. Trwającej próby się nie usuwa."""
        self.rows = [row for row in self.rows if row["id"] != ident or row["state"] == "running"]

    async def _run(self, row: dict[str, Any], station: Any, user: User, gap: int) -> None:
        word = "Próba zasięgu" if self._chat.hass.config.language == "pl" else "Range test"
        try:
            for number in range(1, row["count"] + 1):
                if number > 1:
                    await asyncio.sleep(gap)
                author = {"u": user.id, "n": user.name or "", "tr": row["id"]}
                text = f"{word} {number}/{row['count']}"
                await self._chat.async_transmit(station, row["conv"], text, author, user.id)
                row["sent"] = number
                self._chat.async_trials_changed()
            for _ in range(_LISTEN):
                if all((msg.get("x") or {}).get("end") for msg in self._messages(row)):
                    break
                await asyncio.sleep(1)
            row["state"] = "done"
        except NetworkError as err:
            row |= {"state": "failed", "error": err.code}
        except asyncio.CancelledError:
            row["state"] = "stopped"
            raise
        finally:
            row |= self.result(row)
            self._chat.async_trials_changed()

    def _messages(self, row: dict[str, Any]) -> list[dict[str, Any]]:
        return self._chat.trial_messages(row["conv"], row["id"])

    def result(self, row: dict[str, Any]) -> dict[str, Any]:
        """Ile wiadomości ktoś powtórzył i jak mocno było słychać każdy przekaźnik."""
        found: dict[str, dict[str, Any]] = {}
        heard = 0
        for msg in self._messages(row):
            state = msg.get("x") or {}
            by = state.get("by") or []
            heard += bool(by or state.get("heard"))
            for name, snr, code in by:
                item = found.setdefault(code, {"name": name, "count": 0, "all": []})
                item["count"] += 1
                if snr is not None:
                    item["all"].append(snr)
        relays = [
            {
                "name": item["name"],
                "count": item["count"],
                "snr": round(sum(item["all"]) / len(item["all"]), 1) if item["all"] else None,
            }
            for item in found.values()
        ]
        relays.sort(key=lambda item: (-item["count"], -(item["snr"] if item["snr"] is not None else -99)))
        return {"heard": heard, "relays": relays}

    def listed(self) -> list[dict[str, Any]]:
        """Do panelu, z bieżącym wynikiem trwającej próby."""
        return [
            {**row, **(self.result(row) if row["state"] == "running" else {}), "name": logic.channel_name(row["conv"])}
            for row in self.rows
        ]
