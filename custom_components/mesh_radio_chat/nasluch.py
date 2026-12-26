"""Trasa wiadomości z pakietów, które słyszy węzeł.

Integracja MeshCore podaje ją tylko na kanałach, i to nie zawsze, bo krótko czeka na pakiet.
Prywatna jest zaszyfrowana, ale jej pakiet ma jawny pierwszy bajt klucza nadawcy i odbiorcy
oraz listę przekaźników, więc da się go dopasować do wiadomości.
"""

from __future__ import annotations

from collections import deque
from typing import Any

from .logic import hops_of

_TEXT = 2  # rodzaj pakietu: wiadomość prywatna
_FRESH = 60  # sekund między pakietem a wiadomością
_SNR = 0.3  # dB, tyle może się różnić zaokrąglenie


class Overheard:
    """Ostatnie pakiety z wiadomościami, usłyszane przez jeden węzeł."""

    def __init__(self) -> None:
        """Zacznij od pustej listy."""
        self._packets: deque[dict[str, Any]] = deque(maxlen=60)
        self._channel: deque[dict[str, Any]] = deque(maxlen=150)
        self._sent: deque[tuple[Any, str, float]] = deque(maxlen=300)  # tyle, ile mieści kolejka węzła

    def add(self, event: dict[str, Any], now: float) -> None:
        """Zapamiętaj pakiet z wiadomością."""
        packet, kind = event.get("payload"), str(event.get("event_type"))
        if not isinstance(packet, dict):
            return
        if kind.endswith(("CHANNEL_MSG_RECV", "CONTACT_MSG_RECV")) and _number(packet.get("sender_timestamp")):
            place = packet.get("channel_idx") if "CHANNEL" in kind else packet.get("pubkey_prefix")
            self._sent.append((place, str(packet.get("text") or ""), packet["sender_timestamp"]))
        if not kind.endswith("RX_LOG_DATA"):
            return
        if place := channel_of(event):
            self._channel.append(
                {
                    "at": now,
                    "place": place[0],
                    "text": place[1],
                    "path": tuple(hop.lower() for hop in hops_of(packet["decrypted"])),
                    "snr": packet.get("snr"),
                }
            )
            return
        body = str(packet.get("pkt_payload") or "").lower()
        if packet.get("payload_type") != _TEXT or len(body) < 4:
            return
        step = 2 * int(packet.get("path_hash_size") or 1)
        path = str(packet.get("path") or "").lower()
        self._packets.append(
            {
                "at": now,
                "to": body[:2],
                "from": body[2:4],
                "flood": "FLOOD" in str(packet.get("route_typename")),
                "path": tuple(path[i : i + step] for i in range(0, len(path), step)),
                "snr": packet.get("snr"),
            }
        )

    def sent(self, place: Any, text: str) -> float | None:
        """Kiedy nadano wiadomość, według zegara nadawcy. Na kanale tekst zaczyna się od jego nazwy."""
        return next((at for where, full, at in reversed(self._sent) if where == place and full.endswith(text)), None)

    def on_channel(self, place: Any, text: str, hops: Any, snr: Any, now: float) -> list[str]:
        """Przekaźniki wiadomości z kanału. Bez jednej pewnej trasy pusta lista."""
        fits = [
            packet
            for packet in self._channel
            if hops
            and now - packet["at"] <= _FRESH
            and packet["place"] == place
            and packet["text"].strip() == text.strip()
            and len(packet["path"]) == hops
        ]
        if len({packet["path"] for packet in fits}) > 1:
            fits = [packet for packet in fits if _same_snr(packet["snr"], snr)]
        paths = {packet["path"] for packet in fits}
        return list(paths.pop()) if len(paths) == 1 else []

    def find(self, sender: str, me: str, hops: Any, snr: Any, now: float) -> tuple[list[str], bool]:
        """Przekaźniki od nadawcy i czy doszła wprost. Bez pewności pusta lista i False."""
        fits = [
            packet
            for packet in self._packets
            if now - packet["at"] <= _FRESH
            and packet["from"] == sender[:2].lower()
            and packet["to"] == me[:2].lower()
            and _same_snr(packet["snr"], snr)
        ]
        if hops:
            paths = {packet["path"] for packet in fits if packet["flood"] and len(packet["path"]) == hops}
            return (list(paths.pop()) if len(paths) == 1 else []), False
        # Bez hopów: albo słychać nadawcę, albo pakiet przyszedł ustaloną trasą i nie ma już listy
        return [], bool(fits) and all(packet["flood"] and not packet["path"] for packet in fits)


def channel_of(event: dict[str, Any]) -> tuple[Any, str] | None:
    """Numer kanału i treść z pakietu, który integracja MeshCore odszyfrowała."""
    packet = event.get("payload")
    data = packet.get("decrypted") if isinstance(packet, dict) else None
    if not isinstance(data, dict) or not data.get("decrypted") or not data.get("text"):
        return None
    return data.get("channel_idx"), str(data["text"])


def _same_snr(one: Any, two: Any) -> bool:
    return not (_number(one) and _number(two) and abs(one - two) > _SNR)


def _number(value: Any) -> bool:
    return isinstance(value, int | float)
