"""Reguły bota: sprawdzanie, dopasowanie i składanie odpowiedzi. Bez Home Assistanta, łatwe do sprawdzenia."""

from __future__ import annotations

from collections.abc import Callable
import hmac
import re
from typing import Any

from . import odleglosc
from .logic import channel_name, is_public, size

RULES_MAX = 50
HOPS_ANY = 21  # tyle na suwaku oznacza „bez limitu”
LOG_KEEP = (50, 100, 200, 500, 1000)
_LIMITS_NEED = 26 * 3600  # tyle wstecz sięgają limity, z zapasem na zmianę czasu
MATCHES = ("whole", "start", "contains")
# Ustawienie: (od, do, domyślnie)
LIMITS = {
    "hops": (0, HOPS_ANY, 10),
    "delay": (5, 60, 15),
    "gap": (0, 600, 60),
    "person": (0, 120, 2),
    "day": (1, 300, 60),
    "length": (60, 160, 130),
    "tries": (3, 10, 5),  # po tylu złych kodach w godzinie reguła milknie
}
DEFAULT_BOT: dict[str, Any] = {
    "on": False,
    "mode": "",
    "skip": ["bot", "bocik"],
    "keep": 200,
    "notify": True,
    "rules": [],
}
# Polskie i angielskie nazwy wstawek znaczą to samo
INSERTS = {
    "nadawca": "sender",
    "godzina": "time",
    "kanal": "channel",
    "hopy": "hops",
    "snr": "snr",
    "trasa": "route",
    "przekazniki": "relays",
    "pierwszy": "first",
    "ostatni": "last",
    "odleglosc": "distance",
    "encja": "state",
    "wynik": "result",
}
_TOKEN = re.compile(r"\{([a-z]+)(?::([a-z_]+\.[a-z0-9_]+)(?::([0-3]))?)?\}")
_EMPTY = "\x00"

# Tryb bota. Pusty = administrator jeszcze nie wybrał, działa jak „reply”
MODES = ("reply", "careful", "full")
# Czynności bez dodatkowych pól. Bardziej złożone można zamknąć w skrypcie
_SWITCH = ("turn_on", "turn_off")
ACTIONS = {
    "light": _SWITCH,
    "switch": _SWITCH,
    "input_boolean": _SWITCH,
    "fan": _SWITCH,
    "humidifier": _SWITCH,
    "siren": _SWITCH,
    "climate": _SWITCH,
    "water_heater": _SWITCH,
    "media_player": (*_SWITCH, "media_play", "media_pause", "media_stop"),
    "vacuum": ("start", "stop", "return_to_base"),
    "lawn_mower": ("start_mowing", "pause", "dock"),
    "scene": ("turn_on",),
    "script": ("turn_on",),
    "automation": ("trigger",),
    "button": ("press",),
    "input_button": ("press",),
    "valve": ("open_valve", "close_valve"),
    "cover": ("open_cover", "close_cover", "stop_cover"),
    "lock": ("lock", "unlock", "open"),
    "alarm_control_panel": ("alarm_arm_home", "alarm_arm_away", "alarm_arm_night", "alarm_disarm"),
}
LOCKED = {"lock", "alarm_control_panel"}  # w trybie ostrożnym niedostępne
GATES = {"cover"}  # w trybie ostrożnym tylko z kodem i na kanale z tajnym kluczem
NOTICE = {"switch", "button", "input_button", "climate", "water_heater", "valve", "siren"}
SAME_CODE = "•"  # panel nie dostaje kodu, tylko ten znak
CLOCK = 300  # o tyle sekund może różnić się zegar nadawcy

# To, czego nikt obcy nie powinien wiedzieć o domu. Tego nie da się wyłączyć
SECRET_DOMAINS = {"person", "device_tracker", "zone", "lock", "alarm_control_panel", "camera", "calendar"}
SECRET_CLASSES = {
    "occupancy", "presence", "motion", "moving", "door", "garage_door", "garage", "window", "opening", "lock",
    "safety", "tamper", "gate", "location",
}  # fmt: skip


def is_secret(entity_id: str, device_class: str | None) -> bool:
    """Czy stan tej encji zdradza, kto jest w domu albo czy dom jest zamknięty."""
    return entity_id.partition(".")[0] in SECRET_DOMAINS or device_class in SECRET_CLASSES


def tokens(text: str) -> list[tuple[str, str | None]]:
    """Wstawki użyte w odpowiedzi: nazwa i ewentualna encja."""
    return [(INSERTS.get(found[1], found[1]), found[2]) for found in _TOKEN.finditer(text)]


def states_in(text: str) -> list[tuple[str, str | None]]:
    """Encje z liczbą miejsc po przecinku."""
    return [(found[2], found[3]) for found in _TOKEN.finditer(text) if found[2]]


def entities(text: str) -> list[str]:
    """Encje użyte w odpowiedzi."""
    return [entity for name, entity in tokens(text) if name == "state" and entity]


def _words(value: Any, count: int = 20) -> list[str]:
    items = value if isinstance(value, list) else []
    clean = [" ".join(str(item).lower().split())[:40] for item in items]
    return list(dict.fromkeys(item for item in clean if item))[:count]


def on_public(conv: str) -> bool:
    """Wspólny kanał całej sieci."""
    return (channel_name(conv) or "").strip().lower() == "public"


def is_everyones(rule: dict[str, Any]) -> bool:
    """Czy odpowiedź może dostać obcy. Prywatnie też może napisać każdy."""
    return (rule["direct"] and not rule["people"]) or any(
        (name := channel_name(conv)) is not None and is_public(name) for conv in rule["chats"]
    )


def clean_action(action: Any) -> dict[str, str] | None:
    """Jedna czynność na jednej encji."""
    if not isinstance(action, dict):
        return None
    return {"entity": str(action.get("entity") or "")[:255], "service": str(action.get("service") or "")[:20]}


PUBLIC_GAP = 300  # sekund. Na Public bot odzywa się rzadziej, bez względu na ustawienie reguły
CHECK_WAIT = (5, 120, 30)  # sekundy: od, do, domyślnie


def clean_check(check: Any) -> dict[str, Any] | None:
    """Encja, której stan potwierdza skutek polecenia."""
    if not isinstance(check, dict):
        return None
    low, high, normal = CHECK_WAIT
    wait = check.get("wait")
    return {
        "entity": str(check.get("entity") or "")[:255],
        "state": str(check.get("state") or "").strip()[:100],
        "skip": check.get("skip") is not False,
        "wait": max(low, min(high, int(wait))) if isinstance(wait, int | float) else normal,
    }


def level(domains: set[str], clear: bool = True) -> str:
    """Jak ryzykowna jest czynność: „risk”, „notice” albo „”."""
    if domains & (LOCKED | GATES):
        return "risk"
    return "notice" if domains & NOTICE or not clear else ""


def action_mark(action: dict[str, str]) -> str:
    """Zgoda na ryzyko dotyczy jednej czynności na jednym urządzeniu."""
    return f"{action['service']} {action['entity']}"


def action_problem(rule: dict[str, Any], mode: str, domains: set[str]) -> str | None:
    """Dlaczego ta reguła nie może sterować. domains = typy wszystkiego, czego dotknie czynność."""
    if rule["action"]["service"] not in ACTIONS.get(rule["action"]["entity"].partition(".")[0], ()):
        return "action"
    if any(is_public(channel_name(conv) or "") for conv in rule["chats"]):
        return "control_public"
    if rule["direct"] and not rule["people"]:
        return "control_who"
    if mode not in ("careful", "full"):
        return "control_mode"
    if mode == "careful":
        if domains & LOCKED:
            return "control_locked"
        if domains & GATES and (not rule["code"] or rule["direct"]):
            return "control_code"
    elif level(domains) == "risk" and rule["ack"] != action_mark(rule["action"]):
        return "control_ack"
    return None


def clean_rule(rule: dict[str, Any]) -> dict[str, Any]:
    """Przyjmij tylko znane pola we właściwych granicach."""
    chats = [str(conv)[:90] for conv in rule.get("chats") or [] if str(conv).startswith("mc:c:")]
    limits = rule.get("limits") if isinstance(rule.get("limits"), dict) else {}
    return {
        "id": re.sub(r"[^a-z0-9]", "", str(rule.get("id") or ""))[:12],
        "name": " ".join(str(rule.get("name") or "").split())[:40],
        "on": rule.get("on") is True,
        "chats": list(dict.fromkeys(chats))[:40],
        # Public czytają wszyscy, także ludzie, którzy o bota nie prosili, więc potrzebna jest osobna zgoda
        "open": rule.get("open") is True and any(on_public(conv) for conv in chats),
        "direct": rule.get("direct") is True,
        "people": [key for key in _words(rule.get("people")) if re.fullmatch(r"[0-9a-f]{12}", key)],
        "node": str(rule.get("node") or "")[:12],
        "action": (action := clean_action(rule.get("action"))),
        "code": code if action and re.fullmatch(rf"\d{{4,8}}|{SAME_CODE}", code := str(rule.get("code") or "")) else "",
        "check": clean_check(rule.get("check")) if action else None,
        "ack": str(rule.get("ack") or "")[:300] if action else "",
        # Polecenie musi być całą wiadomością, żeby nie zadziałało przypadkiem w rozmowie
        "match": rule["match"] if rule.get("match") in MATCHES and not action else "whole",
        "words": _words(rule.get("words")),
        "dist": rule["dist"] if rule.get("dist") in odleglosc.MODES else "auto",
        "answer": str(rule.get("answer") or "").replace("\r", "").strip()[:400],
        "limits": {
            key: max(low, min(high, int(limits[key]))) if isinstance(limits.get(key), int | float) else normal
            for key, (low, high, normal) in LIMITS.items()
        },
    }


def problem(rule: dict[str, Any], device_class: Callable[[str], str | None]) -> str | None:
    """Dlaczego tej reguły nie można zapisać. None = w porządku. Sterowanie sprawdza action_problem."""
    if not rule["words"]:
        return "no_words"
    if not rule["answer"]:
        return "no_answer"
    if not rule["chats"] and not rule["direct"]:
        return "no_chats"
    if not rule["open"] and any(on_public(conv) for conv in rule["chats"]):
        return "public_ack"
    if any(
        name not in INSERTS.values() or (name == "state") != bool(entity) for name, entity in tokens(rule["answer"])
    ):
        return "bad_insert"
    if rule["check"] and not ("." in rule["check"]["entity"] and rule["check"]["state"]):
        return "check"
    if rule["code"] == SAME_CODE:
        return "code_again"
    if is_everyones(rule) and any(is_secret(item, device_class(item)) for item in entities(rule["answer"])):
        return "secret"
    return None


def clean_bot(old: dict[str, Any], change: dict[str, Any]) -> dict[str, Any]:
    """Ustawienia całego bota."""
    new = {**DEFAULT_BOT, **old}
    if isinstance(change.get("on"), bool):
        new["on"] = change["on"]
    if isinstance(change.get("notify"), bool):
        new["notify"] = change["notify"]
    if change.get("mode") in MODES:
        new["mode"] = change["mode"]
    if "skip" in change:
        new["skip"] = _words(change["skip"])
    if change.get("keep") in LOG_KEEP:
        new["keep"] = change["keep"]
    if isinstance(change.get("rules"), list):
        new["rules"] = [clean_rule(rule) for rule in change["rules"][:RULES_MAX] if isinstance(rule, dict)]
    return new


def matches(rule: dict[str, Any], text: str, names: tuple[str, ...] = ()) -> bool:
    """Czy wiadomość uruchamia regułę. „Test!” i „@[węzeł] test” to też „test”."""
    text = text.lower()
    for name in names:
        text = text.replace(f"@[{name.lower()}]", " ")
    text = " ".join(text.split())
    whole = re.sub(r"[\s.!?]+$", "", text)
    for word in rule["words"]:
        if rule["match"] == "whole":
            found = whole == word
        else:
            edge = "^" if rule["match"] == "start" else r"(?<!\w)"
            found = re.search(rf"{edge}{re.escape(word)}(?!\w)", text) is not None
        if found:
            return True
    return False


def matches_code(rule: dict[str, Any], text: str, names: tuple[str, ...] = ()) -> str | None:
    """„ok”, „code” przy złym lub brakującym kodzie, None gdy to nie ta reguła."""
    if not rule["code"]:
        return "ok" if matches(rule, text, names) else None
    rest, _, last = re.sub(r"[\s.!?]+$", "", text).rpartition(" ")
    if last.isdigit() and matches(rule, rest, names):
        return "ok" if hmac.compare_digest(last.encode(), rule["code"].encode()) else "code"
    return "code" if matches(rule, text, names) else None


def wrong_codes(rule: dict[str, Any], log: list[dict[str, Any]], now: float) -> int:
    """Ile złych kodów ta reguła dostała w ostatniej godzinie, od kogokolwiek."""
    # Jedna próba może dotyczyć kilku reguł o tej samej frazie („rs”)
    return sum(
        row.get("x") == "code" and now - row["t"] < 3600 and rule["id"] in row.get("rs", [row.get("r")]) for row in log
    )


def command_problem(
    rule: dict[str, Any], log: list[dict[str, Any]], used: list[list[Any]], mark: list[Any], now: float
) -> str | None:
    """Dodatkowe warunki polecenia. mark = rozmowa, czas nadania i treść."""
    if wrong_codes(rule, log, now) >= rule["limits"]["tries"]:
        return "locked"
    if not isinstance(mark[1], int | float):
        return "old"
    if mark in used:
        return "again"
    return "clock" if abs(now - mark[1]) > CLOCK else None


def repeated(rule: dict[str, Any], log: list[dict[str, Any]], conv: str, now: float) -> bool:
    """Czy to samo polecenie z tej rozmowy wykonało się w ostatnich dwóch minutach."""
    return any(row["r"] == rule["id"] and row["c"] == conv and not row.get("x") and now - row["t"] < 120 for row in log)


def skipped(skip: list[str], sender: str, text: str) -> bool:
    """Innym botom nie odpowiadamy, bo dwa boty rozmawiałyby bez końca."""
    return any(word in sender.lower() for word in skip) or text.lstrip().startswith("🤖")


def allowed_now(
    rule: dict[str, Any], log: list[dict[str, Any]], conv: str, sender: str, now: float, midnight: float
) -> str | None:
    """Limity reguły. Zwraca nazwę limitu, który zatrzymał odpowiedź."""
    limits = rule["limits"]
    pause = max(limits["gap"], PUBLIC_GAP) if on_public(conv) else limits["gap"]
    # Prywatnie od każdego: limit wspólny, bo nowy klucz to nowa rozmowa
    anyone = conv.startswith("mc:d:") and not rule["people"]
    mine = [
        row
        for row in log
        if row["r"] == rule["id"]
        and not row.get("x")
        and (row["c"] == conv or (anyone and row["c"].startswith("mc:d:")))
    ]
    if any(max(0, now - row["t"]) < pause for row in mine):
        return "gap"
    if any(max(0, now - row["t"]) < limits["person"] * 60 for row in mine if row["s"] == sender):
        return "person"
    if sum(row["t"] >= midnight for row in mine) >= limits["day"]:
        return "day"
    return None


def trim_log(log: list[dict[str, Any]], keep: int, now: float) -> list[dict[str, Any]]:
    """Zostaw tyle wpisów, ile wybrano. Starsze, z których liczą się limity, zostają ukryte („z”)."""
    extra = sum(not row.get("z") for row in log) - keep
    left = []
    for row in log:
        if not row.get("z") and extra > 0:
            extra -= 1
            row["z"] = True
        if row.get("z"):
            # Złe kody też się liczą, bo po kilku reguła milknie
            if now - row["t"] > _LIMITS_NEED or row.get("x") not in (None, "code"):
                continue
            row.pop("m", None)
        left.append(row)
    return left


# Bot celowo nie odpowiedział. Każdy inny powód to błąd
SKIPPED = {
    "old", "hops", "gap", "person", "day", "off", "who", "code", "locked", "again", "clock", "control_off", "risk",
    "twin",
}  # fmt: skip


def outcome(row: dict[str, Any]) -> str:
    """Wynik wpisu do filtra dziennika: done, skipped albo error."""
    if row.get("x"):
        return "skipped" if row["x"] in SKIPPED else "error"
    return "error" if row.get("a") in ("failed", "unconfirmed") else "done"


def _plain(name: str) -> str:
    """Nazwa przekaźnika bez ikonek, bo każda zajmuje kilka bajtów."""
    return " ".join(re.sub(r"[^\w /.()-]", "", name).split()) or name


def hop_text(hops: int, polish: bool) -> str:
    """Liczba hopów słownie."""
    if hops == 0:
        return "bezpośrednio" if polish else "direct"
    if not polish:
        return f"{hops} hop{'s' if hops > 1 else ''}"
    if hops == 1:
        return "1 hop"
    few = hops % 10 in (2, 3, 4) and hops % 100 not in (12, 13, 14)
    return f"{hops} {'hopy' if few else 'hopów'}"


def compose(answer: str, facts: dict[str, Any], polish: bool, limit: int) -> str | None:
    """Odpowiedź gotowa do wysłania. Za długa jest skracana, a gdy i to nie pomoże, None."""
    route = [_plain(name) for name in facts.get("route") or []]
    via = "przez" if polish else "via"
    snr = facts.get("snr")
    number = f"{snr:.1f}".replace(".", ",") if polish and snr is not None else f"{snr:.1f}" if snr is not None else ""
    base = {
        "sender": facts.get("sender", ""),
        "time": facts.get("time", ""),
        "channel": facts.get("channel", ""),
        "result": facts.get("result", ""),
        "hops": hop_text(facts["hops"], polish) if isinstance(facts.get("hops"), int) else "",
        "snr": f"SNR {number} dB" if number else "",
        "distance": odleglosc.text(facts.get("distance"), polish),
        "first": route[0] if route else "",
        "last": route[-1] if route else "",
        "relays": " → ".join(route),
        "route": (f"{via} {route[0]} … {route[-1]}" if len(route) > 1 else f"{via} {route[0]}") if route else "",
    }
    states = facts.get("states") or {}
    # Najpierw ginie to, bez czego odpowiedź nadal ma sens
    shorter: list[dict[str, str]] = [{}]
    if len(route) > 1:
        shorter.append({"route": f"{via} {route[-1]}", "relays": f"{route[0]} … {route[-1]}", "first": ""})
    if route:
        shorter.append({"route": "", "relays": "", "first": "", "last": ""})
    if number:
        shorter.append({**shorter[-1], "snr": ""})
    if base["distance"]:
        shorter.append({**shorter[-1], "distance": ""})
    for change in shorter:
        values = base | change

        def fill(found: re.Match[str], values: dict[str, str] = values) -> str:
            name = INSERTS.get(found[1], found[1])
            if name == "state":
                return states.get((found[2], found[3]), "?")
            return values.get(name) or _EMPTY

        text = _TOKEN.sub(fill, answer)
        # Pusta wstawka zabiera ze sobą przecinek albo dwukropek, który ją poprzedzał
        text = re.sub(rf"\s*[,;:·|–-]?[ \t]*{_EMPTY}", "", text)
        text = "\n".join(" ".join(line.split()) for line in text.split("\n")).strip(" ,;")
        if text and size(text) <= limit:
            return text
    return None
