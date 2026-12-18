"""Oberfläche im Browser: Arbeitskontext Auftrag beim Zusammenbauen und Zoller-Knopf ohne eingerichteten Zoller (Handygröße).

Befund 18.12.2026 (Anwender am Test-PC):
  - Neuen Chip initialisieren aus einem Auftrag verlor den Bezug zum Auftrag; nach dem Bau fehlte der Vorschlag
    „nächstes Werkzeug des Auftrags“ (Regel_AuftragsKontext).
  - „Am Zoller einmessen“ fehlte, weil am Server kein Zoller eingerichtet war (FINDUS_ZOLLER_AUS leer), ohne jeden Hinweis.

Braucht Playwright mit Chromium; fehlt es, wird übersprungen.
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

ADAPTER = {"nr": "5001", "bez": "Schrumpffutter D12", "adapter": True}
CHIP1 = "E0:04:01:00:00:00:02:01"     # schon initialisiert (Schrumpffutter)
CHIP2 = "E0:04:01:00:00:00:02:02"     # neuer Chip, noch unbekannt


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("einr", "Test Einrichter", "einrichter", "geheim-einr")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "12283", "d": {"id": "12283", "bez": "Fräser D12", "komp": [ADAPTER]}},
        {"op": "set", "c": "kpw", "id": "10080", "d": {"id": "10080", "bez": "Bohrer D8,5", "komp": [ADAPTER]}},
        {"op": "set", "c": "aufnahmen", "id": CHIP1, "d": {"uid": CHIP1, "typ": "5001", "bez": ADAPTER["bez"], "aktiv": True}},
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"doc": "600-20", "abk": "600", "ag": "20", "m": "7158", "art": "Teil", "phase": "offen",
                                                             "start": "2026-12-17", "wkz": [{"kw": "12283"}, {"kw": "10080"}]}},
    ], wer="test", intern=True)
    monkeypatch.setattr(server.H, "db", db)
    monkeypatch.setattr(server.H, "zoller_aus", {})          # wie am Test-PC: kein Zoller eingerichtet
    monkeypatch.setattr(server.H, "haenel_aus", None)
    monkeypatch.setattr(server.H, "log_message", lambda *a: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    yield db, f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def seite(app, tmp_path):
    db, url = app
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:
            pytest.skip(f"Chromium für Playwright fehlt: {e}")
        ctx = browser.new_context(viewport={"width": 412, "height": 915}, locale="de-DE")
        page = ctx.new_page()
        fehler = []
        page.on("pageerror", lambda e: fehler.append(str(e)))
        for n in range(3):
            page.goto(url + "/")
            try:
                page.wait_for_selector('#ak, :text("Für dich")', timeout=15000)
                if page.locator("#ak").count():
                    page.fill("#ak", "einr")
                    page.fill("#ap", "geheim-einr")
                    page.click("#anm button")
                    page.wait_for_selector("text=Für dich", timeout=20000)
                break
            except sync_api.TimeoutError:
                if n == 2:
                    raise
        yield db, url, page
        ctx.close()
        browser.close()
        assert not fehler, f"JavaScript-Fehler in der Oberfläche: {fehler}"


def toast(page, text):
    sync_api.expect(page.locator("#toast")).to_contain_text(text, timeout=10000)


def auftrag_oeffnen(page):
    page.click("main >> text=Werkzeuge auf Auftrag buchen")
    page.click("button[data-go=auftrag]")
    page.wait_for_selector("text=Komplettwerkzeuge", timeout=10000)


def test_neuer_chip_aus_dem_auftrag_dann_naechstes_werkzeug(seite):
    """Auftrag → oberstes Werkzeug → neuer Chip (NFC-Scan) → initialisieren → aufbauen → Pass: Zoller-Hinweis
    und „Weiter: nächstes Werkzeug“ – ohne dass der Bezug zum Auftrag verloren geht."""
    db, url, page = seite
    auftrag_oeffnen(page)
    page.click("button[data-act=bauFuer] >> nth=0")
    page.wait_for_selector("text=Werkzeug zusammenbauen", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("ABK 600 AG 20")

    page.evaluate(f"window.findusQr('{CHIP2}')")                    # unbekannter Chip, wie ein NFC-Scan
    page.wait_for_selector("text=Chip fest mit einer Aufnahme verbinden", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("ABK 600 AG 20")
    sync_api.expect(page.locator("main")).to_contain_text("KPW 12283")
    assert page.locator("#it").input_value() == "5001"       # passende Aufnahme vorgewählt
    assert page.locator("#iu").input_value() == CHIP2
    page.click("button[data-act=initchip]")

    page.wait_for_selector("text=Werkzeug zusammenbauen", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("Das Werkzeug wird nach dem Aufbau dafür bereitgestellt")
    assert page.locator("#nkw").input_value() == "12283"
    page.click("button[data-act=anlegen]")

    page.wait_for_selector(".pass .kw", timeout=10000)
    main = page.locator("main")
    sync_api.expect(main).to_contain_text("Bereitgestellt für")
    sync_api.expect(main).to_contain_text("ABK 600")
    sync_api.expect(main).to_contain_text("1 von 2 Werkzeugen vorhanden")
    # kein Zoller eingerichtet: der Knopf ist da und erklärt, was fehlt
    sync_api.expect(main).to_contain_text("FINDUS_ZOLLER_AUS")
    page.click("button[data-act=einmessen]")
    toast(page, "kein Zoller eingerichtet")
    # nächstes Werkzeug des Auftrags
    page.click("button[data-act=bauFuer]")
    page.wait_for_selector("text=Werkzeug zusammenbauen", timeout=10000)
    assert page.locator("#nkw").input_value() == "10080"


def test_zoller_ansicht_ohne_zoller_nennt_ursache_und_hat_einmessen(seite):
    db, url, page = seite
    db.schreiben([{"op": "set", "c": "exemplare", "id": CHIP1, "d": {"uid": CHIP1, "kw": "12283", "ort": "Vorbereitungsregal 1",
                                                                         "st": 100, "aktiv": True, "mw": []}}], wer="test", intern=True)
    page.goto(url + "/#ansicht-zoller")
    page.reload()
    page.wait_for_selector("text=Warten auf Messung", timeout=15000)
    sync_api.expect(page.locator("main")).to_contain_text("noch kein Zoller eingerichtet")
    page.click("button[data-act=einmessen] >> nth=0")
    toast(page, "kein Zoller eingerichtet")
