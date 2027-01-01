"""Powiadomienia na telefon z odpowiedzią. Telefon do konta przypisuje administrator."""

from __future__ import annotations

from collections import OrderedDict, deque
import logging
import time
from typing import TYPE_CHECKING, Any
import uuid

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.event import async_call_later
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from . import logic
from .const import PANEL_URL
from .podstawa import NetworkError, RadioNode
from .stan import METER

if TYPE_CHECKING:
    from .chat import Chat

_LOGGER = logging.getLogger(__name__)
_ACTION = "MESH_RADIO_CHAT_"
_KEEP = 200
_WORD_PAUSE = 300
_FLOOD = (5, 60)  # tyle powiadomień z jednej rozmowy w tylu sekundach, potem jedno zbiorcze
_DAY = (7, 22)  # godziny, w których drobne sprawy przekaźnika mają dźwięk
_TEXTS = {
    "pl": {
        "title": "Czat radiowy",
        "alarm": "Kanał alarmowy",
        "mention": "oznaczył(a) Cię",
        "word": "pisze o",
        "reply": "Odpowiedz",
        "read": "Przeczytane",
        "failed": "Nie wysłano odpowiedzi",
        "old": "Ta odpowiedź przyszła za późno. Otwórz czat i wyślij ją jeszcze raz.",
        "too_long": "Wiadomość jest za długa.",
        "not_sent": "Wiadomość nie wyszła",
        "why": "Powód",
        "not_connected": "brak połączenia z węzłem",
        "contact_not_found": "nie ma takiego kontaktu",
        "rejected": "węzeł odrzucił wiadomość",
        "traffic_policy": "limit nadawania w integracji MeshCore",
        "long": "za długa wiadomość",
        "other": "błąd wysyłania",
        "offline": "Węzeł {} nie odpowiada od {} min.",
        "online": "Węzeł {} znów działa.",
        "record": "Nowy rekord zasięgu",
        "watch": "Przekaźnik ucichł",
        "watch_text": "{} nie był słyszany od {} godz.",
        "watch_back": "Przekaźnik znów działa",
        "guard": "Przekaźnik nie odpowiada",
        "guard_text": "{} nie odpowiedział na trzy pytania. Ostatni znak życia: {}.",
        "crowd": "Tłok w sieci",
        "clock": "Zegar przekaźnika spieszy",
        "clock_text": "{} spieszy o {}. Czat nie może go cofnąć sam. Naciśnij „Napraw zegar” przy przekaźniku.",
        "clock_home": "Zegar Home Assistanta się nie zgadza",
        "clock_home_text": "Różni się od wzorca o {}. Do poprawienia czat nie ustawia zegarów przekaźników.",
        "clock_late": "Zegar przekaźnika jest zły",
        "clock_late_text": "{} spóźnia się o {}. Czat próbował go ustawić, ale się nie udało.",
        "boot": "Przekaźnik uruchomił się ponownie",
        "boot_text": "{}.",
        "boot_more": "{}. To już {}. raz w ciągu doby, sprawdź zasilanie.",
        "battery": "Słaba bateria przekaźnika",
        "battery_text": "{}: {} V.",
        "repeat": "Przekaźnik nie podaje dalej",
        "repeat_text": "{} ma wyłączone przekazywanie wiadomości.",
        "firmware": "Nowe firmware MeshCore {}",
        "firmware_text": "Do aktualizacji: {}.",
        "control": "Sterowanie przez radio",
        "control_text": "{} → {}: {}",
        "wrong": "Ktoś próbuje sterować",
        "wrong_text": "Reguła „{}” milknie na godzinę. Złe kody: {}, ostatni od: {}",
        "twin": "Bot odrzucił polecenie",
        "twin_text": "{}: do klucza tej osoby pasuje ktoś jeszcze. Usuń obcy kontakt z węzła.",
        "more": "Jeszcze {}, otwórz czat.",
        "hush": "Ciche",
        "crowd_text": "{}: eter zajęty przez {}% czasu. Lepiej teraz nie wysyłać długich wiadomości.",
        "record_text": "{} km: {}, {}",
    },
    "en": {
        "title": "Radio chat",
        "alarm": "Emergency channel",
        "mention": "mentioned you",
        "word": "writes about",
        "reply": "Reply",
        "read": "Mark as read",
        "failed": "Reply not sent",
        "old": "This reply came too late. Open the chat and send it again.",
        "too_long": "The message is too long.",
        "not_sent": "Message not sent",
        "why": "Reason",
        "not_connected": "no connection to the node",
        "contact_not_found": "no such contact",
        "rejected": "the node rejected the message",
        "traffic_policy": "sending limit in the MeshCore integration",
        "long": "the message is too long",
        "other": "sending error",
        "offline": "Node {} has not responded for {} min.",
        "online": "Node {} is back.",
        "record": "New range record",
        "watch": "Repeater went quiet",
        "watch_text": "{} has not been heard for {} h.",
        "watch_back": "Repeater is back",
        "guard": "Repeater does not answer",
        "guard_text": "{} did not answer three questions. Last sign of life: {}.",
        "crowd": "The network is crowded",
        "clock": "A repeater clock is ahead",
        "clock_text": "{} is ahead by {}. Press Repair the clock next to the repeater.",
        "clock_home": "The Home Assistant clock is wrong",
        "clock_home_text": "It differs from the time standard by {}. Repeater clocks are not set until then.",
        "clock_late": "A repeater clock is wrong",
        "clock_late_text": "{} is behind by {}. The chat tried to set it, but without success.",
        "boot": "A repeater restarted",
        "boot_text": "{}.",
        "boot_more": "{}. Restarts in the last 24 hours: {}. Check its power supply.",
        "battery": "A repeater battery is low",
        "battery_text": "{}: {} V.",
        "repeat": "A repeater is not forwarding",
        "repeat_text": "{} has message forwarding switched off.",
        "firmware": "New MeshCore firmware {}",
        "firmware_text": "To update: {}.",
        "control": "Control over radio",
        "control_text": "{} → {}: {}",
        "wrong": "Someone is trying to control your home",
        "wrong_text": "Rule “{}” goes silent for an hour. Wrong codes: {}, the last one from: {}",
        "twin": "The bot refused a command",
        "twin_text": "{}: someone else matches this person's key. Remove the strange contact from the node.",
        "more": "{} more, open the chat.",
        "hush": "Quiet",
        "crowd_text": "{}: the air is busy {}% of the time. Better not send long messages now.",
        "record_text": "{} km: {}, {}",
    },
}


async def phones(hass: HomeAssistant) -> list[dict[str, str]]:
    """Telefony z aplikacją Home Assistanta: usługa i nazwa, po której ktoś go pozna."""
    names: dict[str, str] = {}
    for entry in hass.config_entries.async_entries("mobile_app"):
        own = str(entry.data.get("device_name") or entry.title)
        devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        name = next((item.name_by_user or item.name for item in devices), None) or own
        user = await hass.auth.async_get_user(str(entry.data.get("user_id") or ""))
        # „SM-S908B” nic nie mówi, a konto w aplikacji już tak
        if user and user.name and user.name.lower() not in name.lower():
            name = f"{name} ({user.name})"
        names[f"mobile_app_{slugify(own)}"] = name
    found = [name for name in hass.services.async_services_for_domain("notify") if name.startswith("mobile_app_")]
    rows = [{"id": name, "name": names.get(name) or name[11:].replace("_", " ")} for name in found]
    return sorted(rows, key=lambda row: row["name"].lower())


class Notifier:
    """Kto, o czym i jak ma się dowiedzieć."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Przygotuj pamięć odpowiedzi."""
        self._hass = hass
        self._chat = chat
        self._replies: OrderedDict[str, tuple[str, str]] = OrderedDict()
        self._shown: set[tuple[str, str]] = set()
        self._timers: dict[str, CALLBACK_TYPE] = {}
        self._offline: set[str] = set()
        self._words: dict[tuple[str, str], float] = {}  # kiedy ostatnio o własnym słowie
        self._sent: dict[tuple[str, str], deque[float]] = {}  # kiedy szły ostatnie powiadomienia z rozmowy
        self._more: dict[tuple[str, str], int] = {}  # ile czeka na zbiorcze
        self.replying = False  # o nieudanej odpowiedzi z telefonu mówi osobne powiadomienie
        self._unsub = hass.bus.async_listen("mobile_app_notification_action", self._on_action)

    @callback
    def async_close(self) -> None:
        """Przestań słuchać."""
        self._unsub()
        for cancel in self._timers.values():
            cancel()
        self._timers.clear()

    def _text(self, key: str) -> str:
        return _TEXTS["pl" if self._hass.config.language == "pl" else "en"][key]

    def _phone(self, user_id: str) -> str | None:
        phone = (self._chat.settings["accounts"].get(user_id) or {}).get("phone")
        return phone if phone and self._hass.services.has_service("notify", phone) else None

    async def _notify(self, phone: str, message: str, title: str, data: dict[str, Any]) -> None:
        try:
            await self._hass.services.async_call(
                "notify", phone, {"message": message, "title": title, "data": data}, blocking=True
            )
        except Exception as err:  # noqa: BLE001 - brak telefonu nie może zatrzymać czatu
            _LOGGER.warning("Nie wysłano powiadomienia na %s: %s", phone, err)

    @METER.task
    async def async_message(self, conv: str, name: str, msg: dict[str, Any], control: bool = False) -> None:
        """Nowa cudza wiadomość albo wiadomość innego domownika. control = powie o niej async_control."""
        for user_id in list(self._chat.settings["accounts"]):
            if not (phone := self._phone(user_id)) or msg.get("u") == user_id:
                continue
            user = await self._hass.auth.async_get_user(user_id)
            if user is None or not user.is_active or not self._chat.allowed(user, conv):
                continue
            if control and user.is_admin:
                continue
            if logic.is_hidden(prefs := self._chat.prefs(user), conv, msg):
                continue
            names, relays, alarm = self._chat.names, self._chat.own_relays, self._chat.settings["alarm"]
            reason = logic.notify_reason(prefs, conv, msg, names, alarm, relays)
            if reason == "word" and not self._due(user_id, conv):
                # Rozmowa o przekaźniku to zwykle kilka wiadomości pod rząd. Zostaje przełącznik kanału
                reason = "channel" if logic.wants(prefs, conv, alarm) else None
            if reason and (reason == "alarm" or not self._flood(user_id, conv, name)):
                await self._send(user_id, phone, conv, name, msg, reason)

    def _due(self, user_id: str, conv: str) -> bool:
        """O nazwie przekaźnika i własnym słowie najwyżej raz na kilka minut z jednego kanału."""
        now = time.monotonic()
        if now - self._words.get((user_id, conv), -_WORD_PAUSE) < _WORD_PAUSE:
            return False
        self._words[user_id, conv] = now
        return True

    def _flood(self, user_id: str, conv: str, name: str) -> bool:
        """Seria wiadomości nie może zasypać telefonu. True = policzona do zbiorczego."""
        key, now = (user_id, conv), time.monotonic()
        times = self._sent.setdefault(key, deque(maxlen=_FLOOD[0]))
        if key not in self._more and (len(times) < _FLOOD[0] or now - times[0] >= _FLOOD[1]):
            times.append(now)
            return False
        if key not in self._more:

            async def tell(_now: Any) -> None:
                self._timers.pop(f"more {key}", None)
                count = self._more.pop(key, 0)
                self._sent.pop(key, None)
                if count and (phone := self._phone(user_id)):
                    self._shown.add(key)
                    data = {**self._place(conv), "channel": self._text("title")}
                    await self._notify(phone, self._text("more").format(count), name, data)

            self._more[key] = 0
            self._timers[f"more {key}"] = async_call_later(self._hass, _FLOOD[1], tell)
        self._more[key] += 1
        return True

    @staticmethod
    def _place(conv: str) -> dict[str, Any]:
        """Które powiadomienie zastąpić i co otworzyć po dotknięciu."""
        address = f"/{PANEL_URL}#{conv.replace('#', '%23').replace(' ', '%20')}"
        tag = f"mesh_radio_chat_{conv}"
        return {"tag": tag, "group": "mesh_radio_chat", "clickAction": address, "url": address}

    async def _send(self, user_id: str, phone: str, conv: str, name: str, msg: dict[str, Any], reason: str) -> None:
        token = uuid.uuid4().hex[:10]
        author = msg.get("n") or msg["s"]
        # Na kanale odpowiedź zaczyna się od @[nadawca], tak jak w aplikacji, albo wskazuje numer wiadomości
        numbered = msg["i"] if msg.get("e") else None
        tag = "" if numbered or msg.get("o") or logic.channel_name(conv) is None else f"@[{msg['s']}] "
        self._replies[token] = (conv, tag, numbered)
        while len(self._replies) > _KEEP:
            self._replies.popitem(last=False)
        self._shown.add((user_id, conv))
        text = msg["m"]
        if msg.get("g") and text.startswith(f"{msg['g']} "):
            text = text[len(msg["g"]) + 1 :]
        head = {"alarm": f"{self._text('alarm')}: ", "mention": ""}.get(reason, "")
        who = f"{author} {self._text('mention')}" if reason == "mention" else author
        if reason == "word" and (user := await self._hass.auth.async_get_user(user_id)):
            found = logic.mentioned(self._chat.prefs(user), conv, msg, (), self._chat.own_relays)
            who = f"{author} {self._text('word')} „{found[1]}”" if found else author
        data: dict[str, Any] = {
            **self._place(conv),
            "ttl": 0,
            "priority": "high",
            "channel": self._text("alarm" if reason == "alarm" else "title"),
            "actions": [
                {"action": f"{_ACTION}REPLY_{token}", "title": self._text("reply"), "behavior": "textInput"},
                {"action": f"{_ACTION}READ_{token}", "title": self._text("read")},
            ],
        }
        if reason == "alarm":
            data["importance"] = "high"
        await self._notify(phone, f"{who}: {text}", f"{head}{name}", data)

    async def async_clear(self, user_id: str, conv: str | None) -> None:
        """Przeczytane na ekranie, więc powiadomienie znika z telefonu."""
        for shown in [item for item in self._shown if item[0] == user_id and conv in (None, item[1])]:
            self._shown.discard(shown)
            if phone := self._phone(user_id):
                await self._notify(phone, "clear_notification", "", {"tag": f"mesh_radio_chat_{shown[1]}"})

    async def _on_action(self, event: Event) -> None:
        kind, _, token = str(event.data.get("action") or "").removeprefix(_ACTION).partition("_")
        if not str(event.data.get("action") or "").startswith(_ACTION) or not event.context.user_id:
            return
        # Uprawnienia zawsze według właściciela telefonu, a nie treści powiadomienia
        user = await self._hass.auth.async_get_user(event.context.user_id)
        if user is None:
            return
        conv, tag, numbered = self._replies.get(token, (None, "", None))
        problem = "old" if conv is None and kind == "REPLY" else None
        if conv and self._chat.allowed(user, conv):
            text = str(event.data.get("reply_text") or "").strip()
            if kind == "REPLY" and text:
                self.replying = True
                try:
                    await self._chat.async_send(user, conv, tag + text, reply=numbered)
                except NetworkError as err:
                    problem = "too_long" if err.code == "too_long" else "failed"
                finally:
                    self.replying = False
            if not problem:
                await self._chat.async_read(user, conv)
        if problem and (phone := self._phone(user.id)):
            detail = "" if problem == "failed" else self._text(problem)
            text = str(event.data.get("reply_text") or "")
            await self._notify(phone, f"{detail} „{text}”".strip(), self._text("failed"), {"group": "mesh_radio_chat"})

    async def async_failed(self, reason: str, channel: str) -> None:
        """Węzeł nie wysłał wiadomości, także tej z bota, alertów albo automatyzacji."""
        known = ("not_connected", "contact_not_found", "rejected", "traffic_policy")
        why = self._text("long" if reason == "too_long" else reason if reason in known else "other")
        head = f"{self._text('not_sent')}{f': {channel}' if channel else ''}"
        await self._async_admins(f"{self._text('why')}: {why}.", "failed", "failed", head)

    async def async_record(self, distance: float, sender: str, name: str) -> None:
        """Najdalsza wiadomość od początku."""
        text = self._text("record_text").format(round(distance), sender, name)
        await self._async_admins(text, "record", "record", self._text("record"))

    async def async_watch(self, name: str, hours: int | None) -> None:
        """Pilnowany przekaźnik ucichł, a bez hours: znów go słychać."""
        text = self._text("watch_text").format(name, hours) if hours else f"{name}."
        await self._async_admins(text, f"watch_{name}", "watch", self._text("watch" if hours else "watch_back"))

    async def async_guard(self, name: str, last: float | None) -> None:
        """Własny przekaźnik przestał odpowiadać na pytania, a bez last: odpowiada znowu."""
        text = f"{name}."
        if last is not None:
            when = dt_util.as_local(dt_util.utc_from_timestamp(last)).strftime("%d.%m, %H:%M") if last else "–"
            text = self._text("guard_text").format(name, when)
        await self._async_admins(text, f"watch_{name}", "watch", self._text("watch_back" if last is None else "guard"))

    async def async_clock(self, name: str, off: float) -> None:
        """Przekaźnik spieszy albo nie dał się ustawić, a bez nazwy: zegar Home Assistanta nie zgadza się ze wzorcem."""
        size = abs(off)
        pl = self._hass.config.language == "pl"
        days = "dni" if pl else "days"
        span = f"{size:.0f} s" if size < 120 else f"{size / 60:.0f} min" if size < 7200 else f"{size / 3600:.0f} h"
        span = f"{size / 86400:.0f} {days}" if size >= 172800 else span
        if name:
            word = "clock" if off > 0 else "clock_late"
            await self._async_admins(
                self._text(f"{word}_text").format(name, span), f"clock_{name}", "clock", self._text(word), True
            )
        else:
            await self._async_admins(
                self._text("clock_home_text").format(span), "clock_home", "clock", self._text("clock_home")
            )

    async def async_relay(self, name: str, kind: str, value: float) -> None:
        """Restart, słaba bateria albo wyłączone przekazywanie własnego przekaźnika."""
        text = self._text(f"{kind}_text").format(name, self._number(value))
        if kind == "boot" and value > 1:
            text = self._text("boot_more").format(name, int(value))
        await self._async_admins(text, f"{kind}_{name}", "watch", self._text(kind), True)

    def _number(self, value: float) -> str:
        text = f"{value:.2f}"
        return text.replace(".", ",") if self._hass.config.language == "pl" else text

    async def async_firmware(self, version: str, names: list[str]) -> None:
        """Jest nowsze firmware dla własnych urządzeń."""
        text = self._text("firmware_text").format(", ".join(names))
        await self._async_admins(text, "firmware", "firmware", self._text("firmware").format(version), True)

    async def async_control(self, sender: str, what: str, result: str) -> None:
        """Ktoś sterował domem przez radio."""
        text = self._text("control_text").format(sender, what, result)
        await self._async_admins(text, uuid.uuid4().hex[:6], "control", self._text("control"))

    async def async_warn(self, kind: str, *facts: str) -> None:
        """Złe kody („wrong”: reguła, ile, ostatni nadawca) albo podobny klucz („twin”: nadawca)."""
        text = self._text(f"{kind}_text").format(*facts)
        await self._async_admins(text, f"{kind}_{facts[0]}", "control", self._text(kind))

    async def async_crowd(self, name: str, level: int) -> None:
        """Eter jest zajęty dłużej niż chwilę."""
        await self._async_admins(self._text("crowd_text").format(name, level), "crowd", "crowd", self._text("crowd"))

    # ---- węzeł ----

    @callback
    def async_link(self, node: RadioNode) -> None:
        """Węzeł połączył się albo zniknął. Krótkie przerwy pomijamy."""
        tag = node.tag
        if cancel := self._timers.pop(tag, None):
            cancel()
        if node.online:
            if tag in self._offline:
                self._offline.discard(tag)
                message = self._text("online").format(node.node_name)
                self._hass.async_create_task(self._async_admins(message, tag))
            return
        minutes = self._chat.settings["offline"]

        async def check(_now: Any) -> None:
            self._timers.pop(tag, None)
            if not node.online:
                self._offline.add(tag)
                await self._async_admins(self._text("offline").format(node.node_name, minutes), tag)

        if tag not in self._offline:
            # Czas liczy się od ostatniego znaku życia, a nie od chwili, w której ktoś zauważył brak
            wait = max(1, minutes * 60 - node.quiet_for)
            self._timers[tag] = async_call_later(self._hass, wait, check)

    async def _async_admins(
        self, message: str, tag: str, kind: str = "offline", title: str | None = None, hush: bool = False
    ) -> None:
        """Powiadom administratorów. hush = w nocy bez dźwięku."""
        extra: dict[str, Any] = {}
        if hush and not _DAY[0] <= dt_util.now().hour < _DAY[1]:
            extra = {"channel": self._text("hush"), "importance": "low", "push": {"sound": "none"}}
        for user_id in list(self._chat.settings["accounts"]):
            user = await self._hass.auth.async_get_user(user_id)
            if not user or not user.is_admin or not self._chat.prefs(user)["notify"].get(kind, True):
                continue
            if phone := self._phone(user_id):
                await self._notify(
                    phone, message, title or self._text("title"), {"tag": f"mesh_radio_chat_node_{tag}", **extra}
                )
