// Wspólne dla widoku i kart: teksty, wygląd i jedno połączenie z serwerem na całą stronę.
const pl = {
  title: "Czat radiowy", chat: "Czat", settings: "Ustawienia", mine: "Mój czat", me: "Ja",
  all: "Wszystkie", new: "Nowe", private: "Prywatne", search: "Szukaj w wiadomościach",
  readAll: "Oznacz wszystkie jako przeczytane", empty: "Nic tu nie ma. Zmień filtr albo szukane słowo.",
  noAccess: "Nie masz jeszcze dostępu do żadnego kanału. Poproś administratora, żeby zaznaczył Ci kanały w ustawieniach czatu.",
  noNode: "Czat nie działa. Sprawdź w Ustawienia → Urządzenia oraz usługi, czy działają integracje Mesh Radio Chat i MeshCore.",
  loading: "Wczytuję…", pick: "Wybierz rozmowę z listy.", nothing: "Nie ma tu jeszcze wiadomości.",
  online: "Węzeł połączony", offline: "Węzeł niepołączony", back: "Wróć do listy", menu: "Menu",
  publicChannel: "Kanał publiczny", privateChannel: "Kanał prywatny", directChat: "Rozmowa prywatna", alarmChannel: "Kanał alarmowy",
  publicWarn: "Kanał publiczny: czyta go każdy w sieci", region: "Region", noRegion: "Bez regionu", muted: "wyciszony", hidden: "ukryty", normal: "zwykły",
  write: "Napisz", send: "Wyślij", sending: "Wysyłam…", icons: "Ikonki", recent: "Ostatnie", own: "Moje", insert: "Wstaw",
  sign: "Podpis", noChannel: "Tego kanału nie ma już w węźle.", noContact: "Tego kontaktu nie ma już w węźle.",
  reply: "Odpowiedz", again: "Wyślij ponownie", delete: "Usuń z historii", sure: "Na pewno usunąć?", older: "Wcześniejsze wiadomości",
  waiting: "czeka na przekaźniki…", waitingAck: "czeka na potwierdzenie…", nobody: "nikt nie powtórzył", blind: "za długa, by sprawdzić powtórzenia",
  delivered: "dostarczono", noAck: "brak potwierdzenia", attempt: "próba", tryOf: "z", allWays: "wszystkimi drogami", confirmedTry: "Potwierdzona próba", triesMade: "Wykonane próby", came: "przyszła", cameWhen: "Nadawca wysłał ją kilka razy:", directTitle: "Rozmowy prywatne", tries: "Próby wysłania", triesHelp: "Bez potwierdzenia czat wysyła jeszcze raz. Ostatnia próba kasuje w węźle zapisaną trasę i idzie wszystkimi drogami. 1 = bez ponawiania.", merge: "Łącz powtórzone wiadomości", mergeHelp: "Gdy ktoś ponowi tę samą wiadomość w ciągu 30 minut, zobaczysz ją raz, z liczbą powtórzeń, i dostaniesz jedno powiadomienie.", direct: "odebrane wprost", known: "ustaloną trasą", route: "Trasa", rwKnown: "Usłyszany przez Twój węzeł", rwMap: "Z oficjalnej mapy MeshCore", rwCode: "kod", rwKey: "klucz", rwMany: "Kod jest za krótki, żeby wskazać jeden przekaźnik. Pasuje do", rwMore: "i kolejnych", rwNone: "Nieznany. Twój węzeł nie odebrał jeszcze jego nazwy.", shared: "Wspólne", sharedHelp: "Dotyczy wszystkich kont.", rbMine: "Moje", rbBase: "Baza", rbTitle: "Nazwy przekaźników", rbHelp: "Z tej bazy czat bierze nazwy w trasach wiadomości, także starych.", rbKeep: "Pamiętaj usłyszane przekaźniki", rbKeepHelp: "Także gdy znikną z integracji MeshCore. Po wyłączeniu czat zna tylko to, co ma w tej chwili integracja.", rbKeepAsk: "Usunąć też to, co już zebrano?", rbKeepDrop: "Usuń zebrane", rbKeepStay: "Zostaw na później", rbDays: "Usuwaj niesłyszane od", rbNever: "nigdy nie usuwaj", rbDay: "dni", rbYear: "roku", rbEvery: "Aktualizuj z mapy", rbe_day: "codziennie", rbe_week: "co tydzień (zalecane)", rbe_month: "co miesiąc", rbe_manual: "tylko ręcznie", rbClear: "Usuń całą bazę", rbClearSure: "Na pewno usunąć całą bazę?", rbClearHelp: "Usuwa też plik z danych Home Assistanta. Nazwy zapisane przy wiadomościach zostają. Przekaźniki, które integracja MeshCore zna teraz, wrócą same.", rbFind: "Szukaj nazwy lub klucza", rbHeardAt: "słyszany", rbOnlyMap: "tylko z mapy", rbMore: "Pokaż więcej", rbEmpty: "Nic nie znaleziono.", rbDrop: "Usuń", rbHeard: "Usłyszane", rbMap: "Z mapy", rbRange: "Pobieraj też z oficjalnej mapy", rb_: "nie pobieraj", rb_near: "okolica domu", rb_country: "mój kraj (zalecane)", rb_neighbours: "mój kraj i sąsiedzi", rbKm: "Odległość od domu", rbMapHelp: "Pobiera około 60 MB. Zostają tylko przekaźniki z wybranego zakresu. Położenie domu nie jest nigdzie wysyłane. Większy zakres to więcej kodów pasujących do kilku przekaźników naraz. Źródło: map.meshcore.io.", rbNow: "Pobierz teraz", rbBusy: "Pobieram…", rbAt: "Pobrano", rbError: "Nie udało się pobrać listy. Kolejna próba za kilka godzin albo kliknij „Pobierz teraz”.", you: "Ty", details: "szczegóły", newOnes: "Nowe",
  today: "Dziś", yesterday: "Wczoraj",
  size: "Wielkość tekstu", showDetails: "Hopy, trasa i SNR przy wiadomości", showSignal: "Kolor siły odbioru", showSignalHelp: "Kropka przy SNR. Dotyczy tylko ostatniego odcinka, od ostatniego przekaźnika do Twojego węzła. Progi czat dobiera do ustawień radia.", sig0: "mocny", sig1: "dobry", sig2: "słaby", sig3: "na granicy", sigUp: "od", sigDown: "poniżej", sigLoss: "część wiadomości nie dojdzie", rtLast: "Kolor ostatniego odcinka to siła odbioru", cuTitle: "Czujka przekaźników", cuHelp: "Powiadomi Cię, gdy wybrany przekaźnik ucichnie i gdy znów się odezwie. Liczą się jego adverty i wiadomości, które podał dalej. Gdy Twój węzeł nie działa, czujka czeka.", cuNone: "Nic jeszcze nie pilnujesz. Znajdź przekaźnik w bazie i kliknij „Pilnuj”.", cuHours: "Powiadom po ciszy dłuższej niż", cuHoursHelp: "Na start jest 26 godzin, czyli dwa pominięte adverty, bo przekaźniki ogłaszają się zwykle co 12 godzin. Dalekie słychać rzadziej. Podpowiedź pochodzi z ostatnich 30 dni i obejmuje też awarie.", cuUsual: "Słychać go średnio co", cuLongest: "najdłuższa przerwa", cuOften: "poniżej godziny", cuLearning: "Po kilku dniach nasłuchu czat podpowie czas.", cuFit: "Dobierz:", cuOn: "Pilnuj", cuOff: "Nie pilnuj", cuQuiet: "milczy", cuNever: "jeszcze nie słyszany", hoursShort: "godz.", trTitle: "Próba zasięgu", trHelp: "Wysyła kilka krótkich wiadomości i liczy, które przekaźniki je powtórzyły. Zrób próbę przed i po zmianie anteny, a potem porównaj wyniki.", trLabel: "Nazwa ustawienia", trLabelHint: "np. maszt 7 m", trChannel: "Kanał", trCount: "Ile wiadomości", trGap: "Co ile", trStart: "Zacznij próbę", trSure: "Nada w radio. Na pewno?", trStop: "Przerwij", trSent: "Wysłane", trHeard: "Powtórzone wiadomości", trStopped: "Przerwana", trFailed: "Przerwana przez błąd", trNoLabel: "bez nazwy", trNone: "Nie było jeszcze żadnej próby.", e_trial_public: "Na kanale Public nie robimy prób, bo czytają go wszyscy.", e_trial_busy: "Jedna próba już trwa.", showDistance: "Odległość przy wiadomości", showDistanceHelp: "Przybliżona, liczona po przekaźnikach. Zwykle od pierwszego z nich, bo nadawca rzadko podaje swoje położenie.", kmAbout: "ok.", kmLeast: "ponad", kmUnder: "poniżej", kmFar: "Odległość", kmLeastLong: "co najmniej", kmRoute: "trasą", kmLine: "w linii prostej", kmFromMe: "od Twojego węzła", rtShow: "Pokaż na mapie", rtTitle: "Droga wiadomości", rtSender: "nadawca", rtMe: "Twój węzeł", rtNoPlace: "położenie nieznane", rtDashed: "Kropkowana linia: pomiędzy był przekaźnik, którego położenia nie znam.", rtTiles: "Podkład mapy", rtTilesHelp: "Mapę OpenStreetMap pobiera Twój Home Assistant. Bez podkładu zostaje sama linia.", rtNoTiles: "Podkład mapy wymaga Home Assistanta 2026.9 lub nowszego i internetu.", rtKnown: "Przekaźniki nieznane: wiadomość wysłana ustaloną trasą nie niesie ich listy.", sentAt: "nadano", gotAt: "odebrano", nmTitle: "Mapa sieci", nmNode: "Węzeł", nmFar: "przez inne przekaźniki", nmFarLong: "Twój węzeł nie słyszy go wprost, tylko przez inne przekaźniki", nmQuiet: "milczy ponad 24 godziny", nmLinks: "Pokaż trasy z ostatniej godziny", nmHide: "Ukryj milczące", nmPick: "Dotknij przekaźnika, żeby zobaczyć szczegóły.", nmCount: "Przekaźniki na mapie", nmMissing: "Bez pewnego położenia", nmFrom: "od Twojego węzła", nmAverage: "średnia z 24 godzin", nmAll: "Pokaż wszystkie", nmNothing: "Czat nie zna jeszcze położenia żadnego usłyszanego przekaźnika. Najwięcej pozna po włączeniu listy z oficjalnej mapy MeshCore, na tej samej stronie w „Nazwy przekaźników”.", rtOff: "Trasa nieznana: węzeł odebrał ją najpewniej wtedy, gdy Home Assistant nie działał.", rtLost: "Węzeł nie podał trasy. Tak jest zwykle przy długiej wiadomości, która przeszła przez wiele przekaźników.", rtNothing: "Nie znam położenia żadnego z tych przekaźników.", rtIn: "Przybliż", rtOut: "Oddal", rcTitle: "Rekordy zasięgu", rcHelp: "Najdłuższa droga wiadomości, od pierwszego przekaźnika do Twojego węzła. Liczą się tylko trasy, w których znam wszystkie przekaźniki.", rcOn: "Zapisuj rekordy", rcNotify: "Powiadom o nowym rekordzie wszech czasów", rcCount: "Licz na kanałach", rc_day: "Dziś", rc_month: "W tym miesiącu", rc_best: "Rekord", rcNone: "jeszcze nic", rcClear: "Wyczyść rekordy", rcClearSure: "Na pewno wyczyścić?", rcClearHelp: "Po wyczyszczeniu liczą się tylko nowe wiadomości.", collapse: "Zwijaj rozmowy bez nowych", collapseHelp: "Zwinięta rozmowa to jeden wiersz, bez treści.", badge: "Liczba nowych w menu bocznym", b_all: "wszystkie niewyciszone", b_important: "prywatne i alarmowe", b_private: "tylko prywatne", b_off: "nie pokazuj", badgeHelp: "Przy nazwie „Czat radiowy”. Prywatne to rozmowy i kanały z tajnym kluczem. Świeży alarm liczy się także z wyciszonego kanału, chyba że wybierzesz „tylko prywatne”.",
  startFilter: "Na start pokazuj", thisChat: "ta rozmowa", modeHelp: "Wyciszona nie liczy się do nowych i jest na końcu listy.", place: "miejsce na liście", up: "wyżej", down: "niżej",
  color: "Kolor", c_mine: "moje wiadomości", c_other: "cudze wiadomości", c_new: "nowe", c_alarm: "alarm", themeColors: "Przywróć kolory z motywu",
  myIcons: "Moje ikonki, rozdzielone spacją", hiddenChats: "Ukryte rozmowy", show: "Pokaż", close: "Zamknij",
  newChat: "Nowa rozmowa lub osoba", g_private: "Prywatne", g_public: "Publiczne", g_test: "Testowe", byNew: "najnowsze", byOwn: "własna kolejność", sortTitle: "Zmień kolejność w tej grupie", groups: "Grupy na liście", dragHelp: "Przy własnej kolejności przeciągnij rozmowę myszą albo użyj „wyżej” i „niżej” w „Mój czat”.", inTest: "w grupie testowych", sentBy: "Nadane przez", ruleOf: "Reguła", through: "przez", via: "Nadaje", accountNode: "Nadaje przez węzeł", anyNode: "dowolny, wybiera sam przy pisaniu", accountNodeHelp: "To konto nadaje tylko przez wskazany węzeł. Gdy węzeł nie działa, czat pokaże, że jest niedostępny.", nodesOn: "Połączone węzły", heardBy: "Odebrał", nodeHelp: "Kolejny węzeł dodasz tak: Ustawienia → Urządzenia oraz usługi → Mesh Radio Chat + Bot → menu z trzema kropkami → Zmień konfigurację. Węzeł musi być najpierw w integracji MeshCore.", addContact: "Dodaj kontakt", writeTo: "Napisz prywatnie", herMessages: "Pokaż wiadomości tej osoby", key: "klucz", samePerson: "Tak nazywa się kilka osób. Wybierz według klucza.", advertWhy: "żeby ta osoba mogła dodać Ciebie", notHeard: "Nie można dodać, dopóki ta osoba nie wyśle swojego advertu. Wyślij swój, żeby mogła dodać Ciebie.", findPerson: "Szukaj osoby", addToNode: "Dodaj do węzła", notAdded: "usłyszana, jeszcze niedodana",
  accessHelp: "Nowy kanał widzi najpierw tylko administrator.", adminAll: "Administrator widzi wszystkie rozmowy i ustawienia.",
  everyone: "Czyta to każdy w sieci", signHelp: "Z jednego węzła może nadawać kilka osób, więc podpis mówi, kto pisze.", receiver: "Odbiorca zobaczy", example: "Będę o 17:00", noSign: "bez podpisu",
  channels: "Kanały i regiony", channelsHelp: "Kanały i kontakty pojawiają się same, prosto z węzła. Kanał z tajnym kluczem dodaj w aplikacji MeshCore.",
  regionHelp: "Wiadomość z regionem przekazują dalej tylko przekaźniki, które mają go ustawiony. Zły region oznacza, że może nigdzie nie dotrzeć.",
  defaultRegion: "Region dla nowych kanałów", addChannel: "Dodaj kanał", channelName: "Nazwa kanału, np. #krakow", add: "Dodaj", advert: "Wyślij advert", advertHelp: "Advert ogłasza Twój węzeł w sieci. Wystarczy raz na jakiś czas.", sent: "Wysłano",
  small: "mała historia", smallHelp: "Dla kanałów testowych, na których dużo się dzieje.",
  alarm: "Kanał alarmowy", none: "brak", alarmHours: "Wyróżniaj wiadomość przez", hours: "godz.",
  radio: "Węzeł i radio", snr: "Siła odbioru (SNR) najczęściej słyszanych przekaźników", noRelays: "Brak danych. Zbierają się od uruchomienia czatu.", average: "średnio", packets: "pakiety", snrHourly: "SNR w dB, średnia z każdej godziny. Im wyżej, tym lepiej.", advertChat: "Nie ma kogoś na liście? Pojawi się tu sam, gdy wyśle swój advert. Żeby ta osoba mogła dodać Ciebie, wyślij swój.", reboot: "Restart węzła", rebootSure: "Na pewno uruchomić ponownie?",
  history: "Historia", months: "Trzymaj wiadomości przez", monthsUnit: "mies.", limits: "Najwięcej wiadomości, wspólna skala od 50 do 1000", limit: "Zwykły kanał", limitSmall: "Kanał z małą historią", limitDirect: "Rozmowa prywatna", historyHelp: "Starsze wiadomości usuwają się same, tylko z Home Assistanta.",
  recommended: "Zalecane", reset: "Przywróć domyślne", saved: "Zapisano", openChat: "Otwórz czat", noNew: "Brak nowych wiadomości", mutedSep: "Wyciszone",
  hideAccount: "Ukryj to konto na liście", unhideAccount: "Pokazuj to konto na liście", moreAccounts: "Pokaż ukryte", lessAccounts: "Schowaj ukryte", hideHelp: "Ukrycie porządkuje tylko tę listę. Uprawnienia się nie zmieniają.",
  phone: "Telefon do powiadomień", noPhone: "bez powiadomień", phoneHelp: "Powiadomienia włączą się dopiero po wybraniu telefonu. Szczegóły każdy ustawia w „Mój czat”.", offlineAfter: "Powiadom o braku węzła po",
  nDirect: "Powiadom: wiadomości prywatne", nMention: "Powiadom, gdy ktoś napisze nazwę węzła", nAlarm: "Powiadom: kanał alarmowy", nOffline: "Powiadom o braku węzła", nFailed: "Powiadom, gdy wiadomość nie wyszła", nChannel: "Powiadom", nNone: "Powiadomienia na telefon: administrator może przypisać Ci telefon w Ustawieniach czatu.",
  battery: "Bateria", noise: "Szum tła", lastSnr: "Ostatni SNR", lastRssi: "Ostatni RSSI", received: "Odebrane", sentCount: "Nadane", days3: "3 dni", days7: "7 dni", h24: "24 h",
  nodeTab: "Węzły", myNode: "Mój węzeł", oneClient: "Nie łącz się z tym węzłem aplikacją MeshCore, bo zabierze wiadomości z czatu.", signal: "Siła odbioru", relays: "Przekaźniki", contacts: "Kontakty", retry: "Spróbuj ponownie", save: "Zapisz", unknown: "nieznane", ago: "temu", readAt: "odczyt", u_d: "dni", u_d1: "dzień", u_h: "godz.", u_min: "min",
  model: "Płytka", version: "Firmware", radioSet: "Radio", radioHelp: "Częstotliwość i pozostałe parametry radia zmienisz w aplikacji MeshCore. Zła wartość odcina od sieci.", nodeName: "Nazwa", nodeNameHelp: "Lepiej nie zmieniać bez potrzeby: inni znają Cię pod tą nazwą, a encje w Home Assistancie zachowają starą. Dłuższa nazwa zostawia mniej miejsca na wiadomość.", relayNameHelp: "Najlepiej ustaw ją przed dodaniem przekaźnika do integracji MeshCore, bo jego encje biorą nazwę z chwili dodania.", fromMap: "Wybierz z mapy", mapHelp: "Przesuń znacznik albo wyszukaj adres, a potem kliknij „Zapisz pozycję”.", noMap: "Mapa się nie wczytała. Wpisz współrzędne ręcznie.", firstNode: "nadaje domyślnie", viaNode: "przez węzeł", notRead: "jeszcze nie odczytany", stale: "Czat został zaktualizowany. Odśwież stronę.", reload: "Odśwież",
  tx: "Moc nadawania", txHelp: "Wyżej: większy zasięg i pobór prądu. Czy moc jest dozwolona, zależy też od anteny i kabla. Wynik jest poniżej.", position: "Pozycja: szerokość i długość geograficzna", lat: "Szerokość", lon: "Długość", savePosition: "Zapisz pozycję", fromHa: "Wstaw z Home Assistanta", share: "Podawaj pozycję w advertach", shareHelp: "Każdy w sieci zobaczy na mapie, gdzie jest węzeł.",
  auto: "Dodawaj usłyszane kontakty same", autoAll: "wszystkie", autoPeople: "tylko osoby", autoNone: "żadnych, dodaję ręcznie", autoOther: "własny wybór z aplikacji", autoHelp: "Przy „tylko osoby” węzeł nie zapełnia się przekaźnikami. Ich nazwy w trasach wiadomości nadal będą widoczne.", clock: "Zegar węzła", clockOk: "zgodny", clockOff: "różni się o", setClock: "Ustaw zegar",
  tPerson: "osoba", tRelay: "przekaźnik", tRoom: "serwer pokojów", tSensor: "czujnik", tOther: "inny", kPeople: "Osoby", kOther: "Inne", heard: "słyszany", neverHeard: "nigdy nie słyszany", ownRelay: "Twój, dodany w MeshCore", inNode: "W węźle", contactsHelp: "Usunięty kontakt wróci na listę usłyszanych, gdy znów wyśle advert. Historia rozmów zostaje.", findContact: "Szukaj kontaktu", notHeardFor: "Niesłyszane od", choose: "Zaznacz", chooseHelp: "Osoby nie są zaznaczane, trzeba je wybrać ręcznie.", noOld: "Nie ma takich kontaktów.", removeChosen: "Usuń zaznaczone", removeSure: "Na pewno usunąć z węzła?", clear: "Odznacz", removing: "Usuwam", removed: "Usunięto",
  noRelay: "Nie masz jeszcze przekaźnika, którym można zarządzać. Dodaj go w integracji MeshCore:", add1: "Ustawienia → Urządzenia oraz usługi → MeshCore → Konfiguruj.", add2: "„Add Repeater Station” i wybierz przekaźnik z listy.", add3: "Wpisz jego hasło. Zostaje w integracji MeshCore, ta integracja go nie zna.",
  state: "Stan", refresh: "Odczytaj ponownie", uptime: "Działa od", airtime: "Czas nadawania", neighbours: "Słyszy bezpośrednio", noNeighbours: "Na razie nikogo.", relaySettings: "Ustawienia przekaźnika", readAll2: "Odczytaj", readHelp: "Każde ustawienie to osobne pytanie przez radio, więc odczyt trwa do kilku minut.", on: "włączone", off: "wyłączone", turnOn: "Włącz", turnOff: "Wyłącz",
  repeat: "Przekazywanie", repeatHelp: "Wyłączony przekaźnik nadal odpowiada, ale nikomu nie pomaga.", repeatSure: "Na pewno przestać przekazywać?", floodAdvert: "Advert do całej sieci co", floodAdvertHelp: "Rzadko wystarczy. Każdy taki advert powtarza cała sieć.", nearAdvert: "Advert do sąsiadów co", floodMax: "Przekazuj wiadomości do hopów", floodMaxHelp: "Niżej: mniejszy ruch, ale dalekie wiadomości nie przejdą.", floodUnscoped: "Bez regionu: przekazuj do hopów", floodUnscopedHelp: "Niska wartość chroni sieć przed wiadomościami wysłanymi bez regionu.", hash: "Skrót trasy", hash1: "1 bajt", hash2: "2 bajty", hash3: "3 bajty", hashHelp: "Dłuższy skrót lepiej odróżnia przekaźniki w trasie.", loop: "Wykrywanie pętli", loop1: "łagodne", loop2: "średnie", loop3: "ścisłe", loopHelp: "Odrzuca wiadomość, która wraca do tego samego przekaźnika.",
  relayRegions: "Regiony", relayRegionsHelp: "Włączone regiony są przekazywane dalej. Długa lista może być ucięta, bo odpowiedź ma najwyżej 160 znaków.", unscoped: "Wiadomości bez regionu", regionName: "Nazwa regionu, np. mazowieckie", remove: "usuń", sureShort: "na pewno?", orders: "Polecenia", advertNear: "Advert do sąsiadów", login: "Zaloguj ponownie", loginHelp: "Gdy przekaźnik nie odpowiada, zaloguj się ponownie. Hasło bierze z integracji MeshCore, ta integracja go nie zna.", rebootRelay: "Restart przekaźnika", rebooting: "Wysłano. Przekaźnik wróci za chwilę", waitingRelay: "Czekam na odpowiedź przez radio…", doneOk: "Gotowe", noRoute: "trasa nieznana",
  e_no_reply: "Przekaźnik nie odpowiedział. Może być poza zasięgiem albo trzeba zalogować się ponownie.", e_refused: "Przekaźnik odmówił:", e_bad_value: "Ta wartość jest niedozwolona.", e_no_relay: "Tego przekaźnika nie ma w integracji MeshCore.", e_no_login: "Logowanie się nie udało. Sprawdź hasło w integracji MeshCore.",
  e_too_long: "Za długa wiadomość.", e_empty: "Wpisz treść.", e_not_allowed: "Nie masz dostępu do tej rozmowy.", e_no_channel: "Tego kanału nie ma w węźle.", e_no_contact: "Tego kontaktu nie ma w węźle.", e_contact_not_found: "Tego kontaktu nie ma w węźle.",
  nodeDown: "jest niedostępny. Nie można teraz wysłać wiadomości.", e_node_down: "Węzeł jest niedostępny. Wiadomość nie została wysłana.", node1: "Węzeł",
  erp: "Moc promieniowana", erpNeed: "Wpisz zysk anteny, a policzę moc promieniowaną i sprawdzę limit.", erpDevice: "Wybierz urządzenie i wpisz zysk anteny, a policzę moc promieniowaną i sprawdzę limit.", erpOver: "Limit przekroczony o", erpSet: "Ustaw moc najwyżej na", erpNever: "Z tą anteną nie zmieścisz się w limicie.", erpOk: "Mieści się w limicie, zapas", erpLimit: "Limit dla tej częstotliwości w Europie", erpDuty: "nadawanie najwyżej przez", erpNoBand: "Nie znam limitu dla tej częstotliwości lub kraju. Sprawdź go w przepisach.", sPower: "Moc i antena", sPosition: "Pozycja", sClock: "Zegar i polecenia", sMissing: "Powiadomienie o braku węzła", sForward: "Przekazywanie", sAdverts: "Adverty", sPermissions: "Dostęp do kanałów", sPhone: "Powiadomienia na telefon", sNewChannel: "Nowy kanał", sWhere: "Gdzie i kiedy", erpEdit: "Zmień", erpGive: "Podaj antenę i kabel", erpDone: "Gotowe", erpMore: "Więcej: wzmacniacz, filtr, złącza", erpAntenna: "antena", erpCableShort: "kabel", erpAmp: "Zewnętrzny wzmacniacz: wzmocnienie (dB)", erpAmpMax: "Zewnętrzny wzmacniacz: moc maksymalna (dBm)", erpAmpMaxHelp: "Powyżej tej wartości wzmacniacz już nie doda mocy. Puste pole oznacza, że bez ograniczenia.", erpFilter: "Filtr: strata (dB)", erpPlugs: "Złącza (sztuk, po około 0,2 dB)", erpUnit: "Jednostka", erpSteps: "Rachunek krok po kroku", stepAmp: "wzmacniacz", stepFilter: "filtr", stepPlugs: "złącza", stepErp: "przeliczenie na ERP", erpRough: "Dla tego urządzenia znam tylko orientacyjną moc, wynik jest przybliżony.",
  erpBoard: "Urządzenie", erpChoose: "wybierz", erpPlain: "bez wzmacniacza (np. Heltec V3, RAK4631, T-Echo)", erpOther: "inne ze wzmacniaczem (np. T-Beam 1W, Ikoka, Station G3)", erpBoost: "Wzmocnienie (dB)", erpBoostHelp: "O ile moc na złączu jest większa od ustawionej. Znajdziesz to w opisie urządzenia.", erpGain: "Zysk anteny", erpGainHelp: "Z opisu anteny. Mała antenka z zestawu ma zwykle około 2 dBi.", erpCable: "Kabel do anteny", erpNoCable: "bez kabla", erpOwnLoss: "inny, znam stratę", erpLossField: "Strata w kablu (dB)", erpMetres: "Długość kabla (m)", erpHelp: "To szacunek z dokładnością około 1–2 dB, a nie pomiar. Limity: zalecenie ERC/REC 70-03, przepisy w Twoim kraju mogą być inne.",
  bot: "Bot", botOn: "Bot odpowiada", botHelp: "Bot odpowiada tylko według swoich reguł i nigdy nie pisze na Public.", control: "Sterowanie", modeAsk: "Co bot ma robić?", modeAskHelp: "Możesz to zmienić w każdej chwili. Do czasu wyboru bot tylko odpowiada.", modeNow: "Tryb", modeChange: "Zmień", modeClose: "Zwiń", modeTip: "zalecany do sterowania", mode_: "nie wybrano, tylko odpowiada", mode_reply: "Tylko odpowiada", mode_careful: "Steruje ostrożnie", mode_full: "Steruje bez ograniczeń", mode_reply_h: "Odpisuje na słowa, np. „test”. Niczym w domu nie steruje.", mode_careful_h: "Światła, sceny, ogrzewanie i inne. Bramy i rolety tylko z kodem i na kanale z tajnym kluczem. Zamki i alarm są niedostępne.", mode_full_h: "Wszystkie urządzenia, także zamki i alarm. Przy ryzykownych jest czerwone ostrzeżenie, a decyzja należy do Ciebie.", modeOff: "Reguły, które nie pasują do nowego trybu, wyłączą się, ale nie znikną.",
  safety: "Zasady i bezpieczeństwo", safetyMore: "Pełny opis z przykładami", sr1h: "Zawsze, w każdym trybie", sr1: "Bot nigdy nie pisze na Public i nie steruje domem z Public ani z kanałów z #, bo tam pisać może każdy. Obcym nie poda osób, lokalizacji, zamków, drzwi, okien, ruchu, alarmu, kamer ani kalendarza.", sr2h: "Kod", sr2: "Własny, 4–8 cyfr, dopisywany na końcu polecenia, np. „otwórz bramę 4821”. Chroni przed kimś, kto zna polecenie, ale nie kod. Widzą go wszyscy na kanale, więc nie używaj PIN-u do alarmu ani telefonu. Po 5 złych kodach w ciągu godziny reguła milknie.", sr3h: "Kto może sterować", sr3: "Prywatnie tylko zaznaczone osoby, rozpoznane po kluczu urządzenia, a nie po nazwie. Zgubione urządzenie trzeba odznaczyć. Na kanale z tajnym kluczem sterować może każdy, kto ma jego klucz.", sr4h: "Nagrania", sr4: "Zaszyfrowaną wiadomość można nagrać i nadać drugi raz, nawet jej nie rozumiejąc. Na kanale bot to wykryje: polecenie działa raz i najwyżej 5 minut po nadaniu. Prywatnie MeshCore nie podaje czasu nadania, więc nagranie mogłoby zadziałać. Do ważnych rzeczy używaj kanału z tajnym kluczem i kodu.", sr5h: "Ryzyko", sr5: "Integracja rozpoznaje urządzenia po typie w Home Assistancie i zagląda do skryptów, scen, automatyzacji i grup. Nie wykryje jednak wszystkiego, np. zamka podłączonego pod zwykły przełącznik. Decyzja należy do Ciebie.",
  riskHead: "Ryzykowna czynność", riskText: "To może otworzyć dom albo wyłączyć alarm. Ustaw kod i używaj kanału z tajnym kluczem.", riskDirect: "Prywatnie nagrane polecenie może zadziałać drugi raz.", riskAck: "Rozumiem ryzyko", riskUses: "Używa", noticeText: "Jeśli to otwiera drzwi, furtkę lub bramę, ustaw kod i używaj kanału z tajnym kluczem.", noticeHidden: "Nie widać, czego to używa. Sprawdź, czy nie otwiera drzwi ani nie wyłącza alarmu.", alarmPin: "Jeśli alarm wymaga PIN-u, uruchamiaj go własnym skryptem. PIN zostanie wtedy w Home Assistancie.", riskMark: "ryzykowna", ruleOff: "Wyłączona", controlHidden: "Sterowanie włączysz, zmieniając tryb bota.",
  s_media_play: "odtwarzaj", s_media_pause: "wstrzymaj", s_media_stop: "zatrzymaj", s_stop: "zatrzymaj", s_return_to_base: "wróć do bazy", s_start_mowing: "zacznij kosić", s_pause: "wstrzymaj", s_dock: "wróć do bazy", s_open_valve: "otwórz", s_close_valve: "zamknij", s_stop_cover: "zatrzymaj", s_lock: "zamknij na klucz", s_unlock: "otwórz zamek", s_open: "otwórz drzwi", s_alarm_arm_home: "uzbrój, w domu", s_alarm_arm_away: "uzbrój", s_alarm_arm_night: "uzbrój na noc", s_alarm_disarm: "rozbrój", whatDoes: "Co robi", onlyReply: "Tylko odpowiada", doesControl: "Steruje domem i odpowiada", controlWhere: "Sterowanie działa tylko na kanale z tajnym kluczem i prywatnie od wybranych osób. Tego nie da się wyłączyć. Polecenie musi być całą wiadomością.", entity: "Czym sterować", entityHelp: "Urządzenie, scena, skrypt albo automatyzacja.", kind: "Rodzaj", k_all: "wszystko", k_light: "Światła", k_switch: "Przełączniki", k_scene: "Sceny i skrypty", k_automation: "Automatyzacje", k_button: "Przyciski", k_climate: "Ogrzewanie i klimat", k_media: "Multimedia", k_vacuum: "Odkurzacze i kosiarki", k_cover: "Bramy, rolety, zawory", k_lock: "Zamki i alarm", k_siren: "Syreny", autoHelp2: "Uruchomi same akcje, bez sprawdzania warunków automatyzacji. Automatyzacja „tylko w nocy” zadziała więc też w dzień. Pewniejszy jest skrypt.", serviceDo: "Czynność", s_turn_on: "włącz", s_turn_off: "wyłącz", s_trigger: "uruchom", s_press: "naciśnij", s_open_cover: "otwórz", s_close_cover: "zamknij", s_start: "uruchom", codeLabel: "Kod (4–8 cyfr, nieobowiązkowy)", codeHelp: "Dopisuje się go na końcu, np. „otwórz bramę 4821”. Widzą go wszyscy na kanale, więc nie używaj PIN-u do alarmu ani telefonu.", codeKept: "zapisany, wpisz nowy, żeby zmienić", codeRemove: "Usuń kod", whoMay: "Od kogo prywatnie", whoHelp: "Liczy się klucz urządzenia, a nie nazwa. Zgubione urządzenie odznacz. Bez zaznaczenia odpowiedź może dostać każdy, a sterować nie może nikt.", tryNow: "Wypróbuj teraz", tryHelp: "Wykona czynność naprawdę, ale nic nie nada w radio.", trying: "Sprawdzam…", tryResult: "Wynik", copyRule: "Powiel regułę", copyOf: "kopia", addLight: "Przykład: włącz światło", lightRule: "Włącz światło", lightWords: "włącz światło", lightAnswer: "Światło", ins_result: "wynik", resultHelp: "{wynik} to stan urządzenia sprawdzony po wykonaniu, np. „włączone” albo „nie udało się”. Skrypt, scena, automatyzacja i przycisk nie mają takiego stanu, więc bot pisze „uruchomione”. Pewność daje „Sprawdź skutek”.", checkOn: "Sprawdź skutek", checkHelp: "Bot poczeka, aż wybrana encja pokaże oczekiwany stan, i dopiero odpowie „potwierdzone” albo „brak potwierdzenia”. Bez tego sprawdza samo urządzenie.", checkWhat: "Co sprawdzić", checkState: "Oczekiwany stan", checkNow: "teraz", checkWait: "Czekaj najwyżej", checkSkip: "Nic nie rób, jeśli stan już się zgadza", checkSkipHelp: "Ważne przy bramie na jeden przycisk: polecenie „otwórz” zamknęłoby otwartą bramę. Bot odpisze wtedy „bez zmian”.", botOther: "Masz już innego bota na tych samych kanałach? Najpierw go wyłącz, bo odpowiedzą oba.", rules: "Reguły", noRules: "Nie ma jeszcze żadnej reguły. Zacznij od gotowej albo dodaj pustą.", addReady: "Gotowa: odpowiedź na test", addRule: "Pusta reguła", skipBots: "Nie odpowiadaj nadawcom z tekstem w nazwie", skipHelp: "Po przecinku. Dwa boty odpowiadałyby sobie bez końca, dlatego wiadomości z 🤖 na początku bot też pomija.", testRule: "Test łączności",
  usMessages: "Wiadomości w historii", usChat: "rozmowa", usChats: "rozmowy", usChatsMany: "rozmów", usPackets: "Pakiety z radia", usHour: "na godzinę", usRelays: "Znane przekaźniki", usHeard: "usłyszane:", usFromMap: "z mapy:", usMap: "Ostatnie pobranie mapy", copies: "Kopia ustawień", copiesHelp: "Przed każdą nową wersją czat sam zachowuje swoje ustawienia, konta i reguły bota. Trzyma dwie ostatnie kopie. Historia rozmów zostaje bez zmian, a po przywróceniu obecne ustawienia stają się kopią, więc można do nich wrócić.", copyVersion: "wersja", copyEarlier: "poprzednia wersja", copyRestore: "Przywróć", copySure: "Na pewno przywrócić?", copyNone: "Pierwsza kopia powstanie przy następnej aktualizacji.",
  ruleList: "Lista reguł", addNew: "Dodaj regułę", pickRule: "Wybierz regułę z listy albo dodaj nową.", foldWhere: "Gdzie słucha i na co reaguje", foldDoes: "Co robi i co odpowiada", botSetup: "Ustawienia bota", mayDo: "Co wolno botowi", keepLog: "Ile wpisów trzymać w dzienniku", keepHelp: "Po zmniejszeniu najstarsze wpisy znikną od razu.", clearLog: "Wyczyść dziennik", clearSure: "Na pewno wyczyścić dziennik?", clearHelp: "Limity reguł liczą się dalej.", logRule: "Reguła", logResult: "Wynik", logAll: "wszystkie", lr_: "wszystko", lr_done: "odpowiedział", lr_skipped: "pominął", lr_error: "błąd", logReplied: "odpowiedział", logOlder: "Pokaż starsze", logNone: "Nic nie pasuje do filtrów.", logNoneRule: "Ta reguła jeszcze nic nie zrobiła.", logRecent: "Ostatnio", logWhole: "Cały dziennik tej reguły", ruleGone: "usunięta",
  botLog: "Dziennik", noBotLog: "Bot jeszcze nic nie zrobił.", botWaiting: "czeka na wysłanie", ruleName: "Nazwa reguły", newRule: "Nowa reguła", whereHears: "Gdzie słucha (można kilka)", directRule: "Wiadomości prywatne", publicNote: "Taką odpowiedź może dostać każdy w sieci. Bot nie poda tu osób, lokalizacji, zamków, drzwi, okien, ruchu ani alarmu.", fromNode: "Odpowiada z węzła", nodeHeard: "tego, który usłyszał", whenReacts: "Kiedy reaguje", mWhole: "cała wiadomość to", mStart: "wiadomość zaczyna się od", mContains: "wiadomość zawiera", wordsComma: "Na co reaguje", wordsHelp: "Wystarczy jedno z podanych, oddziel je przecinkami, np. „włącz światło, zapal światło”. Liczy się dokładna fraza, także polskie litery. Wielkość liter i kropka na końcu nie mają znaczenia.", answerText: "Odpowiedź", insState: "stan z Home Assistanta", rounding: "Miejsca po przecinku", asIs: "bez zmian", insertEntity: "Wstaw stan", preview: "Podgląd na przykładowej wiadomości", tooLongCut: "Gdy odpowiedź jest za długa, bot sam pomija kolejno: pierwszy przekaźnik, całą trasę, SNR, odległość.",
  ins_sender: "nadawca", ins_time: "godzina", ins_channel: "kanał", ins_hops: "hopy", ins_snr: "SNR", ins_route: "trasa", ins_relays: "wszystkie przekaźniki", ins_distance: "odległość", distHow: "Jak liczyć odległość", d_auto: "trasą, a gdy się nie da, w linii prostej", d_route: "tylko trasą", d_line: "tylko w linii prostej", distHelp: "Liczba jest przybliżona. Nadawca rzadko podaje swoje położenie, więc zwykle liczy się od pierwszego przekaźnika. Gdy bot nie zna części trasy, pisze „co najmniej”, a gdy nie wie nic, pomija odległość. Najwięcej przekaźników zna po włączeniu oficjalnej mapy w Ustawieniach. Twoje położenie bierze tylko wtedy, gdy Twój węzeł sam je rozgłasza.", ruleLimits: "Limity tej reguły", lim_hops: "Odpowiadaj do", lim_hops_any: "Hopy: bez limitu", lim_hops_h: "Wyżej: odpowie też dalekim nadawcom. Nie dotyczy wiadomości prywatnych.", lim_delay: "Czekaj losowo do", lim_delay_h: "Wyżej: mniejsza szansa, że nada razem z innym botem.", lim_gap: "Przerwa między odpowiedziami", lim_gap_h: "Osobno na każdym kanale. Wyżej: mniej zajęte radio.", lim_person: "Ta sama osoba najwcześniej po", lim_person_h: "0 oznacza, że bez czekania.", lim_day: "Najwięcej na dobę", lim_day_h: "Osobno na każdym kanale.", lim_length: "Najdłuższa odpowiedź", lim_length_h: "Niżej: krótsze nadawanie i większa szansa, że dojdzie.",
  saveRule: "Zapisz regułę", ruleSaved: "Zapisano ✓", unsaved: "Są niezapisane zmiany.", deleteRule: "Usuń regułę", deleteRuleSure: "Na pewno usunąć regułę?", discard: "Porzucić zmiany?",
  x_old: "stara wiadomość", x_hops: "za dużo hopów", x_gap: "za krótka przerwa", x_person: "ta sama osoba zbyt szybko", x_day: "limit na dobę", x_off: "wyłączono lub zmieniono regułę", x_secret: "dane o domu", x_too_long: "za długa odpowiedź", a_ok: "wykonane", a_done: "uruchomione", a_sent: "wysłano polecenie", a_confirmed: "potwierdzone", a_same: "bez zmian", a_unconfirmed: "brak potwierdzenia", a_failed: "nie udało się", x_who: "ta osoba nie ma pozwolenia", x_code: "zły kod albo brak kodu", x_locked: "za dużo złych kodów, przerwa godzinę", x_again: "powtórzone polecenie", x_clock: "zły zegar nadawcy albo stare nagranie", x_control_off: "tryb bota nie pozwala na sterowanie", x_risk: "zasady trybu już na to nie pozwalają", x_restart: "przerwane przez restart", x_other: "nie wysłano",
  e_bot_no_words: "Wpisz co najmniej jedno słowo.", e_bot_check: "Wybierz, co sprawdzić, i oczekiwany stan.", e_bot_action: "Wybierz, czym sterować, i czynność.", e_bot_control_public: "Kanał publiczny nie może sterować domem.", e_bot_control_who: "Zaznacz osoby, które mogą sterować prywatnie.", e_bot_control_mode: "Obecny tryb bota nie pozwala na sterowanie.", e_bot_control_locked: "W trybie ostrożnym zamki i alarm są niedostępne.", e_bot_control_ack: "Zaznacz „Rozumiem ryzyko”.", e_bot_control_code: "W trybie ostrożnym bramy i rolety wymagają kodu i działają tylko na kanale z tajnym kluczem, nie prywatnie.", e_bot_code_again: "Wpisz kod jeszcze raz.", e_bot_no_answer: "Wpisz odpowiedź.", e_bot_no_chats: "Wybierz, gdzie reguła ma słuchać.", e_bot_bad_insert: "W odpowiedzi jest nieznana wstawka w nawiasach { }.", e_bot_secret: "Osoby, lokalizacja, zamki, drzwi, okna, ruch i alarm mogą trafić tylko na kanał z tajnym kluczem. Usuń tę encję albo kanał publiczny i wiadomości prywatne.",
  e_no_node: "Integracja MeshCore nie działa.", e_not_connected: "Węzeł nie jest połączony.", e_traffic_policy: "Limit nadawania w integracji MeshCore. Spróbuj później.", e_rejected: "Węzeł odrzucił wiadomość.", e_no_slot: "W węźle nie ma miejsca na nowy kanał.", e_channel_exists: "Ten kanał już jest.", e_invalid_format: "Niepoprawna wartość.", e_failed: "Nie udało się. Spróbuj ponownie.",
};
const en = {
  title: "Radio chat", chat: "Chat", settings: "Settings", mine: "My chat", me: "Me",
  all: "All", new: "New", private: "Private", search: "Search messages",
  readAll: "Mark all as read", empty: "Nothing here. Change the filter or the search.",
  noAccess: "You have no access to any channel yet. Ask an administrator to select channels for you in the chat settings.",
  noNode: "The chat is not running. Check the Mesh Radio Chat and MeshCore integrations in Settings → Devices & services.",
  loading: "Loading…", pick: "Pick a conversation.", nothing: "No messages yet.",
  online: "Node connected", offline: "Node disconnected", back: "Back to the list", menu: "Menu",
  publicChannel: "Public channel", privateChannel: "Private channel", directChat: "Direct messages", alarmChannel: "Emergency channel",
  publicWarn: "Public channel: everyone in the network can read it", region: "Region", noRegion: "No region", muted: "muted", hidden: "hidden", normal: "normal",
  write: "Message", send: "Send", sending: "Sending…", icons: "Emoji", recent: "Recent", own: "Mine", insert: "Insert",
  sign: "Signature", noChannel: "This channel is no longer on the node.", noContact: "This contact is no longer on the node.",
  reply: "Reply", again: "Send again", delete: "Delete from history", sure: "Really delete?", older: "Earlier messages",
  waiting: "waiting for repeaters…", waitingAck: "waiting for confirmation…", nobody: "nobody repeated it", blind: "too long to check repeats",
  delivered: "delivered", noAck: "not confirmed", attempt: "attempt", tryOf: "of", allWays: "by all routes", confirmedTry: "Confirmed attempt", triesMade: "Attempts made", came: "received", cameWhen: "The sender sent it several times:", directTitle: "Direct conversations", tries: "Sending attempts", triesHelp: "Without a confirmation the chat sends again. The last attempt clears the route saved on the node and goes by all routes. 1 = no repeats.", merge: "Merge repeated messages", mergeHelp: "When someone sends the same message again within 30 minutes, you see it once, with the number of copies, and get one notification.", direct: "received directly", known: "by a known route", route: "Route", rwKnown: "Heard by your node", rwMap: "From the official MeshCore map", rwCode: "code", rwKey: "key", rwMany: "The code is too short to tell which repeater it is. It matches", rwMore: "and more", rwNone: "Unknown. Your node has not received its name yet.", shared: "Shared", sharedHelp: "Applies to all accounts.", rbMine: "Mine", rbBase: "Database", rbTitle: "Repeater names", rbHelp: "The chat takes the names in message routes from this database, in old messages too.", rbKeep: "Remember heard repeaters", rbKeepHelp: "Even when they disappear from the MeshCore integration. When off, the chat knows only what the integration has at the moment.", rbKeepAsk: "Also delete what has been collected?", rbKeepDrop: "Delete collected", rbKeepStay: "Keep for later", rbDays: "Delete those not heard for", rbNever: "never delete", rbDay: "days", rbYear: "a year", rbEvery: "Update from the map", rbe_day: "every day", rbe_week: "every week (recommended)", rbe_month: "every month", rbe_manual: "only by hand", rbClear: "Delete the whole database", rbClearSure: "Really delete the whole database?", rbClearHelp: "Also deletes the file from Home Assistant data. Names saved with messages stay. Repeaters that the MeshCore integration knows now will come back.", rbFind: "Search by name or key", rbHeardAt: "heard", rbOnlyMap: "only from the map", rbMore: "Show more", rbEmpty: "Nothing found.", rbDrop: "Delete", rbHeard: "Heard", rbMap: "From the map", rbRange: "Also download from the official map", rb_: "do not download", rb_near: "around home", rb_country: "my country (recommended)", rb_neighbours: "my country and neighbours", rbKm: "Distance from home", rbMapHelp: "Downloads about 60 MB. Only repeaters in the chosen range are kept. Your home location is not sent anywhere. A wider range means more codes that match several repeaters. Source: map.meshcore.io.", rbNow: "Download now", rbBusy: "Downloading…", rbAt: "Downloaded", rbError: "The list could not be downloaded. It will be tried again in a few hours, or click “Download now”.", you: "You", details: "details", newOnes: "New",
  today: "Today", yesterday: "Yesterday",
  size: "Text size", showDetails: "Hops, route and SNR next to messages", showSignal: "Signal colour", showSignalHelp: "A dot next to SNR. It is only about the last leg, from the last repeater to your node. The chat matches the limits to your radio settings.", sig0: "strong", sig1: "good", sig2: "weak", sig3: "at the limit", sigUp: "from", sigDown: "below", sigLoss: "some messages will not arrive", rtLast: "The colour of the last leg shows the signal", cuTitle: "Repeater watch", cuHelp: "Tells you when a chosen repeater goes quiet and when it is back. Its adverts and the messages it passed on count. While your node is down, the watch waits.", cuNone: "Nothing is watched yet. Find a repeater in the database and click “Watch”.", cuHours: "Notify after silence longer than", cuHoursHelp: "It starts at 26 hours, which means two missed adverts, because repeaters usually announce themselves every 12 hours. Distant ones are heard less often. The hint covers the last 30 days, outages included.", cuUsual: "Heard on average every", cuLongest: "longest gap", cuOften: "less than an hour", cuLearning: "After a few days of listening the chat will suggest a time.", cuFit: "Set to", cuOn: "Watch", cuOff: "Stop watching", cuQuiet: "quiet", cuNever: "not heard yet", hoursShort: "h", trTitle: "Range test", trHelp: "Sends a few short messages and counts which repeaters repeated them. Run it before and after changing the antenna, then compare.", trLabel: "Name of the setup", trLabelHint: "e.g. 7 m mast", trChannel: "Channel", trCount: "How many messages", trGap: "Every", trStart: "Start the test", trSure: "This transmits. Are you sure?", trStop: "Stop", trSent: "Sent", trHeard: "Repeated messages", trStopped: "Stopped", trFailed: "Stopped by an error", trNoLabel: "no name", trNone: "No tests yet.", e_trial_public: "No tests on the Public channel, because everyone reads it.", e_trial_busy: "A test is already running.", showDistance: "Distance next to messages", showDistanceHelp: "Approximate, counted along the repeaters. Usually from the first one, because senders rarely share their position.", kmAbout: "about", kmLeast: "over", kmUnder: "under", kmFar: "Distance", kmLeastLong: "at least", kmRoute: "along the route", kmLine: "in a straight line", kmFromMe: "from your node", rtShow: "Show on the map", rtTitle: "Route of the message", rtSender: "sender", rtMe: "your node", rtNoPlace: "position unknown", rtDashed: "Dotted line: there was a repeater in between whose position is not known.", rtTiles: "Map background", rtTilesHelp: "Your Home Assistant downloads the OpenStreetMap map. Without it only the line is shown.", rtNoTiles: "The map background needs Home Assistant 2026.9 or newer and internet access.", rtKnown: "Repeaters unknown: a message sent by a known route does not carry their list.", sentAt: "sent", gotAt: "received", nmTitle: "Network map", nmNode: "Node", nmFar: "through other repeaters", nmFarLong: "your node does not hear it directly, only through other repeaters", nmQuiet: "silent for over 24 hours", nmLinks: "Show routes from the last hour", nmHide: "Hide silent ones", nmPick: "Tap a repeater to see the details.", nmCount: "Repeaters on the map", nmMissing: "Without a certain position", nmFrom: "from your node", nmAverage: "24-hour average", nmAll: "Show all", nmNothing: "The chat does not know the position of any repeater it has heard yet. It learns most of them from the official MeshCore map list, on this page under “Repeater names”.", rtOff: "Route unknown: the node most likely received it while Home Assistant was not running.", rtLost: "The node did not report the route. This is usual for a long message that came through many repeaters.", rtNothing: "The position of none of these repeaters is known.", rtIn: "Zoom in", rtOut: "Zoom out", rcTitle: "Range records", rcHelp: "The longest way of a message, from the first repeater to your node. Only routes where every repeater is known are counted.", rcOn: "Keep records", rcNotify: "Notify about a new all-time record", rcCount: "Count on channels", rc_day: "Today", rc_month: "This month", rc_best: "Record", rcNone: "nothing yet", rcClear: "Clear records", rcClearSure: "Really clear?", rcClearHelp: "After clearing, only new messages count.", collapse: "Collapse conversations without new messages", collapseHelp: "A collapsed conversation is one line without text.", badge: "Number of new messages in the sidebar", b_all: "everything not muted", b_important: "private and alarm", b_private: "private only", b_off: "do not show", badgeHelp: "Next to the name “Radio chat”. Private means conversations and channels with a secret key. A fresh alarm counts from a muted channel too, unless you choose “private only”.",
  startFilter: "Show at start", thisChat: "this conversation", modeHelp: "Muted ones are not counted as new and stay at the end.", place: "position", up: "up", down: "down",
  color: "Colour", c_mine: "my messages", c_other: "other messages", c_new: "new", c_alarm: "emergency", themeColors: "Restore theme colours",
  myIcons: "My emoji, separated by spaces", hiddenChats: "Hidden conversations", show: "Show", close: "Close",
  newChat: "New conversation or person", g_private: "Private", g_public: "Public", g_test: "Test", byNew: "newest", byOwn: "own order", sortTitle: "Change the order in this group", groups: "Groups in the list", dragHelp: "With own order drag a conversation with the mouse or use “up” and “down” in “My chat”.", inTest: "in the test group", sentBy: "Sent by", ruleOf: "Rule", through: "via", via: "Sends", accountNode: "Sends through node", anyNode: "any, chosen while writing", accountNodeHelp: "This account sends only through the selected node. When it is down, the chat says it is unavailable.", nodesOn: "Connected nodes", heardBy: "Received by", nodeHelp: "To add another node: Settings → Devices & services → Mesh Radio Chat + Bot → three-dot menu → Reconfigure. The node must be in the MeshCore integration first.", addContact: "Add contact", writeTo: "Write privately", herMessages: "Show messages from this person", key: "key", samePerson: "Several people use this name. Choose by key.", advertWhy: "so this person can add you", notHeard: "This person cannot be added until they send an advert. Send yours so they can add you.", findPerson: "Find a person", addToNode: "Add to node", notAdded: "heard, not added yet",
  accessHelp: "A new channel is visible only to administrators at first.", adminAll: "An administrator sees all conversations and settings.",
  everyone: "Everyone on the network can read it", signHelp: "Several people may send through one node, so the signature says who is writing.", receiver: "The receiver sees", example: "Home at 5 pm", noSign: "no signature",
  channels: "Channels and regions", channelsHelp: "Channels and contacts come straight from the node. Add a channel with a secret key in the MeshCore app.",
  regionHelp: "Only repeaters with the same region pass such a message on. With a wrong region it may reach nobody.",
  defaultRegion: "Region for new channels", addChannel: "Add channel", channelName: "Channel name, e.g. #local", add: "Add", advert: "Send advert", advertHelp: "An advert announces your node. Once in a while is enough.", sent: "Sent",
  small: "short history", smallHelp: "For busy test channels.",
  alarm: "Emergency channel", none: "none", alarmHours: "Highlight a message for", hours: "h",
  radio: "Node and radio", snr: "Signal (SNR) of the most often heard repeaters", noRelays: "No data yet. It is collected since the chat started.", average: "average", packets: "packets", snrHourly: "SNR in dB, hourly average. Higher is better.", advertChat: "Someone missing? They appear here once they send an advert. To let them add you, send yours.", reboot: "Restart node", rebootSure: "Really restart?",
  history: "History", months: "Keep messages for", monthsUnit: "months", limits: "Most messages, common scale from 50 to 1000", limit: "Normal channel", limitSmall: "Channel with short history", limitDirect: "Direct conversation", historyHelp: "Older messages are removed automatically, only from Home Assistant.",
  recommended: "Recommended", reset: "Restore default", saved: "Saved", openChat: "Open chat", noNew: "No new messages", mutedSep: "Muted",
  hideAccount: "Hide this account from the list", unhideAccount: "Show this account in the list", moreAccounts: "Show hidden", lessAccounts: "Hide again", hideHelp: "Hiding only tidies this list. Permissions stay the same.",
  phone: "Phone for notifications", noPhone: "no notifications", phoneHelp: "Notifications start only after a phone is selected. Everyone sets the details in “My chat”.", offlineAfter: "Notify about a missing node after",
  nDirect: "Notify: direct messages", nMention: "Notify when someone writes the node name", nAlarm: "Notify: emergency channel", nOffline: "Notify about a missing node", nFailed: "Notify when a message was not sent", nChannel: "Notify", nNone: "Phone notifications: an administrator can assign your phone in the chat settings.",
  battery: "Battery", noise: "Noise floor", lastSnr: "Last SNR", lastRssi: "Last RSSI", received: "Received", sentCount: "Sent", days3: "3 days", days7: "7 days", h24: "24 h",
  nodeTab: "Nodes", myNode: "My node", oneClient: "Do not connect to this node with the MeshCore app: it would take the messages away from the chat.", signal: "Signal", relays: "Repeaters", contacts: "Contacts", retry: "Try again", save: "Save", unknown: "unknown", ago: "ago", readAt: "read", u_d: "days", u_d1: "day", u_h: "h", u_min: "min",
  model: "Board", version: "Firmware", radioSet: "Radio", radioHelp: "Change the frequency and other radio parameters in the MeshCore app. A wrong value cuts you off the network.", nodeName: "Name", nodeNameHelp: "Better not to change it without need: others know you by this name, and entities in Home Assistant keep the old one. A longer name leaves less room for a message.", relayNameHelp: "Best set before adding the repeater to the MeshCore integration, because its entities take the name from that moment.", fromMap: "Pick on the map", mapHelp: "Move the marker or find an address, then click “Save position”.", noMap: "The map did not load. Type the coordinates.", firstNode: "sends by default", viaNode: "through node", notRead: "not read yet", stale: "The chat was updated. Reload the page.", reload: "Reload",
  tx: "Transmit power", txHelp: "Higher: longer range and more power used. Whether it is allowed also depends on the antenna and cable. See the result below.", position: "Position: latitude and longitude", lat: "Latitude", lon: "Longitude", savePosition: "Save position", fromHa: "Use the Home Assistant position", share: "Include position in adverts", shareHelp: "Everyone on the network will see where the node is.",
  auto: "Add heard contacts automatically", autoAll: "all", autoPeople: "people only", autoNone: "none, I add them myself", autoOther: "custom choice from the app", autoHelp: "With “people only” the node does not fill up with repeaters. Their names still show in message routes.", clock: "Node clock", clockOk: "correct", clockOff: "is off by", setClock: "Set clock",
  tPerson: "person", tRelay: "repeater", tRoom: "room server", tSensor: "sensor", tOther: "other", kPeople: "People", kOther: "Other", heard: "heard", neverHeard: "never heard", ownRelay: "yours, added in MeshCore", inNode: "On the node", contactsHelp: "A removed contact shows up as heard again after its next advert. Conversations are kept.", findContact: "Find a contact", notHeardFor: "Not heard for", choose: "Select", chooseHelp: "People are not selected, choose them yourself.", noOld: "There are no such contacts.", removeChosen: "Remove selected", removeSure: "Really remove from the node?", clear: "Clear", removing: "Removing", removed: "Removed",
  noRelay: "You have no repeater to manage yet. Add it in the MeshCore integration:", add1: "Settings → Devices & services → MeshCore → Configure.", add2: "“Add Repeater Station” and pick the repeater.", add3: "Enter its password. It stays in the MeshCore integration, this integration does not know it.",
  state: "Status", refresh: "Read again", uptime: "Running for", airtime: "Time on air", neighbours: "Hears directly", noNeighbours: "Nobody so far.", relaySettings: "Repeater settings", readAll2: "Read", readHelp: "Every setting is a separate question over the radio, so reading takes up to a few minutes.", on: "on", off: "off", turnOn: "Turn on", turnOff: "Turn off",
  repeat: "Repeating", repeatHelp: "When off, the repeater still answers but helps nobody.", repeatSure: "Really stop repeating?", floodAdvert: "Advert to the whole network every", floodAdvertHelp: "Rarely is enough. The whole network repeats each one.", nearAdvert: "Advert to neighbours every", floodMax: "Repeat messages up to hops", floodMaxHelp: "Lower: less traffic, but far messages will not pass.", floodUnscoped: "Without region: repeat up to hops", floodUnscopedHelp: "A low value protects the network from messages sent without a region.", hash: "Route hash", hash1: "1 byte", hash2: "2 bytes", hash3: "3 bytes", hashHelp: "A longer hash tells repeaters in a route apart better.", loop: "Loop detection", loop1: "minimal", loop2: "moderate", loop3: "strict", loopHelp: "Drops a message that comes back to the same repeater.",
  relayRegions: "Regions", relayRegionsHelp: "Regions that are on are passed on. A long list may be cut, because an answer has at most 160 characters.", unscoped: "Messages without a region", regionName: "Region name, e.g. local", remove: "remove", sureShort: "really?", orders: "Commands", advertNear: "Advert to neighbours", login: "Log in again", loginHelp: "When the repeater does not answer, log in again. MeshCore supplies the password, this integration does not know it.", rebootRelay: "Restart repeater", rebooting: "Sent. The repeater will be back shortly", waitingRelay: "Waiting for an answer over the radio…", doneOk: "Done", noRoute: "route unknown",
  e_no_reply: "The repeater did not answer. It may be out of range, or you may need to log in again.", e_refused: "The repeater refused:", e_bad_value: "This value is not allowed.", e_no_relay: "This repeater is not in the MeshCore integration.", e_no_login: "Login failed. Check the password in the MeshCore integration.",
  e_too_long: "The message is too long.", e_empty: "Write something.", e_not_allowed: "You have no access to this conversation.", e_no_channel: "The channel is not on the node.", e_no_contact: "The contact is not on the node.", e_contact_not_found: "The contact is not on the node.",
  nodeDown: "is unavailable. Messages cannot be sent now.", e_node_down: "The node is unavailable. The message was not sent.", node1: "Node",
  erp: "Radiated power", erpNeed: "Enter the antenna gain to calculate the radiated power and check the limit.", erpDevice: "Choose the device and enter the antenna gain to calculate the radiated power and check the limit.", erpOver: "Over the limit by", erpSet: "Set the power to at most", erpNever: "This antenna cannot stay within the limit.", erpOk: "Within the limit, margin", erpLimit: "Limit for this frequency in Europe", erpDuty: "transmitting at most", erpNoBand: "I do not know the limit for this frequency or country. Check your regulations.", sPower: "Power and antenna", sPosition: "Position", sClock: "Clock and commands", sMissing: "Missing node notification", sForward: "Forwarding", sAdverts: "Adverts", sPermissions: "Channel access", sPhone: "Phone notifications", sNewChannel: "New channel", sWhere: "Where and when", erpEdit: "Change", erpGive: "Enter antenna and cable", erpDone: "Done", erpMore: "More: amplifier, filter, connectors", erpAntenna: "antenna", erpCableShort: "cable", erpAmp: "External amplifier: gain (dB)", erpAmpMax: "External amplifier: maximum power (dBm)", erpAmpMaxHelp: "The amplifier adds no more power above this value. Empty means no ceiling.", erpFilter: "Filter: loss (dB)", erpPlugs: "Connectors (count, about 0.2 dB each)", erpUnit: "Unit", erpSteps: "Step by step", stepAmp: "amplifier", stepFilter: "filter", stepPlugs: "connectors", stepErp: "conversion to ERP", erpRough: "Only an approximate power is known for this device, so the result is rough.",
  erpBoard: "Device", erpChoose: "choose", erpPlain: "without an amplifier (e.g. Heltec V3, RAK4631, T-Echo)", erpOther: "other with an amplifier (e.g. T-Beam 1W, Ikoka, Station G3)", erpBoost: "Amplification (dB)", erpBoostHelp: "How much more power there is at the connector than the setting says. See the device description.", erpGain: "Antenna gain", erpGainHelp: "From the antenna description. A small bundled antenna usually has about 2 dBi.", erpCable: "Antenna cable", erpNoCable: "no cable", erpOwnLoss: "other, I know the loss", erpLossField: "Loss in the cable (dB)", erpMetres: "Cable length (m)", erpHelp: "This is an estimate accurate to about 1–2 dB, not a measurement. Limits: ERC/REC 70-03, the rules in your country may differ.",
  bot: "Bot", botOn: "The bot replies", botHelp: "The bot follows only its own rules and never writes on Public.", control: "Control", modeAsk: "What should the bot do?", modeAskHelp: "You can change this at any time. Until you choose, the bot only replies.", modeNow: "Mode", modeChange: "Change", modeClose: "Close", modeTip: "recommended for control", mode_: "not chosen, only replies", mode_reply: "Only replies", mode_careful: "Controls carefully", mode_full: "Controls without limits", mode_reply_h: "Replies to words such as “test”. Controls nothing in the home.", mode_careful_h: "Lights, scenes, heating and more. Gates and blinds only with a code and on a channel with a secret key. Locks and the alarm are not available.", mode_full_h: "All devices, including locks and the alarm. Risky ones show a red warning and the decision is yours.", modeOff: "Rules that do not fit the new mode are turned off, not deleted.",
  safety: "Rules and safety", safetyMore: "Full description with examples", sr1h: "Always, in every mode", sr1: "The bot never writes on Public and never controls the home from Public or channels with #, because anyone can write there. It does not tell strangers about people, locations, locks, doors, windows, motion, the alarm, cameras or the calendar.", sr2h: "Code", sr2: "Your own, 4–8 digits, written at the end of the command, e.g. “open gate 4821”. It protects against someone who knows the command but not the code. Everyone on the channel can see it, so do not use your alarm or phone PIN. After 5 wrong codes within an hour the rule goes silent.", sr3h: "Who may control", sr3: "Privately only the chosen people, recognised by the device key, not the name. Untick a lost device. On a channel with a secret key, anyone who has its key can control.", sr4h: "Recordings", sr4: "An encrypted message can be recorded and sent again, even without understanding it. On a channel the bot detects this: a command works once and at most 5 minutes after sending. For private messages MeshCore gives no sending time, so a recording could work. For important things use a channel with a secret key and a code.", sr5h: "Risk", sr5: "The integration recognises devices by their type in Home Assistant and looks inside scripts, scenes, automations and groups. It cannot detect everything, e.g. a lock wired to an ordinary switch. The decision is yours.",
  riskHead: "Risky action", riskText: "This may open your home or turn off the alarm. Set a code and use a channel with a secret key.", riskDirect: "In private messages a recorded command may work a second time.", riskAck: "I understand the risk", riskUses: "Uses", noticeText: "If this opens a door or a gate, set a code and use a channel with a secret key.", noticeHidden: "It is not visible what this uses. Check that it does not open a door or turn off the alarm.", alarmPin: "If the alarm needs a PIN, run it with your own script. The PIN then stays in Home Assistant.", riskMark: "risky", ruleOff: "Turned off", controlHidden: "Change the bot mode to enable control.",
  s_media_play: "play", s_media_pause: "pause", s_media_stop: "stop", s_stop: "stop", s_return_to_base: "return to base", s_start_mowing: "start mowing", s_pause: "pause", s_dock: "return to base", s_open_valve: "open", s_close_valve: "close", s_stop_cover: "stop", s_lock: "lock", s_unlock: "unlock", s_open: "open the door", s_alarm_arm_home: "arm, home", s_alarm_arm_away: "arm", s_alarm_arm_night: "arm for the night", s_alarm_disarm: "disarm", whatDoes: "What it does", onlyReply: "Only replies", doesControl: "Controls the home and replies", controlWhere: "Control works only on a channel with a secret key and privately from chosen people. This cannot be turned off. The command must be the whole message.", entity: "What to control", entityHelp: "A device, scene, script or automation.", kind: "Kind", k_all: "everything", k_light: "Lights", k_switch: "Switches", k_scene: "Scenes and scripts", k_automation: "Automations", k_button: "Buttons", k_climate: "Heating and climate", k_media: "Media", k_vacuum: "Vacuums and mowers", k_cover: "Gates, blinds, valves", k_lock: "Locks and alarm", k_siren: "Sirens", autoHelp2: "Runs only the actions, without checking the conditions of the automation. An automation meant “only at night” will also run during the day. A script is safer.", serviceDo: "Action", s_turn_on: "turn on", s_turn_off: "turn off", s_trigger: "run", s_press: "press", s_open_cover: "open", s_close_cover: "close", s_start: "run", codeLabel: "Code (4–8 digits, optional)", codeHelp: "Written at the end, e.g. “open gate 4821”. Everyone on the channel can see it, so do not use your alarm or phone PIN.", codeKept: "saved, enter a new one to change it", codeRemove: "Remove code", whoMay: "Private messages from", whoHelp: "The device key counts, not the name. Untick a lost device. With nobody chosen anyone can get a reply, but nobody can control.", tryNow: "Try it now", tryHelp: "Really performs the action, but sends nothing over the radio.", trying: "Checking…", tryResult: "Result", copyRule: "Duplicate rule", copyOf: "copy", addLight: "Example: turn on a light", lightRule: "Turn on the light", lightWords: "light on", lightAnswer: "Light", ins_result: "result", resultHelp: "{result} is the state of the device checked after the action, e.g. “on” or “failed”. Scripts, scenes, automations and buttons have no such state, so the bot writes “started”. Use “Check the effect” to be sure.", checkOn: "Check the effect", checkHelp: "The bot waits until the chosen entity shows the expected state and only then replies “confirmed” or “not confirmed”. Without this it checks the device itself.", checkWhat: "What to check", checkState: "Expected state", checkNow: "now", checkWait: "Wait at most", checkSkip: "Do nothing if the state already matches", checkSkipHelp: "Important for a one-button gate: “open” would close an open gate. The bot then replies “no change”.", botOther: "Already running another bot on the same channels? Turn it off first, or both will reply.", rules: "Rules", noRules: "No rules yet. Start with a ready one or add an empty one.", addReady: "Ready-made: reply to a test", addRule: "Empty rule", skipBots: "Do not reply to senders with this text in the name", skipHelp: "Separated by commas. Two bots would reply to each other forever, so messages starting with 🤖 are skipped too.", testRule: "Link test",
  usMessages: "Messages in history", usChat: "chat", usChats: "chats", usChatsMany: "chats", usPackets: "Radio packets", usHour: "per hour", usRelays: "Known repeaters", usHeard: "heard:", usFromMap: "from the map:", usMap: "Last map download", copies: "Copy of settings", copiesHelp: "Before every new version the chat keeps a copy of its settings, accounts and bot rules. It keeps the last two. Chat history does not change, and after restoring, the current settings become a copy, so you can go back.", copyVersion: "version", copyEarlier: "earlier version", copyRestore: "Restore", copySure: "Really restore?", copyNone: "The first copy will be made at the next update.",
  ruleList: "Rule list", addNew: "Add a rule", pickRule: "Choose a rule from the list or add a new one.", foldWhere: "Where it listens and what it reacts to", foldDoes: "What it does and replies", botSetup: "Bot settings", mayDo: "What the bot may do", keepLog: "How many log entries to keep", keepHelp: "After lowering it, the oldest entries disappear at once.", clearLog: "Clear the log", clearSure: "Really clear the log?", clearHelp: "Rule limits keep counting.", logRule: "Rule", logResult: "Result", logAll: "all", lr_: "everything", lr_done: "replied", lr_skipped: "skipped", lr_error: "error", logReplied: "replied", logOlder: "Show older", logNone: "Nothing matches the filters.", logNoneRule: "This rule has not done anything yet.", logRecent: "Recent", logWhole: "Whole log of this rule", ruleGone: "deleted",
  botLog: "Log", noBotLog: "The bot has not done anything yet.", botWaiting: "waiting to be sent", ruleName: "Rule name", newRule: "New rule", whereHears: "Where it listens (one or more)", directRule: "Private messages", publicNote: "Anyone in the network can get this reply. The bot will not give people, locations, locks, doors, windows, motion or the alarm here.", fromNode: "Replies from node", nodeHeard: "the one that heard it", whenReacts: "When it reacts", mWhole: "the whole message is", mStart: "the message starts with", mContains: "the message contains", wordsComma: "What it reacts to", wordsHelp: "Any one of these is enough, separate them with commas, e.g. “light on, turn on the light”. The exact phrase counts, including accented letters. Letter case and a final full stop do not matter.", answerText: "Reply", insState: "Home Assistant state", rounding: "Decimal places", asIs: "unchanged", insertEntity: "Insert state", preview: "Preview with an example message", tooLongCut: "When the reply is too long, the bot leaves out in turn: the first repeater, the whole route, SNR, distance.",
  ins_sender: "sender", ins_time: "time", ins_channel: "channel", ins_hops: "hops", ins_snr: "SNR", ins_route: "route", ins_relays: "all repeaters", ins_distance: "distance", distHow: "How to count the distance", d_auto: "along the route, or a straight line if not possible", d_route: "along the route only", d_line: "straight line only", distHelp: "The number is approximate. Senders rarely share their position, so it is usually counted from the first repeater. When part of the route is unknown, the bot writes “at least”, and when nothing is known, it leaves the distance out. It knows the most repeaters when the official map is on in Settings. Your position is used only if your node broadcasts it itself.", ruleLimits: "Limits of this rule", lim_hops: "Reply up to", lim_hops_any: "Hops: no limit", lim_hops_h: "Higher: distant senders get a reply too. Does not apply to private messages.", lim_delay: "Random wait up to", lim_delay_h: "Higher: less chance of sending together with another bot.", lim_gap: "Pause between replies", lim_gap_h: "Separately on every channel. Higher: less airtime used.", lim_person: "Same person not before", lim_person_h: "0 means no waiting.", lim_day: "Most per day", lim_day_h: "Separately on every channel.", lim_length: "Longest reply", lim_length_h: "Lower: shorter airtime and a better chance to get through.",
  saveRule: "Save rule", ruleSaved: "Saved ✓", unsaved: "There are unsaved changes.", deleteRule: "Delete rule", deleteRuleSure: "Really delete the rule?", discard: "Discard changes?",
  x_old: "old message", x_hops: "too many hops", x_gap: "pause too short", x_person: "same person too soon", x_day: "daily limit", x_off: "rule turned off or changed", x_secret: "data about the home", x_too_long: "reply too long", a_ok: "done", a_done: "started", a_sent: "command sent", a_confirmed: "confirmed", a_same: "no change", a_unconfirmed: "not confirmed", a_failed: "failed", x_who: "this person is not allowed", x_code: "wrong or missing code", x_locked: "too many wrong codes, paused for an hour", x_again: "repeated command", x_clock: "sender clock is wrong or an old recording", x_control_off: "the bot mode does not allow control", x_risk: "the mode rules no longer allow this", x_restart: "interrupted by a restart", x_other: "not sent",
  e_bot_no_words: "Enter at least one word.", e_bot_check: "Choose what to check and the expected state.", e_bot_action: "Choose what to control and an action.", e_bot_control_public: "A public channel cannot control the home.", e_bot_control_who: "Choose the people who may control privately.", e_bot_control_mode: "The current bot mode does not allow control.", e_bot_control_locked: "Locks and the alarm are not available in the careful mode.", e_bot_control_ack: "Tick “I understand the risk”.", e_bot_control_code: "In the careful mode gates and blinds need a code and work only on a channel with a secret key, not privately.", e_bot_code_again: "Enter the code again.", e_bot_no_answer: "Enter the reply.", e_bot_no_chats: "Choose where the rule listens.", e_bot_bad_insert: "The reply contains an unknown insert in { }.", e_bot_secret: "People, locations, locks, doors, windows, motion and the alarm may only go to a channel with a secret key. Remove this entity, or the public channel and private messages.",
  e_no_node: "The MeshCore integration is not running.", e_not_connected: "The node is not connected.", e_traffic_policy: "MeshCore sending limit reached. Try later.", e_rejected: "The node rejected the message.", e_no_slot: "No free channel slot on the node.", e_channel_exists: "The channel already exists.", e_invalid_format: "Invalid value.", e_failed: "It did not work. Try again.",
};
export const TEXTS = { pl, en };
let language = "en";
export const setLanguage = (code) => { language = String(code || "").startsWith("pl") ? "pl" : "en"; };
export const t = (key) => TEXTS[language][key] ?? key;
export const locale = () => language;

// 1 nowa, 2 nowe, 5 nowych, 12 nowych, 22 nowe
const form = (n, one, few, many) => (n === 1 ? one : n % 10 >= 2 && n % 10 <= 4 && (n % 100 < 12 || n % 100 > 14) ? few : many);
export const newCount = (n) => (language === "pl" ? `${n} ${form(n, "nowa", "nowe", "nowych")}` : `${n} new`);
export const hopCount = (n) => (language === "pl" ? `${n} ${form(n, "hop", "hopy", "hopów")}` : `${n} ${n === 1 ? "hop" : "hops"}`);
export const repeatCount = (n) => (language === "pl"
  ? `${form(n, "powtórzył", "powtórzyły", "powtórzyło")} ${n} ${form(n, "przekaźnik", "przekaźniki", "przekaźników")}`
  : `repeated by ${n} ${n === 1 ? "repeater" : "repeaters"}`);
export const decimal = (value) => String(value).replace(".", language === "pl" ? "," : ".").replace("-", "−");

export const bytes = (text) => new TextEncoder().encode(text).length;
export const sameDay = (a, b) => new Date(a * 1000).toDateString() === new Date(b * 1000).toDateString();
export const clock = (sec) => new Date(sec * 1000).toLocaleTimeString(language, { hour: "2-digit", minute: "2-digit" });
export const day = (sec) => {
  const date = new Date(sec * 1000), now = new Date();
  if (date.toDateString() === now.toDateString()) return t("today");
  now.setDate(now.getDate() - 1);
  if (date.toDateString() === now.toDateString()) return t("yesterday");
  return date.toLocaleDateString(language, { weekday: "long", day: "numeric", month: "long" });
};
export const when = (sec) => (sameDay(sec, Date.now() / 1000) ? clock(sec)
  : new Date(sec * 1000).toLocaleDateString(language, { day: "2-digit", month: "2-digit" }));

// Mapa z Home Assistanta. Wczytuje się dopiero przy pierwszym użyciu edytora kart
export const mapPicker = async () => {
  if (customElements.get("ha-selector")) return true;
  try {
    const helpers = await window.loadCardHelpers?.();
    const card = await helpers?.createCardElement({ type: "tile", entity: "sun.sun" });
    await card?.constructor.getConfigElement?.();
  } catch (err) { /* bez mapy zostają pola do wpisania */ }
  await Promise.race([customElements.whenDefined("ha-selector"), new Promise((done) => setTimeout(done, 3000))]);
  return !!customElements.get("ha-selector");
};

// Długa przerwa między advertami, bo każdy idzie przez całą sieć
export const advertButton = (client, report, node) => {
  const button = el("button", { class: "b", type: "button", onclick: async () => {
    button.disabled = true;
    report("");
    try {
      await client.call("node", { action: "advert", ...(node && { node }) });
      button.textContent = `${t("advert")} ✓`;
      setTimeout(() => { button.disabled = false; button.textContent = t("advert"); }, 60000);
    } catch (err) { report(problem(err)); button.disabled = false; }
  } }, t("advert"));
  return button;
};

export const el = (tag, props = {}, ...children) => {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === undefined || value === null) continue;
    if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "class") node.className = value;
    else if (key === "style" || key === "for" || key === "role" || key.startsWith("aria-")) node.setAttribute(key, value);
    else node[key] = value;
  }
  node.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  return node;
};

// Adresy klikalne, reszta zawsze jako zwykły tekst: wiadomości piszą obcy ludzie
export const linkify = (text) => text.split(/(https?:\/\/[^\s<>"]+[^\s<>".,;:!?)\]])/g).map((part, index) => (index % 2
  ? el("a", { href: part, target: "_blank", rel: "noopener noreferrer" }, part) : part));

export const isMine = (msg, me) => !!msg.o && msg.u === me;
export const isUnread = (msg, me) => !msg.o || (!!msg.u && msg.u !== me);
export const author = (msg, me) => (isMine(msg, me) ? t("me") : (msg.o && msg.n) || msg.s || "?");
// Podpis pokazujemy jako autora, więc z treści znika
export const body = (msg) => (msg.g && msg.m.startsWith(`${msg.g} `) ? msg.m.slice(msg.g.length + 1) : msg.m);
export const modeOf = (prefs, conv) => prefs.modes[conv.id] || (conv.small ? "muted" : "normal");
export const alarmFresh = (state, conv, now = Date.now() / 1000) => conv.name === state.alarm.channel && !conv.private
  && !!conv.last && !conv.last.o && now - conv.last.t < state.alarm.hours * 3600;

// Kolejność listy: świeży alarm, nowe, reszta, wyciszone. W grupie własna kolejność, potem czas.
export const groupOf = (state, conv) => (conv.private || !conv.public ? "private" : state.prefs.test.includes(conv.id) ? "test" : "public");
const place = (state, conv) => { const i = state.prefs.order.indexOf(conv.id); return i < 0 ? 1e6 : i; };
const newest = (a, b) => (b.last?.t || 0) - (a.last?.t || 0) || a.name.localeCompare(b.name);
// Własna kolejność jest stała: nowa wiadomość tylko zapala licznik
export const sortConvs = (state, convs, own = false) => [...convs].sort((a, b) => (own ? place(state, a) - place(state, b)
  : (modeOf(state.prefs, a) === "muted") - (modeOf(state.prefs, b) === "muted")) || newest(a, b));
// Świeży alarm zawsze na samej górze, poza grupami
export const groupConvs = (state, convs) => {
  const alarm = convs.filter((conv) => alarmFresh(state, conv));
  return { alarm, groups: state.prefs.groups.map((id) => ({ id, own: state.prefs.sort[id] === "own", convs: sortConvs(state, convs.filter((conv) => !alarm.includes(conv) && groupOf(state, conv) === id), state.prefs.sort[id] === "own") })).filter((group) => group.convs.length) };
};
export const nodeName = (state, tag) => state.nodes.find((node) => node.tag === tag)?.name || tag;
export const filterConvs = (state, filter) => state.convs.filter((conv) => {
  const mode = modeOf(state.prefs, conv);
  if (mode === "hidden" && !alarmFresh(state, conv)) return false;
  if (filter === "new") return conv.unread > 0 && mode === "normal";
  return filter !== "private" || conv.private || !conv.public;
});

// Zapas do najsłabszego sygnału, który da się odebrać. Zależy od SF, więc progi same pasują do sieci
const LIMITS = { 5: -2.5, 6: -5, 7: -7.5, 8: -10, 9: -12.5, 10: -15, 11: -17.5, 12: -20 };
export const SIGNAL = ["#43a047", "#fbc02d", "#fb8c00", "#e53935"];
export const signalLevels = (state, tag) => {
  const node = state?.nodes.find((item) => item.tag === tag) || state?.nodes[0], limit = LIMITS[node?.sf] ?? -10;
  return [limit + 10, limit + 5, limit + 2];
};
export const signal = (value, state, tag) => { const found = signalLevels(state, tag).findIndex((low) => value >= low); return found < 0 ? 3 : found; };
export const snr = (value, state, tag, prefix = "SNR ") => {
  const text = `${prefix}${decimal(value)} dB`;
  if (state?.prefs.signal === false) return text;
  const level = signal(value, state, tag);
  return el("span", { title: t(`sig${level}`) }, el("i", { class: "sig", role: "img", "aria-label": t(`sig${level}`), style: `background:${SIGNAL[level]}`, onclick: (ev) => { const mark = ev.currentTarget; mark.nextSibling.textContent = mark.nextSibling.textContent === text ? `${text}, ${t(`sig${level}`)}` : text; } }), text);
};

// [rodzaj, km] z serwera: krótko przy wiadomości, pełnym zdaniem w szczegółach
export const distance = ([kind, km], full = false) => {
  const least = kind === "least", number = least ? Math.floor(km) : Math.round(km);
  const text = km < 1 ? `${t("kmUnder")} 1 km` : `${t(least ? (full ? "kmLeastLong" : "kmLeast") : "kmAbout")} ${number} km`;
  return full ? `${t("kmFar")}: ${text} ${t(kind === "line" ? "kmLine" : "kmRoute")}` : text;
};

// Liczba przy nazwie w menu bocznym
export const badgeCount = (state) => {
  const kind = state.prefs.badge || "all";
  if (kind === "off") return 0;
  return state.convs.filter((conv) => {
    const own = groupOf(state, conv) === "private", alarm = conv.name === state.alarm.channel;
    if (kind !== "private" && alarmFresh(state, conv)) return true;
    return modeOf(state.prefs, conv) === "normal" && (kind === "all" || own || (kind === "important" && alarm));
  }).reduce((sum, conv) => sum + conv.unread, 0);
};

// Czytelny tekst na kolorze wybranym przez użytkownika
export const textOn = (hex) => {
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16) / 255).map((c) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.18 ? "#111111" : "#ffffff";
};
// Dowolny zapis koloru na #rrggbb
export const toHex = (color) => {
  const pen = document.createElement("canvas").getContext("2d");
  pen.fillStyle = color;
  pen.fillRect(0, 0, 1, 1);
  return `#${[...pen.getImageData(0, 0, 1, 1).data].slice(0, 3).map((value) => value.toString(16).padStart(2, "0")).join("")}`;
};
export const applyColors = (host, prefs) => {
  // Motywy często podają biały tekst nawet na żółtym przycisku
  const primary = getComputedStyle(host).getPropertyValue("--primary-color").trim();
  if (primary) host.style.setProperty("--mrc-on-primary", textOn(toHex(primary)));
  for (const key of ["mine", "other", "new", "alarm"]) {
    const color = prefs.colors[key];
    host.style[color ? "setProperty" : "removeProperty"](`--mrc-${key}`, color);
    host.style[color ? "setProperty" : "removeProperty"](`--mrc-${key}-text`, color && textOn(color));
  }
};

// Układ zakładek z kartami: Węzeł i Ustawienia
export const PAGE = `
:host{display:block}
main{max-width:1240px;margin:0 auto;padding:16px;display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,380px),1fr));gap:16px;align-items:start}
.col{display:flex;flex-direction:column;gap:16px;min-width:0}
.card{background:var(--ha-card-background,var(--card-background-color));border:1px solid var(--ha-card-border-color,var(--divider-color));border-radius:var(--ha-card-border-radius,12px);padding:16px;display:flex;flex-direction:column;gap:12px}
h2{margin:0;font-size:17px;font-weight:500}p{margin:0}.pills{display:flex;flex-wrap:wrap;gap:8px}
.lines{display:flex;flex-direction:column}.lines>*{border-top:1px solid var(--divider-color);padding:4px 0}
.scale{display:grid;grid-template-columns:1fr auto 1fr;gap:8px}.scale span:last-child{text-align:right}.stack{display:flex;flex-direction:column;gap:4px}
.sec{border-top:1px solid var(--divider-color);padding-top:14px;margin-top:4px;display:flex;flex-direction:column;gap:12px;min-width:0}.sec>h3{border:0;margin:0;padding:0;font-size:15px;font-weight:500;color:var(--secondary-text-color)}
.split>*+*{border-top:1px solid var(--divider-color);padding-top:12px;margin-top:4px}`;

// Część karty: cienka linia i mały nagłówek
export const part = (title, ...children) => el("section", { class: "sec" }, title && el("h3", {}, title), ...children);

export const CSS = `
:host{--c-mine:var(--mrc-mine,color-mix(in srgb,var(--primary-color) 28%,var(--card-background-color)));--c-mine-text:var(--mrc-mine-text,var(--primary-text-color));
--c-other:var(--mrc-other,var(--secondary-background-color));--c-other-text:var(--mrc-other-text,var(--primary-text-color));
--c-new:var(--mrc-new,var(--primary-color));--c-new-text:var(--mrc-new-text,var(--mrc-on-primary,var(--text-primary-color,#fff)));--c-alarm:var(--mrc-alarm,var(--error-color,#c62828));--c-alarm-text:var(--mrc-alarm-text,#fff);
color:var(--primary-text-color);font-family:var(--ha-font-family-body,Roboto,sans-serif)}
*{box-sizing:border-box}[hidden]{display:none!important}
button,input,select,textarea{font:inherit;color:inherit}button{cursor:pointer}button:disabled{opacity:.5;cursor:default}
:focus-visible{outline:2px solid var(--primary-color);outline-offset:2px}
.muted{color:var(--secondary-text-color);font-size:14px;line-height:1.45}
svg[role=img]{display:block;width:100%;max-width:640px;color:var(--secondary-text-color)}svg[role=img] text{fill:currentColor;font-size:12px}
.relays{display:flex;flex-direction:column;gap:8px;margin-top:12px}.relays>div{display:grid;grid-template-columns:14px minmax(0,1fr);gap:8px;overflow-wrap:anywhere}
.relays b{font-weight:500}.relays i{width:12px;height:12px;border-radius:50%;margin-top:5px}.relays i.dash{height:4px;border-radius:2px;margin-top:9px}
.b{background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:10px;padding:0 14px;min-height:44px}.b:hover:enabled{border-color:var(--primary-color)}
.go{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));border:0;border-radius:10px;padding:0 18px;min-height:44px;font-weight:500}
.field{background:var(--primary-background-color);border:1px solid var(--divider-color);border-radius:10px;padding:0 12px;min-height:44px;width:100%;min-width:0}
option{background:var(--card-background-color);color:var(--primary-text-color)}
.chip{background:var(--secondary-background-color);border:1px solid var(--divider-color);border-radius:18px;padding:0 12px;min-height:36px;font-size:14px}
.chip[aria-pressed=true]{background:var(--primary-color);color:var(--mrc-on-primary,var(--text-primary-color,#fff));border-color:var(--primary-color)}
.link{background:none;border:0;padding:6px 0;font-size:13px;color:var(--primary-color);text-decoration:underline}
.badge{flex:none;background:var(--c-new);color:var(--c-new-text);border-radius:11px;padding:2px 8px;font-size:13px;font-weight:700}.badge.quiet{background:var(--divider-color);color:var(--primary-text-color)}
input[type=range]{width:100%;height:28px;margin:0;accent-color:var(--primary-color)}
.sw{appearance:none;flex:none;margin:0;width:46px;height:26px;border-radius:13px;cursor:pointer;background:radial-gradient(circle at 13px 13px,#fff 9px,transparent 10px),var(--disabled-text-color,#888)}
.sw:checked{background:radial-gradient(circle at 33px 13px,#fff 9px,transparent 10px),var(--primary-color)}
.row{display:flex;align-items:center;justify-content:space-between;gap:16px;min-height:44px}
.sig{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px;vertical-align:-1px;box-shadow:0 0 0 1px rgba(0,0,0,.25);cursor:pointer}
.error{color:var(--error-color,#c62828);font-size:14px}`;

const PREFIX = "mesh_radio_chat/";
export const problem = (err) => t(`e_${err?.code}`) === `e_${err?.code}` ? t("e_failed") : t(`e_${err.code}`);

// Jedno połączenie na stronę, nawet gdy jest na niej kilka kart
export class Client {
  static get(hass) {
    const shared = (window.meshRadioChat ||= new Client());
    shared.hass = hass;
    setLanguage(hass.locale?.language || hass.language);
    if (shared.connection !== hass.connection) shared.start();
    return shared;
  }

  constructor() {
    this.cache = new Map();
    this.extra = new Map();
    this.drafts = new Map();
    this.listeners = new Set();
    this.state = null;
    this.failed = false;
  }

  // Własne ponawianie: po restarcie Home Assistanta czat rusza później niż strona
  start() {
    if (this.connection !== this.hass.connection) {
      this.connection = this.hass.connection;
      this.connection.addEventListener("ready", () => this.start());
    }
    clearTimeout(this.timer);
    this.connection.subscribeMessage((event) => this.receive(event), { type: `${PREFIX}subscribe` }, { resubscribe: false })
      .then(() => { this.failed = false; })
      .catch(() => {
        this.failed = true;
        this.emit({ type: "failed" });
        this.timer = setTimeout(() => this.start(), 10000);
      });
  }

  call(name, data = {}) { return this.hass.callWS({ type: PREFIX + name, ...data }); }
  listen(callback) { this.listeners.add(callback); return () => this.listeners.delete(callback); }
  emit(event) { for (const callback of [...this.listeners]) callback(event); }

  conv(id) { return this.state?.convs.find((conv) => conv.id === id) || this.extra.get(id); }

  receive(event) {
    const { type } = event;
    if (type === "state") {
      this.state = event;
      for (const id of this.cache.keys()) this.check(id);
    } else if (type === "stopped") {
      this.start();
      return;
    } else if (!this.state) return;
    else if (type === "message") {
      const conv = this.conv(event.conv);
      if (conv) {
        conv.last = event.msg;
        if (isUnread(event.msg, this.state.user.id)) conv.unread += 1;
      }
      const cached = this.cache.get(event.conv);
      if (cached && !cached.list.some((msg) => msg.i === event.msg.i)) cached.list.push(event.msg);
    } else if (type === "update") {
      for (const msg of [this.conv(event.conv)?.last, ...(this.cache.get(event.conv)?.list || [])]) if (msg?.i === event.id) {
        for (const key of ["x", "c", "st", "p", "r", "km"]) if (event[key]) msg[key] = event[key];
        if (event.p) delete msg.off;
      }
    } else if (type === "delete") {
      for (const cached of this.cache.values()) cached.list = cached.list.filter((msg) => !event.ids.includes(msg.i));
      for (const conv of this.state.convs) if (event.ids.includes(conv.last?.i)) conv.last = this.cache.get(conv.id)?.list.at(-1) || null;
    } else if (type === "read") {
      const conv = this.conv(event.conv);
      if (conv) Object.assign(conv, { unread: 0, since: event.since });
    } else if (type === "prefs") this.state.prefs = event.prefs;
    this.emit(event);
  }

  // Po przerwie w połączeniu mogło czegoś zabraknąć
  async check(id) {
    const cached = this.cache.get(id), last = this.conv(id)?.last;
    if (!this.conv(id)) { this.cache.delete(id); return; }
    if (last && !cached.list.some((msg) => msg.i === last.i)) {
      this.cache.delete(id);
      await this.load(id).catch(() => {});
      this.emit({ type: "loaded", conv: id });
    }
  }

  async load(id) {
    if (!this.cache.has(id)) {
      const page = await this.call("messages", { conv: id });
      this.cache.set(id, { list: page.messages, more: page.more });
    }
    return this.cache.get(id);
  }

  async older(id) {
    const cached = this.cache.get(id);
    const page = await this.call("messages", { conv: id, before: cached.list[0]?.i });
    cached.list = [...page.messages, ...cached.list];
    cached.more = page.more;
  }

  setPrefs(prefs) { return this.call("prefs", { prefs }); }
}

// Megafon przy kanale publicznym
export const horn = () => {
  const node = document.createElementNS("http://www.w3.org/2000/svg", "svg"), path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  node.setAttribute("viewBox", "0 0 24 24");
  node.setAttribute("aria-hidden", "true");
  path.setAttribute("d", "M12 8H4a2 2 0 0 0-2 2v4a2 2 0 0 0 2 2h1v4a1 1 0 0 0 1 1h2a1 1 0 0 0 1-1v-4h3l5 4V4l-5 4m9.5 4c0 1.71-.96 3.26-2.5 4V8c1.53.75 2.5 2.3 2.5 4z");
  node.append(path);
  return node;
};
