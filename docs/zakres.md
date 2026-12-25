# Zakres pierwszej wersji

## Kolejność

1. **Czat:** widok w menu bocznym, uprawnienia kont, kanały, kontakty, regiony, historia.
2. **Powiadomienia i karty:** nowe wiadomości, rozmowa, węzeł i radio.
3. **Bot:** odpowiedzi, potem sterowanie prywatne, na końcu sterowanie z kanału i wyzwalacz dla własnych automatyzacji.

## Uprawnienia

- Administrator widzi wszystko: kanały, wiadomości prywatne, bota i ustawienia.
- Zwykłe konto widzi tylko kanały zaznaczone przez administratora. Filtr działa na serwerze, nie tylko w przeglądarce.
- Kanał publiczny można udostępnić po ostrzeżeniu, że czyta go każdy.
- Nowy kanał widzi najpierw tylko administrator.

## Zabezpieczenia sterowania (nie da się ich wyłączyć)

- Sterowanie nigdy nie działa na kanale Public ani na kanałach z `#`.
- Stare i powtórzone wiadomości są odrzucane.
- Reguła wykonuje tylko wybraną akcję, osobno „włącz” i „wyłącz”.
- Bot nie odpowiada innym botom i pilnuje limitów.

Dodatkowo: kod przy ważnych akcjach, dziennik poleceń, odpowiedź z prawdziwym stanem urządzenia i główny wyłącznik.

## Ustawienia

- Po instalacji działa bez ustawiania czegokolwiek, także u kogoś z innymi kanałami.
- **Moje** dla każdego konta, **wspólne** dla administratora, rzadkie w części **Zaawansowane**.
- Suwaki, listy i przełączniki. Każda opcja ma opis i powrót do wartości domyślnej.

## Na później

- mapa węzłów i karta bota,
- sieci Meshtastic i MeshCom (MeshCom to jawny tekst, więc bez danych prywatnych i bez sterowania).
