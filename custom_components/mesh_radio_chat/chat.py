"""Serce czatu: historia, uprawnienia i wysyłka."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from datetime import timedelta
import logging
import time
from typing import Any
import uuid

from homeassistant.auth.models import User
from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.event import async_call_later, async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from . import logic
from .const import DOMAIN
from .meshcore import MeshCore, NetworkError
from .powiadomienia import Notifier
from .radio import Radio
from .wezel import Nodes

_LOGGER = logging.getLogger(__name__)
_SAVE_DELAY = 30
_PAGE = 50
_SEARCH = 60


SETTLE = (5, 10, 15, 30, 60, 120)  # sekundy między sprawdzeniami kanałów po starcie


class Chat:
    """Czat jednego węzła, wspólny dla wszystkich kont."""

    def __init__(self, hass: HomeAssistant, node: MeshCore) -> None:
        """Przygotuj pamięć."""
        self.hass = hass
        self.node = node
        self.radio = Radio()
        self.settings: dict[str, Any] = dict(logic.DEFAULT_SETTINGS)
        self._users: dict[str, dict[str, Any]] = {}
        self._messages: dict[str, list[dict[str, Any]]] = {}
        # Prywatne: tylko administrator Home Assistanta może odczytać pliki
        self._history: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.history", private=True)
        self._config: Store[dict[str, Any]] = Store(hass, 1, f"{DOMAIN}.settings", private=True)
        self._listeners: dict[Callable[[dict[str, Any]], None], User] = {}
        self._lock = asyncio.Lock()
        self._pending: dict[str, Any] | None = None
        self._unsubs: list[CALLBACK_TYPE] = []
        self._notifier: Notifier | None = None
        self._settling: CALLBACK_TYPE | None = None
        self._stopped = False
        self.nodes = Nodes(hass, node)

    async def async_start(self) -> None:
        """Wczytaj dane i zacznij słuchać."""
        history = await self._history.async_load() or {}
        self._messages = history.get("messages", {})
        self.radio.data = history.get("radio", {})
        config = await self._config.async_load() or {}
        self.settings = {**logic.DEFAULT_SETTINGS, **config.get("settings", {})}
        self._users = config.get("users", {})
        for messages in self._messages.values():
            for msg in messages:
                # Po restarcie nikt już nie dośle stanu tej wiadomości
                if "x" in msg and not msg["x"].get("end"):
                    msg["x"] |= {"end": True, "old": True}
        await self.nodes.async_start()
        self.node.async_listen(
            {
                "message": self._on_message,
                "message_sent": self._on_sent,
                "message_send_failed": self._on_failed,
                "delivery_update": self._on_delivery,
                "raw_event": self._on_raw,
                "connected": self._on_link,
                "disconnected": self._on_link,
            }
        )
        self._unsubs.append(async_track_time_interval(self.hass, self._async_tick, timedelta(minutes=10)))
        await self.node.async_refresh(True)
        self._settle()
        self._trim()
        self._notifier = Notifier(self.hass, self)

    async def async_stop(self) -> None:
        """Zapisz i odłącz."""
        self._stopped = True
        self.node.async_close()
        if self._settling:
            self._settling()
            self._settling = None
        self._send_all({"type": "stopped"})
        if self._notifier:
            self._notifier.async_close()
        self._listeners.clear()
        while self._unsubs:
            self._unsubs.pop()()
        await self._history.async_save(self._history_data())

    # ---- zdarzenia z sieci ----

    @callback
    def _on_message(self, data: dict[str, Any]) -> None:
        if data.get("outgoing"):
            self._on_delivery(data)
            return
        direct = data.get("message_type") == "direct"
        key = str(data.get("pubkey_prefix") or "")
        if direct and not key or not direct and not data.get("channel"):
            return
        if direct and self.nodes.on_direct(key, str(data.get("message") or "")):
            return
        conv = logic.direct_id(key) if direct else logic.channel_id(str(data["channel"]))
        hops = data.get("hop_count")
        contact = self.node.contact(key) if direct else None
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
        if path := logic.route(data.get("rx_log_data"), hops, self.node.relays):
            msg["r"] = path
        self._add(conv, msg)

    @callback
    def _on_sent(self, data: dict[str, Any]) -> None:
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
            conv = logic.direct_id(str(data.get("contact_public_key") or ""))
        else:
            index = data.get("channel_idx")
            name = next((name for name, idx in self.node.channels.items() if idx == index), None)
            if name is None:
                return
            conv = logic.channel_id(name)
        msg: dict[str, Any] = {"o": True, "s": self.node.node_name, "m": text, "q": send_id, "x": {}}
        if direct:
            msg["to"] = str(data.get("receiver") or "")
        pending = self._pending
        if pending and pending["conv"] == conv and pending["text"] == text:
            msg |= pending["author"]
            self._pending = None
            pending["done"].set_result(None)
        else:
            msg |= self._author_by_signature(text)
        self._add(conv, msg)

    @callback
    def _on_failed(self, data: dict[str, Any]) -> None:
        pending = self._pending
        # W tym samym czasie mogła się nie udać cudza wysyłka, np. z automatyzacji
        if pending and pending["target"] == (data.get("message_type"), data.get("channel_idx")):
            self._pending = None
            pending["done"].set_exception(
                NetworkError(str(data.get("reason") or "failed"), str(data.get("detail") or ""))
            )

    @callback
    def _on_delivery(self, data: dict[str, Any]) -> None:
        if not data.get("send_id") or not (found := self._find(data["send_id"])):
            return
        conv, msg = found
        state = logic.delivery(msg.get("x", {}), data, self.node.relays)
        if state != msg.get("x"):
            msg["x"] = state
            self._save()
            self._send(conv, {"type": "update", "conv": conv, "id": msg["i"], "x": state})

    @callback
    def _on_raw(self, data: dict[str, Any]) -> None:
        # Bez zapisu: częste pakiety odkładałyby go w nieskończoność. Zapisuje _async_tick
        self.radio.add(data, time.time())

    @callback
    def _on_link(self, _data: dict[str, Any]) -> None:
        self.hass.async_create_task(self._async_link())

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
            if await self.node.async_refresh(True):
                self.async_reset()
            if not self._settling:
                self._settle(step + 1)

        self._settling = async_call_later(self.hass, SETTLE[step], check)

    async def _async_link(self) -> None:
        # Czujnik stanu węzła zmienia się chwilę po zdarzeniu
        await asyncio.sleep(3)
        await self.node.async_refresh(True)
        self._settle()
        if self._notifier:
            self._notifier.async_link(self.node.online)
        self.async_reset()

    async def _async_tick(self, _now: Any) -> None:
        self._trim()
        if await self.node.async_refresh():
            self.async_reset()

    # ---- historia ----

    def _find(self, send_id: str) -> tuple[str, dict[str, Any]] | None:
        for conv, messages in self._messages.items():
            for msg in reversed(messages[-50:]):
                if msg.get("q") == send_id:
                    return conv, msg
        return None

    @callback
    def _add(self, conv: str, msg: dict[str, Any]) -> None:
        msg = {"i": uuid.uuid4().hex[:12], "t": round(time.time(), 3), **msg}
        new = conv not in self._messages
        messages = self._messages.setdefault(conv, [])
        messages.append(msg)
        self._messages[conv] = logic.trim(conv, messages, self.settings, time.time())
        self._save()
        if new:
            self.async_reset()
        else:
            self._send(conv, {"type": "message", "conv": conv, "msg": msg})
        if self._notifier:
            self.hass.async_create_task(self._notifier.async_message(conv, self._name(conv), msg))

    def _name(self, conv: str) -> str:
        name = logic.channel_name(conv)
        return name or str((self.node.contact(conv[5:]) or {}).get("adv_name") or conv[5:])

    def _author_by_signature(self, text: str) -> dict[str, Any]:
        for user_id, account in self.settings["accounts"].items():
            sign = account.get("signature")
            if sign and text.startswith(f"{sign} "):
                return {"u": user_id, "n": sign.rstrip(": "), "g": sign}
        return {}

    def _trim(self) -> None:
        now = time.time()
        self.radio.trim(now)
        for conv in list(self._messages):
            self._messages[conv] = logic.trim(conv, self._messages[conv], self.settings, now)
            if not self._messages[conv]:
                del self._messages[conv]
        self._save()

    @callback
    def _save(self) -> None:
        self._history.async_delay_save(self._history_data, _SAVE_DELAY)

    def _history_data(self) -> dict[str, Any]:
        return {"messages": self._messages, "radio": self.radio.data}

    async def _save_config(self) -> None:
        await self._config.async_save(self._config_data())

    def _config_data(self) -> dict[str, Any]:
        return {"settings": self.settings, "users": self._users}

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
        return {**logic.DEFAULT_PREFS, **self._user(user)["prefs"]}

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
    def async_relay_changed(self, user: User) -> None:
        """Postęp odczytu przekaźnika, tylko dla tego, kto go zaczął."""
        self._send_user(user.id, {"type": "relay", "relays": self.nodes.relays()})

    @callback
    def async_reset(self, user_id: str | None = None) -> None:
        """Wyślij pełny stan, gdy zmieniło się coś więcej niż jedna wiadomość."""
        for send, user in list(self._listeners.items()):
            if user_id in (None, user.id):
                send(self.async_state(user))

    @callback
    def async_state(self, user: User) -> dict[str, Any]:
        """Wszystko, co konto może zobaczyć, bez treści starszych wiadomości."""
        convs = {logic.channel_id(name): True for name in self.node.channels}
        convs |= {conv: convs.get(conv, False) for conv in self._messages}
        state: dict[str, Any] = {
            "type": "state",
            "user": {"id": user.id, "name": user.name, "admin": user.is_admin},
            "signature": logic.signature(self.settings, user.id, user.name or "", user.is_admin),
            "node": {
                "name": self.node.node_name,
                "online": self.node.online,
                "entities": self.node.async_entities(),
            },
            "alarm": {"channel": self.settings["alarm"], "hours": self.settings["alarm_hours"]},
            "prefs": self.prefs(user),
            "phone": bool((self.settings["accounts"].get(user.id) or {}).get("phone")),
            "convs": [self._conv(user, conv, exists) for conv, exists in convs.items() if self.allowed(user, conv)],
        }
        if user.is_admin:
            state["settings"] = self.settings
        return state

    def _conv(self, user: User, conv: str, exists: bool) -> dict[str, Any]:
        messages = self._messages.get(conv, [])
        name = logic.channel_name(conv)
        data = {
            "id": conv,
            "limit": logic.limit_for(conv, self.node.node_name),
            "unread": logic.unread(messages, user.id, self._since(user, conv)),
            "since": self._since(user, conv),
            "last": messages[-1] if messages else None,
        }
        if name is None:
            contact = self.node.contact(conv[5:])
            old = next((m.get("to") or m["s"] for m in reversed(messages) if m.get("to") or not m.get("o")), "")
            return data | {
                "name": str((contact or {}).get("adv_name") or old or conv[5:]),
                "private": True,
                "writable": contact is not None,
            }
        return data | {
            "name": name,
            "public": logic.is_public(name),
            "region": (logic.region_for(self.settings, name) or "")[1:],
            "small": name in self.settings["small"],
            "writable": exists,
        }

    @callback
    def async_messages(self, user: User, conv: str, before: str | None) -> dict[str, Any]:
        """Jedna strona rozmowy, od najnowszych."""
        messages = self._messages.get(conv, []) if self.allowed(user, conv) else []
        end = len(messages)
        if before:
            end = next((i for i, msg in enumerate(messages) if msg["i"] == before), 0)
        start = max(0, end - _PAGE)
        return {"messages": messages[start:end], "more": start > 0}

    @callback
    def async_search(self, user: User, text: str, author: bool = False) -> list[dict[str, Any]]:
        """Szukaj w dostępnych rozmowach, od najnowszych. author = tylko wiadomości tej osoby."""
        text = text.strip().lower()
        found = [
            {"conv": conv, "msg": msg}
            for conv, messages in self._messages.items()
            if self.allowed(user, conv)
            for msg in messages
            if text
            and (
                not msg.get("o") and text == msg["s"].strip().lower()
                if author
                else text in msg["m"].lower() or text in msg["s"].lower()
            )
        ]
        return sorted(found, key=lambda item: -item["msg"]["t"])[:_SEARCH]

    async def async_read(self, user: User, conv: str | None) -> None:
        """Oznacz jedną albo wszystkie rozmowy jako przeczytane."""
        now, data = time.time(), self._user(user)
        if conv is None:
            data["since"], data["read"] = now, {}
        else:
            data["read"][conv] = now
        await self._save_config()
        if conv is None:
            self.async_reset(user.id)
        else:
            self._send_user(user.id, {"type": "read", "conv": conv, "since": now})
        if self._notifier:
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
        self._send_user(user.id, {"type": "prefs", "prefs": self.prefs(user)})

    async def async_set_settings(self, change: dict[str, Any]) -> None:
        """Zapisz ustawienia wspólne."""
        self.settings = logic.clean_settings(self.settings, change)
        await self._save_config()
        self._trim()
        self.async_reset()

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

    @callback
    def _send_all(self, event: dict[str, Any]) -> None:
        for send in list(self._listeners):
            send(event)

    # ---- wysyłka ----

    async def async_send(self, user: User, conv: str, text: str, again: str | None = None) -> None:
        """Wyślij wiadomość. again = identyfikator tej, którą zastępuje ponowna wysyłka."""
        if not self.allowed(user, conv):
            raise NetworkError("not_allowed")
        author = {"u": user.id, "n": user.name or ""}
        old = None
        if again:
            old = next((m for m in self._messages.get(conv, []) if m["i"] == again and m.get("o")), None)
            if old is None or (old.get("u") != user.id and not user.is_admin):
                raise NetworkError("not_allowed")
            content = old["m"]
            author = {key: old[key] for key in ("u", "n", "g") if key in old}
        else:
            text = logic.clean(text)
            if not text:
                raise NetworkError("empty")
            sign = logic.signature(self.settings, user.id, user.name or "", user.is_admin)
            content = logic.compose(sign, text)
            if sign:
                author["g"] = sign
        if logic.size(content) > logic.limit_for(conv, self.node.node_name):
            raise NetworkError("too_long")
        name = logic.channel_name(conv)
        if name is not None and name not in self.node.channels and await self.node.async_refresh(True):
            self.async_reset()
        if name is not None and name not in self.node.channels:
            raise NetworkError("no_channel")
        if name is None and self.node.contact(conv[5:]) is None:
            raise NetworkError("no_contact")

        # Po kolei, żeby stan jednej wiadomości nie trafił do drugiej
        async with self._lock:
            done = self.hass.loop.create_future()
            self._pending = {"conv": conv, "text": content, "author": author, "done": done}
            self._pending["target"] = ("direct", None) if name is None else ("channel", self.node.channels[name])
            context = Context(user_id=user.id)
            try:
                if name is None:
                    await self.node.async_send_direct(conv[5:], content, context)
                else:
                    region = logic.region_for(self.settings, name)
                    await self.node.async_send_channel(name, content, region, context)
            except HomeAssistantError as err:
                # Powód bywa już w zdarzeniu, wtedy jest dokładniejszy
                if not (done.done() and done.exception()):
                    raise NetworkError("failed", str(err)) from err
            finally:
                self._pending = None
            if not done.done():
                raise NetworkError("failed")
            await done
        if old is not None:
            await self.async_delete([old["i"]])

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
