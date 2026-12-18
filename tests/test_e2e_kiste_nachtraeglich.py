"""Oberfläche im Browser: bereits bereitgestellte Werkzeuge wandern in eine später gewählte Rüstkiste.

Befund (START.md Bereich 4, offen): Wer einen Auftrag erst bereitstellt und danach eine Rüstkiste wählt, sah die
schon bereitgestellten Werkzeuge nur unter „Bereitgestellt, Einbau offen“; sie ließen sich nicht mehr in die Kiste
legen. Regel_BefundWirdTest.
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

U1 = "E0:04:01:00:00:00:03:01"
MW = [{"ts": "2026-12-15T08:00:00Z", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("einr", "Test Einrichter", "einrichter", "geheim-einr")
    server.nummern_vergeben(db, "kiste", 1)                      # RK-00001, frei
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "12283", "d": {"id": "12283", "bez": "Fräser D12"}},
        # schon für die Maschine bereitgestellt (ziel gesetzt), liegt noch im Vorbereitungsregal
        {"op": "set", "c": "exemplare", "id": U1, "d": {"uid": U1, "kw": "12283", "ort": "Vorbereitungsregal 1", "st": 90, "aktiv": True,
                                                        "mw": MW, "ziel": {"m": "7158", "t": None, "abk": "600", "ag": "20"}}},
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"doc": "600-20", "abk": "600", "ag": "20", "m": "7158", "phase": "vorbereitet",
                                                             "start": "2026-12-17", "wkz": [{"kw": "12283"}]}},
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


def test_bereitgestelltes_werkzeug_geht_nachtraeglich_in_die_gewaehlte_kiste(seite):
    db, url, page = seite
    page.click("main >> text=Werkzeuge auf Auftrag buchen")
    page.click("button[data-go=auftrag]")
    page.wait_for_selector("button[data-go=buchen]", timeout=10000)
    page.click("button[data-go=buchen][data-p$='|m']")
    page.wait_for_selector("#bki", timeout=10000)
    # ohne Kiste: nichts zu buchen, das Werkzeug steht unter „Bereitgestellt“
    sync_api.expect(page.locator("main")).to_contain_text("Bereitgestellt, Einbau an #7158 offen")
    assert page.locator(".bsel").count() == 0
    # Kiste wählen: das Werkzeug wird buchbar
    page.select_option("#bki", "RK-00001")
    sync_api.expect(page.locator(".bsel")).to_have_count(1, timeout=5000)
    sync_api.expect(page.locator("main")).to_contain_text("schon bereitgestellt, jetzt in die Kiste")
    page.click("button[data-act=book]")
    sync_api.expect(page.locator("#toast")).to_contain_text("bereitgestellt", timeout=10000)
    e = db.hole("exemplare", U1)[0]
    assert e["ort"] == "RK-00001"                                 # in der Kiste
    assert e["ziel"]["m"] == "7158" and e["ziel"]["abk"] == "600"  # Ziel bleibt erhalten
    kiste = db.hole("kisten", "RK-00001")[0]
    assert kiste["auftrag"]["abk"] == "600"                       # Kiste ist an den Auftrag gebunden
