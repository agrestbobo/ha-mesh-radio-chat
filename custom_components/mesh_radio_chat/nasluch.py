"""Trasa wiadomości prywatnej. Integracja MeshCore podaje ją tylko na kanałach.

Treść jest zaszyfrowana, ale pakiet z nasłuchu ma jawny pierwszy bajt klucza nadawcy i odbiorcy
oraz listę przekaźników, więc da się go dopasować do wiadomości.
"""

from __future__ import annotations

from collections import deque
from typing import Any

_TEXT = 2  # rodzaj pakietu: wiadomość prywatna
_FRESH = 60  # sekund między pakietem a wiadomością
_SNR = 0.3  # dB, tyle może się różnić zaokrąglenie


class Overheard:
    """Ostatnie pakiety z wiadomościami prywatnymi, usłyszane przez jeden węzeł."""

    def __init__(self) -> None:
        """Zacznij od pustej listy."""
        self._packets: deque[dict[str, Any]] = deque(maxlen=60)
        self._sent: deque[tuple[Any, str, float]] = deque(maxlen=300)  # tyle, ile mieści kolejka węzła

    def add(self, event: dict[str, Any], now: float) -> None:
        """Zapamiętaj pakiet, jeśli to wiadomość prywatna."""
        packet, kind = event.get("payload"), str(event.get("event_type"))
        if not isinstance(packet, dict):
            return
        if kind.endswith(("CHANNEL_MSG_RECV", "CONTACT_MSG_RECV")) and _number(packet.get("sender_timestamp")):
            place = packet.get("channel_idx") if "CHANNEL" in kind else packet.get("pubkey_prefix")
            self._sent.append((place, str(packet.get("text") or ""), packet["sender_timestamp"]))
        if not kind.endswith("RX_LOG_DATA"):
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

    def find(self, sender: str, me: str, hops: Any, snr: Any, now: float) -> tuple[list[str], bool]:
        """Przekaźniki od nadawcy i czy doszła wprost. Bez pewności pusta lista i False."""
        fits = [
            packet
            for packet in self._packets
            if now - packet["at"] <= _FRESH
            and packet["from"] == sender[:2].lower()
            and packet["to"] == me[:2].lower()
            and not (_number(snr) and _number(packet["snr"]) and abs(packet["snr"] - snr) > _SNR)
        ]
        if hops:
            paths = {packet["path"] for packet in fits if packet["flood"] and len(packet["path"]) == hops}
            return (list(paths.pop()) if len(paths) == 1 else []), False
        # Bez hopów: albo słychać nadawcę, albo pakiet przyszedł ustaloną trasą i nie ma już listy
        return [], bool(fits) and all(packet["flood"] and not packet["path"] for packet in fits)


def _number(value: Any) -> bool:
    return isinstance(value, int | float)
