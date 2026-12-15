"""Einbau an der Maschine: Buchen am Auftrag stellt nur bereit (ziel), erst Chip + Maschinen-QR bauen ein.
Ein- und Ausbau legen die Zeile für die Werkzeugtabelle der Steuerung als 'vorbereitet' an."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

U = "E0:04:01:00:00:00:00:01"
U2 = "E0:04:01:00:00:00:00:02"
MW = [{"ts": "2026-12-15T08:00:00", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": "RK-00001", "st": 100, "aktiv": True, "mw": MW,
                                                       "ziel": {"m": "7044", "t": "10079", "abk": "500", "ag": "10"}}},
        {"op": "set", "c": "exemplare", "id": U2, "d": {"uid": U2, "kw": "10080", "ort": "WR-A-03", "st": 100, "aktiv": True, "mw": []}},
        {"op": "set", "c": "auftraege", "id": "500-10", "d": {"doc": "500-10", "abk": "500", "ag": "10", "m": "7044",
                                                             "phase": "vorbereitet", "wkz": [{"kw": "10079"}, {"kw": "10080"}]}},
    ], wer="test")
    return d


def alle(db, c):
    return sorted((db.hole(c, i)[0] for i in db.finde(c, lambda d: True)), key=lambda e: str(e.get("id") or e.get("ts")))


def test_bereitstellen_ist_noch_kein_einbau(db):
    assert db.hole("exemplare", U)[0]["ort"] == "RK-00001"
    assert alle(db, "einsaetze") == [] and alle(db, "uebertragungen") == []


def test_einbau_per_scan(db):
    r = server.einbau(db, "FINDUS:MA:7044", U, wer="einr")      # Reihenfolge egal
    assert r["ok"] and r["t"] == "10079" and r["phase"] == "teil"
    e = db.hole("exemplare", U)[0]
    assert (e["ort"], e["t"], e.get("ziel")) == ("7044", "10079", None)
    (ein,) = alle(db, "einsaetze")
    assert (ein["m"], ein["abk"], ein["ag"]) == ("7044", "500", "10")
    (ue,) = alle(db, "uebertragungen")
    assert (ue["art"], ue["status"], ue["m"]) == ("einbau", "vorbereitet", "7044")
    assert ue["zeile"] == {"T": "10079", "NAME": "10079", "L": 152.341, "R": 6.001, "DL": 0, "DR": 0}
    assert any(b["typ"] == "Einbau" for b in alle(db, "buchungen"))


def test_zweiter_scan_ist_harmlos(db):
    server.einbau(db, U, "7044")
    assert server.einbau(db, U, "7044")["schon"]
    assert len(alle(db, "uebertragungen")) == 1


def test_hinweise_brauchen_bestaetigung(db):
    r = server.einbau(db, U2, "FINDUS:MA:7137")                  # nicht gemessen, kein Auftrag an 7137
    assert r["ok"] is False and "nicht gemessen" in r["frage"]
    assert db.hole("exemplare", U2)[0]["ort"] == "WR-A-03"
    r = server.einbau(db, U2, "7137", trotzdem=True)
    assert r["ok"] and "Ausnahme" in r["text"]
    r = server.einbau(db, U, "7137")
    assert r["ok"] is False and "vorgesehen für #7044" in r["frage"]


def test_belegte_t_nummer(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U2, "d": {"uid": U2, "kw": "10079", "ort": "7044", "t": "10079", "aktiv": True, "mw": MW}}], wer="t")
    with pytest.raises(ValueError, match="belegt"):
        server.einbau(db, U, "7044")


def test_ausbau_bereitet_zeile_freigeben_vor_und_auftrag_komplett(db):
    server.einbau(db, U, "7044")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U2, "d": {"mw": MW, "ziel": {"m": "7044", "abk": "500", "ag": "10"}}}], wer="t")
    assert server.einbau(db, U2, "7044")["phase"] == "maschine"
    assert db.hole("auftraege", "500-10")[0]["phase"] == "maschine"
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "WR-A-03", "t": None}}], wer="wr")
    aus = [x for x in alle(db, "uebertragungen") if x["art"] == "ausbau"]
    assert len(aus) == 1 and aus[0]["zeile"]["NAME"] == "10079" and aus[0]["uid"] == U


def test_uebertragungen_schreibt_nur_der_server(db):
    with pytest.raises(ValueError, match="nur der Server"):
        db.schreiben([{"op": "set", "c": "uebertragungen", "id": "1", "d": {}}], wer="browser")
