"""Oberfläche im Browser durchgespielt – Rolle Einrichter, Handygröße (412 px), gegen einen echten Server.

Automatisiert einen Teil des Regressionstests Einrichter (docs/analysen/REGRESSION-EINRICHTER.md):
  Befund 1  Meldungen des Servers erscheinen (nicht nur „Speichern fehlgeschlagen“)
  Befund 2  Ausbau „direkt auf andere Maschine“ läuft durch die Einbau-Prüfung (belegter Platz sperrt)
  Befund 3  Ausbau wählt ohne Folgebedarf „Komplett einlagern“ vor, nie „Zerlegen“
Dazu: Anmeldung, Startseite der Rolle, Werkzeugpass über den Chip-Link.

Braucht Playwright mit Chromium (pip install playwright && python -m playwright install --with-deps chromium).
Fehlt es, wird der Test übersprungen; die automatische Prüfung installiert es.
"""
import os
import sys
import threading
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

sync_api = pytest.importorskip("playwright.sync_api")

U1 = "E0:04:01:00:00:00:01:01"   # KPW 12283 an #7044 T1, Bedarf an #7158
U2 = "E0:04:01:00:00:00:01:02"   # KPW 10080 an #7158 T1
U3 = "E0:04:01:00:00:00:01:03"   # KPW 10081 an #7044 T3, kein Folgebedarf
MW = [{"ts": "2026-12-15T08:00:00Z", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]


@pytest.fixture
def app(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.benutzer_anlegen("einr", "Test Einrichter", "einrichter", "geheim-einr")
    db.schreiben([
        {"op": "set", "c": "kpw", "id": k, "d": {"id": k, "bez": b}} for k, b in
        (("12283", "Fräser D12"), ("10080", "Bohrer D8,5"), ("10081", "Senker D10"))
    ] + [
        {"op": "set", "c": "exemplare", "id": U1, "d": {"uid": U1, "kw": "12283", "ort": "7044", "t": "1", "st": 90, "aktiv": True, "mw": MW}},
        {"op": "set", "c": "exemplare", "id": U2, "d": {"uid": U2, "kw": "10080", "ort": "7158", "t": "1", "st": 90, "aktiv": True, "mw": MW}},
        {"op": "set", "c": "exemplare", "id": U3, "d": {"uid": U3, "kw": "10081", "ort": "7044", "t": "3", "st": 90, "aktiv": True, "mw": MW}},
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"doc": "600-20", "abk": "600", "ag": "20", "m": "7158", "phase": "offen",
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
def seite(app, tmp_path):
    db, url = app
    with sync_api.sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:                       # Chromium nicht installiert
            pytest.skip(f"Chromium für Playwright fehlt: {e}")
        ctx = browser.new_context(viewport={"width": 412, "height": 915}, locale="de-DE")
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
    """Anmelden und auf die Startseite warten. Auf einem langsamen Prüfrechner kann der erste Versuch hängen
    (Seite lädt nach der Anmeldung neu) – dann noch einmal, bevor der Test scheitert."""
    for n in range(versuche):
        page.goto(url + "/")
        try:
            page.wait_for_selector('#ak, :text("Für dich")', timeout=15000)
            if not page.locator("#ak").count():
                return                                   # schon angemeldet
            page.fill("#ak", "einr")
            page.fill("#ap", "geheim-einr")
            page.click("#anm button")
            page.wait_for_selector("text=Für dich", timeout=20000)
            return
        except sync_api.TimeoutError:
            if n == versuche - 1:
                raise AssertionError("Anmeldung/Startseite kommt nicht: " + page.locator("body").inner_text()[:300])


def pass_oeffnen(page, url, uid):
    page.goto(url + "/#chip-" + uid.replace(":", ""))
    page.wait_for_selector(".pass .kw", timeout=10000)


def ausbau_oeffnen(page, url, uid):
    """Der Chip-Link öffnet den Pass beim Start und nach dem ersten Abgleich noch einmal – deshalb bis zu dreimal tippen."""
    pass_oeffnen(page, url, uid)
    for _ in range(3):
        page.click("button[data-go=ausbau]")
        try:
            page.wait_for_selector("input[name=az]", timeout=3000)
            page.wait_for_timeout(500)
            if page.locator("input[name=az]").count():
                return
        except sync_api.TimeoutError:
            pass
    raise AssertionError("Ansicht „Ausbauen“ öffnet nicht")


def toast(page, text):
    sync_api.expect(page.locator("#toast")).to_contain_text(text, timeout=10000)


def test_startseite_einrichter(seite):
    _, _, page = seite
    sync_api.expect(page.locator("main")).to_contain_text("Einrichter")


def test_befund3_ausbau_ohne_bedarf_waehlt_einlagern(seite):
    _, url, page = seite
    ausbau_oeffnen(page, url, U3)
    assert page.locator("input[name=az]:checked").get_attribute("value") == "lager"


def test_ausbau_mit_bedarf_schlaegt_andere_maschine_vor(seite):
    _, url, page = seite
    ausbau_oeffnen(page, url, U1)
    assert page.locator("input[name=az]:checked").get_attribute("value") == "masch"
    assert page.locator("#am").input_value() == "7158"


def test_befund2_ausbau_auf_belegten_platz_wird_gesperrt_mit_meldung(seite):
    db, url, page = seite
    ausbau_oeffnen(page, url, U1)
    page.fill("#at", "1")                                # T1 an #7158 ist belegt
    page.click("button[data-act=ausbauen]")
    toast(page, "schon belegt")                         # Befund 1: Meldung des Servers kommt an
    e = db.hole("exemplare", U1)[0]
    assert (e["ort"], e["t"]) == ("7044", "1")         # nicht doppelt auf T1 gebucht
    assert e["mw"][-1]["q"] == "Ausbau #7044"          # Ausbauwerte sind festgehalten


def test_befund2_ausbau_auf_andere_maschine_baut_per_pruefung_ein(seite):
    db, url, page = seite
    ausbau_oeffnen(page, url, U1)
    page.fill("#avz", "-0,01")
    page.click("button[data-act=ausbauen]")
    toast(page, "eingebaut")
    e = db.hole("exemplare", U1)[0]
    assert (e["ort"], e["t"], e.get("ziel")) == ("7158", "2", None)   # nächster freier Platz
    einsaetze = [db.hole("einsaetze", i)[0] for i in db.finde("einsaetze", lambda d: d.get("uid") == U1)]
    alt = next(x for x in einsaetze if x["m"] == "7044")
    neu = next(x for x in einsaetze if x["m"] == "7158")
    assert alt["bis"] and alt["vz"] == -0.01 and neu["bis"] is None and neu["abk"] == "600"
    zeilen = [db.hole("uebertragungen", i)[0] for i in db.finde("uebertragungen", lambda d: d.get("uid") == U1)]
    assert {(z["m"], z["art"]) for z in zeilen} >= {("7044", "ausbau"), ("7158", "einbau")}
