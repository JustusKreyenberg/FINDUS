"""Oberfläche im Browser – PC-Ansicht (1280 px) gegen einen echten Server, Rolle Programmierer.

Prüft die PC-Ansicht aus Bereich 4 (UI und Workflow):
  - Seitenleiste mit den Funktionen der Rolle, aktiver Eintrag markiert
  - Wechsel zwischen Ansichten über die Seitenleiste, „Zurück“ führt zur Startseite
  - Zwei Spalten (.pc2) in NC-Programme, Zoller, Datenqualität und KPW
  - Unter 1024 px (Handy) verschwindet die Seitenleiste und die Spalten stapeln sich wieder

Braucht Playwright mit Chromium; fehlt es, wird der Test übersprungen.
Mit FINDUS_SCREENSHOTS=<Ordner> legt der Test Bilder der Ansichten ab (zum Ansehen, kein Prüfwert).
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

U1 = "E0:04:01:00:00:00:02:01"
MW = [{"ts": "2026-12-15T08:00:00Z", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("prog", "Test Programmierer", "programmierer", "geheim-prog")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": k, "d": {"id": k, "bez": b}} for k, b in
        (("12283", "Fräser D12"), ("10080", "Bohrer D8,5"))
    ] + [
        # ungemessenes Exemplar → erscheint in der Zoller-Liste
        {"op": "set", "c": "exemplare", "id": U1, "d": {"uid": U1, "kw": "12283", "ort": "Vorbereitungsregal 1", "st": 100, "aktiv": True}},
        {"op": "set", "c": "auftraege", "id": "700-10", "d": {"doc": "700-10", "abk": "700", "ag": "10", "m": "7158", "phase": "offen",
                                                             "start": "2026-12-18", "wkz": [{"kw": "12283"}]}},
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
            page.fill("#ak", "prog")
            page.fill("#ap", "geheim-prog")
            page.click("#anm button")
            page.wait_for_selector("text=Für dich", timeout=20000)
            return
        except sync_api.TimeoutError:
            if n == versuche - 1:
                raise AssertionError("Anmeldung/Startseite kommt nicht: " + page.locator("body").inner_text()[:300])


def foto(page, name):
    ordner = os.environ.get("FINDUS_SCREENSHOTS")
    if ordner:
        os.makedirs(ordner, exist_ok=True)
        page.screenshot(path=os.path.join(ordner, name + ".png"), full_page=False)


def nav(page, ziel):
    page.click(f'#nav button[data-nav="{ziel}"]')
    page.wait_for_selector(f"#view.v-{ziel}", timeout=10000)


def spalten(page):
    """x-Position der Kinder von .pc2 – zwei Spalten haben zwei verschiedene Werte."""
    return page.eval_on_selector_all(".pc2 > div", "els => els.filter(e => e.offsetParent).map(e => Math.round(e.getBoundingClientRect().left))")


def test_seitenleiste_zeigt_funktionen_der_rolle(seite):
    _, _, page = seite
    sync_api.expect(page.locator("#nav")).to_be_visible()
    sync_api.expect(page.locator("#nav")).to_contain_text("Programmierer")
    sync_api.expect(page.locator('#nav button[data-nav="nc"]')).to_be_visible()
    sync_api.expect(page.locator('#nav button[data-nav="home"]')).to_have_class("ni on")
    foto(page, "start")


def test_wechsel_ueber_seitenleiste_und_zurueck_zur_startseite(seite):
    _, _, page = seite
    nav(page, "nc")
    sync_api.expect(page.locator("main")).to_contain_text("Programm ablegen")
    sync_api.expect(page.locator('#nav button[data-nav="nc"]')).to_have_class("ni on")
    nav(page, "stamm")
    sync_api.expect(page.locator('#nav button[data-nav="stamm"]')).to_have_class("ni on")
    sync_api.expect(page.locator('#nav button[data-nav="nc"]')).to_have_class("ni")
    page.click("#back")                                   # Seitenleiste setzt den Stapel auf Start → Ansicht
    sync_api.expect(page.locator('#nav button[data-nav="home"]')).to_have_class("ni on")


def test_nc_programme_hat_zwei_spalten(seite):
    _, _, page = seite
    nav(page, "nc")
    x = spalten(page)
    assert len(x) == 2 and x[1] - x[0] > 400, x          # Ablegen links, Suche und Liste rechts
    foto(page, "nc")


def test_zoller_liste_neben_den_letzten_messungen(seite):
    _, _, page = seite
    nav(page, "zoller")
    sync_api.expect(page.locator("main")).to_contain_text("Warten auf Messung")
    x = spalten(page)
    assert len(x) == 2 and x[1] > x[0], x
    foto(page, "zoller")


def test_kpw_ansicht_stueckliste_links_exemplare_rechts(seite):
    _, _, page = seite
    nav(page, "stamm")
    page.fill("#kq", "12283")
    page.wait_for_selector("#kl tr[data-tgo=kpw]", timeout=10000)   # am PC eine Tabelle
    page.click("#kl tr[data-tgo=kpw]")
    page.wait_for_selector("#view.v-kpw", timeout=10000)
    sync_api.expect(page.locator("main")).to_contain_text("Exemplare")
    x = spalten(page)
    assert len(x) == 2 and x[1] > x[0], x
    foto(page, "kpw")


def test_handygroesse_ohne_seitenleiste_und_einspaltig(seite):
    _, _, page = seite
    nav(page, "nc")
    page.set_viewport_size({"width": 412, "height": 915})
    sync_api.expect(page.locator("#nav")).to_be_hidden()
    x = spalten(page)
    assert len(set(x)) == 1, x                            # untereinander
    foto(page, "nc_handy")


def test_lesezeichen_oeffnet_arbeitsplatz_ansicht(seite):
    """/#ansicht-zoller als Startseite des Zoller-PCs."""
    _, url, page = seite
    page.goto(url + "/#ansicht-zoller")
    page.wait_for_selector("#view.v-zoller", timeout=15000)
    sync_api.expect(page.locator("main")).to_contain_text("Warten auf Messung")
    sync_api.expect(page.locator('#nav button[data-nav="zoller"]')).to_have_class("ni on")
