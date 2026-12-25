# Zakres pierwszej wersji

## Kolejność

1. **Czat:** widok w menu bocznym, uprawnienia kont, kanały, kontakty, regiony, historia.
2. **Powiadomienia i karty:** nowe wiadomości, rozmowa, węzeł i radio.
3. **Bot:** odpowiedzi, potem sterowanie prywatne, na końcu sterowanie z kanału i wyzwalacz dla własnych automatyzacji.

## Czat

- Lista rozmów: nowe z podglądem, reszta w jednym wierszu. Filtr: wszystkie, nowe, prywatne. Kanał zwykły, wyciszony lub ukryty.
- Pisanie: ikonki (grupy, ostatnie, moje) i licznik bajtów na żywo, z podpisem konta i `@[nazwa]`.
- Stan własnej wiadomości: czeka, ile przekaźników powtórzyło i które, dostarczona. Przy braku powtórzenia lub potwierdzenia „Wyślij ponownie”.
- Cudza wiadomość: hopy, trasa, SNR i „Odpowiedz”.
- Klikalne linki, starsze wiadomości pogrupowane dniami, wyszukiwanie, usuwanie z historii.
- Kanał alarmowy: wyróżnienie przez wybrany czas i osobne powiadomienia.
- Powiadomienia na telefon z odpowiedzią: prywatne, wybrane kanały, oznaczenie, brak węzła.

## Bot

- Reguła słucha na jednym lub kilku kanałach. Reaguje na całą wiadomość, jej początek albo słowo w środku.
- Wstawki: nadawca, godzina, kanał, hopy, SNR, przekaźniki, trasa i dowolna encja Home Assistanta.
- Limity dla każdej reguły: hopy, losowe opóźnienie, przerwa, ta sama osoba, liczba na dobę.
- Podgląd odpowiedzi z licznikiem. Za długą odpowiedź bot skraca sam: pomija pierwszy przekaźnik, potem całą trasę, potem SNR.
- Przy kilku węzłach regułę obsługuje wybrany węzeł albo ten, który usłyszał wiadomość.
- Na kanale Public bot nigdy nie pisze.

## Uprawnienia

- Administrator widzi wszystko: kanały, wiadomości prywatne, bota i ustawienia.
- Zwykłe konto widzi tylko kanały zaznaczone przez administratora. Filtr działa na serwerze, nie tylko w przeglądarce.
- Kanał publiczny można udostępnić po ostrzeżeniu, że czyta go każdy.
- Nowy kanał widzi najpierw tylko administrator.

## Zabezpieczenia sterowania (nie da się ich wyłączyć)

- Sterowanie nigdy nie działa na kanale Public ani na kanałach z `#`.
- Stare i powtórzone polecenia z kanału są odrzucane: czas nadania może różnić się najwyżej o 5 minut, a to samo polecenie działa raz.
- Prywatnie sterują tylko wybrane osoby, rozpoznane po kluczu. MeshCore nie podaje tam czasu nadania, więc brama i rolety działają tylko na kanale z tajnym kluczem i z kodem.
- Zamków i alarmu nie da się wybrać.
- Po 5 złych kodach w godzinie reguła milknie.
- Na kanały publiczne i w wiadomościach prywatnych bot nie poda osób, lokalizacji, zamków, drzwi, okien, ruchu ani alarmu. Prywatnie też może napisać każdy.
- Reguła z choć jednym kanałem publicznym nie może sterować.
- Reguła wykonuje tylko wybraną akcję, osobno „włącz” i „wyłącz”.
- Bot nie odpowiada innym botom i pilnuje limitów.

Dodatkowo: kod przy ważnych akcjach, dziennik poleceń, odpowiedź z prawdziwym stanem urządzenia i główny wyłącznik.

## Ustawienia

- Po instalacji działa bez ustawiania czegokolwiek, także u kogoś z innymi kanałami.
- **Moje** dla każdego konta, **wspólne** dla administratora, rzadkie w części **Zaawansowane**.
- Suwaki, listy i przełączniki. Każda opcja ma opis i powrót do wartości domyślnej.
- Kolory z motywu Home Assistanta, a do wyboru: moje wiadomości, cudze, nowe i alarm.

## Na później

- mapa węzłów i karta bota,
- sieci Meshtastic i MeshCom (MeshCom to jawny tekst, więc bez danych prywatnych i bez sterowania).
