"""Oberfläche im Browser: „Standzeiten anpassen“ gilt für den gewählten Auftrag, nicht immer für den ersten.

Befund (Bereich 16, Controlling): Die Ansicht bearbeitete nur den ersten Auftrag der Liste.
Regel_BefundWirdTest: der Fall steht hier als Test.
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("einr", "Test Einrichter", "einrichter", "geheim-einr")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": k, "d": {"id": k, "bez": b}} for k, b in
        (("12283", "Fräser D12"), ("10080", "Bohrer D8,5"))
    ] + [
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"doc": "600-20", "abk": "600", "ag": "20", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-17", "wkz": [{"kw": "12283", "standzeit": 45}]}},
        {"op": "set", "c": "auftraege", "id": "601-10", "d": {"doc": "601-10", "abk": "601", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-18", "wkz": [{"kw": "10080", "standzeit": 30}]}},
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


def test_standzeit_gilt_fuer_den_gewaehlten_auftrag(seite):
    db, url, page = seite
    page.goto(url + "/#ansicht-stand")
    page.wait_for_selector("#szauf", timeout=10000)          # Auswahl erscheint bei mehr als einem Auftrag
    assert page.locator("#szauf option").count() == 2
    page.select_option("#szauf", "601-10")
    sync_api.expect(page.locator("#sz0")).to_have_value("30", timeout=5000)   # Wert des zweiten Auftrags, nicht des ersten
    page.fill("#sz0", "55")
    page.click("button[data-act=standsave]")
    sync_api.expect(page.locator("#toast")).to_contain_text("gespeichert", timeout=10000)
    zweiter = db.hole("auftraege", "601-10")[0]
    erster = db.hole("auftraege", "600-20")[0]
    assert zweiter["wkz"][0]["standzeit"] == 55
    assert erster["wkz"][0]["standzeit"] == 45             # der erste bleibt unberührt
