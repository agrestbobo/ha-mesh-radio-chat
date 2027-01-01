# Bot: zasady i bezpieczeństwo

[English](bot.en.md)

Bot jest po instalacji wyłączony. Widzi go i ustawia tylko administrator Home Assistanta, w zakładce **Bot**.

## Tryby

Przy pierwszym otwarciu bot pyta, co ma robić. Tryb można zmienić w każdej chwili.

| Tryb | Co wolno |
| --- | --- |
| **Tylko odpowiada** | Odpisuje na słowa, np. „test”. Niczym nie steruje. |
| **Steruje ostrożnie** | Światła, przełączniki, sceny, skrypty, ogrzewanie i inne. Bramy i rolety tylko z kodem i na kanale z tajnym kluczem. Zamki i alarm są niedostępne. W skryptach też, o ile integracja je tam zobaczy ([wyjątki](#jak-integracja-rozpoznaje-ryzyko)). |
| **Steruje bez ograniczeń** | Wszystkie urządzenia. Przy ryzykownych jest czerwone ostrzeżenie i zgoda „Rozumiem ryzyko”. |

Po zmianie trybu reguły, które przestały pasować, wyłączają się, ale nie znikają. Przy każdej jest powód.

## Czego bot nie zrobi w żadnym trybie

- Nie napisze na kanale Public bez osobnej zgody przy regule. Po zgodzie odezwie się tam najwyżej raz na 5 minut na regułę.
- Nie wykona polecenia z Public ani z kanału z `#`. Pisać tam może każdy, a kod zobaczyliby wszyscy.
- Nie poda na kanale publicznym ani prywatnie niezaznaczonym osobom: osób, lokalizacji, zamków, drzwi, okien, ruchu, alarmu, kamer i kalendarza. Własnego pomocnika, np. „ktoś jest w domu”, nie rozpozna, więc nie wstawiaj go do takich odpowiedzi.
- Nie odpowie innemu botowi: pomija nadawców z podanym tekstem w nazwie i wiadomości zaczynające się od 🤖.

## Na co bot reaguje

W regule podajesz jedną lub kilka fraz po przecinku, np. „włącz światło, zapal światło”. Wystarczy jedna z nich. Liczy się dokładna fraza, także polskie litery: „wlacz swiatlo” to co innego niż „włącz światło”. Wielkość liter i znak na końcu nie mają znaczenia. Polecenie sterujące musi być całą wiadomością.

## Odległość

Wstawka `{odleglosc}` podaje, z jak daleka przyszła wiadomość, np. „ok. 86 km trasą”. W regule wybierasz, jak liczyć: trasą (a gdy się nie da, w linii prostej), tylko trasą albo tylko w linii prostej.

| Co wiadomo | Co napisze bot |
| --- | --- |
| położenie wszystkich przekaźników z trasy | „ok. 86 km trasą”, licząc od przekaźnika do przekaźnika |
| położenie tylko części z nich | „co najmniej 80 km trasą” |
| położenie nadawcy albo pierwszego przekaźnika | „ok. 62 km w linii prostej” |
| nic pewnego | pomija odległość, reszta odpowiedzi zostaje |

- **Liczba jest przybliżona.** Nadawca rzadko podaje swoje położenie, więc zwykle liczy się od pierwszego przekaźnika.
- **Skąd zna położenie przekaźników:** z ich advertów, a po włączeniu oficjalnej mapy (Przekaźniki → Baza i mapa) także z niej. Gdy skrót w trasie pasuje do kilku przekaźników, bot nie zgaduje.
- **Twoje położenie** bierze tylko wtedy, gdy Twój węzeł sam je rozgłasza, i zaokrągla do pełnych kilometrów. Gdy je ukrywasz, liczy trasę tylko do ostatniego przekaźnika.

## Kod

Wymyślasz go przy regule: 4–8 cyfr. Dopisuje się go na końcu polecenia, np. „otwórz bramę 4821”.

- Chroni przed kimś, kto zna polecenie, ale nie kod.
- Widzą go wszyscy na tym kanale i zostaje w historii rozmowy. Nie używaj PIN-u do alarmu ani telefonu.
- Bez kodu lub ze złym bot milczy i zapisuje to w dzienniku. Po kilku złych kodach w ciągu godziny (od 3 do 10, na start 5) reguła milknie i przychodzi powiadomienie. Liczą się próby od wszystkich.

## Kto może sterować

- **Prywatnie:** tylko osoby zaznaczone w regule. Liczy się klucz urządzenia, a nie nazwa, którą może wpisać każdy. Wiadomość niesie tylko początek klucza, więc gdy pasuje do niego ktoś jeszcze, bot odmawia i powiadamia. Zgubione urządzenie trzeba odznaczyć.
- **Na kanale z tajnym kluczem:** każdy, kto ma klucz tego kanału.

## Skąd bot wie, że się udało

Bot odpowiada dopiero po sprawdzeniu skutku. Wstawka `{wynik}` to:

| Czym steruje | Co sprawdza | Przykład |
| --- | --- | --- |
| lampa, przełącznik, brama, zamek | przez 10 sekund stan tego urządzenia | „włączone”, „nie udało się” |
| skrypt, scena, automatyzacja, przycisk | nie ma czego, wie tylko, że ruszyło | „uruchomione” |
| dowolne z włączonym **Sprawdź skutek** | stan wybranej encji, od 5 do 120 sekund | „potwierdzone: otwarte”, „brak potwierdzenia: zamknięte” |

Bot wie tyle, ile Home Assistant. Gdy oczekiwany stan jest już przed poleceniem, bot nic nie robi i pisze „bez zmian: otwarte”. To ważne przy bramie na jeden przycisk, bo polecenie „otwórz” zamknęłoby otwartą bramę. Można to wyłączyć opcją **Nic nie rób, jeśli stan już się zgadza**.

## Nagrania

Radio słyszy każdy w okolicy. Zaszyfrowaną wiadomość można nagrać i nadać drugi raz, nawet nie wiedząc, co w niej jest. Kod nie pomaga, bo jest w środku nagrania.

Bot to wykryje, na kanale i prywatnie. Każde wysłane polecenie działa raz i najwyżej 5 minut po nadaniu, więc urządzenie nadawcy musi mieć dobrze ustawiony zegar. To samo polecenie możesz wysyłać dowolnie wiele razy, bo każde ma nową godzinę. Bez znanej godziny nadania bot nic nie robi.

Prywatnie to samo polecenie wykona się poza tym najwyżej raz na 2 minuty. Chroni to przed powtórką, gdy do nadawcy nie doszło potwierdzenie.

Do ważnych rzeczy używaj kanału z tajnym kluczem i kodu.

## Jak integracja rozpoznaje ryzyko

| Poziom | Co |
| --- | --- |
| Zwykły | światła, wentylatory, odtwarzacze, odkurzacze |
| Uwaga | przełączniki, przyciski, ogrzewanie, zawory, syreny |
| Ryzyko | zamki, alarm, bramy i rolety |

Liczy się typ encji w Home Assistancie. Integracja zagląda też do skryptów, scen, automatyzacji, grup, obszarów, pięter i etykiet, i sprawdza je ponownie przed wykonaniem polecenia.

**Nie wykryje wszystkiego**, na przykład:

- elektrozaczepu podłączonego pod zwykły przełącznik,
- encji wyliczanej szablonem i celu „all” (przy wyborze skryptu zobaczysz jednak ostrzeżenie, że w środku jest zamek, alarm albo brama),
- urządzeń w skrypcie zrobionym ze schematu (blueprint), gdy ich lista powstaje dopiero w trakcie,
- kanału Public zapisanego w węźle pod inną nazwą. Bot rozpoznaje go po nazwie, więc jej nie zmieniaj.

Automatyzacja uruchomiona przez bota wykonuje same akcje, bez sprawdzania swoich warunków. Pewniejszy jest skrypt.

Decyzja i odpowiedzialność należą do Ciebie. Alarm, który wymaga PIN-u, uruchamiaj własnym skryptem.

## Przykład: światło w salonie

1. Wybierz tryb **Steruje ostrożnie**.
2. Kliknij **+ Dodaj regułę**, potem **Przykład: włącz światło**, zaznacz kanał z tajnym kluczem i wybierz lampę. **Rodzaj** zawęża listę.
3. **Wypróbuj teraz** zapali lampę bez nadawania.
4. Zapisz. Od tej chwili „włącz światło” napisane na tym kanale z innego urządzenia zapali lampę, a bot odpisze, czy naprawdę się zapaliła.
5. **Powiel regułę** i zmień czynność na „wyłącz”.

## Dziennik

Widok „Dziennik” pokazuje, komu bot odpowiedział, kogo pominął i dlaczego. Wpisy można zawęzić do jednej reguły albo wyniku. W „Ustawieniach bota” wybierasz, ile wpisów trzymać: od 50 do 1000, domyślnie 200. Tam też wyczyścisz dziennik.

Wyczyszczenie nie zeruje limitów. Do ich liczenia integracja przez 26 godzin pamięta czas, kanał i nadawcę odpowiedzi oraz prób ze złym kodem, bez treści odpowiedzi.
