"""Czat i karty w prawdziwej przeglądarce, z serwerem na niby. Wymaga playwright."""

from datetime import datetime, timedelta
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
import sys
import threading
import unittest

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parents[1]
SIX_DAYS_AGO = f"{datetime.now() - timedelta(days=6):%d.%m}"
SHOTS = Path(sys.argv.pop()) if len(sys.argv) > 1 and sys.argv[-1].startswith("/") else None


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class BrowserTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=ROOT))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.play = sync_playwright().start()
        try:
            cls.browser = cls.play.chromium.launch()
        except Exception:
            cls.browser = cls.play.chromium.launch(channel="chrome")

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.play.stop()
        cls.server.shutdown()

    def open(self, query="", width=1280, height=860):
        self.page = self.browser.new_page(viewport={"width": width, "height": height})
        self.page.set_default_timeout(5000)
        self.errors = []
        self.page.on("pageerror", lambda err: self.errors.append(str(err)))
        self.page.on(
            "console", lambda m: self.errors.append(m.text) if m.type == "error" and "404" not in m.text else None
        )
        self.page.goto(f"http://127.0.0.1:{self.server.server_port}/tests/przegladarka/index.html?{query}")
        self.page.wait_for_function("window.gotowe === true")
        self.page.wait_for_timeout(300)

    def tearDown(self):
        self.assertEqual(self.errors, [])
        wide = self.page.evaluate("document.documentElement.scrollWidth - innerWidth")
        self.assertLessEqual(wide, 0, "strona przewija się w bok")
        self.page.close()

    def shot(self, name):
        if SHOTS:
            self.page.screenshot(path=SHOTS / f"{name}.png")

    def section(self, name):
        """Otwórz dział. Na telefonie drugie kliknięcie by go zwinęło."""
        button = self.page.locator(".secs>button:visible", has_text=name).first
        button.wait_for()
        self.page.wait_for_timeout(100)  # wąski układ ustala się dopiero po narysowaniu
        if button.get_attribute("aria-expanded") != "true":
            button.click()

    def button_full(self):
        self.page.get_by_role("button", name="Na cały ekran").click()

    def calls(self, name):
        return self.page.evaluate("n => window.hass.calls.filter(c => c[0] === n).map(c => c[1])", name)

    def item(self, name):
        return self.page.locator("aside .item", has=self.page.locator(f".top b:text-is('{name}')"))

    def test_help(self):
        """Pomoc otwiera się na dziale zakładki, szuka bez polskich liter i prowadzi do zakładek."""
        self.open()
        help_button = self.page.get_by_role("button", name="Pomoc", exact=True)
        help_button.click()
        self.page.get_by_role("heading", name="Czat", exact=True).wait_for()
        self.assertEqual(self.page.get_by_role("tab").count(), 0)
        self.page.locator("summary", has_text="Usuń kontakt").click()
        self.page.locator(".man dl", has_text="Nadaje w radiu").locator("text=wszystkie konta").first.wait_for()
        self.shot("pomoc-czat")
        self.section("O integracji")
        self.shot("pomoc-o-integracji")
        self.page.get_by_role("searchbox").fill("usun kontakt")
        first = self.page.locator(".man .found summary").first
        self.assertIn("Usuń kontakt", first.inner_text())
        self.shot("pomoc-szukaj")
        self.page.get_by_role("searchbox").fill("")
        self.page.locator("summary", has_text="Pierwsze kroki").click()
        self.page.locator(".man .to", has_text="Ustawienia → Konta").click()
        self.page.get_by_role("tab", name="Ustawienia", selected=True).wait_for()
        help_button.click()
        self.page.get_by_role("heading", name="Ustawienia", exact=True).wait_for()
        self.page.locator("header").get_by_role("button", name="Ustawienia").click()
        self.page.get_by_role("tab", name="Ustawienia", selected=True).wait_for()

    def test_help_household(self):
        """Zwykłe konto nie widzi opisów dla administratora."""
        self.open("domownik")
        self.page.get_by_role("button", name="Pomoc", exact=True).click()
        self.page.locator(".man").wait_for()
        text = self.page.locator(".man").evaluate("e => e.textContent")
        for word in ("Usuń kontakt", "Pilnuj zegara", "Usuń kanał z węzła"):
            self.assertNotIn(word, text.replace("Cofnięcie: „Usuń kontakt”", ""))
        self.assertIn("Ukryj tę osobę", text)

    def test_help_english_phone(self):
        self.open("jezyk=en", width=390)
        self.page.get_by_role("button", name="Help").click()
        self.page.get_by_role("heading", name="Chat", exact=True).wait_for()
        self.page.locator("summary", has_text="Remove the contact").click()
        self.shot("pomoc-telefon")

    def test_private_repeats(self):
        """Liczba kopii, etap wysyłki i ustawienia ponawiania."""
        self.open()
        self.item("Kolega").click()
        self.page.locator("text=brak potwierdzenia").click()
        self.page.locator("text=Wykonane próby: 3 z 3").wait_for()
        send = """x => { const list = window.czat?.cache || document.querySelector('mesh-radio-chat-panel')._client.cache;
            const client = document.querySelector('mesh-radio-chat-panel')._client, all = list.get('mc:d:abcdefabcdef').list;
            const msg = x.c ? all.at(-1) : all.at(0);
            client.receive({ type: 'update', conv: 'mc:d:abcdefabcdef', id: msg.i, ...x }); }"""
        self.page.evaluate(send, {"x": {"n": 2, "of": 3}})
        self.page.locator("text=próba 2 z 3, czeka na potwierdzenie…").wait_for()
        self.page.evaluate(send, {"x": {"n": 3, "of": 3, "all": True}})
        self.page.locator("text=próba 3 z 3, wszystkimi drogami, czeka na potwierdzenie…").wait_for()
        now = self.page.evaluate("Date.now() / 1000")
        self.page.evaluate(send, {"c": [{"t": now, "h": 4}, {"t": now, "h": 0}]})
        self.page.get_by_role("button", name="przyszła 3×").click()
        self.page.locator(".more", has_text="3 hopy").locator("text=4 hopy").wait_for()
        self.shot("powtorki")
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Rozmowy")
        card = self.page.locator("section.card", has=self.page.locator("h2:text-is('Rozmowy prywatne')"))
        card.locator("input[type=range]").fill("1")
        card.locator("input.sw").click()
        self.page.wait_for_timeout(200)
        self.assertEqual([call["settings"] for call in self.calls("settings")], [{"tries": 1}, {"merge": False}])
        self.shot("ponawianie")

    def test_list_and_order(self):
        self.open()
        names = self.page.locator("aside .item .top b").all_text_contents()
        self.assertEqual(names[0], "#emergency")
        self.assertNotIn("#test", names)  # grupa testowa jest na start zwinięta
        self.assertIn("Kolega", names)
        self.assertEqual(self.page.locator("h2").first.text_content(), "Rodzina")
        self.assertEqual(
            [
                self.item(name).locator(".kind").get_attribute("title")
                for name in ("#emergency", "Kolega", "Rodzina", "Public")
            ],
            ["Kanał alarmowy", "Rozmowa prywatna", "Kanał prywatny", "Kanał publiczny"],
        )
        chip = self.page.get_by_role("button", name="Wszystkie", exact=True)
        self.assertEqual(chip.evaluate("e => getComputedStyle(e).color"), "rgb(17, 17, 17)")
        self.shot("komputer")
        self.page.get_by_role("button", name="Nowe", exact=True).click()
        self.assertNotIn("#test", self.page.locator("aside .item .top b").all_text_contents())

    def test_public_channel_is_not_opened_by_itself(self):
        self.open()
        self.assertEqual([c["conv"] for c in self.calls("messages")], ["mc:c:Rodzina"])

    def test_send_and_delivery(self):
        self.open()
        field = self.page.locator("textarea")
        send = self.page.locator("button[type=submit]")
        self.assertTrue(send.is_disabled())
        field.fill("ą" * 77)
        self.assertTrue(send.is_disabled())
        self.assertIn("154 / 153", self.page.locator(".count").text_content())
        self.assertIn("over", self.page.locator(".count").get_attribute("class"))
        self.shot("za_dluga")
        field.press("Control+Enter")
        self.assertEqual(self.calls("send"), [])
        field.fill("Już jadę 🚗")
        send.click()
        self.page.locator("text=czeka na przekaźniki").wait_for()
        self.page.get_by_role("button", name="powtórzyły 2 przekaźniki").nth(1).click()
        self.page.locator("text=Komin, 4,5 dB").wait_for()
        self.assertEqual(field.input_value(), "")
        self.assertEqual(len(self.calls("send")), 1)

    def test_error_keeps_text(self):
        self.open()
        self.page.locator("textarea").fill("błąd")
        self.page.locator("button[type=submit]").click()
        self.page.locator("text=Węzeł nie jest połączony.").wait_for()
        self.assertEqual(self.page.locator("textarea").input_value(), "błąd")

    def test_details_bubble_closes_three_ways(self):
        """Dymek ze szczegółami wskazuje swój przycisk i zamyka go ✕, ten sam przycisk i Esc."""
        for width in (1280, 390):
            self.open(width=width)
            self.item("#okolica").click()
            button = self.page.get_by_role("button", name="1 hop", exact=True).last
            tip = self.page.locator(".tip")
            for close in (
                lambda tip=tip: tip.get_by_role("button", name="Zamknij").click(),
                button.click,
                lambda: self.page.keyboard.press("Escape"),
            ):
                button.click()
                tip.wait_for()
                self.page.wait_for_timeout(60)
                gap = self.page.evaluate(
                    """() => { const f = (n) => n.getBoundingClientRect(), root = document.querySelector('mesh-radio-chat-panel');
                    const deep = (n, q) => n.querySelector?.(q) || [...n.querySelectorAll('*')].map((c) => c.shadowRoot && deep(c.shadowRoot, q)).find(Boolean);
                    const tip = deep(root.shadowRoot, '.tip'), b = f(tip.parentElement.querySelector('.fold')), t = f(tip);
                    return Math.abs(t.left + parseFloat(getComputedStyle(tip).getPropertyValue('--at')) + 7 - (b.left + b.width / 2)); }"""
                )
                self.assertLess(gap, 3)
                self.shot(f"dymek_{width}")
                close()
                tip.wait_for(state="detached")
            self.assertEqual(self.errors, [])

    def test_bubble_under_my_own_message(self):
        """Kto powtórzył: nazwa i SNR w jednym wierszu, a kliknięcie nazwy mówi, kto to."""
        self.open(width=390)
        self.item("#okolica").click()
        self.page.evaluate("""() => {
          const client = document.querySelector('mesh-radio-chat-panel')._client, conv = 'mc:c:#okolica';
          const mine = client.cache.get(conv).list.filter((msg) => msg.o).at(-1);
          client.receive({ type: 'update', conv, id: mine.i, x: { end: true, by: [['R0/1 KOZIEGŁOWY-S', -7.25, 'a1b2'], ['Naramowice', 3.5, 'c3d4']] } }); }""")
        self.page.get_by_role("button", name="powtórzyły 2 przekaźniki", exact=True).click()
        name = self.page.locator(".tip .relay", has_text="KOZIEGŁOWY-S")
        row = name.locator("xpath=..")
        self.assertLess(row.bounding_box()["height"], 40)
        name.click()
        self.page.locator(".tip .relay-info:not(:empty)").first.wait_for()
        self.shot("dymek_moja")
        self.assertEqual(self.errors, [])

    def test_new_message_keeps_opened_details_and_draft(self):
        self.open()
        self.item("#okolica").click()
        self.page.get_by_role("button", name="1 hop", exact=True).last.click()
        route = self.page.locator(".more", has_text="Trasa: Komin → (−2,5 dB) Ty")
        route.wait_for()
        self.page.locator("textarea").fill("szkic")
        self.page.evaluate("hass.add('mc:c:#okolica', hass.message(0, 'Ktoś', 'Nowa'))")
        self.page.locator(".bubble", has_text="Nowa").wait_for()
        self.assertTrue(route.is_visible())
        self.assertEqual(self.page.locator("textarea").input_value(), "szkic")
        self.shot("okolica")
        self.item("Rodzina").click()
        self.assertEqual(self.page.locator("textarea").input_value(), "")
        self.item("#okolica").click()
        self.assertEqual(self.page.locator("textarea").input_value(), "szkic")

    def test_foreign_text_is_only_text(self):
        self.open()
        self.item("#okolica").click()
        bubble = self.page.locator(".bubble", has_text="mapa").last
        self.assertIn("<b>nie html</b>", bubble.text_content())
        self.assertEqual(bubble.locator("a").get_attribute("href"), "https://example.org/a?b=1")
        self.page.evaluate(
            "hass.add('mc:c:#okolica', hass.message(0, '<img src=x onerror=1>', 'javascript:alert(1) <img src=x>'))"
        )
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.locator("img").count(), 0)

    def test_older(self):
        self.open()
        self.item("#okolica").click()
        self.page.locator(".bubble").first.wait_for()
        self.assertEqual(self.page.locator(".bubble").count(), 50)
        self.page.get_by_role("button", name="Wcześniejsze wiadomości").click()
        self.page.locator("text=Wiadomość 1").first.wait_for()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.locator(".bubble").count(), 62)

    def test_send_again(self):
        self.open()
        self.item("Kolega").click()
        self.page.locator("text=brak potwierdzenia").wait_for()
        self.page.get_by_role("button", name="Wyślij ponownie").click()
        self.page.locator("text=dostarczono").wait_for()
        self.assertEqual(self.page.locator("text=brak potwierdzenia").count(), 0)
        self.assertEqual(self.page.locator(".bubble", has_text="Jaki masz zasięg?").count(), 1)

    def test_icons_and_reply(self):
        self.open()
        self.item("#okolica").click()
        self.page.get_by_role("button", name="Odpowiedz").last.click()
        self.page.locator(".under .chip").click()
        self.page.get_by_role("button", name="Wstaw 🏡").click()
        self.assertEqual(self.page.locator("textarea").input_value(), "@[Kominiarz] 🏡")
        self.page.wait_for_timeout(100)
        self.assertTrue(self.page.locator(".bubble", has_text="mapa").last.is_visible())
        gap = self.page.evaluate(
            "(() => { const l = document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelector('mesh-radio-chat-conversation').shadowRoot.querySelector('.list'); return l.scrollHeight - l.scrollTop - l.clientHeight; })()"
        )
        self.assertLess(gap, 2)
        self.shot("ikonki")

    def test_search_and_delete(self):
        self.open()
        self.page.locator("input[type=search]").fill("zasięg")
        self.page.locator(".preview", has_text="Jaki masz zasięg?").wait_for()
        self.page.locator("aside .item").first.click()
        self.assertEqual(self.page.locator("h2").first.text_content(), "Kolega")
        self.page.get_by_role("button", name="3 hopy").click()
        self.page.get_by_role("button", name="Usuń z historii").click()
        self.assertEqual(self.calls("delete"), [])
        self.page.get_by_role("button", name="Na pewno usunąć?").click()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.locator(".bubble", has_text="łapię miasto").count(), 0)

    def test_my_chat(self):
        self.open()
        self.page.get_by_role("button", name="Mój czat").click()
        self.shot("moj_czat")
        self.page.locator(".prefs input[type=color]").first.evaluate(
            "e => { e.value = '#ffffaa'; e.dispatchEvent(new Event('change')); }"
        )
        self.page.wait_for_timeout(150)
        style = self.page.locator(".mine .bubble").first.evaluate(
            "e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]"
        )
        self.assertEqual(style, ["rgb(255, 255, 170)", "rgb(17, 17, 17)"])
        self.page.get_by_role("button", name="Przywróć kolory z motywu").click()
        self.section("Rozmowy")
        row = self.page.locator(".talks").get_by_role("group", name="Rodzina")
        row.get_by_role("checkbox", name="Powiadomienia na telefon").uncheck()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"]["notify"]["convs"], {"mc:c:Rodzina": False})
        row.get_by_role("button", name="Ukryta").click()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.item("Rodzina").count(), 0)
        self.page.locator(".secs>button", has_text="ukryte: 1").wait_for()
        row.get_by_role("button", name="Zwykła").click()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.item("Rodzina").count(), 1)

    def test_question_marks(self):
        """Każdy „?” pokazuje swoje hasło z Pomocy, w obu językach."""
        for query, tabs, start in (
            ("", ("Węzły", "Przekaźniki", "Bot", "Ustawienia"), "Pomoc: "),
            ("jezyk=en", ("Nodes", "Repeaters", "Bot", "Settings"), "Help: "),
        ):
            self.open(query)
            seen = 0
            for tab in tabs:
                self.page.get_by_role("tab", name=tab).click()
                self.page.wait_for_timeout(400)
                sections = self.page.locator(".secs>button")
                for i in range(sections.count()):
                    if sections.nth(i).get_attribute("aria-expanded") != "true":
                        sections.nth(i).click()
                    ask = self.page.locator(f"button[aria-label^='{start}']:visible")
                    if not ask.count():
                        continue
                    ask.first.click()
                    box = self.page.locator("dialog.asked")
                    box.wait_for()
                    self.assertGreater(len(box.inner_text()), 60, (tab, i, box.inner_text()))
                    self.page.keyboard.press("Escape")
                    box.wait_for(state="detached")
                    seen += 1
            self.assertGreater(seen, 12, query)

    def test_question_marks_cover_nothing(self):
        """„?” nie może zasłaniać przycisków ani tytułów, w żadnym dziale i na żadnym ekranie."""
        check = """() => {
          const all = (root) => [...root.querySelectorAll('*')].flatMap((e) => [e, ...(e.shadowRoot ? all(e.shadowRoot) : [])]);
          const seen = all(document).filter((e) => e.checkVisibility && e.checkVisibility() && e.getClientRects().length);
          const marks = seen.filter((e) => e.localName === 'button' && e.textContent === '?');
          const rest = seen.filter((e) => e.matches('.in button, .in input, .in select, .in a') && !marks.includes(e));
          const text = seen.filter((e) => e.matches('.in h2')).map((e) => { const r = document.createRange(); r.selectNodeContents(e); return r; });
          const hits = (a, b) => a.left < b.right && b.left < a.right && a.top < b.bottom && b.top < a.bottom;
          return marks.flatMap((m) => [...rest, ...text].filter((e) => [...e.getClientRects()].some((r) => hits(m.getBoundingClientRect(), r))).map((e) => m.title + ' na: ' + (e.textContent || e.toString()).slice(0, 40)));
        }"""
        found, marks = set(), 0
        for size in ((1280, 860), (390, 800)):
            self.open("", *size)
            self.page.get_by_role("tab", name="Bot").click()
            self.page.get_by_role("button", name="Gotowa: odpowiedź na test").click()
            self.page.locator(".chip", has_text="#test").click()
            self.page.get_by_role("button", name="Zapisz regułę").click()
            for tab in ("Bot", "Węzły", "Przekaźniki", "Ustawienia"):
                self.page.get_by_role("tab", name=tab).click()
                self.page.wait_for_timeout(300)
                views = self.page.locator(".subs button")
                for view in range(max(1, views.count())):
                    if views.count():
                        views.nth(view).click()
                        self.page.wait_for_timeout(300)
                    for i in range(self.page.locator(".secs>button:visible").count()):
                        button = self.page.locator(".secs>button:visible").nth(i)
                        if button.get_attribute("aria-expanded") != "true":
                            button.click()
                        self.page.wait_for_timeout(60)
                        marks += self.page.locator("button:text-is('?'):visible").count()
                        found |= {f"{size[0]} {tab} {view}: {item}" for item in self.page.evaluate(check)}
        self.assertGreater(marks, 60)
        self.assertEqual(sorted(found), [])

    def test_settings(self):
        self.open()
        self.page.get_by_role("tab", name="Ustawienia").click()
        # Najpierw konto, z którego ktoś patrzy
        self.page.get_by_role("button", name="Robert", exact=True).wait_for()
        self.assertEqual(
            self.page.get_by_role("button", name="Robert", exact=True).get_attribute("aria-pressed"), "true"
        )
        self.shot("ustawienia")
        for name in ("Rozmowy", "Historia", "Integracja", "Konta"):
            self.section(name)
            self.assertEqual(self.page.locator(".secs>.in:visible").count(), 1)
            self.shot(f"ustawienia-{name}")
        self.page.get_by_role("button", name="Ala", exact=True).click()
        self.shot("ustawienia-konto")
        self.page.locator("label.row:visible", has_text="#okolica").locator("input").check()
        self.page.wait_for_timeout(100)
        saved = self.calls("settings")[-1]["settings"]["accounts"]
        self.assertEqual(saved["ala"]["channels"], ["Rodzina", "#okolica"])
        self.assertEqual(saved["tablet"], {"channels": ["Rodzina"], "signature": "Kuchnia:"})
        self.page.get_by_label("Telefon do powiadomień").select_option("mobile_app_telefon_ali")
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("settings")[-1]["settings"]["accounts"]["ala"]["phone"], "mobile_app_telefon_ali")
        # Odświeżenie danych nie zamyka sekcji ani nie zmienia osoby
        self.assertEqual(self.page.get_by_role("button", name="Ala", exact=True).get_attribute("aria-pressed"), "true")
        self.section("Rozmowy")
        self.page.get_by_label("Mała historia: Public").check()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"small": ["#test", "Public"]})
        self.page.get_by_role("tab", name="Węzły").click()
        self.section("Kanały i regiony")
        field = self.page.locator("input[placeholder*='#krakow']")
        for wrong in ("poznań", "dwa słowa"):
            field.fill(wrong)
            self.page.locator("text=bez polskich znaków, cyfry i myślniki, bez spacji").wait_for()
            self.assertTrue(self.page.get_by_role("button", name="Dodaj", exact=True).is_disabled())
        field.fill("Nowy")
        self.page.get_by_role("button", name="Dodaj", exact=True).click()
        self.page.locator("text=W węźle nie ma miejsca").wait_for()
        self.assertEqual(self.calls("node"), [{"action": "add_channel", "name": "#nowy", "node": "aaaaaa"}])
        # Powód stoi pod formularzem, a nazwa zostaje do poprawienia
        self.assertEqual(field.input_value(), "Nowy")
        gap = self.page.locator("text=W węźle nie ma miejsca").bounding_box()["y"] - field.bounding_box()["y"]
        self.assertTrue(0 < gap < 160, gap)

    def test_settings_on_phone(self):
        self.open("", 390, 800)
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.page.locator(".secs.tight").wait_for()
        shown = self.page.locator(".secs>.in:visible")
        self.assertEqual(shown.count(), 0)
        self.assertEqual(self.page.locator(".secs>button[aria-expanded=true]").count(), 0)
        self.shot("ustawienia-telefon")
        self.section("Rozmowy")
        self.assertEqual(shown.count(), 1)
        self.section("Konta")
        self.assertEqual(shown.count(), 1)
        self.assertTrue(self.page.get_by_role("button", name="Ala", exact=True).is_visible())
        self.page.locator(".secs>button", has_text="Konta").first.click()
        self.assertEqual(shown.count(), 0)

    def test_relay_base(self):
        self.open("", 1280, 1100)
        self.page.get_by_role("tab", name="Przekaźniki").click()
        self.page.get_by_role("button", name="Baza i mapa").click()
        self.section("Nazwy przekaźników")
        self.page.locator("p:text-is('Usłyszane: 412')").wait_for()
        self.assertEqual(self.page.get_by_role("button", name="Pobierz teraz").count(), 0)
        self.page.get_by_label("Pobieraj też z oficjalnej mapy").select_option("near")
        self.page.locator("text=Odległość od domu: 200 km").wait_for()
        self.assertEqual(self.calls("settings")[-1]["settings"], {"relay_map": "near"})
        self.page.get_by_label("Aktualizuj z mapy").select_option("month")
        self.page.get_by_label("Usuwaj niesłyszane od").select_option("90")
        self.page.wait_for_timeout(150)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"relay_days": 90})
        self.section("Lista przekaźników")
        self.page.locator("text=50 / 62").wait_for()
        self.shot("baza")
        self.page.get_by_role("button", name="Pokaż więcej").click()
        self.page.locator("text=62 / 62").wait_for()
        self.page.get_by_label("Szukaj nazwy lub klucza").fill("komin")
        self.page.locator("text=1 / 1").wait_for()
        self.page.get_by_role("button", name="Usuń", exact=True).click()
        self.page.locator(".entry:not(.best) button").last.click()
        self.page.locator("text=Nic nie znaleziono.").wait_for()
        self.section("Nazwy przekaźników")
        # Wyłączenie pamięci pyta o to, co już zebrano
        self.page.get_by_label("Pamiętaj usłyszane przekaźniki").uncheck()
        self.page.get_by_role("button", name="Usuń zebrane").click()
        self.page.locator("p", has_text="Usłyszane: 0").wait_for()
        self.page.get_by_role("button", name="Usuń całą bazę").click()
        self.page.get_by_role("button", name="Na pewno usunąć całą bazę?").click()
        self.page.wait_for_timeout(100)
        self.assertEqual([call["what"] for call in self.calls("relay_forget")], ["bb2200000000", "heard", "all"])
        self.page.get_by_role("button", name="Moje przekaźniki").click()
        self.section("Nazwa, moc i pozycja")
        self.page.locator("h3:visible", has_text="Nazwa, moc i pozycja").wait_for()

    def test_node_next_to_message(self):
        bot = "hass.add('mc:c:#okolica', hass.message(0, 'WEZEL', 'ACK', { o: true, n: 'Bot', b: true, rn: 'Próba', w: 'aaaaaa', x: { by: [['Las', 1]], end: true } }))"
        human = "hass.add('mc:c:#okolica', hass.message(0, 'WEZEL', 'Hej', { o: true, u: 'robert', n: 'Robert', w: 'aaaaaa', x: { by: [['Las', 1]], end: true } }))"
        for query, count in (("", 1), ("dwa", 2)):
            self.open(query)
            self.item("#okolica").click()
            self.page.evaluate(bot)
            self.page.evaluate(human)
            self.page.locator(".bubble", has_text="Hej").wait_for()
            # Przy jednym węźle tylko bot, przy kilku każda własna wiadomość
            self.assertEqual(self.page.locator(".through", has_text="przez WEZEL").count(), count)
            self.page.get_by_role("button", name="powtórzył 1 przekaźnik").nth(-2).click()
            self.page.locator("text=Nadane przez: WEZEL").wait_for()
            self.page.locator("text=Reguła: Próba").wait_for()
            self.shot(f"wezel_przy_wiadomosci_{count}")
            if count == 1:
                self.page.close()

    def test_click_on_relay(self):
        self.open()
        self.page.locator(".item", has_text="Kolega").click()
        self.page.get_by_role("button", name="3 hopy").last.click()
        info = self.page.locator(".relay-info")
        self.page.get_by_role("button", name="Las", exact=True).click()
        info.locator("text=Usłyszany przez Twój węzeł").wait_for()
        self.shot("przekaznik")
        self.page.get_by_role("button", name="7c", exact=True).click()
        info.locator("text=Szczyt 8 i kolejnych 3.").wait_for()
        self.page.get_by_role("button", name="a41357", exact=True).click()
        info.locator("text=Nieznany.").wait_for()
        # Kliknięcie obok zamyka
        self.page.locator(".bubble", has_text="Spokojnie łapię").click()
        self.assertEqual(info.text_content(), "")

    def test_person_menu(self):
        self.open()
        page = self.page
        page.locator(".item", has_text="#okolica").click()
        menu = page.locator(".person")
        page.get_by_role("button", name="Kominiarz", exact=True).last.click()
        menu.get_by_role("button", name="Dodaj kontakt (klucz 22222222)").wait_for()
        self.shot("osoba")
        menu.get_by_role("button", name="Dodaj kontakt").click()
        menu.get_by_role("button", name="Napisz prywatnie").wait_for()
        # Advert także przy dodanej osobie, bo ona też musi dodać Ciebie
        menu.get_by_role("button", name="Wyślij advert").wait_for()
        self.shot("osoba")
        self.assertEqual(
            self.calls("node")[-1], {**self.calls("node")[-1], "action": "add_contact", "key": "222222222222"}
        )
        # Dwie osoby o tej samej nazwie: wybór według klucza
        page.get_by_role("button", name="Rowerzysta", exact=True).last.click()
        menu.locator("text=Tak nazywa się kilka osób").wait_for()
        self.assertEqual(menu.count(), 1)
        self.assertEqual(menu.get_by_role("button").count(), 7)  # z „Pokaż na mapie”
        page.keyboard.press("Escape")
        menu.get_by_role("button", name="Pokaż wiadomości tej osoby").click()
        page.locator(".item", has_text="Rowerzysta: Wiadomość 60").wait_for()
        self.assertEqual(page.locator(".item", has_text="Kominiarz:").count(), 0)
        # Kto napisał prywatnie, ten ma już nasz węzeł i advert jest zbędny
        page.locator("input[type=search]").first.fill("")
        self.item("Kolega").click()
        page.get_by_role("button", name="Kolega", exact=True).last.click()
        menu.get_by_role("button", name="Pokaż wiadomości tej osoby").wait_for()
        page.locator(".person >> text=Wczytuję").wait_for(state="detached")
        self.assertEqual(menu.get_by_role("button").count(), 3)
        page.keyboard.press("Escape")
        # Osoba, której węzeł jeszcze nie słyszał
        page.locator("input[type=search]").first.fill("")
        page.locator("aside .group", has_text="Testowe").click()
        page.locator(".item", has_text="#test").click()
        page.get_by_role("button", name="Wędrowiec", exact=True).last.click()
        menu.get_by_role("button", name="Wyślij advert").wait_for()
        self.shot("osoba_nieslyszana")
        page.get_by_role("button", name="Wędrowiec", exact=True).last.click()
        self.assertEqual(menu.count(), 0)

    def names(self):
        return self.page.locator(".items .item .top b").all_text_contents()

    def test_groups(self):
        """Grupy w ramkach, kolejność i przenoszenie do „Moje” w „Mój czat”."""
        self.open()
        page = self.page
        heads = page.locator("aside .group .gname")
        self.assertEqual(
            [text.rstrip("0123456789 ") for text in heads.all_text_contents()], ["Prywatne", "Publiczne", "Testowe"]
        )
        self.assertEqual(self.names(), ["#emergency", "Rodzina", "Kolega", "#okolica", "Public"])
        self.shot("grupy")
        # Jedna strzałka: wspólny styl dymka nie może dorysować drugiej
        arrow = "e => getComputedStyle(e, '::after').content"
        self.assertEqual(page.locator("aside .group").first.evaluate(arrow), "none")
        heads.nth(2).click()
        self.assertIn("#test", self.names())
        heads.nth(0).click()
        self.assertNotIn("Rodzina", self.names())
        heads.nth(0).click()
        self.item("Rodzina").click()
        page.get_by_role("button", name="Mój czat").click()
        self.section("Grupy i kolejność")
        self.shot("kolejnosc")
        # Strzałka włącza własną kolejność, a potem można też przeciągać na liście
        page.get_by_role("button", name="Przesuń niżej: Rodzina").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.names()[1:3], ["Kolega", "Rodzina"])
        page.get_by_label("Publiczne: Kolejność").select_option("own")
        page.wait_for_timeout(100)
        self.item("Public").drag_to(self.item("#okolica"))
        page.wait_for_timeout(100)
        self.assertEqual(self.names()[3:5], ["Public", "#okolica"])
        row = lambda name: page.locator(".ord", has=page.locator(f"b:text-is('{name}')"))  # noqa: E731
        row("#okolica").locator("b").drag_to(row("Public").locator("b"))
        page.wait_for_timeout(100)
        self.assertEqual(self.names()[3:5], ["#okolica", "Public"])
        # Publicznego nie da się przenieść do prywatnych
        pick = page.get_by_label("#okolica: w grupie")
        self.assertEqual(pick.locator("option").evaluate_all("l => l.map((o) => o.value)"), ["mine", "public", "test"])
        pick.select_option("mine")
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"]["mine"], ["mc:c:#okolica"])
        self.assertEqual((heads.first.text_content(), self.names()[1]), ("Moje 1", "#okolica"))
        self.assertEqual(self.item("#okolica").locator(".kind").get_attribute("title"), "Kanał publiczny")
        page.get_by_role("button", name="Grupa wyżej: Testowe").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"], {"groups": ["mine", "private", "test", "public"]})
        page.locator(".in.on").get_by_label("Rodzina: w grupie").select_option("mine")
        page.wait_for_timeout(100)
        self.assertEqual(heads.first.text_content(), "Moje 2")
        self.shot("grupy_moje")

    def test_first_unread(self):
        """Dużo nowych: rozmowa otwiera się przy pierwszej, a licznik maleje przy przewijaniu."""
        for width in (1280, 390):
            self.open("zalegle", width=width)
            page = self.page
            self.item("#okolica").click()
            latest = page.get_by_role("button", name="↓ Najnowsze")
            latest.wait_for()
            page.wait_for_timeout(400)
            view = "e => { const l = e.closest('.list').getBoundingClientRect(), r = e.getBoundingClientRect(); return r.top - l.top; }"
            self.assertTrue(0 <= page.locator(".day.fresh").evaluate(view) < 250)
            before = page.locator(".msg", has=page.locator("text='Wiadomość 20'")).evaluate(view)
            self.assertTrue(0 <= before < 60, before)
            left = lambda: int(latest.inner_text().split("(")[1].rstrip(")"))  # noqa: E731
            start = left()
            self.assertTrue(10 < start < 41, start)
            self.assertIn("until", self.calls("read")[-1])
            self.shot(f"nieprzeczytane_{width}")
            page.locator(".list").evaluate("e => e.scrollBy(0, 500)")
            page.wait_for_timeout(400)
            self.assertLess(left(), start)
            latest.click()
            page.wait_for_timeout(400)
            self.assertFalse(latest.is_visible())
            self.assertEqual(self.calls("read")[-1], {"conv": "mc:c:#okolica"})
            if width == 1280:
                self.page.close()

    def test_few_unread_stay_at_the_bottom(self):
        self.open("zegar")
        self.item("#okolica").click()
        self.page.locator(".day.fresh").wait_for()
        self.page.wait_for_timeout(400)
        self.assertFalse(self.page.get_by_role("button", name="↓ Najnowsze").is_visible())
        # Zły zegar nadawcy dopiero w szczegółach
        self.assertEqual(self.page.locator("text=Zegar nadawcy").count(), 0)
        self.page.get_by_role("button", name="1 hop", exact=True).last.click()
        self.page.locator("text=Zegar nadawcy: spóźnia się o 3 godz.").wait_for()
        self.shot("zegar_nadawcy")

    def test_own_icons(self):
        self.open()
        page = self.page
        page.get_by_role("button", name="Mój czat").click()
        self.section("Wygląd")
        page.get_by_role("button", name="Usuń ikonkę 🏡").click()
        page.wait_for_timeout(100)
        page.locator(".mark").get_by_role("button", name="+ Dodaj").click()
        page.get_by_label("Wpisz albo wklej ikonkę").fill("🎣👩‍🚒")
        page.keyboard.press("Enter")
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"], {"icons": "📻 🎣 👩‍🚒"})
        self.shot("ikonki_moje")
        page.evaluate("document.querySelector('mesh-radio-chat-panel')._client.setPrefs({ icons: '' })")
        page.get_by_role("button", name="Mój czat").click()
        page.get_by_role("button", name="😊 Ikonki").click()
        page.get_by_role("button", name="Moje", exact=True).click()
        page.locator("text=Nie masz jeszcze własnych ikonek").wait_for()
        page.locator(".adder").get_by_role("button", name="+ Dodaj").click()
        page.locator(".adder input").fill("🌊")
        page.locator(".adder").get_by_role("button", name="Dodaj", exact=True).click()
        page.get_by_role("button", name="Wstaw 🌊").click()
        self.assertEqual(page.locator("textarea").input_value(), "🌊")

    def test_sound(self):
        """Pola wyboru dźwięku: grupa, jedna rozmowa, oznaczenie i osoba. Zapis tylko w przeglądarce."""
        self.open()
        page = self.page
        page.evaluate("window.played = []")
        page.get_by_role("button", name="Mój czat").click()
        self.section("Rozmowy")
        talks, whole = page.locator(".talks"), page.get_by_role("checkbox", name="Dźwięk, cała grupa: Publiczne")
        row = lambda name: page.get_by_role("checkbox", name=f"Dźwięk: {name}", exact=True)  # noqa: E731
        # Wyłączony dźwięk: nic nie da się kliknąć, a przycisk włącza go na miejscu
        self.assertTrue(whole.is_disabled() and row("#okolica").is_disabled())
        talks.get_by_role("button", name="Włącz dźwięk").click()
        self.assertEqual(talks.get_by_role("button", name="Włącz dźwięk").count(), 0)
        self.assertTrue(row("Rodzina").is_checked())
        whole.check()
        self.assertTrue(row("#okolica").is_checked() and row("Public").is_checked())
        whole.uncheck()
        row("#okolica").check()
        self.assertTrue(whole.evaluate("e => e.indeterminate"))
        # Alarmowy gra zawsze, a wyciszony nigdy
        self.assertEqual(row("#emergency").count(), 0)
        talks.get_by_role("group", name="#emergency").get_by_text("gra zawsze").wait_for()
        self.assertTrue(row("#test").is_disabled())
        self.shot("dzwiek_rozmowy")
        self.section("Powiadomienia i dźwięk")
        self.assertTrue(page.get_by_role("checkbox", name="Zagraj dźwięk").is_checked())
        page.get_by_label("Nazwa osoby").fill("Marek")
        page.keyboard.press("Enter")
        page.get_by_role("button", name="usuń: Marek").wait_for()
        self.shot("dzwiek")
        ask = """async ([id, who, text]) => { const S = await import('/custom_components/mesh_radio_chat/frontend/dzwiek.js?v=t');
            const client = window.meshRadioChat; return S.wanted(client.state, client.conv(id), { s: who, m: text }); }"""
        want = lambda *data: page.evaluate(ask, list(data))  # noqa: E731
        self.assertEqual(want("mc:c:Rodzina", "Ola", "hej"), "plain")
        self.assertEqual(want("mc:c:#okolica", "Ola", "hej"), "plain")
        self.assertEqual(want("mc:c:Public", "Ola", "hej"), "")
        self.assertEqual(want("mc:c:Public", "Ola", "@[WEZEL] hej"), "plain")
        self.assertEqual(want("mc:c:Public", "marek", "hej"), "plain")
        self.assertEqual(want("mc:c:#emergency", "Ola", "hej"), "alarm")
        self.assertEqual(want("mc:c:#test", "Marek", "hej"), "")  # wyciszony
        self.assertEqual(self.calls("prefs"), [])
        page.get_by_role("button", name="▶ Alarmowy").click()

    def test_seek_in_conversation(self):
        """Lupa w nagłówku: podświetlenie, licznik, strzałki i starsze, jeszcze niewczytane wiadomości."""
        self.open()
        page = self.page
        self.item("#okolica").click()
        lens = page.locator(".head").get_by_role("button", name="Szukaj w tej rozmowie")
        lens.click()
        field = page.locator(".seekbar input")
        field.fill("wiadomosc")
        many = page.locator(".seekbar .many")
        page.locator(".seekbar .many", has_text="60 z 60").wait_for()
        self.assertTrue(page.get_by_role("button", name="Późniejsza").is_disabled())
        now = page.locator(".hitnow .bubble")
        self.assertIn("Wiadomość 60", now.inner_text())
        self.assertEqual(now.locator("mark.hit").inner_text(), "Wiadomość")
        self.shot("szukaj")
        field.press("Enter")
        page.locator(".seekbar .many", has_text="59 z 60").wait_for()
        field.fill("wiadomość 1")  # 1 i od 10 do 19
        page.locator(".seekbar .many", has_text="11 z 11").wait_for()
        for _ in range(10):
            page.get_by_role("button", name="Wcześniejsza").click()
        page.locator(".seekbar .many", has_text="1 z 11").wait_for()
        page.locator(".hitnow .bubble", has_text="Wiadomość 1").wait_for()
        self.assertTrue(now.is_visible())
        field.fill("dzien")
        page.locator(".seekbar .many", has_text="z").wait_for()
        field.fill("chleb")
        page.locator("text=W tej rozmowie nie ma „chleb”.").wait_for()
        self.assertEqual(many.inner_text(), "brak")
        page.get_by_role("button", name="Szukaj we wszystkich rozmowach").click()
        self.assertFalse(page.locator(".seekbar").is_visible())
        page.locator("aside .item", has_text="Jadę po chleb").first.wait_for()
        self.assertEqual(page.locator("mark.hit").count(), 0)
        # Esc zamyka, a zmiana rozmowy też
        lens.click()
        field.fill("dzien")
        field.press("Escape")
        self.assertEqual(lens.get_attribute("aria-pressed"), "false")

    def test_seek_on_phone(self):
        self.open(width=360, height=700)
        self.item("#okolica").click()
        self.page.locator(".head").get_by_role("button", name="Szukaj w tej rozmowie").click()
        self.page.locator(".seekbar input").fill("agregat")
        self.page.locator("text=W tej rozmowie nie ma „agregat”.").wait_for()
        self.shot("szukaj_telefon")
        self.page.get_by_role("button", name="Szukaj we wszystkich rozmowach").click()
        self.page.locator(".root:not(.open)").wait_for()
        self.assertEqual(self.page.get_by_label("Szukaj w wiadomościach").input_value(), "agregat")

    def test_theme_background(self):
        """Tło motywu bez zmian, tylko pod czatem i z wyłącznikiem. Bez niego nie ma nawet przełącznika."""
        self.open()
        page = self.page
        page.get_by_role("button", name="Mój czat").click()
        self.section("Wygląd")
        self.assertEqual(page.locator("text=Tło z motywu").count(), 0)
        page.close()
        self.open("tlo")
        page = self.page
        image = lambda: page.locator(".body").evaluate("e => getComputedStyle(e).backgroundImage")  # noqa: E731
        self.assertIn("gradient", image())
        self.item("#okolica").click()
        self.shot("tlo")
        page.get_by_role("tab", name="Ustawienia").click()
        self.assertEqual(image(), "none")
        page.get_by_role("tab", name="Czat").click()
        page.get_by_role("button", name="Mój czat").click()
        self.section("Wygląd")
        page.locator("label.row", has_text="Tło z motywu").locator("input").uncheck()
        page.wait_for_timeout(100)
        self.assertEqual(image(), "none")
        self.assertEqual(self.calls("prefs")[-1]["prefs"], {"backdrop": False})

    def test_group_headings_stay_with_filters(self):
        """Przy „Nowe” i „Prywatne” też widać, z jakiej grupy są rozmowy."""
        self.open()
        heads = self.page.locator("aside .group .gname")
        for name, wanted in (("Prywatne", "Prywatne"), ("Nowe", None)):
            self.page.locator(".filters").get_by_role("button", name=name).click()
            self.page.wait_for_timeout(100)
            self.assertGreater(heads.count(), 0)
            if wanted:
                self.assertIn(wanted, heads.first.text_content())
        self.assertEqual(self.page.locator("aside .grp").count(), heads.count())

    def side_menu(self, address=""):
        self.page.evaluate(
            "to => { history.pushState(null, '', location.pathname + location.search + to);"
            " dispatchEvent(new CustomEvent('location-changed')); }",
            address,
        )

    def test_side_menu_returns_to_chat(self):
        """Kliknięcie „Czat radiowy” w menu bocznym otwiera czat z ostatnią rozmową."""
        self.open()
        page = self.page
        self.item("Rodzina").click()
        page.get_by_role("tab", name="Ustawienia").click()
        self.side_menu()
        page.get_by_role("tab", name="Czat", selected=True).wait_for()
        self.assertEqual(page.locator(".head h2").inner_text(), "Rodzina")
        self.side_menu("#mc%3Ac%3A%23okolica")  # dotknięte powiadomienie
        page.locator(".head h2", has_text="#okolica").wait_for()
        # Niezapisana reguła bota najpierw pyta
        page.get_by_role("tab", name="Bot").click()
        page.get_by_role("button", name="Gotowa: odpowiedź na test").click()
        page.locator(".chip", has_text="Rodzina").click()
        self.side_menu()
        page.locator("text=Porzucić zmiany?").wait_for()
        page.get_by_role("tab", name="Bot", selected=True).wait_for()
        self.side_menu()
        page.get_by_role("tab", name="Czat", selected=True).wait_for()

    def test_side_menu_on_phone(self):
        self.open(width=400, height=800)
        self.item("Rodzina").click()
        self.page.locator(".root.open").wait_for()
        self.side_menu()
        self.page.locator(".root:not(.open)").wait_for()
        self.assertTrue(self.item("Rodzina").is_visible())

    def test_one_group_has_no_heading(self):
        self.open("domownik")
        self.assertEqual(self.page.locator(".group").count(), 0)

    def test_two_nodes(self):
        self.open("dwa")
        page = self.page
        page.locator("text=Połączone węzły: 1 / 2").wait_for()
        self.item("Rodzina").click()
        page.get_by_label("Nadaje").select_option("bbbbbb")
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"], {"via": {"mc:c:Rodzina": "bbbbbb"}})
        page.locator("text=Węzeł DZIALKA jest niedostępny").wait_for()
        page.locator("textarea").fill("hej")
        self.assertTrue(page.locator("button[type=submit]").is_disabled())
        self.shot("dwa_wezly")
        page.get_by_role("tab", name="Ustawienia").click()
        page.get_by_role("button", name="Ala", exact=True).click()
        page.get_by_label("Nadaje przez węzeł").select_option("bbbbbb")
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("settings")[-1]["settings"]["accounts"]["ala"]["node"], "bbbbbb")
        self.assertEqual(page.get_by_label("Nadaje przez węzeł").input_value(), "bbbbbb")
        self.shot("konto_wezel")
        page.get_by_role("tab", name="Czat", exact=True).click()
        self.item("#okolica").click()
        page.wait_for_timeout(100)
        self.assertFalse(page.get_by_label("Nadaje").is_visible())
        page.get_by_role("tab", name="Węzły").click()
        self.shot("wezly")
        page.get_by_role("button", name="DZIALKA").click()
        self.section("Kontakty")
        page.locator(".people").wait_for()
        self.assertEqual({call["node"] for call in self.calls("node_info")}, {"aaaaaa", "bbbbbb"})
        self.assertEqual(self.calls("contacts")[-1]["node"], "bbbbbb")

    def test_history_scale(self):
        self.open()
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Historia")
        card = self.page.locator(".secs>.in:visible")
        ranges = card.locator("input").evaluate_all("list => list.map((x) => [x.min, x.max, x.value])")
        self.assertEqual(
            ranges, [["1", "24", "6"], ["50", "1000", "200"], ["50", "1000", "100"], ["50", "1000", "1000"]]
        )
        card.scroll_into_view_if_needed()
        self.shot("historia")

    def test_relay_chart(self):
        self.open()
        self.page.get_by_role("tab", name="Węzły").click()
        self.section("Siła odbioru")
        chart = self.page.locator(".plot")
        chart.wait_for()
        for days in ("24 h", "3 dni", "7 dni"):
            self.page.get_by_role("button", name=days, exact=True).click()
            self.page.wait_for_timeout(150)
            # Trzy przekaźniki, z których jeden miał przerwę, i szum pod spodem
            self.page.wait_for_timeout(100)
            self.assertGreaterEqual(chart.locator("polyline").count(), 4)
            self.assertNotIn("NaN", chart.inner_html())
            self.assertGreater(chart.locator("text").count(), 8)
            chart.scroll_into_view_if_needed()
            self.shot("wykres-" + days.replace(" ", ""))
        self.page.get_by_role("button", name="24 h", exact=True).click()
        self.page.locator("text=Coś blisko anteny zakłóca odbiór od").wait_for()
        self.page.locator("text=ostatnio słyszany").wait_for()
        names = self.page.locator(".relays b").all_text_contents()
        self.assertEqual(names, ["Wieża Północ", "Komin", "Las"])
        self.page.locator("text=część wiadomości nie dojdzie").wait_for()

    def tab_node(self, *flags):
        self.open(*flags)
        self.page.get_by_role("tab", name="Węzły").click()
        self.page.get_by_role("heading", name="Stan i zegar").wait_for()
        self.page.locator(".people").wait_for(state="attached")

    def test_my_node(self):
        self.tab_node()
        page = self.page
        self.shot("wezel")
        self.assertEqual(
            page.locator(".secs-head:visible").all_text_contents(), ["Podgląd", "Ustawienia", "Testy", "Kopie"]
        )
        self.section("Nazwa i pozycja")
        name = page.get_by_role("textbox", name="Nazwa", exact=True)
        name.fill("NOWY")
        page.get_by_role("button", name="Zapisz", exact=True).click()
        page.locator("text=Zapisano ✓").wait_for()
        page.get_by_role("button", name="Wstaw z Home Assistanta").click()
        page.get_by_role("button", name="Zapisz pozycję").click()
        self.section("Kontakty")
        page.get_by_label("Dodawaj usłyszane kontakty same").select_option("people")
        page.wait_for_timeout(150)
        self.assertEqual(
            [{key: call[key] for key in ("name", "value")} for call in self.calls("node_set")],
            [
                {"name": "name", "value": "NOWY"},
                {"name": "position", "value": {"lat": 50.1, "lon": 20}},
                {"name": "auto", "value": "people"},
            ],
        )
        self.section("Stan i zegar")
        reboot = page.get_by_role("button", name="Restart węzła")
        reboot.click()
        self.assertEqual(self.calls("node"), [])

    def test_contacts(self):
        self.tab_node()
        page = self.page
        self.section("Kontakty")
        page.locator("summary", has_text="Porządki").click()
        page.get_by_role("button", name="Zaznacz").click()
        # Bez osób i bez własnego przekaźnika
        page.get_by_role("button", name="Usuń zaznaczone (15)").click()
        page.get_by_role("button", name="Na pewno usunąć z węzła? (15)").click()
        page.locator("text=Usunięto: 15 / 15").wait_for()
        keys = self.calls("contacts_remove")[0]["keys"]
        self.assertNotIn("abcdefabcdef", keys)
        self.assertNotIn("000000000000", keys)
        page.get_by_role("button", name="Osoby 1").click()
        self.assertEqual(page.locator(".people label").count(), 1)

    def test_heard_contacts_and_trace(self):
        """Usłyszane węzły: dodawanie i sprawdzenie trasy automatycznie i ręcznie."""
        self.tab_node()
        page = self.page
        self.section("Kontakty")
        page.get_by_role("button", name="Usłyszane 6").click()
        rows = page.locator(".people .person")
        self.assertIn("Wieża Północ", rows.nth(1).text_content())
        page.get_by_label("Sortuj").select_option("near")
        self.assertIn("Wieża Północ", rows.first.text_content())
        page.get_by_role("button", name="Szczegóły: Dolina 2").click()
        self.shot("uslyszane")
        page.locator(".about").get_by_role("button", name="Sprawdź trasę").click()
        self.assertEqual(page.get_by_role("button", name="Automatycznie").get_attribute("aria-pressed"), "true")
        # Zapamiętaną drogę widać przed próbą, a „Zmień” przenosi ją do ręcznego wyboru
        page.locator(".known", has_text="Wieża Północ").wait_for()
        self.assertRegex(page.locator(".known").text_content(), r"Zapamiętana droga: Twój węzeł → .+ → .+ → Dolina 2")
        self.assertEqual(self.calls("trace"), [])
        self.shot("slad_droga")
        page.get_by_role("button", name="Zmień tę drogę").click()
        self.assertEqual(page.get_by_role("button", name="Usuń z trasy").count(), 2)
        for _ in range(2):
            page.get_by_role("button", name="Usuń z trasy").first.click()
        for key in ("bb2200000000", "aa1100000000"):
            page.get_by_role("searchbox", name="Dodaj przekaźnik po drodze").fill(key[:4])
            hits = page.get_by_role("group", name="Dodaj przekaźnik po drodze").locator("button")
            self.assertEqual(hits.count(), 1)
            hits.click()
        page.get_by_role("button", name="wyżej: Wieża Północ").click()
        self.assertEqual(self.calls("trace"), [])
        page.get_by_role("button", name="Sprawdź trasę").last.click()
        page.locator("text=Trasa działa").wait_for()
        sent = self.calls("trace")[0]
        self.assertEqual((sent["key"], sent["path"]), ("cc3300000000", ["aa1100000000", "bb2200000000"]))
        way = page.locator(".way").text_content()
        self.assertIn("(−9,5 dB) Dolina 2 najsłabszy odcinek cel", way)
        self.assertTrue(page.get_by_role("button", name="Sprawdź jeszcze raz za").is_disabled())
        page.locator(".way").scroll_into_view_if_needed()
        self.shot("slad")
        # Lista zostaje nad wynikiem: szukanie po nazwie i zmiana celu bez zamykania
        page.get_by_role("searchbox", name="Dokąd").fill("pół")
        goals = page.get_by_role("group", name="Dokąd").locator("button")
        self.assertEqual(goals.count(), 1)
        self.assertTrue(page.locator(".way").is_visible())
        page.get_by_role("searchbox", name="Dokąd").fill("nie ma takiego")
        page.locator("text=Nie ma takiego przekaźnika").wait_for()
        page.get_by_role("searchbox", name="Dokąd").fill("")
        self.shot("slad_lista")
        # Przerwa między próbami jest wspólna, więc po zmianie celu przycisk dalej odlicza
        page.get_by_role("group", name="Dokąd").get_by_role("button", name="Wieża Północ").click()
        self.assertTrue(page.get_by_role("button", name="Sprawdź trasę za").is_disabled())
        page.get_by_role("group", name="Dokąd").get_by_role("button", name="Dolina 2").click()
        page.locator(".known").wait_for()
        page.evaluate("window.skok = Date.now; Date.now = () => window.skok() + 31000")
        page.get_by_role("button", name="Sprawdź trasę", exact=True).last.click()
        page.locator("text=Trasa działa").wait_for()
        page.evaluate("Date.now = window.skok")
        page.get_by_role("button", name="Pokaż na mapie").last.click()
        page.locator("dialog >> text=Dolina 2 (cel)").wait_for()
        page.keyboard.press("Escape")
        self.section("Kontakty")
        page.get_by_role("button", name="Dodaj: Dolina 2").click()
        page.get_by_role("button", name="Zapisane 27").wait_for()
        self.assertEqual(self.calls("node")[-1]["key"], "cc3300000000")

    def test_trace_lost_on_phone(self):
        self.open("", 390, 844)
        page = self.page
        page.get_by_role("tab", name="Węzły").click()
        self.section("Kontakty")
        page.get_by_role("button", name="Usłyszane 6").click()
        page.get_by_role("button", name="Szczegóły: Komin", exact=True).click()
        self.shot("uslyszane_telefon")
        page.locator(".about").get_by_role("button", name="Sprawdź trasę").click()
        page.get_by_role("button", name="Wybieram sam").click()
        page.get_by_role("button", name="Sprawdź trasę").last.click()
        page.locator("text=Pakiet nie wrócił").wait_for()
        wide = page.evaluate(
            "document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelector('.scroll').scrollWidth"
        )
        self.assertLessEqual(wide, 390)

    def test_hide_person(self):
        self.open()
        page = self.page
        self.item("#okolica").click()
        page.locator(".who", has_text="Kominiarz").last.click()
        page.get_by_role("button", name="Ukryj tę osobę").click()
        page.locator("text=Ukryte wiadomości").wait_for()
        self.assertEqual(self.calls("prefs")[-1]["prefs"]["hide"], ["Kominiarz"])
        self.assertEqual(page.locator(".who", has_text="Kominiarz").count(), 0)
        # Nowa wiadomość ukrytej osoby nie zapala licznika na innym kanale
        before = self.item("Rodzina").text_content()
        page.evaluate("hass.add('mc:c:Rodzina', hass.message(0, 'Kominiarz', 'Znowu ja'))")
        page.wait_for_timeout(100)
        self.assertEqual(self.item("Rodzina").text_content(), before)
        page.locator(".hid button").click()
        self.assertGreater(page.locator(".msg.dim").count(), 0)
        self.shot("ukryta_osoba")
        page.get_by_role("button", name="Mój czat").click()
        self.section("Ukryte")
        page.locator(".prefs .row", has_text="Kominiarz").get_by_role("button").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("prefs")[-1]["prefs"]["hide"], [])
        self.assertFalse(page.locator(".hid").is_visible())

    def test_delete_contact_and_chat(self):
        """Usunięcie kontaktu z czatu i z Węzłów oraz całej rozmowy, zawsze z potwierdzeniem."""
        self.open()
        page = self.page
        self.item("Kolega").click()
        page.get_by_role("button", name="Kolega", exact=True).last.click()
        page.locator(".person").get_by_role("button", name="Usuń kontakt").click()
        self.assertEqual(self.calls("contacts_remove"), [])
        self.shot("usun_kontakt")
        page.locator(".person").get_by_role("button", name="Na pewno usunąć z węzła?").click()
        page.locator(".person").get_by_role("button", name="Dodaj kontakt").wait_for()
        self.assertEqual(self.calls("contacts_remove")[0]["keys"], ["abcdefabcdef"])
        page.get_by_role("button", name="Mój czat").click()
        self.section("Rozmowy")
        page.get_by_role("button", name="Usuń rozmowę: Kolega").click()
        # Ustawienia nie mogą na siebie zachodzić, także gdy jest ich dużo
        clash = """() => { const boxes = [...document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelectorAll('.prefs .in.on .set > *')].map((node) => [node.offsetLeft, node.offsetTop, node.offsetLeft + node.offsetWidth, node.offsetTop + Math.max(node.offsetHeight, node.scrollHeight)]);
          return boxes.some((a, i) => boxes.some((b, j) => i < j && a[0] < b[2] && b[0] < a[2] && a[1] < b[3] - 1 && b[1] < a[3] - 1)); }"""
        self.assertFalse(page.evaluate(clash))
        self.shot("usun_rozmowe")
        self.assertEqual(self.calls("forget"), [])
        page.get_by_role("button", name="Na pewno usunąć? Zniknie").click()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("forget"), [{"conv": "mc:d:abcdefabcdef"}])
        self.assertEqual(self.item("Kolega").count(), 0)
        page.get_by_role("tab", name="Węzły").click()
        self.section("Kontakty")
        page.get_by_role("button", name="Szczegóły: Pokój").click()
        page.get_by_role("button", name="Usuń kontakt").click()
        page.get_by_role("button", name="Na pewno usunąć z węzła?").click()
        page.locator("text=Usunięto: 1 / 1").wait_for()
        self.assertEqual(self.calls("contacts_remove")[-1]["keys"], ["eeeeeeeeeeee"])
        # Własnego przekaźnika tak się nie usunie
        page.get_by_role("button", name="Szczegóły: Przekaźnik 1", exact=True).click()
        self.assertEqual(page.get_by_role("button", name="Usuń kontakt").count(), 0)

    def test_search_jumps(self):
        """Wynik wyszukiwania otwiera rozmowę na tej wiadomości, także starej."""
        self.open()
        page = self.page
        page.locator("input[type=search]").fill("Wiadomość 2")
        page.locator(".item", has_text="Wiadomość 2").first.click()
        self.assertIn("until", {**self.calls("messages")[-1], "until": 1})
        row = page.locator(".msg.found")
        row.wait_for()
        self.assertIn("Wiadomość 2", row.text_content())
        self.assertTrue(
            row.evaluate(
                "(node) => { const a = node.getBoundingClientRect(), b = node.parentElement.getBoundingClientRect(); return a.top >= b.top && a.bottom <= b.bottom; }"
            )
        )
        self.shot("szukanie")
        page.get_by_role("button", name="Daty").click()
        page.locator("input[type=search]").fill("")
        page.get_by_label("Od").fill("2020-01-01")
        page.get_by_label("Do", exact=True).fill("2020-01-02")
        page.locator("aside >> text=Nic tu nie ma").wait_for()
        found = self.calls("search")[-1]
        self.assertEqual((found["text"], found["until"] - found["since"]), ("", 2 * 86400))
        page.get_by_role("button", name="Daty").click()
        self.assertTrue(self.item("Rodzina").is_visible())

    def test_copy_and_enter(self):
        self.open()
        page = self.page
        self.item("Rodzina").click()
        page.context.grant_permissions(["clipboard-read", "clipboard-write"])
        page.locator(".msg", has_text="Masło i mleko").get_by_role("button", name="Kopiuj").click()
        page.locator("text=Skopiowano").wait_for()
        self.assertEqual(page.evaluate("navigator.clipboard.readText()"), "Masło i mleko")
        field = page.locator("textarea")
        field.fill("jeden")
        field.press("Enter")
        self.assertEqual(self.calls("send"), [])
        page.evaluate("hass.callWS({ type: 'x/prefs', prefs: { enter: true } })")
        page.wait_for_timeout(100)
        field.press("Shift+Enter")
        self.assertEqual(self.calls("send"), [])
        field.fill("dwa")
        field.press("Enter")
        page.locator(".bubble", has_text="dwa").wait_for()
        self.assertEqual([call["text"] for call in self.calls("send")], ["dwa"])

    def test_channels(self):
        """Kanał prywatny z kluczem i usuwanie z pytaniem."""
        self.open()
        page = self.page
        page.get_by_role("tab", name="Węzły").click()
        self.section("Kanały i regiony")
        self.shot("kanaly")
        page.get_by_role("button", name="Prywatny (z kluczem)").click()
        page.get_by_label("Nazwa kanału, np. Rodzina").fill("Sąsiedzi")
        key = page.get_by_label("Klucz kanału, 32 znaki")
        self.assertEqual(key.get_attribute("type"), "password")
        name, add = page.get_by_label("Nazwa kanału, np. Rodzina"), page.get_by_role("button", name="Dodaj", exact=True)
        self.assertTrue(add.is_disabled())
        page.locator("text=9 z 31 bajtów").wait_for()  # „Sąsiedzi” ma jedną polską literę
        for wrong, text in (
            ("ab" * 9, "18 z 32"),
            ("abxg", "Znak nr 3 jest niedozwolony"),
            ("0" * 32, "z samych zer"),
            ("ab" * 17, "34 z 32"),
        ):
            key.fill(wrong)
            page.locator(f"text={text}").wait_for()
            self.assertTrue(add.is_disabled(), text)
        self.shot("kanal_klucz")
        key.fill("ab" * 16)
        for wrong, text in (
            ("#jawny", "dodaj jako publiczny"),
            ("ż" * 16, "za długa"),
            ("Rodzina", "już jest w węźle"),
        ):
            name.fill(wrong)
            page.locator(f"text={text}").wait_for()
            self.assertTrue(add.is_disabled(), text)
        name.fill("Sąsiedzi")
        # Zmiana stanu czatu nie kasuje niedokończonego formularza, nawet gdy kursor jest już gdzie indziej
        page.evaluate("document.activeElement.blur()")
        page.evaluate("window.meshRadioChat.setPrefs({ badge: 'all' })")
        page.wait_for_timeout(100)
        self.assertEqual(name.input_value(), "Sąsiedzi")
        add.click()
        page.get_by_role("button", name="Dodaj ✓").wait_for()
        self.assertEqual(self.calls("node")[-1], {"action": "add_channel", "name": "Sąsiedzi", "secret": "ab" * 16, "node": "aaaaaa"})
        self.assertEqual(key.input_value(), "")
        page.get_by_role("button", name="Usuń: Rodzina").click()
        page.locator("text=razem z kluczem").wait_for()
        self.shot("kanal_usun")
        self.assertEqual(len(self.calls("node")), 1)
        page.get_by_role("button", name="Anuluj").click()
        page.get_by_role("button", name="Usuń: #test").click()
        page.get_by_label("Usuń też historię rozmowy").check()
        page.get_by_role("button", name="Usuń kanał z węzła: #test").click()
        page.wait_for_timeout(150)
        self.assertEqual(
            self.calls("node")[-1], {"action": "remove_channel", "name": "#test", "node": "aaaaaa", "history": True}
        )
        self.assertEqual(page.get_by_role("button", name="Usuń: #test").count(), 0)

    def test_regions_of_each_node(self):
        """Każdy węzeł ma własne regiony. Stare, wspólne, przechodzą do niego przy pierwszej zmianie."""
        self.open("dwa")
        page = self.page
        page.get_by_role("tab", name="Węzły").click()
        self.section("Kanały i regiony")
        self.assertEqual(page.get_by_label("Region: #okolica").input_value(), "okolica")
        page.get_by_label("Region: Rodzina").fill("dom")
        page.get_by_label("Region: Rodzina").press("Tab")
        page.wait_for_timeout(100)
        mine = {"default": "", "channels": {"#okolica": "okolica", "Rodzina": "dom"}}
        self.assertEqual(self.calls("settings")[-1], {"settings": {"node_regions": {"aaaaaa": mine}}})
        # Kanał w obu węzłach: usuwanie z jednego nie kusi kasowaniem historii
        page.get_by_role("button", name="Usuń: Rodzina").click()
        page.locator("text=Kanał zniknie tylko z tego węzła").wait_for()
        self.assertFalse(page.get_by_label("Usuń też historię rozmowy").is_visible())
        page.locator(".drop").get_by_label("Także w pozostałych węzłach").check()
        self.assertTrue(page.get_by_label("Usuń też historię rozmowy").is_visible())
        self.shot("kanaly_dwa")
        page.get_by_role("button", name="Anuluj").click()
        page.get_by_label("nazwa kanału").first.fill("nowe-miejsce")
        page.locator(".st-box, .sec", has_text="Nowy kanał").get_by_label("Także w pozostałych węzłach").check()
        page.get_by_role("button", name="Dodaj", exact=True).click()
        page.get_by_role("button", name="Dodaj ✓").wait_for()
        self.assertEqual([call["node"] for call in self.calls("node")], ["aaaaaa", "bbbbbb"])
        # Drugi węzeł ma tylko swoje kanały i nietknięte regiony
        page.locator(".tile", has_text="DZIALKA").click()
        page.get_by_label("Region: Rodzina").wait_for()
        self.assertEqual(page.get_by_label("Region: Rodzina").input_value(), "")
        self.assertEqual(page.get_by_label("Region: #okolica").count(), 0)

    def tab_relays(self, *flags):
        self.open(*flags)
        self.page.get_by_role("tab", name="Przekaźniki").click()

    def test_relay(self):
        self.tab_relays()
        page = self.page
        for name in ("Stan i polecenia", "Słyszy bezpośrednio", "Przekazywanie"):
            self.section(name)
            page.locator(".in.on h3").get_by_role("button").first.click()
            page.locator("text=Gotowe ✓").wait_for()
        self.shot("przekaznik_przekazywanie")
        page.get_by_label("Wykrywanie pętli").select_option("minimal")
        page.locator("text=Potwierdzone ✓").wait_for()
        self.assertEqual(self.calls("relay")[-1]["name"], "loop.detect")
        slider = page.locator("label", has_text="Przekazuj wiadomości do hopów").locator("input[type=range]").first
        slider.evaluate("(node) => { node.value = 61; node.dispatchEvent(new Event('change')); }")
        page.locator("text=Przekaźnik zapisał inną wartość: 60 (miało być 61).").wait_for()
        self.section("Regiony")
        page.get_by_label("okolica").check()
        page.locator("text=Gotowe ✓").wait_for()
        self.assertEqual(self.calls("relay")[-1]["value"], "on")
        self.section("Stan i polecenia")
        page.get_by_role("button", name="Zaloguj ponownie").click()
        page.locator("text=hasło w integracji MeshCore jest złe").wait_for()
        self.shot("przekaznik")

    def test_relay_neighbours(self):
        """Szukanie: odliczanie, lista sama się odczytuje, nowi są zaznaczeni, a wpis można usunąć."""
        self.tab_relays()
        page = self.page
        self.section("Słyszy bezpośrednio")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator(".neigh tr").nth(1).wait_for()
        page.get_by_role("button", name="Szukaj sąsiadów").click()
        page.locator("text=Zbieram odpowiedzi, jeszcze").wait_for()
        page.locator("text=Nowych po ostatnim szukaniu: 1").wait_for()
        self.assertTrue(page.get_by_role("button", name="Szukaj sąsiadów").is_disabled())
        self.assertIn("nowy", page.locator(".neigh tr", has_text="Wieża Północ").text_content())
        self.shot("sasiedzi")
        row = page.locator(".neigh tr", has_text="Komin")
        row.get_by_role("button", name="usuń").click()
        row.get_by_role("button", name="na pewno?").click()
        row.wait_for(state="detached")
        self.assertEqual(self.calls("relay")[-1]["name"], "bb220000")

    def test_relay_device(self):
        """Powód startu po ludzku, pomiar baterii z miernika, czujniki i tryb aktualizacji po ostrzeżeniu."""
        self.tab_relays()
        page = self.page
        self.section("Zasilanie i płytka")
        self.assertEqual(page.get_by_label("Wynik z miernika (V)").count(), 0)
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator(".facts", has_text="włączenie prądu").wait_for()
        page.locator(".facts", has_text="za niskie napięcie").wait_for()
        page.locator(".facts", has_text="4,07 V").wait_for()
        page.get_by_role("button", name="Odczytaj czujniki").click()
        page.locator("td", has_text="81 %").wait_for()
        self.shot("plytka")
        page.get_by_label("Wynik z miernika (V)").fill("4,2")
        page.get_by_role("button", name="Popraw pomiar").click()
        page.locator("text=Mnożnik: 1,731").wait_for()
        self.assertEqual(self.calls("relay")[-1]["value"], 4.2)
        page.get_by_label("Wynik z miernika (V)").fill("42")
        page.get_by_role("button", name="Popraw pomiar").click()
        page.locator("text=ponad 30%").wait_for()
        page.get_by_role("button", name="Włącz tryb aktualizacji").click()
        self.assertNotIn("ota", [call["action"] for call in self.calls("relay")])
        page.get_by_role("button", name="Jestem obok, włącz").click()
        page.locator("text=Tryb aktualizacji włączony o").wait_for()
        self.shot("plytka_ota")

    def test_without_battery(self):
        """Bez baterii jest napięcie zasilania, bez procentów i bez ostrzeżeń. W radiu nic nie idzie."""
        self.tab_relays("nieznane")
        page = self.page
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator(".tile", has_text="Bateria: 4,12 V").wait_for()
        self.section("Zasilanie i płytka")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator(".facts", has_text="RAK 4631").wait_for()
        self.assertEqual(page.locator("text=Not available").count(), 0)
        self.assertEqual(page.get_by_label("Wynik z miernika (V)").count(), 1)
        before = len(self.calls("relay"))
        page.locator(".row", has_text="Przekaźnik ma baterię").locator("input").uncheck()
        page.locator(".tile", has_text="Napięcie zasilania: 4,12 V").wait_for()
        self.assertEqual(self.calls("settings")[-1]["settings"], {"mains": ["000000000000"]})
        self.assertEqual((len(self.calls("relay")), page.get_by_label("Wynik z miernika (V)").count()), (before, 0))
        self.shot("bez_baterii")
        self.section("Pomiary")
        page.locator(".measure", has_text="Napięcie zasilania").wait_for()
        self.assertEqual(page.locator(".measure", has_text="Naładowanie").count(), 0)
        page.get_by_role("tab", name="Węzły").click()
        page.locator(".row", has_text="Węzeł ma baterię").locator("input").uncheck()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"mains": ["000000000000", "aaaaaa"]})
        self.assertEqual(page.locator(".tile", has_text="Bateria").count(), 0)

    def test_relay_through(self):
        """Przekaźnik dodany w dwóch węzłach ma jeden kafelek i wybór węzła."""
        self.tab_relays("dwa&trzy")
        page = self.page
        page.locator(".tile", has_text="przez węzeł DZIALKA, nie działa").wait_for()
        self.assertEqual(page.locator(".tile", has_text="Przekaźnik 1").count(), 1)
        page.locator(".alarm", has_text="Węzeł DZIALKA nie działa.").wait_for()
        pick = page.get_by_label("Łącz się przez", exact=True)
        self.assertEqual([item.strip() for item in pick.locator("option").all_inner_texts()], ["WEZEL · wprost", "DZIALKA · przekaźników po drodze: 3", "AUTO · brak hasła"])
        self.assertTrue(pick.locator("option").nth(2).is_disabled())
        self.shot("przez_wezel")
        page.get_by_role("button", name="Łącz się przez WEZEL").click()
        page.locator(".tile", has_text="przez węzeł WEZEL").wait_for()
        self.assertEqual(self.calls("relay_through"), [{"key": "000000000000", "node": "aaaaaa"}])
        self.assertEqual((page.locator(".alarm").count(), self.calls("relay")), (0, []))
        self.section("Pomiary")
        page.locator("text=Historię zebrał węzeł WEZEL.").wait_for()

    def test_one_node_has_no_choice(self):
        self.tab_relays()
        self.page.locator("h3", has_text="Droga do przekaźnika").wait_for()
        self.assertEqual(self.page.get_by_label("Łącz się przez").count(), 0)

    def test_relay_access(self):
        self.tab_relays()
        page = self.page
        self.section("Kto ma dostęp")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator("td", has_text="Kolega").wait_for()
        self.assertEqual(page.get_by_role("button", name="odbierz").count(), 2)  # nie przy własnym węźle
        self.shot("dostep")
        row = page.locator("tr", has_text="Kolega")
        row.get_by_role("button", name="odbierz").click()
        row.get_by_role("button", name="na pewno?").click()
        row.wait_for(state="detached")
        self.section("Regiony")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.get_by_label("Region nadrzędny").wait_for()
        page.get_by_label("Region nadrzędny").select_option("pl")
        page.get_by_label("Nazwa regionu").fill("Konin")
        page.get_by_role("button", name="Dodaj", exact=True).click()
        page.locator(".lines", has_text="konin").wait_for()
        call = self.calls("relay")[-1]
        self.assertEqual((call["name"], call["value"], call["parent"]), ("konin", "add", "pl"))
        self.shot("regiony_nadrzedny")

    def test_node_nearby_and_sharing(self):
        self.tab_node()
        page = self.page
        self.section("Kto jest w pobliżu")
        page.get_by_role("button", name="Zapytaj okolicę").click()
        page.locator("tr", has_text="słyszy nas").wait_for()
        page.locator("[role=status]", has_text="Odpowiedziało: 2").wait_for()
        self.shot("w_poblizu")
        self.section("Kontakty")
        page.get_by_label("Dodawaj usłyszane kontakty same").select_option("own")
        page.get_by_label("pokoje").uncheck()
        page.get_by_label("pokoje").and_(page.locator(":not(:checked)")).wait_for()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("node_set")[-1]["value"], "people+relays+sensors")
        self.shot("rodzaje")
        page.get_by_role("button", name="Szczegóły: Kolega").click()
        page.locator(".about").get_by_role("button", name="Pokaż sąsiadom").click()
        page.locator(".about").get_by_role("button", name="Pokaż sąsiadom ✓").wait_for()
        page.locator(".about").get_by_role("button", name="Kopiuj link").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("contact_link")[-1]["key"], "abcdefabcdef")
        self.shot("udostepnianie")
        self.section("Zaawansowane")
        page.get_by_label("Domyślny region węzła").fill("pl")
        page.locator(".set", has_text="Domyślny region węzła").get_by_role("button", name="Zapisz").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("node_set")[-1]["value"], "pl")

    def test_list_fills_phone(self):
        """Od 0.23.0 lista rozmów na telefonie miała najwyżej 300 px."""
        self.open(width=390, height=800)
        self.assertEqual(self.page.locator("aside").first.evaluate("e => e.getBoundingClientRect().width"), 390)

    def test_silent_relay(self):
        """Milczący przekaźnik: stare liczby są przygaszone, a drogę można skasować."""
        self.tab_relays("milczy&daleko")
        page = self.page
        page.locator(".alarm", has_text="Nie odpowiada od").wait_for()
        self.assertEqual(page.get_by_role("tab", name="Przekaźniki").locator(".todo").get_attribute("title"), "Przekaźnik nie odpowiada, Kopia do zrobienia")
        self.assertIn("nie odpowiada", page.locator(".tile[aria-pressed=true]").text_content())
        page.locator(".alarm", has_text="Skasuj zapisaną drogę").wait_for()
        self.assertEqual(page.locator(".secs>button", has_text="nie odpowiada od").locator("i.bad").count(), 1)
        page.locator(".way", has_text="Komin → Las").wait_for()
        self.shot("przekaznik_milczy")
        page.get_by_role("button", name="Skasuj drogę").click()
        page.locator("text=nieznana, następne pytanie pójdzie wszystkimi drogami").wait_for()
        self.assertEqual(self.calls("relay")[-1]["action"], "forget_way")

    def test_deaf_relay(self):
        """Słychać go, ale nie odpowiada: to nie awaria, a droga z ogłoszenia jest pod ręką."""
        self.tab_relays("gluchy")
        page = self.page
        page.locator(".soft", has_text="Działa, ale nie odpowiada na pytania").wait_for()
        self.assertEqual(page.locator(".alarm").count(), 0)
        page.locator(".secs>button", has_text="bez odpowiedzi").locator("i.warn").wait_for()
        page.locator(".way", has_text="Tędy przyszło ostatnie ogłoszenie").get_by_role(
            "button", name="Użyj tej drogi"
        ).click()
        page.locator("text=Gotowe ✓").wait_for()
        self.assertEqual(self.calls("relay")[-1]["action"], "use_way")
        self.assertEqual(page.get_by_role("button", name="Użyj tej drogi").count(), 0)
        self.shot("przekaznik_gluchy")

    def test_advanced(self):
        """Zaawansowane ustawienia przekaźnika i podwójne ostrzeżenie przy parametrach radia."""
        self.tab_relays()
        page = self.page
        self.section("Zaawansowane")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator("text=Gotowe ✓").wait_for()
        page.locator(".error", has_text="To więcej, niż wolno").wait_for()
        for raw in ("(dutycycle)", "(cad)", "(flood.max.advert)", "(owner.info)", "(region home)", "(radio)"):
            self.assertEqual(page.locator(".in.on .raw", has_text=raw).first.is_visible(), True, raw)
        self.shot("przekaznik_zaawansowane")
        page.get_by_label("Limit czasu nadawania").select_option("10")
        page.locator("text=Potwierdzone ✓").wait_for()
        self.assertEqual(
            {k: self.calls("relay")[-1][k] for k in ("name", "value")}, {"name": "dutycycle", "value": "10"}
        )
        self.assertEqual(page.locator(".error", has_text="To więcej, niż wolno").count(), 0)
        # Na próbę: jedno ostrzeżenie. Bez zmiany nic nie idzie w radio
        page.get_by_role("button", name="Wypróbuj na 10 minut").click()
        page.locator("text=Nic się nie zmienia.").wait_for()
        page.get_by_label("Częstotliwość").fill("869,525")
        page.get_by_role("button", name="Zapisz na stałe…").click()
        page.locator(".warned", has_text="Możesz stracić łączność").wait_for()
        page.get_by_role("button", name="Dalej").click()
        last = page.locator(".warned.last")
        go = last.get_by_role("button", name="Zmień i uruchom ponownie")
        self.assertTrue(go.is_disabled())
        last.locator("input[type=checkbox]").check()
        last.get_by_label("Wpisz nazwę, żeby potwierdzić").last.fill("Przekaźnik")
        self.assertTrue(go.is_disabled())
        last.get_by_label("Wpisz nazwę, żeby potwierdzić").last.fill("Przekaźnik 1")
        self.shot("przekaznik_radio_na_stale")
        last.get_by_role("button", name="Anuluj").click()
        self.assertEqual(page.locator(".warned").count(), 0)
        page.get_by_role("button", name="Wypróbuj na 10 minut").click()
        page.locator(".warned").get_by_role("button", name="Wypróbuj na 10 minut").click()
        page.locator(".soft", has_text="Próba trwa do").wait_for()
        call = self.calls("relay")[-1]
        self.assertEqual((call["action"], call["value"]), ("radio_try", "869.525,62.5,8,8"))

    def test_node_advanced(self):
        self.tab_node()
        page = self.page
        self.section("Zaawansowane")
        page.get_by_label("Skrót trasy").select_option("1")
        page.locator(".in.on .done", has_text="Zapisano").wait_for()
        self.assertEqual(self.calls("node_set")[-1]["value"], 1)
        page.get_by_label("Położenie", exact=True).select_option("2")
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("node_set")[-1]["name"], "telemetry_loc")
        self.shot("wezel_zaawansowane")
        page.get_by_label("Częstotliwość").fill("868.1")
        page.get_by_role("button", name="Wypróbuj na 10 minut").click()
        page.locator(".warned").get_by_role("button", name="Wypróbuj na 10 minut").click()
        page.get_by_role("button", name="Wróć teraz").click()
        page.get_by_role("button", name="Wypróbuj na 10 minut").wait_for()
        self.assertEqual([call["action"] for call in self.calls("node_radio")], ["try", "back"])

    def test_measures(self):
        """Płytki z pomiarami i wykres, w którym restart nie udaje skoku licznika."""
        self.tab_node()
        page = self.page
        self.section("Pomiary")
        page.locator(".measure", has_text="Odebrane").locator("text=8/min").wait_for()
        page.locator(".measure", has_text="Uszkodzone").locator("text=5,9 %").wait_for()
        page.locator(".measure", has_text="Działa od").locator("text=6 godz.").wait_for()
        page.locator(".measure", has_text="Odebrane").click()
        page.locator(".big").locator("text=Ponowne uruchomienie").wait_for()
        self.assertIn("najwyżej 8/min", page.locator(".sums").inner_text().replace("\n", " "))
        page.locator(".big .plot .restart").first.wait_for(state="attached")  # wykres rysuje się chwilę po napisie
        page.locator(".big .plot svg").scroll_into_view_if_needed()
        box = page.locator(".big .plot svg").bounding_box()
        page.mouse.move(box["x"] + box["width"] * 0.9, box["y"] + 40)
        page.locator(".big .read", has_text="Odebrane 480 /godz.").wait_for()
        self.shot("wezel_pomiary")
        page.locator(".big").get_by_role("button", name="30 dni").click()
        page.wait_for_function("() => window.hass.calls.some(c => c[0] === 'statistics_during_period')")
        page.locator(".measure", has_text="Szum tła").click()
        page.locator(".big", has_text="Im niżej, tym ciszej").wait_for()
        # Przekaźnik ma też czujniki
        page.get_by_role("tab", name="Przekaźniki").click()
        self.section("Pomiary")
        page.locator(".st-box", has_text="Otoczenie").locator("text=Wilgotność").wait_for()

    def test_sets(self):
        """Zestawy ustawień: porównanie, wybór, przerwa i dokończenie."""
        self.tab_relays("przerwa")
        page = self.page
        self.section("Zestawy ustawień")
        log = page.locator(".log-list>div").first.text_content()
        for part in ("Robert", "22 dBm → 20 dBm", "Hasło: zmieniono, bez podglądu"):
            self.assertIn(part, log)
        self.shot("dziennik_przekaznik")
        row = page.locator(".sets>div", has_text="Maszt")
        row.locator("text=różni się: 4").wait_for()
        row.get_by_role("button", name="Przywróć").click()
        page.locator("text=Przekaźnik przestanie podawać dalej").wait_for()
        page.get_by_role("button", name="Przywróć (4)").wait_for()
        self.shot("przekaznik_zestawy")
        page.get_by_label("Przekazywanie").last.uncheck()
        page.get_by_role("button", name="Przywróć (3)").click()
        page.locator(".soft", has_text="Przerwane przywracanie „Maszt”: 2 z 3").wait_for()
        self.assertEqual(self.calls("sets")[-2]["items"], ["loop.detect", "region:okolica", "tx"])
        page.get_by_role("button", name="Dokończ").click()
        page.locator(".soft", has_text="Przerwane").wait_for(state="detached")
        page.get_by_label("Nazwa zestawu").first.fill("Dom")
        page.locator(".save").get_by_role("button", name="Zapisz").last.click()
        row = page.locator(".sets>div", has_text="Dom")
        row.locator("text=takie jak teraz").wait_for()
        row.get_by_role("button", name="Więcej").click()
        page.get_by_role("button", name="Usuń", exact=True).click()
        page.get_by_role("button", name="na pewno?").click()
        row.wait_for(state="detached")
        # Ten sam dział przy węźle
        page.get_by_role("tab", name="Węzły").click()
        self.section("Zestawy ustawień")
        page.locator("text=Nie masz jeszcze żadnego zestawu.").wait_for()

    def test_relay_news(self):
        """Wybór powiadomień pokazuje się po włączeniu pilnowania."""
        self.tab_relays()
        page = self.page
        self.section("Pilnowanie")
        self.assertEqual(page.locator("text=Powiadom telefon, gdy").count(), 0)
        page.locator(".row", has_text="Pilnuj przekaźnika").locator("input").check()
        page.locator("h3", has_text="Powiadom telefon, gdy").wait_for()
        self.shot("przekaznik_powiadomienia")
        page.locator(".row", has_text="Przekazywanie jest wyłączone").locator("input").check()
        page.wait_for_timeout(150)
        self.assertTrue(self.calls("settings")[-1]["settings"]["relay_news"]["000000000000"]["repeat"])
        page.get_by_label("Bateria spadła poniżej", exact=True).fill("3.7")
        page.locator("text=Bateria spadła poniżej 3,7 V").wait_for()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("settings")[-1]["settings"]["relay_news"]["000000000000"]["battery"], 3.7)

    def test_firmware(self):
        """Kropka przy zakładce, ramka z wersjami i pominięcie wersji."""
        self.open("firmware")
        page = self.page
        page.evaluate(
            "document.querySelector('mesh-radio-chat-panel')._client.state.backup = {}; document.querySelector('mesh-radio-chat-panel')._header()"
        )
        self.assertEqual(page.locator("nav .todo.soft").count(), 2)
        page.get_by_role("tab", name="Węzły").click()
        page.locator(".soft", has_text="Jest nowe firmware 1.20.0").wait_for()
        self.shot("firmware")
        page.get_by_role("button", name="Pomiń tę wersję").click()
        page.locator(".soft").wait_for(state="detached")
        self.assertEqual(self.calls("node")[-1]["action"], "skip_firmware")
        page.locator(".tile.new", has_text="Dodaj węzeł").click()
        page.get_by_role("button", name="Otwórz MeshCore").wait_for()
        # Jedna kropka na kafelku, a obok powód
        tile = page.locator(".tile[aria-pressed=true]")
        self.assertEqual((page.locator(".tile .todo").count(), tile.locator(".dot").count(), tile.locator(".dot.on").count()), (0, 1, 0))
        self.assertIn("Węzeł połączony · zrób kopię węzła", tile.text_content())
        for name in ("Meshtastic", "MeshCom"):
            page.get_by_role("button", name=f"Otwórz {name}").wait_for()
        page.keyboard.press("Escape")
        page.get_by_role("tab", name="Przekaźniki").click()
        page.get_by_role("button", name="Pomiń tę wersję").click()
        page.locator(".soft").wait_for(state="detached")

    def test_newcomer(self):
        """Świeżo usłyszana osoba nad kontaktami."""
        self.open()
        page = self.page
        page.evaluate("window.newcomer = true")
        page.get_by_role("tab", name="Węzły").click()
        self.section("Kontakty")
        page.locator(".pop", has_text="Nowy: SQ0XYZ").wait_for()
        self.shot("nowa_osoba")
        page.get_by_role("button", name="Schowaj: SQ0XYZ").click()
        self.assertEqual(page.locator(".pop").count(), 0)

    def test_relay_missing_answer(self):
        """Zgubiona odpowiedź: widać, czego brakuje, a „Dokończ” pyta tylko o to."""
        self.tab_relays("gubi")
        page = self.page
        self.section("Przekazywanie")
        page.locator(".in.on h3").get_by_role("button").first.click()
        page.locator("text=Odczytano 6 z 7.").wait_for()
        self.assertIn("Wykrywanie pętli", page.locator(".missing").inner_text())
        self.assertNotIn("value", self.calls("relay")[-1])
        self.shot("przekaznik-brakuje")
        page.get_by_role("button", name="Dokończ").click()
        page.locator(".missing").wait_for(state="detached")
        call = self.calls("relay")[-1]
        self.assertEqual((call["action"], call["name"], call["value"]), ("read", "forward", 1))

    def test_relay_guard(self):
        """Pilnowanie własnego przekaźnika."""
        self.tab_relays()
        page = self.page
        self.section("Pilnowanie")
        page.get_by_label("Pilnuj przekaźnika").check()
        page.locator("text=Sprawdzaj co: 3").wait_for()
        self.assertEqual(self.calls("settings")[-1]["settings"], {"guard": {"000000000000": 3}})
        slider = page.locator("label", has_text="Sprawdzaj co").locator("input[type=range]").first
        slider.evaluate("(node) => { node.value = 6; node.dispatchEvent(new Event('change')); }")
        page.locator("text=Sprawdzaj co: 6").wait_for()
        self.shot("przekaznik-pilnowanie")
        page.get_by_label("Pilnuj przekaźnika").uncheck()
        page.locator("label", has_text="Sprawdzaj co").wait_for(state="detached")
        self.assertEqual(self.calls("settings")[-1]["settings"], {"guard": {}})

    def test_many_relays(self):
        self.tab_relays("dwa")
        page = self.page
        tiles = page.locator(".tile")
        self.assertEqual(tiles.locator("b").all_text_contents(), ["Maszt", "Przekaźnik 1", "Szopa"])
        self.assertEqual(tiles.last.inner_text(), "+\nDodaj przekaźnik")
        tiles.nth(2).click()
        self.section("Zegar")
        page.get_by_role("button", name="Ustaw zegar", exact=True).click()
        page.wait_for_timeout(200)
        call = self.calls("relay")[-1]
        self.assertEqual((call["key"], call["node"], call["action"]), ("eeeeeeeeeeee", "bbbbbb", "clock"))

    def test_relay_clock(self):
        """Zegar: pilnowanie, ustawienie i własny serwer czasu."""
        self.tab_relays()
        page = self.page
        self.section("Zegar")
        card = page.locator("section.card", has=page.locator("h2:text-is('Zegar')"))
        card.locator("text=Spóźnia się o 3 min").wait_for()
        card.get_by_label("Pilnuj zegara").check()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"clock_relays": ["000000000000"]})
        self.shot("zegar")
        card.get_by_role("button", name="Ustaw zegar").click()
        card.locator("text=W porządku, sprawdzono").wait_for()
        self.assertNotIn("value", self.calls("relay")[-1])
        card.locator("summary").click()
        card.locator("text=0,3 s (tempus1.gum.gov.pl").wait_for()
        field = card.locator("input.field")
        field.fill("192.168.1.1")
        field.blur()
        page.wait_for_timeout(150)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"time_server": "192.168.1.1"})

    def test_relay_clock_ahead(self):
        """Spieszy: tylko naprawa, i to po potwierdzeniu."""
        self.tab_relays("spieszy")
        page = self.page
        self.section("Zegar")
        page.locator("p >> text=Spieszy o 2 dni").wait_for()
        self.assertEqual(page.get_by_role("button", name="Ustaw zegar").count(), 0)
        page.get_by_role("button", name="Napraw zegar").click()
        page.locator("text=Przez około minutę przekaźnik nie działa").wait_for()
        self.assertEqual(self.calls("relay"), [])
        self.shot("zegar-naprawa")
        page.get_by_role("button", name="Uruchomić ponownie i naprawić?").click()
        page.locator("text=Zegar naprawiony ✓").wait_for()
        self.assertEqual(self.calls("relay")[-1]["action"], "clock_repair")

    def test_relay_clock_unsure(self):
        """Bez serwera czasu ustawienie wymaga zgody."""
        self.tab_relays("bezczasu")
        page = self.page
        self.section("Zegar")
        page.locator("text=Serwer czasu nie odpowiada").wait_for()
        page.get_by_role("button", name="Ustaw zegar").click()
        self.assertEqual(self.calls("relay"), [])
        page.get_by_role("button", name="Ustawić mimo to?").click()
        page.locator("text=Gotowe ✓").wait_for()
        self.assertEqual((self.calls("relay")[-1]["action"], self.calls("relay")[-1]["value"]), ("clock", 1))

    def test_phone_link(self):
        """Przy cudzym koncie sam opis, przy własnym przejście prosto do przełączników."""
        self.open()
        page = self.page
        page.get_by_role("tab", name="Ustawienia").click()
        self.section("Konta")
        page.get_by_role("button", name="Ala", exact=True).click()
        page.get_by_label("Telefon do powiadomień").select_option(label="Galaxy A56 (Ala)")
        page.locator("text=przyjdą wiadomości dla konta Ala").wait_for()
        self.assertEqual(page.get_by_role("button", name="Ustaw, o czym powiadamiać").count(), 0)
        page.get_by_role("button", name="Robert", exact=True).click()
        page.get_by_label("Telefon do powiadomień").select_option(label="Galaxy A56 (Ala)")
        page.locator("text=dla Twojego konta").scroll_into_view_if_needed()
        self.shot("telefon_konta")
        page.get_by_role("button", name="Ustaw, o czym powiadamiać").click()
        page.locator(".prefs .secs>button[aria-expanded=true]", has_text="Powiadomienia i dźwięk").wait_for()

    def test_phone_link_narrow(self):
        """Na telefonie „Mój czat” potrzebuje otwartej rozmowy, więc przejście ją otwiera."""
        self.open("", 390, 844)
        page = self.page
        page.evaluate(
            "document.querySelector('mesh-radio-chat-panel')._root"
            ".dispatchEvent(new CustomEvent('mesh-radio-chat-notify'))"
        )
        page.locator(".prefs .secs>button[aria-expanded=true]", has_text="Powiadomienia i dźwięk").wait_for()

    def test_map(self):
        self.tab_node()
        page = self.page
        page.evaluate("""customElements.define('ha-selector', class extends HTMLElement {
            connectedCallback() { this.style.cssText = 'display:block;height:200px;background:#456'; window.mapa = this; } })""")
        self.section("Pozycja")
        page.wait_for_function("window.mapa")
        page.locator("text=To jest zapisana pozycja").wait_for()
        self.assertEqual(page.evaluate("mapa.value"), {"latitude": 50.06, "longitude": 19.94})
        page.evaluate(
            "mapa.dispatchEvent(new CustomEvent('value-changed',"
            " { detail: { value: { latitude: 52.123456, longitude: 17.5 } } }))"
        )
        page.locator("text=Niezapisana zmiana").wait_for()
        self.shot("pozycja")
        page.get_by_role("button", name="Zapisz pozycję").click()
        page.wait_for_timeout(100)
        self.assertEqual(self.calls("node_set")[-1]["value"], {"lat": 52.12346, "lon": 17.5})

    def test_old_page_after_update(self):
        self.open()
        self.page.evaluate("window.meshRadioChat.receive({ ...window.meshRadioChat.state, version: '9.9.9' })")
        # O nowej wersji mówi tylko wspólny pasek (odswiez.js), a czat działa pod nim dalej
        self.page.wait_for_timeout(200)
        self.assertEqual(self.page.locator("text=Czat został zaktualizowany").count(), 0)
        self.assertGreater(self.page.locator(".items button:visible").count(), 0)

    def test_no_relay(self):
        self.tab_relays("bezprzekaznika")
        self.page.locator("text=Nie masz jeszcze przekaźnika").wait_for()

    def test_power(self):
        self.open("", 1280, 1100)
        found = self.page.evaluate("""async () => {
          const m = await import("/custom_components/mesh_radio_chat/frontend/moc.js?v=t");
          const v4 = { device: "heltec4", gain: 5 }, plain = { device: "plain", gain: 2.15, cable: "lmr400", metres: 10 };
          const cz = [869.618, 62.5], out = (device, tx) => m.power({ device, gain: 0 }, tx).out;
          return {
            v4: m.power(v4, 16).erp, plain: m.power(plain, 22).erp, between: out("heltec4", 17), ends: [out("heltec4", 1), out("heltec4", 22), out("tracker2", 9), out("tracker2", 22), out("station2", 19), out("w12", 5), out("w12", 13)],
            dbd: m.power({ device: "plain", gain: 3, unit: "dbd" }, 10).erp, boost: m.power({ device: "other", gain: 2.15, boost: 6 }, 10).erp,
            all: m.power({ device: "plain", gain: 2.15, amp: 15, amp_max: 30, filter: 1.5, plugs: 5, cable: "own", loss: 2 }, 20),
            weak: m.power({ device: "heltec4", gain: 2.15, amp: 10, amp_max: 20 }, 22).erp,
            missing: [m.power({ device: "plain", gain: "" }, 10), m.power({ device: "", gain: 2 }, 10), m.power({ device: "other", gain: 2, boost: "" }, 10)],
            bands: [cz, [869.525, 250], [868.1, 125], [869.64, 62.5], [915, 250]].map((r) => m.bandFor(r)?.mw ?? null), us: m.bandFor(cz, "US"),
            top: [m.highest(v4, m.bandFor(cz), 22), m.highest(plain, m.bandFor(cz), 22), m.highest({ ...v4, gain: 20 }, { mw: 10 }, 22)],
            guess: ["Heltec V4.3 OLED", "Heltec Tracker V2", "Heltec Tracker", "RAK 4631", "Station G2", "Station G3 ESP32", undefined].map(m.guessDevice),
          };
        }""")
        self.assertAlmostEqual(found["v4"], 26.6 + 5 - 2.15)
        self.assertAlmostEqual(found["plain"], 22 - 1.3)
        self.assertAlmostEqual(found["between"], 27.25)
        self.assertEqual(found["ends"], [12.2, 29, 22, 28, 36.5, 22, 28])
        self.assertAlmostEqual(found["dbd"], 13)
        self.assertAlmostEqual(found["boost"], 16)
        # Wzmacniacz daje najwyżej 30 dBm, dalej filtr 1,5, kabel 2 i pięć złączy po 0,2
        self.assertAlmostEqual(found["all"]["erp"], 30 - 1.5 - 2 - 1)
        self.assertEqual(
            [step[0] for step in found["all"]["steps"]],
            ["stepAmp", "stepFilter", "erpCableShort", "stepPlugs", "erpAntenna", "stepErp"],
        )
        self.assertAlmostEqual(found["weak"], 29)
        self.assertEqual(found["missing"], [None, None, None])
        self.assertEqual((found["bands"], found["us"]), ([500, 500, 25, None, None], None))
        self.assertEqual(found["top"], [13, 22, None])
        self.assertEqual(found["guess"], ["heltec4", "tracker2", "plain", "plain", "station2", "", ""])

        self.page.get_by_role("tab", name="Węzły").click()
        self.section("Moc i antena")
        self.page.locator("text=Wpisz zysk anteny, a policzę").wait_for()
        self.page.get_by_label("Zysk anteny").fill("5")
        self.page.locator("b.over", has_text="Limit przekroczony o 2,5 dB. Ustaw moc najwyżej na 13 dBm.").wait_for()
        self.page.get_by_label("Kabel do anteny").select_option("rg58")
        self.page.get_by_label("Długość kabla").fill("6")
        self.page.locator("text=Mieści się w limicie, zapas 0,5 dB.").wait_for()
        self.assertFalse(self.page.get_by_label("Filtr").is_visible())
        self.page.locator("summary", has_text="Więcej: wzmacniacz, filtr, złącza").click()
        self.page.get_by_label("Złącza").fill("2")
        self.page.locator(
            "text=26,6 dBm − 3 kabel − 0,4 złącza + 5 antena − 2,15 przeliczenie na ERP = 26,1 dBm ERP"
        ).wait_for()
        self.shot("moc-edycja")
        self.page.get_by_label("Złącza").blur()
        self.page.wait_for_timeout(100)
        saved = self.calls("settings")[-1]["settings"]["antennas"]["aaaaaa"]
        self.assertEqual(
            (saved["device"], saved["cable"], saved["gain"], saved["plugs"]), ("heltec4", "rg58", "5", "2")
        )
        self.page.locator(".in.on input[type=range]").first.evaluate(
            "x => { x.value = 22; x.dispatchEvent(new Event('input')); }"
        )
        self.page.locator("b.over", has_text="Limit przekroczony").wait_for()
        self.shot("moc")

    def test_power_of_relay(self):
        self.open()
        self.page.get_by_role("tab", name="Przekaźniki").click()
        self.section("Nazwa, moc i pozycja")
        self.page.locator("h3:visible", has_text="Nazwa, moc i pozycja").get_by_role("button", name="Odczytaj").click()
        self.page.locator("text=Wybierz urządzenie i wpisz zysk anteny").wait_for()
        self.page.get_by_label("Urządzenie").select_option("station2")
        self.page.get_by_label("Zysk anteny").fill("8")
        self.page.locator("b.over", has_text="Limit przekroczony").wait_for()
        self.page.locator("text=wynik jest przybliżony").wait_for()

    def test_bot(self):
        self.open()
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_role("button", name="Gotowa: odpowiedź na test").click()
        self.page.locator("text=Wybierz, gdzie reguła ma słuchać.").wait_for()
        public, warning = self.page.locator(".chip", has_text="Public"), self.page.locator(".warn.red")
        self.assertFalse(warning.is_visible())
        public.click()
        warning.locator("text=Public czyta cała sieć").wait_for()
        self.shot("bot_public")
        warning.locator("input").check()
        # Odznaczenie kanału cofa też zgodę
        public.click()
        public.click()
        self.assertFalse(warning.locator("input").is_checked())
        public.click()
        self.page.locator(".chip", has_text="Rodzina").click()
        self.assertFalse(self.page.locator("text=Taką odpowiedź może dostać każdy").is_visible())
        self.page.locator(".chip", has_text="#test").click()
        self.assertTrue(self.page.locator("text=Taką odpowiedź może dostać każdy").is_visible())
        self.page.locator(".out", has_text="@[Wędrowiec] ACK 12:01, 3 hopy przez Komin").wait_for()
        self.page.locator("textarea").focus()
        self.page.keyboard.press("End")
        self.page.locator(".chip", has_text="+ kanał").click()
        self.assertTrue(self.page.locator("textarea").input_value().endswith("{snr}{kanal}"))
        self.assertFalse(self.page.locator("text=Jak liczyć odległość").is_visible())
        before = self.page.locator("textarea").input_value()
        self.page.locator(".chip", has_text="+ odległość").click()
        self.page.locator("label", has_text="Jak liczyć odległość").locator("select").select_option("route")
        self.shot("bot_odleglosc")
        self.page.locator("textarea").fill(before)
        self.assertFalse(self.page.locator("text=Jak liczyć odległość").is_visible())
        self.page.locator(".chip", has_text="+ stan z Home").click()
        self.page.get_by_placeholder("sensor.temperatura").fill("sensor.ogrod")
        self.page.get_by_label("Miejsca po przecinku").select_option("1")
        self.page.get_by_role("button", name="Wstaw stan").click()
        self.assertTrue(self.page.locator("textarea").input_value().endswith("{encja:sensor.ogrod:1}"))
        # Niezapisana reguła nie ginie po jednym kliknięciu
        self.page.get_by_role("button", name="Pusta reguła").click()
        self.page.locator("text=Porzucić zmiany?").wait_for()
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        rule = self.calls("bot_set")[-1]["settings"]["rules"][0]
        self.assertEqual((rule["chats"], rule["words"]), (["mc:c:Rodzina", "mc:c:#test"], ["test", "ping"]))
        self.page.get_by_label("Bot odpowiada").check()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("bot_set")[-1], {"settings": {"on": True}})
        self.page.locator(".recent", has_text="ta sama osoba zbyt szybko").wait_for()
        # Zapisana reguła jest zwinięta, na wierzchu zostaje skrót
        self.page.get_by_role("button", name="+ Dodaj regułę").click()
        self.page.get_by_role("button", name="Pusta reguła").click()
        self.page.locator(".secs>button", has_text="Test łączności").click()
        self.assertFalse(self.page.locator("textarea").is_visible())
        self.page.locator("text=test, ping → Rodzina, #test").nth(1).wait_for()
        self.page.locator("text=Odpowiadaj do: 10 hopów").first.wait_for()
        self.shot("bot")
        self.page.locator("summary", has_text="Limity tej reguły").click()
        hops = self.page.locator("input[type=range]").first
        for value, label in (("20", "Odpowiadaj do: 20 hopów"), ("21", "Hopy: bez limitu")):
            hops.fill(value)
            self.page.locator(".split span", has_text=label).wait_for()
        hops.fill("10")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        self.page.get_by_role("button", name="Usuń regułę").click()
        self.page.get_by_role("button", name="Na pewno usunąć regułę?").click()
        self.page.locator("text=Nie ma jeszcze żadnej reguły").wait_for()

    def test_copies(self):
        self.open("", 1280, 1100)
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Integracja")
        self.page.locator("text=wersja 0.5.0").wait_for()
        self.page.locator("text=poprzednia wersja").wait_for()
        self.shot("kopia")
        self.page.get_by_role("button", name="Przywróć", exact=True).first.click()
        self.assertEqual(self.calls("restore"), [])
        self.page.get_by_role("button", name="Na pewno przywrócić?").click()
        self.page.locator("text=wersja 0.6.0").wait_for()

    def test_bot_log(self):
        self.open()
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_role("button", name="Gotowa: odpowiedź na test").click()
        self.page.locator(".chip", has_text="#test").click()
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.get_by_role("button", name="Cały dziennik tej reguły").click()
        self.assertEqual(self.page.locator(".filters select").first.input_value(), "r1")
        rows = self.page.locator(".log details")
        rows.nth(19).wait_for()
        self.assertEqual(rows.count(), 20)
        self.page.locator(".log h3", has_text="Dziś").or_(
            self.page.locator(".log h3", has_text="Wczoraj")
        ).first.wait_for()
        rows.nth(1).locator("summary").click()
        self.page.locator(".log .out", has_text="ACK 12:01").wait_for()
        self.shot("bot-dziennik")
        self.page.get_by_role("button", name="Pokaż starsze").click()
        rows.nth(31).wait_for()
        self.assertFalse(self.page.get_by_role("button", name="Pokaż starsze").is_visible())
        self.page.get_by_label("Wynik").select_option("done")
        self.page.wait_for_timeout(100)
        self.assertEqual(rows.count(), 1)
        self.page.get_by_label("Wynik").select_option("error")
        self.page.locator("text=Nic nie pasuje do filtrów.").wait_for()
        self.page.get_by_role("button", name="Ustawienia bota").click()
        self.section("Dziennik")
        self.page.get_by_label("Ile wpisów trzymać").select_option("500")
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("bot_set")[-1], {"settings": {"keep": 500}})
        self.shot("bot-ustawienia")
        self.page.get_by_role("button", name="Wyczyść dziennik").click()
        self.assertEqual(self.calls("bot_clear"), [])
        self.page.get_by_role("button", name="Na pewno wyczyścić dziennik?").click()
        self.page.get_by_role("button", name="Dziennik", exact=True).click()
        self.page.get_by_label("Wynik").select_option("")
        self.page.locator(".log", has_text="Nic nie pasuje").or_(
            self.page.locator(".log", has_text="Bot jeszcze nic")
        ).first.wait_for()

    def test_bot_control(self):
        self.open("", 1280, 1700)
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_label("Bot odpowiada").check()
        # Pierwsze pytanie: tryb. Dopóki bot tylko odpowiada, sterowania nie ma w regułach
        self.assertEqual(self.page.locator(".mode").count(), 3)
        self.assertEqual(self.page.get_by_role("button", name="Przykład: włącz światło").count(), 0)
        self.shot("bot-tryby")
        self.page.locator(".mode", has_text="Steruje ostrożnie").click()
        self.assertEqual(self.page.locator(".mode").count(), 0)
        self.page.get_by_role("button", name="Ustawienia bota").click()
        self.page.locator("text=Tryb: Steruje ostrożnie").wait_for()
        self.page.locator("summary", has_text="Zasady i bezpieczeństwo").click()
        self.assertTrue(self.page.get_by_text("Zaszyfrowaną wiadomość można nagrać").is_visible())
        self.page.get_by_role("button", name="Reguły", exact=True).click()
        self.page.get_by_role("button", name="Przykład: włącz światło").click()
        # Kanałów publicznych nie da się nawet zaznaczyć
        self.assertEqual(self.page.locator(".chip", has_text="#okolica").count(), 0)
        self.page.locator(".chip", has_text="Rodzina").click()
        self.assertFalse(self.page.get_by_text("Od kogo prywatnie").is_visible())
        self.page.locator(".chip", has_text="Wiadomości prywatne").click()
        who = self.page.locator(".stack", has_text="Od kogo prywatnie").locator(".chip")
        names = who.all_text_contents()
        self.assertEqual(sorted(names), ["Kolega", "Rowerzysta"])
        self.page.get_by_text("To osoby zapisane w węźle. Polecenia działają tylko od zaznaczonych.").wait_for()
        self.page.locator(".chip", has_text="Kolega").click()
        # Rodzaje tylko te, które są w domu. Bez zamków, bo tryb jest ostrożny
        kind = self.page.get_by_label("Rodzaj")
        names = ["wszystko", "Światła", "Przełączniki", "Sceny i skrypty", "Automatyzacje", "Syreny"]
        self.assertEqual(kind.locator("option").all_text_contents(), names)
        self.page.get_by_label("Czym sterować").fill("light.salon")
        kind.select_option("automation")
        self.page.locator("input[placeholder='automation.salon']").wait_for()
        self.assertEqual(self.page.get_by_label("Czym sterować").input_value(), "")
        self.page.get_by_label("Czym sterować").fill("automation.noc")
        self.page.locator("text=bez sprawdzania warunków automatyzacji").wait_for()
        self.shot("bot-rodzaj")
        kind.select_option("all")
        self.page.locator("input[placeholder='light.salon']").wait_for()
        self.page.get_by_label("Czym sterować").fill("recorder.x")
        self.assertEqual(self.page.get_by_label("Czynność").count(), 0)
        self.page.get_by_label("Czym sterować").fill("light.salon")
        self.assertEqual(self.page.get_by_label("Czynność").locator("option").all_text_contents(), ["włącz", "wyłącz"])
        self.page.locator(".out", has_text="Światło: włączone").wait_for()
        self.page.get_by_label("Kod (4–8 cyfr").fill("1234")
        self.page.get_by_label("Sprawdź skutek").check()
        self.assertEqual(self.page.get_by_label("Oczekiwany stan").count(), 0)
        self.page.get_by_label("Co sprawdzić").fill("binary_sensor.brama")
        self.page.locator("text=teraz: off").wait_for()
        self.page.locator(".out", has_text="Światło: potwierdzone: otwarte").wait_for()
        self.page.get_by_role("button", name="Wypróbuj teraz").click()
        self.page.locator("text=Wynik: włączone").wait_for()
        self.shot("bot-sterowanie")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        rule = self.calls("bot_set")[-1]["settings"]["rules"][0]
        self.assertEqual(rule["action"], {"entity": "light.salon", "service": "turn_on"})
        self.assertEqual(rule["check"], {"entity": "binary_sensor.brama", "state": "on", "wait": 30, "skip": True})
        self.assertEqual((rule["people"], rule["code"], rule["match"]), (["abcdefabcdef"], "1234", "whole"))
        self.assertEqual(self.page.get_by_label("Kod (4–8 cyfr").input_value(), "")
        self.assertEqual(self.page.get_by_label("Rodzaj").input_value(), "light")
        self.page.get_by_role("button", name="Powiel regułę").click()
        self.page.get_by_label("Czynność").select_option("turn_off")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.wait_for_timeout(200)
        rules = self.calls("bot_set")[-1]["settings"]["rules"]
        self.assertEqual([item["action"]["service"] for item in rules], ["turn_on", "turn_off"])
        self.assertEqual(rules[1]["code"], "")

    def test_bot_risk(self):
        self.open("tryb", 1280, 1700)
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_role("button", name="Przykład: włącz światło").click()
        self.page.locator(".chip", has_text="Rodzina").click()
        self.page.get_by_label("Czym sterować").fill("switch.furtka")
        self.page.locator(".warn:not(.red)", has_text="Jeśli to otwiera drzwi").wait_for()
        self.page.get_by_label("Czym sterować").fill("script.wychodze")
        self.page.locator(".warn.red", has_text="Używa: Drzwi wejściowe").wait_for()
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zaznacz „Rozumiem ryzyko”.").wait_for()
        self.page.get_by_label("Rozumiem ryzyko").check()
        # Zgoda dotyczy jednego urządzenia, przy innym trzeba zaznaczyć ją od nowa
        self.page.get_by_label("Czym sterować").fill("lock.dom")
        self.page.locator(".warn.red").wait_for()
        self.page.wait_for_timeout(500)
        self.assertFalse(self.page.get_by_label("Rozumiem ryzyko").is_checked())
        self.page.get_by_label("Rozumiem ryzyko").check()
        self.page.wait_for_timeout(500)
        self.shot("bot-ryzyko")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        self.assertEqual(self.calls("bot_set")[-1]["settings"]["rules"][0]["ack"], "lock lock.dom")

    def test_bot_script_warning(self):
        """Przy automatyzacji z zamkiem w środku jest ostrzeżenie, a zapis nie jest zablokowany."""
        self.open("tryb", 1280, 1700)
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_role("button", name="Przykład: włącz światło").click()
        self.page.locator(".chip", has_text="Rodzina").click()
        self.page.get_by_label("Czym sterować").fill("automation.noc")
        warning = self.page.locator(".warn.red", has_text="Ta czynność rozbraja alarm, otwiera zamek")
        warning.get_by_text("Nie wszystko w środku da się sprawdzić.").wait_for()
        self.shot("bot-ostrzezenie")
        codes = self.page.locator("label", has_text="Złe kody na godzinę: 5").locator("input")
        codes.fill("7")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        self.assertEqual(self.calls("bot_set")[-1]["settings"]["rules"][0]["limits"]["tries"], 7)

    def test_bot_on_phone(self):
        self.open("dwa", 390, 800)
        self.page.get_by_role("tab", name="Bot").click()
        self.page.get_by_role("button", name="Gotowa: odpowiedź na test").click()
        self.page.get_by_label("Odpowiada z węzła").select_option("bbbbbb")
        self.page.locator(".chip", has_text="#test").click()
        self.shot("bot-telefon")
        self.page.get_by_role("button", name="Zapisz regułę").click()
        self.page.locator("text=Zapisano ✓").wait_for()
        self.page.get_by_role("button", name="+ Dodaj regułę").click()
        self.page.get_by_role("button", name="Pusta reguła").click()
        name = self.page.get_by_label("Nazwa reguły")
        name.fill("Druga")
        # Reguła rozwija się pod nazwą. Przejście do innej najpierw pyta o niezapisane zmiany
        other = self.page.locator(".secs>button", has_text="Test łączności")
        other.click()
        self.page.locator("text=Porzucić zmiany?").wait_for()
        self.assertTrue(name.is_visible())
        other.click()
        self.page.locator(".secs>button", has_text="Nowa reguła").wait_for(state="detached")
        self.assertEqual(self.page.locator(".edit h2").first.inner_text(), "Test łączności")
        # Drugie kliknięcie zwija
        other.click()
        self.assertFalse(self.page.locator(".edit").is_visible())
        self.shot("bot-telefon-lista")

    def test_advert_in_chat(self):
        self.open()
        self.page.get_by_role("button", name="Nowa rozmowa lub osoba").click()
        self.page.get_by_role("button", name="Wyślij advert").click()
        sent = self.page.get_by_role("button", name="Wyślij advert ✓")
        sent.wait_for()
        self.assertTrue(sent.is_disabled())
        self.assertEqual([call["action"] for call in self.calls("node")], ["advert"])
        self.shot("advert")

    def test_new_person(self):
        """Okienko: do kogo napisać i kogo dodać. Z kim rozmowa już jest, ten wraca dopiero przy szukaniu."""
        for width in (1280, 390):
            self.open(width=width)
            page = self.page
            page.get_by_role("button", name="Nowa rozmowa lub osoba").click()
            box = page.locator("mesh-radio-chat-people")
            write, fresh = box.locator(".st-box").nth(0), box.locator(".st-box").nth(1)
            write.locator(".name", has_text="Rowerzysta").wait_for()
            self.shot(f"nowa_osoba_{width}")
            self.assertEqual(write.get_by_role("button", name="Kolega").count(), 0)
            # Ostatnio słyszani na górze
            self.assertEqual(fresh.locator("b").all_text_contents(), ["Kominiarz", "Nowy znajomy", "Rowerzysta"])
            box.get_by_role("searchbox").fill("kol")
            write.get_by_role("button", name="Kolega Otwórz rozmowę").wait_for()
            box.get_by_role("searchbox").fill("")
            fresh.get_by_role("button", name="Dodaj do węzła: Kominiarz").click()
            write.locator(".name", has_text="Kominiarz").click()
            box.wait_for(state="detached")
            page.locator(".head h2", has_text="Kominiarz").wait_for()
            self.assertEqual(self.calls("node")[-1]["key"], "222222222222")
            if width == 1280:
                page.close()

    def test_networks(self):
        """Dwie sieci: wybór nad listą, znaczki, „Nadaje” z siecią i osobny dostęp do kanału o tej samej nazwie."""
        for width in (1280, 390):
            self.open("sieci", width=width)
            page = self.page
            nets = page.locator(".nets")
            self.assertEqual(nets.locator("button").all_text_contents(), ["Każda sieć", "MeshCore", "Meshtastic"])
            self.assertEqual(self.item("Rodzina").count(), 2)
            self.assertEqual(self.item("LongFast").locator(".net").text_content(), "Meshtastic")
            self.shot(f"sieci_{width}")
            nets.get_by_role("button", name="Meshtastic").click()
            self.assertEqual(self.item("Rodzina").count(), 1)
            self.assertEqual(self.item("#okolica").count(), 0)
            self.item("Rodzina").click()
            page.locator(".head .muted", has_text="Kanał publiczny · Meshtastic").wait_for()
            via = page.locator("select", has_text="Nadaje: Dom · Meshtastic")
            self.assertTrue(via.is_visible() and via.is_disabled())
            self.assertEqual(page.get_by_text("Bez regionu").count(), 0)
            page.locator("textarea").fill("hej")
            page.get_by_role("button", name="Wyślij", exact=True).click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("send")[-1]["conv"], "mt:c:Rodzina")
            if width == 1280:
                nets.get_by_role("button", name="Każda sieć").click()
                page.get_by_role("tab", name="Ustawienia").click()
                self.section("Konta")
                page.get_by_role("button", name="Ala", exact=True).click()
                group = page.get_by_role("group", name="Meshtastic", exact=True)
                row = group.locator("label.row", has_text="Rodzina").locator("input")
                row.check()
                page.wait_for_timeout(100)
                saved = lambda: self.calls("settings")[-1]["settings"]["accounts"]["ala"]
                self.assertEqual(saved()["channels"], ["Rodzina", "mt:c:Rodzina"])
                # Jeden przełącznik ukrywa całą sieć, a zaznaczenia zostają
                group.get_by_label("Cała sieć: Meshtastic").click()
                page.wait_for_timeout(100)
                self.assertEqual((saved()["nets_off"], saved()["channels"]), (["mt"], ["Rodzina", "mt:c:Rodzina"]))
                self.assertTrue(row.is_checked() and row.is_disabled())
                self.assertTrue(page.get_by_role("group", name="MeshCore", exact=True).get_by_label("Cała sieć: MeshCore").is_checked())
                self.shot("konta_sieci")
                group.get_by_label("Cała sieć: Meshtastic").click()
                page.wait_for_timeout(100)
                self.assertEqual(saved()["nets_off"], [])
                page.close()

    def mesh(self, width=1280, query="sieci", height=860):
        """Zakładka Węzły z wybranym węzłem Meshtastic."""
        self.open(query, width=width, height=height)
        self.page.get_by_role("tab", name="Nodes" if "jezyk=en" in query else "Węzły").click()
        self.page.locator(".tile", has_text="Meshtastic").click()

    def test_mesh_node(self):
        """Węzeł Meshtastic: wszystkie działy, zmiany zbierane i zapisywane razem, ostrzeżenia i hasła."""
        for width in (1280, 390):
            self.mesh(width)
            page = self.page
            self.section("Stan")
            page.get_by_text("HELTEC V4", exact=True).wait_for()
            self.shot(f"mt_stan_{width}")

            self.section("Radio")
            row = page.locator(".mt-set", has_text="hop_limit")
            row.locator("input").fill("4")
            row.locator("input").press("Enter")
            row.locator("input").blur()
            page.get_by_text("Liczba hopów: 3 → 4").wait_for()
            self.assertTrue(row.get_by_text("zmienione").is_visible())
            self.shot(f"mt_radio_{width}")
            self.assertEqual(len([call for call in self.calls("mt_settings") if "changes" in call]), 0)
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.get_by_text("Zapisano ✓").first.wait_for()
            self.assertEqual(self.calls("mt_settings")[-1]["changes"], {"lora.hop_limit": 4})
            # Własne SF i pasmo pokazują się dopiero po wyłączeniu gotowego ustawienia
            self.assertEqual(page.locator(".mt-set", has_text="(spread_factor)").count(), 0)
            page.locator(".mt-set", has_text="(use_preset)").locator("input").click()
            page.locator(".mt-set", has_text="(spread_factor)").wait_for()
            # Zmiana sieci pyta drugi raz i mówi dlaczego
            self.assertTrue(page.get_by_text("Jeśli inne węzły mają inaczej").is_visible())
            before = len(self.calls("mt_settings"))
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.get_by_role("button", name="Wiem, zapisz").wait_for()
            self.assertEqual(len(self.calls("mt_settings")), before)
            page.get_by_role("button", name="Cofnij").click()
            self.assertEqual(page.locator(".mt-bar").count(), 0)
            page.get_by_role("button", name="Pokaż rzadkie").click()
            page.locator(".mt-set", has_text="(override_frequency)").wait_for()

            self.section("Łączność")
            secret = page.locator(".mt-set", has_text="(wifi_psk)").locator("input")
            self.assertEqual((secret.input_value(), secret.get_attribute("type")), ("", "password"))
            page.locator(".mt-set", has_text="(wifi_enabled)").locator("input").click()
            page.get_by_text("Tym połączeniem węzeł łączy się z Home Assistantem").wait_for()
            page.get_by_role("button", name="Cofnij").click()

            self.section("Nazwa i rola")
            page.get_by_label("Nazwa długa").fill("Strych")
            page.get_by_role("button", name="Zapisz", exact=True).click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("mt_owner")[-1]["owner"]["name"], "Strych")
            page.locator(".mt-set", has_text="(role)").locator("select").select_option("ROUTER")
            page.get_by_text("W domu pogarsza działanie całej sieci").wait_for()
            page.get_by_role("button", name="Cofnij").click()
            zone = page.locator(".mt-set", has_text="(tzdef)").locator("input")
            zone.fill("zła")
            zone.blur()
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.get_by_text("Strefa czasowa: Ta wartość jest niedozwolona.").wait_for()
            self.shot(f"mt_rola_{width}")

            self.section("Moduły")
            page.locator(".mt-mod", has_text="Gotowe odpowiedzi").get_by_role("button").click()
            texts = page.get_by_label("Teksty odpowiedzi")
            page.wait_for_timeout(100)
            self.assertEqual(texts.input_value(), "Tak\nNie\nZaraz będę")
            page.get_by_role("button", name="← Moduły").click()
            page.locator(".mt-mod", has_text="Zdalne piny").get_by_role("button").click()
            page.get_by_role("button", name="Dodaj pozycję").click()
            page.locator(".mt-pin input").first.fill("7")
            page.locator(".mt-pin input").first.blur()
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.wait_for_timeout(150)
            sent = self.calls("mt_settings")[-1]["changes"]["remote_hardware.available_pins"]
            self.assertEqual(sent[0]["gpio_pin"], 7)
            page.get_by_role("button", name="← Moduły").click()
            self.shot(f"mt_moduly_{width}")
            if width == 1280:
                page.close()

    def test_mesh_channels_and_nodes(self):
        for width in (1280, 390):
            self.mesh(width)
            page = self.page
            self.section("Kanały")
            page.get_by_text("własny klucz").wait_for()
            page.get_by_role("button", name="Dodaj kanał").click()
            key = page.get_by_label("Klucz w zapisie base64")
            first = key.input_value()
            self.assertEqual(len(first), 44)
            page.get_by_role("button", name="Losuj nowy").click()
            self.assertNotEqual(key.input_value(), first)
            page.get_by_label("Nazwa kanału").fill("Dom")
            self.shot(f"mt_kanaly_{width}")
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.locator(".mt-slot", has_text="Dom").first.wait_for()
            sent = self.calls("mt_channels")[-1]
            self.assertEqual((sent["index"], sent["change"]["name"], sent["change"]["key"]), (3, "Dom", "own"))
            # Zmiana istniejącego nie wysyła klucza, więc zostaje stary
            page.get_by_role("button", name="Zmień: Rodzina").click()
            page.get_by_role("button", name="Zapisz w węźle").click()
            page.wait_for_timeout(100)
            self.assertNotIn("key", self.calls("mt_channels")[-1]["change"])
            page.get_by_role("button", name="Zmień: Spacer").click()
            page.get_by_role("button", name="Usuń kanał").click()
            page.get_by_role("button", name="Na pewno usunąć?").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("mt_channels")[-1], {"index": 2, "history": False, "node": "dddddd"})
            page.get_by_role("button", name="Zmień: LongFast").click()
            self.assertEqual(page.get_by_role("button", name="Usuń kanał").count(), 0)

            self.section("Węzły w sieci")
            people = page.locator(".people .person")
            self.assertIn("★ Ola", people.first.text_content())
            page.get_by_role("button", name="Szczegóły: Wieża").click()
            page.get_by_role("button", name="Dodaj do ulubionych").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("mt_node")[-1]["action"], "favourite")
            page.get_by_role("button", name="Słyszane wprost 1").click()
            self.assertEqual(people.count(), 1)
            page.get_by_role("button", name="Wszystkie 4").click()
            self.shot(f"mt_wezly_{width}")
            if width == 1280:
                # Ruch w sieci liczymy tylko w MeshCore
                page.locator(".subs button", has_text="Ruch w sieci").click()
                page.get_by_text("czat liczy na razie tylko w MeshCore").wait_for()
                page.close()

    def test_forwarding(self):
        """Reguła powstaje wyłączona, do MeshCom się nie da, a z kanału z kluczem dopiero po zgodzie."""
        for width in (1280, 390):
            self.open("sieci&meshcom", width=width)
            page = self.page
            page.get_by_role("tab", name="Ustawienia").click()
            self.section("Przekazywanie między sieciami")
            page.get_by_role("button", name="Dodaj przekazywanie").click()
            source, target = page.get_by_label("Z kanału 1"), page.get_by_label("Na kanał 1")
            source.select_option("mc:c:Rodzina")
            page.wait_for_timeout(100)
            options = target.locator("option").evaluate_all("rows => rows.map((row) => row.value)")
            self.assertTrue(any(value.startswith("mt:") for value in options))
            self.assertFalse(any(value.startswith("mc:") for value in options))
            if any(value.startswith("cm:") for value in options):
                target.select_option(next(value for value in options if value.startswith("cm:")))
                page.get_by_text("Zgadzam się.").click()
                self.assertTrue(page.get_by_label("Przekazuj 1").is_disabled())
                page.get_by_label("Właściciel znaku 1").select_option("robert")
                page.wait_for_timeout(100)
                self.assertFalse(page.get_by_label("Przekazuj 1").is_disabled())
                self.shot(f"przekazywanie_meshcom_{width}")
                target = page.get_by_label("Na kanał 1")
            target.select_option("mt:c:LongFast")
            page.get_by_text("Zgadzam się.").wait_for()
            switch = page.get_by_label("Przekazuj 1")
            self.assertTrue(switch.is_disabled())
            page.get_by_text("Zgadzam się.").click()
            page.wait_for_timeout(100)
            page.get_by_label("Przekazuj 1").check()
            page.wait_for_timeout(100)
            rule = self.calls("settings")[-1]["settings"]["forward"][0]
            self.assertEqual((rule["from"], rule["to"], rule["on"], rule["sure"], rule["both"]), ("mc:c:Rodzina", "mt:c:LongFast", True, True, False))
            self.shot(f"przekazywanie_{width}")
            page.get_by_role("button", name="Usuń regułę przekazywania").click()
            page.get_by_role("button", name="na pewno?").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["forward"], [])
            if width == 1280:
                page.close()

    def test_sending_queue(self):
        """Podgląd, wycofanie, kolejność, zgoda dla innych integracji i wybór węzła. Treści nigdzie nie ma."""
        for width in (1280, 390):
            self.open("sieci&dwa", width=width)
            page = self.page
            page.get_by_role("tab", name="Ustawienia").click()
            self.section("Kolejka nadawania")
            page.get_by_role("heading", name="Teraz").wait_for()
            live = page.locator(".qn")
            self.assertRegex(live.text_content(), r"Robert, czeka \d+\s+s")
            self.assertIn("czeka na działający węzeł", live.text_content())
            self.shot(f"kolejka_teraz_{width}")
            # Ta już wychodzi, więc jest powód, a reszta podglądu zostaje
            live.get_by_role("button", name="Wycofaj: Bot").click()
            page.get_by_text("Za późno, ta wiadomość już wychodzi.").wait_for()
            live.get_by_role("button", name="Wycofaj: Prywatna").click()
            page.wait_for_timeout(100)
            self.assertNotIn("Robert, czeka", live.text_content())

            top = lambda role, name: page.get_by_role(role, name=name, exact=True).bounding_box()["y"]
            self.assertLess(top("group", "MeshCore"), top("button", "Wyżej: Bot"))
            page.get_by_role("button", name="Wyżej: Bot").click()
            page.wait_for_timeout(100)
            saved = self.calls("settings")[-1]["settings"]["queue"]
            self.assertEqual(saved["order"][:3], ["direct", "bot", "channel"])
            # Ta sama strzałka zostaje pod ręką
            page.keyboard.press("Enter")
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["queue"]["order"][0], "bot")

            page.get_by_role("button", name="Dodaj do kolejki: Ostrzeżenia dla Polski: Alarm P1").click()
            row = page.get_by_role("group", name="Ostrzeżenia dla Polski: Alarm P1")
            row.get_by_text("nowy", exact=True).wait_for()
            self.assertFalse(row.get_by_label("Może pisać na kanałach otwartych").is_checked())
            row.get_by_label("Najwięcej na godzinę").select_option("0")
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["queue"]["rows"]["poland_alerts:p1"], {"open": False, "limit": 0})
            row.get_by_label("Może pisać na kanałach otwartych").click()
            page.wait_for_timeout(100)
            self.assertTrue(self.calls("settings")[-1]["settings"]["queue"]["rows"]["poland_alerts:p1"]["open"])

            nodes = page.get_by_role("group", name="MeshCore", exact=True)
            self.assertIn("nie działa", nodes.text_content())
            self.assertEqual(nodes.locator(".net.mc").text_content(), "MeshCore")
            nodes.get_by_role("button", name="Wyżej: DZIALKA").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["queue"]["nodes"], {"mc": ["bbbbbb", "aaaaaa"]})
            page.get_by_label("Nadają na zmianę, nigdy naraz: MeshCore").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["queue"]["apart"], ["mc"])
            self.shot(f"kolejka_{width}")

            recent = page.locator(".qr")
            fold = recent.get_by_role("button", name="Ostatnio wyszły")
            self.assertRegex(fold.text_content(), r"\d+:\d\d Prywatna → Kolega, dostarczona")
            self.assertFalse(recent.get_by_text("powtórzyły:").first.is_visible())
            self.shot(f"kolejka_zwiniete_{width}")
            fold.click()
            recent.get_by_text("powtórzyły:").first.wait_for()
            self.assertIn("Ala, przez WEZEL", recent.text_content())
            self.assertEqual(recent.locator(".net.mc").count(), 8)
            self.assertEqual(live.locator("b .net").all_text_contents(), ["MeshCore", "Meshtastic"])
            self.assertIn("powtórzyły: Komin, Las, Wieża", recent.text_content())
            for text in ("dostarczona", "powtórzona 3×", "nikt nie powtórzył", "bez potwierdzenia", "Ten kanał czyta każdy"):
                self.assertIn(text, recent.text_content())
            recent.get_by_role("button", name="Pokaż więcej").click()
            recent.get_by_text("wysłana, wyniku brak").scroll_into_view_if_needed()
            self.shot(f"kolejka_ostatnie_{width}")
            page.get_by_role("button", name="Usuń z kolejki").click()
            page.wait_for_timeout(100)
            self.assertEqual(self.calls("settings")[-1]["settings"]["queue"]["rows"], {})
            page.close()
        # Jeden węzeł i jedna sieć: bez wyboru węzła i bez przekazywania
        self.open("")
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Kolejka nadawania")
        self.page.get_by_role("heading", name="Kto pierwszy").wait_for()
        self.assertEqual(self.page.get_by_role("heading", name="Którym węzłem").count(), 0)
        self.assertEqual(self.page.locator(".qu").count(), 4)
        # Wiersz integracji, której już nie ma: niewidoczny, ale czeka na swoim miejscu
        self.open("bezalertow")
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Kolejka nadawania")
        self.page.get_by_role("button", name="Wyżej: Bot").click()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.locator(".qu").count(), 4)
        saved = self.calls("settings")[-1]["settings"]["queue"]["order"]
        self.assertEqual(saved, ["direct", "alarm_gov_pl:p1", "bot", "channel", "trial", "forward"])

    def test_meshcom_node(self):
        """Węzeł MeshCom: te same formularze i dziennik, odrzucona wartość zostaje na pasku, a zdalny milczy bez prośby."""
        for width in (1280, 390):
            self.open("sieci&meshcom", width=width)
            page = self.page
            page.get_by_role("tab", name="Węzły").click()
            page.locator(".tile", has_text="SQ3I-1").first.click()
            self.section("Stan")
            page.get_by_text("Firmware wygasa za 12 dni").wait_for()
            self.shot(f"cm_stan_{width}")
            self.section("Stacje")
            page.get_by_text("przez SP3ABC-12 → SP3XYZ-1").wait_for()
            self.section("Grupy")
            field = page.get_by_label("Grupy, których słucha węzeł", exact=True)
            self.assertEqual(field.input_value(), "260\n26012")
            field.fill("260\n262")
            field.blur()
            page.get_by_role("button", name="Zapisz w węźle").locator("visible=true").click()
            page.wait_for_timeout(150)
            self.assertEqual(self.calls("mt_settings")[-1], {"changes": {"groups.setgrc": [260, 262]}, "node": "sq3i-1"})
            self.section("Radio")
            self.assertEqual(page.get_by_label("Kraj i pasmo", exact=True).input_value(), "15")
            power, hops = page.get_by_label("Moc nadawania", exact=True), page.get_by_label("Liczba powtórzeń", exact=True)
            power.fill("27")
            power.blur()
            hops.fill("3")
            hops.blur()
            self.shot(f"cm_radio_{width}")
            page.get_by_role("button", name="Zapisz w węźle").locator("visible=true").click()
            page.get_by_text("Moc nadawania: Węzeł nie przyjął tej wartości.").locator("visible=true").wait_for()
            bar = page.locator(".mt-bar").locator("visible=true").text_content()
            self.assertIn("Zmiany: 1.", bar)
            self.assertNotIn("Liczba powtórzeń", bar)
            page.get_by_role("button", name="Cofnij").locator("visible=true").click()
            self.section("Łączność")
            page.get_by_label("Hasło Wi-Fi", exact=True).fill("nowe")
            page.get_by_label("Hasło Wi-Fi", exact=True).blur()
            page.get_by_text("Węzeł może zniknąć z Home Assistanta.").locator("visible=true").wait_for()
            self.assertNotIn("nowe", page.locator(".mt-bar").locator("visible=true").text_content())
            page.get_by_role("button", name="Cofnij").locator("visible=true").click()
            self.section("Zestawy ustawień")
            log = page.locator(".log").text_content()
            for part in ("Moc nadawania: 14 → 22", "Hasło Wi-Fi: zmieniono, bez podglądu"):
                self.assertIn(part, log)
            self.shot(f"cm_dziennik_{width}")
            # Zdalny
            page.locator(".tile", has_text="SQ3I-99").click()
            self.section("Radio")
            read = page.get_by_role("button", name="Odczytaj z węzła").locator("visible=true")
            read.wait_for()
            self.assertFalse(any("read" in call for call in self.calls("mt_settings")))
            read.click()
            self.assertEqual(page.get_by_label("Moc nadawania", exact=True).input_value(), "20")
            if width == 1280:
                page.close()

    def test_mesh_far_node(self):
        """Węzeł zarządzany przez radio: nic nie pyta radia samo, a każdy dział czyta się osobno."""
        for width in (1280, 390):
            self.mesh(width)
            page = self.page
            self.section("Węzły w sieci")
            page.get_by_role("button", name="Szczegóły: Wieża").click()
            page.get_by_role("button", name="Zarządzaj przez radio").click()
            tile = page.locator(".tile", has_text="zdalny, przez Dom")
            tile.wait_for()
            self.assertEqual(tile.get_attribute("aria-pressed"), "true")
            self.section("Stan")
            page.get_by_text("Klucz dla tamtego węzła").first.wait_for()
            self.shot(f"mt_zdalny_{width}")
            far = [call for call in self.calls("mt_settings") if call.get("far")]
            self.assertFalse(any("read" in call for call in far))
            self.section("Radio")
            page.get_by_role("button", name="Odczytaj z węzła").locator("visible=true").click()
            hops = page.locator(".mt-set", has_text="(hop_limit)").locator("input")
            hops.fill("2")
            hops.blur()
            page.get_by_role("button", name="Zapisz w węźle").locator("visible=true").click()
            page.wait_for_timeout(150)
            self.assertEqual(self.calls("mt_settings")[-1], {"changes": {"lora.hop_limit": 2}, "far": "12345678", "node": "dddddd"})
            # Łączność to trzy pytania, jedno po drugim
            self.section("Łączność")
            page.get_by_role("button", name="Odczytaj z węzła").locator("visible=true").click()
            page.locator(".mt-set", has_text="(wifi_ssid)").wait_for()
            asked = [call["read"] for call in self.calls("mt_settings") if "read" in call]
            self.assertEqual(asked, [["lora"], ["network"], ["bluetooth"], ["mqtt"]])
            self.section("Obsługa węzła")
            page.get_by_role("button", name="Przestań zarządzać").click()
            tile.wait_for(state="detached")
            if width == 1280:
                page.close()

    def test_mesh_route_and_sets(self):
        for width in (1280, 390):
            self.mesh(width)
            page = self.page
            self.section("Sprawdź trasę")
            page.locator(".finder button", has_text="Jan nad jeziorem").click()
            self.assertEqual(self.calls("mt_trace"), [])
            page.get_by_role("button", name="Sprawdź trasę", exact=True).locator("visible=true").last.click()
            page.get_by_text("Najsłabszy odcinek: −7,5 dB").wait_for()
            self.assertEqual(page.locator(".mt-way li").count(), 5)
            self.shot(f"mt_trasa_{width}")

            self.section("Zestawy ustawień")
            page.get_by_role("button", name="Porównaj: Przed zmianą: Liczba hopów, Rola węzła i 2 inne").click()
            self.assertTrue(page.get_by_text("Robert, ").locator("visible=true").count())
            self.assertEqual(page.locator(".mt-form tr").count(), 2)
            page.get_by_role("button", name="Przywróć").click()
            page.get_by_text("Zmiany: 2.").locator("visible=true").wait_for()
            self.shot(f"mt_zestawy_{width}")
            page.get_by_role("button", name="Zapisz w węźle").locator("visible=true").click()
            page.wait_for_timeout(150)
            self.assertEqual(self.calls("mt_settings")[-1]["changes"], {"device.role": "CLIENT_MUTE", "lora.hop_limit": 5})
            page.get_by_label("Nazwa zestawu").fill("po zmianie")
            page.get_by_role("button", name="Zapisz zestaw").click()
            page.locator(".mt-slot", has_text="po zmianie").wait_for()

            self.section("Próba zasięgu")
            channels = page.locator("mesh-radio-chat-trial select").locator("option").all_text_contents()
            self.assertIn("Spacer", channels)
            self.assertNotIn("#okolica", channels)
            if width == 1280:
                page.close()

    def test_mesh_every_setting_has_a_name(self):
        """Każde ustawienie z protokołu ma polską nazwę, a angielska nie jest pusta."""
        self.open("sieci")
        missing = self.page.evaluate("""async () => {
          const { named, known, MODULES } = await import("/custom_components/mesh_radio_chat/frontend/mt_nazwy.js");
          const { fields } = window.MESHTASTIC, all = Object.values(fields).flat().flatMap((field) => [field, ...(field.fields || [])]), pl = known("pl");
          return { none: all.filter((field) => !pl.includes(field.id)).map((field) => field.id), old: pl.filter((id) => !all.some((field) => field.id === id)), raw: all.filter((field) => !field.label && !known("en").includes(field.id)).map((field) => field.id),
            modules: Object.keys(fields).slice(8).filter((id) => id !== "mqtt" && !MODULES.some(([mine]) => mine === id)) };
        }""")
        self.assertEqual(missing, {"none": [], "old": [], "raw": [], "modules": []})
        self.page.close()
        self.mesh(query="sieci&jezyk=en")
        self.section("Radio")
        self.page.get_by_text("Hop Limit", exact=True).wait_for()
        self.assertEqual(self.page.get_by_text("Ustawienie radia").count(), 0)

    def test_replies_reactions_and_reasons(self):
        """Sieć z numerami wiadomości: cytat, reakcje, powody niedostarczenia i odpowiedź bez nazwy w treści."""
        for width in (1280, 390):
            self.open("sieci", width=width)
            page = self.page
            self.item("Spacer").click()
            asked = page.locator(".msg", has_text="Kto idzie dziś nad jezioro?").first
            asked.wait_for()
            self.assertEqual(asked.locator(".reacts span").all_text_contents(), ["👍 2", "❤️"])
            self.assertEqual(asked.locator(".reacts span").first.get_attribute("title"), "Jan, Ewa")
            mine = page.locator(".msg.mine", has_text="Ja idę")
            self.assertEqual(mine.locator(".quote").text_content(), "Ola Kto idzie dziś nad jezioro?")
            self.assertTrue(mine.get_by_text("ktoś powtórzył").is_visible())
            # Odpowiedź na naszą wiadomość wyróżnia się tak jak nazwa w treści
            answer = page.locator(".msg.about", has_text="To czekam przy moście")
            self.assertTrue(answer.get_by_text("z internetu").is_visible())
            self.assertTrue(page.get_by_text("odpowiedź na wiadomość, której czat nie ma").is_visible())
            page.get_by_role("button", name="nikt nie powtórzył").click()
            page.get_by_text("Radio wyczerpało dozwolony czas nadawania").wait_for()
            asked.get_by_role("button", name="2 hopy").click()
            page.get_by_text("Ta sieć podaje tylko liczbę hopów").wait_for()
            self.assertEqual(asked.locator(".tip").get_by_text("-101 dBm").count(), 1)
            answer.locator(".quote").click()
            page.locator(".msg.found", has_text="Ja idę").wait_for()

            asked.get_by_role("button", name="Odpowiedz").click()
            bar = page.locator(".answer")
            self.assertIn("Odpowiadasz: Ola", bar.text_content())
            self.shot(f"odpowiedz_{width}")
            self.assertEqual(page.locator("textarea").input_value(), "")
            bar.get_by_role("button").click()
            self.assertTrue(bar.is_hidden())
            asked.get_by_role("button", name="Odpowiedz").click()
            page.locator("textarea").fill("Ja też")
            page.get_by_role("button", name="Wyślij", exact=True).click()
            page.wait_for_timeout(150)
            self.assertEqual(self.calls("send")[-1], {"conv": "mt:c:Spacer", "text": "Ja też", "reply": "pyt"})
            self.assertTrue(bar.is_hidden())
            # Inna rozmowa nie przejmuje rozpoczętej odpowiedzi
            asked.get_by_role("button", name="Odpowiedz").click()
            if width == 390:
                page.get_by_role("button", name="Wróć").first.click()
            self.item("LongFast").click()
            page.wait_for_timeout(100)
            self.assertTrue(bar.is_hidden())
            if width == 1280:
                page.close()

    def test_one_network_shows_nothing_new(self):
        """Kto ma tylko MeshCore, nie widzi wyboru sieci ani znaczków, także przy dwóch węzłach."""
        for query in ("", "dwa"):
            self.open(query)
            self.assertFalse(self.page.locator(".nets").is_visible())
            self.assertEqual(self.page.locator(".net").count(), 0)
            self.assertEqual(self.page.get_by_text("MeshCore").count(), 0)
            if not query:
                self.page.close()

    def test_pin_person(self):
        """Pinezka: osoba jest na liście bez pisania, zostaje w okienku do odpięcia, a potem znika."""
        for width in (1280, 390):
            self.open(width=width)
            page = self.page
            page.get_by_role("button", name="Nowa rozmowa lub osoba").click()
            box = page.locator("mesh-radio-chat-people")
            box.get_by_role("button", name="Przypnij do listy: Rowerzysta").click()
            box.get_by_role("button", name="Odepnij od listy: Rowerzysta").wait_for()
            self.shot(f"pinezka_{width}")
            pins = self.calls("prefs")[-1]["prefs"]["pins"]
            self.assertEqual([item[:5] for item in pins], ["mc:d:"])
            box.get_by_role("button", name="Zamknij").click()
            self.item("Rowerzysta").click()
            page.locator(".head h2", has_text="Rowerzysta").wait_for()
            page.locator("textarea").wait_for()
            if width == 1280:
                # Nic jeszcze nie napisano, więc nie ma czego kasować
                page.get_by_role("button", name="Mój czat").click()
                self.section("Rozmowy")
                self.assertEqual(page.get_by_role("button", name="Usuń rozmowę").count(), 0)
                page.get_by_role("button", name="Mój czat").click()
                page.get_by_role("button", name="Nowa rozmowa lub osoba").click()
                box.get_by_role("button", name="Odepnij od listy: Rowerzysta").click()
                box.get_by_role("button", name="Przypnij do listy: Rowerzysta").wait_for()
                box.get_by_role("button", name="Zamknij").click()
                self.item("Rowerzysta").wait_for(state="detached")
                page.close()

    def test_split(self):
        """Podział listy i rozmowy: mysz, klawiatura, dwuklik i pamięć po odświeżeniu."""
        self.open()
        page, line = self.page, self.page.get_by_role("separator")

        def side():
            return page.locator("aside").bounding_box()["width"]

        self.assertEqual(side(), 340)
        at = line.bounding_box()
        page.mouse.move(at["x"] + 6, 400)
        page.mouse.down()
        page.mouse.move(at["x"] + 106, 420, steps=4)
        page.mouse.up()
        self.assertEqual(side(), 440)
        page.reload()
        page.wait_for_function("window.gotowe === true")
        line.wait_for()
        self.assertEqual(side(), 440)
        self.shot("podzial")
        line.press("ArrowLeft")
        self.assertEqual(side(), 420)
        page.mouse.move(at["x"] + 86, 400)
        page.mouse.down()
        page.mouse.move(20, 400, steps=4)
        page.mouse.up()
        self.assertEqual(side(), 300)
        # Najwęższa lista nadal mieści filtry i „+” w jednym wierszu
        tops = page.locator(".filters>*").evaluate_all("(all) => all.map((e) => [e.offsetHeight, e.getBoundingClientRect().right])")
        self.assertTrue(all(right <= 300 for _, right in tops), tops)
        self.assertEqual({height for height, _ in tops[:3]}, {34})
        line.dblclick()
        self.assertEqual(side(), 340)
        self.assertIsNone(page.evaluate("localStorage.getItem('mesh-radio-chat-podzial')"))

    def test_conversation_through_node(self):
        """Dopisek z węzłem tylko przy rozmowie, której nie mają wszystkie węzły tej sieci."""
        for query, width in (("sieci&dwa", 1280), ("dwa", 390)):
            self.open(query, width=width)
            page = self.page
            item = lambda name: page.locator("button.item").filter(has=page.locator("b", has_text=re.compile(f"^{name}$")))
            self.assertIn("WEZEL · Kolega:", item("Kolega").first.text_content())
            self.assertNotIn("WEZEL", item("Rodzina").first.text_content())
            self.shot(f"przez_{width}")
            item("Kolega").first.click()
            page.get_by_text("Rozmowa prywatna · MeshCore · WEZEL" if "sieci" in query else "Rozmowa prywatna · WEZEL", exact=True).wait_for()
        # Jeden węzeł w sieci: niczego nie trzeba odróżniać
        self.open("sieci")
        self.assertEqual(self.page.locator(".preview", has_text="WEZEL · ").count(), 0)

    def test_question_mark_stays_up(self):
        """Na telefonie „?” przekaźnika jest w prawym górnym rogu, także przy długim tytule z „Odczytaj”."""
        self.open("", width=390)
        page = self.page
        page.get_by_role("tab", name="Przekaźniki").click()
        for name in ("Słyszy bezpośrednio", "Przekazywanie i adverty", "Regiony"):
            page.locator(".secs>button", has_text=name).first.click()
            head = page.locator(".askhead:visible")
            head.wait_for()
            page.wait_for_timeout(150)
            line, ask = head.bounding_box(), head.locator("button").last.bounding_box()
            self.assertLess(ask["y"] - line["y"], 8, name)
            self.assertLess(line["x"] + line["width"] - ask["x"] - ask["width"], 12, name)
            # Tytuł i „Odczytaj” nie wchodzą pod znak
            read = head.get_by_role("button", name="Odczytaj").bounding_box()
            self.assertLessEqual(read["x"] + read["width"], ask["x"], name)
        self.shot("pytajnik_390")

    def test_leftovers(self):
        """Rozmowy bez węzła i dane po usuniętych urządzeniach: czytanie, potwierdzenie, usuwanie."""
        for width, height in ((390, 844), (1280, 900)):
            self.open("zostalo", width=width, height=height)
            page = self.page
            page.get_by_role("tab", name="Ustawienia").click()
            self.section("Historia")
            box = page.get_by_role("heading", name="Rozmowy bez węzła")
            box.wait_for()
            page.get_by_role("button", name="Usuń: Stary przekaźnik").scroll_into_view_if_needed()
            self.shot(f"zostalo_{width}")
            self.assertEqual(page.evaluate("document.documentElement.scrollWidth - innerWidth"), 0)
            page.get_by_role("button", name="Usuń: #stary").click()
            self.assertEqual(self.calls("forget"), [])
            page.get_by_role("button", name="Na pewno? #stary").click()
            page.get_by_role("button", name="Usuń: #stary").wait_for(state="detached")
            self.assertEqual(self.calls("forget"), [{"conv": "mc:c:#stary"}])
            for name in ("DRUGI", "Stary przekaźnik"):
                page.get_by_role("button", name=f"Usuń: {name}").click()
                page.get_by_role("button", name=f"Na pewno? {name}").click()
                page.get_by_role("button", name=f"Na pewno? {name}").wait_for(state="detached")
            self.assertEqual([call["ident"] for call in self.calls("leftover_drop")], ["bbbbbb", "dd4400000000"])
            self.assertEqual(page.get_by_role("heading", name="Usunięte węzły i przekaźniki").count(), 0)
            page.get_by_role("button", name="Otwórz: Dom").click()
            page.get_by_text("W czacie nie ma już węzła tej sieci.").wait_for()
            page.get_by_text("Ostatnia wiadomość na tym kanale").wait_for()
            self.assertTrue(page.get_by_role("button", name="Wyślij", exact=True).is_disabled())
            self.shot(f"zostalo_czytanie_{width}")
        self.open("")
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Historia")
        self.page.get_by_role("heading", name="Czas przechowywania").wait_for()
        self.assertEqual(self.page.get_by_role("heading", name="Rozmowy bez węzła").count(), 0)

    def test_link_to_the_queue(self):
        """Alerty i Sieć UniFi otwierają czat od razu na kolejce nadawania, także gdy jest już otwarty."""
        self.open("")
        page = self.page
        go = "history.pushState(null, '', '#settings.queue'); dispatchEvent(new CustomEvent('location-changed'))"
        page.evaluate(go)
        page.get_by_text("Kto pierwszy", exact=True).wait_for()
        self.assertEqual(page.evaluate("location.hash"), "")
        page.get_by_role("tab", name="Czat").click()
        page.get_by_role("tab", name="Ustawienia").click()
        page.get_by_text("Kto pierwszy", exact=True).wait_for(state="hidden")
        page.goto(page.url.partition("?")[0] + "?x=1#settings.queue")
        page.get_by_text("Kto pierwszy", exact=True).wait_for()

    def test_settings_look_the_same(self):
        """Każdy dział Ustawień: ramki z tytułem na pasku, a „?” stoi na pasku pierwszej ramki."""
        for width in (1280, 390):
            self.open("sieci", width=width)
            page = self.page
            page.get_by_role("tab", name="Ustawienia").click()
            for name in ("Rozmowy", "Kolejka nadawania", "Przekazywanie między sieciami", "Historia", "Integracja"):
                self.section(name)
                ask = page.locator("mesh-radio-chat-settings .askrow button:visible").first
                ask.wait_for()
                page.locator("mesh-radio-chat-settings .in h2:visible, mesh-radio-chat-settings .in .st-bar:visible").first.wait_for()
                page.wait_for_timeout(150)
                bar = page.locator("mesh-radio-chat-settings .in h2:visible, mesh-radio-chat-settings .in .st-bar:visible").first.bounding_box()
                at = ask.bounding_box()
                middle = at["y"] + at["height"] / 2 - bar["y"] - bar["height"] / 2
                self.assertLess(abs(middle), 4, f"{name} {width}")

    def test_split_right(self):
        """Kreska przy panelu z prawej: mysz, klawiatura, granice, pamięć i dwuklik."""
        self.open(width=1940, height=960)
        page, fixed = self.page, self.page.locator(".fixed")
        line = page.get_by_role("separator", name="Szerokość panelu z prawej")
        self.assertFalse(line.is_visible())
        self.item("Rodzina").click()
        page.get_by_role("button", name="Pokazuj stale z prawej").click()
        fixed.wait_for()
        side = lambda: round(fixed.bounding_box()["width"])  # noqa: E731
        start, at = side(), line.bounding_box()
        page.mouse.move(at["x"] + 6, 400)
        page.mouse.down()
        page.mouse.move(at["x"] - 94, 420, steps=4)
        page.mouse.up()
        self.assertEqual(side(), start + 100)
        line.press("ArrowRight")
        self.assertEqual(side(), start + 80)
        self.shot("podzial_prawy")
        page.reload()
        page.wait_for_function("window.gotowe === true")
        fixed.wait_for()
        self.assertEqual(side(), start + 80)
        # Rozmowa nie zwęża się poniżej 520, a panel poniżej 300
        for target, width in ((350, None), (1935, 300)):
            at = line.bounding_box()
            page.mouse.move(at["x"] + 6, 400)
            page.mouse.down()
            page.mouse.move(target, 400, steps=4)
            page.mouse.up()
            if width:
                self.assertEqual(side(), width)
            else:
                self.assertEqual(round(page.locator("section.talk>mesh-radio-chat-conversation").bounding_box()["width"]), 520)
        line.dblclick()
        self.assertEqual(side(), start)
        self.assertIsNone(page.evaluate("localStorage.getItem('mesh-radio-chat-panel')"))

    def test_wide_screen(self):
        """Na szerokim ekranie rozmowa jest w kolumnie przy liście, a „Mój czat” obok niej."""
        self.open(width=1940, height=960)
        page, talk = self.page, self.page.locator("section.talk>mesh-radio-chat-conversation")
        self.item("#okolica").click()
        box = talk.bounding_box()
        self.assertEqual((box["x"], box["width"]), (340, 900))
        self.assertLess(page.locator(".msg.mine").last.bounding_box()["x"], 1240)
        self.shot("szeroki")
        page.get_by_role("button", name="Mój czat").click()
        self.section("Wygląd")
        prefs = page.locator(".prefs").bounding_box()
        self.assertEqual((prefs["x"], prefs["x"] + prefs["width"]), (1240, 1940))
        self.assertEqual(talk.bounding_box()["width"], 900)
        self.assertGreater(talk.bounding_box()["height"], 700)
        self.shot("szeroki_moj_czat")
        self.section("Powiadomienia i dźwięk")
        page.wait_for_timeout(100)
        self.assertGreaterEqual(page.locator(".side-top").bounding_box()["y"], prefs["y"] - 1)
        page.locator(".side-top").get_by_role("button", name="Zamknij").click()
        self.assertFalse(page.locator(".prefs").is_visible())
        # Gdy obok nie ma miejsca, ustawienia są nad rozmową, a na mniejszym ekranie rozmowa ma całą szerokość
        page.set_viewport_size({"width": 1500, "height": 900})
        page.get_by_role("button", name="Mój czat").click()
        self.assertEqual(page.locator(".prefs").bounding_box()["x"], 340)
        self.assertEqual(talk.bounding_box()["width"], 900)
        page.set_viewport_size({"width": 1280, "height": 900})
        page.wait_for_timeout(100)
        self.assertEqual(talk.bounding_box()["width"], 940)

    def test_fixed_panel(self):
        """Przypięta rozmowa: nie czyta sama, nie dubluje się i chowa się, gdy brak miejsca."""
        self.open(width=1940, height=960)
        page, fixed, talk = self.page, self.page.locator(".fixed"), self.page.locator("section.talk>mesh-radio-chat-conversation")
        self.assertFalse(fixed.is_visible())
        pin = page.get_by_role("button", name="Pokazuj stale z prawej")
        self.item("Rodzina").click()
        pin.click()
        fixed.wait_for()
        self.assertEqual(fixed.bounding_box()["x"], 1240)
        self.assertEqual(fixed.locator("h2").text_content(), "📌 Rodzina")
        # Z lewej jest już inna rozmowa
        self.assertNotEqual(page.locator(".head h2").first.text_content(), "Rodzina")
        self.item("#okolica").click()
        self.assertEqual(fixed.locator("textarea").get_attribute("placeholder"), "Napisz: Rodzina")
        self.assertEqual(talk.locator("textarea").get_attribute("placeholder"), "Napisz: #okolica")
        self.assertEqual(page.locator("textarea.public:visible").count(), 1)
        # Nowa wiadomość jest w panelu widoczna, ale czeka na kliknięcie
        page.wait_for_timeout(200)
        before = [c for c in self.calls("read") if "Rodzina" in json.dumps(c)]
        page.evaluate("hass.add('mc:c:Rodzina', hass.message(0, 'Ktoś', 'Nowa z prawej'))")
        fixed.locator(".bubble", has_text="Nowa z prawej").wait_for()
        page.wait_for_timeout(300)
        self.assertEqual([c for c in self.calls("read") if "Rodzina" in json.dumps(c)], before)
        self.shot("stala_rozmowa")
        fixed.locator(".bubble", has_text="Nowa z prawej").click()
        page.wait_for_timeout(300)
        self.assertEqual(len([c for c in self.calls("read") if "Rodzina" in json.dumps(c)]), len(before) + 1)
        # Kliknięcie na liście przenosi kursor do panelu, a z lewej nic się nie zmienia
        self.item("Rodzina").click()
        self.assertEqual(page.locator(".head h2").first.text_content(), "#okolica")
        page.keyboard.type("z panelu")
        self.assertEqual(fixed.locator("textarea").input_value(), "z panelu")
        self.assertEqual(talk.locator("textarea").input_value(), "")
        # „Mój czat” na chwilę zasłania panel
        page.get_by_role("button", name="Mój czat").click()
        self.assertEqual(page.locator(".prefs").bounding_box()["x"], 1240)
        page.get_by_role("button", name="Mój czat").click()
        # Za wąsko: panel znika, a rozmowę otwiera się zwykle. Po poszerzeniu nie ma jej po obu stronach
        page.set_viewport_size({"width": 1500, "height": 900})
        page.wait_for_timeout(150)
        self.assertFalse(fixed.is_visible())
        self.item("Rodzina").click()
        self.assertEqual(page.locator(".head h2").first.text_content(), "Rodzina")
        page.set_viewport_size({"width": 1940, "height": 960})
        page.get_by_text("Ta rozmowa jest teraz otwarta obok.").wait_for()
        self.assertEqual(page.locator("textarea:visible").count(), 1)
        self.item("#okolica").click()
        fixed.locator(".bubble", has_text="Nowa z prawej").wait_for()
        # Wybór pamięta urządzenie
        page.reload()
        fixed.locator("textarea").wait_for()
        fixed.get_by_role("button", name="Zamknij panel z prawej").click()
        self.assertFalse(fixed.is_visible())
        self.assertIsNone(page.evaluate("localStorage.getItem('mesh-radio-chat-stala')"))

    def test_fixed_view(self):
        """Zamiast rozmowy widok z Home Assistanta, bez górnego paska i tylko z tego, co widzi to konto."""
        self.open(width=1940, height=960)
        page, fixed = self.page, self.page.locator(".fixed")
        page.route(
            "**/dom/kamery",
            lambda route: route.fulfill(
                content_type="text/html",
                body="""<home-assistant></home-assistant><script>
                const deep = (node, name) => { const root = node.attachShadow({ mode: "open" }); root.innerHTML = `<${name}></${name}>${name === "ha-panel-lovelace" ? "<ha-sidebar>Menu</ha-sidebar>" : ""}`; return root.firstChild; };
                let node = document.querySelector("home-assistant");
                for (const name of ["home-assistant-main", "ha-panel-lovelace", "hui-root"]) node = deep(node, name);
                node.attachShadow({ mode: "open" }).innerHTML = '<div class="header">Pasek</div><div id="view">Kamera na dachu</div>';
                </script>""",
            ),
        )
        page.get_by_role("button", name="Pokazuj stale z prawej").click()
        fixed.get_by_role("button", name="Zmień, co tu widać").click()
        fixed.get_by_role("button", name="Widok z Home Assistanta").click()
        pick = fixed.get_by_label("Który widok")
        pick.locator("option", has_text="Kamery").wait_for(state="attached")
        self.assertEqual(pick.locator("option").all_text_contents(), ["Wybierz…", "Dom: Kamery", "Dom: Pogoda", "Przegląd"])
        self.shot("staly_widok_wybor")
        pick.select_option("Dom: Kamery")
        inside = fixed.frame_locator("iframe")
        inside.get_by_text("Kamera na dachu").wait_for()
        inside.get_by_text("Pasek").wait_for(state="hidden")
        inside.get_by_text("Menu").first.wait_for(state="hidden")
        self.assertEqual(fixed.locator("h2").text_content(), "📌 Dom: Kamery")
        self.assertEqual(page.locator("textarea:visible").count(), 1)
        self.shot("staly_widok")
        # Cudzy adres w pamięci przeglądarki jest pomijany
        for bad in ("https://example.org/", "//example.org/x", "javascript:alert(1)"):
            page.evaluate("v => localStorage.setItem('mesh-radio-chat-stala', JSON.stringify({ view: v }))", bad)
            page.reload()
            page.locator("aside .item").first.wait_for()
            self.assertFalse(fixed.is_visible())

    def test_fixed_from_settings(self):
        """„Mój czat → Panel z prawej”: widok od razu, bez przypinania rozmowy, i z powrotem na „Nic”."""
        self.open(width=1940, height=960)
        page, fixed, prefs = self.page, self.page.locator(".fixed"), self.page.locator(".prefs")
        mine = page.get_by_role("button", name="Mój czat", exact=True)
        page.route("**/dom/kamery", lambda route: route.fulfill(content_type="text/html", body="Kamera na dachu"))
        mine.click()
        self.section("Panel z prawej")
        self.assertEqual(prefs.get_by_role("button", name="Nic", exact=True).get_attribute("aria-pressed"), "true")
        prefs.get_by_role("button", name="Widok z Home Assistanta").click()
        pick = prefs.get_by_label("Który widok")
        pick.locator("option", has_text="Kamery").wait_for(state="attached")
        self.shot("panel_z_prawej_ustawienia")
        pick.select_option("Dom: Kamery")
        prefs.locator(".secs>button small", has_text="Dom: Kamery").wait_for()
        mine.click()
        fixed.frame_locator("iframe").get_by_text("Kamera na dachu").wait_for()
        mine.click()
        prefs.get_by_role("button", name="Rozmowa", exact=True).click()
        prefs.get_by_label("Która rozmowa").select_option("Rodzina")
        mine.click()
        self.assertEqual(fixed.locator("textarea").get_attribute("placeholder"), "Napisz: Rodzina")
        self.assertEqual(page.locator("textarea:visible").count(), 2)
        mine.click()
        prefs.get_by_role("button", name="Nic", exact=True).click()
        mine.click()
        self.assertFalse(fixed.is_visible())
        self.assertIsNone(page.evaluate("localStorage.getItem('mesh-radio-chat-stala')"))
        # Na mniejszym ekranie ustawienie jest, z wyjaśnieniem
        self.open()
        self.page.get_by_role("button", name="Mój czat", exact=True).click()
        self.section("Panel z prawej")
        self.page.get_by_text("Teraz okno jest za wąskie.").wait_for()

    def test_help_sign_in_frame(self):
        """„?” stoi w pasku tytułu, także gdy pod kartą jest coś innego niż druga karta."""
        for width in (1280, 390):
            self.open(width=width)
            self.page.get_by_role("tab", name="Ustawienia").click()
            self.section("Integracja")
            title, sign = self.page.get_by_role("heading", name="Kopia ustawień"), self.page.locator(".askrow>button:visible")
            sign.wait_for()
            self.page.wait_for_timeout(200)
            head, box, card = title.bounding_box(), sign.bounding_box(), title.locator("xpath=..").bounding_box()
            self.assertLess(abs(head["y"] + head["height"] / 2 - box["y"] - box["height"] / 2), 3)
            self.assertLess(box["x"] + box["width"], card["x"] + card["width"] - 4)
            self.shot(f"znak_pomocy_{width}")

    def test_frame_fades(self):
        """Ramka nowej wiadomości gaśnie po przeczytaniu, a niższe czekają."""
        self.open("zalegle")
        page = self.page
        self.item("#okolica").click()
        page.locator(".msg.new").first.wait_for()
        before = page.locator(".msg.new").count()
        page.wait_for_timeout(2600)
        after = page.locator(".msg.new").count()
        self.assertTrue(0 < after < before, (before, after))
        page.locator(".day.fresh").wait_for()
        page.get_by_role("button", name="↓ Najnowsze").click()
        page.wait_for_timeout(2600)
        self.assertEqual(page.locator(".msg.new").count(), 0)
        page.locator(".day.fresh").wait_for(state="attached")

    def test_about_me(self):
        """Nazwa przekaźnika i własne słowo: znaczek na liście, podświetlenie, spis podobnych znaków."""
        self.open()
        page = self.page
        self.item("#okolica").locator(".badge.at").wait_for()
        page.get_by_role("button", name="Mój czat").click()
        self.section("Powiadomienia i dźwięk")
        box = page.locator(".st-box", has_text="Gdy ktoś o mnie napisze")
        self.assertEqual(box.locator(".auto").all_text_contents(), ["WEZEL", "Przekaźnik 1"])
        box.get_by_role("textbox").fill("sq")
        box.get_by_role("button", name="Dodaj").click()
        box.locator("text=co najmniej 3 znaki").wait_for()
        box.get_by_role("textbox").fill("sq3i")
        box.get_by_role("button", name="Dodaj").click()
        box.locator("text=(1 z 10)").wait_for()
        self.assertEqual(self.calls("prefs")[-1]["prefs"], {"words": ["sq3i"]})
        box.get_by_role("button", name="Spis podobnych znaków").click()
        box.locator(".tip", has_text="SP3O = SP30 = SP3Ø").wait_for()
        self.shot("o_mnie")
        box.get_by_role("button", name="Zamknij").click()
        self.assertEqual(box.locator(".tip").count(), 0)
        box.get_by_role("button", name="Spis podobnych znaków").hover()
        box.locator(".tip").wait_for()
        page.mouse.move(5, 5)
        box.locator(".tip").wait_for(state="detached")
        page.get_by_role("button", name="Mój czat").click()
        self.item("#okolica").click()
        page.locator(".msg.about mark", has_text="WEZEL").wait_for()
        page.evaluate("""window.hass.add('mc:c:#okolica', { i: 'n1', t: Date.now() / 1000, s: 'Ola', h: 1,
          m: 'Czy SQ31-ANA działa? https://example.org/sq3i' })""")
        row = page.locator(".msg", has_text="działa?")
        row.locator("mark").wait_for()
        self.assertEqual(row.locator("mark").all_text_contents(), ["SQ31"])
        self.assertEqual(row.locator("a").text_content(), "https://example.org/sq3i")
        page.evaluate("""window.hass.add('mc:c:#okolica', { i: 'n2', t: Date.now() / 1000, s: 'WEZEL', o: true, u: 'ala', m: 'moje sq3i' })""")
        page.locator(".msg", has_text="moje sq3i").wait_for()
        self.assertEqual(page.locator(".msg", has_text="moje sq3i").locator("mark").count(), 0)
        self.shot("o_mnie_rozmowa")

    def test_similar_signs(self):
        """Te same przykłady sprawdza serwer."""
        cases = json.loads((Path(__file__).parent / "wzmianka.json").read_text())
        self.open()
        wrong = self.page.evaluate(
            """async (cases) => {
              const { marks } = await import('/custom_components/mesh_radio_chat/frontend/wzmianka.js?v=t'), wrong = [];
              for (const [kind, similar, key] of [['words', true, 'words'], ['names', true, 'names'], ['plain', false, 'words']])
                for (const [word, text, expected] of cases[kind]) {
                  const [spot] = marks(text, { [key]: [word], similar }), got = spot ? text.slice(...spot) : null;
                  if (got !== expected) wrong.push([word, text, got]);
                }
              return wrong; }""",
            cases,
        )
        self.assertEqual(wrong, [])

    def test_all_conversations(self):
        """Tabela rozmów na szerokim i wąskim ekranie oraz zbiorczy przełącznik prywatnych."""
        for width in (1560, 1280, 390):
            self.open(width=width)
            page = self.page
            if width == 390:
                self.item("Rodzina").click()
            page.get_by_role("button", name="Mój czat").click()
            self.section("Rozmowy")
            self.assertEqual(page.locator(".talks .now b").text_content(), "Rodzina" if width == 390 else page.locator(".head h2").text_content())
            self.assertEqual(page.locator(".talks .say span").first.is_visible(), width < 1560)
            page.locator(".talks").scroll_into_view_if_needed()
            self.shot(f"tabela_rozmow_{width}")
            page.locator(".talks").get_by_role("group", name="#emergency").get_by_role("checkbox", name="Powiadomienia na telefon").uncheck()
            page.wait_for_timeout(80)
            self.assertFalse(self.calls("prefs")[-1]["prefs"]["notify"]["alarm"])
            page.locator(".talks").get_by_role("group", name="Kolega").get_by_role("checkbox", name="Powiadomienia na telefon").uncheck()
            page.wait_for_timeout(80)
            self.assertEqual(self.calls("prefs")[-1]["prefs"]["notify"]["convs"], {"mc:d:abcdefabcdef": False})
            self.section("Powiadomienia i dźwięk")
            self.assertEqual(page.get_by_role("checkbox", name="Kanał alarmowy").count(), 0)
            page.get_by_role("button", name="włączone 0 z 1").click()
            page.locator(".tip").get_by_role("checkbox", name="Kolega").check()
            page.get_by_role("button", name="włączone 1 z 1").wait_for()
            self.shot(f"powiadomienia_{width}")
            page.get_by_role("checkbox", name="Wiadomości prywatne").uncheck()
            page.wait_for_timeout(80)
            change = self.calls("prefs")[-1]["prefs"]["notify"]
            self.assertEqual((change["direct"], change["convs"]), (False, {}))
            if width != 390:
                page.close()

    def test_hiding_accounts(self):
        self.open()
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.page.get_by_role("button", name="Tablet", exact=True).click()
        self.page.get_by_role("button", name="Ukryj to konto na liście").click()
        self.page.get_by_role("button", name="Pokaż ukryte (1)").wait_for()
        self.assertEqual(self.page.get_by_role("button", name="Tablet", exact=True).count(), 0)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"hidden_accounts": ["tablet"]})
        self.shot("ukryte")
        self.page.get_by_role("button", name="Pokaż ukryte (1)").click()
        self.page.get_by_role("button", name="Tablet", exact=True).click()
        self.page.get_by_role("button", name="Pokazuj to konto na liście").click()
        self.page.wait_for_timeout(100)
        self.assertEqual(self.calls("settings")[-1]["settings"], {"hidden_accounts": []})

    def test_household_member(self):
        self.open("domownik", 390, 844)
        self.assertEqual(self.page.locator("aside .item .top b").all_text_contents(), ["Rodzina"])
        self.assertEqual(self.page.get_by_role("tab").count(), 0)
        self.assertEqual(self.page.locator("text=Nowa rozmowa").count(), 0)
        self.item("Rodzina").click()
        self.page.locator("textarea").fill("hej")
        self.assertIn("8 / 153", self.page.locator(".count").text_content())
        self.assertIn("Ala:", self.page.locator(".under").text_content())
        self.assertEqual(self.page.locator("text=Usuń").count(), 0)
        self.shot("domownik")
        self.page.go_back()
        self.assertTrue(self.item("Rodzina").is_visible())

    def test_phone(self):
        self.open("", 390, 844)
        self.shot("telefon")
        self.assertFalse(self.page.locator("textarea").is_visible())
        self.assertEqual(self.calls("read"), [])
        self.item("#okolica").click()
        self.page.locator("textarea").wait_for()
        self.shot("telefon_rozmowa")
        self.page.get_by_role("button", name="Wróć do listy").click()
        self.assertTrue(self.item("Rodzina").is_visible())
        self.page.get_by_role("tab", name="Ustawienia").click()
        self.section("Rozmowy")
        self.page.get_by_label("Kanał alarmowy").wait_for()
        self.shot("telefon_ustawienia")

    def test_empty_and_english(self):
        self.open("pusty&domownik&jezyk=en")
        self.assertGreaterEqual(self.page.locator("text=You have no access to any channel yet").count(), 1)

    def test_cards_before_start(self):
        self.open("karty&start", 1280, 500)
        first = self.page.locator("mesh-radio-chat-conversation-card")
        first.locator("text=Trwa uruchamianie Home Assistant").wait_for()
        self.shot("karty-start")
        state = "(change) => document.querySelectorAll('.karty > *').forEach((card) => { card.hass = window.hass = Object.assign(window.hass, { config: { ...hass.config, ...change } }); })"
        self.page.evaluate(state, {"state": "RUNNING"})
        first.locator("text=Integracja się nie wczytała").wait_for()
        self.page.evaluate(state, {"components": ["mesh_radio_chat"]})
        self.page.locator("text=Siła odbioru").wait_for()
        self.assertEqual(self.page.locator("text=Trwa uruchamianie").count(), 0)
        self.assertTrue(self.page.locator("mesh-radio-chat-new-card").is_visible())

    def test_cards(self):
        self.open("karty", 1280, 700)
        self.page.locator("text=Siła odbioru").wait_for()
        self.shot("karty")
        self.assertIn("nowe", self.page.locator("mesh-radio-chat-new-card .badge").text_content())
        card = self.page.locator("mesh-radio-chat-new-card")
        self.assertGreater(card.locator(".chips .chip").count(), 0)
        self.assertEqual(card.locator("text=Ostatnie wiadomości").count(), 1)
        self.assertEqual(self.page.locator("mesh-radio-chat-conversation").count(), 1)
        self.page.locator("mesh-radio-chat-conversation-card textarea").fill("z karty")
        self.page.evaluate("hass.add('mc:c:Rodzina', hass.message(0, 'Ktoś', 'Nowa na karcie'))")
        self.page.locator(".bubble", has_text="Nowa na karcie").wait_for()
        self.assertEqual(self.page.locator("textarea").input_value(), "z karty")
        self.page.evaluate("hass.callWS({ type: 'x/read' })")
        self.page.wait_for_timeout(100)
        self.page.evaluate(
            "hass.callWS({ type: 'x/prefs', prefs: { modes: Object.fromEntries(['#emergency'].map(n => ['mc:c:' + n, 'muted'])) } })"
        )
        self.page.wait_for_timeout(100)
        self.assertFalse(self.page.locator("mesh-radio-chat-new-card").is_visible())
        # Bez nowych: karta zostaje i mówi, co śledzi, ale nie zdradza prywatnych rozmów
        card.evaluate("(node) => node.setConfig({ ...node._config, empty: 'text' })")
        self.assertIn("Brak nowych wiadomości", card.locator(".title").text_content())
        watched = card.locator("p.muted").first.text_content()
        self.assertIn("Rodzina", watched)
        self.assertIn("rozmowy prywatne", watched)
        self.assertNotIn("Kolega", watched)
        self.shot("karta_bez_nowych")

    def test_full_card(self):
        """Tablet: dotknięcie alarmu otwiera właściwy kanał, potem karta wraca do Rodziny."""
        self.open("cala&kuchnia&domownik", 1280, 740)
        self.page.clock.install()
        news = self.page.locator("mesh-radio-chat-new-card")
        news.locator(".alarm").click()
        full = self.page.locator("mesh-radio-chat-full-card")
        full.locator("h2", has_text="#emergency").wait_for()
        full.locator(".bubble", has_text="To tylko próba łączności").wait_for()
        self.assertEqual(self.page.evaluate("location.pathname + location.hash"), "/tablet/czat")
        self.assertIn({"conv": "mc:c:#emergency"}, [{"conv": c.get("conv")} for c in self.calls("read")])
        self.shot("cala_emergency")
        # Do czytania: bez pola i bez nagłówka z zakładkami
        self.assertFalse(full.locator("textarea").is_visible())
        self.assertFalse(full.locator("header").is_visible())
        self.assertFalse(full.locator("input[type=search]").first.is_visible())
        box = full.locator("ha-card").bounding_box()
        self.assertAlmostEqual(box["y"] + box["height"], 740, delta=3)
        # Każde dotknięcie liczy czas od nowa
        self.page.clock.run_for(100_000)
        full.locator(".bubble").first.click()
        self.page.clock.run_for(100_000)
        self.assertIn("#emergency", full.locator("h2").text_content())
        self.page.clock.run_for(30_000)
        self.assertEqual(full.locator("h2").text_content(), "Rodzina")
        self.assertTrue(full.locator("textarea").is_visible())
        self.shot("cala")
        full.locator("textarea").fill("Obiad")
        full.locator(".item", has_text="#emergency").click()
        self.assertEqual(self.page.evaluate("location.pathname"), "/tablet/czat")
        # Wyjście na inną zakładkę i powrót: znów Rodzina, z niedokończonym tekstem
        leave = "(path) => { history.pushState(null, '', path); dispatchEvent(new CustomEvent('location-changed')); }"
        self.page.evaluate(leave, "/tablet/kuchnia")
        self.assertEqual(full.count(), 0)
        self.page.evaluate(leave, "/tablet/czat")
        self.assertEqual(full.locator("h2").text_content(), "Rodzina")
        self.assertEqual(full.locator("textarea").input_value(), "Obiad")

    def test_full_card_narrow(self):
        """Wąska karta: najpierw lista, potem rozmowa z powrotem, bez zmiany adresu."""
        self.open("cala&kuchnia&domownik", 390, 800)
        self.page.evaluate(
            "history.pushState(null, '', '/tablet/czat'); dispatchEvent(new CustomEvent('location-changed'))"
        )
        full = self.page.locator("mesh-radio-chat-full-card")
        full.locator(".item", has_text="Rodzina").click()
        full.locator("textarea").wait_for()
        self.shot("cala_telefon")
        full.get_by_role("button", name="Wróć do listy").click()
        self.assertTrue(full.locator(".item", has_text="#emergency").is_visible())
        self.assertFalse(full.locator("textarea").is_visible())

    def test_route_and_distance(self):
        """Odległość przy wiadomości, mapa trasy, rekordy i przewijanie po rozwinięciu."""
        self.open()
        self.item("Kolega").click()
        self.page.locator(".meta", has_text="ponad 86 km").wait_for()
        self.page.locator("button.link", has_text="3 hopy").click()
        self.page.locator("text=Odległość: co najmniej 86 km trasą").wait_for()
        below = "() => { const c = document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelector('mesh-radio-chat-conversation').shadowRoot; return c.querySelector('.msg:last-child').getBoundingClientRect().bottom - c.querySelector('.list').getBoundingClientRect().bottom; }"
        self.assertLessEqual(self.page.evaluate(below), 1)
        self.page.locator("text=Pokaż na mapie").click()
        self.page.locator("dialog >> text=położenie nieznane").first.wait_for()
        self.assertEqual(self.page.locator("dialog line[stroke-dasharray]").count(), 1)
        self.assertEqual(self.page.locator("dialog circle").count(), 4)
        self.assertEqual(self.page.locator("dialog .arrow").count(), 3)
        self.assertEqual(self.page.locator("dialog img").count(), 0)
        self.shot("trasa")
        # Podkład bierze z Home Assistanta, a w starszym zostaje sama linia
        self.page.locator("dialog .sw").evaluate("(node) => node.click()")
        self.page.locator("dialog img").first.wait_for(state="attached")
        self.assertIn("/api/map_tiles/raster/", self.page.locator("dialog img").first.get_attribute("src"))
        self.page.locator("dialog >> text=OpenStreetMap").first.wait_for()
        self.page.locator("dialog button", has_text="+").click()
        self.page.keyboard.press("Escape")
        self.page.wait_for_function(
            "() => !document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelector('mesh-radio-chat-conversation').shadowRoot.querySelector('mesh-radio-chat-route')"
        )
        self.page.wait_for_timeout(200)
        self.assertTrue(self.page.locator("text=Pokaż na mapie").is_visible())  # szczegóły zostają rozwinięte
        self.page.evaluate("hass.callWS({ type: 'x/prefs', prefs: { distance: false } })")
        self.page.wait_for_timeout(100)
        self.assertEqual(self.page.locator(".meta", has_text="ponad 86 km").count(), 0)
        self.page.evaluate("hass.oldMaps = true")
        self.page.locator("text=Pokaż na mapie").click()
        self.page.locator("dialog >> text=wymaga Home Assistanta 2026.9").wait_for()
        self.assertEqual(self.page.locator("dialog img").count(), 0)
        self.page.keyboard.press("Escape")
        self.page.locator("nav button", has_text="Węzły").click()
        self.page.locator(".subs button", has_text="Ruch w sieci").click()
        self.section("Rekordy zasięgu")
        best = self.page.locator(".top", has_text="W ogóle")
        self.assertEqual(best.locator("li").count(), 5)
        self.assertIn("143 km, Wędrowiec", best.locator("li").first.text_content())
        self.assertIn("jeszcze nic", self.page.locator(".top", has_text="Dziś").text_content())
        self.shot("rekordy")
        self.page.locator(".chip", has_text="#test").click()
        self.assertEqual(self.calls("settings")[-1], {"settings": {"records_skip": ["mc:c:#test"]}})

    def test_where_is_sender(self):
        """Położenie z advertu, przybliżenie z pierwszego przekaźnika albo brak przycisku."""
        self.open()
        page = self.page
        self.item("#okolica").click()
        who, menu = page.locator(".who").first, page.locator(".person")
        who.click()
        button = menu.get_by_role("button", name="Pokaż na mapie (przybliżone)")
        button.wait_for()
        self.shot("menu_osoby")
        button.click()
        page.locator("dialog >> text=W zasięgu przekaźnika Las, ok. 68 km od Twojego węzła.").wait_for()
        self.assertEqual((page.locator("dialog circle").count(), page.locator("dialog line").count()), (2, 0))
        self.shot("gdzie_osoba")
        page.keyboard.press("Escape")
        for where, count in (("{ kind: 'exact', name: 'Kominiarz', place: [50.2, 19.6], km: 28.4 }", 1), ("null", 0)):
            page.evaluate(f"window.whereIs = {where}")
            who.click()
            menu.wait_for(state="detached")
            who.click()
            menu.locator("text=Wczytuję").wait_for(state="detached")
            page.wait_for_timeout(150)
            self.assertEqual(menu.get_by_role("button", name="Pokaż na mapie", exact=True).count(), count)

    def test_back_closes_map(self):
        """Na telefonie „wstecz” zamyka mapę, a dopiero następne wraca do listy."""
        self.open("", 390, 844)
        page, dialog = self.page, self.page.locator("dialog")
        talk, listed = page.locator("mesh-radio-chat-conversation textarea"), self.item("Kolega")

        def show():
            listed.click()
            page.locator("button.link", has_text="3 hopy").wait_for()
            if not page.locator("text=Pokaż na mapie").count():  # rozwinięcie zostaje po powrocie
                page.locator("button.link", has_text="3 hopy").click()
            page.locator("text=Pokaż na mapie").click()
            dialog.wait_for()

        show()
        page.go_back()
        dialog.wait_for(state="detached")
        self.assertTrue(talk.is_visible())
        page.go_back()
        listed.wait_for()
        # Po „Zamknij” i dotknięciu obok nie zostaje pusty krok
        for close in (
            lambda: page.locator("dialog button", has_text="Zamknij").click(),
            lambda: page.mouse.click(195, 4),
        ):
            show()
            close()
            dialog.wait_for(state="detached")
            page.wait_for_timeout(200)
            self.assertTrue(talk.is_visible())
            page.go_back()
            listed.wait_for()
        # Rozmowa znika z innego powodu: niewidoczne okno nie może blokować strony
        show()
        page.evaluate("document.querySelector('mesh-radio-chat-panel')._show(null)")
        dialog.wait_for(state="detached")
        page.wait_for_timeout(200)
        talk.fill("działa")
        page.locator(".back").click()
        listed.click()
        self.assertTrue(talk.is_visible())
        # Mapa sieci ma to samo okno
        page.go_back()
        page.locator("nav button", has_text="Przekaźniki").click()
        page.locator("button", has_text="Baza").first.click()
        self.section("Mapa sieci")
        self.button_full()
        page.locator("dialog .dot").first.wait_for()
        page.go_back()
        dialog.wait_for(state="detached")
        self.assertTrue(page.locator(".inline .dot").first.is_visible())

    def test_backup_reminder(self):
        """Kropka przy zakładce, czerwony napis, wyłącznik i potwierdzenie kopii."""
        self.open()
        page, dots = self.page, self.page.locator("nav .todo")
        self.assertEqual(dots.count(), 2)
        page.locator("nav button", has_text="Węzły").click()
        self.section("Kopia węzła")
        text = page.locator("p.state")
        text.wait_for()
        self.assertIn("nie ma kanału #krakow. Zmiany od tego dnia: moc. Zrób nową.", text.text_content())
        self.assertIn("error", text.get_attribute("class"))
        page.locator("text=Osoby dodane po kopii: Kolega, Wędrowiec").wait_for()
        page.locator("summary", has_text="Jak zrobić kopię").click()
        page.locator("text=Export Settings").wait_for()
        self.shot("kopia")
        page.locator("label", has_text="Przypominaj o kopii").locator("input").click()
        page.locator("p.state.muted").wait_for()
        self.assertEqual(dots.count(), 1)
        page.locator("label", has_text="Przypominaj o kopii").locator("input").click()
        page.locator("p.state.error").wait_for()
        page.locator("button", has_text="Zrobiłem kopię dzisiaj").click()
        self.assertEqual([call["action"] for call in self.calls("backup") if call["action"] == "done"], [])
        page.locator("button", has_text="Na pewno mam ją zapisaną?").click()
        page.locator("p.state", has_text="aktualna").wait_for()
        self.assertEqual(dots.count(), 1)
        page.locator("nav button", has_text="Przekaźniki").click()
        self.section("Kopia klucza")
        page.locator("text=Nie masz zapisanego klucza prywatnego.").wait_for()
        self.shot("kopia-klucza")
        page.locator("button", has_text="Mam zapisany klucz").click()
        page.locator("button", has_text="Na pewno jest zapisany?").click()
        page.locator("text=Klucz prywatny zapisany").wait_for()
        self.assertEqual(dots.count(), 0)

    def test_network_map(self):
        """Mapa sieci: kolory, szczegóły po dotknięciu, trasy, milczące i pilnowanie."""
        self.open()
        self.page.locator("nav button", has_text="Przekaźniki").click()
        self.page.locator("button", has_text="Baza").first.click()
        self.section("Mapa sieci")
        self.page.locator(".inline .dot").nth(6).wait_for()
        self.shot("siec-dzial")
        self.button_full()
        dots = self.page.locator("dialog .dot")
        dots.nth(6).wait_for()
        colors = dots.evaluate_all("(list) => list.map((dot) => dot.getAttribute('fill')).sort()")
        self.assertEqual(colors, ["#1e88e5", "#43a047", "#43a047", "#9e9e9e", "#e53935", "#fb8c00", "#fbc02d"])
        self.page.locator("dialog >> text=Przekaźniki na mapie: 7. Bez pewnego położenia: 3.").wait_for()
        # Przekaźnik za ścianą nie chowa się pod znacznikiem węzła
        gap = """() => { const map = document.querySelector("mesh-radio-chat-panel"); const find = (root, sel) => { for (const node of root.querySelectorAll("*")) { if (node.matches(sel)) return node; const found = node.shadowRoot && find(node.shadowRoot, sel); if (found) return found; } };
          const dot = find(map.shadowRoot, "dialog [data-key=ab7700000000] .dot"), me = find(map.shadowRoot, "dialog svg rect");
          return Math.hypot(dot.getAttribute("cx") - me.getAttribute("x") - 9, dot.getAttribute("cy") - me.getAttribute("y") - 9); }"""
        self.assertAlmostEqual(self.page.evaluate(gap), 26, 0)
        dots.nth(5).click(force=True)
        self.page.locator("dialog .about b").wait_for()
        self.page.locator("dialog [data-key='bb2200000000']").focus()
        self.page.keyboard.press("Enter")
        self.page.locator("dialog .about b", has_text="Komin").wait_for()
        self.page.locator("dialog .about", has_text="(średnio").wait_for()
        self.page.locator("dialog .about", has_text="14 km od Twojego węzła").wait_for()
        self.shot("siec")
        self.page.locator("dialog .about button", has_text="Pilnuj").click()
        self.page.locator("dialog .about button", has_text="Nie pilnuj").wait_for()
        self.assertEqual(self.calls("settings")[-1], {"settings": {"watch": {"bb2200000000": 26}}})
        self.assertEqual(self.page.locator("dialog .link").count(), 0)
        self.page.locator("dialog label", has_text="Pokaż trasy").locator("input").evaluate("(node) => node.click()")
        self.assertEqual(self.page.locator("dialog .link").count(), 3)
        self.page.locator("dialog label", has_text="Ukryj milczące").locator("input").evaluate("(node) => node.click()")
        self.assertEqual(dots.count(), 6)
        self.page.locator("dialog button", has_text="⤢").click()
        self.shot("siec-trasy")
        self.page.locator("dialog button", has_text="Zamknij").click()
        self.page.locator("dialog").wait_for(state="detached")

    def _traffic(self, query="", *size):
        self.open(query, *size)
        self.page.locator("nav button", has_text="Węzły").click()
        self.page.locator(".subs button", has_text="Ruch w sieci").click()

    def card(self, title):
        """Dział „Ruchu w sieci”, od razu otwarty, jeśli jest na liście."""
        if self.page.locator(".secs>button:visible", has_text=title).count():
            self.section(title)
        return self.page.locator(
            "mesh-radio-chat-traffic section.card", has=self.page.locator(f"h2:text-is('{title}')")
        )

    def test_traffic(self):
        """Ruch w sieci: tłok, rankingi, podgląd, wskazówki i powiadomienie."""
        self._traffic()
        self.page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        self.card("Czy jest tłok").locator("b:text-is('Spokojnie')").wait_for()
        self.assertEqual(self.card("Czy jest tłok").locator(".hours i").count(), 24)
        self.card("Czy jest tłok").locator("text=Zwykle najspokojniej").wait_for()
        self.card("Co zajmuje eter").locator("text=powtórki: 30%").wait_for()
        ranks = self.card("Rankingi")
        ranks.get_by_role("button", name="Tydzień", exact=True).click()
        ranks.locator(".rank", has_text="Wieża Północ").locator("text=23% · 48 min").wait_for()
        ranks.locator("text=razem przez 3,5 godz. w ciągu").wait_for()
        ranks.locator("text=prawdopodobnie Kolega").wait_for()
        ranks.locator("text=Kolega lub Wędrowiec").wait_for()
        ranks.locator("text=jeden z 5 (c1)").wait_for()
        choose = ranks.locator("select").first
        for value, text in {
            "advert": "co ok. 59 min",
            "channel": "bez klucza (4c)",
            "way": "okolice Las Południe → Komin",
            "again": "Kanał #okolica: Ola",
            "talk": "Ola",
        }.items():
            choose.select_option(value)
            ranks.locator(".rank", has_text=text).first.wait_for()
        ranks.get_by_role("button", name="Doba", exact=True).click()
        ranks.locator("text=Jeszcze nic się nie zebrało.").wait_for()
        ranks.get_by_role("button", name="Miesiąc", exact=True).click()
        choose.select_option("air")
        ranks.locator(".rank", has_text="Wieża Północ").locator("text=2,5 godz.").wait_for()
        live = self.card("Na żywo")
        self.assertEqual(live.locator(".live").count(), 5)
        live.locator("text=Prywatna, od: prawdopodobnie Kolega, do: nieznany (ee)").wait_for()
        live.locator(".live", has_text="Kanał bez klucza (4c)").filter(has_text="Las Południe → (−9 dB) Ty").wait_for()
        live.locator("button", has_text="Ogłoszenia").click()
        self.assertEqual(live.locator(".live").count(), 1)
        live.locator("text=Urządzenie mówi „jestem tu”").wait_for()
        live.locator("button", has_text="Zatrzymaj").click()
        live.locator("button", has_text="Wznów").wait_for()
        check = self.card("Warto sprawdzić")
        check.locator("text=Źle ustawione zegary: 9").wait_for()
        clocks = check.locator(".st-box", has_text="Źle ustawione zegary")
        self.assertEqual(clocks.locator(".note2").count(), 5)
        clocks.get_by_role("button", name="Pokaż wszystkie (9)").click()
        self.assertEqual(clocks.locator(".note2").count(), 9)
        clocks.locator(f"text=zegar wyzerowany, prawdopodobnie restart {SIX_DAYS_AGO}").wait_for()
        words = self.page.evaluate("""async () => {
            const { startText } = await import('/custom_components/mesh_radio_chat/frontend/zegar.js?v=t'), midnight = new Date();
            midnight.setHours(0, 0, 0, 0);
            const since = (Date.now() - midnight) / 1000;
            return [startText(since - 1), startText(since + 3600), startText(500 * 86400)];
        }""")
        self.assertRegex(words[0], r"^dziś ok\. 00:0\d$")
        self.assertEqual(words[1], "wczoraj ok. 23:00")
        self.assertRegex(words[2], r"^\d\d\.\d\d\.20\d\d$")
        check.locator("text=Zamilkli: 0").wait_for()
        check.locator("text=spieszy o 2 dni").wait_for()
        check.locator("text=spóźnia się o 15 min").wait_for()
        check.locator("text=A4B1").wait_for()
        self.assertFalse(self.card("Dwa węzły").is_visible())
        self.shot("ruch")
        self.card("Czy jest tłok").locator("input.sw").click()
        self.assertEqual(self.calls("settings")[-1], {"settings": {"traffic_notify": True}})

    def test_traffic_two_nodes_and_phone(self):
        """Na telefonie mieści się wszystko, a przy dwóch węzłach jest porównanie."""
        self._traffic("dwa", 390, 844)
        self.page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        self.card("Dwa węzły").locator("text=42% wspólnych pakietów").wait_for()
        self.shot("ruch-telefon")
        # Rekordy ma każdy węzeł osobno
        self.section("Rekordy zasięgu")
        self.page.locator("text=Każdy węzeł ma własne rekordy").wait_for()
        self.page.locator(".tile", has_text="DZIALKA").click()
        self.page.wait_for_timeout(300)
        self.assertEqual([call["node"] for call in self.calls("records")], ["aaaaaa", "bbbbbb"])

    def test_traffic_chart(self):
        """Doba, tydzień i miesiąc na obu wykresach."""
        self._traffic()
        self.page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        kinds = self.card("Co zajmuje eter")
        for name, count in (("Doba", 24), ("Miesiąc", 30), ("Tydzień", 7)):
            kinds.get_by_role("button", name=name, exact=True).click()
            self.assertEqual(kinds.locator(".hours i").count(), count)
        self.assertIn("Kanały 29%", kinds.locator(".hours i").last.get_attribute("title"))
        self.assertEqual(kinds.locator(".hours i").last.locator("u").count(), 5)
        kinds.locator("text=zwykle automat").wait_for()
        self.assertEqual(self.card("Czy jest tłok").locator(".hours i").count(), 24)
        card = self.card("Czy jest tłok")
        for name, count in (("Tydzień", 7), ("Miesiąc", 30), ("Doba", 24)):
            card.get_by_role("button", name=name, exact=True).click()
            self.assertEqual(card.locator(".hours i").count(), count)
            if name == "Tydzień":
                self.assertIn("średnio", card.locator(".hours i").last.get_attribute("title"))
                self.assertIn("brak danych", card.locator(".hours i").first.get_attribute("title"))
                self.shot("ruch-tydzien")

    def test_traffic_one_relay(self):
        """Własny przekaźnik ma liczniki, cudzy tylko to, co słychać."""
        self._traffic()
        page = self.page
        page.get_by_role("button", name="Przekaźnik 1", exact=True).click()
        card = self.card("Przekaźnik 1")
        card.locator("text=1240 (15,1%)").or_(card.locator("text=1\u00a0240 (15,1%)")).first.wait_for()
        for text in ("wprost od nadawcy", "Twojemu węzłowi", "co ok. 12 godz.", "spóźnia się o 3 min"):
            card.locator(f"text={text}").first.wait_for()
        self.assertFalse(self.card("Rankingi").is_visible())
        card.get_by_role("button", name="Odczytaj").click()
        card.locator("text=odczytano").wait_for()
        self.assertEqual(self.calls("relay")[-1]["action"], "status")
        self.shot("ruch-przekaznik")
        self.section("Odtwórz")
        page.locator("button", has_text="Pokaż mapę ruchu").click()
        page.locator("dialog .dot").first.wait_for()
        self.assertEqual(self.calls("traffic_replay")[-1]["key"], "000000000000")
        page.locator("dialog button", has_text="Zamknij").click()
        page.get_by_label("Znajdź inny przekaźnik").fill("kom")
        page.get_by_role("button", name="Komin", exact=True).click()
        card = self.card("Komin")
        card.locator("text=nie usłyszał żadnego pakietu").wait_for()
        card.locator("text=Dolina").wait_for()
        self.assertEqual(card.get_by_role("button", name="Odczytaj").count(), 0)
        page.get_by_role("button", name="Cała sieć").click()
        page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        self.card("Rankingi").wait_for()

    def test_traffic_for_admins(self):
        """Raport do skopiowania i krótka wiadomość, która tylko trafia do pola."""
        self._traffic()
        page = self.page
        page.evaluate("Object.defineProperty(navigator, 'clipboard', { value: undefined })")
        page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        self.section("Warto sprawdzić")
        self.page.locator("h2", has_text="Dla opiekunów przekaźników").wait_for()
        page.get_by_role("button", name="Kopiuj raport dla adminów").click()
        report = page.get_by_label("Kopiuj raport dla adminów").last.input_value()
        for text in (
            f"Las Południe (EE55): zegar wyzerowany, prawdopodobnie restart {SIX_DAYS_AGO}",
            "Komin (BB22): spieszy o 2 dni",
            "A4B1: Komin, Dolina",
            "Las (7C01): co ok. 2 godz.",
        ):
            self.assertIn(text, report)
        self.assertNotIn("Telefon Oli", report)
        choose = page.get_by_label("Rozmowa na krótką wiadomość")
        names = choose.locator("option").all_text_contents()
        self.assertNotIn("Public", names)
        choose.select_option(label="#test")
        page.get_by_role("button", name="Przygotuj krótką wiadomość").click()
        field = page.locator("mesh-radio-chat-conversation textarea")
        field.wait_for()
        self.assertEqual(
            field.input_value(),
            "Zegary do ustawienia: Las Południe (wyzerowany), Komin +2 dni, Szopa −15 min. Ten sam kod: Komin/Dolina (A4B1).",
        )
        self.assertEqual(self.calls("send"), [])

    def test_traffic_empty(self):
        self._traffic("pusta")
        self.page.locator("text=Węzeł nie usłyszał jeszcze żadnego pakietu").wait_for()
        self.assertFalse(self.page.locator("h2:text-is('Rankingi')").is_visible())

    def test_traffic_replay(self):
        """Odtwarzanie godziny na mapie."""
        self._traffic()
        self.page.locator(".secs>button:visible", has_text="Rankingi").wait_for()
        self.section("Odtwórz")
        self.page.locator("button", has_text="Pokaż mapę ruchu").click()
        self.page.locator("dialog .dot").nth(1).wait_for()
        bar = self.page.locator("dialog input[type=range]")
        bar.fill("50")
        self.page.locator("dialog >> text=Pakiety: 2 / 3").wait_for()
        self.assertEqual(self.page.locator("dialog .hop").count(), 3)
        self.shot("odtwarzanie")
        self.page.locator("dialog button", has_text="Odtwarzaj").click()
        self.page.locator("dialog button", has_text="Zatrzymaj").click()
        self.assertGreater(int(bar.input_value()), 40)
        hours = self.page.locator("dialog select")
        if hours.locator("option").count() > 2:
            hours.select_option(index=2)
            self.page.locator("dialog >> text=Z tej godziny nie ma tras").wait_for()
        self.page.locator("dialog button", has_text="Zamknij").click()
        self.page.locator("dialog").wait_for(state="detached")

    def test_network_map_on_phone(self):
        """Na telefonie okienko mieści się na szerokość."""
        self.open("", 390, 844)
        self.page.locator("nav button", has_text="Przekaźniki").click()
        self.page.locator("button", has_text="Baza").first.click()
        self.section("Mapa sieci")
        self.button_full()
        self.page.locator("dialog .dot").first.wait_for()
        self.page.mouse.click(
            *self.page.evaluate("""() => {
          const find = (root) => { for (const node of root.querySelectorAll("*")) { if (node.dataset?.key === "aa1100000000" && node.tagName === "g" && node.closest("dialog")) return node; const found = node.shadowRoot && find(node.shadowRoot); if (found) return found; } };
          const box = find(document).querySelector(".dot").getBoundingClientRect(); return [box.x + box.width / 2, box.y + box.height / 2]; }""")
        )
        self.page.locator("dialog .about b", has_text="Wieża Północ").wait_for()
        self.assertLessEqual(self.page.locator("dialog").evaluate("(node) => node.scrollWidth - node.clientWidth"), 0)
        self.shot("siec-telefon")

    def test_network_map_empty(self):
        """Bez położeń jest podpowiedź zamiast pustej mapy."""
        self.open("pusta")
        self.page.locator("nav button", has_text="Przekaźniki").click()
        self.page.locator("button", has_text="Baza").first.click()
        self.section("Mapa sieci")
        self.page.locator(".inline >> text=Czat nie zna jeszcze położenia").wait_for()

    def test_route_unknown(self):
        """Bez trasy jest powód, a po restarcie inny niż zwykle."""
        self.open()
        self.page.evaluate("hass.callWS({ type: 'x/prefs', prefs: { collapse: false, closed: [] } })")
        self.item("#test").click()
        hops = self.page.locator("button.link", has_text="6 hopów")
        hops.last.click()
        self.page.locator("text=Trasa nieznana: węzeł odebrał ją").wait_for()
        self.page.locator(".meta", has_text="nadano").locator("text=odebrano").wait_for()
        hops.first.click()
        self.page.locator("text=Węzeł nie podał trasy").wait_for()

    def test_signal_colour(self):
        """Progi z SF węzła, wyłącznik i słowo po dotknięciu."""
        self.open()
        level = "async ([v, sf]) => (await import('/custom_components/mesh_radio_chat/frontend/wspolne.js?v=t')).signal(v, { nodes: [{ tag: 'a', sf }] })"
        for value, sf, want in (
            (0, 8, 0),
            (-0.5, 8, 1),
            (-5, 8, 1),
            (-6, 8, 2),
            (-8, 8, 2),
            (-8.25, 8, 3),
            (-5, 10, 0),
            (-6, 10, 1),
            (-9, None, 3),
        ):
            self.assertEqual(self.page.evaluate(level, [value, sf]), want, (value, sf))
        self.item("Rodzina").click()
        self.page.locator("button.link", has_text="powtórzył 1 przekaźnik").click()
        self.assertEqual(self.page.locator(".more .sig").get_attribute("aria-label"), "mocny")
        self.page.locator(".more .sig").click()
        self.page.locator("text=2 dB, mocny").wait_for()
        self.page.evaluate("hass.callWS({ type: 'x/prefs', prefs: { signal: false } })")
        self.page.wait_for_function(
            "() => !document.querySelector('mesh-radio-chat-panel').shadowRoot.querySelector('mesh-radio-chat-conversation').shadowRoot.querySelector('.sig')"
        )

    def test_watch_and_trial(self):
        """Pilnowanie przekaźnika i próba zasięgu."""
        self.open()
        self.page.locator("nav button", has_text="Przekaźniki").click()
        self.page.locator("button", has_text="Baza").first.click()
        self.section("Czujka")
        self.page.locator("text=Nic jeszcze nie pilnujesz").wait_for()
        self.section("Lista przekaźników")
        self.page.locator(".entry:not(.best)", has_text="Komin").get_by_role("button", name="Pilnuj").click()
        self.section("Czujka")
        self.page.locator(".entry.best .error", has_text="milczy").wait_for()
        self.assertEqual(self.calls("settings")[-1], {"settings": {"watch": {"bb2200000000": 26}}})
        # Każdy ma własny czas, a „Dobierz” ustawia podpowiedziany
        self.section("Lista przekaźników")
        self.page.locator(".entry:not(.best)", has_text="Wieża Północ").get_by_role("button", name="Pilnuj").click()
        self.section("Czujka")
        self.page.locator("text=Po kilku dniach nasłuchu").wait_for()
        self.page.locator("text=Słychać go średnio co 9 godz., najdłuższa przerwa 31 godz.").wait_for()
        self.shot("czujka_czas")
        self.page.get_by_role("button", name="Dobierz: 40 godz.").click()
        self.page.locator("text=ciszy dłuższej niż 40 godz.").wait_for()
        saved = self.calls("settings")[-1]["settings"]["watch"]
        self.assertEqual((saved.pop("bb2200000000"), list(saved.values())), (40, [26]))
        self.page.locator(".guard", has_text="Wieża Północ").get_by_role("button", name="Nie pilnuj").click()
        self.page.locator(".guard", has_text="Wieża Północ").wait_for(state="detached")
        self.shot("czujka")
        self.page.get_by_role("button", name="Nie pilnuj").click()
        self.page.locator("text=Nic jeszcze nie pilnujesz").wait_for()
        self.page.locator("nav button", has_text="Węzły").click()
        self.page.locator("text=Aplikacja MeshCore może działać obok czatu").wait_for()
        self.section("Próba zasięgu")
        self.page.get_by_label("Nazwa ustawienia").fill("maszt 7 m")
        self.assertEqual(self.page.locator("mesh-radio-chat-trial option", has_text="Public").count(), 0)
        self.page.get_by_role("button", name="Zacznij próbę").click()
        self.assertEqual([c for c in self.calls("trials") if c.get("action")], [])
        self.page.get_by_role("button", name="Nada w radio. Na pewno?").click()
        self.page.locator("text=Wysłane: 1 / 5").wait_for()
        self.page.locator("text=Powtórzone wiadomości: 5 / 5").wait_for()
        self.shot("proba")
        self.assertEqual(
            self.calls("trials")[-1],
            {"action": "start", "conv": "mc:c:#test", "label": "maszt 7 m", "count": 5, "gap": 60},
        )

    def test_sidebar_badge(self):
        """Liczba przy nazwie w menu, wybór tego, co liczyć, i odświeżone menu."""
        self.open("karty", 1280, 700)
        self.page.evaluate("""() => {
            const nest = (host, tag) => host.attachShadow({ mode: "open" }).appendChild(document.createElement(tag));
            const ha = document.createElement("home-assistant");
            window.hass.panels = { "mesh-radio-chat": {} };
            ha.hass = window.hass;
            window.menu = nest(nest(nest(ha, "home-assistant-main"), "ha-sidebar"), "div");
            window.rysuj = () => { menu.innerHTML = '<div id="sidebar-panel-mesh-radio-chat"><i slot="start"></i><span>Czat radiowy</span></div>'; };
            rysuj();
            document.body.append(ha);
        }""")
        read = "() => [...menu.querySelectorAll('.badge')].map((x) => x.slot + x.textContent).join()"
        want = lambda number: self.page.wait_for_function(  # noqa: E731
            f"n => ({read})() === (n ? `start${{n}},end${{n}}` : '')", arg=number, timeout=6000
        )
        prefs = "p => window.hass.callWS({ type: 'x/prefs', prefs: p })"
        unread = self.page.evaluate("async () => window.meshRadioChat.state.convs.map((c) => [c.name, c.unread])")
        total = dict(unread)
        want(sum(total.values()))
        self.page.evaluate("rysuj()")
        want(sum(total.values()))
        # Podczas startu Home Assistant oddaje naszą pozycję innemu widokowi, razem z tym, co w niej jest
        self.page.evaluate("menu.firstChild.id = 'sidebar-panel-tablet'")
        want(0)
        self.page.evaluate("menu.firstChild.id = 'sidebar-panel-mesh-radio-chat'")
        want(sum(total.values()))
        self.page.evaluate(prefs, {"badge": "important"})
        want(total["Rodzina"] + total["Kolega"] + total["#emergency"])
        self.page.evaluate(prefs, {"badge": "private"})
        want(total["Rodzina"] + total["Kolega"])
        self.page.evaluate(prefs, {"badge": "off"})
        want(0)
        self.page.evaluate(prefs, {"badge": "all", "modes": {"mc:c:#okolica": "muted"}})
        want(sum(total.values()) - total["#okolica"])
        self.page.evaluate(
            "for (let i = 0; i < 120; i++) hass.add('mc:d:abcdefabcdef', hass.message(0, 'Kolega', 'x' + i))"
        )
        want("99+")

    def test_refresh_after_update(self):
        """Po aktualizacji strona pokazuje pasek i odświeża się dopiero po kliknięciu."""
        self.open()
        page = self.page
        address = f"http://127.0.0.1:{self.server.server_port}/tests/przegladarka/odswiez.html"
        visits = "Number(sessionStorage.getItem('wejscia'))"
        update = "v => { localStorage.setItem('wersja', v); window.polacz(); }"
        page.goto(f"{address}?widok=lovelace")
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate(visits), 1)
        # Dopóki Home Assistant wstaje, strona czeka
        page.evaluate("localStorage.setItem('stan', 'STARTING')")
        page.evaluate(update, "2")
        page.wait_for_timeout(300)
        self.assertEqual((page.evaluate(visits), page.locator("#nowa-wersja").count()), (1, 0))
        page.evaluate(
            "async () => { await (await caches.open('navigation-cache')).put('/', new Response('stara')); localStorage.setItem('stan', 'RUNNING'); }"
        )
        # Strona nie odświeża się sama, nawet gdy nikt nic nie robi
        page.locator("#nowa-wersja", has_text="Jest nowa wersja").wait_for()
        page.wait_for_timeout(6000)
        self.assertEqual(page.evaluate(visits), 1)
        page.locator("#nowa-wersja", has_text="Mesh Radio Chat 2, ta strona działa na 1").wait_for()
        page.get_by_role("button", name="Później").click()
        self.assertEqual(page.locator("#nowa-wersja").count(), 0)
        page.evaluate(update, "2")
        page.wait_for_timeout(300)
        self.assertEqual(page.locator("#nowa-wersja").count(), 0)  # ta sama wersja nie wraca
        page.evaluate("noweWersje.set('alarm_gov_pl', { now: '9', own: '8' })")
        page.evaluate(update, "3")
        page.locator("#nowa-wersja", has_text="Ostrzeżenia dla Polski 9").wait_for()
        page.get_by_role("button", name="Odśwież").click()
        page.wait_for_function(f"{visits} === 2", timeout=8000)
        self.assertFalse(page.evaluate("caches.has('navigation-cache')"))

    def test_public_channel(self):
        """Kanał publiczny ma pomarańczowy napis i ramkę pola, prywatny nie."""
        for theme in ("", "jasny"):
            self.open(theme)
            self.item("#okolica").click()
            self.page.locator(".warn.public", has_text="Kanał publiczny: czyta go każdy").wait_for()
            self.assertEqual(self.page.locator("textarea.public").count(), 1)
            self.shot(f"publiczny_{theme}")
            self.item("Rodzina").click()
            self.page.locator("textarea:not(.public)").wait_for()
            self.assertEqual(self.page.locator(".public").count(), 0)
            # W rozmowie prywatnej serwer nie podaje pola „public”, więc rysuj ją kilka razy
            self.item("Kolega").click()
            for text in ("a", "b", "c"):
                self.page.evaluate("t => hass.add('mc:d:abcdefabcdef', hass.message(0, 'Kolega', t))", text)
                self.page.wait_for_timeout(50)
                self.assertEqual(self.page.locator(".public").count(), 0)
            self.page.close()
        self.open()

    def test_usage(self):
        """Stan integracji liczy się dopiero po otwarciu działu i daje się skopiować."""
        for size in ((1280, 900), (400, 800)):
            self.open("", *size)
            if size[0] == 1280:
                self.page.locator("nav button", has_text="Ustawienia").click()
            else:
                self.page.locator("nav button", has_text="Ustawienia").last.click()
            self.assertEqual(self.calls("usage"), [])
            self.section("Integracja")
            head = self.page.locator("h3", has_text="Stan integracji")
            head.scroll_into_view_if_needed()
            self.page.locator("dd", has_text="12 s w ciągu 5 godz. (0,07% jednego rdzenia)").wait_for()
            self.page.locator("dd", has_text="742 (18 rozmów)").wait_for()
            self.page.locator("dd", has_text="1880 na godzinę").wait_for()
            self.page.locator("dd", has_text="61,2 MB").wait_for()
            head.scroll_into_view_if_needed()
            self.shot(f"stan_{size[0]}")
            self.page.context.grant_permissions(["clipboard-read", "clipboard-write"])
            self.page.get_by_role("button", name="Kopiuj", exact=True).click()
            self.page.get_by_role("button", name="Skopiowane").wait_for()
            text = self.page.evaluate("navigator.clipboard.readText()")
            self.assertIn("- Zapisane dane: 1,1 MB", text)
            self.page.close()
        self.open()

    def test_light_theme(self):
        self.open("jasny")
        self.shot("jasny")


if __name__ == "__main__":
    unittest.main()
