"""Czy w wiadomości jest nazwa węzła, przekaźnika albo własne słowo konta. Te same reguły ma wzmianka.js."""

from __future__ import annotations

from collections.abc import Iterable
from functools import lru_cache
import re
import unicodedata

MIN_WORD = 3
MAX_WORDS = 10
_GAP = r"[ \-_./]?"
# Litery cyrylicy, które wyglądają jak łacińskie
_LOOKS = {
    "a": "аА",
    "b": "В",
    "c": "сС",
    "e": "еЕ",
    "h": "Н",
    "i": "іІ",
    "k": "кК",
    "m": "М",
    "o": "оО",
    "p": "рР",
    "s": "ѕЅ",
    "t": "Т",
    "x": "хХ",
    "y": "уУ",
}


def _plain(text: str) -> str:
    """Bez polskich znaków, znak w znak, żeby miejsca się nie przesunęły."""
    if text.isascii():
        return text
    found = []
    for char in text:
        base = "".join(part for part in unicodedata.normalize("NFD", char) if not unicodedata.combining(part))
        found.append({"ł": "l", "Ł": "L"}.get(char, base if len(base) == 1 else char))
    return "".join(found)


def _raised(text: str) -> bool:
    """Czy wszystkie litery poza małym „l” są wielkie, więc „l” może być wielkim I."""
    letters = [char for char in text if char.isalpha() and char != "l"]
    return bool(letters) and all(char.isupper() for char in letters)


def _sign(char: str, raised: bool) -> str:
    low = char.lower()
    if low in "i1" or (char == "l" and raised):
        return f"[iI1l{_LOOKS['i']}]"
    if low in "o0ø":
        return f"[oO0øØ{_LOOKS['o']}]"
    return f"[{re.escape(low)}{re.escape(char.upper())}{_LOOKS.get(low, '')}]"


@lru_cache(maxsize=256)
def _pattern(word: str, similar: bool) -> tuple[re.Pattern[str], int] | None:
    """Wzór słowa i liczba „l” w nim. None, gdy słowo jest za krótkie."""
    word = _plain(word.strip())
    # Podobne znaki tylko w nazwach z cyfrą, w zwykłych słowach dałyby pomyłki
    if similar and any(char in "0123456789" for char in word):
        chars = [char for char in word if char not in " -_./"]
        if len(chars) < MIN_WORD:
            return None
        raised = _raised("".join(chars))
        own = 0 if raised else chars.count("l")
        return re.compile(_GAP.join(_sign(char, raised) for char in chars)), own
    return (re.compile(re.escape(word), re.IGNORECASE), len(word)) if len(word) >= MIN_WORD else None


def _edge(text: str, at: int) -> bool:
    return not 0 <= at < len(text) or not (text[at].isalnum() or text[at] == "_")


def spot(text: str, word: str, similar: bool = True, whole: bool = False) -> tuple[int, int] | None:
    """Gdzie w treści jest słowo. whole = tylko jako osobne słowo."""
    if (found := _pattern(word, similar)) is None:
        return None
    pattern, own = found
    text = _plain(text)
    for match in pattern.finditer(text):
        start, end = match.span()
        if whole and not (_edge(text, start - 1) and _edge(text, end)):
            continue
        if match[0].count("l") > own and not _raised(match[0]):
            continue
        return start, end
    return None


def about(
    text: str, nodes: Iterable[str], relays: Iterable[str] = (), words: Iterable[str] = (), similar: bool = True
) -> tuple[str, str] | None:
    """Czego dotyczy wiadomość: („mention”, węzeł) albo („word”, przekaźnik lub własne słowo)."""
    for name in nodes:
        if spot(text, name, similar, True):
            return "mention", name
    for name in relays:
        if spot(text, name, similar, True):
            return "word", name
    for word in words:
        if spot(text, word, similar):
            return "word", word
    return None


def clean_words(value: object) -> list[str]:
    """Własne słowa konta, bez powtórzeń i za krótkich."""
    found: dict[str, str] = {}
    for item in value if isinstance(value, list) else ():
        if not isinstance(item, str):
            continue
        word = " ".join(item.split())[:30].strip()
        if len(re.sub(r"[ \-_./]", "", word)) >= MIN_WORD:
            found.setdefault(word.lower(), word)
    return list(found.values())[:MAX_WORDS]
