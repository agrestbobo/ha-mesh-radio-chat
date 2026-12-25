# Mesh Radio Chat + Bot (nieoficjalna integracja Home Assistant)

Czat i bot dla radiowych sieci mesh opartych na LoRa® w Home Assistancie. Pierwsza wersja będzie działać z siecią MeshCore.

> **Wersja 0.1.0, próbna.** Działa czat, ustawienia, powiadomienia na telefon i trzy karty. Bot jest w przygotowaniu.

*English: unofficial Home Assistant chat and bot for LoRa®-based mesh radio networks. Early version, MeshCore only for now. The interface is in Polish and English.*

## Co potrafi

- **Czat w menu bocznym:** kanały i rozmowy prywatne prosto z węzła, wyszukiwanie, licznik nowych, zwijanie rozmów bez nowych wiadomości.
- **Osobny czat dla każdego konta Home Assistanta:** administrator wybiera, które kanały widzi dana osoba, i ustawia jej podpis. Nowy kanał widzi najpierw tylko administrator.
- **Pisanie:** ikonki, licznik znaków z podpisem i blokada za długiej wiadomości.
- **Co stało się z wiadomością:** które przekaźniki ją powtórzyły albo czy odbiorca potwierdził. Jeśli nie, „Wyślij ponownie”.
- **Regiony** osobno dla każdego kanału.
- **Mój czat:** każdy ustawia sobie wielkość tekstu, kolory, kolejność i wyciszanie kanałów.
- **Powiadomienia na telefon** z odpowiedzią: wiadomości prywatne, wybrane kanały, oznaczenie, kanał alarmowy, brak węzła. Włączają się po przypisaniu telefonu do konta.
- **Trzy karty na dashboard:** nowe wiadomości, rozmowa, węzeł i radio.

W przygotowaniu: bot z regułami i sterowanie domem przez radio. Zakres i kolejność prac: [docs/zakres.md](docs/zakres.md).

## Wymagania

- Home Assistant 2025.8 lub nowszy
- integracja [MeshCore](https://github.com/meshcore-dev/meshcore-ha) 3.0 lub nowsza, z podłączonym węzłem

## Instalacja

1. Dodaj to repozytorium jako własne w katalogu dodatków społeczności (typ: integracja) i pobierz integrację.
2. Uruchom ponownie Home Assistanta.
3. **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Mesh Radio Chat + Bot** i wybierz węzeł.
4. W menu bocznym otwórz **Czat radiowy**, a w nim **Ustawienia → Kto co widzi** i zaznacz domownikom kanały.

Integracja niczego nie nadaje sama. Wiadomość wychodzi dopiero po kliknięciu „Wyślij”.

## Prywatność

Wiadomości są w plikach Home Assistanta (`.storage/mesh_radio_chat.history`) i w jego kopiach zapasowych. Nie trafiają do żadnej usługi w internecie. Kanał z `#` w nazwie i Public czyta każdy w sieci radiowej.

## Informacje prawne

Projekt prywatny i nieoficjalny, niezwiązany z firmą Semtech, projektem MeshCore ani Home Assistantem. LoRa® jest znakiem towarowym firmy Semtech Corporation lub jej spółek zależnych.
