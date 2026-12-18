"""Kern des FINDUS-Servers über HTTP geprüft, wie Handy und Browser ihn benutzen.

Jeder Test startet einen echten Server mit einer Wegwerf-Datenbank (SQLite) auf einem freien Port.
Geprüft wird, worauf sich der Pilot verlassen muss: Anmeldung, Rollenrechte, Schreiben als
alles-oder-nichts, Konflikte bei gleichzeitiger Änderung, Abgleich der Geräte, Lagerbelege.
"""
import http.client
import json
import os
import sys
import threading
import time
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402


class Client:
    """Kleiner HTTP-Client mit eigenem Sitzungs-Cookie (wie ein Gerät)."""

    def __init__(self, port):
        self.port, self.cookie = port, None

    def anfrage(self, methode, pfad, daten=None, roh=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        kopf = {"Content-Type": "application/json"}
        if self.cookie:
            kopf["Cookie"] = self.cookie
        body = roh if roh is not None else (json.dumps(daten).encode() if daten is not None else None)
        c.request(methode, pfad, body=body, headers=kopf)
        r = c.getresponse()
        inhalt = r.read()
        sc = r.getheader("Set-Cookie")
        if sc:
            self.cookie = sc.split(";")[0]
            self.set_cookie = sc
        c.close()
        try:
            return r.status, json.loads(inhalt or b"null")
        except ValueError:
            return r.status, inhalt

    def get(self, pfad):
        return self.anfrage("GET", pfad)

    def post(self, pfad, daten=None, roh=None):
        return self.anfrage("POST", pfad, daten, roh)

    def anmelden(self, kuerzel, pw):
        return self.post("/api/login", {"kuerzel": kuerzel, "passwort": pw})

    def schreiben(self, *ops):
        return self.post("/api/write", {"ops": list(ops)})


@pytest.fixture
def srv(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    for k, rolle in (("wr", "werkzeugraum"), ("le", "lesen"), ("ad", "admin")):
        db.benutzer_anlegen(k, f"Test {rolle}", rolle, "geheim-" + k)
    monkeypatch.setattr(server.H, "db", db)
    monkeypatch.setattr(server.H, "zoller_aus", {})
    monkeypatch.setattr(server.H, "haenel_aus", None)
    monkeypatch.setattr(server, "BELEG_KENNUNG", "findus")
    monkeypatch.setattr(server.time, "sleep", lambda s: None)   # falsches Passwort wartet sonst 1 s
    monkeypatch.setattr(server.H, "log_message", lambda *a: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    t = threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
    t.start()
    yield db, httpd.server_address[1]
    httpd.shutdown()
    httpd.server_close()


def angemeldet(port, kuerzel="wr"):
    c = Client(port)
    status, _ = c.anmelden(kuerzel, "geheim-" + kuerzel)
    assert status == 200
    return c


# ------------------------------------------------------------------ Oberfläche und Anmeldung

def test_oberflaeche_wird_ausgeliefert(srv):
    _, port = srv
    status, inhalt = Client(port).get("/")
    assert status == 200 and b"FINDUS" in inhalt


def test_keine_dateien_ausserhalb_von_static(srv):
    _, port = srv
    for pfad in ("/static/../server.py", "/static/..%2Fserver.py", "/static/%2e%2e/server.py"):
        status, inhalt = Client(port).get(pfad)
        assert status == 404, pfad
        assert b"import" not in (inhalt if isinstance(inhalt, bytes) else b"")


def test_ohne_anmeldung_kein_zugriff(srv):
    _, port = srv
    c = Client(port)
    assert c.get("/api/me")[0] == 401
    assert c.get("/api/sync?since=0")[0] == 401
    assert c.schreiben({"op": "set", "c": "kpw", "id": "1", "d": {}})[0] == 401


def test_falsches_passwort_und_unbekanntes_kuerzel(srv):
    _, port = srv
    assert Client(port).anmelden("wr", "falsch")[0] == 401
    assert Client(port).anmelden("gibtsnicht", "geheim-wr")[0] == 401


def test_anmeldung_sitzung_und_cookie(srv):
    _, port = srv
    c = Client(port)
    status, me = c.anmelden("  WR ", "geheim-wr")          # Leerzeichen und Großschreibung egal
    assert status == 200 and {k: me[k] for k in ("id", "name", "rolle")} == {"id": "wr", "name": "Test werkzeugraum", "rolle": "werkzeugraum"}
    assert me["rollen"] == ["werkzeugraum"] and me["schreiben"] and not me["admin"]
    assert "HttpOnly" in c.set_cookie and "SameSite=Lax" in c.set_cookie
    assert c.get("/api/me") == (200, me)


def test_cookie_secure_hinter_https(srv):
    _, port = srv
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    conn.request("POST", "/api/login", body=json.dumps({"kuerzel": "wr", "passwort": "geheim-wr"}),
                  headers={"Content-Type": "application/json", "X-Forwarded-Proto": "https"})
    r = conn.getresponse()
    r.read()
    assert "Secure" in r.getheader("Set-Cookie")


def test_passwort_nur_als_hash_gespeichert(srv):
    db, _ = srv
    pw = db.q("SELECT passwort_hash FROM benutzer WHERE kuerzel='wr'", one=True)[0]
    assert "geheim-wr" not in pw and pw.startswith("pbkdf2$")


def test_abmelden_beendet_sitzung(srv):
    _, port = srv
    c = angemeldet(port)
    alt = c.cookie
    assert c.post("/api/logout")[0] == 200
    c.cookie = alt                                          # altes Cookie nochmal benutzen
    assert c.get("/api/me")[0] == 401


def test_abgelaufene_sitzung(srv):
    db, port = srv
    c = angemeldet(port)
    db.q("UPDATE sitzung SET gueltig_bis_unix=?", (time.time() - 1,))
    db.con.commit()
    assert c.get("/api/me")[0] == 401


def test_deaktivierter_benutzer(srv):
    db, port = srv
    c = angemeldet(port)
    db.q("UPDATE {T}benutzer SET ist_aktiv=? WHERE kuerzel='wr'", (False,))
    db.con.commit()
    assert c.get("/api/me")[0] == 401                       # laufende Sitzung endet sofort
    assert Client(port).anmelden("wr", "geheim-wr")[0] == 401


# ------------------------------------------------------------------ Rollen

def test_rolle_lesen_darf_nur_lesen(srv):
    _, port = srv
    c = angemeldet(port, "le")
    assert c.get("/api/sync?since=0")[0] == 200
    assert c.schreiben({"op": "set", "c": "kpw", "id": "1", "d": {}})[0] == 403
    assert c.post("/api/zoller/einmessen", {"uid": "E0"})[0] == 403


# ------------------------------------------------------------------ Schreiben und Abgleich

def test_schreiben_und_abgleich_der_geraete(srv):
    _, port = srv
    a, b = angemeldet(port, "wr"), angemeldet(port, "ad")
    status, start = b.get("/api/sync?since=0")
    assert status == 200
    stand = start["nr"]

    assert a.schreiben({"op": "set", "c": "kpw", "id": "10067", "d": {"bez": "FR-D10"}})[0] == 200
    _, neu = b.get(f"/api/sync?since={stand}")              # anderes Gerät sieht die Änderung
    assert [(d["c"], d["id"], d["d"], d["v"]) for d in neu["docs"]] == [("kpw", "10067", {"bez": "FR-D10"}, 1)]
    assert b.get(f"/api/sync?since={neu['nr']}")[1]["docs"] == []   # danach nichts doppelt

    assert a.schreiben({"op": "update", "c": "kpw", "id": "10067", "d": {"standard": True}})[0] == 200
    _, upd = b.get(f"/api/sync?since={neu['nr']}")
    assert upd["docs"][0]["d"] == {"bez": "FR-D10", "standard": True} and upd["docs"][0]["v"] == 2


def test_feld_loeschen_und_dokument_loeschen(srv):
    _, port = srv
    c = angemeldet(port)
    c.schreiben({"op": "set", "c": "kpw", "id": "1", "d": {"a": 1, "b": 2}})
    c.schreiben({"op": "update", "c": "kpw", "id": "1", "d": {"b": {"__delete__": True}}})
    _, s = c.get("/api/sync?since=0&c=kpw")
    assert s["docs"][0]["d"] == {"a": 1}
    stand = s["nr"]
    c.schreiben({"op": "delete", "c": "kpw", "id": "1"})
    _, s2 = c.get(f"/api/sync?since={stand}")
    assert s2["docs"][0]["d"] is None                       # Geräte erfahren vom Löschen
    assert c.get("/api/sync?since=0&c=kpw")[1]["docs"] == []  # Erstabruf zeigt Gelöschtes nicht


def test_alles_oder_nichts(srv):
    _, port = srv
    c = angemeldet(port)
    status, antwort = c.schreiben({"op": "set", "c": "kpw", "id": "ok", "d": {}},
                                  {"op": "set", "c": "gibtsnicht", "id": "x", "d": {}})
    assert status == 400 and "Sammlung" in antwort["fehler"]
    assert c.get("/api/sync?since=0&c=kpw")[1]["docs"] == []   # auch die gültige Operation fehlt


def test_konflikt_bei_gleichzeitiger_aenderung(srv):
    _, port = srv
    a, b = angemeldet(port, "wr"), angemeldet(port, "ad")
    a.schreiben({"op": "set", "c": "exemplare", "id": "E0:01", "d": {"ort": "Regal"}})
    # beide haben Version 1 gesehen; a bucht zuerst
    assert a.schreiben({"op": "update", "c": "exemplare", "id": "E0:01", "ifVersion": 1, "d": {"ort": "WR-A-01"}})[0] == 200
    status, antwort = b.schreiben({"op": "update", "c": "exemplare", "id": "E0:01", "ifVersion": 1, "d": {"ort": "WR-A-02"}})
    assert status == 409 and "geändert" in antwort["fehler"]
    assert a.get("/api/sync?since=0&c=exemplare")[1]["docs"][0]["d"]["ort"] == "WR-A-01"


def test_update_auf_fehlendes_dokument(srv):
    _, port = srv
    status, _ = angemeldet(port).schreiben({"op": "update", "c": "kpw", "id": "nix", "d": {"a": 1}})
    assert status == 409


def test_ungueltige_eingaben(srv):
    _, port = srv
    c = angemeldet(port)
    assert c.schreiben({"op": "loeschenalles", "c": "kpw", "id": "1"})[0] == 400
    assert c.schreiben({"op": "set", "c": "kpw", "id": "x" * 201, "d": {}})[0] == 400
    assert c.post("/api/write", roh=b"kein json")[0] == 400
    # zu große Anfrage: Server lehnt schon anhand der angekündigten Länge ab, ohne sie zu lesen
    conn = http.client.HTTPConnection("127.0.0.1", c.port, timeout=10)
    conn.putrequest("POST", "/api/write")
    conn.putheader("Cookie", c.cookie)
    conn.putheader("Content-Length", "2000001")
    conn.endheaders()
    assert conn.getresponse().status == 413


def test_buchung_traegt_immer_den_angemeldeten_benutzer(srv):
    _, port = srv
    c = angemeldet(port, "wr")
    c.schreiben({"op": "add", "c": "buchungen", "d": {"typ": "Auftrag", "wer": "jemand-anders"}})
    docs = c.get("/api/sync?since=0&c=buchungen")[1]["docs"]
    assert docs[0]["d"]["wer"] == "wr"


def test_ergaenzen_behaelt_vorhandene_felder(srv):
    """Neu-Import aus Prodat/WinTool (merge) darf Phase, Werkzeugliste und Kennzeichen nicht löschen."""
    _, port = srv
    c = angemeldet(port)
    c.schreiben({"op": "set", "c": "auftraege", "id": "118146-20", "d": {"menge": 10, "phase": "gerüstet"}})
    c.schreiben({"op": "merge", "c": "auftraege", "id": "118146-20", "d": {"menge": 12}})
    d = c.get("/api/sync?since=0&c=auftraege")[1]["docs"][0]["d"]
    assert d == {"menge": 12, "phase": "gerüstet"}


# ------------------------------------------------------------------ Lagerbelege

def test_lagerbeleg_nummer_vergibt_der_server(srv):
    _, port = srv
    c = angemeldet(port, "wr")
    for _ in range(2):
        status, _ = c.schreiben({"op": "add", "c": "lagerbelege", "d": {
            "kennung": "VOM-GERAET", "status": "gesendet", "kst": "7044", "abk": "118146",
            "pos": [{"art": "123456", "hl": "HL-123456", "menge": 2}]}})
        assert status == 200
    belege = sorted((d["d"] for d in c.get("/api/sync?since=0&c=lagerbelege")[1]["docs"]), key=lambda b: b["kennung"])
    assert [b["kennung"] for b in belege] == ["FINDUS-00001", "FINDUS-00002"]
    b = belege[0]
    assert b["status"] == "vorbereitet" and b["wer"] == "wr"   # Testphase: nichts gesendet
    assert b["job"] == '"FINDUS-00001"\r\n"HL-123456";"-";2\r\n'
    assert b["prodat"] == [{"l_aknr": "123456", "l_lgort": "HU | WKZ", "l_abgg": 2,
                            "l_ks_abt": "7044", "abk": "118146", "l_azutx": "FINDUS-00001"}]


def test_lagerbeleg_ohne_haenel_ordner_schreibt_keine_datei(srv, tmp_path):
    _, port = srv
    angemeldet(port).schreiben({"op": "add", "c": "lagerbelege", "d": {"pos": [{"art": "1", "menge": 1}]}})
    assert not list(tmp_path.glob("*.job"))


# ------------------------------------------------------------------ Benutzerverwaltung (Admin)

def test_nur_admin_sieht_und_aendert_benutzer(srv):
    _, port = srv
    wr = angemeldet(port, "wr")
    assert wr.get("/api/benutzer")[0] == 403
    assert wr.post("/api/benutzer", {"kuerzel": "xx", "name": "X", "rollen": ["admin"], "passwort": "12345678"})[0] == 403
    ad = angemeldet(port, "ad")
    st, r = ad.get("/api/benutzer")
    assert st == 200 and {b["kuerzel"] for b in r["benutzer"]} == {"ad", "le", "wr"}
    assert "meister" in {x["id"] for x in r["rollen"]}


def test_admin_legt_benutzer_mit_mehreren_rollen_an(srv):
    _, port = srv
    ad = angemeldet(port, "ad")
    st, r = ad.post("/api/benutzer", {"kuerzel": "EB1", "name": "Einrichter Test", "rollen": ["bediener", "einrichter"], "passwort": "geheim-eb1"})
    assert st == 200 and r["neu"] and r["kuerzel"] == "eb1" and r["rollen"] == ["einrichter", "bediener"]
    c = Client(port)
    assert c.anmelden("eb1", "geheim-eb1")[0] == 200
    me = c.get("/api/me")[1]
    assert me["rollen"] == ["einrichter", "bediener"] and me["schreiben"] and not me["admin"]
    assert me["rollen_namen"] == ["Einrichter", "Bediener"]


def test_rollenwechsel_wirkt_sofort(srv):
    _, port = srv
    wr = angemeldet(port, "wr")
    assert wr.schreiben({"op": "set", "c": "kpw", "id": "1", "d": {}})[0] == 200
    ad = angemeldet(port, "ad")
    assert ad.post("/api/benutzer", {"kuerzel": "wr", "name": "Test werkzeugraum", "rollen": ["controller"]})[0] == 200
    assert wr.schreiben({"op": "set", "c": "kpw", "id": "2", "d": {}})[0] == 403   # Controlling liest nur
    assert wr.anmelden("wr", "geheim-wr")[0] == 200                               # altes Passwort bleibt


def test_deaktivieren_und_passwort_zuruecksetzen_beendet_sitzung(srv):
    _, port = srv
    wr = angemeldet(port, "wr")
    ad = angemeldet(port, "ad")
    assert ad.post("/api/benutzer", {"kuerzel": "wr", "name": "W", "rollen": ["werkzeugraum"], "passwort": "neu-12345"})[0] == 200
    assert wr.get("/api/me")[0] == 401
    assert Client(port).anmelden("wr", "neu-12345")[0] == 200
    assert ad.post("/api/benutzer", {"kuerzel": "wr", "name": "W", "rollen": ["werkzeugraum"], "aktiv": False})[0] == 200
    assert Client(port).anmelden("wr", "neu-12345")[0] == 401


def test_letzter_admin_bleibt(srv):
    db, port = srv
    ad = angemeldet(port, "ad")
    st, r = ad.post("/api/benutzer", {"kuerzel": "ad", "name": "A", "rollen": ["werkzeugraum"]})
    assert st == 400 and "Administrator" in r["fehler"]
    assert ad.post("/api/benutzer", {"kuerzel": "ad", "name": "A", "rollen": ["admin"], "aktiv": False})[0] == 400
    assert ad.get("/api/me")[1]["admin"]                                          # nichts geändert


def test_benutzer_pruefungen(srv):
    _, port = srv
    ad = angemeldet(port, "ad")
    for daten, text in [
        ({"kuerzel": "x", "name": "X", "rollen": ["lesen"], "passwort": "12345678"}, "Kürzel"),
        ({"kuerzel": "neu", "name": "", "rollen": ["lesen"], "passwort": "12345678"}, "Name"),
        ({"kuerzel": "neu", "name": "N", "rollen": [], "passwort": "12345678"}, "Rolle"),
        ({"kuerzel": "neu", "name": "N", "rollen": ["chef"], "passwort": "12345678"}, "Unbekannte Rolle"),
        ({"kuerzel": "neu", "name": "N", "rollen": ["lesen"], "passwort": "kurz"}, "8 Zeichen"),
        ({"kuerzel": "neu", "name": "N", "rollen": ["lesen"]}, "Passwort"),
    ]:
        st, r = ad.post("/api/benutzer", daten)
        assert st == 400 and text in r["fehler"], (daten, r)


def test_eigenes_passwort_aendern(srv):
    _, port = srv
    le = angemeldet(port, "le")
    assert le.post("/api/passwort", {"alt": "falsch", "neu": "neues-pw-1"})[0] == 403
    assert le.post("/api/passwort", {"alt": "geheim-le", "neu": "kurz"})[0] == 400
    assert le.post("/api/passwort", {"alt": "geheim-le", "neu": "neues-pw-1"})[0] == 200
    assert Client(port).anmelden("le", "neues-pw-1")[0] == 200


def test_alte_rolle_maschine_wird_einrichter_und_bediener(srv):
    db, port = srv
    db.benutzer_anlegen("ma", "Maschine alt", "maschine", "geheim-ma")
    db.q("UPDATE benutzer SET rolle='maschine' WHERE kuerzel='ma'"); db.con.commit()   # Altbestand
    me = angemeldet(port, "ma").get("/api/me")[1]
    assert me["rollen"] == ["einrichter", "bediener"] and me["schreiben"]


# ------------------------------------------------------------------ Ersatz: Abfrage für die Android-Hintergrundmeldung

def test_ersatz_offen_fuer_app_nur_werkzeugraum(srv):
    db, port = srv
    ersatz_mod = sys.modules["ersatz"]
    ersatz_mod.anfordern(db, {"kw": "10079", "m": "7044", "grund": "Bruch", "steht": True}, wer="test")
    status, d = angemeldet(port, "wr").get("/api/ersatz/offen")
    assert status == 200 and len(d["offen"]) == 1
    assert d["offen"][0]["steht"] is True and "10079" in d["offen"][0]["text"] and d["offen"][0]["id"].startswith("EA-")
    assert angemeldet(port, "ad").get("/api/ersatz/offen")[0] == 200
    assert angemeldet(port, "le").get("/api/ersatz/offen")[0] == 403
    assert Client(port).get("/api/ersatz/offen")[0] == 401
    ersatz_mod.bearbeiten(db, {"id": d["offen"][0]["id"], "aktion": "uebernehmen"}, rollen=["werkzeugraum"], wer="wr")
    assert angemeldet(port, "wr").get("/api/ersatz/offen")[1]["offen"] == []     # übernommen = nicht mehr offen
