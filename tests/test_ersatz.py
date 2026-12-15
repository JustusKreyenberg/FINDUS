"""Ersatzanforderung: anfordern mit Pflichtangaben, Priorität, Vorschlag, bereitstellen, Erledigt beim Einbau, Push."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import ersatz  # noqa: E402
import server  # noqa: E402

KAPUTT = "E0:04:01:00:00:00:00:01"   # steckt in #7044, T3, Einsatz für ABK 500
SCHWESTER = "E0:04:01:00:00:00:00:02"  # gleiches KPW, gemessen, im Lager
ROH = "E0:04:01:00:00:00:00:03"      # gleiches KPW, nicht gemessen
ANDERES = "E0:04:01:00:00:00:00:04"  # anderes KPW
MW = [{"ts": "2026-12-15T08:00:00", "q": "Zoller", "z": 152.3, "x": 12.0, "r": 6.0}]


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "kpw", "id": "10079", "d": {"id": "10079", "bez": "FR-D12"}},
        {"op": "set", "c": "auftraege", "id": "500-10", "d": {"doc": "500-10", "abk": "500", "ag": "10", "m": "7044",
                                                             "start": "2026-12-15T06:00", "wkz": [{"kw": "10079"}]}},
        {"op": "set", "c": "auftraege", "id": "600-10", "d": {"doc": "600-10", "abk": "600", "ag": "10", "m": "7158",
                                                             "start": "2099-01-01T06:00", "wkz": [{"kw": "20000"}]}},
        {"op": "set", "c": "exemplare", "id": SCHWESTER, "d": {"uid": SCHWESTER, "kw": "10079", "ort": "WR-A-03", "mw": MW}},
        {"op": "set", "c": "exemplare", "id": ROH, "d": {"uid": ROH, "kw": "10079", "ort": "WR-A-07", "mw": []}},
        {"op": "set", "c": "exemplare", "id": ANDERES, "d": {"uid": ANDERES, "kw": "20000", "ort": "WR-A-07", "mw": MW}},
        {"op": "set", "c": "exemplare", "id": KAPUTT, "d": {"uid": KAPUTT, "kw": "10079", "ort": "WR-B-12", "mw": MW,
                                                          "ziel": {"m": "7044", "abk": "500", "ag": "10"}}},
    ], wer="test")
    server.einbau(d, KAPUTT, "FINDUS:MA:7044", platz="3", wer="einr")
    return d


def alle(db, c):
    return [db.hole(c, i)[0] for i in db.finde(c, lambda d: True)]


def test_anfordern_per_chip(db):
    a = ersatz.anfordern(db, {"grund": "Bruch", "steht": True, "standmenge": "37"}, chip=KAPUTT, wer="einr")
    assert a["id"] == "EA-00001" and a["status"] == "offen" and not a["schon"]
    assert (a["kw"], a["m"], a["t"], a["abk"], a["ag"]) == ("10079", "7044", "3", "500", "10")
    assert a["steht"] and a["messpflicht"] and a["standmenge"] == 37 and a["bez"] == "FR-D12"
    assert "wer" not in a and "einr" not in json.dumps(a)                 # keine Person an der Anforderung
    assert [v["uid"] for v in a["vorschlaege"]] == [SCHWESTER, ROH]       # gemessen zuerst, das kaputte nicht
    assert any(b["typ"] == "Ersatzanforderung" for b in alle(db, "buchungen"))


def test_pflichtangaben(db):
    with pytest.raises(ValueError, match="Grund"):
        ersatz.anfordern(db, {"grund": ""}, chip=KAPUTT)
    with pytest.raises(ValueError, match="Sonstiges"):
        ersatz.anfordern(db, {"grund": "Sonstiges"}, chip=KAPUTT)
    with pytest.raises(ValueError, match="Maschine"):
        ersatz.anfordern(db, {"grund": "Bruch", "kw": "10079"})
    with pytest.raises(ValueError, match="Standmenge"):
        ersatz.anfordern(db, {"grund": "Bruch", "standmenge": "viel"}, chip=KAPUTT)


def test_doppelt_wird_nicht_neu_angelegt_aber_hochgestuft(db):
    a = ersatz.anfordern(db, {"grund": "normaler Verschleiß"}, chip=KAPUTT)
    assert not a["steht"]
    b = ersatz.anfordern(db, {"grund": "Bruch", "steht": True, "kw": "10079", "m": "7044"})
    assert b["schon"] and b["id"] == a["id"] and b["steht"]
    assert len(alle(db, "anforderungen")) == 1


def test_prioritaet(db):
    spaeter = ersatz.anfordern(db, {"grund": "normaler Verschleiß", "kw": "20000", "m": "7158"})
    jetzt = ersatz.anfordern(db, {"grund": "Bruch", "steht": False}, chip=KAPUTT)
    assert spaeter["bedarf_ab"].startswith("2099")                    # Auftrag beginnt erst später
    assert [x["id"] for x in ersatz.liste(db)] == [jetzt["id"], spaeter["id"]]
    steht = ersatz.anfordern(db, {"grund": "Kollision", "steht": True, "kw": "30000", "m": "7193"})
    assert ersatz.liste(db)[0]["id"] == steht["id"]                   # Maschine steht → ganz oben


def test_bereitstellen_und_einbau_erledigt(db):
    a = ersatz.anfordern(db, {"grund": "Bruch", "steht": True}, chip=KAPUTT)
    with pytest.raises(ValueError, match="angefordert ist"):
        ersatz.bearbeiten(db, {"id": a["id"], "aktion": "bereitstellen"}, chip=ANDERES, rollen=["werkzeugraum"])
    with pytest.raises(ValueError, match="für das Ersatz"):
        ersatz.bearbeiten(db, {"id": a["id"], "aktion": "bereitstellen"}, chip=KAPUTT, rollen=["werkzeugraum"])
    r = ersatz.bearbeiten(db, {"id": a["id"], "aktion": "bereitstellen"}, chip=ROH, rollen=["werkzeugraum"])
    assert r["ok"] is False and "nicht gemessen" in r["frage"]
    r = ersatz.bearbeiten(db, {"id": a["id"], "aktion": "bereitstellen"}, chip=SCHWESTER, rollen=["werkzeugraum"])
    assert r["ok"] and r["status"] == "bereit"
    assert db.hole("exemplare", SCHWESTER)[0]["ziel"] == {"m": "7044", "abk": "500", "ag": "10", "magazin": "1", "anf": a["id"]}
    # Defektes Werkzeug ausbauen, Ersatz per Scan einbauen → Anforderung erledigt
    db.schreiben([{"op": "update", "c": "exemplare", "id": KAPUTT, "d": {"ort": "Rückgaberegal", "t": None}}], wer="einr")
    e = server.einbau(db, SCHWESTER, "FINDUS:MA:7044", platz="3", wer="einr")
    assert e["ok"] and e["anforderung"] == a["id"] and "erledigt" in e["text"]
    x = db.hole("anforderungen", a["id"])[0]
    assert x["status"] == "erledigt" and set(x["zeiten"]) == {"angefordert", "uebernommen", "bereit", "erledigt"}
    assert ersatz.liste(db) == []


def test_einbau_ohne_bereitstellen_erledigt_auch(db):
    a = ersatz.anfordern(db, {"grund": "Bruch"}, chip=KAPUTT)
    server.einbau(db, SCHWESTER, "FINDUS:MA:7044", platz="4", trotzdem=True)   # Schwesterwerkzeug neben dem kaputten
    assert db.hole("anforderungen", a["id"])[0]["status"] == "erledigt"


def test_rechte_und_storno(db):
    a = ersatz.anfordern(db, {"grund": "Bruch"}, chip=KAPUTT)
    with pytest.raises(PermissionError):
        ersatz.bearbeiten(db, {"id": a["id"], "aktion": "uebernehmen"}, rollen=["bediener"])
    ersatz.bearbeiten(db, {"id": a["id"], "aktion": "bereitstellen"}, chip=SCHWESTER, rollen=["einrichter"])  # Spätschicht
    with pytest.raises(ValueError, match="Warum"):
        ersatz.bearbeiten(db, {"id": a["id"], "aktion": "storno"}, rollen=["bediener"])
    ersatz.bearbeiten(db, {"id": a["id"], "aktion": "storno", "grund": "Werkzeug doch in Ordnung"}, rollen=["bediener"])
    assert db.hole("anforderungen", a["id"])[0]["status"] == "storniert"
    assert db.hole("exemplare", SCHWESTER)[0].get("ziel") is None      # Bereitstellung aufgehoben
    with pytest.raises(ValueError, match="storniert"):
        ersatz.bearbeiten(db, {"id": a["id"], "aktion": "uebernehmen"}, rollen=["werkzeugraum"])


def test_nur_server_schreibt(db):
    with pytest.raises(ValueError, match="nur der Server"):
        db.schreiben([{"op": "set", "c": "anforderungen", "id": "EA-99999", "d": {"status": "erledigt"}}], wer="x")


def test_push_an_webhook(db):
    empfangen = []

    class W(BaseHTTPRequestHandler):
        def do_POST(self):
            empfangen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), W)
    threading.Thread(target=srv.handle_request, daemon=True).start()
    a = ersatz.anfordern(db, {"grund": "Bruch", "steht": True}, chip=KAPUTT)
    r = ersatz.melden(db, a, url=f"http://127.0.0.1:{srv.server_port}/", warten=True)
    srv.server_close()
    assert r["status"] == "gesendet" and "MASCHINE STEHT" in empfangen[0]["text"] and empfangen[0]["id"] == a["id"]
    assert db.hole("anforderungen", a["id"])[0]["push"]["status"] == "gesendet"
    assert ersatz.melden(db, a, url="") is None or os.environ.get("FINDUS_PUSH_URL")   # ohne URL: nichts
