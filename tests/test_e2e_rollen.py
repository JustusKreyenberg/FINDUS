"""Oberfläche im Browser, Rolle für Rolle: Startseite zeigt die Kacheln der Rolle, jede Ansicht der Rolle öffnet ohne JavaScript-Fehler.

Deckt Werkzeugraum, Bediener, QS/Zoller, Programmierer, Meister, Lager, Einrichter und Controlling ab (Regressionsnetz für neue Ansichten).
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")


ROLLEN = ["werkzeugraum", "bediener", "qs", "programmierer", "meister", "lager", "einrichter", "controller"]
U = "E0:04:01:00:00:00:00:21"
EX = "E0:04:01:00:00:00:00:22"


@pytest.fixture(params=ROLLEN)
def app(tmp_path, monkeypatch, request):
    k = request.param
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen(k, "Test " + k, k, "geheim-" + k)
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "10079", "d": {"id": "10079", "bez": "FR-D12"}},
        {"op": "set", "c": "aufnahmen", "id": U, "d": {"uid": U, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}},
        {"op": "set", "c": "aufnahmen", "id": EX, "d": {"uid": EX, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}},
        {"op": "set", "c": "exemplare", "id": EX, "d": {"uid": EX, "kw": "10079", "bez": "FR-D12", "ort": "WR-A-03", "st": 100, "aktiv": True, "mw": []}},
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"doc": "600-20", "abk": "600", "ag": "20", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-17", "wkz": [{"kw": "10079", "standzeit": 45}]}},
    ], wer="test", intern=True)
    monkeypatch.setattr(server.H, "db", db)
    monkeypatch.setattr(server.H, "zoller_aus", {})
    monkeypatch.setattr(server.H, "haenel_aus", None)
    monkeypatch.setattr(server.H, "log_message", lambda *a: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    yield db, f"http://127.0.0.1:{httpd.server_address[1]}", k
    httpd.shutdown()
    httpd.server_close()


@pytest.fixture
def seite(app):
    db, url, k = app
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
                    page.fill("#ak", k)
                    page.fill("#ap", "geheim-" + k)
                    page.click("#anm button")
                    page.wait_for_selector("text=Für dich", timeout=20000)
                break
            except sync_api.TimeoutError:
                if n == 2:
                    raise
        yield db, url, page, k
        ctx.close()
        browser.close()
        assert not fehler, f"JavaScript-Fehler in der Oberfläche: {fehler}"


def test_startseite_und_alle_ansichten_der_rolle(seite):
    db, url, page, k = seite
    ids = sorted({i for i in page.eval_on_selector_all("button[data-go]", "els => els.map(e => e.dataset.go)") if i and i.isalpha()})
    assert ids, f"Rolle {k}: keine Kacheln auf der Startseite"
    for i in ids:
        page.evaluate("h => { location.hash = h }", "ansicht-" + i)
        page.wait_for_timeout(250)
        text = page.inner_text("body")
        assert len(text) > 40, f"Ansicht {i} ({k}) bleibt leer"
        assert "ist nicht definiert" not in text and "undefined" not in text, f"Ansicht {i} ({k}): {text[:200]}"
        page.evaluate("() => { location.hash = '' }")
