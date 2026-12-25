"""Bot: odpowiada i steruje domem według reguł administratora. Po instalacji jest wyłączony."""

from __future__ import annotations

import asyncio
import logging
import random
import secrets
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from . import logic, reguly
from .meshcore import NetworkError

if TYPE_CHECKING:
    from .chat import Chat, Station

_LOGGER = logging.getLogger(__name__)
_EXPECTED = {
    "turn_on": ("on",),
    "turn_off": ("off",),
    "open_cover": ("open", "opening"),
    "close_cover": ("closed", "closing"),
}
_WAIT = 10  # tyle sekund urządzenie ma na zmianę stanu
_STATES = {
    "on": ("włączone", "on"),
    "off": ("wyłączone", "off"),
    "open": ("otwarte", "open"),
    "opening": ("otwiera się", "opening"),
    "closed": ("zamknięte", "closed"),
    "closing": ("zamyka się", "closing"),
    "done": ("wykonane", "done"),
    "failed": ("nie udało się", "failed"),
}
_SETTLED = 60  # sekundy po połączeniu, w których węzeł oddaje zaległe wiadomości


class Bot:
    """Reguły, limity i dziennik odpowiedzi."""

    def __init__(self, hass: HomeAssistant, chat: Chat) -> None:
        """Przygotuj pamięć."""
        self._hass = hass
        self._chat = chat
        self.settings: dict[str, Any] = dict(reguly.DEFAULT_BOT)
        self.log: list[dict[str, Any]] = []
        self._used: list[list[Any]] = []  # wykonane polecenia, żeby nagranie nie zadziałało drugi raz
        self._tasks: set[asyncio.Task[None]] = set()

    def load(self, data: dict[str, Any]) -> None:
        """Wczytaj zapisane reguły i dziennik."""
        self.settings = reguly.clean_bot(data.get("settings") or {}, data.get("settings") or {})
        self.log = data.get("log") or []
        self._used = data.get("used") or []
        for row in self.log:
            if not row.get("m") and not row.get("x"):
                row["x"] = "restart"  # czekało na wysłanie, gdy Home Assistant się zatrzymał

    def data(self) -> dict[str, Any]:
        """Do zapisania."""
        return {"settings": self.settings, "log": self.log, "used": self._used}

    def public(self) -> dict[str, Any]:
        """Dla panelu, bez kodów."""
        rules = [{**rule, "code": reguly.SAME_CODE if rule["code"] else ""} for rule in self.settings["rules"]]
        return {"settings": {**self.settings, "rules": rules}, "log": self.log[-100:]}

    @callback
    def async_close(self) -> None:
        """Nie wysyłaj już tego, co czekało na swoją kolej."""
        for task in list(self._tasks):
            task.cancel()

    # ---- ustawienia ----

    def _class(self, entity_id: str) -> str | None:
        state = self._hass.states.get(entity_id)
        return state.attributes.get("device_class") if state else None

    def set(self, change: dict[str, Any]) -> None:
        """Zapisz ustawienia. Zła reguła nie zostaje przyjęta."""
        new = reguly.clean_bot(self.settings, change)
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

    def preview(self, rule: dict[str, Any]) -> dict[str, Any]:
        """Jak wyglądałaby odpowiedź na przykładową wiadomość."""
        rule = reguly.clean_rule(rule)
        problem = reguly.problem({**rule, "code": rule["code"].replace(reguly.SAME_CODE, "0000")}, self._class)
        names = list(self._chat.relays().values())[:2] or ["Wieża Północ", "Komin"]
        conv = rule["chats"][0] if rule["chats"] else ""
        facts = {"sender": "Wędrowiec", "hops": 3, "snr": 5.5, "route": [names[0], "Las", names[-1]]}
        if rule["action"]:
            facts["result"] = self._word({"turn_off": "off", "turn_on": "on"}.get(rule["action"]["service"], "done"))
        text = self._answer(rule, conv, facts, self._limit(rule, conv))
        return {
            "text": text or "",
            "size": logic.size(text or ""),
            "limit": self._limit(rule, conv),
            "problem": problem or (None if text else "too_long"),
        }

    def _limit(self, rule: dict[str, Any], conv: str) -> int:
        node = max(self._chat.names, key=logic.size, default="")
        return min(rule["limits"]["length"], logic.limit_for(conv or "mc:d:", node))

    # ---- sterowanie ----

    def _word(self, state: str) -> str:
        words = _STATES.get(state)
        return words[0 if self._hass.config.language == "pl" else 1] if words else state

    async def async_try(self, rule: dict[str, Any]) -> str:
        """Wykonaj czynność z reguły od razu, bez radia. Tylko dla administratora."""
        rule = reguly.clean_rule(rule)
        domain = (rule["action"] or {}).get("entity", "").partition(".")[0]
        if not rule["action"] or rule["action"]["service"] not in reguly.ACTIONS.get(domain, ()):
            raise NetworkError("bot_action")
        return self._word(await self._act(rule["action"]))

    async def _act(self, action: dict[str, str]) -> str:
        """Wykonaj i sprawdź, czy urządzenie naprawdę zmieniło stan."""
        entity, service = action["entity"], action["service"]
        state = self._hass.states.get(entity)
        if state is None or state.state == "unavailable":
            return "failed"
        try:
            async with asyncio.timeout(_WAIT):
                await self._hass.services.async_call(
                    entity.partition(".")[0], service, {"entity_id": entity}, blocking=True
                )
        except Exception as err:  # noqa: BLE001 - nadawca ma dostać odpowiedź także wtedy, gdy się nie uda
            _LOGGER.warning("Bot: %s %s: %s", service, entity, err)
            return "failed"
        # Scena, skrypt i przycisk nie mają stanu, który by to potwierdził
        if entity.partition(".")[0] in ("scene", "script", "automation", "button"):
            return "done"
        for _ in range(round(_WAIT * 4)):
            state = self._hass.states.get(entity)
            if state is not None and state.state in _EXPECTED[service]:
                return str(state.state)
            await asyncio.sleep(0.25)
        return "failed"

    # ---- odpowiadanie ----

    @callback
    def async_message(
        self, station: Station, conv: str, msg: dict[str, Any], live: bool, sent: float | None = None
    ) -> None:
        """Nowa cudza wiadomość. live = usłyszana teraz, a nie oddana z zaległości, sent = czas nadania."""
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
            and (how := reguly.matches_code(rule, text, self._chat.names))
        ]
        if not found or sender in self._chat.names or reguly.skipped(self.settings["skip"], sender, text):
            return
        # Prywatnie liczy się klucz nadawcy, bo nazwę może wpisać każdy
        mine = [item for item in found if not direct or not item[0]["people"] or msg.get("k") in item[0]["people"]]
        rule, how = next((item for item in mine if item[1] == "ok"), (mine or found)[0])
        now = time.time()
        hops = msg.get("h")
        reason = None if live else "old"
        if not direct and rule["limits"]["hops"] < reguly.HOPS_ANY and (hops is None or hops > rule["limits"]["hops"]):
            reason = "hops"
        mark = None if direct else [conv, sent, text]
        if not mine:
            reason = "who"
        elif rule["action"] and not reason:
            reason = "control_off" if not self.settings["control"] else None
            reason = reason or reguly.command_problem(rule, self.log, self._used, mark, now)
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
            self._write(row)
            return
        if rule["action"] and mark:
            self._used = [*self._used, mark][-200:]
        # Wpis od razu, żeby druga wiadomość w czasie opóźnienia też widziała limit
        self._write(row)
        facts = {"sender": sender, "hops": hops, "snr": msg.get("d"), "route": msg.get("r")}
        task = self._hass.async_create_background_task(
            self._reply(station if direct else self._from(station, rule, conv), rule, conv, facts, row),
            "mesh_radio_chat bot",
        )
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    def _from(self, heard: Station, rule: dict[str, Any], conv: str) -> Station:
        """Węzeł wybrany w regule, a gdy nie ma na nim tego kanału, ten, który usłyszał."""
        chosen = self._chat.stations.get(rule["node"])
        return chosen if chosen and logic.channel_name(conv) in chosen.node.channels else heard

    def _write(self, row: dict[str, Any]) -> None:
        self.log = reguly.trim_log([*self.log, row])
        self._chat.async_bot_changed()

    async def _reply(
        self, station: Station, rule: dict[str, Any], conv: str, facts: dict[str, Any], row: dict[str, Any]
    ) -> None:
        if rule["action"]:
            result = await self._act(rule["action"])
            row["a"] = result
            facts["result"] = self._word(result)
            self._chat.async_bot_changed()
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
                await self._chat.async_transmit(station, conv, text, {"n": "Bot", "b": True})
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
        return f"{self._word(value)} {unit}".strip()
