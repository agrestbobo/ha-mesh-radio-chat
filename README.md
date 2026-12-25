# Mesh Radio Chat + Bot (nieoficjalna integracja Home Assistant)

Czat i bot dla radiowych sieci mesh opartych na LoRa® w Home Assistancie. Pierwsza wersja będzie działać z siecią MeshCore.

> **W przygotowaniu.** Nie ma tu jeszcze działającego kodu ani wydania do zainstalowania.

*English: unofficial Home Assistant chat and bot for LoRa®-based mesh radio networks. Work in progress, MeshCore first. The interface will be available in Polish and English.*

## Co ma potrafić pierwsza wersja

- **Czat w menu bocznym:** kanały i rozmowy prywatne prosto z węzła, wyszukiwanie, licznik nowych, zwijanie rozmów bez nowych wiadomości.
- **Osobny czat dla każdego konta Home Assistanta:** administrator wybiera, które kanały widzi dana osoba, i ustawia jej podpis.
- **Trzy karty na dashboard:** nowe wiadomości, rozmowa, węzeł i radio.
- **Bot z regułami:** własne odpowiedzi ze wstawkami, na przykład liczba hopów, SNR lub wartość czujnika.
- **Sterowanie domem przez radio:** tylko w wiadomościach prywatnych od wybranych kontaktów albo na kanale z tajnym kluczem.

Zakres i kolejność prac: [docs/zakres.md](docs/zakres.md).

## Wymagania

- Home Assistant
- integracja [MeshCore](https://github.com/meshcore-dev/meshcore-ha) z podłączonym węzłem

## Informacje prawne

Projekt prywatny i nieoficjalny, niezwiązany z firmą Semtech, projektem MeshCore ani Home Assistantem. LoRa® jest znakiem towarowym firmy Semtech Corporation lub jej spółek zależnych.
