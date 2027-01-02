# O integracji {#about}
> co to jest, instalacja, pierwsze kroki

Czat z sieci MeshCore w Home Assistancie: kanały, rozmowy prywatne, węzły, przekaźniki i bot. Wiadomości idą przez radio, bez internetu. Radio obsługuje integracja MeshCore, a ta daje do niej wygodny widok.

Projekt nieoficjalny, robiony we współpracy z AI. [Co nowego](https://github.com/agrestbobo/ha-mesh-radio-chat/releases) · [GitHub](https://github.com/agrestbobo/ha-mesh-radio-chat) · [Zgłoś błąd](https://github.com/agrestbobo/ha-mesh-radio-chat/issues)

## Pierwsze kroki {admin}

1. Podłącz węzeł w integracji MeshCore. Kanały i kontakty pojawią się tu same.
2. W [Ustawienia → Konta](#settings) wybierz osobę i zaznacz kanały, które ma widzieć. Bez tego zwykłe konto nie widzi nic.
3. Tam też nadaj podpis i wybierz telefon, jeśli ta osoba chce powiadomień.
4. W [Węzłach](#node) zrób kopię węzła według wskazówek z karty „Kopia węzła”. Bez niej zepsutego węzła nie odtworzysz.
5. Bot jest wyłączony, dopóki go nie [ustawisz](#bot).

## Instalacja na innym Home Assistancie {admin}

1. Najpierw zainstaluj i połącz z węzłem integrację MeshCore, w wersji 3.0 lub nowszej.
2. **Ustawienia → Marketplace → Dodaj z linku**, wklej `https://github.com/agrestbobo/ha-mesh-radio-chat` i zainstaluj. W Home Assistancie starszym niż 2026.11 zrób to w HACS, w niestandardowych repozytoriach.
3. Uruchom ponownie Home Assistanta.
4. **Ustawienia → Urządzenia oraz usługi → Dodaj integrację → Mesh Radio Chat + Bot** i wybierz węzeł.

Najstarszy obsługiwany Home Assistant to 2025.8.

## Aktualizacja {admin}

Zainstaluj nową wersję i uruchom ponownie Home Assistanta. Historia, konta, ustawienia i reguły bota zostają. Na otwartych stronach pojawi się pasek „Jest nowa wersja” z numerami wersji. Kliknij na nim **Odśwież**. **Później** chowa go do następnego otwarcia strony.

Przed każdą nową wersją czat zachowuje kopię ustawień. Przywrócisz ją w [Ustawienia → Integracja](#settings).

## Kto co widzi

- **Administrator** Home Assistanta widzi wszystkie kanały i rozmowy prywatne oraz zakładki Bot, Węzły, Przekaźniki i Ustawienia.
- **Zwykłe konto** widzi tylko kanały, które zaznaczył administrator, i sam czat.
- Nowy kanał widzi najpierw tylko administrator.

To wygoda, a nie zabezpieczenie przed domownikami: konto w Home Assistancie ma też inne drogi do MeshCore.

## Kilka węzłów w jednym czacie {admin}

1. Dodaj kolejny węzeł w integracji MeshCore. To łączy go z Home Assistantem, ale czat jeszcze go nie używa.
2. Otwórz **Ustawienia → Urządzenia oraz usługi → Mesh Radio Chat + Bot → menu z trzema kropkami → Zmień konfigurację** i zaznacz węzły, z których czat ma korzystać. Skrót do obu miejsc jest w [Węzły → + Dodaj węzeł](#node).

Rozmowy z obu węzłów są na jednej liście, a wiadomość usłyszana przez oba pokazuje się raz. Przy pisaniu wybierasz, z którego węzła wysłać. Gdy kanał albo osobę ma tylko część węzłów, na liście i w nagłówku rozmowy jest nazwa tego węzła. Dwa Twoje węzły piszące do siebie to dwie rozmowy prywatne, po jednej z każdej strony. Każdy nadaje niezależnie, więc gdy jeden straci zasilanie, drugi działa dalej. Historia, ustawienia i reguły bota zostają.

Żeby odłączyć węzeł, odznacz go w tym samym miejscu, a dopiero potem usuń go z MeshCore. Historia zostaje. Rozmowa między Twoimi węzłami, prowadzona z odłączonego, znika z listy i wyszukiwania, gdy w sieci zostaje jeden węzeł. Znajdziesz ją w **Ustawienia → Historia**. Wraca na listę, gdy go znów dodasz. Czat nigdy sam nie przekazuje wiadomości z jednego węzła na drugi.

## Gdzie są wiadomości i co łączy się z internetem

Wiadomości są w plikach Home Assistanta i w jego kopiach zapasowych. Nie trafiają do żadnej usługi. Z internetem łączą się tylko: pytanie o dokładny czas raz na dobę, lista przekaźników z oficjalnej mapy (jeśli ją włączysz) i podkład map (jeśli go włączysz). Mapka w **Węzły → Pozycja** to mapa Home Assistanta i wczytuje podkład od razu po otwarciu działu.

# Czat {#chat}
> rozmowy, wiadomości, menu osoby

## Lista rozmów

### Każda sieć i wybór sieci

Widać, gdy czat ma węzły z więcej niż jednej sieci radiowej. Zawęża listę do jednej z nich. Przy rozmowach jest wtedy znaczek sieci, a pod polem „Napisz” widać, którym węzłem i w której sieci nadajesz. Kanał o tej samej nazwie w dwóch sieciach to dwie osobne rozmowy, z osobnym dostępem.

### Wszystkie, Nowe, Prywatne

Filtry listy. „Nowe” pokazuje rozmowy z nieprzeczytanymi, bez wyciszonych. „Prywatne” to rozmowy z osobami i kanały z tajnym kluczem.

### Ikona przed nazwą

Postać to rozmowa z jedną osobą. Grupa postaci to kanał z tajnym kluczem. Megafon to kanał, który czyta każdy w sieci.

### Szukaj w wiadomościach

Szuka od dwóch liter, w treści i nazwach nadawców, we wszystkich rozmowach, które widzisz. Kliknięcie wyniku otwiera rozmowę na tej wiadomości i na chwilę ją obrysowuje. Pokazuje 60 najnowszych wyników.

### Daty

Otwiera pola „Od” i „Do”. Zawęża wyszukiwanie do wybranych dni. Bez wpisanego słowa pokaże wszystkie wiadomości z tych dni. Drugie kliknięcie czyści daty.

### Grupy: Moje, Prywatne, Publiczne, Testowe

Kliknięcie nagłówka grupy zwija ją lub rozwija. Obok nazwy jest liczba rozmów i liczba nowych. Do „Moje” sam przenosisz rozmowy, w **Mój czat → Grupy i kolejność**. Tam też wybierasz, czy na górze są najnowsze, czy Twoja kolejność. Przy własnej kolejności rozmowy przeciągniesz myszą także na liście. Świeża wiadomość z kanału alarmowego jest zawsze na samej górze, na czerwono.

:: Kto zobaczy: tylko Ty

### Szukaj w tej rozmowie (lupa)

Lupa „Szukaj w tej rozmowie” jest obok nazwy rozmowy. Szuka od dwóch liter, bez wielkości liter i polskich znaków, także w starszych wiadomościach. Zaczyna od najnowszej, a ▲ i ▼ prowadzą do wcześniejszej i późniejszej. Enter idzie wstecz, a Esc i ✕ („Zamknij szukanie”) zamykają. Gdy nic nie ma, „Szukaj we wszystkich rozmowach” przenosi tekst nad listę.

:: Kto zobaczy: tylko Ty

### Oznacz wszystkie jako przeczytane

Zeruje liczniki nowych we wszystkich rozmowach. Wiadomości zostają.

:: Kto zobaczy: tylko Ty
:: Cofnięcie: nie da się

### + czyli Nowa rozmowa lub osoba {admin}

Okrągły przycisk **+** nad listą otwiera okienko z dwiema częściami:

- **Napisz do:** osoby dodane do węzła, z którymi nie ma jeszcze rozmowy. Kliknięcie otwiera rozmowę.
- **📌 (Przypnij do listy):** osoba od razu jest po lewej, w grupie „Prywatne”, choć jeszcze nic do siebie nie napisaliście. Drugie kliknięcie (**Odepnij od listy**) ją zdejmuje. Widzisz to tylko Ty, a w radiu nic nie leci. Gdy osoby nie ma już w węźle, pusta rozmowa znika.
- **Nowe osoby:** usłyszane, ale niedodane, ostatnio słyszane na górze. **Dodaj** zapisuje osobę w węźle.

Ktoś, z kim rozmowa już jest, pojawi się po wpisaniu nazwy, z przyciskiem **Otwórz rozmowę**. Kogoś nie ma? Pojawi się sam, gdy wyśle swoje ogłoszenie (advert).

### Szerokość listy rozmów

Na szerokim ekranie przeciągnij kreskę między listą a rozmową. Dwuklik przywraca początkową szerokość. Każde urządzenie pamięta swoją. Na bardzo szerokim ekranie rozmowa jest w kolumnie przy liście, a **Mój czat** otwiera się obok niej. Kreska między rozmową a panelem z prawej działa tak samo.

### Pokazuj stale z prawej (📌)

Na bardzo szerokim ekranie pinezka w nagłówku rozmowy otwiera **Stały panel z prawej** z tą rozmową, a po lewej przeglądasz resztę. W panelu możesz czytać i pisać. Nad polem do pisania zawsze jest widać, do kogo piszesz.

- **Zmień, co tu widać (⇄):** inna **rozmowa** albo **widok z Home Assistanta**, np. kamery lub pogoda. Widok wybierasz z listy swoich dashboardów, a układasz go tak jak zwykle.
- **Zamknij panel z prawej (✕):** znów jest tylko jedna rozmowa.
- Wiadomość w panelu liczy się jako nowa, dopóki go nie klikniesz albo nie zaczniesz pisać.
- Ta sama rozmowa nie otwiera się po obu stronach: kliknięcie jej na liście przenosi kursor do panelu.
- **Mój czat** otwiera się na chwilę nad panelem. Gdy okno jest za wąskie, panel się chowa i wraca po poszerzeniu.

To samo ustawisz w **Mój czat → Panel z prawej**, także od razu z widokiem, bez przypinania rozmowy. Wybór pamięta to urządzenie, a nie konto.

### Znaczek @

Wśród nieprzeczytanych jest wiadomość z nazwą Waszego węzła, przekaźnika albo z Twoim słowem („ktoś o Tobie pisze”). W rozmowie ma ona ramkę, a znalezione słowo jest podświetlone. Słowa dodasz w **Mój czat → Powiadomienia i dźwięk**.

## Pisanie

### Pole „Napisz” i Wyślij

Wysyła wiadomość na otwarty kanał albo do osoby. Licznik pokazuje, ile bajtów zajmuje razem z podpisem: „ą” to 2, a ikonka zwykle 4. Za długiej wiadomości nie wyślesz. Niewysłany tekst zostaje, gdy przejdziesz do innej rozmowy.

:: Kto zobaczy: każdy na tym kanale. Kanał z # i Public czyta cała sieć
:: Cofnięcie: nie da się, wiadomości w radiu nie można odwołać
:: Nadaje w radiu: tak

### Ikonki

Otwiera zestaw ikonek: ostatnio używane, Twoje własne i gotowe grupy. Własne są w zakładce ⭐. Dodasz je tam albo w „Mój czat”.

### Nadaje

Widać go tylko przy kilku węzłach. Wybiera, z którego węzła pójdą Twoje wiadomości w tej rozmowie.

## Przy wiadomości

### Hopy, odebrane wprost, szczegóły

Kliknięcie otwiera dymek: trasę przez przekaźniki, odległość, siłę odbioru (SNR) i mapę. Zamyka go ✕, ponowne kliknięcie albo Esc. „Zegar nadawcy” pojawia się tylko wtedy, gdy myli się o ponad 5 minut. Godzina przy wiadomości to zawsze czas odebrania, więc cudzy zły zegar niczego nie miesza. Kliknięcie nazwy przekaźnika w trasie mówi, kto to i skąd czat go zna.

### Pokaż na mapie

Rysuje drogę wiadomości przez przekaźniki o znanym położeniu. Kropkowana linia oznacza, że pomiędzy był przekaźnik, którego położenia czat nie zna.

### Odpowiedz

Wstawia nazwę tej osoby na początek pola do pisania. Niczego nie wysyła. W Meshtastic odpowiedź wskazuje konkretną wiadomość: widać ją nad polem, a ✕ (Nie odpowiadaj na tę wiadomość) ją usuwa. U odbiorcy pojawi się jako cytat, a kliknięcie cytatu przewija do oryginału.

### Kopiuj

Kopiuje samą treść wiadomości do schowka.

### Powtórzyły przekaźniki, dostarczono, brak potwierdzenia

Stan Twojej wiadomości. Na kanale widać, które przekaźniki ją powtórzyły. „Nikt nie powtórzył” nie znaczy, że nikt nie odebrał: ktoś w pobliżu mógł usłyszeć ją wprost. W rozmowie prywatnej „dostarczono” to potwierdzenie od urządzenia odbiorcy. Meshtastic mówi na kanale tylko, że „ktoś powtórzył”, bez nazwy, a przy niepowodzeniu czat podaje powód. Ikonki pod dymkiem to reakcje innych osób.

### Wyślij ponownie

Nadaje tę samą wiadomość jeszcze raz. Pojawia się, gdy nikt jej nie powtórzył albo odbiorca nie potwierdził.

:: Nadaje w radiu: tak

### Nowe, Najnowsze i Wcześniejsze wiadomości

Gdy nieprzeczytane nie mieszczą się na ekranie, rozmowa otwiera się przy pierwszej z nich. Nad nią jest jedna wcześniejsza i napis „Nowe” z kreską. Przeczytane są tylko wiadomości, do których doszedłeś, więc po powrocie zaczniesz od tego samego miejsca. **Najnowsze** prowadzi na sam dół i oznacza wszystko jako przeczytane. Ramka nowej wiadomości gaśnie chwilę po przeczytaniu, a kreska „Nowe” zostaje do wyjścia z rozmowy.

**Wcześniejsze wiadomości** dokłada na górę następną porcję starszych.

### Usuń z historii {admin}

W szczegółach wiadomości. Kasuje jedną wiadomość z Home Assistanta. U innych ludzi w sieci zostaje.

:: Kto zobaczy: wszystkie konta
:: Cofnięcie: nie da się

## Menu osoby

Kliknij nazwę nad wiadomością.

### Dodaj kontakt {admin}

Zapisuje osobę w węźle, żeby można było do niej napisać prywatnie. Gdy tak samo nazywa się kilka osób, wybierz według klucza.

:: Kto zobaczy: wszystkie konta, bo węzeł jest wspólny
:: Cofnięcie: „Usuń kontakt”

### Wyślij advert {admin}

Ogłasza Twój węzeł w całej sieci. Druga osoba potrzebuje tego, żeby mogła dodać Ciebie. Po użyciu przycisk odpoczywa minutę, bo każde ogłoszenie powtarza cała sieć.

:: Nadaje w radiu: tak

### Napisz prywatnie {admin}

Otwiera rozmowę prywatną z tą osobą.

### Gdzie jest ta osoba: Pokaż na mapie

Pokazuje położenie, które ta osoba podaje w swoim advercie. Gdy go nie podaje, przycisk ma dopisek „przybliżone”, a na mapie jest pierwszy przekaźnik z trasy tej wiadomości, bo on usłyszał ją wprost. Przycisku nie ma, gdy czat nie zna żadnego z tych miejsc albo nie wie na pewno, który to przekaźnik. Niczego nie nadaje.

### Pokaż wiadomości tej osoby

Wypisuje na liście po lewej wszystkie jej wiadomości z rozmów, które widzisz. Możesz je zawęzić datami.

### Ukryj tę osobę

Jej wiadomości znikają na kanałach, nie liczą się do nowych i nie dają powiadomień. Nic się nie kasuje. Pod rozmową widać, ile jest ukrytych, a „Pokaż” na chwilę je przywraca. Liczy się nazwa, więc po jej zmianie osoba znów będzie widoczna. Dotyczy to też kanału alarmowego.

:: Kto zobaczy: tylko Ty
:: Cofnięcie: Mój czat → Ukryte osoby → Pokaż

### Usuń kontakt {admin}

Kasuje osobę z listy w węźle. Nie napiszesz do niej prywatnie, dopóki jej znów nie dodasz. Jej wiadomości na kanałach dalej widać, a rozmowa prywatna zostaje w historii. Kontakt może wrócić sam, gdy węzeł usłyszy jego ogłoszenie, jeśli w Węzłach działa samo dodawanie.

:: Kto zobaczy: wszystkie konta
:: Cofnięcie: dodaj ponownie, gdy węzeł usłyszy tę osobę
:: Nadaje w radiu: nie

# Mój czat {#mine}
> wygląd i powiadomienia, tylko u Ciebie

Przycisk w ramce, w prawym górnym rogu rozmowy. To ustawienia całego czatu, tylko na Twoim koncie, na wszystkich Twoich urządzeniach. Wyjątkiem jest dźwięk, który ustawia się osobno na każdym urządzeniu.

## Wygląd {#mine.look}

### Wielkość tekstu

Zmienia rozmiar treści wiadomości, od 14 do 24 pikseli.

### Tło z motywu

Pod czatem widać to samo tło, które motyw daje na dashboardach. Przełącznik jest tylko wtedy, gdy Twój motyw ma takie tło.

:: Kto zobaczy: tylko Twoje konto

### Hopy, trasa i SNR przy wiadomości

Wyłączone chowa szczegóły techniczne. Zostaje treść i godzina.

### Odległość przy wiadomości

Pokazuje, z jak daleka mniej więcej przyszła wiadomość. Liczy się po przekaźnikach, zwykle od pierwszego z nich.

### Kolor siły odbioru

Kropka przy SNR: zielona mocny, żółta dobry, pomarańczowa słaby, czerwona na granicy. Dotyczy tylko ostatniego odcinka, do Twojego węzła.

### Kolory: moje, cudze, nowe, alarm

Własne kolory dymków. **Przywróć kolory z motywu** cofa wszystkie naraz.

### Ikonki pod przyciskiem „Ikonki”

Twoje własne ikonki, w zakładce ⭐ pod przyciskiem Ikonki. **Dodaj** otwiera pole, w które wpisujesz albo wklejasz jedną lub kilka naraz. Kliknięcie ikonki, czyli **Usuń ikonkę**, usuwa ją stąd.

## Lista i liczniki {#mine.list}

### Zwijaj rozmowy bez nowych

Rozmowa bez nieprzeczytanych zajmuje jeden wiersz, bez podglądu treści.

### Enter wysyła wiadomość

Działa tylko na komputerze. Nową linię zrobisz przez Shift + Enter. Na telefonie i tablecie Enter zawsze robi nową linię.

### Na start pokazuj

Który filtr listy jest włączony po otwarciu czatu.

### Liczba nowych w menu bocznym

Co liczyć przy nazwie „Czat radiowy”: wszystko, co nie jest wyciszone, tylko prywatne i alarmowe, tylko prywatne albo nic.

## Panel z prawej {#mine.side}

Co ma być stale widoczne z prawej na bardzo szerokim ekranie: **Nic**, **Rozmowa** albo **Widok z Home Assistanta**. Potem wybierasz z listy, która rozmowa lub który widok. Panel zobaczysz po zamknięciu „Mój czat”. Skrótem jest pinezka 📌 w nagłówku rozmowy, a zawartość zmienisz też przyciskiem ⇄ w panelu. Szerzej w haśle „Pokazuj stale z prawej”.

## Grupy i kolejność {#mine.order}

Wszystkie rozmowy w grupach. Przeciągasz je za ⠿, a na telefonie używasz strzałek, czyli **Przesuń wyżej** i **Przesuń niżej**. Pole przy rozmowie przenosi ją do innej grupy, a pole przy nazwie grupy wybiera kolejność: najnowsze na górze albo własna. **Grupa wyżej** i **Grupa niżej** przesuwają całą grupę.

## Rozmowy {#mine.talks}

Tabela wszystkich rozmów, także ukrytych. Otwarta teraz jest wyróżniona. Do innej grupy przeniesiesz rozmowę w dziale **Grupy i kolejność**.

### Zwykła, Wyciszona, Ukryta

- **Zwykła:** liczy się do nowych.
- **Wyciszona:** jest na końcu listy i nie liczy się do nowych.
- **Ukryta:** znika z listy. Przywrócisz ją tutaj, klikając „Zwykła”. Ukryty kanał alarmowy pokaże się mimo to, gdy przyjdzie na nim wiadomość.

### Przełącznik powiadomień przy rozmowie

Widać go, gdy administrator przypisał Ci telefon. O powiadomieniach z rozmowy decyduje tylko on, także przy ukrytej i wyciszonej. Na początku są włączone rozmowy prywatne, kanały z tajnym kluczem i kanał alarmowy, a publiczne wyłączone.

### Dźwięk przy rozmowie i „cała grupa”

Wybiera rozmowy, przy których gra dźwięk nowej wiadomości. Pole **cała grupa** zaznacza wszystkie naraz, także te, które dojdą później. Wyciszone i ukryte rozmowy nie grają, a kanał alarmowy gra zawsze, chyba że go wyciszysz. Gdy dźwięk jest wyłączony, **Włącz dźwięk** włącza go na tym urządzeniu.

:: Kto zobaczy: tylko Ty, na tym urządzeniu

### Usuń rozmowę {admin}

Widać pod tabelą, gdy otwarta jest rozmowa prywatna. Kasuje całą jej historię z Home Assistanta. Kontakt w węźle zostaje, a nowa wiadomość od tej osoby zacznie rozmowę od początku.

:: Kto zobaczy: znika dla wszystkich kont
:: Cofnięcie: nie da się

## Powiadomienia i dźwięk {#mine.notify}

Co daje znać o nowej wiadomości: telefon, gdy czat jest zamknięty, i dźwięk, gdy jest otwarty. Pojedyncze rozmowy ustawiasz w dziale **Rozmowy**.

### Dźwięk, Głośność, Posłuchaj

Krótki dźwięk nowej wiadomości, gdy czat jest otwarty. Na początku wyłączony. Ustawienia zostają na tym urządzeniu, więc tablet może milczeć, a komputer grać. **Zwykły** i **Alarmowy** odtwarzają oba dźwięki na próbę. Twoje wiadomości są zawsze bez dźwięku. Po odświeżeniu strony przeglądarka pozwala na dźwięk dopiero po pierwszym kliknięciu.

### Powiadomienia na telefon

Telefon przypisuje administrator. Tu wybierasz, o czym ma powiadamiać. Z powiadomienia możesz od razu odpisać albo oznaczyć wiadomość jako przeczytaną. Jedna rozmowa wyśle najwyżej 5 powiadomień na minutę, potem jedno zbiorcze. Kanał alarmowy nie ma limitu.

### Wiadomości prywatne {admin}

Włącza albo wyłącza wszystkie rozmowy prywatne naraz i decyduje o nowych osobach. Gdy są ustawione różnie, przełącznik stoi w połowie. Napis pod nim, np. „włączone 1 z 2”, otwiera listę osób z ich przełącznikami.

Kanał alarmowy włączysz i wyłączysz w dziale **Rozmowy**.

### Inny dźwięk w telefonie

Na Androidzie zwykłe wiadomości i kanał alarmowy to dwie osobne kategorie powiadomień, więc każdej możesz dać inny dźwięk. Kategoria pojawia się w telefonie po pierwszym takim powiadomieniu.

1. Aplikacja Home Assistant → **Ustawienia → Aplikacja towarzysząca → Kanały powiadomień**.
2. Wybierz **Czat radiowy** albo **Kanał alarmowy**.
3. Dotknij **Dźwięk** i wybierz własny.

Każdy ustawia to na swoim telefonie. Nazwy w menu mogą się trochę różnić. Na iPhonie czat używa zwykłego dźwięku powiadomień.

### Gdy ktoś o mnie napisze

Działa, gdy ktoś na kanale, który widzisz, napisze jedną z nazw.

- **Powiadom na telefon:** także z wyciszonego kanału i takiego z wyłączonym przełącznikiem.
- **Zagraj dźwięk:** tylko na tym urządzeniu. Także z kanału, który sam nie gra, ale nie z wyciszonego.

Nazwy:

- **Z węzłów i przekaźników, same:** nazwy Waszych węzłów i przekaźników dodanych w integracji MeshCore. Muszą być osobnym słowem.
- **Także te słowa:** najwyżej 10 własnych, od 3 znaków, np. znak wywoławczy albo miejscowość. Wystarczy część nazwy: „sq3i” znajdzie też „SQ3I-ANA” i „sq3itest”. Wielkość liter i polskie znaki nie mają znaczenia.

O nazwie przekaźnika i własnym słowie powiadomienie przychodzi najwyżej raz na 5 minut z jednego kanału. Bez telefonu słowa też działają: wiadomość dostaje ramkę, a kanał znaczek @.

### Uwzględniaj podobne znaki

W nazwach z cyfrą wiele osób myli podobne znaki. Przycisk **?** pokazuje spis podobnych znaków:

- 1 i I: „SQ31” to też „SQ3I”.
- małe l i I: „SQ3l” to też „SQ3I”, gdy reszta jest wielkimi literami.
- 0, O i Ø: „SP3O”, „SP30” i „SP3Ø” to to samo.
- odstęp, myślnik, podkreślnik, kropka i ukośnik w środku: „SQ 3I”, „SQ-3-I”.
- litery cyrylicy, które wyglądają jak łacińskie.

Nie zamieniamy SQ3L ani par 5 i S, 8 i B, 2 i Z, U i V, bo to może być znak innej osoby.

### Gdy pisze wybrana osoba

Gra dźwięk na każdym kanale, także takim, który sam nie gra. Wpisz nazwę tak, jak widać ją w czacie. Widać to, gdy dźwięk jest włączony, a działa tylko na tym urządzeniu.

### Powiadom o braku węzła i gdy wiadomość nie wyszła {admin}

O tym, że węzeł przestał działać, i o Twoich wiadomościach, których nie udało się wysłać.

### Powiadom o nowym firmware węzła i przekaźnika {admin}

Jedno powiadomienie na wersję. Wersje sprawdza integracja MeshCore. Czat niczego nie wgrywa.

## Ukryte osoby {#mine.put}

Dział pojawia się, gdy kogoś ukryjesz. **Pokaż** przywraca jego wiadomości.

# Bot {#bot} {admin}
> reguły, tryby, bezpieczeństwo

Bot odpowiada na słowa, które wybierzesz, a jeśli pozwolisz, steruje domem. Po instalacji jest wyłączony. [Pełne zasady z przykładami](https://github.com/agrestbobo/ha-mesh-radio-chat/blob/main/docs/bot.md)

## Bot odpowiada

Główny wyłącznik. Zielona kropka: bot działa, a pod nazwą jest liczba działających reguł. Pomarańczowa: włączony, ale żadna reguła nie działa. Szara: wyłączony, nic nie nadaje, a reguły zostają.

## Tryb: Tylko odpowiada, Steruje ostrożnie, Steruje bez ograniczeń {#bot.may}

- **Tylko odpowiada:** odpisuje na słowa, niczym nie steruje.
- **Steruje ostrożnie:** światła, sceny, ogrzewanie i podobne. Bramy i rolety tylko z kodem i na kanale z tajnym kluczem. Zamki i alarm są niedostępne.
- **Steruje bez ograniczeń:** wszystko, a przy ryzykownych rzeczach pyta o zgodę.

Reguły, które nie pasują do nowego trybu, wyłączą się, ale nie znikną.

## Dodaj regułę

**Gotowa: odpowiedź na test**, **Pusta reguła** i **Przykład: włącz światło** zaczynają nową regułę. Nic nie działa, dopóki jej nie zapiszesz i nie włączysz.

## Reguła {#bot.rule}

Reguły są na liście po lewej, a otwarta po prawej. Zielona kropka: reguła włączona, szara: wyłączona, pomarańczowa: wymaga uwagi. Włącznik przy nazwie otwartej reguły działa od razu, bez „Zapisz regułę”.

### Gdzie słucha

Kanały, na których reguła działa, i wiadomości prywatne. Przy sterowaniu nie ma tu kanałów publicznych, bo tam pisać może każdy.

**Public** wymaga osobnej zgody. Bot odezwie się tam najwyżej raz na 5 minut na regułę.

### Od kogo prywatnie

Lista to osoby zapisane w węźle, zaznaczone są na początku. Bez zaznaczenia odpowiedź może dostać każdy, kto napisze prywatnie, ale sterować nie może nikt. Liczy się klucz urządzenia, a nie nazwa. Zgubione urządzenie trzeba odznaczyć.

### Kiedy reaguje i Na co reaguje

Frazy po przecinku, wystarczy jedna. Liczą się polskie litery, a nie liczy się wielkość liter i znak na końcu. Polecenie sterujące musi być całą wiadomością.

### Co robi, Czynność i Wypróbuj teraz

Wybierasz urządzenie, scenę, skrypt albo automatyzację i to, co ma zrobić. **Wypróbuj teraz** wykona to naprawdę, ale nic nie nada w radio. Przy skrypcie i automatyzacji zobaczysz ostrzeżenie, gdy w środku jest zamek, alarm albo brama, i gdy nie da się tego sprawdzić. Decyzja należy do Ciebie.

### Kod

Własny, 4–8 cyfr, dopisywany na końcu polecenia. Widzą go wszyscy na kanale, więc nie używaj PIN-u do alarmu ani telefonu. Po kilku złych kodach w ciągu godziny reguła milknie, liczbę ustawisz w Limitach. **Usuń kod** zdejmuje go z reguły.

### Sprawdź skutek

Bot poczeka, aż wybrana encja pokaże oczekiwany stan, np. czujnik otwarcia bramy, i dopiero odpowie „potwierdzone”. „Nic nie rób, jeśli stan już się zgadza” chroni bramę na jeden przycisk przed zamknięciem otwartej.

### Odpowiedź i wstawki

Przyciski z plusem wstawiają do tekstu nadawcę, godzinę, hopy, trasę, SNR albo odległość. W „+ stan z Home Assistanta” wybierasz encję, a **Wstaw stan** dokłada jej stan. Poniżej widać podgląd i długość. Za długą odpowiedź bot sam skraca.

### Limity tej reguły

- **Odpowiadaj do:** ilu hopów. Wyżej: odpowie też dalekim nadawcom.
- **Czekaj losowo do:** żeby nie nadać razem z innym botem.
- **Przerwa między odpowiedziami** i **Najwięcej na dobę:** osobno na każdym kanale.
- **Ta sama osoba najwcześniej po:** 0 oznacza bez czekania.
- **Najdłuższa odpowiedź:** krótsza ma większą szansę dojść.
- **Złe kody na godzinę** (gdy reguła steruje)**:** po tylu reguła milknie na godzinę, także dla dobrego kodu. Od 3 do 10, na start 5. Liczą się próby od wszystkich, także pod zmienioną nazwą.

### Odpowiada z węzła

Widać przy kilku węzłach. Na start odpowiada ten, który usłyszał pytanie.

### Zapisz regułę, Powiel regułę, Usuń regułę

Zapisanie od razu działa na żywo. Powielenie tworzy kopię bez kodu i bez zgód na ryzyko. Usunięcie pyta o potwierdzenie i nie da się go cofnąć.

## Nie odpowiadaj nadawcom z tekstem w nazwie {#bot.skip}

Chroni przed dwoma botami, które odpowiadałyby sobie bez końca. Bot pomija też wiadomości zaczynające się od 🤖.

## Powiadom o sterowaniu {#bot.notify}

Gdy ktoś steruje domem przez radio, administratorzy dostają osobne powiadomienie: kto, co i z jakim skutkiem. Przychodzi zamiast zwykłego powiadomienia o tej wiadomości. Przychodzi też ostrzeżenie, gdy reguła zamilknie po złych kodach i gdy bot odrzuci polecenie, bo do początku klucza uprawnionej osoby pasuje ktoś jeszcze. Na początku włączone.

## Dziennik i Wyczyść dziennik {#bot.keep}

Co bot zrobił, a czego nie i dlaczego. Filtrujesz według reguły i wyniku, a „Cały dziennik tej reguły” w regule otwiera go od razu przefiltrowany. Wyczyszczenie usuwa wpisy, ale limity reguł liczą się dalej.

# Węzły {#node} {admin}
> stan, kontakty, trasa, moc, kopia, ruch w sieci

## Kafelek węzła i Dodaj węzeł

Kafelek pokazuje, na którym węźle jesteś. Wszystko w ramce pod nim dotyczy tego węzła, także w podzakładce **Ruch w sieci**.

Zielona kropka: węzeł działa i nic nie czeka. Czerwona: nie jest połączony albo ma coś do zrobienia, a co, mówi opis pod nazwą. Tak samo jest przy przekaźnikach.

**+ Dodaj węzeł** pokazuje dwa kroki z przyciskami: **Otwórz MeshCore**, **Otwórz Meshtastic** albo **Otwórz MeshCom**, gdzie dodajesz węzeł do Home Assistanta, i **Otwórz integrację czatu**, gdzie zaznaczasz go w „Zmień konfigurację”.

## Stan i zegar {#node.state}

### Jest nowe firmware, Pomiń tę wersję

Ramka i pomarańczowa kropka przy zakładce, gdy węzeł albo przekaźnik ma starsze firmware niż najnowsze. „Co nowego” otwiera opis wydania. **Pomiń tę wersję** chowa ramkę do następnej, tak samo jak w Home Assistancie. Czat niczego nie wgrywa.

### Ustaw zegar

Wpisuje do węzła czas z Home Assistanta. Od niego zależą godziny wysłania u odbiorców.

### Wyślij advert

Ogłasza Twój węzeł w sieci. Wystarczy raz na jakiś czas.

:: Nadaje w radiu: tak

### Restart węzła

Uruchamia węzeł ponownie. Przez kilkanaście sekund czat jest niepołączony, a wiadomości z tego czasu mogą przepaść.

### Węzeł ma baterię

To samo dla węzła podłączonego do Home Assistanta. Wyłącz, gdy działa tylko z zasilacza: z kafelka, z karty na dashboardzie i z pomiarów znikną procenty baterii.

:: Nadaje w radiu: nie

### Kopiuj link do węzła

Link zaczynający się od `meshcore://`. Kto otworzy go w aplikacji MeshCore, doda Twój węzeł do kontaktów. Gdy podajesz pozycję w advertach, jest też w linku.

## Kontakty {#node.contacts}

### Nowy, Schowaj

Osoba, którą węzeł właśnie usłyszał po raz pierwszy, przez 15 minut jest nad listą, z przyciskiem Dodaj. **Schowaj** ją stąd usuwa. Zostaje na liście „Usłyszane”.

### Zapisane i Usłyszane

„Zapisane” są w pamięci węzła. „Usłyszane” węzeł tylko słyszał w eterze. Filtry i kolejność dotyczą otwartej listy. „Słyszany” przy przekaźniku to jego ostatni advert albo pakiet, który podał dalej, zależnie od tego, co było później.

### Sortuj

Ostatnio słyszane, najdawniej słyszane, według nazwy albo najbliższe. Każda z dwóch list pamięta swoją kolejność.

### Dodaj

Zapisuje usłyszanego w węźle.

### Szczegóły (strzałka)

Pokazuje klucz i przyciski: „Sprawdź trasę” przy przekaźniku, „Pokaż na mapie”, gdy podaje położenie, i „Usuń kontakt” przy zapisanym.

### Pokaż sąsiadom i Kopiuj link

Dwa sposoby, żeby ktoś dostał zapisany kontakt. **Pokaż sąsiadom** nadaje jego ogłoszenie do tych, którzy słyszą Cię wprost. **Kopiuj link** daje tekst do wklejenia w dowolnej wiadomości, bez radia.

:: Nadaje w radiu: tylko „Pokaż sąsiadom”

### Porządki: Niesłyszane od i Zaznacz

Rozwija się pod listą zapisanych. Zaznacza przekaźniki i inne urządzenia, których nie słychać od wybranego czasu. Osób nie zaznacza, a przekaźników dodanych w MeshCore nie da się wybrać.

### Usuń zaznaczone

Kasuje wybrane kontakty z węzła, po potwierdzeniu. Historia rozmów zostaje.

:: Cofnięcie: dodaj ponownie, gdy węzeł ich usłyszy

### Dodawaj usłyszane kontakty same

- **Wszystkie:** węzeł zapisuje każdego, kogo usłyszy.
- **Tylko osoby:** lista nie zapełnia się przekaźnikami, a ich nazwy w trasach dalej widać.
- **Wybrane rodzaje:** osobno zaznaczasz osoby, przekaźniki, pokoje i czujniki.
- **Żadnych:** dodajesz ręcznie, a usunięci nie wracają sami.

## Pomiary {#node.measures relay.measures mt.measures cm.measures}

Płytki w grupach: zasilanie, radio, ruch, praca, a przy podłączonym czujniku także otoczenie. Dotknięcie otwiera wykres z doby, 7 dni, 30 dni albo roku. Pionowa kreska to ponowne uruchomienie.

Dane zapisuje Home Assistant z encji integracji MeshCore, czat o nic dodatkowo nie pyta. Gdy czegoś brakuje, sprawdź, czy encja nie jest wyłączona. Przy przekaźniku pomiary przychodzą tak często, jak ustawisz „Telemetry Refresh Rate” w integracji MeshCore.

- **Odebrane i nadane:** na godzinę albo na minutę, więc restart nie psuje wykresu.
- **Uszkodzone:** jaka część pakietów przyszła nieczytelna.
- **Zajęty nadawaniem:** w Europie na zwykłej częstotliwości MeshCore wolno najwyżej 10% czasu.

## Siła odbioru {#node.signal}

Wykres SNR najczęściej słyszanych przekaźników z 24 godzin, 3 albo 7 dni, tak jak słyszy je Twój węzeł. Im wyżej, tym lepiej. Doba jest dokładna do 15 minut, dłuższe okresy do godziny. Najedź albo dotknij, a zobaczysz wartości z tej chwili.

Przerwa w linii znaczy, że nic od tego przekaźnika nie przyszło. Pod wykresem jest wtedy „ostatnio słyszany”.

**Szum tła** pod spodem pokazuje, dlaczego przekaźniki znikają: im niżej, tym ciszej i tym słabsze stacje słychać. Skok w górę to zwykle zakłócenie z bliska: telewizor, zasilacz, lampa LED. Pomaga odsunięcie anteny o 2–3 metry.

## Kto jest w pobliżu {#node.near}

**Zapytaj okolicę:** węzeł pyta, które przekaźniki i serwery pokojów słyszą go wprost, i przez kilkanaście sekund zbiera odpowiedzi. „Słyszymy go” i „słyszy nas” to siła w obie strony. Gdy druga jest dużo słabsza, kłopot jest z nadawaniem, a nie z odbiorem.

Przekaźnik z wyłączonym przekazywaniem nie odpowie, zwykły węzeł też nie. Pytać można raz na minutę.

:: Nadaje w radiu: tak, jedno krótkie pytanie

## Sprawdź trasę {#node.route}

Znajdź przekaźnik po nazwie albo początku klucza i kliknij go na liście, albo użyj „Sprawdź trasę” przy nim w Kontaktach. Wynik pokazuje się pod listą. Pakiet idzie do niego i wraca tą samą drogą. Widać SNR każdego odcinka i najsłabszy z nich. SNR podaje ten, kto odebrał.

:: Nadaje w radiu: tak, najwyżej raz na 30 sekund

### Automatycznie

Od razu widać **zapamiętaną drogę** i skąd czat ją zna: z węzła albo z pakietu, który niedawno słyszał. Samo pokazanie niczego nie nadaje. Pakiet pójdzie dokładnie tą drogą. Gdy czat drogi nie zna, napisze o tym, a przekaźnik, do którego masz hasło, może o nią zapytać.

### Zmień tę drogę

Przenosi zapamiętaną drogę do „Wybieram sam”. Możesz tam dodać lub usunąć przekaźnik.

### Wybieram sam

Układasz kolejność przekaźników od swojego węzła do celu. Pod polem szukania klikasz kolejne. Bez żadnego pakiet idzie prosto do celu. **Usuń z trasy** wyjmuje przekaźnik.

### Kopiuj wynik

Kopiuje odcinki i ich SNR jako tekst, np. do wysłania opiekunowi przekaźnika.

### Pakiet nie wrócił

Któryś odcinek jest za słaby, przekaźnik nie przekazał próby albo skrót jego klucza ma też ktoś inny. Spróbuj jeszcze raz albo inną drogą.

## Próba zasięgu {#node.trial}

### Zacznij próbę

Wysyła kilka krótkich wiadomości na wybrany kanał i liczy, które przekaźniki je powtórzyły. Zrób próbę przed zmianą anteny i po niej, a potem porównaj. Na Public się nie da.

:: Kto zobaczy: każdy na wybranym kanale
:: Nadaje w radiu: tak, tyle razy, ile ustawisz

### Przerwij

Zatrzymuje próbę. Wynik do tej chwili zostaje.

## Moc i antena {#node.power}

Suwak „Moc nadawania” ustawia moc w węźle. Pod suwakiem czat liczy moc promieniowaną z anteną i mówi, czy mieści się w limicie. Do rachunku wpisz niżej urządzenie, zysk anteny i kabel. Gdy moc jest za duża, czat podaje, jaką ustawić.

## Kanały i regiony {#node.channels}

Każdy węzeł ma własną listę kanałów i własne regiony. Zmiana dotyczy węzła wybranego na górze.

### Region

Wiadomość z regionem przekazują dalej tylko przekaźniki, które mają go ustawiony. Zły region oznacza, że może nigdzie nie dotrzeć. **Region dla nowych kanałów** dotyczy tych, które nie mają własnego.

### Nowy kanał: Publiczny (#)

Klucz wynika z nazwy, więc taki kanał czyta każdy, kto ją zna. Małe litery bez polskich znaków, cyfry i myślniki. „Dodaj” działa dopiero, gdy nazwa jest poprawna.

### Nowy kanał: Prywatny (z kluczem)

Klucz weź z aplikacji MeshCore od osoby, która ma ten kanał. Trafia prosto do węzła: czat go nie zapisuje, nie pokazuje i nie zostawia w zdarzeniach Home Assistanta. Licznik pod polem pokazuje, ile z 32 znaków jest wpisanych i który znak jest niedozwolony. Nazwa ma do 31 bajtów, polska litera zajmuje 2.

### Usuń kanał z węzła

Kanał znika z tego węzła. Gdy masz go też w innym, rozmowa i dostęp kont zostają, chyba że zaznaczysz „Także w pozostałych węzłach”. Gdy nie ma go już nigdzie, konta tracą do niego dostęp. Historia zostaje, chyba że zaznaczysz „Usuń też historię rozmowy”.

:: Kto zobaczy: znika dla wszystkich kont
:: Cofnięcie: kanał z # dodasz od nowa. Prywatnego bez klucza nie odzyskasz

## Nazwa i pozycja {#node.position}

### Nazwa

Zmienia nazwę, pod którą widzą Cię inni. Encje w Home Assistancie zachowają starą.

:: Kto zobaczy: cała sieć, po następnym ogłoszeniu

### Zapisz pozycję, Wstaw z Home Assistanta

Mapka pokazuje zapisaną pozycję. Przesuń na niej znacznik, wpisz współrzędne albo użyj „Wstaw z Home Assistanta”. Zmianę zapisuje dopiero „Zapisz pozycję”, a do tego czasu widać napis „Niezapisana zmiana”. Tak samo ustawisz pozycję przekaźnika. Od pozycji zależą odległości w czacie.

### Podawaj pozycję w advertach

Włączone: każdy w sieci zobaczy na mapie, gdzie jest węzeł. Wyłączone: pozycja zostaje w węźle, a czat nie pokaże odległości, bo mogłyby ją zdradzić.

## Zaawansowane {#node.advanced}

Ustawienia, które rzadko się zmienia: skrót trasy (`path.hash.mode`), podwójne potwierdzenia (`multi.acks`), domyślny region (`default scope`), telemetria i parametry radia (`radio`). Szara nazwa w nawiasie to oryginalna nazwa z MeshCore, taka jak w poradnikach.

**Telemetria** mówi, kto może przez radio zapytać węzeł o baterię, położenie i czujniki. Położenie zdradza, gdzie jesteś.

**Domyślny region węzła** dostają adverty, wiadomości prywatne i kanały, którym nie ustawisz regionu w „Kanały i regiony”. Gdy go wpiszesz, przekaźniki bez tego regionu ich nie podadzą, więc wpisz taki, którego używa Twoja okolica.

### Wypróbuj na 10 minut i Wróć teraz

Zmienia parametry radia tylko na chwilę. Węzeł słyszy wtedy inną sieć, a z obecnej nic nie dochodzi, także ostrzeżenia. Po 10 minutach czat sam przywraca poprzednie parametry, także po ponownym uruchomieniu Home Assistanta. „Wróć teraz” kończy próbę wcześniej.

### Zapisz na stałe

Pyta dwa razy i każe wpisać nazwę węzła. Zmianę cofniesz w tym samym miejscu, bo Home Assistant łączy się z węzłem bez radia.

## Zestawy ustawień {#node.sets}

Zapis ustawień pod własną nazwą, np. „Dom” i „Maszt”. Do 10 na każde urządzenie. W zestawie są też dane anteny z kalkulatora mocy, a parametry radia tylko do podglądu. Kluczy, haseł, kanałów i kontaktów nie ma, więc zestaw nie zastępuje kopii węzła.

### Porównaj i Przywróć

„Porównaj” pokazuje, co się różni. „Przywróć” wysyła tylko te różnice, które zostawisz zaznaczone. Przedtem zapisuje obecne ustawienia jako „Przed zmianą”, więc zawsze możesz wrócić.

### Więcej: Zmień nazwę i Usuń

Zmiana nazwy wpisu z dziennika robi z niego zwykły zestaw, więc zostaje na stałe.

### Dziennik zmian

Kto, kiedy i co zmienił z czatu, z wartością przed i po. Z każdego wpisu można wrócić do stanu sprzed zmiany. Kilka zmian jednej osoby w ciągu 10 minut to jeden wpis, a zostaje 10 ostatnich. Haseł i kluczy nie widać, jest tylko informacja, że je zmieniono. Zmian zrobionych w aplikacji albo przez kabel czat nie zna.

Dziennik działa tak samo w każdej sieci, także dla przekaźników i węzłów zdalnych. Niczego nie nadaje.

## Kopia węzła {#node.copy}

### Przypominaj o kopii

Wyłącza przypomnienie i czerwoną kropkę przy nazwie zakładki i na kafelku.

### Zrobiłem kopię dzisiaj

Zapisuje datę kopii, którą zrobiłeś w aplikacji MeshCore. Sam czat kopii nie robi. Od tej daty pilnuje, czy coś się zmieniło, np. doszedł kanał.

## Pilnowanie węzła i powiadomienia {#node.missing}

Ile minut czekać, zanim telefon dostanie wiadomość, że węzeł nie działa.

Czas liczy się od ostatniego znaku życia. Gdy węzeł milczy ponad minutę, czat sam pyta go przez sieć domową, czy działa. Po dwóch pytaniach bez odpowiedzi pokazuje go jako niedostępny i nie wysyła przez niego wiadomości. Integracja MeshCore potrafi zauważyć brak zasilania dopiero po wielu minutach.

## Ruch w sieci

Opisuje to, co słyszy węzeł wybrany kafelkiem, a nie całą sieć. Niczego nie nadaje.

### Co pokazać

Cała sieć albo jeden przekaźnik: ile pakietów przez niego przeszło, od kogo je dostaje i komu podaje. Przy Twoim przekaźniku są też jego własne liczniki.

### Czy jest tłok {#traffic.crowd}

Zajętość eteru teraz i na wykresie z doby, tygodnia lub miesiąca. **Powiadom, gdy zrobi się tłok** wysyła wiadomość administratorom, najwyżej raz na 6 godzin.

### Co zajmuje eter {#traffic.kinds}

Ile czasu zabierają kanały, ogłoszenia, odpytywanie i wiadomości prywatne.

### Rankingi {#traffic.ranks}

Kto najwięcej zajmuje eter, najczęściej się ogłasza, najwięcej odpytuje, które kanały są najruchliwsze i skąd dokąd idą wiadomości. Wysoko bywa też dobrze położony przekaźnik, więc to nie lista winnych.

### Na żywo i Zatrzymaj {#traffic.feed}

Ostatnie pakiety, bez treści wiadomości. „Zatrzymaj” zatrzymuje samą listę, a statystyki liczą się dalej.

### Warto sprawdzić {#traffic.check}

Złe zegary, takie same skróty, zbyt częste ogłoszenia, nowi i zamilkli.

### Dla opiekunów przekaźników

W tym samym dziale, pod listą rzeczy do sprawdzenia. **Kopiuj raport dla adminów** kopiuje zestawienie do schowka. **Przygotuj krótką wiadomość** wpisuje skrót do pola w wybranej rozmowie, a wysyłasz go sam.

### Dwa węzły {#traffic.pair}

Widać przy kilku węzłach: ile z tego, co słyszy ten węzeł, słyszą też pozostałe.

### Pokaż mapę ruchu {#traffic.again}

Rysuje na mapie, jak pakiety wędrowały w wybranej godzinie, do doby wstecz. **Odtwarzaj** pokazuje je po kolei.

### Rekordy zasięgu {#traffic.best}

Pięć najdłuższych dróg wiadomości: dziś, w tym miesiącu i w ogóle. Każdy nadawca ma na liście jedno miejsce, ze swoim najlepszym wynikiem. Każdy węzeł ma własne rekordy, a przełączniki i wybór kanałów są wspólne. **Wyczyść rekordy** zaczyna liczenie tego węzła od nowa i nie da się tego cofnąć.

# Węzeł Meshtastic {#mt} {admin}

Widać go w zakładce **Węzły**, gdy dodasz węzeł z integracji Meshtastic.

## Zapisz w węźle i Cofnij

Zmienione ustawienia zbierają się na pasku u dołu działu i są oznaczone jako „zmienione”. Do węzła idą dopiero po **Zapisz w węźle**. Węzeł może się po tym uruchomić ponownie, więc lepiej zmienić kilka rzeczy naraz. **Cofnij** porzuca niezapisane zmiany tego działu. **Zapisano** znaczy, że węzeł potwierdził.

## Stan {#mt.state}

Płytka, wersja firmware, bateria i to, jak bardzo zajęty jest kanał. Radio obsługuje jedno połączenie naraz, dlatego aplikacja w telefonie i Home Assistant mogą sobie przeszkadzać. Pomaga „TCP proxy” w opcjach integracji Meshtastic: aplikacja łączy się wtedy z Home Assistantem, a nie z węzłem.

## Węzły w sieci {#mt.nodes}

Wszystkie węzły, które radio zapamiętało. W Meshtastic nikogo nie trzeba dodawać, żeby napisać.

### Dodaj do ulubionych, Usuń z ulubionych

Ulubionych radio nie zapomina, gdy brakuje mu miejsca.

### Ignoruj, Przestań ignorować

Radio odrzuca wszystko, co przychodzi z tego węzła.

### Zapytaj o pozycję, Zapytaj o baterię

Wysyła do węzła pytanie. Odpowiedź pojawia się na liście, jeśli węzeł jest w zasięgu i ją podaje.

:: Nadaje w radiu: tak

### Zarządzaj przez radio

Dodaje węzeł jako osobny kafelek. Możesz potem zmieniać jego ustawienia bez podłączania się do niego, na przykład na maszcie. Tamten węzeł musi mieć wpisany klucz Twojego: widać go w dziale Stan nowego kafelka.

### Odczytaj z węzła

Pyta zdalny węzeł o ustawienia jednego działu. Napis „Czytam” pokazuje postęp. Czat nie pyta sam, żeby nie zajmować sieci.

:: Nadaje w radiu: tak

### Usuń z pamięci radia

Węzeł zniknie z listy i wróci, gdy radio znów go usłyszy.

## Nazwa i rola {#mt.who}

Nazwa długa jest przy wiadomościach, a krótka, do 4 znaków, na ekranach innych węzłów. Polska litera zajmuje w krótkiej nazwie dwa miejsca. Rola decyduje, jak chętnie węzeł powtarza cudze wiadomości. W domu najlepsza jest CLIENT.

### Tryb krótkofalarski

Tylko dla osób z pozwoleniem radiowym. Nazwa jest wtedy znakiem wywoławczym, a wiadomości idą bez szyfrowania.

## Kanały {#mt.channels}

Kanał to nazwa i klucz. Żeby rozmawiać, oba węzły muszą mieć jedno i drugie takie samo. Miejsc jest osiem, a pierwszy kanał jest główny i nie da się go usunąć.

### Zmień, Dodaj kanał

Po zmianie nazwy rozmowa, dostęp i powiadomienia przechodzą na nową nazwę. Gdy wszystkie miejsca są zajęte, najpierw usuń któryś kanał.

### Losuj nowy

Robi klucz, którego nikt inny nie zna. Skopiuj go przed zapisaniem i wpisz w drugim węźle, bo potem czat go nie pokaże.

### Pozycja na tym kanale

Mówi, jak dokładnie inni na tym kanale widzą Twój węzeł. Na kanale znanym wszystkim wybierz „nie podawaj” albo kilka kilometrów.

### Usuń kanał

Zwalnia miejsce razem z kluczem. Rozmowa zostaje w czacie, chyba że zaznaczysz jej skasowanie.

## Radio {#mt.radio}

Region, ustawienie radia i miejsce częstotliwości muszą być takie same jak u innych, inaczej węzły się nie słyszą. Liczba hopów mówi, ile razy wiadomość może być podana dalej: 3 wystarcza prawie zawsze, a więcej zapycha sieć.

### Wiem, zapisz

Pojawia się, gdy zmiana może odciąć węzeł od sieci albo od Home Assistanta. Powód jest na pasku, na czerwono.

## Pozycja i GPS {#mt.place}

Stałe miejsce jest dla węzła bez GPS albo takiego, który się nie rusza. To, jak dokładnie widzą je inni, ustawiasz osobno w każdym kanale.

### Wróć do GPS

Kasuje stałe miejsce z węzła.

## Bezpieczeństwo {#mt.safe}

Klucz publiczny możesz pokazać każdemu: dzięki niemu inni piszą do Ciebie prywatnie. Klucza prywatnego czat nie pokazuje ani nie zmienia. Jego kopię zrobisz w aplikacji Meshtastic.

Klucz administratora to klucz publiczny innego węzła, który może zmieniać ustawienia tego przez radio.

## Łączność {#mt.link}

Wi-Fi, kabel, Bluetooth i MQTT. Uważaj na połączenie, którym węzeł łączy się z Home Assistantem: po jego wyłączeniu zostaje aplikacja albo kabel USB.

### Skasuj

Usuwa zapisane hasło z węzła. Zapisanego hasła nie widać, można tylko wpisać nowe.

## Ekran i zasilanie {#mt.screen}

Jak długo świeci ekran i czy węzeł oszczędza prąd. Oszczędzający usypia i znika z Home Assistanta.

## Moduły {#mt.modules}

Dodatkowe funkcje firmware. Każdy moduł ma własną stronę ze wszystkimi ustawieniami. Których nie ma w firmware węzła, te się nie włączą.

### Dodaj pozycję

Kolejny wiersz na liście, na przykład pin płytki.

## Sprawdź trasę w Meshtastic {#mt.route}

Wybierz węzeł i naciśnij przycisk. Czat pokaże, kto podaje pakiet dalej, tam i z powrotem, z siłą odbioru każdego odcinka. Najsłabszy odcinek jest na dole. „Ten węzeł nie podał drogi powrotnej” oznacza starsze firmware, a węzeł bez wspólnego klucza widać jako „?”. Napis „Pytam, do minuty…” oznacza czekanie na odpowiedź.

:: Nadaje w radiu: tak

## Próba zasięgu w Meshtastic {#mt.trial}

Działa tak samo jak w MeshCore, ale radio mówi tylko, czy ktoś powtórzył wiadomość, bez nazwy i siły odbioru. Na głównym kanale bez własnego klucza próby nie da się zrobić, bo czytają go wszyscy.

## Zestawy ustawień Meshtastic {#mt.sets}

### Zapisz zestaw

Zapamiętuje obecne ustawienia pod wybraną nazwą. Haseł, kluczy i kanałów w nim nie ma.

### Porównaj, Przywróć

Porównanie pokazuje, co się różni: po lewej teraz, po prawej w zestawie. **Przywróć** przygotowuje zmiany na pasku, a do węzła idą dopiero po „Zapisz w węźle”. Niżej jest **Dziennik zmian**: kto, kiedy i co zmienił, z wartością przed i po. Działa jak przy węźle MeshCore.

## Obsługa węzła {#mt.service}

### Odczytaj ustawienia ponownie

Przydaje się, gdy ktoś zmienił coś w aplikacji. W radiu nic nie nadaje.

### Przestań zarządzać

Usuwa kafelek zdalnego węzła. W samym węźle nic się nie zmienia.

### Restart węzła

Węzeł znika na kilkanaście sekund. Niczego nie kasuje.

### Wyłącz węzeł

Włączysz go tylko przyciskiem na płytce albo odłączając zasilanie.

### Zapomnij znane węzły

Lista węzłów w radiu zaczyna się od nowa. Rozmowy w czacie zostają.

### Ustawienia fabryczne

Kasuje ustawienia, kanały i klucze kanałów. Nie da się tego cofnąć.

# Węzeł MeshCom {#cm} {admin}

Widać go w zakładce **Węzły**, gdy dodasz węzeł z integracji MeshCom. To sieć krótkofalarska: potrzebna jest licencja i własny znak. Nic nie jest szyfrowane, także wiadomości prywatne.

Nadawaniem kieruje integracja MeshCom: ma wyłącznik, listę kont, które mogą nadawać, i limit jednej wiadomości na 30 sekund. Czat czeka na swoją kolej i nie omija tych zasad.

## Stan MeshCom {#cm.state}

Płytka, firmware, bateria i to, czy węzeł łączy się z serwerem. Firmware MeshCom ma termin ważności: gdy zbliża się koniec, dział ostrzega.

## Stacje {#cm.nodes}

Kogo słyszał węzeł, z jaką siłą i przez kogo szła droga. Żeby napisać prywatnie, użyj **+** na liście rozmów.

## Znak i opis {#cm.who}

Imię, opis i symbol, które inni widzą na mapie. Sam znak zmienisz na stronie węzła.

## Grupy {#cm.groups}

Węzeł słucha najwyżej sześciu grup. Każda to osobna rozmowa w czacie, a nowa pojawia się zaraz po zapisie. Obok zawsze jest rozmowa „Wszyscy”.

## Radio MeshCom {#cm.radio}

Kraj i pasmo muszą być takie same jak w reszcie sieci. Największą moc zna tylko płytka, więc za dużą węzeł odrzuci, a na pasku zostanie to, czego nie przyjął.

## Bramka {#cm.gate}

Przekazuje wiadomości między radiem a serwerem MeshCom. Węzeł nadaje wtedy także wiadomości z internetu, pod Twoim znakiem.

## Pozycja MeshCom {#cm.place}

Pozycję czyta każdy, także na mapie w internecie. **Dokładność wysyłanej pozycji** ją zaokrągla.

## Łączność MeshCom {#cm.link}

Wi-Fi, adresy i to, czym węzeł łączy się z Home Assistantem. Zła zmiana go odetnie, dlatego czat ostrzega. Nazwy sieci i hasła Wi-Fi czat nie odczytuje: wpisz je tylko wtedy, gdy chcesz je zmienić.

## Bezpieczeństwo MeshCom {#cm.safe}

Zgoda na zarządzanie węzłem z innego węzła, przez radio i z hasłem. Hasła ustawisz na stronie węzła, a potem wpisz je w integracji MeshCom.

## Ekran i zasilanie MeshCom {#cm.screen}

Ekran, diody, przycisk, strefa czasowa i oszczędzanie energii.

## Moduły MeshCom {#cm.modules}

Czujniki, wiatromierz, wejście analogowe, brzęczyk, skrzynka na wiadomości, własna telemetria, pogoda w APRS-IS i planowana aktualizacja. Widać tylko to, co ten węzeł potrafi.

## Obsługa węzła MeshCom {#cm.service}

### Wyślij pozycję

Nadaje pozycję raz, od razu.

:: Nadaje w radiu: tak

## Zestawy i dziennik MeshCom {#cm.sets}

Działają jak przy węźle Meshtastic.

## Zdalny węzeł MeshCom {#cm.far}

Kafelek „zdalny” mają węzły, które dodasz do zarządzania w integracji MeshCom: **Ustawienia → Urządzenia oraz usługi → MeshCom**. Czat nic nie pyta sam. Jedno „Odczytaj z węzła” daje wszystkie ustawienia, a każda zmiana to osobne polecenie, co najmniej 10 sekund. Gdy węzeł nie odpowie, zmiana mogła się udać, więc odczytaj go jeszcze raz.

:: Nadaje w radiu: tak

# Przekaźniki {#relays} {admin}
> zarządzanie, baza i mapa

## Moje przekaźniki

Przekaźniki, którymi zarządzasz. Tylko te, które dodasz w integracji MeshCore przez „Add Repeater Station”. Hasło zostaje tam, czat go nie zna.

Czerwona kropka przy nazwie zakładki: któryś z nich nie odpowiada albo czeka na kopię klucza.

### Dodaj przekaźnik

**+ Dodaj przekaźnik** obok kafelków prowadzi do integracji MeshCore. Tam wybierasz przekaźnik i wpisujesz jego hasło. Po powrocie do czatu pojawi się sam jako kafelek.

### Słyszy bezpośrednio {#relay.near}

Przekaźniki, które Twój przekaźnik słyszy wprost, i jak mocno. Lista powstaje z ich ogłoszeń, więc po restarcie albo zmianie anteny jest pusta i zapełnia się przez kilka godzin.

**Szukaj sąsiadów** zapełnia ją od razu: przekaźnik pyta, kto go słyszy, przez minutę zbiera odpowiedzi, a czat sam odczytuje listę i zaznacza nowych. Nowe szukanie jest możliwe po dwóch minutach, bo sąsiedzi odpowiadają tylko kilka razy. Potrzebne firmware 1.14 lub nowsze.

**Usuń** przy nazwie kasuje wpis z listy, np. po kimś, kogo już nie ma. Wróci, gdy przekaźnik znów go usłyszy.

:: Nadaje w radiu: tak

### Zasilanie i płytka {#relay.device}

Skąd przekaźnik ma prąd, dlaczego ostatnio się uruchomił, z jakim napięciem, jaka to płytka i wersja bootloadera. „Włączenie prądu” zwykle znaczy, że wcześniej go zabrakło, a „zawiesił się” to nie wina zasilania. Czego płytka nie podaje, tego nie widać.

- **Odczytaj czujniki:** napięcie, temperatura płytki i podłączone czujniki, od razu, bez czekania na integrację MeshCore.
- **Popraw pomiar:** wpisz napięcie baterii z miernika, a czat przeliczy mnożnik (`adc.multiplier`). Od tego pomiaru zależy też ochrona baterii. **Wróć do fabrycznego** cofa zmianę.
- **GPS włączony** i **Weź pozycję z GPS:** tylko na płytkach z GPS.
- **Wyzeruj liczniki:** odebrane, nadane i czas nadawania zaczynają się od zera.

:: Nadaje w radiu: tak

### Przekaźnik ma baterię

Domyślnie włączone. Wyłącz, gdy przekaźnik działa tylko z zasilacza, np. na maszcie z przewodem. Zamiast „Bateria” zobaczysz „Napięcie zasilania”, znikną procenty i poprawianie pomiaru, a czat nie powiadomi o słabej baterii. Czat nie wykryje tego sam, bo przekaźnik podaje tylko napięcie, a ładowarka bez baterii daje około 4,2 V. Ustawiasz to osobno dla każdego przekaźnika.

:: Nadaje w radiu: nie

### Włącz tryb aktualizacji

Przekaźnik czeka wtedy na nowe firmware przez Bluetooth albo Wi-Fi, zależnie od płytki. Plik wgrywasz telefonem, stojąc obok. Nie używaj tego z daleka, bo po nieudanym wgraniu trzeba podejść z kablem. Restart przekaźnika wyłącza ten tryb.

:: Cofnięcie: restart przekaźnika

### Kto ma dostęp {#relay.access}

Węzły, które zalogowały się hasłem, i ich prawa: administrator, odczyt i zapis albo tylko odczyt. **Odbierz** usuwa węzeł z listy. Swojego nie usuniesz, bo czat straciłby przekaźnik. Kto zna hasło, zaloguje się znowu, więc zmień też hasło w aplikacji MeshCore i w integracji.

:: Nadaje w radiu: tak

### Kropki przy działach

Zielona: w porządku. Pomarańczowa: do sprawdzenia, np. przekazywanie jest wyłączone. Czerwona: nie działa. Szara: nie wiadomo, bo dział nie był odczytany albo przekaźnik milczy.

### Łącz się przez

Widać przy kilku węzłach. Wybierasz węzeł, który rozmawia z przekaźnikiem: przez niego idą odczyty, zmiany, zestawy, zegar i pilnowanie. Przy każdym widać drogę. Najlepszy jest zwykle ten, który słyszy przekaźnik wprost. Węzeł bez hasła jest wyszarzony, dodaj przy nim przekaźnik w integracji MeshCore.

Przekaźnik dodany w kilku węzłach ma jeden kafelek. Ostatnie odczyty i zestawy zostają po zmianie, a wykresy pokazują historię zebraną przez wybrany węzeł. Gdy węzeł nie działa, czat to napisze i zaproponuje inny, ale sam go nie zmieni.

:: Nadaje w radiu: nie

### Skasuj drogę

Węzeł pamięta, przez które przekaźniki iść do Twojego. Gdy przestawisz przekaźnik, pyta dalej starą drogą i nie dostaje odpowiedzi. Po skasowaniu następne pytanie idzie wszystkimi drogami, a węzeł zapamiętuje tę, która zadziałała.

:: Nadaje w radiu: nie, dopiero następne pytanie

### Użyj tej drogi

„Tędy przyszło ostatnie ogłoszenie” pokazuje, przez które przekaźniki dotarł advert Twojego przekaźnika. Przycisk zapisuje tę drogę w węźle, w odwrotnej kolejności. W drugą stronę radio bywa słabsze, więc gdy nie zadziała, użyj „Skasuj drogę”.

:: Nadaje w radiu: nie, dopiero następne pytanie

### Działa, ale nie odpowiada

Pomarańczowa ramka: czat słyszał ogłoszenie przekaźnika w ciągu ostatnich 12 godzin, ale pytania zostają bez odpowiedzi. Zwykle winna jest stara droga. Czerwona ramka „Nie odpowiada” pojawia się dopiero, gdy nie ma ani odpowiedzi, ani ogłoszeń.

### Odczytaj i Odczytaj ponownie {#relay.state}

Pyta przekaźnik o stan, sąsiadów albo ustawienia. Każde ustawienie to osobne pytanie przez radio, więc odczyt może trwać kilka minut. Każdy dział czyta tylko swoje.

Pytanie bez odpowiedzi czat powtarza, razem najwyżej trzy razy. Gdy mimo to czegoś brakuje, widać, czego, a **Dokończ** pyta tylko o to.

:: Nadaje w radiu: tak

### Nazwa, moc i pozycja oraz Przekazywanie i adverty {#relay.basic relay.forward}

Nazwa (`name`), moc (`tx`), pozycja (`lat`, `lon`), pozycja w advertach (`advert.loc`), przekazywanie (`repeat`), ogłoszenia (`flood.advert.interval`, `advert.interval`), limity hopów (`flood.max`, `flood.max.unscoped`), skrót trasy (`path.hash.mode`) i wykrywanie pętli (`loop.detect`). Po każdej zmianie czat odczytuje wartość z przekaźnika i dopiero wtedy pisze „Potwierdzone”.

- **Adverty:** co ile przekaźnik sam ogłasza się w całej sieci i osobno sąsiadom.
- **Przekazuj wiadomości do hopów:** pakietów po większej liczbie skoków już nie powtarza. „Bez regionu” to osobny limit dla wiadomości bez regionu.

**Przekazywanie: Wyłącz** sprawia, że przekaźnik nikomu nie pomaga, choć nadal odpowiada. **Włącz** to przywraca.

:: Nadaje w radiu: tak

### Zaawansowane ustawienia przekaźnika {#relay.advanced}

Wszystko, co można zmienić, poza hasłami, kluczem prywatnym, kasowaniem pamięci i wyłączeniem zasilania. Przy każdym jest wartość fabryczna. Czego ta płytka nie ma, tego nie widać.

- **Limit czasu nadawania** (`dutycycle`)**:** fabrycznie 50%, a w Europie na zwykłej częstotliwości MeshCore wolno 10%. Ustaw 10%, zanim przekaźnik trafi na maszt.
- **Czulszy odbiór** (`radio.rxgain`) i **wzmacniacze na płytce** (`radio.fem.rxgain`, `radio.fem.txgain`).
- **Sprawdzaj, czy kanał jest wolny** (`cad`) i **próg zakłóceń** (`int.thresh`)**:** mniej zderzeń pakietów.
- **Zerowanie czułości co** (`agc.reset.interval`)**:** gdy przekaźnik głuchnie po silnym sygnale.
- **Cudze adverty: do hopów** (`flood.max.advert`).
- **Opóźnienia** (`txdelay`, `direct.txdelay`, `rxdelay`)**:** gdy kilka przekaźników słyszy to samo, nie nadają naraz.
- **Podwójne potwierdzenia** (`multi.acks`), **informacja o właścicielu** (`owner.info`), **oszczędzanie energii** (`powersaving`), **region domowy i domyślny** (`region home`, `region default`).

**Parametry radia** (`radio`) mają dwa przyciski. **Wypróbuj na 10 minut** zmienia je na chwilę: przekaźnik wraca sam, po czasie albo po restarcie, także bez Home Assistanta. **Zapisz na stałe** pyta dwa razy, każe wpisać nazwę i uruchamia przekaźnik ponownie. Tej zmiany możesz nie cofnąć przez radio, bo węzeł z innymi parametrami przekaźnika nie słyszy.

:: Nadaje w radiu: tak

### Zestawy ustawień przekaźnika {#relay.sets}

Działają jak przy węźle. Przed zapisem czat odczytuje wszystkie działy, a po każdej zmianie sprawdza ją w przekaźniku. Moc zmienia się na końcu. Gdy przekaźnik w połowie zamilknie, widać, ile przyjął i czego brakuje: **Dokończ** wyśle resztę, a **Zostaw tak** kończy przywracanie.

:: Nadaje w radiu: tak

### Regiony {#relay.regions}

Włączone regiony są przekazywane dalej. „Usuń” kasuje region z przekaźnika, ale najpierw trzeba usunąć te, które w nim leżą.

Przy dodawaniu wybierz **region nadrzędny**, np. mazowieckie wewnątrz pl. Gdy wpiszesz nazwę, która już jest, region się przeniesie, a włączenie zostanie takie, jak było.

### Zegar i polecenia {#relay.clock}

- **Sprawdź zegar:** pyta o czas i pokazuje różnicę.
- **Ustaw zegar:** działa, gdy przekaźnik się spóźnia.
- **Napraw zegar:** gdy spieszy. Zeruje zegar, uruchamia przekaźnik ponownie i ustawia czas. Przez około minutę nie działa.
- **Pilnuj zegara:** czat sam ustawi zegar spóźniony o ponad 2 minuty, najwyżej raz na dobę. Po restarcie albo zaniku prądu zegar przekaźnika zwykle cofa się o lata, wtedy czat ustawia go od razu, najwyżej 6 razy na dobę. Gdy limit się skończy, dział to napisze. Tyle restartów zwykle oznacza kłopot z zasilaniem.

### Pilnowanie i powiadomienia {#relay.guard}

**Pilnuj przekaźnika:** czat co kilka godzin pyta, czy przekaźnik działa. Gdy słyszał go niedawno, nie pyta. Advert też jest znakiem życia. Po trzech pytaniach bez odpowiedzi, zadanych co 10 minut, powiadamia telefony administratorów. Przed alarmem raz kasuje zapamiętaną drogę i pyta jeszcze raz, bo przekaźnik mógł zmienić miejsce. Powie też, gdy przekaźnik wróci.

**Sprawdzaj co** ustawia, jak często, od 1 do 24 godzin. Cudze przekaźniki możesz pilnować w **Baza i mapa**. Tam czat tylko słucha, więc dowiesz się później.

**Powiadom telefon, gdy** wybierasz osobno dla każdego przekaźnika:

- **Przekaźnik zamilkł albo wrócił:** z dźwiękiem także w nocy. Pozostałe od 22 do 7 przychodzą bez dźwięku.
- **Zegara nie udało się naprawić:** gdy czat poradził sobie sam, nie przeszkadza.
- **Uruchomił się ponownie:** z liczbą restartów w ciągu doby. Częste zwykle oznaczają kłopot z zasilaniem.
- **Bateria spadła poniżej** wybranego napięcia.
- **Przekazywanie jest wyłączone:** czat sprawdza raz na dobę.

:: Nadaje w radiu: tak

### Wyślij advert i Advert do sąsiadów

Pierwszy ogłasza przekaźnik w całej sieci, drugi tylko tym, którzy słyszą go wprost.

### Zaloguj ponownie

Użyj, gdy przekaźnik przestał odpowiadać. Hasło bierze z integracji MeshCore.

### Restart przekaźnika

Uruchamia go ponownie. Przez chwilę nie przekazuje wiadomości innych.

### Mam zapisany klucz {#relay.copy}

Zapisuje datę, od której masz kopię klucza prywatnego przekaźnika. Klucz odczytasz tylko kablem USB, więc zrób to przed montażem.

## Baza i mapa

### Szukaj i Sortuj na liście przekaźników {#base.list}

Szuka po nazwie i początku klucza. Kolejność: ostatnio słyszane, najdawniej słyszane, według nazwy albo najbliższe. Na końcu są te, o których tego nie wiadomo.

### Pilnuj i Nie pilnuj {#base.guard}

Powiadomi Cię, gdy przekaźnik ucichnie na dłużej, niż ustawisz, i gdy znów się odezwie. **Dobierz** ustawia czas według tego, jak często naprawdę go słychać.

### Mapa sieci {#base.map}

Pierwszy dział na liście. Przekaźniki znane z ostatniego tygodnia. Kolor mówi, jak dobrze słychać te, które docierają wprost. „Pokaż trasy z ostatniej godziny” rysuje, kto komu podawał. „Ukryj milczące” chowa niesłyszane od doby. **Na cały ekran** powiększa mapę. Na telefonie w tym widoku przesuwasz ją palcem w każdą stronę, a w dziale tylko w bok, żeby dało się przewijać stronę.

### Pamiętaj usłyszane przekaźniki

Z tej bazy pochodzą nazwy w trasach. Po wyłączeniu czat zna tylko te, które ma teraz integracja MeshCore, i pyta, co z zebranymi: „Zostaw na później” albo „Usuń zebrane”.

### Pobieraj też z oficjalnej mapy i Pobierz teraz {#base.names}

Dokłada nazwy i położenia z map.meshcore.io dla wybranego obszaru. Pobiera około 60 MB. Położenie domu nie jest nigdzie wysyłane.

### Usuń całą bazę

Kasuje zapamiętane nazwy i położenia. Nazwy zapisane przy wiadomościach zostają, a przekaźniki znane integracji MeshCore wrócą same.

# Ustawienia {#settings} {admin}
> konta, kanały, rozmowy, historia

## Konta {#settings.accounts}

### Dostęp do kanałów

Zaznacz, co widzi dana osoba. Zmiana działa od razu.

Przy kilku sieciach kanały są pogrupowane, a przełącznik przy nazwie sieci ukrywa ją w całości, także kanały dodane później. Zaznaczenia zostają, więc po włączeniu wszystko wraca. Administrator widzi wszystkie sieci.

### Podpis

Tekst dopisywany na początku wiadomości z tego konta, np. „Anna:”. Bez niego inni nie wiedzą, kto z domowników pisze.

### Nadaje przez węzeł

Widać przy kilku węzłach. Konto z wybranym węzłem nadaje tylko przez niego. Gdy ten nie działa, wiadomość nie pójdzie innym.

### Telefon do powiadomień

Telefon z aplikacją Home Assistant, na który przyjdą wiadomości tego konta. Dopiero po wybraniu telefonu w „Mój czat” tego konta pojawią się przełączniki, o czym powiadamiać.

### Ustaw, o czym powiadamiać

Widać przy własnym koncie. Otwiera **Czat → Mój czat → Powiadomienia i dźwięk**.

### Ukryj to konto na liście

Porządkuje tylko tę listę. Uprawnienia się nie zmieniają.

## Rozmowy {#settings.talks}

### Kanał alarmowy i Wyróżniaj wiadomość przez

Wiadomości z tego kanału są na czerwono na samej górze listy, przez wybraną liczbę godzin. Każdy może też dostać z niego powiadomienie.

### Próby wysłania

Ile razy ponowić wiadomość prywatną bez potwierdzenia. Ostatnia próba idzie wszystkimi drogami. 1 oznacza bez ponawiania.

### Łącz powtórzone wiadomości

Ta sama wiadomość prywatna ponowiona w ciągu 30 minut pokaże się raz, z liczbą powtórzeń.

### Mała historia

Dla kanałów, na których dużo się dzieje. Mają osobny, mniejszy limit wiadomości i na start są wyciszone.

## Kolejka nadawania {#settings.queue}

Gdy kilka wiadomości czeka naraz, kolejka decyduje, która wyjdzie pierwsza. Zasady są takie same w każdej sieci. Dokąd idzie wiadomość, mówi ten, kto ją wysyła: Ty w rozmowie, a integracja w swoich ustawieniach.

Poza kolejką idą adverty, polecenia do przekaźników i sprawdzanie trasy.

### Teraz

Co każdy węzeł nadaje i co czeka: rodzaj, dokąd, kto wysłał i od ilu sekund. Zwykle jest pusto, bo wolny węzeł nadaje od razu. „Czekają na węzeł” pokazuje wiadomości integracji, dla których żaden węzeł teraz nie działa.

### Wycofaj

Usuwa wiadomość, która jeszcze czeka. Nadawanej nie da się cofnąć. Przy ponowieniu wiadomości prywatnej kończy następne próby.

### Ostatnio wyszły

Na dole ramki „Teraz”. Zwinięty wiersz pokazuje najnowszą wiadomość i jej wynik, a po kliknięciu rozwija się lista. Ostatnie 50 wiadomości, także po restarcie Home Assistanta, bez treści. Przy każdej widać, jak długo czekała, które przekaźniki ją powtórzyły i co się z nią stało, a gdy masz kilka węzłów, także którym wyszła:

- **powtórzona 3×:** Twój węzeł usłyszał trzy powtórzenia. Przekaźniki, których nie słyszy, się nie liczą. W niektórych sieciach liczby nie ma.
- **dostarczona:** odbiorca wiadomości prywatnej potwierdził.
- **nikt nie powtórzył** albo **bez potwierdzenia:** wyszła, ale nie wiadomo, czy ktoś ją odebrał.
- **nie wyszła:** obok jest powód.

Przycisk „Pokaż więcej” rozwija całą listę.

### Którym węzłem

Widać to, gdy w jednej sieci masz co najmniej dwa węzły. Wiadomości integracji, automatyzacji i przekazywane nadaje pierwszy z góry, który działa i ma ten kanał. Jedna wiadomość wychodzi z jednego węzła, więc nikt nie dostaje jej dwa razy. Gdy piszesz w czacie, węzeł wybierasz tam.

### Nadają na zmianę, nigdy naraz

Węzły jednej sieci używają tej samej częstotliwości, więc stojąc blisko siebie, zagłuszałyby się. Czekają więc na siebie i robią 3 sekundy przerwy. Zawieszony węzeł wstrzymuje drugi najwyżej na kilka sekund. Wyłącz, gdy stoją daleko od siebie.

### Kto pierwszy

Im wyżej, tym wcześniej. Kolejność zmieniasz strzałkami, także w trakcie czekania. Trwającego nadawania nic nie przerywa, a w jednym wierszu starsza wiadomość idzie przed nowszą.

Wiersz z napisem „nowy” dodała integracja. Stoi tam, gdzie proponuje jej autor, a Ty możesz go przesunąć.

### Dodaj do kolejki

Automatyzacje i inne integracje też mogą nadawać przez czat. Każda najpierw się zgłasza, a Ty decydujesz. Dopóki jej nie dodasz, niczego nie nada. Ostrzeżenia dla Polski i Strażnik sieci dla UniFi stają w kolejce same, bo o nadawaniu decydujesz w ich ustawieniach.

Automaty nie nadają w MeshCom, bo używałyby znaku właściciela.

### Zmień

- **Może pisać na kanałach otwartych:** Public, kanały z # i inne, które czyta każdy. Na początku wyłączone.
- **Najwięcej na godzinę:** chroni sieć przed automatyzacją, która się zapętliła.

Opis dla autorów integracji i automatyzacji jest w repozytorium, w pliku `docs/kolejka.md`.

### Usuń z kolejki

Od tej chwili ta integracja niczego nie nada przez czat. Możesz ją dodać ponownie.

## Przekazywanie między sieciami {#settings.forward}

Dział jest widoczny, gdy czat ma węzły w co najmniej dwóch sieciach. Na początku nic nie jest przekazywane.

### Dodaj przekazywanie

Wybierz kanał, z którego i na który mają iść wiadomości, a potem włącz **Przekazuj**. Druga sieć zobaczy znak pierwszej i autora, na przykład „[MC] Ala: hej”: MC to MeshCore, MT Meshtastic, CM MeshCom. Za długa wiadomość kończy się wielokropkiem.

- Wiadomość, która ma już taki znak, dalej nie idzie, więc nic nie krąży, także gdy ktoś w okolicy przekazuje tak samo.
- Nigdy nie idą dalej wiadomości prywatne, polecenia dla domu, odpowiedzi bota i próby zasięgu.
- Do MeshCom idzie tylko to, co **właściciel znaku** napisze w czacie ze swojego konta. Tam wszystko wychodzi pod jego znakiem, a autorzy z innych sieci znaków nie mają. Wiadomość wysłana z aplikacji radia się nie liczy, bo nazwę w radiu może wpisać każdy. Z MeshCom do innych sieci idzie wszystko.
- Gdy kanał z kluczem ma trafić tam, gdzie czyta każdy, trzeba to osobno potwierdzić.

Każda przekazana wiadomość zajmuje eter drugiej sieci. Nie przekazuj ruchliwych kanałów publicznych i zapytaj najpierw ich użytkowników. Limit na godzinę chroni przed zalaniem.

:: Nadaje w radiu: tak

### Usuń regułę przekazywania

Od tej chwili nic już nie idzie. Wiadomości, które przeszły, zostają.

## Historia {#settings.history}

### Trzymaj wiadomości przez i Najwięcej wiadomości

Starsze usuwają się same, tylko z Home Assistanta. Po zmniejszeniu nadmiar znika od razu i nie da się go odzyskać.

### Rozmowy bez węzła

Rozmowy, w których nic już nie napiszesz, bo nie ma węzła tej sieci albo żaden węzeł nie ma tego kanału. Trafia tu też rozmowa z własnym węzłem, prowadzona z drugiego, który odłączyłeś. Na liście czatu i w wyszukiwaniu ich nie ma.

- **Otwórz:** pokazuje rozmowę tylko do czytania.
- **Usuń:** kasuje całą historię rozmowy, a przy kanale także dostęp kont i jego ustawienia w czacie.

Gdy węzeł albo kanał wróci, rozmowa sama wraca na listę. Kanał usunięty poza czatem trafia tu po kilkunastu minutach. Sama przerwa w połączeniu z węzłem niczego tu nie przenosi. Bez takich rozmów ramki nie widać.

:: Kto zobaczy: tylko administrator, a usunięta znika dla wszystkich kont
:: Cofnięcie: nie da się

### Usunięte węzły i przekaźniki

Odczyty, zestawy ustawień, daty kopii i wybory w ustawieniach czatu dla urządzeń, których już tu nie ma. Haseł i kluczy czat nie zna. Gdy urządzenie wróci, czat z tych danych skorzysta, więc przy krótkiej przerwie zostaw je.

**Usuń** nie rusza rozmów, listy słyszanych przekaźników ani samego urządzenia. Kanały i klucze w oddawanym węźle wyczyść osobno.

:: Cofnięcie: nie da się

## Integracja {#settings.integration}

### Kopia ustawień: Przywróć

Wraca do ustawień, kont i reguł bota sprzed aktualizacji. Obecne stają się kopią, więc można do nich wrócić. Historii rozmów to nie zmienia.

### Stan integracji i Kopiuj

Ile zajmuje miejsca i pracy. „Kopiuj” przygotuje dane do zgłoszenia, bez nazw, treści i położeń.

## Przywróć domyślne

Przy suwaku wraca do zalecanej wartości, podanej pod nim. Dotyczy tylko tego jednego suwaka.

# Karty na dashboard {#cards}
> cztery karty i ich opcje

**Edytuj dashboard → Dodaj kartę** i wpisz „czat”. Karta pokazuje tylko to, do czego konto ma dostęp.

## Czat radiowy – cały czat

Lista kanałów i rozmowa, jak w menu bocznym. Możesz ustawić kanał startowy, powrót do niego po kilku minutach bez dotykania i kanały, na których wolno pisać. Dobra na tablet na ścianie. Wysokość 0 oznacza do dołu ekranu.

## Czat radiowy – nowe wiadomości

Liczba nowych i ostatnie wiadomości. **Gdy nie ma nowych** może się schować. **Dokąd prowadzi dotknięcie:** puste otwiera pełny czat, a wybrana zakładka dashboardu otworzy się od razu na właściwym kanale.

## Czat radiowy – rozmowa

Jeden kanał lub kontakt. **Pisanie** wyłączone zostawia samo czytanie.

## Czat radiowy – węzeł i radio

Stan węzła, bateria, szum i wykres siły odbioru przekaźników.

## Nie ma karty na liście

Odśwież stronę klawiszami Ctrl + F5. W aplikacji na telefonie zamknij ją i otwórz ponownie. Przy dashboardzie w pliku YAML dodaj zasób `/mesh_radio_chat_karta/karty.js`, typ `module`.

# Coś nie działa? {#trouble}
> najczęstsze kłopoty

## Nie widzę żadnego kanału

Administrator musi zaznaczyć Ci kanały w Ustawieniach czatu, w części Konta.

## Węzeł niepołączony

- Sprawdź zasilanie i Wi-Fi albo kabel węzła.
- W **Ustawienia → Urządzenia oraz usługi → MeshCore** wczytaj integrację ponownie.
- Aplikacja MeshCore połączona z tym samym węzłem może zająć połączenie. Z oprogramowaniem 1.19 lub nowszym może działać obok przez Bluetooth.

## Nikt nie powtórzył mojej wiadomości

Żaden przekaźnik nie usłyszał jej albo czat nie usłyszał powtórki. Sprawdź region kanału: zły region zatrzymuje wiadomość na pierwszym przekaźniku. Potem antenę i jej miejsce.

## Wiadomość prywatna nie dochodzi

Obie osoby muszą mieć się nawzajem w kontaktach. Wyślij swój advert i poproś o to samo.

## W trasie jest kod zamiast nazwy

Czat nie usłyszał jeszcze ogłoszenia tego przekaźnika albo skrót pasuje do kilku. Pomaga włączenie oficjalnej mapy w **Przekaźniki → Baza i mapa**.

## Nie przychodzą powiadomienia

- Administrator musi przypisać Ci telefon w Ustawieniach, w części Konta.
- W „Mój czat” sprawdź, co jest włączone. Kanały publiczne na start nie powiadamiają.
- W telefonie sprawdź, czy aplikacja Home Assistant może wysyłać powiadomienia.

## Przekaźnik nie odpowiada

1. Gdy zmienił miejsce, kliknij **Skasuj drogę**, a potem **Odczytaj ponownie**.
2. Kliknij **Zaloguj ponownie** i odczytaj jeszcze raz. Gdy hasło jest złe, przekaźnik też milczy.
3. Może być poza zasięgiem albo bez prądu. Ostatni advert widać w ramce „Nie odpowiada od”.

Zły zegar przekaźnika też blokuje polecenia.

## Skróty: hop, SNR, advert, flood

- **Hop:** jeden skok przez przekaźnik.
- **SNR:** o ile sygnał jest mocniejszy od szumu. Wyżej znaczy lepiej, a LoRa odbiera też poniżej zera. Liczba stoi zawsze przy tym, kto odebrał: „Komin → (4,5 dB) Ty”. Zwykły pakiet pozwala zmierzyć tylko ostatni odcinek, wszystkie zna „Sprawdź trasę”. Na listach i wykresach jest napisane, kto słyszy.
- **Advert:** ogłoszenie węzła, dzięki któremu inni go widzą.
- **Flood:** wysłanie wszystkimi drogami naraz.
