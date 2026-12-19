"""Oberfläche am PC (1280 px): echte Tabellen mit Sortierung für Aufträge, Ersatzanforderungen, Werkzeuge und NC-Programme; am Handy bleiben die Karten."""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import ersatz  # noqa: E402
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

U1 = "E0:04:01:00:00:00:02:01"


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("wr", "Test Werkzeugraum", "werkzeugraum", "geheim-wr")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": k, "d": {"id": k, "bez": b}} for k, b in
        (("12283", "Fräser D12"), ("10080", "Bohrer D8,5"))
    ] + [
        {"op": "set", "c": "exemplare", "id": U1, "d": {"uid": U1, "kw": "12283", "ort": "WR-A-01", "st": 100, "aktiv": True}},
        {"op": "set", "c": "auftraege", "id": "703-10", "d": {"doc": "703-10", "abk": "703", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-20T06:00:00", "art": "Welle", "wkz": [{"kw": "12283"}]}},
        {"op": "set", "c": "auftraege", "id": "701-10", "d": {"doc": "701-10", "abk": "701", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-18T06:00:00", "art": "Flansch", "wkz": [{"kw": "10080"}]}},
        {"op": "set", "c": "auftraege", "id": "702-10", "d": {"doc": "702-10", "abk": "702", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-19T06:00:00", "art": "Buchse", "wkz": [{"kw": "12283"}]}},
    ], wer="test", intern=True)
    ersatz.anfordern(db, {"kw": "12283", "m": "7158", "grund": "Bruch", "steht": True}, wer="test")
    monkeypatch.setattr(server.H, "db", db)
    monkeypatch.setattr(server.H, "zoller_aus", {})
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
        except Exception as e:                       # Chromium nicht installiert
            pytest.skip(f"Chromium für Playwright fehlt: {e}")
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="de-DE")
        page = ctx.new_page()
        fehler = []
        page.on("pageerror", lambda e: fehler.append(str(e)))
        anmelden(page, url)
        yield db, url, page
        if fehler:
            page.screenshot(path=str(tmp_path / "fehler.png"))
        ctx.close()
        browser.close()
        assert not fehler, f"JavaScript-Fehler in der Oberfläche: {fehler}"


def anmelden(page, url, versuche=3):
    for n in range(versuche):
        page.goto(url + "/")
        try:
            page.wait_for_selector('#ak, :text("Für dich")', timeout=15000)
            if not page.locator("#ak").count():
                return
            page.fill("#ak", "wr")
            page.fill("#ap", "geheim-wr")
            page.click("#anm button")
            page.wait_for_selector("text=Für dich", timeout=20000)
            return
        except sync_api.TimeoutError:
            if n == versuche - 1:
                raise AssertionError("Anmeldung/Startseite kommt nicht: " + page.locator("body").inner_text()[:300])


def abks(page):
    return [t.split()[0] for t in page.locator('table[data-tab="auftraege"] tbody tr td:nth-child(2)').all_inner_texts()]


def test_auftraege_als_tabelle_sortierbar_und_zeile_oeffnet_auftrag(seite):
    _, url, page = seite
    page.goto(url + "/#ansicht-auftraege")
    page.wait_for_selector('table[data-tab="auftraege"] tbody tr', timeout=20000)
    assert abks(page) == ["701", "702", "703"], "Standard: nach Termin"
    page.click('button[data-sort="auftraege|abk"]')
    assert abks(page) == ["701", "702", "703"]
    page.click('button[data-sort="auftraege|abk"]')
    assert abks(page) == ["703", "702", "701"], "zweiter Klick dreht um"
    assert page.get_attribute('th:has(button[data-sort="auftraege|abk"])', "aria-sort") == "descending"
    page.click('table[data-tab="auftraege"] tbody tr:has-text("702")')
    page.wait_for_selector("#view.v-auftrag", timeout=10000)
    assert "ABK 702" in page.inner_text("body")


def test_ersatzanforderungen_als_tabelle(seite):
    _, url, page = seite
    page.goto(url + "/#ansicht-anf")
    page.wait_for_selector('table[data-tab="anf"] tbody tr', timeout=20000)
    text = page.inner_text('table[data-tab="anf"]')
    assert "12283" in text and "Bruch" in text and "Maschine steht" in text
    # Per Tastatur öffnen (Enter): ein Banner „Neue Anforderung“ kann je nach Takt über der Zeile liegen und den Mausklick abfangen
    page.focus('table[data-tab="anf"] tbody tr')
    page.keyboard.press("Enter")
    page.wait_for_selector("#view.v-anfd", timeout=15000)


def test_werkzeuge_als_tabelle(seite):
    _, url, page = seite
    page.goto(url + "/#ansicht-stamm")
    page.wait_for_selector('table[data-tab="stamm"] tbody tr', timeout=20000)
    assert page.locator('table[data-tab="stamm"] tbody tr').count() == 2
    page.click('button[data-sort="stamm|id"]')
    ids = [t.strip() for t in page.locator('table[data-tab="stamm"] tbody tr td:nth-child(2)').all_inner_texts()]
    assert ids == ["10080", "12283"]
    page.click('table[data-tab="stamm"] tbody tr:has-text("12283")')
    page.wait_for_selector("#view.v-kpw", timeout=10000)


def test_nc_programme_als_tabelle_und_handy_bleibt_bei_karten(seite):
    _, url, page = seite
    page.goto(url + "/#ansicht-nc")
    page.wait_for_selector('table[data-tab="nc"]', timeout=20000)
    page.set_viewport_size({"width": 412, "height": 915})
    page.goto(url + "/#ansicht-auftraege")
    page.reload()
    page.wait_for_selector("button.row[data-go=auftrag]", timeout=20000)
    assert page.locator("table.pctab").count() == 0
