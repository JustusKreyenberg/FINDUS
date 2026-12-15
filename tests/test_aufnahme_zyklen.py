"""Auf- und Abbauten je Aufnahme (Spannzyklen) – für Lebensdauer und Wartungsintervalle, z. B. Schrumpffutter."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

U = "E0:04:01:00:00:00:00:07"
EX = {"uid": U, "kw": "10079", "bez": "FR-D8", "ort": "WR-A-03", "st": 100, "aktiv": True, "mw": []}


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([{"op": "set", "c": "aufnahmen", "id": U, "d": {"uid": U, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}}], wer="wr")
    return d


def zyklen(db):
    return db.hole("aufnahmen", U)[0].get("zyklen") or {}


def aufbauen(db, ts="2026-12-15T08:00:00Z"):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": dict(EX, zusammengebaut=ts)}], wer="wr")


def zerlegen(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"aktiv": False, "ort": "zerlegt"}}], wer="wr")


def test_aufbau_und_abbau_werden_gezaehlt(db):
    aufbauen(db)
    z = zyklen(db)
    assert (z["aufbau"], z["abbau"], z["seit_wartung"]) == (1, 0, 1) and z["letzter_aufbau"]
    zerlegen(db)
    aufbauen(db, "2026-12-15T10:00:00Z")
    zerlegen(db)
    z = zyklen(db)
    assert (z["aufbau"], z["abbau"], z["seit_wartung"]) == (2, 2, 2) and z["letzter_abbau"]


def test_aenderungen_am_aufgebauten_werkzeug_zaehlen_nicht(db):
    aufbauen(db)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044", "st": 80}}], wer="wr")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "WR-A-03"}}], wer="wr")
    assert zyklen(db)["aufbau"] == 1 and zyklen(db)["abbau"] == 0


def test_loeschen_zaehlt_als_abbau(db):
    aufbauen(db)
    db.schreiben([{"op": "delete", "c": "exemplare", "id": U}], wer="wr")
    assert zyklen(db)["abbau"] == 1


def test_altbestand_wird_aus_montagen_nachgezaehlt(db):
    for k in range(3):
        db.schreiben([{"op": "set", "c": "montagen", "id": f"m{k}", "d": dict(EX, zusammengebaut=f"2026-11-0{k + 1}T08:00:00Z", aktiv=True)}], wer="wr")
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": dict(EX, zusammengebaut="2026-12-01T08:00:00Z")}], wer="import")
    db.schreiben([{"op": "set", "c": "aufnahmen", "id": U, "d": {"uid": U, "typ": "500", "bez": "SCHR-D8x80"}}], wer="import")  # ohne Zähler
    # Zerlegen wie in der App: erst die Montage archivieren, dann das Exemplar deaktivieren
    db.schreiben([{"op": "set", "c": "montagen", "id": "m3", "d": dict(EX, zusammengebaut="2026-12-01T08:00:00Z", zerlegt="x")}], wer="wr")
    zerlegen(db)
    z = zyklen(db)
    assert (z["aufbau"], z["abbau"], z["nachgezaehlt"]) == (4, 4, True)


def test_zaehler_kann_der_browser_nicht_aendern(db):
    aufbauen(db)
    db.schreiben([{"op": "update", "c": "aufnahmen", "id": U, "d": {"zyklen": {"aufbau": 0}, "wartung_alle": 100, "inv": "H-17"}}], wer="wr")
    a = db.hole("aufnahmen", U)[0]
    assert a["zyklen"]["aufbau"] == 1 and a["wartung_alle"] == 100 and a["inv"] == "H-17"
    db.schreiben([{"op": "set", "c": "aufnahmen", "id": U, "d": {"uid": U, "bez": "SCHR-D8x80"}}], wer="wr")
    assert db.hole("aufnahmen", U)[0]["zyklen"]["aufbau"] == 1


def test_wartung_setzt_zaehler_seit_wartung_zurueck(db):
    db.schreiben([{"op": "update", "c": "aufnahmen", "id": U, "d": {"wartung_alle": 2}}], wer="wr")
    aufbauen(db), zerlegen(db)
    assert server.wartung_faellig(db.hole("aufnahmen", U)[0]) is None
    aufbauen(db)
    assert server.wartung_faellig(db.hole("aufnahmen", U)[0]) == "faellig"
    r = server.aufnahme_wartung(db, U, "Rundlauf 3 µm, Spannkraft ok", wer="wr")
    a = db.hole("aufnahmen", U)[0]
    assert r["bei_aufbau"] == 2 and a["zyklen"]["seit_wartung"] == 0 and a["zyklen"]["aufbau"] == 2
    assert a["wartungen"][-1]["notiz"].startswith("Rundlauf") and server.wartung_faellig(a) is None
    with pytest.raises(LookupError):
        server.aufnahme_wartung(db, "E0:04:01:00:00:00:00:99")


def test_bald_faellig_ab_90_prozent():
    a = {"wartung_alle": 10, "zyklen": {"seit_wartung": 9}}
    assert server.wartung_faellig(a) == "bald"
    assert server.wartung_faellig({"wartung_alle": "", "zyklen": {"seit_wartung": 99}}) is None
