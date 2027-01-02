"""Reguły czatu bez zależności od Home Assistanta (łatwe do testowania).

Rozmowa ma identyfikator „mc:c:<nazwa kanału>” albo „mc:d:<początek klucza>”.
Pierwszy człon to sieć z pliku sieci.py, więc kolejne sieci nie mieszają się z MeshCore.
"""

from __future__ import annotations

from collections.abc import Callable
from copy import deepcopy
import re
from typing import Any

from .kolejka import OWN, clean_queue
from .sieci import MESHCOM, MESHCORE, NETS, net_of
from .wzmianka import about, clean_words

TEXT_MAX = MESHCORE.text_max  # bajtów razem z nazwą węzła, którą MeshCore dokleja na kanałach
CONV = re.compile(rf"(?:{'|'.join(NETS)}):[cd]:.", re.DOTALL)
_PERSON = re.compile(r"mc:d:[0-9a-f]{12}|(?:mt|cm):d:[0-9a-z!-]{1,12}")
SMALL_CHANNELS = ("#test", "#bot")
SIGNATURE_MAX = 30
MONTH = 30 * 86400

DEFAULT_SETTINGS: dict[str, Any] = {
    "accounts": {},
    "hidden_accounts": [],
    "regions": {},
    "default_region": "",
    # Od wersji 0.24 każdy węzeł ma swoje. Powyższe obowiązują, dopóki węzeł nie ma własnych
    "node_regions": {},
    "small": list(SMALL_CHANNELS),
    "alarm": "#emergency",
    "alarm_hours": 24,
    "months": 6,
    "limit": 200,
    "limit_small": 100,
    "limit_direct": 1000,
    "offline": 10,
    "antennas": {},
    "relay_map": "",
    "relay_km": 200,
    "relay_every": "week",
    "relay_keep": True,
    "relay_days": 180,
    "tries": 3,
    "merge": True,
    "records": True,
    "records_skip": [],
    "records_notify": False,
    "traffic_notify": False,
    "clock_relays": [],  # przekaźniki, których zegara pilnuje czat
    "time_server": "",
    "watch": {},  # przekaźnik: po ilu godzinach ciszy powiadomić
    "guard": {},  # własny przekaźnik: co ile godzin czat pyta, czy działa
    "forward": [],  # reguły przekazywania między sieciami
    "queue": {"order": list(OWN), "rows": {}, "nodes": {}, "apart": []},  # kolejność nadawania i wiadomości innych integracji
    "mt_far": {},  # węzeł Meshtastic: numery węzłów, którymi zarządza przez radio
    "relay_node": {},  # przekaźnik: przez który węzeł się z nim łączyć, gdy hasło jest przy kilku
    "mains": [],  # węzły i przekaźniki bez baterii: napięcie to zasilanie, a nie stan baterii
    "relay_news": {},  # własny przekaźnik: o czym powiadamiać, gdy inaczej niż RELAY_NEWS
}
RANGES = {
    "alarm_hours": (1, 72),
    "months": (1, 24),
    "limit": (50, 1000),
    "limit_small": (50, 1000),
    "limit_direct": (50, 1000),
    "offline": (1, 60),
    "relay_km": (50, 500),
    "tries": (1, 3),
}

GROUPS = ("mine", "private", "public", "test")  # grupy na liście rozmów. „mine” to własny wybór konta
DEFAULT_PREFS: dict[str, Any] = {
    "size": 16,
    "details": True,
    "collapse": True,
    "distance": True,
    "signal": True,
    "map_tiles": True,
    "filter": "all",
    "badge": "all",
    "modes": {},
    "order": [],
    "colors": {},
    "icons": "",
    "hide": [],
    "enter": False,
    "mine": [],
    "test": ["mc:c:#test", "mc:c:#bot"],
    "groups": list(GROUPS),
    "sort": {},
    "closed": ["test"],
    "via": {},
    "pins": [],
    "words": [],
    "similar": True,
    "backdrop": True,
    "notify": {
        "direct": True,
        "mention": True,
        "alarm": True,
        "offline": True,
        "failed": True,
        "firmware": True,
        "convs": {},
    },
}
COLORS = ("mine", "other", "new", "alarm")
MODES = ("normal", "muted", "hidden")
FILTERS = ("all", "new", "private")
BADGES = ("all", "important", "private", "off")  # co liczyć przy nazwie w menu bocznym


def size(text: str) -> int:
    """Liczba bajtów, bo tak liczy radio: „ą” to 2, a ikonka zwykle 4."""
    return len(text.encode())


def channel_id(name: str, net: str = MESHCORE.code) -> str:
    """Rozmowa na kanale. Po nazwie, bo numer kanału może się zmienić."""
    return f"{net}:c:{name.strip()}"


def direct_id(key: str, net: str = MESHCORE.code) -> str:
    """Rozmowa prywatna z kontaktem."""
    return f"{net}:d:{key[:12].lower()}"


def channel_name(conv: str) -> str | None:
    """Nazwa kanału albo None, gdy to rozmowa prywatna."""
    return conv[5:] if conv[:2] in NETS and conv[2:5] == ":c:" else None


def is_direct(conv: str) -> bool:
    """Czy to rozmowa prywatna."""
    return conv[:2] in NETS and conv[2:5] == ":d:"


def channel_ref(conv: str) -> str | None:
    """Jak ten kanał jest zapisany w ustawieniach.

    MeshCore samą nazwą, tak jak zawsze. Inna sieć całym numerem rozmowy, żeby dostęp do kanału
    w jednej sieci nie otwierał kanału o tej samej nazwie w drugiej.
    """
    name = channel_name(conv)
    return name if name is None or net_of(conv) is MESHCORE else conv


CLOSED: set[str] = set()  # rozmowy na kanałach z własnym kluczem w sieciach, które go pokazują. Uzupełnia czat


def is_open(conv: str) -> bool:
    """Czy na tym kanale może czytać i pisać każdy. W nowej sieci tak, dopóki nie wiadomo, że jest inaczej."""
    name = channel_name(conv)
    return name is not None and (is_public(name) if net_of(conv) is MESHCORE else conv not in CLOSED)


def is_public(name: str) -> bool:
    """Klucz kanału z „#” wynika z nazwy, więc czyta go każdy."""
    return name.startswith("#") or name.strip().lower() == "public"


def allowed(settings: dict[str, Any], user_id: str, admin: bool, conv: str) -> bool:
    """Administrator widzi wszystko, zwykłe konto tylko zaznaczone kanały."""
    if admin:
        return True
    name = channel_ref(conv)
    account = settings["accounts"].get(user_id) or {}
    # Wyłączona sieć ukrywa wszystkie swoje kanały, a zaznaczenia zostają na później
    return name is not None and name in account.get("channels", []) and net_of(conv).code not in account.get("nets_off", [])


def signature(settings: dict[str, Any], user_id: str, name: str, admin: bool) -> str:
    """Podpis przed wiadomością. Wszyscy nadają przez jeden węzeł."""
    account = settings["accounts"].get(user_id) or {}
    if account.get("signature") is not None:
        return account["signature"]
    return "" if admin else f"{name}:"


def compose(sign: str, text: str) -> str:
    """Treść, która wyjdzie w radio."""
    return f"{sign} {text}" if sign else text


def clean(text: str) -> str:
    """Bez znaków sterujących i zbędnych odstępów na końcach."""
    return re.sub(r"[\x00-\x09\x0b-\x1f\x7f]", "", text.replace("\r\n", "\n")).strip()


def limit_for(conv: str, node_name: str) -> int:
    """Ile bajtów zmieści się w wiadomości."""
    net = net_of(conv)
    if channel_name(conv) is None or not net.name_inside:
        return net.text_max
    return net.text_max - size(f"{node_name}: ")


def hops_of(entry: dict[str, Any]) -> list[str]:
    """Lista przekaźników z jednego pakietu."""
    path = str(entry.get("path") or "")
    step = 2 * int(entry.get("path_hash_size") or 1)
    return [path[i : i + step] for i in range(0, len(path), step)]


def route(logs: Any, hops: Any) -> list[str]:
    """Skróty kluczy przekaźników od nadawcy do nas."""
    for entry in logs if isinstance(logs, list) else []:
        if isinstance(entry, dict) and entry.get("path_len") == hops and hops:
            return [hop.lower() for hop in hops_of(entry)]
    return []


def repeated_by(logs: Any, name_of: Callable[[str], str]) -> list[list[Any]]:
    """Kto powtórzył naszą wiadomość: [nazwa, SNR, skrót klucza], każdy raz, z najlepszym SNR."""
    best: dict[str, Any] = {}
    for entry in logs if isinstance(logs, list) else []:
        if not isinstance(entry, dict) or not (path := hops_of(entry)):
            continue
        last, snr = path[-1].lower(), entry.get("snr")
        snr = snr if isinstance(snr, int | float) else None
        if last not in best or (snr is not None and (-99 if best[last] is None else best[last]) < snr):
            best[last] = snr
    return [[name_of(code), snr, code] for code, snr in best.items()]


def named(msg: dict[str, Any], name_of: Callable[[str], str]) -> dict[str, Any]:
    """Wiadomość z obecnymi nazwami przekaźników. Przed 0.5.0 zapisywała się sama nazwa albo sam skrót."""

    def fresh(code: str, saved: str) -> str:
        if not re.fullmatch(r"(?:[0-9a-f]{2}){1,4}", code):
            return saved
        # Usunięty z bazy: zostaje nazwa zapisana przy wiadomości
        return saved if (now := name_of(code)) == code else now

    new = msg
    if names := msg.get("r"):
        codes = msg.get("p") or names
        new = {**msg, "p": codes, "r": [fresh(code, name) for code, name in zip(codes, names, strict=False)]}
    if by := (msg.get("x") or {}).get("by"):
        rows = [[fresh(code := row[2] if len(row) > 2 else row[0], row[0]), row[1], code] for row in by]
        new = {**new, "x": {**msg["x"], "by": rows}}
    return new


def delivery(old: dict[str, Any], data: dict[str, Any], name_of: Callable[[str], str]) -> dict[str, Any]:
    """Nowy stan doręczenia. end = nic więcej już nie przyjdzie."""
    new = dict(old)
    if data.get("unknown"):
        return new | {"end": True, "old": True}
    if data.get("why"):
        new["why"] = str(data["why"])
    if "heard" in data:
        # Sieć, która mówi tylko, czy ktokolwiek powtórzył wiadomość
        return new | {"heard": bool(data["heard"]), "end": True}
    if data.get("message_type") == "direct":
        # Pierwsze „nie” przychodzi od razu po wysłaniu i jeszcze nic nie znaczy
        if data.get("ack_received") or not data.get("progressive"):
            new |= {"ack": bool(data.get("ack_received")), "end": True}
    elif "rx_log_data" in data:
        new["by"] = repeated_by(data["rx_log_data"], name_of)
    if data.get("repeats_observable") is False:
        new["blind"] = True
    # Pierwszy wpis o wysłanej wiadomości ma progressive=False, ale collecting=True: powtórzenia dopiero przyjdą
    if data.get("collecting") is False or (data.get("progressive") is False and not data.get("collecting")):
        new["end"] = True
    return new


def quoted(msg: dict[str, Any]) -> dict[str, Any]:
    """Skrót wiadomości, na którą ktoś odpowiada. Zostaje, nawet gdy ją usunięto."""
    text = " ".join(msg["m"].split())
    mine = {"o": 1} if msg.get("o") else {}
    return {"i": msg["i"], "s": msg["s"], **mine, "m": text if len(text) <= _QUOTE else f"{text[: _QUOTE - 1]}…"}


def reacted(old: list[list[str]], icon: str, name: str, key: str) -> list[list[str]]:
    """Reakcje: [ikonka, nazwa, klucz]. Ta sama osoba z tą samą ikonką liczy się raz."""
    row = [icon.strip()[:8], name, key]
    return old if not row[0] or any(item[0] == row[0] and item[2] == key for item in old) else [*old, row][-50:]


_QUOTE = 90


def same_message(old: dict[str, Any], msg: dict[str, Any], heard: set[str], tag: str) -> bool:
    """Ta sama wiadomość usłyszana drugim węzłem. Powtórzona przez ten sam węzeł jest nową."""
    return tag not in heard and old["m"] == msg["m"] and old["s"] == msg["s"] and abs(msg["t"] - old["t"]) < 120


REPEAT = 1800  # sekund od poprzedniej kopii
_SHORT = 20


def repeated(messages: list[dict[str, Any]], msg: dict[str, Any], now: float) -> dict[str, Any] | None:
    """Wiadomość prywatna, którą nadawca wysłał ponownie, bo nie doszło do niego potwierdzenie."""
    for back, old in enumerate(reversed(messages[-30:])):
        if old.get("o") or old["m"] != msg["m"] or old.get("k") != msg.get("k"):
            continue
        last = old["c"][-1]["t"] if old.get("c") else old["t"]
        # Krótkie „ok” po innych wiadomościach to raczej nowa odpowiedź niż powtórka
        return old if now - last < REPEAT and (not back or len(msg["m"]) >= _SHORT) else None
    return None


CLOCK_OFF = 300  # sekund, od tylu zegar nadawcy jest zły
_LATE_CLOCK = 30  # sekund od odebrania, później ta sama treść może być już inną wiadomością


def clock_off(sent: float | None, got: float, now: float) -> int | None:
    """O ile zegar nadawcy różni się od prawdziwego czasu. None, gdy się zgadza albo nie wiadomo."""
    if sent is None or now - got > _LATE_CLOCK or abs(sent - got) <= CLOCK_OFF:
        return None
    return round(sent - got)


def is_hidden(prefs: dict[str, Any], conv: str, msg: dict[str, Any]) -> bool:
    """Czy konto ukryło tego nadawcę. Tylko na kanałach i tylko cudze wiadomości."""
    names = prefs.get("hide")
    return bool(names) and not msg.get("o") and channel_name(conv) is not None and msg["s"].strip() in names


def unread(messages: list[dict[str, Any]], user_id: str, since: float) -> int:
    """Nieprzeczytane: cudze oraz pisane przez innych domowników."""
    return sum(1 for msg in messages if msg["t"] > since and (not msg.get("o") or msg.get("u") not in (None, user_id)))


def mentioned(
    prefs: dict[str, Any], conv: str, msg: dict[str, Any], nodes: tuple[str, ...], relays: tuple[str, ...] = ()
) -> tuple[str, str] | None:
    """Czy cudza wiadomość na kanale dotyczy tego konta: rodzaj i nazwa, która zadziałała."""
    if msg.get("o") or channel_name(conv) is None:
        return None
    if (msg.get("re") or {}).get("o"):
        return "mention", msg["re"]["s"]  # odpowiedź na naszą wiadomość
    return about(msg["m"], nodes, relays, prefs["words"], prefs["similar"])


def wants(prefs: dict[str, Any], conv: str, alarm: str) -> bool:
    """Przełącznik powiadomień jednej rozmowy."""
    choice, name = prefs["notify"], channel_ref(conv)
    if name == alarm and name:
        return choice["alarm"]
    # Kanał prywatny powiadamia od razu, publiczny dopiero po włączeniu. Nowa osoba tak jak wszystkie prywatne
    return choice["convs"].get(conv, choice["direct"] if name is None else not is_open(conv))


def notify_reason(
    prefs: dict[str, Any],
    conv: str,
    msg: dict[str, Any],
    nodes: tuple[str, ...],
    alarm: str,
    relays: tuple[str, ...] = (),
) -> str | None:
    """Dlaczego powiadomić o wiadomości. None = nie powiadamiać."""
    name, on = channel_ref(conv), wants(prefs, conv, alarm)
    if name is None:
        return "direct" if on and not msg.get("o") else None
    if msg.get("o") and not msg.get("u"):
        return None  # nadane z automatyzacji
    if on and name == alarm:
        return "alarm"
    if prefs["notify"]["mention"] and (found := mentioned(prefs, conv, msg, nodes, relays)):
        return found[0]
    return "channel" if on else None


def trim(conv: str, messages: list[dict[str, Any]], settings: dict[str, Any], now: float) -> list[dict[str, Any]]:
    """Usuń stare i nadmiarowe wiadomości."""
    name = channel_ref(conv)
    if name is None:
        limit = settings["limit_direct"]
    else:
        limit = settings["limit_small" if name in settings["small"] else "limit"]
    oldest = now - settings["months"] * MONTH
    return [msg for msg in messages if msg["t"] >= oldest][-limit:]


def _names(value: Any, count: int = 100) -> list[str]:
    if not isinstance(value, list):
        return []
    return list(dict.fromkeys(str(item)[:80] for item in value))[:count]


WATCH_HOURS = (6, 168)
GUARD_HOURS = (1, 24)
WATCH_USUAL = 26  # przekaźniki ogłaszają się zwykle co 12 godzin, więc to dwa pominięte adverty


def _watch(value: Any, hours: Any = WATCH_USUAL, limits: tuple[int, int] = WATCH_HOURS) -> dict[str, int]:
    """Pilnowane przekaźniki. Do wersji 0.7.0 była to lista ze wspólnym czasem."""
    if not isinstance(value, dict):
        value = dict.fromkeys(_names(value, 20), hours)
    low, high = limits
    return {
        key: max(low, min(high, int(limit)))
        for key, limit in list(value.items())[:20]
        if re.fullmatch(r"[0-9a-f]{12}", str(key)) and isinstance(limit, int | float)
    }


_FORWARD_RULES = 10
_FORWARD_LIMIT = (1, 120, 20)  # na godzinę: najmniej, najwięcej i na początku


def may_forward(source: str, target: str) -> bool:
    """Czy między tymi rozmowami wolno przekazywać w tym kierunku."""
    return (
        channel_name(source) is not None
        and channel_name(target) is not None
        and net_of(source) is not net_of(target)
    )


def needs_owner(target: str) -> bool:
    """Czy tu wolno przekazać tylko to, co napisał właściciel znaku. MeshCom to sieć krótkofalarska."""
    return net_of(target) is MESHCOM


def leaks(source: str, target: str) -> bool:
    """Czy treść z kanału z kluczem trafiłaby tam, gdzie czyta ją każdy."""
    return not is_open(source) and is_open(target)


def clean_forward(value: Any) -> list[dict[str, Any]]:
    """Reguły z panelu. Niepełna zostaje, ale wyłączona."""
    rules: list[dict[str, Any]] = []
    for row in value[:_FORWARD_RULES] if isinstance(value, list) else ():
        if not isinstance(row, dict):
            continue
        source, target = (row.get(name) if _is_conv(row.get(name)) else "" for name in ("from", "to"))
        ready, limit = may_forward(source, target) if source and target else False, row.get("limit")
        both, owner = bool(row.get("both")) and ready, str(row.get("owner") or "")[:64]
        if ready and not owner and (needs_owner(target) or (both and needs_owner(source))):
            ready = False  # najpierw trzeba wskazać, czyj jest znak
        rules.append(
            {
                "id": str(row.get("id") or "")[:12] or f"r{len(rules)}",
                "on": bool(row.get("on")) and ready,
                "from": source,
                "to": target,
                "both": both,
                "owner": owner,  # konto właściciela znaku, tylko do MeshCom
                "limit": max(_FORWARD_LIMIT[0], min(_FORWARD_LIMIT[1], limit)) if type(limit) is int else _FORWARD_LIMIT[2],
                "sure": row.get("sure") is True,  # administrator wie, że kanał docelowy czyta każdy
            }
        )
    return rules


# O czym powiadamia czat przy własnym przekaźniku, którego pilnuje. Bateria: próg w woltach, 0 = wcale
RELAY_NEWS: dict[str, Any] = {"quiet": True, "clock": True, "boot": True, "battery": 3.5, "repeat": False}


def relay_news(settings: dict[str, Any], key: str) -> dict[str, Any]:
    """Wybrane powiadomienia o jednym przekaźniku."""
    return {**RELAY_NEWS, **(settings["relay_news"].get(key) or {})}


def _relay_news(value: dict[str, Any]) -> dict[str, dict[str, Any]]:
    new = {}
    for key, choice in list(value.items())[:20]:
        if not re.fullmatch(r"[0-9a-f]{12}", str(key)) or not isinstance(choice, dict):
            continue
        row: dict[str, Any] = {
            name: choice[name] for name in ("quiet", "clock", "boot", "repeat") if isinstance(choice.get(name), bool)
        }
        volts = choice.get("battery")
        if isinstance(volts, int | float) and not isinstance(volts, bool):
            row["battery"] = 0 if volts <= 0 else round(max(3.0, min(4.0, volts)), 1)
        new[key] = row
    return new


def load_settings(saved: dict[str, Any]) -> dict[str, Any]:
    """Ustawienia z dysku albo z kopii, także ze starszej wersji."""
    new = {**DEFAULT_SETTINGS, **saved}
    new["watch"] = _watch(new["watch"], new.pop("watch_hours", WATCH_USUAL))
    return new


def _is_conv(value: Any) -> bool:
    return isinstance(value, str) and len(value) <= 90 and CONV.match(value) is not None


def clean_settings(old: dict[str, Any], change: dict[str, Any]) -> dict[str, Any]:
    """Przyjmij tylko znane ustawienia we właściwych granicach."""
    new = dict(old)
    for key, (low, high) in RANGES.items():
        if isinstance(change.get(key), int | float):
            new[key] = max(low, min(high, int(change[key])))
    if "hidden_accounts" in change:
        new["hidden_accounts"] = _names(change["hidden_accounts"], 200)
    if "clock_relays" in change:
        new["clock_relays"] = _names(change["clock_relays"])
    if isinstance(change.get("time_server"), str):
        # Nazwa albo adres serwera czasu, nic więcej
        server = change["time_server"].strip()[:100]
        new["time_server"] = server if re.fullmatch(r"[A-Za-z0-9.:-]*", server) else new["time_server"]
    if "small" in change:
        new["small"] = _names(change["small"])
    if change.get("relay_every") in ("day", "week", "month", "manual"):
        new["relay_every"] = change["relay_every"]
    for key in ("relay_keep", "merge", "records", "records_notify", "traffic_notify"):
        if isinstance(change.get(key), bool):
            new[key] = change[key]
    if change.get("relay_days") in (30, 90, 180, 365, 0) and not isinstance(change["relay_days"], bool):
        new["relay_days"] = change["relay_days"]
    if change.get("relay_map") in ("", "near", "country", "neighbours"):
        new["relay_map"] = change["relay_map"]
    if isinstance(change.get("alarm"), str):
        new["alarm"] = change["alarm"][:80]
    if isinstance(change.get("default_region"), str):
        new["default_region"] = clean_region(change["default_region"])
    if isinstance(change.get("regions"), dict):
        new["regions"] = _regions(change["regions"])
    if isinstance(change.get("node_regions"), dict):
        # Tylko podane węzły, pozostałe bez zmian
        new["node_regions"] = {
            **new["node_regions"],
            **{
                str(tag)[:12]: {
                    "default": clean_region(str(item.get("default") or "")),
                    "channels": _regions(item.get("channels")),
                }
                for tag, item in list(change["node_regions"].items())[:20]
                if isinstance(item, dict)
            },
        }
    if isinstance(change.get("accounts"), dict):
        new["accounts"] = {
            str(user): clean_account(account)
            for user, account in list(change["accounts"].items())[:200]
            if isinstance(account, dict)
        }
    if "watch" in change:
        new["watch"] = _watch(change["watch"])
    if isinstance(change.get("guard"), dict):
        new["guard"] = _watch(change["guard"], limits=GUARD_HOURS)
    if isinstance(change.get("relay_news"), dict):
        new["relay_news"] = _relay_news(change["relay_news"])
    if isinstance(change.get("queue"), dict):
        new["queue"] = clean_queue(change["queue"], new["queue"])
    if "forward" in change:
        new["forward"] = clean_forward(change["forward"])
    if isinstance(change.get("mt_far"), dict):
        new["mt_far"] = {
            str(tag)[:12]: [key for key in _names(keys) if re.fullmatch(r"[0-9a-f]{8}", key)][:20]
            for tag, keys in list(change["mt_far"].items())[:20]
        }
    if isinstance(change.get("relay_node"), dict):
        new["relay_node"] = {
            key: str(tag)[:12]
            for key, tag in list(change["relay_node"].items())[:50]
            if re.fullmatch(r"[0-9a-f]{12}", str(key))
        }
    if "mains" in change:
        new["mains"] = [key for key in _names(change["mains"]) if re.fullmatch(r"[0-9a-f]{6,12}", key)]
    if "records_skip" in change:
        new["records_skip"] = _names(change["records_skip"], 300)
    if isinstance(change.get("antennas"), dict):
        new["antennas"] = {
            str(key)[:12]: clean_antenna(item)
            for key, item in list(change["antennas"].items())[:100]
            if isinstance(item, dict)
        }
    return new


_RELAY = re.compile(r"[0-9a-f]{12}")  # przekaźnik, a krótszy zapis to węzeł
_BY_RELAY = ("guard", "relay_news", "relay_node")


def relays_in(settings: dict[str, Any]) -> set[str]:
    """Własne przekaźniki, które mają coś w ustawieniach. Sam nasłuch może dotyczyć cudzego, więc się nie liczy."""
    found = {key for name in _BY_RELAY for key in settings[name]} | set(settings["clock_relays"])
    return found | {key for key in (*settings["mains"], *settings["antennas"]) if _RELAY.fullmatch(key)}


def nodes_in(settings: dict[str, Any]) -> set[str]:
    """Węzły, które mają coś w ustawieniach."""
    found = {*settings["node_regions"], *settings["mt_far"], *settings["relay_node"].values()}
    found |= {tag for tags in settings["queue"].get("nodes", {}).values() for tag in tags}
    found |= {account["node"] for account in settings["accounts"].values() if account.get("node")}
    return found | {key for key in (*settings["mains"], *settings["antennas"]) if not _RELAY.fullmatch(key)}


def without(settings: dict[str, Any], ident: str) -> dict[str, Any]:
    """Ustawienia bez jednego węzła albo przekaźnika."""
    new = deepcopy(settings)
    for name in (*_BY_RELAY, "watch", "antennas", "node_regions", "mt_far"):
        new[name].pop(ident, None)
    for name in ("clock_relays", "mains"):
        new[name] = [key for key in new[name] if key != ident]
    new["relay_node"] = {key: tag for key, tag in new["relay_node"].items() if tag != ident}
    nodes = new["queue"].get("nodes", {})
    new["queue"]["nodes"] = {net: [tag for tag in tags if tag != ident] for net, tags in nodes.items()}
    for account in new["accounts"].values():
        if account.get("node") == ident:
            del account["node"]
    return new


DEVICES = ("plain", "heltec4", "tracker2", "t096", "tower2", "station2", "w12", "other")
ANTENNA = {
    "amp": (0, 40),
    "amp_max": (0, 50),
    "filter": (0, 20),
    "plugs": (0, 20),
    "boost": (0, 30),
    "gain": (-10, 20),
    "metres": (0, 100),
    "loss": (0, 30),
}


def clean_antenna(item: dict[str, Any]) -> dict[str, Any]:
    """Antena i kabel przy węźle albo przekaźniku. Puste pole znaczy: jeszcze nie podano."""
    result: dict[str, Any] = {
        "device": item["device"] if item.get("device") in DEVICES else "",
        "unit": "dbd" if item.get("unit") == "dbd" else "dbi",
        "cable": item["cable"] if item.get("cable") in ("rg174", "rg58", "lmr200", "lmr400", "own") else "",
    }
    for key, (low, high) in ANTENNA.items():
        try:
            number = float(item.get(key))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        if low <= number <= high:
            result[key] = round(number, 2)
    return result


def clean_account(account: dict[str, Any]) -> dict[str, Any]:
    """Uprawnienia i podpis jednego konta. Bez podpisu obowiązuje domyślny."""
    result: dict[str, Any] = {"channels": _names(account.get("channels"))}
    if isinstance(account.get("signature"), str):
        sign = clean(account["signature"]).replace("\n", " ")
        while size(sign) > SIGNATURE_MAX:
            sign = sign[:-1]
        result["signature"] = sign
    if re.fullmatch(r"mobile_app_[a-z0-9_]{1,80}", str(account.get("phone") or "")):
        result["phone"] = account["phone"]
    if re.fullmatch(r"[0-9a-z]{1,12}", str(account.get("node") or "")):
        result["node"] = account["node"]
    if off := [net for net in _names(account.get("nets_off")) if net in NETS]:
        result["nets_off"] = off
    return result


def _regions(found: Any) -> dict[str, str]:
    if not isinstance(found, dict):
        return {}
    return {str(name)[:80]: clean_region(str(region)) for name, region in list(found.items())[:100]}


def clean_region(region: str) -> str:
    """Nazwa regionu bez „#”: małe litery, cyfry i myślniki."""
    return re.sub(r"[^a-z0-9-]", "", region.lower())[:30]


def regions_of(settings: dict[str, Any], tag: str) -> dict[str, Any]:
    """Regiony jednego węzła: domyślny i kanałów."""
    return settings["node_regions"].get(tag) or {
        "default": settings["default_region"],
        "channels": settings["regions"],
    }


def region_for(settings: dict[str, Any], name: str, tag: str) -> str | None:
    """Region kanału w tym węźle, w postaci, której oczekuje MeshCore."""
    mine = regions_of(settings, tag)
    region = mine["channels"].get(name, mine["default"])
    return f"#{region}" if region else None


def full_prefs(saved: dict[str, Any]) -> dict[str, Any]:
    """Zapisany wybór konta uzupełniony o to, czego starsza wersja nie miała."""
    new = {**DEFAULT_PREFS, **saved}
    new["groups"] = [name for name in GROUPS if name not in new["groups"]] + new["groups"]
    return new


def clean_prefs(old: dict[str, Any], change: dict[str, Any]) -> dict[str, Any]:
    """Ustawienia „Mój czat”."""
    new = dict(old)
    if isinstance(change.get("size"), int | float):
        new["size"] = max(12, min(28, int(change["size"])))
    for key in ("details", "collapse", "distance", "map_tiles", "signal", "enter", "similar", "backdrop"):
        if isinstance(change.get(key), bool):
            new[key] = change[key]
    if change.get("filter") in FILTERS:
        new["filter"] = change["filter"]
    if change.get("badge") in BADGES:
        new["badge"] = change["badge"]
    if isinstance(change.get("modes"), dict):
        new["modes"] = {str(conv)[:90]: mode for conv, mode in list(change["modes"].items())[:300] if mode in MODES}
    if "hide" in change:
        new["hide"] = [name.strip() for name in _names(change["hide"], 200) if name.strip()]
    if "pins" in change:
        new["pins"] = [conv for conv in _names(change["pins"], 100) if _PERSON.fullmatch(conv)]
    if "words" in change:
        new["words"] = clean_words(change["words"])
    if "order" in change:
        new["order"] = _names(change["order"], 300)
    if "mine" in change:
        new["mine"] = _names(change["mine"], 300)
    if "test" in change:
        new["test"] = _names(change["test"], 300)
    if isinstance(change.get("groups"), list):
        chosen = [name for name in _names(change["groups"]) if name in GROUPS]
        new["groups"] = chosen + [name for name in GROUPS if name not in chosen]
    if isinstance(change.get("sort"), dict):
        new["sort"] = {name: "own" for name, how in change["sort"].items() if name in GROUPS and how == "own"}
    if "closed" in change:
        new["closed"] = [name for name in _names(change["closed"]) if name in GROUPS]
    if isinstance(change.get("via"), dict):
        new["via"] = {str(conv)[:90]: str(tag)[:12] for conv, tag in list(change["via"].items())[:300]}
    if isinstance(change.get("colors"), dict):
        new["colors"] = {
            key: value.lower()
            for key, value in change["colors"].items()
            if key in COLORS and isinstance(value, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", value)
        }
    if isinstance(change.get("notify"), dict):
        given = change["notify"]
        notify = dict(DEFAULT_PREFS["notify"])
        notify |= {
            key: given[key]
            for key in ("direct", "mention", "alarm", "offline", "failed", "firmware")
            if isinstance(given.get(key), bool)
        }
        if isinstance(given.get("convs"), dict):
            chosen = list(given["convs"].items())[:300]
            notify["convs"] = {str(conv)[:90]: on for conv, on in chosen if isinstance(on, bool)}
        new["notify"] = notify
    if isinstance(change.get("icons"), str):
        new["icons"] = " ".join(change["icons"].split())[:300]
    return new


def old_message(item: dict[str, Any], sent: float) -> tuple[str, dict[str, Any]] | None:
    """Wiadomość z wcześniejszego czatu opartego na czujniku szablonowym."""
    text = str(item.get("m") or "")
    if item.get("k") == "direct":
        if not item.get("p"):
            return None
        conv = direct_id(str(item["p"]))
    elif item.get("n"):
        conv = channel_id(str(item["n"]))
    else:
        return None
    msg: dict[str, Any] = {"t": sent, "m": text, "s": str(item.get("s") or "")}
    if item.get("o"):
        msg |= {"o": True, "x": {"end": True, "old": True}}
        if item.get("r"):
            msg["to"] = str(item["r"])
    else:
        if item.get("p"):
            msg["k"] = str(item["p"])
        if isinstance(item.get("h"), int):
            msg["h"] = item["h"]
        if isinstance(item.get("d"), int | float):
            msg["d"] = item["d"]
        if item.get("c"):
            msg["r"] = str(item["c"]).split(" → ")
    return conv, msg
