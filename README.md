# Mesh Radio Chat + Bot (nieoficjalna integracja Home Assistant)

Czat i bot dla radiowych sieci mesh opartych na LoRa® w Home Assistancie. Działa z siecią MeshCore.

> **Młody projekt.** Czat, węzeł, powiadomienia, karty i bot działają, ale sprawdziło je dotąd niewiele osób. Błędy i pomysły zgłaszaj w [Issues](https://github.com/agrestbobo/ha-mesh-radio-chat/issues).

*English: unofficial Home Assistant chat and bot for LoRa®-based mesh radio networks. Young project, MeshCore only for now. The interface is in Polish and English.*

## Co potrafi

- **Czat w menu bocznym:** kanały i rozmowy prywatne prosto z węzła, wyszukiwanie, licznik nowych, grupy Prywatne, Publiczne i Testowe z wybraną kolejnością.
- **Liczba nowych przy nazwie w menu bocznym:** każdy wybiera, czy liczyć wszystkie, prywatne i alarmowe, tylko prywatne, czy nic.
- **Menu osoby:** kliknij nazwę nad wiadomością, żeby dodać kontakt, wysłać swój advert, napisać prywatnie albo zobaczyć jej wiadomości.
- **Kilka węzłów** w jednym czacie, bez powtórzonych wiadomości. Administrator może przypisać kontu konkretny węzeł.
- **Osobny czat dla każdego konta Home Assistanta:** administrator wybiera, które kanały widzi dana osoba, i ustawia jej podpis. Nowy kanał widzi najpierw tylko administrator. To wygoda, a nie zabezpieczenie przed domownikami: konto w Home Assistancie ma też inne drogi do MeshCore, np. jego akcje i dziennik.
- **Pisanie:** ikonki, licznik znaków z podpisem i blokada za długiej wiadomości.
- **Co stało się z wiadomością:** które przekaźniki ją powtórzyły albo czy odbiorca potwierdził. Jeśli nie, „Wyślij ponownie”.
- **Ponawianie prywatnych:** bez potwierdzenia czat wysyła jeszcze raz, a ostatnią próbę wszystkimi drogami, i pokazuje, która to próba. Ta sama wiadomość przysłana kilka razy jest jedna, z liczbą powtórzeń.
- **Regiony** osobno dla każdego kanału.
- **Mój czat:** każdy ustawia sobie wielkość tekstu, kolory, kolejność i wyciszanie kanałów.
- **Powiadomienia na telefon** z odpowiedzią: wiadomości prywatne, wybrane kanały, nazwa węzła w treści, kanał alarmowy, brak węzła, nieudana wysyłka. Włączają się po przypisaniu telefonu do konta.
- **Węzły** (tylko administrator): nazwa, moc z obliczeniem mocy promieniowanej (ERP) i ostrzeżeniem o przekroczeniu limitu, pozycja (także z mapy), zegar, porządki w kontaktach, siła odbioru.
- **Przekaźniki** dodane w integracji MeshCore (tylko administrator): stan, sąsiedzi, ustawienia, regiony i polecenia. Hasło przekaźnika zostaje w MeshCore.
- **Nazwy przekaźników:** czat zapamiętuje każdy usłyszany przekaźnik i uzupełnia nazwy także w starych wiadomościach. Kliknięcie nazwy lub kodu w trasie mówi, kto to. Bazę można przeszukać, wyłączyć i usunąć. Na życzenie pobiera też nazwy z [oficjalnej mapy MeshCore](https://map.meshcore.io) dla okolicy, kraju albo kraju i sąsiadów.
- **Odległość i mapa trasy:** przy wiadomości widać, z ilu mniej więcej kilometrów przyszła, a „Pokaż na mapie” rysuje jej drogę przez przekaźniki, także przy wiadomościach prywatnych, które nie przyszły ustaloną trasą.
- **Kolor siły odbioru:** zielona, żółta, pomarańczowa albo czerwona kropka przy SNR. Progi czat dobiera do ustawień radia (SF), a dotyczą tylko ostatniego odcinka, do Twojego węzła.
- **Czujka przekaźników** (tylko administrator): powiadomienie, gdy wybrany przekaźnik ucichnie, i gdy znów się odezwie. Każdy ma własny czas, od 6 godzin do tygodnia. Po kilku dniach czat podpowiada go na podstawie tego, jak często naprawdę słyszy przekaźnik.
- **Próba zasięgu** (tylko administrator, zakładka Węzły): kilka krótkich wiadomości i porównanie, które przekaźniki je powtórzyły, np. przed i po zmianie anteny. Nigdy na Public.
- **Rekordy zasięgu** (tylko administrator, Przekaźniki → Baza): najdłuższa droga dnia, miesiąca i wszech czasów. Liczą się tylko trasy ze wszystkimi znanymi przekaźnikami.
- **Bot** (tylko administrator, po instalacji wyłączony): własne reguły „słowo → odpowiedź” na wybranych kanałach i w wiadomościach prywatnych. W odpowiedzi mogą być nadawca, hopy, trasa, przybliżona odległość, SNR i stan z Home Assistanta. Każda reguła ma limity i podgląd, a dziennik pokazuje, co bot zrobił i czego nie wysłał.
- **Kopia ustawień:** przed każdą nową wersją czat sam zachowuje ustawienia, konta i reguły bota. Dwie ostatnie kopie przywrócisz w Ustawieniach.
- **Trzy karty na dashboard:** nowe wiadomości, rozmowa, węzeł i radio.

- **Sterowanie domem przez radio:** przy pierwszym otwarciu bota wybierasz tryb: tylko odpowiada, steruje ostrożnie albo bez ograniczeń. Bot odpisuje, czy urządzenie naprawdę zmieniło stan.

Zakres i kolejność prac: [docs/zakres.md](docs/zakres.md).

## Wymagania

- Home Assistant 2025.8 lub nowszy
- integracja [MeshCore](https://github.com/meshcore-dev/meshcore-ha) 3.0 lub nowsza, z podłączonym węzłem

## Instalacja

1. Dodaj to repozytorium jako własne w katalogu dodatków społeczności (typ: integracja) i pobierz integrację.
2. Uruchom ponownie Home Assistanta.
3. **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Mesh Radio Chat + Bot** i wybierz węzeł.
4. W menu bocznym otwórz **Czat radiowy**, a w nim **Ustawienia**, wybierz konto domownika i zaznacz mu kanały.

Integracja niczego nie nadaje sama, dopóki nie włączysz bota. Wiadomość, advert, polecenie do przekaźnika i próba zasięgu wychodzą dopiero po kliknięciu. Niepotwierdzoną wiadomość prywatną czat ponawia najwyżej dwa razy (można to wyłączyć).

Bot nigdy nie pisze na Public. Na kanałach publicznych i w wiadomościach prywatnych nie poda osób, lokalizacji, zamków, drzwi, okien, ruchu ani alarmu.

## Sterowanie przez radio

Bot nigdy nie wykona polecenia z Public ani z kanału z `#`. Prywatnie sterują tylko zaznaczone osoby, a nagranie polecenia z kanału nie zadziała drugi raz. Tryby, kod, poziomy ryzyka i ograniczenia: **[Zasady i bezpieczeństwo](docs/bot.md)** ([English](docs/bot.en.md)).

## Prywatność

Wiadomości są w plikach Home Assistanta (`.storage/mesh_radio_chat.history`) i w jego kopiach zapasowych. Nie trafiają do żadnej usługi w internecie. Z internetem łączą się tylko dwie rzeczy: pobieranie przekaźników z map.meshcore.io (po instalacji wyłączone, położenie domu nie jest wysyłane) i podkład mapy trasy (OpenStreetMap), który pobiera sam Home Assistant 2026.9 lub nowszy, gdy otworzysz mapę. Podkład można wyłączyć i zostawić samą linię. Kanał z `#` w nazwie i Public czyta każdy w sieci radiowej.

## Informacje prawne

Projekt prywatny i nieoficjalny, niezwiązany z firmą Semtech, projektem MeshCore ani Home Assistantem. LoRa® jest znakiem towarowym firmy Semtech Corporation lub jej spółek zależnych.
