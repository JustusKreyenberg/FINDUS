"""Oberfläche im Browser: Inventar der Aufnahmen – Liste, Inventarnummer, Ausmustern und wieder in Betrieb (Rolle Werkzeugraum)."""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")


U = "E0:04:01:00:00:00:00:21"


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("wr", "Test Werkzeugraum", "werkzeugraum", "geheim-wr")
    db.schreiben([
        {"op": "set", "c": "aufnahmen", "id": U, "d": {"uid": U, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}},
    ], wer="test", intern=True)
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
def seite(app):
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
        for n in range(3):                     # auf einem langsamen Rechner kann der erste Versuch hängen
            page.goto(url + "/")
            try:
                page.wait_for_selector('#ak, :text("Für dich")', timeout=15000)
                if page.locator("#ak").count():
                    page.fill("#ak", "wr")
                    page.fill("#ap", "geheim-wr")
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


def ruhe(page, still_ms=1500, max_s=20):
    """Wartet, bis die Seite sich nicht mehr neu zeichnet (nach dem Start laden die Sammlungen nach und zeichnen mehrfach)."""
    page.evaluate("() => { window.__letzte = Date.now(); if (!window.__beob) { window.__beob = new MutationObserver(() => { window.__letzte = Date.now() }); window.__beob.observe(document.body, {childList: true, subtree: true}) } }")
    page.wait_for_function("(ms) => Date.now() - window.__letzte > ms", arg=still_ms, timeout=max_s * 1000, polling=200)


def zur_aufnahme(page, url):
    """Inventarliste öffnen und die Aufnahme antippen (mit Wiederholung: auf langsamen Rechnern setzt das Lesezeichen
    der Startseite die Ansicht einmal spät zurück)."""
    for n in range(3):
        page.evaluate("h => { location.hash = h }", "ansicht-inventar")
        try:
            ruhe(page)
            page.locator("button.row", has_text="SCHR-D8x80").click(timeout=15000)
            page.wait_for_selector("#ainv", timeout=10000)
            ruhe(page, 800)
            return
        except sync_api.TimeoutError:
            if n == 2:
                raise
            page.evaluate("() => { location.hash = '' }")
            page.wait_for_timeout(500)


def test_inventar_pflegen_ausmustern_und_zurueck(seite):
    db, url, page = seite
    page.on("dialog", lambda d: d.accept())
    page.goto(url + "/#ansicht-inventar")
    page.wait_for_selector("text=SCHR-D8x80", timeout=15000)
    assert "1 im Bestand" in page.inner_text("body")
    zur_aufnahme(page, url)
    page.fill("#ainv", "I-4711")
    page.fill("#aang", "2024-03-05")
    page.click('[data-act="invSave"]')
    page.wait_for_selector("text=Inventar gespeichert", timeout=10000)
    assert db.hole("aufnahmen", U)[0]["inv"] == "I-4711"
    if not page.locator("#aag").count():
        zur_aufnahme(page, url)
    page.wait_for_selector("#aag", timeout=15000)
    ruhe(page, 800)
    page.fill("#aag", "Rundlauf nicht mehr in Toleranz")
    page.click('[data-act="invAus"]')
    page.wait_for_selector('[data-act="invWieder"]', timeout=15000)
    x = db.hole("aufnahmen", U)[0]
    assert x["aktiv"] is False and x["ausmusterung_grund"].startswith("Rundlauf")
    assert "ausgemustert" in page.inner_text("body").lower()
    page.click('[data-act="invWieder"]')
    page.wait_for_selector('[data-act="invAus"]', timeout=15000)
    assert db.hole("aufnahmen", U)[0]["aktiv"] is True
