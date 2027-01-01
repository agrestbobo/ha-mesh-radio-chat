"""Zarządzanie węzłem MeshCom: stan, stacje i ustawienia ze strony węzła, a węzłów zdalnych przez radio.

Własny węzeł ma Web API opisane w firmware. Loguje się do niego integracja MeshCom i jej klientem się posługujemy,
bo tylko ona zna hasło. Nigdy nie czytamy nazwy sieci Wi-Fi ani haseł i nie pobieramy /config.json, gdzie są jawne.
Węzły zdalne to te, które dodano w integracji MeshCom. Zna ich hasła i sama podpisuje polecenia.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import json
import logging
import time
from typing import Any
from urllib.parse import quote

from homeassistant.exceptions import HomeAssistantError

from . import cm_opis, odleglosc
from .dziennik import Diary
from .meshcom import Meshcom
from .podstawa import NetworkError

_LOGGER = logging.getLogger(__name__)
# Co da się zmienić w węźle zdalnym: pole i nazwa polecenia
_FAR = {
    "radio.txpower": "txpower",
    "radio.mesh": "mesh",
    "gate.gateway": "gateway",
    "place.gps": "gps",
    "place.track": "track",
    "screen.display": "display",
    "screen.led": "led",
}
_LED = {
    "id": "screen.led",
    "kind": "enum",
    "texts": {"pl": ["Dioda na płytce", ""], "en": ["Board LED", ""]},
    "options": [
        {"id": name, "texts": {"pl": pl, "en": en}}
        for name, pl, en in (("on", "świeci", "on"), ("flash", "mruga", "flashes"), ("off", "wyłączona", "off"))
    ],
}
# Te zmiany mogą zerwać połączenie, więc idą na końcu
_LAST = ("link.wifi", "link.extudp", "link.extudpip", "link.kiss", "link.kissauth", "link.netconsole")


class Com(Diary):
    """Jeden własny węzeł MeshCom."""

    def __init__(self, node: Meshcom) -> None:
        """Zapisy idą po kolei, bo strona węzła obsługuje jednego klienta."""
        super().__init__(node)
        self._node: Meshcom = node
        self._lock = asyncio.Lock()
        self._values: dict[str, Any] = {}
        self._known: list[str] = []  # ustawienia, które ten węzeł ma

    # ---- dostęp do wnętrza integracji ----

    def _runtime(self) -> Any:
        if (runtime := self._node.runtime) is None:
            raise NetworkError("node_down", self._node.node_name)
        return runtime

    async def _fetch(self, paths: list[str]) -> list[tuple[int, str]]:
        """Zapytaj stronę węzła. Integracja loguje się, pyta i wylogowuje."""
        client = getattr(getattr(self._runtime(), "web", None), "client", None)
        run: Callable[[list[str]], Awaitable[list[tuple[int, str]]]] | None = getattr(client, "_fetch", None)
        if run is None:
            raise NetworkError("cm_changed")
        try:
            answers = await run(paths)
        except Exception as err:  # klasy błędów należą do cudzej integracji
            word = type(err).__name__
            code = "cm_login" if "Auth" in word or "Throttled" in word or "Downgrade" in word else "cm_no_page"
            _LOGGER.debug("Strona węzła MeshCom: %s", word)
            raise NetworkError(code) from None  # „from err” wpisałoby do dziennika adres z nową wartością
        if any(status == 401 for status, _ in answers):
            raise NetworkError("cm_login")
        return answers

    # ---- stan ----

    async def async_info(self) -> dict[str, Any]:
        """Kim jest węzeł i co mierzy. Z pamięci integracji, bez nadawania."""
        node, runtime = self._node, self._node.runtime
        inner, web = getattr(runtime, "node", None), getattr(getattr(runtime, "web", None), "data", None)
        page, radio = getattr(web, "info", None), getattr(web, "radio", None)
        firmware = getattr(inner, "web_firmware", None) or getattr(inner, "firmware", None)
        last = getattr(inner, "last_packet", None)
        return {
            "net": node.net.code,
            "name": node.node_name,
            "short": "",
            "key": node.key,
            "model": str(getattr(page, "hardware", None) or ""),
            "version": str(firmware or ""),
            "link": "kiss" if getattr(runtime, "kiss", None) is not None else "udp",
            "web": web is not None,
            "sending": bool(getattr(inner, "sending_enabled", True)),
            "battery": getattr(inner, "battery_level", None),
            "voltage": getattr(inner, "battery_voltage", None),
            "busy": getattr(radio, "rx_percent", None),
            "air": getattr(radio, "tx_percent", None),
            "uptime": getattr(page, "uptime_seconds", None),
            "server": getattr(page, "server", None),
            "frequency": getattr(page, "frequency_mhz", None),
            "expiry": getattr(page, "firmware_expiry", None),
            "days_left": getattr(page, "firmware_days_left", None),
            "heard": int(last.timestamp()) if last else None,
            "nodes": len([key for key in node.contacts if key != node.key]),
            "channels": len(node.channels),
            "place": node.place,
            "read": time.time(),
        }

    async def async_nodes(self) -> list[dict[str, Any]]:
        """Stacje, które słyszał węzeł."""
        rows, me = [], self._node.place
        far = {remote.callsign.lower() for remote in self._remotes().values()}
        for name, info in dict(getattr(getattr(self._runtime(), "node", None), "stations", {})).items():
            key = name.lower()
            if key == self._node.key:
                continue
            place = odleglosc.place(self._node.contacts.get(key))
            hops, heard = getattr(info, "hops", None), getattr(info, "last_heard", None)
            rows.append(
                {
                    "key": key,
                    "name": name,
                    "short": "",
                    "model": str(getattr(info, "hardware", None) or ""),
                    "version": str(getattr(info, "firmware", None) or ""),
                    "heard": int(heard.timestamp()) if heard else None,
                    "hops": hops,
                    "way": list(getattr(info, "path", None) or []),
                    "snr": getattr(info, "snr", None) if hops == 0 else None,
                    "internet": False,
                    "gate": bool(getattr(info, "gateway", None)),
                    "battery": getattr(info, "battery", None),
                    "favourite": key in far,
                    "ignored": False,
                    "mute": False,
                    "place": place,
                    "km": round(odleglosc.km(place, me), 1) if place and me else None,
                }
            )
        return rows

    # ---- węzły zdalne ----

    def _remotes(self) -> dict[str, Any]:
        return dict(getattr(getattr(self._node.runtime, "remote", None), "remotes", None) or {})

    def far(self) -> list[dict[str, str]]:
        """Węzły, którymi integracja MeshCom zarządza przez radio."""
        return [{"key": row.callsign.lower(), "name": row.callsign} for row in self._remotes().values()]

    def _remote(self, far: str) -> tuple[str, Any]:
        found = next(((key, row) for key, row in self._remotes().items() if row.callsign.lower() == far), None)
        if found is None:
            raise NetworkError("cm_no_remote")
        return found

    async def _order(self, far: str, command: str, args: str = "") -> None:
        """Jedno podpisane polecenie przez radio. Integracja pilnuje odstępu i sprawdza podpis odpowiedzi."""
        ident, _ = self._remote(far)
        try:
            await self._runtime().remote.async_command(ident, command, args)
        except HomeAssistantError as err:
            code = {"rm_no_answer": "cm_no_answer", "rm_refused": "cm_refused", "sending_disabled": "cm_off"}
            raise NetworkError(code.get(getattr(err, "translation_key", "") or "", "failed"), str(err)) from err

    def _far_values(self, far: str) -> dict[str, Any]:
        _, row = self._remote(far)
        switches = getattr(row, "switches", None) or {}
        found = {ident: switches.get(name) for ident, name in _FAR.items() if name not in ("txpower", "led")}
        found |= {"radio.txpower": getattr(row, "tx_power", None), "screen.led": getattr(row, "led", None)}
        return {ident: value for ident, value in found.items() if value is not None}

    # ---- ustawienia ----

    async def async_read(self, sections: list[str], far: str = "") -> None:
        """Odczytaj działy ze strony węzła, a ze zdalnego jednym pytaniem przez radio."""
        async with self._lock:
            if far:
                await self._order(far, "status")
                return
            idents = [ident for ident in cm_opis.KINDS if ident.split(".")[0] in sections]
            if not idents:
                raise NetworkError("bad_value")
            await self._load(idents)

    async def _load(self, idents: list[str]) -> None:
        readable = [ident for ident in idents if cm_opis.KINDS[ident][1] != cm_opis.S]
        answers = await self._fetch([f"/getparam/?{ident.split('.')[1]}" for ident in readable])
        known = set(self._known)
        for ident, (status, body) in zip(readable, answers, strict=True):
            text = _answer(ident, body) if status == 200 else None
            value = None if text is None else cm_opis.read(ident, text)
            if value is None:
                known.discard(ident)
                self._values.pop(ident, None)
            else:
                known.add(ident)
                self._values[ident] = value
        # Haseł nie da się odczytać, więc pole jest tam, gdzie jego sąsiad
        for ident, twin in (("link.setssid", "link.wifi"), ("link.setpwd", "link.wifi"), ("aprs.aprsispass", "aprs.aprswx")):
            if twin in known:
                known.add(ident)
                self._values[ident] = ""
        self._known = [ident for ident in cm_opis.KINDS if ident in known]

    async def async_settings(self, far: str = "") -> dict[str, Any]:
        """Opis i wartości. Za pierwszym razem trzeba zapytać węzeł."""
        if not far and not self._known:
            async with self._lock:
                if not self._known:
                    await self._load(list(cm_opis.KINDS))
        return self.settings(far)

    def settings(self, far: str = "") -> dict[str, Any]:
        """Opis i ostatnio odczytane wartości, w tej samej postaci co w Meshtastic."""
        if far:
            _, row = self._remote(far)
            values = self._far_values(far)
            made = [_LED if ident == "screen.led" else cm_opis.field(ident) for ident in _FAR]
            read = getattr(row, "status_read", None)
            when = {ident.split(".")[0]: read.timestamp() for ident in _FAR} if read else {}
            if read:
                made = [item for item in made if item["id"] in values]
            low, high = getattr(row.status, "tx_power_min", None), getattr(row.status, "tx_power_max", None)
            for item in made:
                if item["id"] == "radio.txpower" and low is not None and high is not None:
                    item |= {"min": low, "max": high}
            return {"fields": _by_section(made), "values": values, "read": when}
        fields = [cm_opis.field(ident) for ident in self._known]
        # Hasło: False = nic o nim nie wiadomo, bo węzeł go nie podaje
        values = {ident: False if cm_opis.KINDS[ident][1] == cm_opis.S else self._values[ident] for ident in self._known}
        return {"fields": _by_section(fields), "values": values}

    def kept_values(self, far: str = "") -> dict[str, Any]:
        """Do zestawów i dziennika, bez haseł."""
        if far:
            return self._far_values(far)
        return {ident: self._values[ident] for ident in self._known if cm_opis.KINDS[ident][1] != cm_opis.S}

    async def async_save(self, changes: dict[str, Any], far: str = "", who: str = "") -> dict[str, Any]:
        """Zapisz zmiany. Węzeł odpowiada, co naprawdę przyjął, i to zostaje w formularzu."""
        allowed = _FAR if far else self._known
        if not changes or any(ident not in allowed for ident in changes):
            raise NetworkError("bad_value")
        jobs = []
        for ident, value in changes.items():
            try:
                if ident == "screen.led":
                    if value not in ("on", "off", "flash"):
                        raise ValueError(ident)
                    jobs.append((ident, value))
                else:
                    jobs.append((ident, cm_opis.write(ident, value)))
            except ValueError:
                raise NetworkError("bad_value", ident) from None
        jobs.sort(key=lambda job: job[0] in _LAST)
        refused = []
        async with self._lock:
            self._keep(far, who, list(changes))
            try:
                if far:
                    for ident, text in jobs:
                        await self._order(far, _FAR[ident], text)
                else:
                    refused = await self._put(jobs)
            finally:
                await self._store.async_save({"sets": self._sets})
        if "groups.setgrc" in changes and not far:
            # Integracja przeczytałaby grupy dopiero za kilka minut, a rozmowy mają być od razu
            web = getattr(self._node.runtime, "web", None)
            if refresh := getattr(web, "async_refresh_now", None):
                await refresh()
        await self._node.async_refresh(True)
        if refused:
            raise NetworkError("cm_refused", ", ".join(refused))
        return self.settings(far)

    async def _put(self, jobs: list[tuple[str, str]]) -> list[str]:
        answers = await self._fetch([f"/setparam/?{ident.split('.')[1]}={quote(text, safe='')}" for ident, text in jobs])
        refused = []
        for (ident, _), (status, body) in zip(jobs, answers, strict=True):
            if status != 200:
                refused.append(ident)
            if cm_opis.KINDS[ident][1] != cm_opis.S and (now := _answer(ident, body, any_code=True)) is not None:
                value = cm_opis.read(ident, now)
                self._values[ident] = self._values[ident] if value is None else value
        return refused

    async def async_position(self, place: dict[str, Any] | None, far: str = "") -> None:
        """Wpisz położenie. Węzeł z włączonym GPS zaraz zastąpi je własnym."""
        try:
            lat, lon = float((place or {})["lat"]), float((place or {})["lon"])
        except (KeyError, TypeError, ValueError):
            raise NetworkError("bad_value", "position") from None
        if far or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise NetworkError("bad_value", "position")
        async with self._lock:
            answers = await self._fetch([f"/setparam/?setlat={lat:.6f}", f"/setparam/?setlon={lon:.6f}"])
        if any(status != 200 for status, _ in answers):
            raise NetworkError("cm_refused", "position")

    async def async_action(self, name: str, far: str = "") -> None:
        """Ponowne uruchomienie albo wysłanie pozycji."""
        command = {"reboot": "reboot", "sendpos": "sendpos"}.get(name)
        if command is None:
            raise NetworkError("not_here")
        async with self._lock:
            if far:
                await self._order(far, command)
            elif (await self._fetch([f"/callfunction/?{command}"]))[0][0] != 200:
                raise NetworkError("cm_refused", command)


def _answer(ident: str, body: str, any_code: bool = False) -> str | None:
    """Wartość z odpowiedzi węzła. None, gdy tego ustawienia nie ma."""
    try:
        data = json.loads(body, strict=False)
    except ValueError:
        return None
    if not isinstance(data, dict) or (data.get("returncode") != 0 and not (any_code and data.get("returncode") == 1)):
        return None
    value = data.get(ident.split(".")[1])
    return value if isinstance(value, str) else None


def _by_section(fields: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    found: dict[str, list[dict[str, Any]]] = {}
    for item in fields:
        found.setdefault(item["id"].split(".")[0], []).append(item)
    return found
