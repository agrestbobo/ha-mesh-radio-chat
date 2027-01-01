"""Wspólna podstawa węzłów wszystkich sieci. Nowa sieć to własny moduł z klasą dziedziczącą po RadioNode.

Czat nie wie, jak działa radio. Dostaje od węzła kanały, kontakty i zdarzenia, a oddaje mu gotową treść.

Zdarzenia, które węzeł przekazuje do async_listen (wszystkie jako zwykły słownik):

- message: message_type „channel” albo „direct”, message, sender_name, channel albo pubkey_prefix,
  opcjonalnie hop_count, snr, rssi i sent_at (godzina nadania, sekundy od 1970 roku), a w sieci, która numeruje
  wiadomości: number, reply (numer tej, na którą odpowiada), reaction, internet i stored (oddana z opóźnieniem),
- message_sent: message_type, message, send_id, channel_idx albo contact_public_key i receiver, opcjonalnie number,
- message_send_failed: message_type, channel_idx, reason,
- delivery_update: send_id, a dalej jak w logic.delivery,
- connected, disconnected: bez treści,
- raw_event: surowe pakiety, tylko w sieci z „tools”.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections.abc import Callable
import time
from typing import TYPE_CHECKING, Any

from homeassistant.core import CALLBACK_TYPE, Context, HomeAssistant, callback

from .sieci import Net

if TYPE_CHECKING:
    from .odleglosc import Place


SAME = 600  # sekund. Kilka zmian tej samej osoby w tym czasie ma jeden stan sprzed pierwszej z nich


LOGGED = 10  # tyle wpisów dziennika zmian na jedno urządzenie


def note(row: dict[str, Any], what: list[str], known: dict[str, list[Any]] | None) -> None:
    """Dopisz do wpisu, co zmieniono. known = [przed, po] tego, czego nie ma wśród zapisanych ustawień."""
    row["what"] = list(dict.fromkeys([*row.get("what", []), *what, *(known or {})]))
    row["last"] = time.time()
    for name, (before, after) in (known or {}).items():
        row.setdefault("known", {}).setdefault(name, [before, after])[1] = after


def changes(row: dict[str, Any], later: dict[str, Any]) -> list[dict[str, Any]]:
    """Co zmieniono: wartość przed i po. later = stan następny po tym wpisie. Brak obu = nie pokazujemy, np. hasło."""
    found = []
    for name in row.get("what", []):
        before, after = row.get("known", {}).get(name) or (row["values"].get(name), later.get(name))
        if before is None or before != after:  # odrzuconej zmiany nie ma w dzienniku
            found.append({"name": name, "before": before, "after": after})
    return found


def empty(row: dict[str, Any], later: dict[str, Any]) -> bool:
    """Wpis dziennika, po którym nic się nie zmieniło, bo urządzenie odmówiło."""
    return bool(row.get("auto") and row.get("what") and not changes(row, later))


def joins(
    row: dict[str, Any] | None, who: str, what: list[str], known: dict[str, list[Any]] | None = None
) -> bool:
    """Dopisz zmianę do ostatniego stanu „przed zmianą”, jeśli to ciąg dalszy. Wspólne dla wszystkich sieci."""
    now = time.time()
    if not row or not row.get("what") or row.get("by") != who or now - row.get("last", 0) > SAME:
        return False
    note(row, what, known)
    return True


class NetworkError(Exception):
    """Nie udało się. code trafia do przeglądarki i tam dostaje tłumaczenie."""

    def __init__(self, code: str, detail: str = "") -> None:
        """Zapamiętaj kod i szczegóły."""
        super().__init__(detail or code)
        self.code = code
        self.detail = detail


class RadioNode(ABC):
    """Jeden węzeł dowolnej sieci. Metody bez treści musi mieć każda, pozostałe mają bezpieczną odpowiedź."""

    net: Net
    retries = True  # czat ponawia wiadomości prywatne. False, gdy robi to samo radio

    def __init__(self, hass: HomeAssistant, entry_id: str) -> None:
        """Przygotuj to, czego czat szuka w każdym węźle."""
        self._hass = hass
        self.entry_id = entry_id
        self.channels: dict[str, int] = {}
        self.contacts: dict[str, dict[str, Any]] = {}
        self.relays: dict[str, str] = {}  # przekaźniki: pełny klucz i nazwa
        self.seen: dict[str, float] = {}  # kiedy ostatnio słyszane
        self.own: dict[str, Any] = {}  # nazwa, moc i radio, dla przypomnienia o kopii
        self.spreading: int | None = None  # SF, od niego zależy najsłabszy możliwy odbiór
        self.closed: set[str] = set()  # kanały z własnym kluczem, gdy sieć go pokazuje
        self.silent = False  # nie odpowiada, choć integracja sieci widzi go jako połączony
        self._unsubs: list[CALLBACK_TYPE] = []

    # ---- musi mieć każda sieć ----

    @property
    @abstractmethod
    def key(self) -> str:
        """Klucz albo numer węzła."""

    @property
    @abstractmethod
    def node_name(self) -> str:
        """Nazwa węzła w sieci."""

    @property
    @abstractmethod
    def online(self) -> bool:
        """Czy węzeł odpowiada."""

    @abstractmethod
    def async_listen(self, handlers: dict[str, Callable[[dict[str, Any]], None]]) -> None:
        """Podłącz obsługę zdarzeń tego węzła."""

    @abstractmethod
    async def async_refresh(self, force: bool = False) -> bool:
        """Wczytaj kanały i kontakty. Zwraca True, gdy zmieniły się kanały."""

    @abstractmethod
    async def async_send_channel(
        self, name: str, text: str, region: str | None, context: Context, reply: int | None = None
    ) -> None:
        """Nadaj na kanał. reply = numer wiadomości, na którą to odpowiedź."""

    @abstractmethod
    async def async_send_direct(
        self, key: str, text: str, stamp: int, attempt: int = 0, reply: int | None = None
    ) -> dict[str, Any]:
        """Jedna próba wysłania wiadomości prywatnej. Bez „retries” oddaje send_id i number, a resztę powie zdarzenie."""

    # ---- wspólne ----

    def manager(self) -> Plain:
        """Zarządzanie węzłem w sieci bez narzędzi MeshCore."""
        return Plain(self)

    @property
    def tag(self) -> str:
        """Krótki, stały znacznik węzła w historii."""
        return self.key[:6] or self.entry_id[-6:].lower()

    @callback
    def async_close(self) -> None:
        """Odłącz zdarzenia."""
        while self._unsubs:
            self._unsubs.pop()()

    def contact(self, key: str) -> dict[str, Any] | None:
        """Kontakt po początku klucza."""
        key = key.lower()
        return next((item for full, item in self.contacts.items() if key and full.startswith(key)), None)

    def people(self) -> list[dict[str, Any]]:
        """Osoby, do których można napisać, i te do dodania."""
        return []

    # ---- nie każda sieć to potrafi ----

    @property
    def place(self) -> Place | None:
        """Własne położenie."""
        return None

    async def async_place(self) -> Place | None:
        """Odczytaj położenie, które węzeł sam rozgłasza."""
        return self.place

    @property
    def quiet_for(self) -> float:
        """Ile sekund minęło od ostatniego znaku życia. Zero, gdy sieć sama pilnuje połączenia."""
        return 0

    @callback
    def async_entities(self) -> dict[str, str]:
        """Encje węzła potrzebne na karcie."""
        return {}

    @callback
    def firmware(self, key: str = "") -> dict[str, Any] | None:
        """Wersja działająca i najnowsza."""
        return None

    @callback
    def heard(self) -> None:
        """Węzeł przysłał cokolwiek, więc działa."""

    async def async_probe(self) -> None:
        """Sprawdź, czy milczący węzeł działa."""

    async def async_ready(self) -> None:
        """Przed wysłaniem."""

    async def async_forget_route(self, key: str) -> None:
        """Skasuj zapisaną trasę do osoby."""

    async def async_advert(self) -> None:
        """Ogłoś węzeł w sieci."""
        raise NetworkError("not_here")

    async def async_reboot(self) -> None:
        """Uruchom węzeł ponownie."""
        raise NetworkError("not_here")

    async def async_add_channel(self, name: str, secret: bytes | None = None) -> None:
        """Dodaj kanał."""
        raise NetworkError("not_here")

    async def async_remove_channel(self, name: str) -> None:
        """Usuń kanał z węzła."""
        raise NetworkError("not_here")

    async def async_add_contact(self, key: str) -> None:
        """Dodaj usłyszaną osobę do węzła."""
        raise NetworkError("not_here")


class Plain:
    """Zarządzanie węzłem w sieci bez narzędzi MeshCore: bez przekaźników, kopii i zestawów."""

    def __init__(self, node: RadioNode) -> None:
        """Zapamiętaj węzeł."""
        self._node = node

    async def async_start(self) -> None:
        """Nie ma czego wczytać."""

    async def async_stop(self) -> None:
        """Nie ma czego zapisać."""

    def tracked(self) -> dict[str, str]:
        """Bez przekaźników."""
        return {}

    def relays(self) -> list[dict[str, Any]]:
        """Bez przekaźników."""
        return []

    def on_direct(self, key: str, text: str) -> bool:
        """Każda wiadomość prywatna jest do czatu."""
        return False

    def on_packet(self, event: dict[str, Any]) -> None:
        """Surowe pakiety pomijamy."""

    def backup_due(self, mine: Callable[[str], bool] | None = None) -> dict[str, bool]:
        """Bez przypominania o kopii."""
        return {"node": False, "relays": False}

    async def async_trials(self, now: float) -> bool:
        """Bez prób parametrów radia."""
        return False

    async def async_info(self) -> dict[str, Any]:
        """To, co wiadomo o każdym węźle."""
        return {"name": self._node.node_name, "key": self._node.key[:12], "read": time.time()}
