"""Oberfläche im Browser: Arbeitsliste (T−1) und Lagercheck (T−7) des Werkzeugraums – nur berechnet, nichts wird gebucht."""
import datetime
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")


def zeit(h):
    return (datetime.datetime.now() + datetime.timedelta(hours=h)).strftime("%Y-%m-%dT%H:%M:%S")


MW = [{"ts": "2026-12-15T08:00:00", "q": "Zoller", "z": 152.3, "x": 12.0, "r": 6.0}]


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("wr", "Test Werkzeugraum", "werkzeugraum", "geheim-wr")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": k, "d": {"id": k, "bez": "Test " + k}} for k in ("10001", "10002", "10003", "10004")
    ] + [
        {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:01:01", "d": {"uid": "E0:04:01:00:00:00:01:01", "kw": "10001", "ort": "WR-A-03", "st": 100, "aktiv": True, "mw": MW}},
        {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:01:03", "d": {"uid": "E0:04:01:00:00:00:01:03", "kw": "10003", "ort": "WR-A-04", "st": 100, "aktiv": True, "mw": []}},
        {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:01:04", "d": {"uid": "E0:04:01:00:00:00:01:04", "kw": "10004", "ort": "WR-A-05", "st": 100, "aktiv": True, "mw": MW}},
        {"op": "set", "c": "auftraege", "id": "700-10", "d": {"doc": "700-10", "abk": "700", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": zeit(2), "ende": zeit(6),
                                                             "wkz": [{"kw": "10001"}, {"kw": "10002"}, {"kw": "10003"}, {"kw": "10004", "standzeit": 45}]}},
        {"op": "set", "c": "auftraege", "id": "701-10", "d": {"doc": "701-10", "abk": "701", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": zeit(24 * 20), "wkz": [{"kw": "10002"}]}},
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


def test_arbeitsliste_und_lagercheck(seite):
    db, url, page = seite
    page.goto(url + "/#ansicht-wrplan")
    page.wait_for_selector("text=ABK 700 AG 10", timeout=20000)
    text = page.inner_text("body")
    assert "ABK 701" not in text, "Auftrag in 20 Tagen gehört nicht in die Arbeitsliste"
    zeilen = {z.split("\n")[0]: z for z in page.locator("div.row").all_inner_texts()}
    assert "reservieren" in zeilen["KPW 10001"]
    assert "zu bauen" in zeilen["KPW 10002"] or any("zu bauen" in z for z in zeilen.values())
    assert any(z.startswith("KPW 10003") and "einmessen" in z for z in page.locator("div.row").all_inner_texts())
    assert any(z.startswith("KPW 10004") and "Beipack" in z for z in page.locator("div.row").all_inner_texts())
    assert "KPW 10002" in text and "fehlt" in text
    # Lagercheck 7 Arbeitstage: der Auftrag in 20 Tagen bleibt draußen, nichts wurde gebucht
    page.select_option("#wrpt", "7")
    page.wait_for_selector("text=nächste 7 Arbeitstage", timeout=10000)
    assert "ABK 701" not in page.inner_text("body")
    assert db.hole("exemplare", "E0:04:01:00:00:00:01:01")[0].get("ziel") is None
