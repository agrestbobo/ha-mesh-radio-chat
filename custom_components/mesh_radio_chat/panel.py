"""Widok „Czat radiowy” i polecenia, z których korzysta przeglądarka."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
import functools
import math
from pathlib import Path
import time
from typing import Any

import voluptuous as vol

from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant, callback

from . import logic
from .chat import Chat
from .const import DOMAIN, PANEL_URL, VERSION
from .podstawa import NetworkError
from .pomiary import async_ham_measures, async_measures, async_mesh_measures
from .powiadomienia import phones
from .sieci import MESHCOM, MESHTASTIC
from .stan import METER, async_usage
from .trasa import HOPS
from .wezel import RELAY_ACTIONS, new_channel
from .zasob import async_serve_card

_FILES = f"/{DOMAIN}_files"
_CONV = vol.All(str, vol.Match(logic.CONV), vol.Length(max=90))
_ID = vol.All(str, vol.Length(max=20))
_NODE = {vol.Optional("node"): vol.All(str, vol.Length(max=12))}
CLOCK = ("clock", "clock_ask", "clock_repair")
_KEY = vol.All(str, vol.Match(r"^[0-9a-f]{12}$"))
_COMMANDS: list[Any] = []  # polecenie dopisuje się samo, więc żadnego nie da się pominąć


async def async_setup_panel(hass: HomeAssistant) -> None:
    """Pliki, karty i polecenia. Raz na uruchomienie Home Assistanta."""
    path = Path(__file__).parent / "frontend"
    await hass.http.async_register_static_paths([StaticPathConfig(_FILES, str(path), False)])
    for script in ("karty", "odswiez"):
        frontend.add_extra_js_url(hass, f"{_FILES}/{script}.js?v={VERSION}")
    await async_serve_card(hass)
    for command in (_version, _subscribe, *_COMMANDS):
        websocket_api.async_register_command(hass, command)


async def async_show_panel(hass: HomeAssistant) -> None:
    """Dodaj widok do menu bocznego."""
    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL,
        webcomponent_name="mesh-radio-chat-panel",
        sidebar_title="Czat radiowy" if hass.config.language == "pl" else "Radio chat",
        sidebar_icon="mdi:radio-tower",
        module_url=f"{_FILES}/panel.js?v={VERSION}",
        embed_iframe=False,
        require_admin=False,
    )


@callback
def async_hide_panel(hass: HomeAssistant) -> None:
    """Usuń widok."""
    frontend.async_remove_panel(hass, PANEL_URL)


type _Handler = Callable[[Chat, websocket_api.ActiveConnection, dict[str, Any]], Awaitable[Any]]


def _command(name: str, schema: dict[Any, Any] | None = None, admin: bool = False) -> Callable[[_Handler], Any]:
    """Polecenie z obsługą błędów. Uprawnienia do rozmów sprawdza Chat."""
    # Te dwa pola należą do Home Assistanta: numer wiadomości i nazwa polecenia
    if {"id", "type"} & {str(key) for key in schema or {}}:
        raise ValueError(f"{name}: id i type są zajęte")

    def decorate(handler: _Handler) -> Any:
        @functools.wraps(handler)
        async def run(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
            chat: Chat | None = hass.data.get(DOMAIN)
            if chat is None:
                connection.send_error(msg["id"], "no_node", "")
                return
            try:
                result = await METER.run(handler(chat, connection, msg))
            except NetworkError as err:
                connection.send_error(msg["id"], err.code, err.detail)
                return
            connection.send_result(msg["id"], result)

        wrapped = websocket_api.async_response(run)
        if admin:
            wrapped = websocket_api.require_admin(wrapped)
        done = websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/{name}", **(schema or {})})(wrapped)
        _COMMANDS.append(done)
        return done

    return decorate


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/version"})
@callback
def _version(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Strona otwarta przed aktualizacją pozna po tym, że trzeba ją odświeżyć."""
    connection.send_result(msg["id"], {"version": VERSION})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/subscribe"})
@callback
def _subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Stan i zmiany na żywo."""
    chat: Chat | None = hass.data.get(DOMAIN)
    if chat is None:
        connection.send_error(msg["id"], "no_node", "")
        return
    connection.send_result(msg["id"])
    connection.subscriptions[msg["id"]] = chat.async_subscribe(
        connection.user, lambda event: connection.send_event(msg["id"], event)
    )


@_command(
    "messages",
    {
        vol.Required("conv"): _CONV,
        vol.Optional("before"): _ID,
        vol.Optional("until"): _ID,
        vol.Optional("since"): vol.Coerce(float),
    },
)
async def _messages(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.async_messages(connection.user, msg["conv"], msg.get("before"), msg.get("until"), msg.get("since"))


@_command(
    "search",
    {
        vol.Required("text"): vol.All(str, vol.Length(max=80)),
        vol.Optional("author", default=False): bool,
        vol.Optional("since", default=0): vol.Coerce(float),
        vol.Optional("until", default=math.inf): vol.Coerce(float),
    },
)
async def _search(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.async_search(connection.user, msg["text"], msg["author"], msg["since"], msg["until"])


@_command("find", {vol.Required("conv"): _CONV, vol.Required("text"): vol.All(str, vol.Length(max=80))})
async def _find(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.async_find(connection.user, msg["conv"], msg["text"])


@_command(
    "send",
    {
        vol.Required("conv"): _CONV,
        vol.Optional("text", default=""): vol.All(str, vol.Length(max=1000)),
        vol.Optional("again"): _ID,
        vol.Optional("reply"): _ID,
        **_NODE,
    },
)
async def _send(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    more = (msg.get("again"), msg.get("node"), msg.get("reply"))
    await chat.async_send(connection.user, msg["conv"], msg["text"], *more)


@_command("read", {vol.Optional("conv"): _CONV, vol.Optional("until"): vol.Coerce(float)})
async def _read(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if "conv" in msg and not chat.allowed(connection.user, msg["conv"]):
        raise NetworkError("not_allowed")
    await chat.async_read(connection.user, msg.get("conv"), msg.get("until"))


@_command("prefs", {vol.Required("prefs"): dict})
async def _prefs(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    await chat.async_set_prefs(connection.user, msg["prefs"])


@_command("radio", {vol.Optional("hours", default=24): vol.In((24, 72, 168)), **_NODE})
async def _radio(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    station = chat.tools(msg.get("node"))
    return station.radio.top(chat.book.name_of, time.time(), msg["hours"])


@_command("measures", {vol.Optional("key"): _KEY, **_NODE}, admin=True)
async def _measures(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Encje z pomiarami węzła albo przekaźnika."""
    station = chat.station(msg.get("node"))
    if station.node.net is MESHTASTIC:
        return async_mesh_measures(chat.hass, station.node.entry_id, int(station.node.key or "0", 16))
    if station.node.net is MESHCOM:
        return async_ham_measures(chat.hass, station.node.entry_id)
    return async_measures(chat.hass, station.node.entry_id, station.tag, msg.get("key", ""))


@_command("accounts", admin=True)
async def _accounts(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await chat.async_accounts()


@_command("people", admin=True)
async def _people(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    for station in chat.stations.values():
        await station.node.async_refresh(True)
    return chat.people()


@_command("phones", admin=True)
async def _phones(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await phones(chat.hass)


@_command("settings", {vol.Required("settings"): dict}, admin=True)
async def _settings(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    await chat.async_set_settings(msg["settings"])


@_command("delete", {vol.Required("ids"): vol.All([_ID], vol.Length(min=1, max=200))}, admin=True)
async def _delete(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    await chat.async_delete(msg["ids"])


@_command("forget", {vol.Required("conv"): _CONV}, admin=True)
async def _forget(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    await chat.async_forget(msg["conv"])


@_command("leftovers", admin=True)
async def _leftovers(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await chat.async_leftovers()


@_command(
    "leftover_drop",
    {vol.Required("kind"): vol.In(("node", "relay")), vol.Required("ident"): vol.All(str, vol.Length(max=12))},
    admin=True,
)
async def _leftover_drop(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    await chat.async_drop_thing(msg["kind"], msg["ident"])
    return await chat.async_leftovers()


@_command(
    "node",
    {
        vol.Required("action"): vol.In(
            ("advert", "reboot", "add_channel", "remove_channel", "add_contact", "share_contact", "skip_firmware")
        ),
        vol.Optional("name"): vol.All(str, vol.Length(max=40)),
        # Bez sprawdzania tutaj: opis błędu z wartością trafiłby do dziennika
        vol.Optional("secret"): object,
        vol.Optional("history", default=False): bool,
        vol.Optional("key"): _KEY,
        **_NODE,
    },
    admin=True,
)
async def _node(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    action, node = msg["action"], chat.station(msg.get("node")).node
    if action == "advert":
        await node.async_advert()
    elif action == "reboot":
        await node.async_reboot()
    elif action == "add_channel" and "name" in msg:
        if msg["name"] in node.channels:
            raise NetworkError("channel_exists")
        await node.async_add_channel(*new_channel(msg["name"], msg.get("secret")))
        await _keep_before(chat, connection, chat.tools(msg.get("node")), "", [], {f"channel:{msg['name']}": [False, True]})
    elif action == "remove_channel" and "name" in msg:
        await chat.async_remove_channel(chat.station(msg.get("node")), msg["name"], msg["history"])
        await _keep_before(chat, connection, chat.tools(msg.get("node")), "", [], {f"channel:{msg['name']}": [True, False]})
    elif action == "skip_firmware":
        await chat.async_skip_firmware(chat.station(msg.get("node")), "")
    elif action == "add_contact" and "key" in msg:
        await node.async_add_contact(msg["key"])
    elif action == "share_contact" and "key" in msg:
        await chat.tools(msg.get("node")).manager.async_share(msg["key"])
        return
    else:
        raise NetworkError("failed")
    chat.async_reset()


@_command("node_info", _NODE, admin=True)
async def _node_info(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    station = chat.station(msg.get("node"))
    return {**await station.manager.async_info(), "firmware": station.node.firmware()}


@_command(
    "queue",
    {vol.Exclusive("cancel", "do"): _ID, vol.Exclusive("add", "do"): vol.All(str, vol.Length(max=90))},
    admin=True,
)
async def _queue(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Kolejka nadawania: co czeka, co wyszło i kto się zgłosił. cancel = wycofaj jedną, add = pozwól nadawać."""
    if "cancel" in msg and not chat.withdraw(msg["cancel"]):
        raise NetworkError("too_late")
    if "add" in msg:
        await chat.async_queue_add(msg["add"])
    return chat.queue()


@_command("forward", admin=True)
async def _forward(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Ile przekazano według każdej reguły i dlaczego coś przepadło."""
    return chat.bridge.shown()


_NUMBER = vol.All(str, vol.Match(r"^[0-9a-f]{8}$"))
_CALL = vol.All(str, vol.Match(r"^[a-z0-9]{3,7}(-[0-9]{1,2})?$"))  # znak węzła MeshCom
_FAR = {vol.Optional("far", default=""): vol.Any("", _NUMBER, _CALL), **_NODE}  # węzeł zarządzany przez radio


def _mesh(chat: Chat, msg: dict[str, Any], need: str = "async_save") -> Any:
    """Zarządzanie węzłem w sieci bez narzędzi MeshCore. Czego ta sieć nie ma, tego nie ma też jej zarządca."""
    station = chat.station(msg.get("node"))
    if station.node.net.tools or not hasattr(station.manager, need):
        raise NetworkError("not_here")
    return station.manager


@_command("mt_nodes", _NODE, admin=True)
async def _mt_nodes(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await _mesh(chat, msg).async_nodes()


@_command(
    "mt_node",
    {
        vol.Required("key"): _NUMBER,
        vol.Required("action"): vol.In(("favourite", "plain", "ignore", "listen", "remove", "position", "telemetry")),
        **_NODE,
    },
    admin=True,
)
async def _mt_node(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    manager = _mesh(chat, msg)
    run = manager.async_ask if msg["action"] in ("position", "telemetry") else manager.async_node
    await run(msg["key"], msg["action"])
    return await manager.async_nodes()


# „change” bez sprawdzania tutaj: opis błędu z wartością trafiłby do dziennika, a bywa w niej klucz albo hasło
@_command(
    "mt_channels",
    {
        vol.Optional("index"): vol.All(int, vol.Range(min=0, max=7)),
        vol.Optional("change"): object,
        vol.Optional("history", default=False): bool,
        vol.Optional("read", default=False): bool,
        **_FAR,
    },
    admin=True,
)
async def _mt_channels(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Kanały węzła. Z numerem: zapis miejsca, a bez „change” wyłączenie go."""
    manager, station, far = _mesh(chat, msg, "async_channel"), chat.station(msg.get("node")), msg["far"]
    if msg["read"] and far:
        await manager.async_read_channels(far)
    if (index := msg.get("index")) is not None:
        change = msg.get("change")
        if change is not None and not isinstance(change, dict):
            raise NetworkError("bad_value")
        before = next((row["name"] or row["shown"] for row in await manager.async_channels(far) if row["index"] == index), "")
        old, new = await manager.async_channel(index, change, far)
        after = next((row["name"] or row["shown"] for row in await manager.async_channels(far) if row["index"] == index), "")
        # Ta sama nazwa: zmienił się klucz albo inna opcja, a tego nie pokazujemy
        names = (before, after) if before != after else (None, None)
        await manager.async_note(connection.user.name or "", f"channel:{index}", *names, far)
        if old and new and old != new:
            await chat.async_renamed(station, old, new)
        elif old and not new:
            await chat.async_channel_gone(station, old, msg["history"])
        chat.async_reset()
    return await manager.async_channels(far)


@_command(
    "mt_settings",
    {
        vol.Optional("changes"): object,
        vol.Optional("read"): vol.All([vol.All(str, vol.Length(max=40))], vol.Length(max=30)),
        **_FAR,
    },
    admin=True,
)
async def _mt_settings(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Opis i wartości ustawień. Z „changes” najpierw zapis, a z „read” odczyt tych działów z węzła."""
    manager, far = _mesh(chat, msg), msg["far"]
    if "read" in msg:
        await manager.async_read(msg["read"], far)
    if "changes" not in msg:
        return await manager.async_settings(far)
    if not isinstance(msg["changes"], dict):
        raise NetworkError("bad_value")
    try:
        return await manager.async_save(msg["changes"], far, connection.user.name or "")
    finally:
        chat.async_reset()


@_command("mt_owner", {vol.Required("owner"): dict, **_FAR}, admin=True)
async def _mt_owner(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    manager, owner = _mesh(chat, msg, "async_owner"), msg["owner"]
    flags = (bool(owner.get("licensed")), bool(owner.get("unmessagable")))
    old = await manager.async_owner_name(msg["far"])
    await manager.async_owner(str(owner.get("name") or ""), str(owner.get("short") or ""), *flags, msg["far"])
    new = f"{str(owner.get('name') or '').strip()} ({str(owner.get('short') or '').strip()})"
    await manager.async_note(connection.user.name or "", "owner", old, new, msg["far"])
    chat.async_reset()
    return await manager.async_info()


@_command("mt_position", {vol.Required("place"): vol.Any(None, dict), **_FAR}, admin=True)
async def _mt_position(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    manager, place = _mesh(chat, msg), msg["place"]
    await manager.async_position(place, msg["far"])
    new = [float(place["lat"]), float(place["lon"])] if place else None
    await manager.async_note(connection.user.name or "", "position", None, new, msg["far"])


@_command(
    "mt_text",
    {
        vol.Required("name"): vol.In(("canned", "ringtone")),
        vol.Optional("text"): vol.All(str, vol.Length(max=300)),
        **_FAR,
    },
    admin=True,
)
async def _mt_text(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    manager, name, text, far = _mesh(chat, msg, "async_text"), msg["name"], msg.get("text"), msg["far"]
    if text is None:
        return await manager.async_text(name, None, far)
    old = await manager.async_text(name, None, far)
    new = await manager.async_text(name, text, far)
    await manager.async_note(connection.user.name or "", f"text:{name}", old, new, far)
    return new


@_command(
    "mt_action", {vol.Required("action"): vol.In(("reboot", "shutdown", "forget_nodes", "reset", "sendpos")), **_FAR}, admin=True
)
async def _mt_action(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    await _mesh(chat, msg).async_action(msg["action"], msg["far"])


@_command("mt_trace", {vol.Required("key"): _NUMBER, **_NODE}, admin=True)
async def _mt_trace(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Sprawdź trasę. Nadaje."""
    return await _mesh(chat, msg, "async_trace").async_trace(msg["key"])


@_command(
    "mt_sets",
    {
        vol.Optional("action", default="list"): vol.In(("list", "add", "rename", "remove")),
        vol.Optional("set_id", default=""): vol.All(str, vol.Length(max=20)),
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
        **_FAR,
    },
    admin=True,
)
async def _mt_sets(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await _mesh(chat, msg).async_sets(msg["action"], msg["set_id"], msg["name"], msg["far"])


def _before_name(chat: Chat) -> str:
    return "Przed zmianą" if chat.hass.config.language == "pl" else "Before the change"


async def _keep_before(
    chat: Chat, connection: websocket_api.ActiveConnection, station: Any, key: str, what: list[str], known: Any = None
) -> None:
    """Dziennik zmian, tak samo w każdej sieci: stan sprzed zmiany, kto i co zmienił."""
    antenna = chat.settings["antennas"].get(key or station.tag)
    who = connection.user.name or ""
    await station.manager.sets.async_before(key, who, what, antenna, _before_name(chat), known)


@_command(
    "node_set",
    {vol.Required("name"): vol.All(str, vol.Length(max=20)), vol.Optional("value"): object, **_NODE},
    admin=True,
)
async def _node_set(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    station = chat.tools(msg.get("node"))
    manager = station.manager
    if msg["name"] != "clock":
        await _keep_before(chat, connection, station, "", [msg["name"]])
    await manager.async_set(msg["name"], msg.get("value"))
    try:
        return {**await manager.async_info(), "firmware": chat.tools(msg.get("node")).node.firmware()}
    finally:
        chat.async_reset()  # już z nowymi ustawieniami, bo od nich zależy, czy kopia jest aktualna


@_command(
    "backup",
    {
        vol.Optional("action", default="show"): vol.In(("show", "done", "remind")),
        vol.Optional("value", default=True): bool,
        vol.Optional("key"): _KEY,
        **_NODE,
    },
    admin=True,
)
async def _backup(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Kopia węzła, a z kluczem: klucz prywatny przekaźnika."""
    manager, key = chat.tools(msg.get("node")).manager, msg.get("key")
    if msg["action"] != "show":
        await manager.async_backup(msg["action"], msg["value"], key)
        chat.async_reset()
    return manager.backups.shown() if key is None else chat.relays(chat.tools(msg.get("node")))


@_command(
    "node_radio",
    {
        vol.Required("action"): vol.In(("try", "keep", "back")),
        vol.Optional("value"): vol.All(str, vol.Length(max=40)),
        **_NODE,
    },
    admin=True,
)
async def _node_radio(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Parametry radia węzła. Na próbę albo na stałe."""
    station = chat.tools(msg.get("node"))
    if msg["action"] != "back":
        await _keep_before(chat, connection, station, "", ["radio"])
    await station.manager.async_radio(msg["action"], msg.get("value"))
    chat.async_reset()
    return {**await station.manager.async_info(), "firmware": station.node.firmware()}


@_command(
    "sets",
    {
        vol.Optional("key", default=""): vol.Any("", _KEY),
        vol.Optional("action", default="list"): vol.In(
            ("list", "add", "rename", "remove", "restore", "finish", "drop")
        ),
        vol.Optional("set_id", default=""): vol.All(str, vol.Length(max=20)),
        vol.Optional("name", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("items", default=list): vol.All([vol.All(str, vol.Length(max=60))], vol.Length(max=100)),
        **_NODE,
    },
    admin=True,
)
async def _sets(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Zestawy ustawień węzła, a z kluczem przekaźnika."""
    station, key, action = chat.tools(msg.get("node")), msg["key"], msg["action"]
    sets, place = station.manager.sets, key or station.tag
    if key and key not in station.manager.tracked():
        raise NetworkError("no_relay")
    antenna = chat.settings["antennas"].get(place)
    progress = functools.partial(chat.async_relay_changed, connection.user, station) if key else lambda: None
    who = connection.user.name or ""
    if action == "add":
        await sets.async_add(key, msg["name"], antenna, progress)
    elif action == "rename":
        await sets.async_rename(key, msg["set_id"], msg["name"])
    elif action == "remove":
        await sets.async_remove(key, msg["set_id"])
    elif action == "restore":
        if any(name == "antenna" for name in msg["items"]):
            saved = sets.antenna(key, msg["set_id"])
            await chat.async_set_settings({"antennas": {**chat.settings["antennas"], place: saved}})
        await sets.async_restore(key, msg["set_id"], msg["items"], antenna, progress, _before_name(chat), who)
    elif action == "finish":
        await sets.async_finish(key, progress)
    elif action == "drop":
        await sets.async_drop(key)
    if action in ("restore", "finish"):
        chat.async_reset()
    return await sets.async_listed(key, chat.settings["antennas"].get(place))


@_command("contact_link", {vol.Optional("key"): _KEY, **_NODE}, admin=True)
async def _contact_link(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await chat.tools(msg.get("node")).manager.async_link(msg.get("key"))


@_command("nearby", {vol.Optional("start", default=False): bool, **_NODE}, admin=True)
async def _nearby(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Kto odpowiada wprost naszemu węzłowi. start = zapytaj, nadaje."""
    return await chat.tools(msg.get("node")).manager.async_nearby(msg["start"], chat.book.name_of)


@_command("contacts", _NODE, admin=True)
async def _contacts(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    station = chat.tools(msg.get("node"))
    await station.node.async_refresh(True)
    return station.manager.contacts(station.network.heard(chat.book))


@_command("contacts_remove", {vol.Required("keys"): vol.All([_KEY], vol.Length(min=1, max=20)), **_NODE}, admin=True)
async def _contacts_remove(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    done = await chat.tools(msg.get("node")).manager.async_remove(msg["keys"])
    chat.async_reset()
    return done


@_command(
    "trace",
    {
        vol.Required("key"): _KEY,
        vol.Optional("path"): vol.All([_KEY], vol.Length(max=HOPS)),
        vol.Optional("shown"): vol.All([vol.All(str, vol.Match(r"^([0-9a-f]{2}){1,4}$"))], vol.Length(max=64)),
        **_NODE,
    },
    admin=True,
)
async def _trace(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Sprawdź trasę do przekaźnika. Nadaje."""
    station = chat.tools(msg.get("node"))
    await station.node.async_place()
    return await station.tracer.async_run(
        msg["key"],
        msg.get("path"),
        chat.book,
        station.network,
        msg["key"] in station.manager.tracked(),
        msg.get("shown"),
    )


@_command("trace_way", {vol.Required("key"): _KEY, **_NODE}, admin=True)
async def _trace_way(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Droga, której użyje „Automatycznie”. Bez nadawania."""
    station = chat.tools(msg.get("node"))
    return station.tracer.known(msg["key"], chat.book, station.network, msg["key"] in station.manager.tracked())


@_command("relays", _NODE, admin=True)
async def _relays(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.relays(chat.tools(msg.get("node")))


@_command(
    "relay",
    {
        vol.Required("key"): _KEY,
        vol.Required("action"): vol.In(
            (
                "status",
                "neighbours",
                "read",
                "set",
                "region",
                "login",
                "forget_way",
                "use_way",
                "radio_try",
                "radio_keep",
                "skip_firmware",
                "search",
                "forget_neighbour",
                "access",
                "revoke",
                "sensors",
                "battery",
                "clear_stats",
                "gps_place",
                "ota",
                *CLOCK,
                *RELAY_ACTIONS,
            )
        ),
        vol.Optional("name"): vol.All(str, vol.Length(max=40)),
        vol.Optional("value"): vol.Any(vol.All(str, vol.Length(max=200)), int, float),
        vol.Optional("parent", default=""): vol.All(str, vol.Length(max=40)),
        **_NODE,
    },
    admin=True,
)
async def _relay(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    station = chat.tools(msg.get("node"))
    nodes, key, action = station.manager, msg["key"], msg["action"]
    if action == "status":
        await nodes.async_relay_status(key)
        chat.guard.answered(station, key)
    elif action == "neighbours":
        await nodes.async_relay_neighbours(key)
    elif action == "read":
        progress = functools.partial(chat.async_relay_changed, connection.user, station)
        await nodes.async_relay_read(key, progress, msg.get("name", ""), bool(msg.get("value")))
    elif action == "search":
        await nodes.async_relay_search(key, functools.partial(chat.async_relays_changed, station))
    elif action == "forget_neighbour":
        await nodes.async_relay_forget_neighbour(key, msg.get("name", ""))
    elif action == "access":
        await nodes.async_relay_access(key, chat.own_keys())
    elif action == "revoke":
        await nodes.async_relay_revoke(key, msg.get("name", ""), chat.own_keys())
    elif action == "sensors":
        await nodes.async_relay_sensors(key)
    elif action == "clear_stats":
        await nodes.async_relay_clear(key)
    elif action == "gps_place":
        await nodes.async_relay_gps_place(key)
    elif action == "ota":
        await nodes.async_relay_ota(key)
    elif action in ("set", "battery"):
        what = msg.get("name", "") if action == "set" else "adc.multiplier"
        await _keep_before(chat, connection, station, key, [what])
        if action == "set":
            result = await nodes.async_relay_set(key, msg.get("name", ""), msg.get("value"))
        else:
            result = await nodes.async_relay_battery(key, msg.get("value"))
        return [{**row, "result": result} if row["key"] == key else row for row in chat.relays(station)]
    elif action == "region":
        await _keep_before(chat, connection, station, key, [f"region:{msg.get('name', '')}"])
        await nodes.async_relay_region(key, msg.get("name", ""), str(msg.get("value", "")), msg["parent"])
    elif action == "login":
        await nodes.async_relay_login(key)
    elif action == "forget_way":
        await nodes.async_relay_forget_way(key)
    elif action == "use_way":
        await nodes.async_relay_use_way(key, station.network.came(key)[1])
    elif action in ("radio_try", "radio_keep"):
        await _keep_before(chat, connection, station, key, ["radio"])
        await nodes.async_relay_radio(key, action, msg.get("value"), msg.get("name", ""))
        chat.guard.restarted(key)
    elif action == "skip_firmware":
        await chat.async_skip_firmware(station, key)
        chat.async_reset()
    elif action == "clock_ask":
        await chat.clocks.async_home(time.time(), True)
        await chat.clocks.async_ask(station, key)
    elif action in CLOCK:
        # value = 1: administrator wie, że czasu Home Assistanta nie dało się sprawdzić
        run = chat.clocks.async_set if action == "clock" else chat.clocks.async_repair
        await run(station, key, bool(msg.get("value")))
    else:
        await nodes.async_relay_do(key, action)
        if action == "reboot":
            chat.guard.restarted(key)
            chat.clocks.async_boot(station, key, time.time())
            chat.clocks.async_follow(station, key, wait=True)
    return chat.relays(station)


@_command("relay_through", {vol.Required("key"): _KEY, vol.Required("node"): vol.All(str, vol.Length(max=12))}, admin=True)
async def _relay_through(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Przez który węzeł łączyć się z przekaźnikiem. Nic nie nadaje."""
    station = chat.stations.get(msg["node"])
    if station is None:
        raise NetworkError("no_relay")
    await chat.async_relay_through(station, msg["key"])


@_command("bot", admin=True)
async def _bot(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.bot.public()


@_command("bot_set", {vol.Required("settings"): dict}, admin=True)
async def _bot_set(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    await chat.async_set_bot(msg["settings"])
    return chat.bot.public()


@_command("bot_preview", {vol.Required("rule"): dict}, admin=True)
async def _bot_preview(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.bot.preview(msg["rule"])


@_command("bot_try", {vol.Required("rule"): dict}, admin=True)
async def _bot_try(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return await chat.bot.async_try(msg["rule"])


@_command("relay_who", {vol.Required("code"): vol.All(str, vol.Length(min=1, max=120))})
async def _relay_who(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.async_who(msg["code"])


@_command("route", {vol.Required("conv"): _CONV, vol.Required("message"): _ID})
async def _route(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    found = chat.async_exists(msg["conv"], msg["message"]) if chat.allowed(connection.user, msg["conv"]) else None
    if found is None or found.get("o"):
        raise NetworkError("not_allowed")
    return chat.ranges.route(found)


@_command("traffic", _NODE, admin=True)
async def _traffic(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Zajętość eteru, rankingi i to, co warto sprawdzić."""
    station = chat.tools(msg.get("node"))
    return station.traffic.shown(chat, station, time.time())


@_command("traffic_live", {**_NODE, vol.Optional("after", default=0): vol.All(int, vol.Range(min=0))}, admin=True)
async def _traffic_live(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Ostatnie pakiety."""
    station = chat.tools(msg.get("node"))
    return station.traffic.latest(chat, station, msg["after"])


@_command("traffic_relay", {**_NODE, vol.Required("key"): _KEY}, admin=True)
async def _traffic_relay(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Ruch przez jeden przekaźnik."""
    station = chat.tools(msg.get("node"))
    return station.traffic.relay(chat, station, msg["key"], time.time())


@_command("traffic_replay", {**_NODE, vol.Required("start"): vol.Coerce(float), vol.Optional("key"): _KEY}, admin=True)
async def _traffic_replay(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Trasy z jednej godziny do odtworzenia na mapie."""
    station = chat.tools(msg.get("node"))
    return station.traffic.replay(chat, station, msg["start"], msg.get("key", ""))


@_command("network", _NODE, admin=True)
async def _network(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Mapa przekaźników, które zna węzeł."""
    station = chat.tools(msg.get("node"))
    return station.network.shown(chat, station, time.time())


@_command("watch", admin=True)
async def _watch(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.watch.listed()


@_command(
    "trials",
    {
        vol.Optional("action", default="list"): vol.In(("list", "start", "stop", "remove")),
        vol.Optional("conv", default="mc:c:#test"): _CONV,
        vol.Optional("label", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("count", default=5): vol.All(int, vol.Range(min=3, max=10)),
        vol.Optional("gap", default=60): vol.All(int, vol.Range(min=30, max=120)),
        vol.Optional("trial", default=""): _ID,
        **_NODE,
    },
    admin=True,
)
async def _trials(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Próba zasięgu. Nadaje w radio, więc rusza tylko po kliknięciu administratora."""
    if msg["action"] == "start":
        chat.trials.start(connection.user, msg["conv"], msg["label"], msg["count"], msg["gap"], msg.get("node"))
    elif msg["action"] == "stop":
        chat.trials.stop()
    elif msg["action"] == "remove":
        chat.trials.remove(msg["trial"])
        chat.async_trials_changed()
    return chat.trials.listed()


@_command("records", {**_NODE, vol.Optional("clear", default=False): bool}, admin=True)
async def _records(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Najdłuższe drogi do jednego węzła."""
    station = chat.tools(msg.get("node"))
    if msg["clear"]:
        chat.async_clear_records(station)
    return chat.ranges.listed(station.tag)


@_command("relay_book", {vol.Optional("download", default=False): bool}, admin=True)
async def _relay_book(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    if msg["download"]:
        chat.async_download_relays()
    return chat.book.status() | ({"busy": True} if msg["download"] and chat.settings["relay_map"] else {})


@_command(
    "relay_list",
    {
        vol.Optional("text", default=""): vol.All(str, vol.Length(max=60)),
        vol.Optional("start", default=0): vol.All(int, vol.Range(min=0)),
        vol.Optional("order", default="new"): vol.In(("new", "old", "name", "near")),
    },
    admin=True,
)
async def _relay_list(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.book.rows(msg["text"], msg["start"], msg["order"], chat.station().node.place)


@_command("relay_forget", {vol.Required("what"): vol.Any(vol.In(("all", "heard")), _KEY)}, admin=True)
async def _relay_forget(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    """Jeden wpis po kluczu, zapamiętane („heard”) albo cała baza („all”)."""
    if msg["what"] in ("all", "heard"):
        await chat.book.async_clear(chat.settings, msg["what"] == "heard")
    else:
        chat.book.forget(msg["what"], chat.settings)
    return chat.book.status()


@_command(
    "bot_log",
    {
        vol.Optional("rule", default=""): vol.All(str, vol.Length(max=20)),
        vol.Optional("result", default=""): vol.In(("", "done", "skipped", "error")),
        vol.Optional("count", default=20): vol.All(int, vol.Range(min=1, max=1000)),
    },
    admin=True,
)
async def _bot_log(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.bot.entries(msg["rule"], msg["result"], msg["count"])


@_command("bot_clear", admin=True)
async def _bot_clear(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    await chat.async_clear_bot_log()
    return chat.bot.public()


@_command("usage", admin=True)
async def _usage(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return {**await async_usage(chat.hass), **chat.counts()}


@_command("copies", admin=True)
async def _copies(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    return chat.copies.listed()


@_command("restore", {vol.Required("at"): vol.Coerce(float)}, admin=True)
async def _restore(chat: Chat, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> Any:
    await chat.async_restore(msg["at"])
    return chat.copies.listed()
