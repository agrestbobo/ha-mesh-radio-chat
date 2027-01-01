"""Sieci radiowe, które zna czat, i to, co każda potrafi. Bez zależności od Home Assistanta."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Net:
    """Jedna sieć. Czego nie potrafi, tego czat w niej nie pokazuje ani nie próbuje."""

    code: str  # początek numeru rozmowy
    name: str
    domain: str  # integracja Home Assistanta, która obsługuje radio
    text_max: int  # bajtów w jednej wiadomości
    name_inside: bool = False  # nazwa węzła zajmuje miejsce w wiadomości na kanale
    tools: bool = False  # trasy, przekaźniki, regiony, ruch w sieci i zegary
    replies: bool = False  # odpowiedź wskazuje wiadomość, a nie osobę
    control: bool = False  # czy bot może tu sterować domem


MESHCORE = Net("mc", "MeshCore", "meshcore", 160, name_inside=True, tools=True, control=True)
# Nowa sieć nie steruje domem, dopóki nie sprawdzimy, jak rozpoznaje nadawcę i powtórzone nagranie
MESHTASTIC = Net("mt", "Meshtastic", "meshtastic", 200, replies=True)
MESHCOM = Net("cm", "MeshCom", "meshcom", 149)
NETS = {net.code: net for net in (MESHCORE, MESHTASTIC, MESHCOM)}


def net_of(conv: str) -> Net:
    """Sieć tej rozmowy."""
    return NETS.get(conv[:2], MESHCORE)
