"""Messtaster in der Oberfläche (Handygröße): Konfigurator mit Passprüfung, System anlegen, Messtaster anlegen, kalibrieren.

Alle Nummern erfunden. Braucht Playwright mit Chromium; fehlt es, wird übersprungen.
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import messtaster as mt  # noqa: E402
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")
QS = {"id": "qs1", "admin": False, "rollen": ["qs"], "schreiben": True}
STERN = ["-Z", "+Y", "+X", "-Y", "-X"]


@pytest.fixture
def seite(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("qsm", "Test QS", "qs", "geheim-qs")
    for e in [
        {"element_nr": "T-WT-1", "elementart": "wechselteller", "gewinde_aus": "M3 X", "gewicht_g": 10, "hoechstgewicht_g": 40},
        {"element_nr": "T-WF-1", "elementart": "wuerfel", "gewinde_ein": "M3 X", "gewicht_g": 5,
         "anschluesse": [{"antastrichtung": r, "gewinde": "M2"} for r in STERN]},
        {"element_nr": "T-ST-10", "elementart": "taststift", "gewinde_ein": "M2", "gewicht_g": 1, "kugel_durchmesser_mm": 1.0, "laenge_mm": 20},
        {"element_nr": "T-ST-M3", "elementart": "taststift", "gewinde_ein": "M3 X", "gewicht_g": 2, "kugel_durchmesser_mm": 3.0},
    ]:
        mt.element_speichern(db, e, QS)
    monkeypatch.setattr(server.H, "db", db)
    monkeypatch.setattr(server.H, "zoller_aus", {})
    monkeypatch.setattr(server.H, "haenel_aus", None)
    monkeypatch.setattr(server.H, "log_message", lambda *a: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    url = f"http://127.0.0.1:{httpd.server_address[1]}"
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
                    page.fill("#ak", "qsm")
                    page.fill("#ap", "geheim-qs")
                    page.click("#anm button")
                    page.wait_for_selector("text=Für dich", timeout=20000)
                break
            except sync_api.TimeoutError:
                if n == 2:
                    raise
        yield db, page
        ctx.close()
        browser.close()
        httpd.shutdown()
        httpd.server_close()
        assert not fehler, f"JavaScript-Fehler in der Oberfläche: {fehler}"


def toast(page, text):
    sync_api.expect(page.locator("#toast")).to_contain_text(text, timeout=10000)


def test_sterntaster_konfigurieren_anlegen_kalibrieren(seite):
    db, page = seite
    page.click("main >> text=Messtaster")
    page.click("button[data-go=tkonfig]")
    page.select_option("#tk_wt", "T-WT-1")
    page.select_option("#tk_wf", "T-WF-1")
    # nur passende Taststifte (M2) werden je Richtung angeboten, der M3-Taststift nicht
    opts = page.locator("#tk_p_-Z option").all_inner_texts()
    assert any("T-ST-10" in o for o in opts) and not any("T-ST-M3" in o for o in opts)
    page.select_option("#tk_p_-Z", "t:T-ST-10")
    page.select_option("#tk_p_\\+X", "t:T-ST-10")
    sync_api.expect(page.locator("main")).to_contain_text("Passt", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("1_-Z")
    page.fill("#tk_nr", "TS-TEST")
    page.click("button[data-act=tkAnlegen]")
    toast(page, "TS-TEST")
    page.wait_for_selector("text=Messtaster anlegen", timeout=10000)
    page.fill("#te_m", "7300")
    page.click("button[data-act=exNeu]")
    page.wait_for_selector("text=Kalibrierung erfassen", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("nicht kalibriert")
    page.fill("#kal_d1", "1.002")
    page.fill("#kal_d2", "1.001")
    page.click("button[data-act=exKal]")
    toast(page, "Kalibrierung gespeichert")
    sync_api.expect(page.locator("main")).not_to_contain_text("nicht kalibriert")     # beide Antastelemente kalibriert
    sync_api.expect(page.locator("main")).to_contain_text("Kalibrierhistorie (2)")


def test_katalog_element_anlegen_und_bedarf(seite):
    db, page = seite
    page.click("main >> text=Messtaster")
    page.click("button[data-go=tkatalog]")
    page.select_option("#kf_art", "verlaengerung")
    page.fill("#kf_element_nr", "T-VL-9")
    page.fill("#kf_gewinde_ein", "M3 X")
    page.fill("#kf_gewinde_aus", "M3 X")
    page.fill("#kf_laenge_mm", "50")
    page.click("button[data-act=elSpeichern]")
    toast(page, "T-VL-9")
    sync_api.expect(page.locator("main")).to_contain_text("T-VL-9")
    page.click("#back")
    page.click("button[data-go=tbedarf]")
    page.click("button[data-go=tbedarf][data-p='+']")
    page.fill("#be_nr", "PRG-1")
    page.click("button[data-act=beSpeichern]")
    toast(page, "PRG-1")
    sync_api.expect(page.locator("main")).to_contain_text("PRG-1")
