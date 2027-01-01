"""Ustawienia przekaźnika i węzła: nazwy z firmware, dozwolone wartości, pytania i odpowiedzi.

Celowo nie ma: haseł, kluczy, kasowania pamięci i wyłączania zasilania.
"""

from __future__ import annotations

import re
from typing import Any

from .podstawa import NetworkError

NAME_MAX = 31  # bajtów, tyle mieści się w advercie bez pozycji
_OWNER_MAX = 100  # bajtów, dłuższy opis razem z poleceniem nie zmieściłby się w pakiecie
_SWITCH = ("choice", ("on", "off"))

# Nazwa ustawienia: (rodzaj, od, do, dodatkowa dozwolona wartość) albo ("wybór", lista)
RELAY_SETTINGS: dict[str, tuple[Any, ...]] = {
    "name": ("text",),
    "tx": ("int", 1, 22, None),
    "repeat": _SWITCH,
    "advert.interval": ("int", 60, 240, 0),
    "flood.advert.interval": ("int", 3, 168, 0),
    "flood.max": ("int", 0, 64, None),
    "flood.max.unscoped": ("int", 0, 64, None),
    "path.hash.mode": ("int", 0, 2, None),
    "loop.detect": ("choice", ("off", "minimal", "moderate", "strict")),
    "lat": ("float", -90, 90, None),
    "lon": ("float", -180, 180, None),
    "dutycycle": ("int", 1, 100, None),
    "radio.rxgain": _SWITCH,
    "radio.fem.rxgain": _SWITCH,
    "radio.fem.txgain": _SWITCH,
    "cad": _SWITCH,
    "int.thresh": ("int", 0, 60, None),
    "agc.reset.interval": ("int", 0, 1020, None),
    "flood.max.advert": ("int", 0, 64, None),
    "txdelay": ("float", 0, 2, None),
    "direct.txdelay": ("float", 0, 2, None),
    "rxdelay": ("float", 0, 20, None),
    "multi.acks": ("int", 0, 1, None),
    "owner.info": ("owner",),
    "powersaving": _SWITCH,
    "region.home": ("region",),
    "region.default": ("region",),
    "advert.loc": ("choice", ("prefs", "share", "none")),
    "gps": _SWITCH,
    "adc.multiplier": ("float", 0, 10, None),
}
# Zależą od egzemplarza płytki, więc nie trafiają do zestawów
OWN = ("gps", "adc.multiplier")
# Tylko do odczytu, z wzorem odpowiedzi
_FACTS = {
    "board": r"(?!OK\b|on\b|off\b)[^>\s].{1,60}",
    "bootloader.ver": r".{1,40}",
    "pwrmgt.source": r"external|battery",
    "pwrmgt.bootreason": r"Reset: .+; Shutdown: .+",
    "pwrmgt.bootmv": r"\d+ mV",
}
# Działy na stronie. Każdy czyta tylko swoje
RELAY_PARTS = {
    "basic": ("name", "tx", "lat", "lon", "advert.loc"),
    "forward": (
        "repeat",
        "flood.max",
        "flood.max.unscoped",
        "path.hash.mode",
        "loop.detect",
        "flood.advert.interval",
        "advert.interval",
    ),
    "advanced": (
        "dutycycle",
        "radio",
        "radio.rxgain",
        "radio.fem.rxgain",
        "radio.fem.txgain",
        "cad",
        "int.thresh",
        "agc.reset.interval",
        "flood.max.advert",
        "txdelay",
        "direct.txdelay",
        "rxdelay",
        "multi.acks",
        "owner.info",
        "powersaving",
        "region.home",
        "region.default",
    ),
    "device": (*_FACTS, "adc.multiplier", "gps"),
}
# Tych nie pyta się przez „get”
_QUESTIONS = {"powersaving": "powersaving", "region.home": "region home", "region.default": "region default", "board": "board", "gps": "gps"}
REGION = re.compile(r"^(\*|[a-z0-9][a-z0-9-]{0,29})$")
# Pasma w kHz, które znają układy LoRa
BANDS = (7.8, 10.4, 15.6, 20.8, 31.25, 41.7, 62.5, 125.0, 250.0, 500.0)


def clean_name(value: Any) -> str:
    """Nazwa węzła: jedna linia i najwyżej 31 bajtów."""
    name = " ".join(str(value or "").split())
    # Tych znaków firmware nie przyjmuje w nazwie
    if not name or len(name.encode()) > NAME_MAX or re.search(r"[\[\]\\:,?*\x00-\x1f\x7f]", name):
        raise NetworkError("bad_value")
    return name


def clean_owner(value: Any) -> str:
    """Opis właściciela. Nowa linia to w firmware kreska."""
    text = "|".join(" ".join(line.split()) for line in str(value or "").strip().replace("|", "\n").splitlines())
    if len(text.encode()) > _OWNER_MAX or re.search(r"[\x00-\x1f\x7f]", text):
        raise NetworkError("bad_value")
    return text


def clean_radio(value: Any) -> list[float | int]:
    """Parametry radia: częstotliwość w MHz, pasmo w kHz, SF i CR."""
    try:
        freq, width, spreading, coding = value.split(",") if isinstance(value, str) else value
        radio = [round(float(freq), 3), round(float(width), 3), int(spreading), int(coding)]
    except (TypeError, ValueError) as err:
        raise NetworkError("bad_value") from err
    if not (150 <= radio[0] <= 2500 and radio[1] in BANDS and 5 <= radio[2] <= 12 and 5 <= radio[3] <= 8):
        raise NetworkError("bad_value")
    return radio


def radio_text(radio: list[float | int]) -> str:
    """Zapis dla przekaźnika."""
    return f"{radio[0]:.3f},{radio[1]:g},{radio[2]},{radio[3]}"


def clean_setting(name: str, value: Any) -> str:
    """Sprawdź wartość, zanim pójdzie w radio."""
    rule = RELAY_SETTINGS.get(name)
    if rule is None:
        raise NetworkError("bad_value")
    if rule[0] == "text":
        return clean_name(value)
    if rule[0] == "owner":
        return clean_owner(value)
    if rule[0] == "region":
        if not isinstance(value, str) or not (REGION.match(value) or (name == "region.default" and value == "<null>")):
            raise NetworkError("bad_value")
        return value
    if rule[0] == "choice":
        if value not in rule[1]:
            raise NetworkError("bad_value")
        return str(value)
    try:
        number = float(value)
    except (TypeError, ValueError) as err:
        raise NetworkError("bad_value") from err
    kind, low, high, extra = rule
    if not low <= number <= high and number != extra:
        raise NetworkError("bad_value")
    return str(int(number)) if kind == "int" else f"{number:.6f}"


def question(name: str) -> str:
    """Pytanie o ustawienie."""
    return _QUESTIONS.get(name, f"get {name}")


def order(name: str, value: str) -> str:
    """Polecenie zmiany."""
    return f"{_QUESTIONS.get(name, f'set {name}')} {value}"


def read_answer(text: str) -> str | None:
    """Wartość z odpowiedzi „> 20”. None, gdy firmware nie zna ustawienia."""
    text = text.strip()
    return text[1:].strip() if text.startswith(">") else None


def is_error(text: str) -> bool:
    """Czy przekaźnik odmówił."""
    return bool(re.match(r"^\(?(err|error|unknown|invalid|board not|bridge not|gps (provider|toggle) not|\?\?)", text.strip(), re.IGNORECASE))


def read_setting(name: str, text: str) -> str | None:
    """Wartość ustawienia z odpowiedzi. None, gdy przekaźnik go nie zna albo to nie ta odpowiedź."""
    text = text.strip()
    if name in _FACTS:
        value = text if name == "board" else read_answer(text)
        return value if value and re.fullmatch(_FACTS[name], value) and not is_error(text) else None
    if name == "gps":  # „> on, active, 7 sats…”, a starsze firmware bez „>”
        found = re.match(r"^>?\s*(on|off)\b", text)
        return found[1] if found else None
    if name == "powersaving":
        return text.split(" ")[0] if re.match(r"^(on|off)\b", text) else None
    if name in ("region.home", "region.default"):
        label = "home" if name == "region.home" else "default scope"
        found = re.match(rf"^{label} is (?:now )?#?(\S+)$", text)
        return found[1].lower() if found else None
    value = read_answer(text)
    if name == "dutycycle" and value is not None:
        try:
            return str(round(float(value.rstrip("% "))))
        except ValueError:
            return None
    if name in ("txdelay", "direct.txdelay", "rxdelay") and value is not None:
        try:
            return f"{round(float(value), 3):g}"  # firmware podaje np. 0.300000012
        except ValueError:
            return None
    return value


def fits_setting(name: str, text: str) -> bool:
    """Czy to może być odpowiedź na to pytanie. Przekaźnik nie pisze, o które ustawienie chodzi."""
    if is_error(text):
        return True
    if (value := read_setting(name, text)) is None:
        return False
    try:
        if name == "radio":
            return bool(clean_radio(value))
        return name in ("name", "owner.info", *_FACTS) or bool(clean_setting(name, value))
    except NetworkError:
        return False


def same_value(name: str, one: str, two: str) -> bool:
    """Czy to ta sama wartość. Położenie przekaźnik podaje z inną liczbą miejsc po przecinku."""
    if name == "radio":
        return clean_radio(one) == clean_radio(two)
    if RELAY_SETTINGS[name][0] in ("int", "float"):
        # Ten czas firmware zaokrągla w dół do wielokrotności czterech sekund
        near = 4 if name == "agc.reset.interval" else 0.002 if "delay" in name or name == "adc.multiplier" else 0.0001
        try:
            return abs(float(one) - float(two)) < near
        except ValueError:
            return False
    return one.strip() == two.strip()
