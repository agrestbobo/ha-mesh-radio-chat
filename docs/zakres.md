# Jak to działa: zasady i szczegóły

Lista funkcji jest w [README](../README.md), a opis każdego przycisku w czacie, pod **? Pomoc**.

## Czat

- Lista rozmów: nowe z podglądem, reszta w jednym wierszu. Ikona przed nazwą odróżnia osobę, kanał prywatny i kanał, który czyta każdy. Filtr: wszystkie, nowe, prywatne. Kanał zwykły, wyciszony lub ukryty.
- Pisanie: ikonki (grupy, ostatnie, moje) i licznik bajtów na żywo, z podpisem konta i `@[nazwa]`.
- Stan własnej wiadomości: czeka, ile przekaźników powtórzyło i które, dostarczona. Przy braku powtórzenia lub potwierdzenia „Wyślij ponownie”.
- Przy odpowiedzi bota nazwa węzła, który ją nadał („Bot przez …”). Przy kilku węzłach także przy wiadomościach domowników. W szczegółach węzeł i reguła bota.
- Baza przekaźników (Przekaźniki → Baza i mapa): wyszukiwanie, usuwanie wpisu lub całości, pamięć 30, 90, 180, 365 dni lub bez końca, nazwy z oficjalnej mapy codziennie, co tydzień, co miesiąc albo ręcznie.
- Cudza wiadomość: hopy, przybliżona odległość, trasa (także na mapie), SNR i „Odpowiedz”.
- Położenie przekaźnika: z jego advertu, także zapamiętane, a dopiero potem z oficjalnej mapy.
- Kolor SNR: zapas do najsłabszego możliwego odbioru przy danym SF. 10 dB i więcej zielony, od 5 żółty, od 2 pomarańczowy, mniej czerwony.
- Czujka: liczy adverty i podane dalej wiadomości. Po przerwie w pracy Home Assistanta albo węzła cisza liczy się od nowa. Czas jest osobny dla każdego przekaźnika, a podpowiedź to najdłuższa przerwa z 30 dni i ćwierć zapasu. Czat nie zmienia go sam, bo przyzwyczaiłby się do psującego się przekaźnika.
- Próba zasięgu: 3–10 wiadomości co 30–120 s, 20 ostatnich wyników.
- Rekordy zasięgu: dzień, miesiąc, wszech czasów, po pięć miejsc, każdy nadawca raz, osobno dla każdego węzła. Wybór kanałów, powiadomienie i czyszczenie. Trasa z krótkim, jednobajtowym skrótem się nie liczy, bo mógłby wskazać zły przekaźnik.
- Gdzie jest nadawca: położenie z jego advertu, a bez niego pierwszy przekaźnik z trasy tej wiadomości, z dopiskiem „przybliżone”. Gdy skrót pasuje do kilku przekaźników, czat nie zgaduje.
- Sprawdź trasę: „Automatycznie” wysyła pakiet dokładnie tą drogą, którą widać na stronie. Samo pokazanie drogi niczego nie nadaje.
- Klikalne linki, starsze wiadomości pogrupowane dniami, wyszukiwanie, usuwanie z historii.
- Kanał alarmowy: wyróżnienie przez wybrany czas i osobne powiadomienia.
- Powiadomienia na telefon z odpowiedzią: prywatne, wybrane kanały, oznaczenie, brak węzła.

## Bot

- Reguła słucha na jednym lub kilku kanałach. Reaguje na całą wiadomość, jej początek albo słowo w środku.
- Wstawki: nadawca, godzina, kanał, hopy, SNR, przekaźniki, trasa, odległość i dowolna encja Home Assistanta.
- Limity dla każdej reguły: hopy, losowe opóźnienie, przerwa, ta sama osoba, liczba na dobę.
- Trzy widoki: Reguły, Dziennik i Ustawienia bota. Dziennik ma filtr reguły i wyniku, trzyma od 50 do 1000 wpisów (domyślnie 200) i można go wyczyścić. Limity liczą się wtedy dalej.
- Podgląd odpowiedzi z licznikiem. Za długą odpowiedź bot skraca sam: pomija pierwszy przekaźnik, potem całą trasę, potem SNR.
- Przy kilku węzłach regułę obsługuje wybrany węzeł albo ten, który usłyszał wiadomość.
- Na kanale Public bot pisze dopiero po osobnej zgodzie przy regule, najwyżej raz na 5 minut na regułę. Poleceń z Public nie wykonuje nigdy.

## Uprawnienia

- Administrator widzi wszystko: kanały, wiadomości prywatne, bota i ustawienia.
- Zwykłe konto widzi tylko kanały zaznaczone przez administratora. Filtr działa na serwerze, nie tylko w przeglądarce.
- Kanał publiczny można udostępnić po ostrzeżeniu, że czyta go każdy.
- Nowy kanał widzi najpierw tylko administrator.

## Sterowanie

Trzy tryby do wyboru przy pierwszym otwarciu bota, trzy poziomy ryzyka i zasady, których nie da się wyłączyć: [bot.md](bot.md).

## Ustawienia

- Po instalacji działa bez ustawiania czegokolwiek, także u kogoś z innymi kanałami.
- **Mój czat** dla każdego konta, **Ustawienia** dla administratora. Oba podzielone na działy.
- Suwaki, listy i przełączniki. Każda opcja ma opis i powrót do wartości domyślnej.
- Kolory z motywu Home Assistanta, a do wyboru: moje wiadomości, cudze, nowe i alarm.

## Na później

- karta bota,
- sieci Meshtastic i MeshCom (MeshCom to jawny tekst, więc bez danych prywatnych i bez sterowania).
