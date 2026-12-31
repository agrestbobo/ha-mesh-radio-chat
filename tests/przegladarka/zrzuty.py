"""Obrazki do README, na przykładowych danych. Uruchom po każdej zmianie wyglądu.

python3 tests/przegladarka/zrzuty.py            zapisuje do docs/obrazki
python3 tests/przegladarka/zrzuty.py /tmp/x     zapisuje gdzie indziej
"""

from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import threading

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/obrazki"
RELAYS = '["Komin", "Wieża Północ"]'
MESSAGES = """const data = {
    "mc:c:Rodzina": [
      m(190, "WEZEL", "Jadę po chleb, coś jeszcze?", { o: true, u: "robert", n: "Robert", x: { by: [["Wieża Północ", 7.5], ["Komin", 3]], end: true } }),
      m(186, "WEZEL", "Ala: Masło i mleko", { o: true, u: "ala", n: "Ala", g: "Ala:", x: { by: [["Wieża Północ", 7]], end: true } }),
      m(34, "WEZEL", "Będę o 17:00", { o: true, u: "robert", n: "Robert", x: { by: [["Wieża Północ", 6.5], ["Komin", 2]], end: true } }),
      m(31, "WEZEL", "Kuchnia: Obiad czeka 🍲", { o: true, u: "tablet", n: "Tablet", g: "Kuchnia:", x: { by: [["Komin", 2]], end: true } })],
    "mc:c:#okolica": [
      m(55, "Rowerzysta", "Dzień dobry z trasy! Ktoś mnie słyszy?", { h: 2, d: 4.25, km: ["route", 31.4], r: RELAYS }),
      m(52, "WEZEL", "Słychać bardzo dobrze, przez Komin", { o: true, u: "robert", n: "Robert", x: { by: [["Wieża Północ", 7.5], ["Komin", 3], ["Las", -5]], end: true } }),
      m(47, "Kominiarz", "U mnie też, nawet na małej antenie", { h: 1, d: -2.5, km: ["route", 14.2], r: ["Komin"] }),
      m(44, "Rowerzysta", "Super, jadę dalej na wschód. Odezwę się z wieży widokowej 🚴", { h: 2, d: 3.5, km: ["route", 33.8], r: RELAYS }),
      m(9, "Rowerzysta", "Już na górze, piękny widok!", { h: 3, d: 6.5, km: ["least", 48.6], r: ["Las", "Komin", "Wieża Północ"] })],
    "mc:c:#emergency": [m(3000, "Kominiarz", "To tylko próba łączności", { h: 0, d: 9 })],
    "mc:c:#test": Array.from({ length: 4 }, (_, i) => m(600 - i, "Wędrowiec", "test", { h: 6 })),
    "mc:c:Public": [m(400, "Wędrowiec", "Pozdrowienia z gór", { h: 5, d: -3 })],
    "mc:d:abcdefabcdef": [
      m(90, "WEZEL", "Jaki masz zasięg?", { o: true, u: "robert", n: "Robert", to: "Kolega", x: { ack: true, end: true, n: 1, of: 3 } }),
      m(12, "Kolega", "Spokojnie łapię całe miasto.", { h: 3, d: 5.5, km: ["least", 86.4], k: "abcdefabcdef", r: ["Las", "7c", "Komin", "Wieża Północ"] })],
  };
  const settings""".replace("RELAYS", RELAYS)
RULE = """{ id: "r1", name: "Test łączności", on: true, chats: ["mc:c:#test"], direct: false, people: [], node: "", action: null, check: null, code: "", ack: "", match: "whole", words: ["test", "ping"], answer: "🤖 @[{nadawca}] ACK {godzina}, {hopy} {trasa}, {snr}", dist: "auto", limits: { hops: 10, delay: 15, gap: 30, person: 300, day: 60 } }"""
LIGHT = """{ id: "r2", name: "Światło w salonie", on: true, chats: ["mc:c:Rodzina"], direct: false, people: [], node: "", action: { entity: "light.salon", service: "turn_on" }, check: null, code: "", ack: "", match: "whole", words: ["włącz światło"], answer: "🤖 @[{nadawca}] Światło: {wynik}", dist: "auto", limits: { hops: 21, delay: 5, gap: 0, person: 0, day: 60 } }"""


def sample(text):
    """Dane do testów mają dziwne nazwy i skrajne przypadki, na obrazku mają wyglądać zwyczajnie."""
    text, count = re.subn(r"const data = \{.*?\n  \};\n  const settings", lambda _: MESSAGES, text, count=1, flags=re.S)
    for old, new in (
        ("Bardzo Długa Nazwa Przekaźnika", "Dolina 2"),
        ("Telefon Oli", "Ola 2"),
        ("due: true, remind: true, channels", "due: false, remind: true, channels"),
        ("copy: { at: null, due: true", "copy: { at: now, due: false"),
        ('mode: location.search.includes("tryb") ? "full" : ""', 'mode: "careful"'),
        ("const bot = { on: false", "const bot = { on: true"),
        ("keep: 200, rules: []", f"keep: 200, rules: [{RULE}, {LIGHT}]"),
    ):
        count += old in text
        text = text.replace(old, new)
    assert count == 8, f"serwer.js się zmienił, pasuje {count} z 8 podmian"
    return re.sub(
        r"name: `Przekaźnik \$\{i \+ 1\}`",
        'name: ["Wieża Zachód", "Las", "Szczyt", "Dach", "Most"][i % 5] + (i > 4 ? ` ${i}` : "")',
        text,
    )


class Quiet(SimpleHTTPRequestHandler):
    """Bez wypisywania każdego pliku."""

    def log_message(self, *args):
        """Cicho."""


def main():
    """Każdy obrazek na świeżej stronie."""
    OUT.mkdir(parents=True, exist_ok=True)
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    source = sample((ROOT / "tests/przegladarka/serwer.js").read_text())
    # W stopce Pomocy ma być prawdziwy numer wersji
    version = json.loads((ROOT / "custom_components/mesh_radio_chat/manifest.json").read_text())["version"]
    html = (ROOT / "tests/przegladarka/index.html").read_text().replace("?v=t", f"?v={version}")
    with sync_playwright() as play:
        browser = play.chromium.launch()

        def start(query="", width=1280, height=800):
            page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1.5)
            page.set_default_timeout(5000)
            page.route("**/serwer.js", lambda route: route.fulfill(body=source, content_type="text/javascript"))
            page.route("**/index.html*", lambda route: route.fulfill(body=html, content_type="text/html"))
            page.goto(f"http://127.0.0.1:{server.server_port}/tests/przegladarka/index.html?{query}")
            page.wait_for_function("window.gotowe === true")
            page.wait_for_timeout(400)
            return page

        def save(page, name, **more):
            page.wait_for_timeout(400)
            page.screenshot(path=OUT / f"{name}.png", **more)
            page.close()
            print(name)

        def section(page, name):
            page.locator(".secs>button:visible", has_text=name).first.click()
            page.wait_for_timeout(200)

        def tab(page, name):
            page.locator("nav button", has_text=name).click()
            page.wait_for_timeout(200)

        def talk(page, name):
            page.locator(".item", has_text=name).first.click()
            page.wait_for_timeout(300)

        page = start()
        talk(page, "#okolica")
        save(page, "czat")

        page = start("", 390, 800)
        talk(page, "#okolica")
        save(page, "telefon")

        page = start("", 1280, 960)
        talk(page, "Kolega")
        page.locator("button.link", has_text="3 hopy").click()
        page.locator("text=Pokaż na mapie").click()
        page.locator("dialog circle").first.wait_for()
        page.wait_for_timeout(300)
        page.locator("dialog").screenshot(path=OUT / "trasa.png")
        page.close()

        page = start()
        tab(page, "Przekaźniki")
        page.locator("button", has_text="Baza").first.click()
        section(page, "Mapa sieci")
        page.locator(".inline .dot").nth(6).wait_for()
        page.locator(".inline label", has_text="Pokaż trasy").locator("input").evaluate("(node) => node.click()")
        page.locator(".inline button", has_text="⤢").click()
        save(page, "mapa-sieci")

        page = start("", 1280, 1160)
        tab(page, "Węzły")
        section(page, "Sprawdź trasę")
        page.get_by_role("searchbox", name="Dokąd").fill("dol")
        page.get_by_role("group", name="Dokąd").locator("button").first.click()
        page.locator(".known").wait_for()
        page.get_by_role("button", name="Sprawdź trasę").last.click()
        page.locator(".way").wait_for()
        save(page, "sprawdz-trase")

        page = start("", 1280, 760)
        tab(page, "Bot")
        page.locator(".secs>button", has_text="Światło").click()
        save(page, "bot")

        page = start("", 1280, 760)
        tab(page, "Węzły")
        page.locator(".subs button", has_text="Ruch w sieci").click()
        section(page, "Czy jest tłok")
        save(page, "ruch-w-sieci")

        save(start("karty", 1280, 680), "karty")

        page = start("", 1280, 700)
        page.get_by_role("button", name="Pomoc", exact=True).click()
        page.locator("text=Pierwsze kroki").first.wait_for()
        page.get_by_role("searchbox").fill("usuń kontakt")
        save(page, "pomoc")
        browser.close()
    server.shutdown()


if __name__ == "__main__":
    main()
