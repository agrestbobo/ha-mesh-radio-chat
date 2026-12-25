# Mesh Radio Chat + Bot (nieoficjalna integracja Home Assistant)

Czat i bot dla radiowych sieci mesh opartych na LoRa® w Home Assistancie. Pierwsza wersja będzie działać z siecią MeshCore.

> **Wersja próbna.** Działa czat, zarządzanie węzłem, ustawienia, powiadomienia na telefon i trzy karty. Bot jest w przygotowaniu.

*English: unofficial Home Assistant chat and bot for LoRa®-based mesh radio networks. Early version, MeshCore only for now. The interface is in Polish and English.*

## Co potrafi

- **Czat w menu bocznym:** kanały i rozmowy prywatne prosto z węzła, wyszukiwanie, licznik nowych, grupy Prywatne, Publiczne i Testowe z wybraną kolejnością.
- **Menu osoby:** kliknij nazwę nad wiadomością, żeby dodać kontakt, napisać prywatnie albo zobaczyć jej wiadomości.
- **Kilka węzłów** w jednym czacie, bez powtórzonych wiadomości. Administrator może przypisać kontu konkretny węzeł.
- **Osobny czat dla każdego konta Home Assistanta:** administrator wybiera, które kanały widzi dana osoba, i ustawia jej podpis. Nowy kanał widzi najpierw tylko administrator.
- **Pisanie:** ikonki, licznik znaków z podpisem i blokada za długiej wiadomości.
- **Co stało się z wiadomością:** które przekaźniki ją powtórzyły albo czy odbiorca potwierdził. Jeśli nie, „Wyślij ponownie”.
- **Regiony** osobno dla każdego kanału.
- **Mój czat:** każdy ustawia sobie wielkość tekstu, kolory, kolejność i wyciszanie kanałów.
- **Powiadomienia na telefon** z odpowiedzią: wiadomości prywatne, wybrane kanały, nazwa węzła w treści, kanał alarmowy, brak węzła, nieudana wysyłka. Włączają się po przypisaniu telefonu do konta.
- **Węzły** (tylko administrator): nazwa, moc z obliczeniem mocy promieniowanej (ERP) i ostrzeżeniem o przekroczeniu limitu, pozycja (także z mapy), zegar, porządki w kontaktach, siła odbioru.
- **Przekaźniki** dodane w integracji MeshCore (tylko administrator): stan, sąsiedzi, ustawienia, regiony i polecenia. Hasło przekaźnika zostaje w MeshCore.
- **Bot** (tylko administrator, po instalacji wyłączony): własne reguły „słowo → odpowiedź” na wybranych kanałach i w wiadomościach prywatnych. W odpowiedzi mogą być nadawca, hopy, trasa, SNR i stan z Home Assistanta. Każda reguła ma limity i podgląd, a dziennik pokazuje, co bot zrobił i czego nie wysłał.
- **Trzy karty na dashboard:** nowe wiadomości, rozmowa, węzeł i radio.

- **Sterowanie domem przez radio** (osobny wyłącznik, po instalacji wyłączone): bot włącza światło, scenę albo skrypt i odpisuje, czy urządzenie naprawdę zmieniło stan.

Zakres i kolejność prac: [docs/zakres.md](docs/zakres.md).

## Wymagania

- Home Assistant 2025.8 lub nowszy
- integracja [MeshCore](https://github.com/meshcore-dev/meshcore-ha) 3.0 lub nowsza, z podłączonym węzłem

## Instalacja

1. Dodaj to repozytorium jako własne w katalogu dodatków społeczności (typ: integracja) i pobierz integrację.
2. Uruchom ponownie Home Assistanta.
3. **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Mesh Radio Chat + Bot** i wybierz węzeł.
4. W menu bocznym otwórz **Czat radiowy**, a w nim **Ustawienia → Kto co widzi** i zaznacz domownikom kanały.

Integracja niczego nie nadaje sama, dopóki nie włączysz bota. Wiadomość, advert i polecenie do przekaźnika wychodzą dopiero po kliknięciu.

Bot nigdy nie pisze na Public. Na kanałach publicznych i w wiadomościach prywatnych nie poda osób, lokalizacji, zamków, drzwi, okien, ruchu ani alarmu.

## Sterowanie przez radio

- Działa tylko na kanale z tajnym kluczem i prywatnie od wybranych osób, nigdy na Public i kanałach z `#`.
- Zamków i alarmu nie da się wybrać. Brama i rolety wymagają kodu i działają tylko na kanale.
- Polecenie z kanału musi mieć aktualny czas nadania i zadziała tylko raz, więc nagranie puszczone ponownie nic nie zrobi.
- MeshCore nie podaje czasu nadania wiadomości prywatnych, więc tam nagranie mogłoby zadziałać drugi raz. Nie używaj ich do ważnych rzeczy.
- Kod czyta każdy, kto ma klucz kanału. Zostaje też w historii rozmowy.

## Prywatność

Wiadomości są w plikach Home Assistanta (`.storage/mesh_radio_chat.history`) i w jego kopiach zapasowych. Nie trafiają do żadnej usługi w internecie. Kanał z `#` w nazwie i Public czyta każdy w sieci radiowej.

## Informacje prawne

Projekt prywatny i nieoficjalny, niezwiązany z firmą Semtech, projektem MeshCore ani Home Assistantem. LoRa® jest znakiem towarowym firmy Semtech Corporation lub jej spółek zależnych.
