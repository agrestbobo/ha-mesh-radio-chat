# Mesh Radio Chat + Bot (nieoficjalna integracja Home Assistant)

**Czat i bot MeshCore w Home Assistancie: piszesz z telefonu lub komputera, widzisz na mapie, którędy przyszła wiadomość, i sterujesz domem przez radio, także bez internetu.**

<a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/czat.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/czat.png" width="800" alt="Czat: lista kanałów po lewej, rozmowa po prawej"></a>

*Obrazki w tym opisie są na przykładowych danych. Kliknij, żeby powiększyć.*

> **W trakcie testów, projekt nieoficjalny.** Czat, bot, węzeł, powiadomienia i karty działają u mnie na co dzień, ale sprawdziło je dotąd niewiele osób. Zarządzanie przekaźnikami sprawdziłem na razie na jednym prawdziwym przekaźniku (RAK4631). Błędy i pomysły zgłaszaj w [Issues](https://github.com/agrestbobo/ha-mesh-radio-chat/issues).
>
> Po instalacji bot jest wyłączony, a czat sam nic nie nadaje.

[English](#english)

### 💬 Rozmowy

- 📱 Powiadomienie na telefon i odpowiedź wprost z niego, bez otwierania czatu. Sam wybierasz, które kanały i rozmowy mają powiadamiać.
- ✅ Widać, czy odbiorca dostał wiadomość prywatną i które przekaźniki powtórzyły tę na kanale. Bez potwierdzenia czat próbuje jeszcze raz.
- 👨‍👩‍👧 Jeden węzeł, cała rodzina: każdy pisze ze swojego konta i widzi tylko kanały, które mu udostępnisz.

<a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/telefon.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/telefon.png" width="250" alt="Rozmowa na telefonie"></a> <a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/trasa.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/trasa.png" width="420" alt="Droga wiadomości przez przekaźniki"></a>

### 📡 Radio

- 🗺️ Droga wiadomości na mapie, przekaźnik po przekaźniku, i mapa całej sieci: kogo słyszysz wprost, jak dobrze i kto zamilkł. Zobaczysz też, skąd mniej więcej pisze dana osoba.
- 📏 Odległość, np. „co najmniej 260 km trasą”, rekordy zasięgu i kolor siły odbioru.
- 🔎 Sprawdź trasę: siła sygnału na każdym odcinku do wybranego przekaźnika i z powrotem.
- 🧪 Próba zasięgu: porównaj antenę przed zmianą i po.
- 🔔 Czujka: telefon powie, że wybrany przekaźnik ucichł.
- 🛠️ Ustawienia węzła i przekaźników bez osobnej aplikacji. Zmianę na przekaźniku integracja sprawdza po zapisie.
- 🛟 Przypomnienie, gdy kopia węzła jest nieaktualna, i gotowa instrukcja na wypadek awarii.

<a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/mapa-sieci.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/mapa-sieci.png" width="420" alt="Mapa sieci z kolorami siły odbioru"></a> <a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/sprawdz-trase.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/sprawdz-trase.png" width="360" alt="Sprawdź trasę: siła sygnału na każdym odcinku"></a>

### 🤖 Bot

- **Odpowiada** na Twoje słowa: hopy, trasa, odległość, SNR albo stan z domu, np. temperatura w ogrodzie.
- **Steruje domem przez radio:** światła, ogrzewanie, bramy, sceny i skrypty. Piszesz „włącz światło”, a bot sprawdza i odpisuje, czy naprawdę się zapaliło.
- **Pilnuje bezpieczeństwa:** działa tylko dla wybranych osób albo na kanale z tajnym kluczem, z dodatkowym kodem do bram. Z kanałów publicznych nikt niczego nie włączy.
- **Ustawiasz go z list, bez pisania kodu:** trzy tryby, od samych odpowiedzi po pełne sterowanie, limity, podgląd i dziennik.

<a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/bot.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/bot.png" width="600" alt="Bot: lista reguł i jedna reguła otwarta"></a>

**Co działa bez internetu:** rozmowy i sterowanie przez radio, dopóki działają Home Assistant i węzeł. Powiadomienia na telefon poza domem i podkład mapy potrzebują internetu.

## Wszystkie funkcje

- **Czat w menu bocznym:** kanały i rozmowy prywatne prosto z węzła, licznik nowych, grupy Moje, Prywatne, Publiczne i Testowe z wybraną kolejnością. Do „Moje” przeniesiesz każdą rozmowę, a osobę przypniesz do listy, zanim do niej napiszesz.
- **Otwieranie przy pierwszej nieprzeczytanej:** gdy nowych jest dużo, zaczynasz od najstarszej z nich, a „Najnowsze” prowadzi na dół. Przeczytane jest tylko to, do czego ktoś doszedł.
- **Dźwięk nowej wiadomości**, gdy czat jest otwarty: wybierasz grupy, pojedyncze rozmowy i osoby, osobno na każdym urządzeniu. Na początku wyłączony.
- **Liczba nowych przy nazwie w menu bocznym:** każdy wybiera, czy liczyć wszystkie, prywatne i alarmowe, tylko prywatne, czy nic.
- **Menu osoby:** kliknij nazwę nad wiadomością, żeby dodać kontakt, wysłać swój advert, napisać prywatnie, zobaczyć ją na mapie, przejrzeć jej wiadomości, ukryć ją albo usunąć z kontaktów. Całą rozmowę prywatną administrator usunie w „Mój czat”.
- **Ukrywanie osoby:** jej wiadomości znikają na kanałach, bez liczników i powiadomień, tylko u Ciebie. Nic się nie kasuje, a „Pokaż” pod rozmową na chwilę je przywraca.
- **Wyszukiwanie:** po słowach, osobie i dniach. Kliknięcie wyniku otwiera rozmowę dokładnie na tej wiadomości.
- **Kilka węzłów** w jednym czacie, bez powtórzonych wiadomości. Administrator może przypisać kontu konkretny węzeł. Po odłączeniu węzła historia zostaje, a rozmowy, w których nic już nie napiszesz, przechodzą do Ustawienia → Historia. Tam je przeczytasz albo usuniesz, tak samo jak dane po usuniętych węzłach i przekaźnikach.
- **Jeden węzeł, cała rodzina:** każdy pisze ze swojego konta, a pozostali widzą to jako nową wiadomość, nawet gdy nadajecie z tego samego węzła.
- **Osobny czat dla każdego konta Home Assistanta:** administrator wybiera, które kanały widzi dana osoba, i ustawia jej podpis. Przy kilku sieciach jednym przełącznikiem ukrywa całą sieć. Nowy kanał widzi najpierw tylko administrator. To wygoda, a nie zabezpieczenie przed domownikami: konto w Home Assistancie ma też inne drogi do MeshCore, np. jego akcje i dziennik.
- **Pisanie:** ikonki, licznik znaków z podpisem i blokada za długiej wiadomości. „Kopiuj” przy każdej wiadomości, a na komputerze może wysyłać Enter (do włączenia w „Mój czat”).
- **Co stało się z wiadomością:** które przekaźniki ją powtórzyły albo czy odbiorca potwierdził. Jeśli nie, „Wyślij ponownie”.
- **Ponawianie prywatnych:** bez potwierdzenia czat wysyła jeszcze raz, a ostatnią próbę wszystkimi drogami, i pokazuje, która to próba. Ta sama wiadomość przysłana kilka razy jest jedna, z liczbą powtórzeń.
- **Meshtastic w tym samym czacie** (przez [oficjalną integrację Meshtastic](https://github.com/meshtastic/home-assistant)): kanały i rozmowy prywatne, odpowiedzi z cytatem, reakcje innych osób, potwierdzenia i powód, gdy wiadomość nie doszła. Przy kilku sieciach nad listą wybierasz jedną albo każdą. Bot odpowiada, ale z Meshtastic nie steruje domem.
- **Węzeł Meshtastic** (tylko administrator, Węzły): stan, pomiary, lista węzłów z ulubionymi, kanały i wszystkie ustawienia firmware, po polsku, z nazwą z aplikacji. Zmiany zapisujesz razem jednym przyciskiem, a przed taką, która może odciąć węzeł, czat ostrzega. Haseł i klucza prywatnego nie pokazuje. Do tego sprawdzanie trasy tam i z powrotem, próba zasięgu, zestawy ustawień do porównania i przywrócenia oraz zarządzanie węzłem, który stoi daleko, przez radio (kluczem administratora).
- **MeshCom w tym samym czacie** (przez [integrację MeshCom](https://github.com/netscout2001/meshcom-ha)): wiadomości do wszystkich, grupy i prywatne. To sieć krótkofalarska: potrzebna jest licencja i własny znak, a wiadomości nie są szyfrowane, także prywatne. Bot odpowiada, ale z MeshCom nie steruje domem.
- **Węzeł MeshCom** (tylko administrator, Węzły): stan, stacje, grupy, radio, bramka, pozycja, łączność, ekran, czujniki, brzęczyk i pozostałe ustawienia ze strony węzła, z opisem. Haseł nie odczytuje. Węzły dodane do zarządzania przez radio w integracji MeshCom mają własny kafelek.
- **Dziennik zmian** (tylko administrator): kto, kiedy i co zmienił w węźle albo przekaźniku, z wartością przed i po, i powrót do poprzedniego stanu. Tak samo w każdej sieci.
- **Przekazywanie między sieciami** (tylko administrator, Ustawienia): z kanału w jednej sieci na kanał w innej, z autorem i znakiem pochodzenia. Domyślnie nic, prywatne i polecenia dla domu nigdy, a do MeshCom tylko to, co napisze właściciel znaku.
- **Kolejka nadawania** (tylko administrator, Ustawienia): co wychodzi pierwsze, gdy czeka kilka wiadomości. Widać, co węzeł teraz nadaje, co czeka i co się stało z 50 ostatnimi. Czekającą możesz wycofać. Przez czat mogą też nadawać automatyzacje i inne integracje, ale dopiero po Twojej zgodzie. Kilka węzłów jednej sieci nadaje na zmianę, żeby się nie zagłuszać. [Opis dla autorów](docs/kolejka.md).
- **Kanały i regiony osobno dla każdego węzła** (tylko administrator, Węzły → Kanały i regiony): dodawanie publicznych z `#` i prywatnych z kluczem oraz usuwanie. Klucz idzie prosto do węzła: czat go nie zapisuje, nie pokazuje i nie zostawia w zdarzeniach Home Assistanta.
- **Region** każdego kanału w każdym węźle.
- **Mój czat:** każdy ustawia sobie wielkość tekstu, kolory, kolejność i wyciszanie kanałów. Dział „Rozmowy” to tabela wszystkich rozmów: zwykła, wyciszona albo ukryta, i przełącznik powiadomień przy każdej.
- **Gdy ktoś o Tobie pisze:** powiadomienie, znaczek @ na liście i podświetlone słowo, gdy na kanale padnie nazwa Waszego węzła, przekaźnika albo Twoje własne słowo. Rozpoznaje też „SQ31” zamiast „SQ3I” i podobne pomyłki.
- **Szerokość listy:** kreskę między listą a rozmową przeciągniesz myszą albo palcem. Każde urządzenie pamięta swoją.
- **Stały panel z prawej** na bardzo szerokim ekranie: pinezka 📌 przypina tam rozmowę, np. rodzinną, a obok przeglądasz resztę. W „Mój czat → Panel z prawej” wybierzesz zamiast niej widok ze swojego dashboardu, np. kamery. Na początku wyłączony, każde urządzenie pamięta swój wybór. Szerokość panelu zmieniasz, przeciągając kreskę.
- **Powiadomienia na telefon** z odpowiedzią: wiadomości prywatne, wybrane kanały, nazwa węzła lub przekaźnika w treści, kanał alarmowy, brak węzła, nieudana wysyłka. Administrator przypisuje telefon w Ustawienia → Konta, a potem każdy sam wybiera w „Mój czat”, o czym ma powiadamiać.
- **Węzły** (tylko administrator), podzielone na działy ze stanem pod nazwą: nazwa, moc z obliczeniem mocy promieniowanej (ERP) i ostrzeżeniem o przekroczeniu limitu, pozycja na mapce, zegar, kontakty i porządki, wykres siły odbioru i szumu tła z doby, 3 albo 7 dni, sprawdzanie trasy, próba zasięgu, kopia.
- **Zapisane i usłyszane** (tylko administrator, zakładka Węzły): kontakty z węzła i wszyscy, których tylko słyszał, z typem, czasem, hopami i odległością. Usłyszanego dodasz jednym przyciskiem.
- **Sprawdź trasę** (tylko administrator, przy przekaźniku w Kontaktach): przekaźnik znajdziesz po nazwie, a wynik jest pod listą. Pakiet idzie do celu i wraca, a czat pokazuje SNR każdego odcinka i zaznacza najsłabszy. Zapamiętaną drogę widać przed próbą, bez nadawania. Możesz ją zmienić albo ułożyć własną. Najwyżej raz na 30 sekund.
- **Przypomnienie o kopii** (tylko administrator): czerwona kropka i napis, gdy kopia węzła z aplikacji MeshCore jest nieaktualna albo nie masz zapisanego klucza przekaźnika. Osobny wyłącznik przy każdym urządzeniu.
- **Kafelki urządzeń:** każdy węzeł i przekaźnik ma swój kafelek, połączony ramką ze swoimi działami, więc widać, czego dotyczą ustawienia. Obok jest „+ Dodaj”, który prowadzi krok po kroku.
- **Przekaźniki** dodane w integracji MeshCore (tylko administrator, funkcja próbna): stan, sąsiedzi, ustawienia, regiony i polecenia. Po każdej zmianie integracja odczytuje ustawienie z przekaźnika i dopiero wtedy pokazuje „Potwierdzone”. Zgubione odpowiedzi powtarza, a czego brakuje, dopyta przycisk „Dokończ”. Hasło przekaźnika zostaje w MeshCore.
- **Kogo słyszy przekaźnik** (tylko administrator): „Szukaj sąsiadów” pyta okolicę i po minucie sam pokazuje listę z nowymi. To samo może zrobić Twój węzeł, wtedy widać siłę w obie strony.
- **Zasilanie i płytka przekaźnika** (tylko administrator): skąd ma prąd, dlaczego się uruchomił, czujniki na żądanie, poprawka pomiaru baterii według miernika, GPS, liczniki i tryb aktualizacji. Dla urządzenia bez baterii wyłączysz „ma baterię”: zamiast poziomu jest wtedy napięcie zasilania, bez ostrzeżeń o słabej baterii.
- **Łącz się przez** (tylko administrator): gdy ten sam przekaźnik jest dodany w kilku węzłach, ma jeden kafelek, a Ty wybierasz węzeł, przez który czat się z nim łączy. Gdy wybrany węzeł nie działa, czat proponuje inny.
- **Kto ma dostęp do przekaźnika** (tylko administrator): lista zalogowanych węzłów i odbieranie im praw.
- **Zegar przekaźnika** (tylko administrator): czat pokazuje, czy zegar przekaźnika jest dobry, a po włączeniu „Pilnuj zegara” sam ustawia ten, który się spóźnia o ponad 2 minuty, najwyżej raz na dobę. Po restarcie przekaźnika, gdy zegar cofa się o lata, robi to od razu. Najpierw porównuje zegar Home Assistanta z serwerem czasu (w Polsce wzorzec Głównego Urzędu Miar, można wpisać własny) i sprawdza zegar węzła. Gdy zegar przekaźnika spieszy, dostajesz powiadomienie i przycisk „Napraw zegar”, bo cofnięcie wymaga ponownego uruchomienia przekaźnika.
- **Pilnowanie przekaźnika** (tylko administrator): czat co 1–24 godziny pyta własny przekaźnik, czy działa, i powiadamia telefon, gdy nie odpowie trzy razy. Gdy słyszał go niedawno, nie pyta. Do wyboru także powiadomienia o restarcie, słabej baterii, zegarze i wyłączonym przekazywaniu.
- **Droga do przekaźnika** (tylko administrator): widać, którędy węzeł do niego trafia i którędy przyszło jego ostatnie ogłoszenie. Tę drugą drogę ustawisz jednym przyciskiem. Gdy przekaźnik działa, ale nie odpowiada, czat to odróżnia od przekaźnika, który zamilkł.
- **Zaawansowane ustawienia węzła i przekaźnika** (tylko administrator): wszystko poza hasłami, kluczem prywatnym, kasowaniem pamięci i wyłączeniem zasilania, z oryginalną nazwą z MeshCore w nawiasie. Parametry radia można wypróbować na 10 minut, potem wracają same. Zapis na stałe pyta dwa razy.
- **Zestawy ustawień** (tylko administrator): zapis pod własną nazwą, np. „Dom” i „Maszt”, porównanie i przywrócenie tylko wybranych różnic. Obecne ustawienia czat zachowuje przed każdą zmianą. Bez kluczy, haseł i kanałów, więc nie zastępuje to kopii węzła.
- **Pomiary** (tylko administrator): bateria, szum, siła sygnału, ruch i praca węzła oraz przekaźnika, z wykresem z doby, 7 dni, 30 dni albo roku.
- **Nowe firmware** (tylko administrator): informacja przy węźle i przekaźniku oraz jedno powiadomienie na wersję. Czat niczego nie wgrywa.
- **Nazwy przekaźników:** czat zapamiętuje każdy usłyszany przekaźnik i uzupełnia nazwy także w starych wiadomościach. Kliknięcie nazwy lub kodu w trasie mówi, kto to. Bazę można przeszukać, posortować (ostatnio słyszane, najdawniej, według nazwy, najbliższe), wyłączyć i usunąć. Na życzenie pobiera też nazwy z [oficjalnej mapy MeshCore](https://map.meshcore.io) dla okolicy, kraju albo kraju i sąsiadów.
- **Mapa sieci** (tylko administrator, Przekaźniki → Baza i mapa): wszystkie przekaźniki, które Twój węzeł zna z ostatniego tygodnia, na jednej mapie, z powiększeniem na cały ekran. Kolor mówi, jak dobrze słychać ten, który dociera wprost, które są znane tylko przez inne i które milczą ponad dobę. Można pokazać trasy z ostatniej godziny, a dotknięcie podaje odległość, siłę odbioru i „Pilnuj”.
- **Ruch w sieci** (tylko administrator, Węzły → Ruch w sieci): co naprawdę dzieje się w eterze, według tego, co słyszy Twój węzeł.

  <a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/ruch-w-sieci.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/ruch-w-sieci.png" width="600" alt="Ruch w sieci: zajętość eteru w ciągu doby"></a>

  - **Cała sieć albo jeden przekaźnik:** ile pakietów przez niego przeszło, od kogo je dostaje i komu podaje, jego zegar i częstość ogłoszeń. Własny przekaźnik ma też odczyt swoich liczników.
  - **Czy jest tłok:** zajętość eteru teraz, a na wykresie doba, tydzień albo miesiąc. Po kilku dniach także zwykle najspokojniejsza godzina. Na życzenie powiadomienie, gdy zrobi się tłok.
  - **Co zajmuje eter:** kanały, ogłoszenia, odpytywanie, wiadomości prywatne i powtórki, na kolorowym wykresie doby, tygodnia lub miesiąca.
  - **Rankingi po 10 za dobę, tydzień i miesiąc:** kto najwięcej zajmuje eter, najczęściej się ogłasza i najwięcej odpytuje, najaktywniejsi i najruchliwsze kanały, najczęściej powtarzane, skąd i dokąd, najbardziej zapracowane przekaźniki.
  - **Na żywo:** ostatnie pakiety opisane zwykłym językiem, z wyjaśnieniem, czym jest każdy rodzaj.
  - **Warto sprawdzić:** źle ustawione zegary, przekaźniki o takim samym skrócie, zbyt częste ogłoszenia, nowi i zamilkli. Przy każdej pozycji jest liczba i pięć najważniejszych, a przycisk pokazuje resztę. Z tego powstaje raport do skopiowania dla administratorów sieci i krótka wiadomość do czatu, którą wysyłasz sam.
  - **Odtwórz na mapie:** jak pakiety wędrowały w wybranej godzinie.
  - **Dwa węzły:** przy kilku węzłach widać, ile pakietów słyszą wspólnie.
  - **Nadawca nie zawsze jest znany:** pakiet prywatny podaje jawnie tylko pierwszy bajt klucza, więc czat pisze wtedy „prawdopodobnie” albo „nieznany”. Treści wiadomości widok nie pokazuje ani nie zapisuje.
- **Odległość i mapa trasy:** przy wiadomości widać, z ilu mniej więcej kilometrów przyszła, a „Pokaż na mapie” rysuje jej drogę przez przekaźniki, także przy wiadomościach prywatnych, które nie przyszły ustaloną trasą. „Wstecz” na telefonie zamyka samą mapę.
- **Kolor siły odbioru:** zielona, żółta, pomarańczowa albo czerwona kropka przy SNR. Progi czat dobiera do ustawień radia (SF), a dotyczą tylko ostatniego odcinka, do Twojego węzła.
- **Czujka przekaźników** (tylko administrator): powiadomienie, gdy wybrany przekaźnik ucichnie, i gdy znów się odezwie. Każdy ma własny czas, od 6 godzin do tygodnia. Po kilku dniach czat podpowiada go na podstawie tego, jak często naprawdę słyszy przekaźnik.
- **Próba zasięgu** (tylko administrator, zakładka Węzły): kilka krótkich wiadomości i porównanie, które przekaźniki je powtórzyły, np. przed i po zmianie anteny. Nigdy na Public.
- **Gdzie jest nadawca:** kliknij nazwę nad wiadomością i „Pokaż na mapie”. Czat pokaże położenie z advertu tej osoby, a bez niego pierwszy przekaźnik, który ją usłyszał, z dopiskiem „przybliżone”.
- **Rekordy zasięgu** (tylko administrator, Węzły → Ruch w sieci): pięć najdłuższych dróg dnia, miesiąca i wszech czasów, każdy nadawca raz. Każdy węzeł ma własne rekordy. Liczą się tylko trasy ze wszystkimi znanymi przekaźnikami.
- **Bot** (tylko administrator, po instalacji wyłączony): własne reguły „słowo → odpowiedź” na wybranych kanałach i w wiadomościach prywatnych. W odpowiedzi mogą być nadawca, hopy, trasa, przybliżona odległość, SNR i stan z Home Assistanta. Każda reguła ma limity i podgląd, a dziennik pokazuje, co bot zrobił i czego nie wysłał.
- **Stan integracji** (tylko administrator, Ustawienia → Integracja): ile zajmuje miejsca, ile pracuje procesor, jak długo się uruchamia, ile ma wiadomości i przekaźników. Przycisk **Kopiuj** przygotuje dane do zgłoszenia, bez nazw, treści i położeń.
- **Szukanie:** we wszystkich rozmowach albo tylko w otwartej, ze skokiem do kolejnych trafień i podświetleniem, także w starszych wiadomościach.
- **Tło z motywu:** pod czatem widać to samo tło co na dashboardach. Każdy może je u siebie wyłączyć.
- **Kopia ustawień:** przed każdą nową wersją czat sam zachowuje ustawienia, konta i reguły bota. Dwie ostatnie kopie przywrócisz w Ustawienia → Integracja.
- **Pomoc w czacie:** przycisk **? Pomoc** opisuje każdy przycisk i ustawienie: co robi, kto zobaczy skutek, jak to cofnąć i czy nadaje w radiu. Ma wyszukiwarkę, działa bez internetu, a zwykłe konto widzi tylko to, z czego może korzystać. **?** przy dziale pokazuje sam jego opis w okienku.

  <a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/pomoc.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/pomoc.png" width="600" alt="Pomoc: wyszukany opis przycisku „Usuń kontakt”"></a>

- **Cztery karty na dashboard:** cały czat, nowe wiadomości, rozmowa, węzeł i radio. **Cały czat** wygląda jak w menu bocznym: lista kanałów i rozmowa. Na tablecie na ścianie może zaczynać od wybranego kanału, wracać do niego po kilku minutach i pozwalać pisać tylko tam, gdzie wskażesz. Karta nowych wiadomości pokazuje osobno kanały z liczbą nowych i ostatnie wiadomości. Dotknięcie otwiera pełny czat albo wskazaną zakładkę dashboardu, od razu na właściwym kanale. Gdy nic nowego nie ma, może się schować albo zostać z napisem „Brak nowych wiadomości”. Podczas startu karty mówią, że trwa uruchamianie Home Assistanta. Przy dashboardach w plikach YAML dodaj zasób `/mesh_radio_chat_karta/karty.js`, typ `module`.

  <a href="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/karty.png"><img src="https://raw.githubusercontent.com/agrestbobo/ha-mesh-radio-chat/main/docs/obrazki/karty.png" width="600" alt="Trzy z czterech kart: nowe wiadomości, rozmowa, węzeł i radio"></a>

- **Sterowanie domem przez radio:** przy pierwszym otwarciu bota wybierasz tryb: tylko odpowiada, steruje ostrożnie albo bez ograniczeń. Bot odpisuje, czy urządzenie naprawdę zmieniło stan.

Zakres i kolejność prac: [docs/zakres.md](docs/zakres.md).

## Wymagania

- Home Assistant 2025.8 lub nowszy
- integracja [MeshCore](https://github.com/meshcore-dev/meshcore-ha) 3.0 lub nowsza, z podłączonym węzłem, albo [Meshtastic](https://github.com/meshtastic/home-assistant) albo [MeshCom](https://github.com/netscout2001/meshcom-ha) (wersję Home Assistanta podaje ich opis)

## Instalacja

### Pobranie: Home Assistant 2026.11 lub nowszy

1. **Ustawienia → Marketplace → Dodaj z linku**, wklej `https://github.com/agrestbobo/ha-mesh-radio-chat` i zatwierdź. Za pierwszym razem Home Assistant poprosi o połączenie z darmowym kontem GitHub: pokaże kod, który wpisujesz na stronie GitHuba. Hasła do GitHuba nie podajesz w Home Assistancie.
2. Zainstaluj. Jeśli Home Assistant poprosi o ponowne uruchomienie, zrób to.

### Pobranie: starszy Home Assistant (od 2025.8), przez HACS

1. **HACS → ⋮ → Niestandardowe repozytoria** (Custom repositories), wklej `https://github.com/agrestbobo/ha-mesh-radio-chat`, typ: integracja.
2. Pobierz i uruchom ponownie Home Assistanta.

### Pierwsze ustawienia

1. **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Mesh Radio Chat + Bot** i wybierz węzeł.
2. W menu bocznym otwórz **Czat radiowy**, a w nim **Ustawienia → Konta**, wybierz konto domownika i zaznacz mu kanały.

**Aktualizacja:** po nowej wersji uruchom ponownie Home Assistanta. Na otwartych stronach, także na tabletach, pojawi się pasek „Jest nowa wersja” z numerami wersji i przyciskami **Odśwież** i **Później**. Nic nie odświeża się samo.

### Wersje próbne

Nowe funkcje wychodzą najpierw jako wersje próbne, z literą „b” w numerze, na przykład 0.30.0b1. Kto ich nie wybierze, dostaje tylko pełne wydania.

- **Zainstaluj jedną:** zrób kopię zapasową, otwórz „Mesh Radio Chat + Bot” w Marketplace i wybierz **⋮ → Zainstaluj inną wersję** (Install another version). W HACS jest to **⋮ → Pobierz ponownie** (Redownload), a potem wybór innej wersji. Uruchom ponownie Home Assistanta.
- **Dostawaj powiadomienia o następnych:** włącz przełącznik **Pre-release** na liście encji. Na początku encja jest wyłączona, więc najpierw pokaż wyłączone w filtrach, włącz ją w jej ustawieniach i po chwili włącz sam przełącznik.
- **Wróć do pełnej wersji:** wyłącz przełącznik i tą samą drogą zainstaluj ostatnie pełne wydanie. Gdy wyjdzie pełna wersja o tym samym numerze, zainstaluje się jak zwykła aktualizacja.

Błędy zgłaszaj w [Issues](https://github.com/agrestbobo/ha-mesh-radio-chat/issues): podaj numer wersji i co się stało.

Integracja niczego nie nadaje sama, dopóki nie włączysz bota. Wiadomość, advert, polecenie do przekaźnika i próba zasięgu wychodzą dopiero po kliknięciu. Niepotwierdzoną wiadomość prywatną czat ponawia najwyżej dwa razy (można to wyłączyć).

Na Public bot pisze dopiero po osobnej zgodzie przy regule, najwyżej raz na 5 minut na regułę. Na kanałach publicznych i w wiadomościach prywatnych nie poda osób, lokalizacji, zamków, drzwi, okien, ruchu ani alarmu.

## Węzeł, Home Assistant i aplikacja w telefonie

Węzeł MeshCore nie prowadzi historii. Trzyma tylko wiadomości, których nikt jeszcze nie odebrał, i każdą oddaje raz, temu, kto połączy się pierwszy.

| Sytuacja | Co się stanie |
| --- | --- |
| Home Assistant działa | Odbiera wiadomości od razu i zapisuje je w swojej historii. |
| Długa wiadomość przyszła przez wiele przekaźników | Czat pokaże treść i liczbę hopów, ale bez trasy. Oprogramowanie węzła nie przekazuje trasy bardzo długich pakietów. |
| Home Assistant był wyłączony | Po starcie pobiera wszystko, co czeka w węźle. Takie wiadomości mają godzinę nadania, ale nie mają trasy. |
| W czasie przerwy z tym samym węzłem połączyła się aplikacja w telefonie | Wiadomości, które odebrała, zostają tylko w telefonie. W czacie ich nie będzie. |
| Telefon ma własny węzeł | Nic nie ginie. Oba węzły odbierają kanały niezależnie, a wiadomość prywatna trafia do tego, do którego ją wysłano. |

**Bufor węzła ma ograniczone miejsce:** zależnie od urządzenia i oprogramowania od 16 do 256 wiadomości. Gdy się zapełni, przepadają najstarsze z kanałów, a prywatne zostają. Restart węzła lub zanik prądu czyści bufor.

**Aplikacja MeshCore obok czatu:** od oprogramowania węzła 1.19 aplikacja może być połączona przez Bluetooth, gdy Home Assistant korzysta z Wi-Fi, i oba dostają wiadomości. W starszych wersjach, a także gdy Home Assistant nie działa, aplikacja zabierze wiadomości z czatu. Na co dzień wygodniej używać czatu w aplikacji Home Assistant.

## Sterowanie przez radio

Bot nigdy nie wykona polecenia z Public ani z kanału z `#`. Prywatnie sterują tylko zaznaczone osoby, a nagranie polecenia z kanału nie zadziała drugi raz. Tryby, kod, poziomy ryzyka i ograniczenia: **[Zasady i bezpieczeństwo](docs/bot.md)** ([English](docs/bot.en.md)).

## Prywatność

Wiadomości są w plikach Home Assistanta (`.storage/mesh_radio_chat.history`) i w jego kopiach zapasowych. Nie trafiają do żadnej usługi w internecie. Z internetem łączą się tylko trzy rzeczy: pytanie serwera czasu o godzinę (raz na dobę, gdy włączysz „Pilnuj zegara”, i przy sprawdzaniu lub ustawianiu zegara przekaźnika), pobieranie przekaźników z map.meshcore.io (po instalacji wyłączone, położenie domu nie jest wysyłane) i podkład map (OpenStreetMap), który pobiera sam Home Assistant 2026.9 lub nowszy, gdy otworzysz mapę. Podkład można wyłączyć i zostawić samą linię. Mapka w **Węzły → Pozycja** to zwykła mapa Home Assistanta i wczytuje podkład od razu po otwarciu tego działu. Kanał z `#` w nazwie i Public czyta każdy w sieci radiowej.

## Jak powstaje

Pomysły, decyzje i próby w prawdziwym domu są moje, a kod powstaje we współpracy z AI (Claude). Każda zmiana przechodzi automatyczne testy, także w prawdziwym Home Assistancie. Kod jest otwarty, więc każdy może go sprawdzić.

**Bezpieczeństwo.** Testy pilnują między innymi, żeby zwykłe konto nie widziało cudzych kanałów, polecenie z publicznego kanału niczego nie włączyło, a nagrane polecenie z kanału nie zadziałało drugi raz. To nie jest niezależny audyt. Jeśli znajdziesz lukę, napisz.

**Pomysły mile widziane.** Czegoś brakuje albo coś działa inaczej, niż się spodziewasz? Napisz w [Issues](https://github.com/agrestbobo/ha-mesh-radio-chat/issues), nawet jednym zdaniem.

## Awaria i wymiana węzła

Historia, ustawienia i reguły bota są w Home Assistancie, więc awaria węzła ich nie usuwa. Administrator dostanie powiadomienie, że węzeł nie odpowiada. Do czasu naprawy nie da się pisać, a wiadomości nadane w tym czasie przepadają.

**Przygotuj kopię, póki węzeł działa.** Najważniejszy jest klucz prywatny, bo to po nim inni rozpoznają Twój węzeł.

1. Połącz się z węzłem aplikacją MeshCore, najlepiej przez Bluetooth. Przy oprogramowaniu starszym niż 1.19 wyłącz na ten czas wpis MeshCore w Home Assistancie, żeby aplikacja nie zabrała wiadomości z czatu.
2. W ustawieniach aplikacji wybierz **Export Settings**, a potem **Select All**.
3. Sprawdź, czy w pliku są `private_key`, Twoje kanały z polem `secret` i kontakty.
4. W zakładce Węzły, na karcie **Kopia węzła**, kliknij „Zrobiłem kopię dzisiaj”. Gdy potem dojdzie kanał albo zmieni się nazwa, moc lub radio, czat pokaże na czerwono, czego w kopii brakuje. Czat nie widzi pliku ani kluczy.

**Przekaźnik kopiuje się inaczej.** Jego klucz prywatny da się odczytać tylko kablem USB, poleceniem `get prv.key`, więc zrób to przed montażem. Przypomina o tym karta **Kopia klucza** przy każdym przekaźniku. Ustawienia i regiony z ostatniego odczytu zostają w Home Assistancie.

Kopię trzymaj w menedżerze haseł. Kto ma klucz prywatny, może podszyć się pod Twój węzeł i czytać wiadomości prywatne do niego.

| | Masz kopię klucza | Nie masz kopii |
| --- | --- | --- |
| **Nowy węzeł** | Wgraj to samo oprogramowanie, ustawienia i stary klucz. | Wgraj to samo oprogramowanie i ustaw radio. |
| **Home Assistant** | Ten sam adres węzła wystarczy. Gdy jest inny, we wpisie MeshCore wybierz „Zmień konfigurację”. | We wpisie MeshCore wybierz „Zmień konfigurację”. **Nie usuwaj wpisu.** Potem dodaj kanały i uruchom Home Assistanta ponownie. |
| **Inni w sieci** | Nic nie zauważą. | Wyślij advert i poproś, żeby dodali Cię jeszcze raz. |
| **Czat** | Wszystko zostaje. | Rozmowy zostają, a wykres sygnału i mapa sieci zbierają się od nowa. |

Dwa węzły z tym samym kluczem nie mogą działać jednocześnie. Procedura wynika z kodu i dokumentacji MeshCore, na prawdziwej wymianie jeszcze jej nie sprawdziliśmy.

## English

**MeshCore chat and bot for Home Assistant: write from your phone or computer, see on a map which way a message came, and control your home over the radio, even without internet.**

- **Chat:** opens at the first unread message, your own “Mine” group, an optional sound, phone notifications you can reply to, delivery state, automatic retries of private messages, separate channels for each household member. On a very wide screen you can pin a conversation or a Home Assistant view on the right.
- **Settings:** node and repeater settings with their original MeshCore names, a 10-minute trial of radio parameters, named setting sets with comparison and restore, and charts of battery, noise and traffic. For a repeater also a neighbour search, power and restart reason, sensors on demand, battery reading correction, a setting for devices without a battery, a choice of the node that talks to it and a list of who has access.
- **Radio:** message route on a map, roughly where a sender is, a route check with the signal on every leg, a map of all repeaters your node knows with signal colours, distance and range records, signal colour, range test, a watch that tells you when a repeater goes quiet or its clock is wrong, a view of network traffic, node and repeater settings, a reminder when the node backup is out of date.
- **Bot:** replies to your own phrases with hops, route, distance, SNR or any Home Assistant state. It can also control lights, heating, gates, scenes and scripts, and reports whether the command really worked. Only chosen people or a channel with a secret key can control anything, never public channels. [Rules and safety](docs/bot.en.md).
- **Built-in help:** every button explained, with search, in English and Polish.
- **Meshtastic in the same chat** (through the [official Meshtastic integration](https://github.com/meshtastic/home-assistant)): channels and private messages, replies with a quote, reactions of others, delivery state with a reason, and a node page with channels, known nodes and every firmware setting. The bot answers there but does not control your home from Meshtastic.
- **MeshCom in the same chat** (through the [MeshCom integration](https://github.com/netscout2001/meshcom-ha)): messages to all, groups and direct messages, and a node page with the settings of the node's own web page. This is an amateur radio network: you need a licence and a callsign, and nothing is encrypted, not even direct messages.
- **Change log:** who changed what in a node or repeater and when, with the value before and after, and a way back. The same in every network.
- **Forwarding between networks:** from a channel in one network to a channel in another, with the author and the origin. Nothing by default, never private messages or commands for your home, and to MeshCom only what the owner of the callsign writes.
- **Sending queue:** you decide what goes first, see what is sent and what waits, and check the result of the last 50 messages. Automations and other integrations can transmit through the chat too, only with your consent. Several nodes of one network take turns. [For authors](docs/kolejka.md).

**Installation.** Home Assistant 2026.11 or newer: Settings → Marketplace → add from a link, paste `https://github.com/agrestbobo/ha-mesh-radio-chat`. Older versions (from 2025.8): HACS → ⋮ → Custom repositories, the same link, type: integration. Then restart Home Assistant, add **Mesh Radio Chat + Bot** in Settings → Devices & services and choose your node. It needs the [MeshCore](https://github.com/meshcore-dev/meshcore-ha) integration 3.0 or newer, or the [Meshtastic](https://github.com/meshtastic/home-assistant) or [MeshCom](https://github.com/netscout2001/meshcom-ha) integration, with a connected node.

**Test versions.** New features come out first as pre-releases, with a "b" in the number, e.g. 0.30.0b1. Everyone else gets full releases only. To try one, make a backup, open "Mesh Radio Chat + Bot" in Marketplace and choose ⋮ → Install another version (HACS: ⋮ → Redownload). To be told about the next ones, enable the **Pre-release** switch entity, which is disabled at first, and turn it on. To go back, turn it off and install the last full release the same way.

**Still being tested,** unofficial. After installation the bot is off and the chat transmits nothing by itself. Repeater management has been tested on one real repeater (RAK4631) so far. The interface is in Polish and English.

**Node, Home Assistant and the phone app.** A MeshCore node keeps no history. It only holds messages nobody has collected yet (16 to 256, depending on the device) and hands each one out once. After an outage Home Assistant collects whatever is waiting. If the MeshCore phone app connects to the same node first, those messages stay in the phone only. From node firmware 1.19 the app can stay connected over Bluetooth next to Home Assistant on Wi-Fi, and both get the messages. Use the chat in the Home Assistant app or a separate node for your phone.

**Replacing a node.** History, settings and bot rules stay in Home Assistant. While the node still works, use the MeshCore app to save its private key and the keys of private channels in a password manager (with node firmware older than 1.19, disable the MeshCore entry in Home Assistant for that time). The Nodes tab reminds you when that backup is out of date. A repeater gives its private key only over a USB cable (`get prv.key`), so save it before mounting. With the same key on new hardware nothing changes for you or others. Without it, use “Reconfigure” on the MeshCore entry instead of deleting it, add the channels again, restart Home Assistant, send an advert and ask people to add you again. Never run two nodes with the same key at once. We have not tested this on a real replacement yet.

The ideas, decisions and real-home testing are mine; the code is written together with AI (Claude). Every change runs automated tests, also inside a real Home Assistant, but there has been no independent security audit. Ideas and bug reports are welcome in [Issues](https://github.com/agrestbobo/ha-mesh-radio-chat/issues).

## Informacje prawne

Projekt prywatny i nieoficjalny, niezwiązany z firmą Semtech, projektem MeshCore ani Home Assistantem. LoRa® jest znakiem towarowym firmy Semtech Corporation lub jej spółek zależnych.
