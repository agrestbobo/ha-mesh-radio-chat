"""Ustawienia węzła MeshCom: nazwa w jego stronie (Web API), rodzaj, zakres i opis w dwóch językach.

Lista powstała z firmware 4.42a. Czego węzeł nie zna, na to odpowiada kodem i tego pola po prostu nie ma.
Haseł nigdy nie odczytujemy. Hasła do strony i do zarządzania nie ma tu wcale, bo odcięłoby integrację.
"""

from __future__ import annotations

from typing import Any

B, I, F, T, E, S = "bool", "int", "float", "text", "enum", "secret"
_COUNTRY = ("EU", "UK", "ON", "EA", "LA", "868", "915", "MAN", "EU8", "UK8", "US", "VR2", "435", "436", "442", "PL")
_DAYS = (("off", "żaden", "none"), ("mon", "pon.", "Mon"), ("tue", "wt.", "Tue"), ("wed", "śr.", "Wed"))
_DAYS += (("thu", "czw.", "Thu"), ("fri", "pt.", "Fri"), ("sat", "sob.", "Sat"), ("sun", "niedz.", "Sun"))
_MELODY = (("0", "wbudowany ton", "built-in tone"), *((str(i), f"melodia {i}", f"melody {i}") for i in (1, 2, 3)))


def _same(*words: str) -> tuple[tuple[str, str, str], ...]:
    return tuple((word, word, word) for word in words)


# sekcja: (nazwa w węźle, rodzaj, zakres albo możliwości, [po polsku], [po angielsku])
ROWS: dict[str, tuple[tuple[Any, ...], ...]] = {
    "who": (
        ("setname", T, 19, ["Imię operatora", ""], ["Operator name", ""]),
        ("atxt", T, 39, ["Opis w APRS", "Krótki tekst wysyłany z pozycją."], ["APRS comment", "A short text sent with the position."]),
        ("symid", T, 1, ["Tabela symbolu APRS", "Znak / albo \\."], ["APRS symbol table", "The character / or \\."]),
        ("symcd", T, 1, ["Symbol APRS", "Jeden znak, na przykład # albo -."], ["APRS symbol", "One character, for example # or -."]),
    ),
    "groups": (
        ("setgrc", "groups", 6, ["Grupy, których słucha węzeł", "Numery od 1 do 99999, po jednym w wierszu. Każda grupa to osobna rozmowa w czacie."], ["Groups the node listens to", "Numbers from 1 to 99999, one per line. Each group is a separate conversation in the chat."]),
        ("nomsgall", B, None, ["Pomijaj wiadomości do wszystkich", "Zostają grupy i wiadomości prywatne."], ["Skip messages to all", "Groups and direct messages stay."]),
        ("nopmother", B, None, ["Pomijaj cudze prywatne", "Węzeł nie poda dalej prywatnych między innymi stacjami."], ["Skip other stations' direct messages", "The node does not pass on direct messages between others."]),
        ("blockcall", T, 180, ["Zablokowane znaki", "Do 16, po przecinku. Znak bez numeru blokuje wszystkie jego węzły. Słowo none czyści listę."], ["Blocked callsigns", "Up to 16, separated by commas. A callsign without a number blocks all its nodes. The word none clears the list."]),
    ),
    "radio": (
        ("setctry", E, tuple((str(i), name, name) for i, name in enumerate(_COUNTRY)), ["Kraj i pasmo", "Ustawia częstotliwość i parametry radia. Wszyscy w sieci muszą mieć to samo."], ["Country and band", "Sets the frequency and radio parameters. Everyone in the network needs the same."]),
        ("txpower", I, (1, 30, "dBm"), ["Moc nadawania", "Moc układu radiowego. Największa zależy od płytki, zwykle 22."], ["Transmit power", "Power of the radio chip. The maximum depends on the board, usually 22."]),
        ("maxhop", I, (1, 6, ""), ["Liczba powtórzeń", "Przez ile węzłów może przejść wiadomość. Więcej zajmuje eter całej sieci."], ["Number of hops", "How many nodes a message may pass through. More takes up the air of the whole network."]),
        ("mesh", B, None, ["Podawaj dalej cudze wiadomości", ""], ["Relay messages of others", ""]),
        ("rxamp", B, None, ["Wzmacniacz odbioru", "Wyłączony oszczędza około 8 mA, ale węzeł gorzej słyszy słabe stacje. Działa na płytkach, które go mają."], ["Receive amplifier", "Off saves about 8 mA, but the node hears weak stations less well. Works on boards that have it."]),
        ("via", B, None, ["Wysyłaj przez wybrany węzeł", "Używa znaku wpisanego niżej."], ["Send via a chosen node", "Uses the callsign entered below."]),
        ("setvia", T, 39, ["Znak węzła pośredniego", ""], ["Callsign of that node", ""]),
    ),
    "gate": (
        ("gateway", B, None, ["Bramka do internetu lub Hamnetu", "Węzeł przekazuje wiadomości między radiem a serwerem MeshCom."], ["Gateway to the internet or Hamnet", "The node passes messages between the radio and the MeshCom server."]),
        ("gwsrv", T, 2, ["Serwer", "Kod kraju, na przykład OE albo DL. Nieznany węzeł odrzuci."], ["Server", "Country code, for example OE or DL. The node refuses an unknown one."]),
        ("gwphone", B, None, ["Bramka przez telefon", "Bez własnej sieci łączy aplikacja. Potrzebny jest kod Bluetooth."], ["Gateway over the phone", "Without its own network the app carries the link. Needs a Bluetooth code."]),
    ),
    "place": (
        ("gps", B, None, ["GPS", ""], ["GPS", ""]),
        ("track", B, None, ["Śledzenie w ruchu", "Częściej wysyła pozycję, gdy węzeł jedzie. Zajmuje eter."], ["Tracking on the move", "Sends the position more often while moving. Takes up airtime."]),
        ("setalt", I, (-1000, 40000, "m"), ["Wysokość", ""], ["Altitude", ""]),
        ("posprec", E, (("exact", "dokładna", "exact"), ("0.01", "około 18 m", "about 18 m"), ("0.1", "około 185 m", "about 185 m"), ("1", "około 1,9 km", "about 1.9 km"), ("10", "około 18,5 km", "about 18.5 km")), ["Dokładność wysyłanej pozycji", "Czytają ją wszyscy, także na mapie w internecie."], ["Precision of the sent position", "Everyone can read it, also on the map on the internet."]),
        ("postime", I, (0, 86400, "s"), ["Co ile wysyłać pozycję", "Zero oznacza zwykłe 30 minut. Działa przy wyłączonym GPS."], ["How often to send the position", "Zero means the usual 30 minutes. Works with GPS off."]),
        ("uvtag", B, None, ["Dołącz wskaźnik UV", ""], ["Include the UV index", ""]),
        ("posparmk", B, None, ["Dołącz baterię i wysokość przy własnej telemetrii", ""], ["Keep battery and altitude with own telemetry", ""]),
    ),
    "link": (
        ("wifi", B, None, ["Wi-Fi", "Wyłączone oszczędza prąd, ale Home Assistant straci węzeł."], ["Wi-Fi", "Off saves power, but Home Assistant loses the node."]),
        ("setssid", S, 32, ["Nazwa sieci Wi-Fi", "Działa po ponownym uruchomieniu."], ["Wi-Fi network name", "Works after a restart."]),
        ("setpwd", S, 63, ["Hasło Wi-Fi", ""], ["Wi-Fi password", ""]),
        ("ble", B, None, ["Bluetooth", "Po każdym starcie i tak działa przez 5 minut."], ["Bluetooth", "Still works for 5 minutes after every start."]),
        ("setownip", T, 19, ["Stały adres IP", "Pusty oznacza adres z routera."], ["Fixed IP address", "Empty means an address from the router."]),
        ("setownms", T, 19, ["Maska podsieci", ""], ["Subnet mask", ""]),
        ("setowngw", T, 19, ["Brama", ""], ["Router address", ""]),
        ("setowndns", T, 19, ["DNS", ""], ["DNS", ""]),
        ("setownntp", T, 39, ["Serwer czasu", ""], ["Time server", ""]),
        ("mtu", I, (1280, 1500, ""), ["MTU", "1500 w zwykłej sieci, 1280 w Hamnecie i VPN."], ["MTU", "1500 on a plain network, 1280 on Hamnet and VPN."]),
        ("extudp", B, None, ["Zewnętrzne UDP", "Tędy Home Assistant dostaje wiadomości."], ["External UDP", "This is how Home Assistant gets the messages."]),
        ("extudpip", T, 39, ["Adres odbiorcy UDP", "Zwykle adres Home Assistanta."], ["UDP recipient", "Usually the address of Home Assistant."]),
        ("netconsole", B, None, ["Konsola przez sieć", "Port 2323."], ["Net console", "Port 2323."]),
        ("applink", B, None, ["Aplikacja przez sieć", "Port 8002."], ["App over the network", "Port 8002."]),
        ("kiss", B, None, ["KISS przez TCP", "Port 8001."], ["KISS over TCP", "Port 8001."]),
        ("kisstx", B, None, ["KISS może nadawać", ""], ["KISS may transmit", ""]),
        ("kissmeta", B, None, ["KISS podaje siłę odbioru", ""], ["KISS reports the signal", ""]),
        ("kissauth", B, None, ["KISS wymaga hasła", ""], ["KISS needs a password", ""]),
    ),
    "safe": (
        ("rm", B, None, ["Zarządzanie przez radio", "Inny węzeł może zmieniać ustawienia tego, jeśli zna jego hasło."], ["Management over the radio", "Another node may change the settings of this one if it knows its password."]),
        ("rmstrict", B, None, ["Ochrona przed zgadywaniem hasła", "Ogranicza liczbę prób."], ["Protection against guessing", "Limits the number of attempts."]),
    ),
    "screen": (
        ("display", B, None, ["Ekran stale włączony", ""], ["Display always on", ""]),
        ("msgwake", B, None, ["Wiadomość włącza ekran", ""], ["A message wakes the display", ""]),
        ("volt", B, None, ["Napięcie zamiast procentów", ""], ["Voltage instead of percent", ""]),
        ("boardled", E, (("off", "wyłączona", "off"), ("flash", "mruga", "flashes"), ("steady", "świeci", "steady")), ["Dioda na płytce", ""], ["Board LED", ""]),
        ("chargeled", B, None, ["Dioda ładowania", ""], ["Charging LED", ""]),
        ("button", B, None, ["Przycisk", ""], ["Button", ""]),
        ("buttongpio", I, (0, 99, ""), ["Pin przycisku", ""], ["Button pin", ""]),
        ("tz", T, 39, ["Strefa czasowa", "Zapis POSIX. Dla Polski: CET-1CEST,M3.5.0,M10.5.0/3. Pusta używa przesunięcia niżej."], ["Time zone", "POSIX format, for example CET-1CEST,M3.5.0,M10.5.0/3. Empty uses the offset below."]),
        ("utcoffset", F, (-12, 14, "h"), ["Przesunięcie od UTC", ""], ["Offset from UTC", ""]),
        ("maxv", F, (1, 20, "V"), ["Napięcie pełnej baterii", "Od niego zależą procenty."], ["Voltage of a full battery", "The percentage depends on it."]),
        ("lowpower", B, None, ["Oszczędzanie energii", "Na niektórych płytkach wyłącza Wi-Fi, ekran i GPS po ponownym uruchomieniu."], ["Low power", "On some boards it turns off Wi-Fi, the display and GPS after a restart."]),
        ("lowbattsleep", B, None, ["Uśpij przy słabej baterii", "Węzeł budzi się sam po naładowaniu."], ["Sleep on low battery", "The node wakes up by itself once charged."]),
    ),
    "sensors": (
        ("bmp", B, None, ["BMP280", "Temperatura i ciśnienie."], ["BMP280", "Temperature and pressure."]),
        ("bme", B, None, ["BME280", "Temperatura, wilgotność i ciśnienie."], ["BME280", "Temperature, humidity and pressure."]),
        ("680", B, None, ["BME680", "Jak BME280 i jakość powietrza."], ["BME680", "As BME280 plus air quality."]),
        ("bmp390", B, None, ["BMP390", ""], ["BMP390", ""]),
        ("lps33", B, None, ["LPS33", "Ciśnienie."], ["LPS33", "Pressure."]),
        ("811", B, None, ["CCS811", "CO₂."], ["CCS811", "CO₂."]),
        ("aht20", B, None, ["AHT20", ""], ["AHT20", ""]),
        ("sht21", B, None, ["SHT21", ""], ["SHT21", ""]),
        ("uv", B, None, ["LTR390", "Promieniowanie UV."], ["LTR390", "UV radiation."]),
        ("ina226", B, None, ["INA226", "Napięcie i prąd."], ["INA226", "Voltage and current."]),
        ("inatx", B, None, ["Wysyłaj pomiary INA226 z pozycją", ""], ["Send INA226 values with the position", ""]),
        ("onewire", B, None, ["1-Wire i DHT", "DS18B20, DHT11, DHT22."], ["1-Wire and DHT", "DS18B20, DHT11, DHT22."]),
        ("onewiregpio", I, (0, 99, ""), ["Pin 1-Wire", ""], ["1-Wire pin", ""]),
        ("dht", E, _same("11", "22"), ["Rodzaj DHT", ""], ["DHT type", ""]),
        ("tempswap", B, None, ["Zamień czujniki temperatury", "Główny staje się zewnętrznym."], ["Swap temperature sensors", "The main one becomes the outdoor one."]),
        ("tempoffsetindoor", F, (-50, 50, "°C"), ["Poprawka temperatury w środku", ""], ["Indoor temperature correction", ""]),
        ("tempoffsetoutdoor", F, (-50, 50, "°C"), ["Poprawka temperatury na zewnątrz", ""], ["Outdoor temperature correction", ""]),
        ("softser", B, None, ["Programowy port szeregowy", ""], ["Software serial port", ""]),
    ),
    "wind": (
        ("wind", B, None, ["Wiatromierz", ""], ["Anemometer", ""]),
        ("windpin", I, (0, 48, ""), ["Pin", ""], ["Pin", ""]),
        ("windcal", F, (0, 100, "km/h"), ["Prędkość na 1 impuls na sekundę", ""], ["Speed per pulse per second", ""]),
    ),
    "analog": (
        ("analogcheck", B, None, ["Pomiar napięcia na pinie", ""], ["Measure voltage on a pin", ""]),
        ("angpio", I, (0, 99, ""), ["Pin", ""], ["Pin", ""]),
        ("afactor", F, None, ["Mnożnik", ""], ["Factor", ""]),
        ("aslope", F, None, ["Nachylenie", ""], ["Slope", ""]),
        ("aoffset", F, None, ["Przesunięcie", "W miliwoltach."], ["Offset", "In millivolts."]),
        ("aatten", F, (0, 3, ""), ["Tłumienie wejścia", ""], ["Input attenuation", ""]),
        ("afilter", B, None, ["Wygładzaj pomiar", ""], ["Smooth the value", ""]),
        ("aalpha", F, None, ["Siła wygładzania", ""], ["Smoothing strength", ""]),
    ),
    "beeper": (
        ("beep", B, None, ["Brzęczyk", "Ton przy nowej wiadomości."], ["Beeper", "A tone for a new message."]),
        ("beepdm", B, None, ["Przy wiadomości prywatnej", ""], ["For direct messages", ""]),
        ("beepgroup", B, None, ["Przy wiadomości w grupie", ""], ["For group messages", ""]),
        ("beepalarm", B, None, ["Powtarzaj aż do kliknięcia", "Dla prywatnych i grupy alarmowej."], ["Repeat until a click", "For direct messages and the emergency group."]),
        ("beeptime", I, (10, 3600, "s"), ["Najdłużej", ""], ["At most", ""]),
        ("beepemgrp", I, (0, 99999, ""), ["Grupa alarmowa", "Zero wyłącza."], ["Emergency group", "Zero turns it off."]),
        ("beepmeldm", E, _MELODY, ["Melodia prywatnych", ""], ["Melody of direct messages", ""]),
        ("beepmelgroup", E, _MELODY, ["Melodia grup", ""], ["Melody of groups", ""]),
        ("beepmelalarm", E, _MELODY, ["Melodia alarmu", ""], ["Melody of the alarm", ""]),
        ("beeppin", I, (0, 48, ""), ["Pin brzęczyka", "Zero oznacza brak."], ["Beeper pin", "Zero means none."]),
        ("beepled", I, (0, 48, ""), ["Pin diody", "Zero oznacza brak."], ["LED pin", "Zero means none."]),
        ("beeppol", E, (("high", "stan wysoki", "high"), ("low", "stan niski", "low")), ["Co włącza brzęczyk", ""], ["What turns the beeper on", ""]),
    ),
    "store": (
        ("store", E, (("off", "wyłączona", "off"), ("own", "dla własnych węzłów", "own nodes"), ("list", "dla listy znaków", "listed callsigns"), ("heard", "dla każdego słyszanego", "everyone heard")), ["Skrzynka na wiadomości", "Przechowuje prywatne dla stacji, które są wyłączone."], ["Message store", "Keeps direct messages for stations that are off."]),
        ("storecall", T, 120, ["Dla kogo", "Znaki po przecinku."], ["For whom", "Callsigns separated by commas."]),
        ("storetime", I, (1, 999, "h"), ["Jak długo", ""], ["How long", ""]),
        ("storeslots", I, (1, 999, ""), ["Ile wiadomości", ""], ["How many messages", ""]),
        ("storenotice", B, None, ["Powiadom nadawcę", "Dodatkowo nadaje."], ["Notify the sender", "Transmits additionally."]),
    ),
    "telemetry": (
        ("parm", T, 49, ["Nazwy pomiarów", "Po przecinku."], ["Names of values", "Separated by commas."]),
        ("unit", T, 49, ["Jednostki", "Po przecinku, w tej samej kolejności."], ["Units", "Separated by commas, in the same order."]),
        ("values", T, 49, ["Źródła wartości", ""], ["Sources of values", ""]),
        ("ptime", I, (5, 120, "min"), ["Co ile wysyłać", ""], ["How often to send", ""]),
    ),
    "aprs": (
        ("aprswx", B, None, ["Wysyłaj pogodę do APRS-IS", "Przez internet."], ["Send weather to APRS-IS", "Over the internet."]),
        ("aprswxint", I, (5, 1440, "min"), ["Co ile", ""], ["How often", ""]),
        ("aprswxcall", T, 9, ["Znak stacji pogodowej", "Musi być inny niż znak węzła."], ["Weather station callsign", "Must differ from the node's callsign."]),
        ("aprsisserver", T, 39, ["Serwer", ""], ["Server", ""]),
        ("aprsisport", I, (1, 65535, ""), ["Port", ""], ["Port", ""]),
        ("aprsispass", S, 15, ["Kod dostępu", "Kod APRS-IS do tego znaku."], ["Passcode", "The APRS-IS code for this callsign."]),
    ),
    "update": (
        ("audelay", I, (0, 7, "dni"), ["Planowana instalacja po wydaniu", "Węzeł sam tylko powiadamia o nowej wersji."], ["Planned install after a release", "The node itself only tells about a new version."]),
        ("auday", E, _DAYS, ["Dzień tygodnia", "Zastępuje liczbę dni."], ["Day of the week", "Replaces the number of days."]),
        ("autime", T, 5, ["Godzina", ""], ["Time", ""]),
    ),
}
_CONFIRM = ("wifi", "ble")  # wyłączenie trzeba potwierdzić drugim słowem
KINDS = {f"{section}.{row[0]}": row for section, rows in ROWS.items() for row in rows}


def field(ident: str) -> dict[str, Any]:
    """Opis pola do formularza, w tej samej postaci co w Meshtastic."""
    _, kind, limits, polish, english = KINDS[ident]
    made: dict[str, Any] = {"id": ident, "kind": kind, "texts": {"pl": polish, "en": english}}
    if kind in (I, F) and limits:
        made |= {"min": limits[0], "max": limits[1]} | ({"unit": limits[2]} if limits[2] else {})
    elif kind == E:
        made["options"] = [{"id": name, "texts": {"pl": pl, "en": en}} for name, pl, en in limits]
    elif kind == T:
        made["size"] = limits
    elif kind == S:
        made |= {"kind": "text", "secret": True, "size": limits}
    elif kind == "groups":
        made |= {"kind": "int", "many": limits}
    return made


def read(ident: str, text: str) -> Any:
    """Odpowiedź węzła jako wartość pola."""
    kind = KINDS[ident][1]
    if kind == B:
        return text == "on"
    if kind == "groups":
        return [int(part) for part in text.split(";") if part.isdigit() and int(part)]
    try:
        if kind == I:
            return int(float(text))
        if kind == F:
            return float(text)
    except ValueError:
        return None
    return text.strip()


def write(ident: str, value: Any) -> str:
    """Wartość pola w zapisie, który przyjmuje węzeł. ValueError, gdy nie pasuje."""
    name, kind, limits = KINDS[ident][:3]
    if kind == B:
        if not isinstance(value, bool):
            raise ValueError(ident)
        return "on" if value else "off confirm" if name in _CONFIRM else "off"
    if kind in (I, F):
        if isinstance(value, bool) or not isinstance(value, int | float) or value != value:
            raise ValueError(ident)
        if (kind == I and value != int(value)) or (limits and not limits[0] <= value <= limits[1]):
            raise ValueError(ident)
        return str(int(value)) if kind == I else f"{float(value):.6f}".rstrip("0").rstrip(".")
    if kind == "groups":
        if not isinstance(value, list) or len(value) > limits:
            raise ValueError(ident)
        if any(not isinstance(item, int) or isinstance(item, bool) or not 0 < item <= 99999 for item in value):
            raise ValueError(ident)
        return ";".join(map(str, [*value, *[0] * (limits - len(value))]))
    if not isinstance(value, str) or not value.isprintable():
        raise ValueError(ident)
    if kind == E:
        if value not in {option[0] for option in limits}:
            raise ValueError(ident)
    elif len(value.encode()) > limits or " --" in f" {value}":
        raise ValueError(ident)  # „--” węzeł wziąłby za następne polecenie
    return value
