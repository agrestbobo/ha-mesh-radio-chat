"""Bot: odpowiada i steruje domem według reguł administratora. Po instalacji jest wyłączony."""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
import logging
import random
import secrets
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from . import logic, reguly, sterowanie
from .podstawa import NetworkError
from .sieci import net_of
from .stan import METER

if TYPE_CHECKING:
    from .chat import Chat, Station

_LOGGER = logging.getLogger(__name__)
# Czujniki telefonu, z których widać, gdzie ktoś jest
_WHEREABOUTS = ("geocoded_location", "detected_activity", "wifi_connection", "wifi_bssid", "_ssid", "_bssid")
_HOUR = 3600
_PATIENCE = 3  # sekundy na godzinę nadania, która przy prywatnych bywa znana chwilę po wiadomości
_SETTLED = 60  # sekundy po połączeniu, w których węzeł oddaje zaległe wiadomości


class Bot:
    """Reguły, limity i dziennik odpowiedzi."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._hass = hass
        self._chat = chat
        self.settings: dict[str, Any] = dict(reguly.DEFAULT_BOT)
        self.log: list[dict[str, Any]] = []
        self._used: list[list[Any]] = []  # odebrane polecenia, żeby nagranie nie zadziałało drugi raz
        self._keys: dict[str, str] = {}  # początek klucza uprawnionej osoby: cały klucz
        self._tasks: set[asyncio.Task[None]] = set()

    def load(self, data: dict[str, Any]) -> None:
        """Wczytaj zapisane reguły i dziennik."""
        saved = data.get("settings") or {}
        if "keep" not in saved:
            # Do wersji 0.5.0 „bez limitu” było pod 20
            for rule in saved.get("rules") or []:
                if rule["limits"].get("hops") == 20:
                    rule["limits"]["hops"] = reguly.HOPS_ANY
        self.settings = reguly.clean_bot(saved, saved)
        self.log = data.get("log") or []
        self._used = data.get("used") or []
        self._keys = data.get("keys") or {}
        for row in self.log:
            if not row.get("m") and not row.get("x"):
                row["x"] = "restart"  # czekało na wysłanie, gdy Home Assistant się zatrzymał

    def restore(self, data: dict[str, Any]) -> None:
        """Ustawienia i reguły z kopii. Dziennik i zużyte polecenia zostają."""
        log, used, keys = self.log, self._used, self._keys
        self.load({**data, "log": []})
        self.log, self._used, self._keys = log, used, keys

    def data(self) -> dict[str, Any]:
        """Do zapisania."""
        return {"settings": self.settings, "log": self.log, "used": self._used, "keys": self._keys}

    def public(self) -> dict[str, Any]:
        """Dla panelu, bez kodów."""
        rules = [
            {
                **rule,
                "code": reguly.SAME_CODE if rule["code"] else "",
                "why": self._control_problem(rule),
                "risk": bool(rule["action"]) and self._touches(rule["action"]["entity"])["level"] == "risk",
            }
            for rule in self.settings["rules"]
        ]
        return {"settings": {**self.settings, "rules": rules}}

    def entries(self, rule: str, result: str, count: int) -> dict[str, Any]:
        """Najnowsze wpisy dziennika, po odfiltrowaniu."""
        rows = [
            {**row, "o": kind}
            for row in reversed(self.log)
            if not row.get("z") and rule in ("", row["r"]) and result in ("", kind := reguly.outcome(row))
        ]
        return {"rows": rows[:count], "count": len(rows)}

    def clear(self) -> None:
        """Wyczyść dziennik. Limity liczą się dalej."""
        self.log = reguly.trim_log(self.log, 0, time.time())

    @callback
    def async_close(self) -> None:
        """Nie wysyłaj już tego, co czekało na swoją kolej."""
        for task in list(self._tasks):
            task.cancel()

    # ---- ustawienia ----

    def _class(self, entity_id: str, deep: int = 3) -> str | None:
        """Rodzaj encji. Grupa osób i adres z telefonu też zdradzają, kto jest w domu."""
        entry = er.async_get(self._hass).async_get(entity_id)
        if entry and entry.platform == "mobile_app" and str(entry.unique_id).endswith(_WHEREABOUTS):
            return "location"
        if not (state := self._hass.states.get(entity_id)):
            return None
        listed = state.attributes.get("entity_id")
        members = [item for item in listed if item != entity_id] if deep and isinstance(listed, list | tuple) else []
        if any(reguly.is_secret(item, self._class(item, deep - 1)) for item in members):
            return "presence"
        return state.attributes.get("device_class")

    def _touches(self, entity: str) -> dict[str, Any]:
        """Czego dotknie czynność i jak jest to ryzykowne."""
        try:
            found, clear = sterowanie.contents(self._hass, entity)
        except Exception:  # noqa: BLE001 - zmiana w Home Assistancie nie może zatrzymać bota
            _LOGGER.exception("Nie udało się sprawdzić, czego używa %s", entity)
            # Nie wiadomo, co jest w środku, więc jak zamek
            found, clear = {entity, "lock."}, False
        domains = {item.partition(".")[0] for item in found}
        kinds = reguly.LOCKED | reguly.GATES | reguly.NOTICE
        risky = sorted(item for item in found - {entity, "lock."} if item.partition(".")[0] in kinds)
        names = []
        for item in risky[:10]:
            state = self._hass.states.get(item)
            names.append(str((state.attributes.get("friendly_name") if state else None) or item))
        return {"level": reguly.level(domains, clear), "found": names, "clear": clear, "domains": domains}

    def _does(self, entity: str) -> dict[str, Any]:
        """Do ostrzeżenia przy wyborze skryptu. Decyduje administrator, więc niczego nie blokuje."""
        try:
            does, hidden = sterowanie.deeds(self._hass, sterowanie.contents(self._hass, entity)[0])
        except Exception:  # noqa: BLE001 - brak ostrzeżenia nie może zatrzymać edytora
            return {"does": [], "hidden": True}
        return {"does": does, "hidden": hidden}

    def _twin(self, key: str) -> bool:
        """Czy początek klucza uprawnionej osoby pasuje też do kogoś innego."""
        full = {
            item for station in self._chat.stations.values() for item in station.node.contacts if item.startswith(key)
        }
        if len(full) == 1:
            self._keys.setdefault(key, next(iter(full)))
        return bool(full - {self._keys.get(key)}) if key in self._keys else len(full) > 1

    def _control_problem(self, rule: dict[str, Any]) -> str | None:
        """Czy tryb bota pozwala na tę czynność. Skrypt mógł się zmienić po zapisaniu reguły."""
        if not rule["action"]:
            return None
        return reguly.action_problem(rule, self.settings["mode"], self._touches(rule["action"]["entity"])["domains"])

    def set(self, change: dict[str, Any]) -> None:
        """Zapisz ustawienia. Zła reguła nie zostaje przyjęta."""
        old, new = self.settings, reguly.clean_bot(self.settings, change)
        used: set[str] = set()
        codes = {rule["id"]: rule["code"] for rule in self.settings["rules"]}
        for rule in new["rules"]:
            if rule["code"] == reguly.SAME_CODE and rule["id"] not in used:
                rule["code"] = codes.get(rule["id"]) or reguly.SAME_CODE
            if not rule["id"] or rule["id"] in used:
                rule["id"] = secrets.token_hex(4)
            used.add(rule["id"])
            if found := reguly.problem(rule, self._class):
                raise NetworkError(f"bot_{found}", rule["name"])
        self.settings = new
        # Osoba usunięta z reguł i zaznaczona na nowo dostaje klucz zapamiętany od nowa
        people = {key for rule in new["rules"] for key in rule["people"]}
        self._keys = {key: full for key, full in self._keys.items() if key in people}
        for key in people:
            self._twin(key)
        for rule in new["rules"]:
            if not rule["on"] or not (found := self._control_problem(rule)):
                continue
            # Po zmianie trybu reguły, które przestały pasować, wyłączają się, ale nie znikają
            if "rules" in change:
                self.settings = old
                raise NetworkError(f"bot_{found}", rule["name"])
            rule["on"] = False
        self.log = reguly.trim_log(self.log, new["keep"], time.time())

    def preview(self, rule: dict[str, Any]) -> dict[str, Any]:
        """Jak wyglądałaby odpowiedź na przykładową wiadomość."""
        rule = reguly.clean_rule(rule)
        problem = reguly.problem({**rule, "code": rule["code"].replace(reguly.SAME_CODE, "0000")}, self._class)
        problem = problem or self._control_problem(rule)
        touches = self._touches(rule["action"]["entity"]) if rule["action"] else {}
        touches.pop("domains", None)
        if rule["action"] and rule["action"]["entity"].partition(".")[0] in ("script", "automation"):
            touches |= self._does(rule["action"]["entity"])
        names = self._chat.book.examples() or ["Wieża Północ", "Komin"]
        conv = rule["chats"][0] if rule["chats"] else ""
        facts = {"sender": "Wędrowiec", "hops": 3, "snr": 5.5, "route": [names[0], "Las", names[-1]]}
        facts["distance"] = ("line", 62) if rule["dist"] == "line" else ("route", 86)
        if rule["action"]:
            facts["result"] = sterowanie.example(self._hass, rule["action"], rule["check"], self._polish)
        text = self._answer(rule, conv, facts, self._limit(rule, conv))
        return {
            "text": text or "",
            "size": logic.size(text or ""),
            "limit": self._limit(rule, conv),
            "problem": problem or (None if text else "too_long"),
            "touches": touches,
        }

    def _limit(self, rule: dict[str, Any], conv: str) -> int:
        node = max(self._chat.names, key=logic.size, default="")
        return min(rule["limits"]["length"], logic.limit_for(conv or "mc:d:", node))

    # ---- sterowanie ----

    @property
    def _polish(self) -> bool:
        return self._hass.config.language == "pl"

    async def async_try(self, rule: dict[str, Any]) -> str:
        """Wykonaj czynność z reguły od razu, bez radia. Tylko dla administratora."""
        rule = reguly.clean_rule(rule)
        found = self._control_problem(rule) if rule["action"] else "action"
        # Kanał, osoby i kod nie mają tu znaczenia, bo klika administrator
        if found in ("action", "control_mode", "control_locked", "control_ack"):
            raise NetworkError(f"bot_{found}")
        if rule["check"] and reguly.problem(rule, self._class) == "check":
            raise NetworkError("bot_check")
        return (await sterowanie.act(self._hass, rule["action"], rule["check"], self._polish))[1]

    # ---- odpowiadanie ----

    @callback
    def async_message(
        self,
        station: Station,
        conv: str,
        msg: dict[str, Any],
        live: bool,
        sent: float | None = None,
        late: bool = False,
    ) -> None:
        """Nowa cudza wiadomość. live = usłyszana teraz, a nie oddana z zaległości, sent = czas nadania.

        late = już czekaliśmy na czas nadania wiadomości prywatnej.
        """
        if not self.settings["on"]:
            return
        text, sender = msg["m"], msg["s"]
        direct = logic.channel_name(conv) is None
        if direct:
            live = time.time() - station.linked > _SETTLED
        found = [
            (rule, how)
            for rule in self.settings["rules"]
            if rule["on"]
            and (rule["direct"] if direct else conv in rule["chats"])
            and (station.node.net.control or not rule["action"])
            and (how := reguly.matches_code(rule, text, self._chat.names))
        ]
        # Własny węzeł może nadawać z aplikacji w telefonie. Pomijamy tylko to, co nadał sam czat albo bot
        if not found or (sender in self._chat.names and self._chat.sent_lately(text)):
            return
        if reguly.skipped(self.settings["skip"], sender, text):
            return
        # Prywatnie liczy się klucz nadawcy, bo nazwę może wpisać każdy
        mine = [item for item in found if not direct or not item[0]["people"] or msg.get("k") in item[0]["people"]]
        rule, how = next((item for item in mine if item[1] == "ok"), (mine or found)[0])
        now = time.time()
        hops = msg.get("h")
        reason = None if live else "old"
        if not direct and rule["limits"]["hops"] < reguly.HOPS_ANY and (hops is None or hops > rule["limits"]["hops"]):
            reason = "hops"
        mark = [conv, sent, text]
        if not mine:
            reason = "who"
        elif rule["action"]:
            if problem := None if reason else self._control_problem(rule):
                reason = "control_off" if problem == "control_mode" else "risk"
            blocked = reguly.command_problem(rule, self.log, self._used, mark, now)
            if direct and live and not late and blocked in ("old", "again", "clock"):
                # Węzeł poda tę godzinę za chwilę. Do tego czasu znana może być tylko z poprzedniego takiego polecenia
                self._keep(self._wait(station, conv, msg, live, sent))
                return
            if how == "ok" and blocked not in ("old", "again", "clock"):
                # Także gdy zatrzyma je limit, inaczej nagranie zadziałałoby za chwilę
                self._used = [row for row in self._used if abs(now - row[1]) <= 2 * reguly.CLOCK][-1000:]
                self._used.append(mark)
            if direct and rule["people"] and self._twin(msg["k"]):
                blocked = "twin"
            if direct and how == "ok" and reguly.repeated(rule, self.log, conv, now):
                blocked = blocked or "again"  # nadawca ponowił, bo nie dostał potwierdzenia
            reason = reason or blocked
        if how == "code":
            reason = reason or "code"
        reason = reason or reguly.allowed_now(
            rule, self.log, conv, sender, now, dt_util.start_of_local_day().timestamp()
        )
        row = {"t": round(now, 1), "r": rule["id"], "c": conv, "s": sender}
        if hops is not None:
            row["h"] = hops
        if reason:
            row["x"] = reason
            if reason == "code" and len(mine) > 1:
                row["rs"] = [item[0]["id"] for item in mine if item[1] == "code"]
            told = any(item.get("x") == "twin" and item["s"] == sender and now - item["t"] < _HOUR for item in self.log)
            self._write(row)
            if self.settings["notify"] and reason == "code":
                # Raz, gdy reguła milknie. Liczą się próby pod każdą nazwą
                for item, _ in mine:
                    tries = item["limits"]["tries"]
                    if item["id"] in row.get("rs", [rule["id"]]) and reguly.wrong_codes(item, self.log, now) == tries:
                        self._chat.async_warn("wrong", item["name"] or item["words"][0], str(tries), sender)
            if self.settings["notify"] and reason == "twin" and not told:
                self._chat.async_warn("twin", sender)
            return
        # Wpis od razu, żeby druga wiadomość w czasie opóźnienia też widziała limit
        self._write(row)
        facts = {"sender": sender, "hops": hops, "snr": msg.get("d"), "route": msg.get("r")}
        if any(name == "distance" for name, _ in reguly.tokens(rule["answer"])):
            facts["from"] = (station, msg)
        self._keep(self._reply(station if direct else self._from(station, rule, conv), rule, conv, facts, row))

    def _keep(self, work: Coroutine[Any, Any, None]) -> None:
        task = self._hass.async_create_background_task(work, "mesh_radio_chat bot")
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _wait(self, station: Station, conv: str, msg: dict[str, Any], live: bool, sent: float | None) -> None:
        """Poczekaj na godzinę nadania polecenia prywatnego i sprawdź je jeszcze raz."""
        for _ in range(round(_PATIENCE * 4)):
            await asyncio.sleep(0.25)
            if (found := station.overheard.sent(msg.get("k"), msg["m"])) != sent:
                sent = found
                break
        self.async_message(station, conv, msg, live, sent, late=True)

    def orders(self, text: str) -> bool:
        """Czy to polecenie dla domu, także ze złym kodem. Takiej treści nie wolno powtarzać w innej sieci."""
        rules = [rule for rule in self.settings["rules"] if rule["action"] or rule["code"]]
        return any(reguly.matches_code(rule, text, self._chat.names) is not None for rule in rules)

    def controls(self, conv: str, msg: dict[str, Any]) -> bool:
        """Czy ta wiadomość to przyjęte polecenie, o którym przyjdzie osobne powiadomienie."""
        if not self.settings["on"] or not self.settings["notify"]:
            return False
        direct = logic.channel_name(conv) is None
        return any(
            rule["on"]
            and rule["action"]
            and net_of(conv).control
            and (rule["direct"] if direct else conv in rule["chats"])
            and (not direct or not rule["people"] or msg.get("k") in rule["people"])
            and reguly.matches_code(rule, msg["m"], self._chat.names) == "ok"
            and self._control_problem(rule) is None
            for rule in self.settings["rules"]
        )

    def _from(self, heard: Station, rule: dict[str, Any], conv: str) -> Station:
        """Węzeł wybrany w regule, a gdy nie ma na nim tego kanału, ten, który usłyszał."""
        chosen = self._chat.stations.get(rule["node"])
        return chosen if chosen and self._chat.has(chosen, conv) else heard

    def _write(self, row: dict[str, Any]) -> None:
        self.log = reguly.trim_log([*self.log, row], self.settings["keep"], time.time())
        self._chat.async_bot_changed()

    @METER.task
    async def _reply(
        self, station: Station, rule: dict[str, Any], conv: str, facts: dict[str, Any], row: dict[str, Any]
    ) -> None:
        if rule["action"]:
            row["a"], facts["result"] = await sterowanie.act(self._hass, rule["action"], rule["check"], self._polish)
            self._chat.async_bot_changed()
            if self.settings["notify"]:
                entity = rule["action"]["entity"]
                state = self._hass.states.get(entity)
                name = str((state.attributes.get("friendly_name") if state else None) or entity)
                self._chat.async_control(facts["sender"], name, facts["result"])
        if source := facts.pop("from", None):
            heard, msg = source
            facts["distance"] = self._chat.ranges.measure(msg, heard, rule["dist"])
        # Kilka botów w okolicy: losowa chwila, żeby nie nadawały jednocześnie
        await asyncio.sleep(random.uniform(min(5, rule["limits"]["delay"]), rule["limits"]["delay"]))
        # W tym czasie bot mógł zostać wyłączony, a kanał zmieniony
        current = next((item for item in self.settings["rules"] if item["id"] == rule["id"]), None)
        if not self.settings["on"] or current != rule:
            row["x"] = "off"
        elif reguly.problem(rule, self._class):
            row["x"] = "secret"
        elif (text := self._answer(rule, conv, facts, self._limit(rule, conv))) is None:
            row["x"] = "too_long"
        else:
            try:
                await self._chat.async_transmit(station, conv, text, {"n": "Bot", "b": True, "rn": rule["name"]})
                row["m"] = text
            except NetworkError as err:
                _LOGGER.debug("Bot: %s %s", err.code, err.detail)
                row["x"] = err.code
        self._chat.async_bot_changed()

    def _answer(self, rule: dict[str, Any], conv: str, facts: dict[str, Any], limit: int) -> str | None:
        polish = self._hass.config.language == "pl"
        states = {}
        for found in reguly.states_in(rule["answer"]):
            states[found] = self._state(*found, polish)
        facts = {
            **facts,
            "time": dt_util.now().strftime("%H:%M"),
            "channel": logic.channel_name(conv) or "",
            "states": states,
        }
        return reguly.compose(rule["answer"], facts, polish, limit)

    def _state(self, entity_id: str, places: str | None, polish: bool) -> str:
        state = self._hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return "brak danych" if polish else "no data"
        unit = str(state.attributes.get("unit_of_measurement") or "")
        try:
            value = f"{float(state.state):.{places}f}" if places is not None else str(state.state)
        except ValueError:
            value = str(state.state)
        if polish and unit:
            value = value.replace(".", ",")
        return sterowanie.state_word(state, polish) if value == state.state and not unit else f"{value} {unit}".strip()
