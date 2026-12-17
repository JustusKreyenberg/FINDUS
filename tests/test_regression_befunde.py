"""Befunde aus den Regressionstests als feste Tests (Regel: jeder Befund wird ein Test, dann kommt er nicht wieder).

Quelle: docs/analysen/REGRESSION-EINRICHTER.md (15.12.2026) und die Prüfung gegen PostgreSQL (16.12.2026).
Läuft wie alle Tests gegen SQLite und – in der automatischen Prüfung – zusätzlich gegen PostgreSQL (tests/conftest.py).
"""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402
import datenqualitaet as dq  # noqa: E402

U1 = "E0:04:01:00:00:00:01:01"
U2 = "E0:04:01:00:00:00:01:02"
U3 = "E0:04:01:00:00:00:01:03"
MW = [{"ts": "2026-12-15T08:00:00", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "exemplare", "id": U1, "d": {"uid": U1, "kw": "12283", "ort": "7044", "t": "1", "aktiv": True, "mw": MW}},
        {"op": "set", "c": "exemplare", "id": U2, "d": {"uid": U2, "kw": "10080", "ort": "7158", "t": "1", "aktiv": True, "mw": MW}},
        {"op": "set", "c": "exemplare", "id": U3, "d": {"uid": U3, "kw": "10081", "ort": "WR-A-03", "aktiv": True, "mw": MW}},
    ], wer="test", intern=True)
    return d


def alle(db, c):
    return [db.hole(c, i)[0] for i in db.finde(c, lambda d: True)]


# ---------------------------------------------------------------- Befund 2: Ausbau „direkt auf andere Maschine“
def test_befund2_browser_darf_nicht_direkt_in_maschine_buchen(db):
    """Der Browser (/api/write) bucht kein Exemplar mehr auf eine Maschine – nur der Einbau-Scan."""
    with pytest.raises(ValueError, match="nur per Scan an der Maschine"):
        db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"ort": "7158", "t": "1"}}], wer="einr", browser=True)
    assert db.hole("exemplare", U1)[0]["ort"] == "7044"            # nichts geschrieben
    # Ausbau ins Lager und Änderungen an derselben Maschine bleiben erlaubt
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"st": 70}}], wer="einr", browser=True)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"ort": "WR-A-03", "t": None}}], wer="einr", browser=True)


def test_befund2_einbau_auf_belegten_platz_wird_abgewiesen(db):
    """Der Weg, den der Ausbau jetzt nimmt (/api/einbau), sperrt einen belegten Platz."""
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"ort": "WR-A-03", "t": None}}], wer="einr", browser=True)
    with pytest.raises(ValueError, match="T1 an #7158 ist schon belegt"):
        server.einbau(db, U1, "FINDUS:MA:7158", trotzdem=True, platz="1", wer="einr")
    r = server.einbau(db, U1, "FINDUS:MA:7158", trotzdem=True, wer="einr")   # ohne Platz: nächster freier
    assert r["ok"] and r["t"] == "2"


def test_platz_eindeutig_auf_jedem_schreibweg(db):
    """Regel_PlatzEindeutig gilt auch für Server-interne Schreibvorgänge (z. B. späterer Übertragungsdienst)."""
    with pytest.raises(ValueError, match="schon belegt"):
        db.schreiben([{"op": "set", "c": "exemplare", "id": U3,
                       "d": {"uid": U3, "kw": "10081", "ort": "7044", "t": "1", "aktiv": True}}], wer="t", intern=True)
    # anderes Magazin (EMCO Twin/Duoturn) ist ein anderer Platz
    db.schreiben([{"op": "set", "c": "exemplare", "id": U3,
                   "d": {"uid": U3, "kw": "10081", "ort": "7044", "t": "1", "magazin": "2", "aktiv": True}}], wer="t", intern=True)


def test_datenbank_sichert_den_platz_selbst(db):
    """Letzte Sicherung: der eindeutige Index greift auch, wenn jemand an server.py vorbei schreibt."""
    js = db.dump({"uid": U3, "kw": "10081", "ort": "7044", "t": "1", "aktiv": True})
    with pytest.raises(Exception) as fehler:
        db.q("INSERT INTO {T}dokument(sammlung,id,daten,version,nr,ist_geloescht,geaendert_am) "
             "VALUES('exemplare',?,CAST(? AS {J}),1,999,?,?)", (U3 + "X", js, False, "jetzt"))
    db.con.rollback()
    assert "unique" in str(fehler.value).lower() or "exemplar_platz_eindeutig" in str(fehler.value)


# ---------------------------------------------------------------- Befund 6: Import öffnet Übertragungen
def test_befund6_import_legt_altbestand_an_nicht_vorbereitet(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U3,
                   "d": {"uid": U3, "kw": "10079", "ort": "7066", "t": "10079", "aktiv": True}}], wer="import:wintool")
    e = db.hole("exemplare", U3)[0]
    assert e["altbestand"] is True
    (ue,) = [u for u in alle(db, "uebertragungen") if u["uid"] == U3]
    assert ue["status"] == "altbestand"                              # wird nie in die Steuerung geschrieben
    (ein,) = [x for x in alle(db, "einsaetze") if x["uid"] == U3]
    assert ein["altbestand"] is True                                  # Controlling kann ihn herausfiltern
    # Normaler Ausbau danach: Freigabe an der Steuerung ist echt, das Kennzeichen fällt weg
    db.schreiben([{"op": "update", "c": "exemplare", "id": U3, "d": {"ort": "WR-A-03", "t": None}}], wer="einr", browser=True)
    assert "altbestand" not in db.hole("exemplare", U3)[0]
    aus = [u for u in alle(db, "uebertragungen") if u["uid"] == U3 and u["art"] == "ausbau"]
    assert aus and aus[0]["status"] == "vorbereitet"


def test_altbestand_doppelt_belegt_meldet_dq25(db):
    """Altdaten dürfen doppelte Plätze haben (sonst bricht der Import ab) – die Datenqualität meldet sie."""
    db.schreiben([{"op": "set", "c": "exemplare", "id": U3,
                   "d": {"uid": U3, "kw": "10081", "ort": "7044", "t": "1", "aktiv": True}}], wer="import")
    offen = dq.pruefen(db)
    assert offen.get("DQ26") == 2


# ---------------------------------------------------------------- PostgreSQL: jsonb kommt als dict
def test_lade_liefert_eigene_kopie():
    """Unter PostgreSQL liefert psycopg jsonb als dict. Ohne Kopie waren alter und neuer Stand in schreiben()
    dasselbe Objekt: Ausbau schloss keinen Einsatz, Abbauten wurden nicht gezählt (gefunden 16.12.2026)."""
    roh = {"ort": "7044", "mw": [{"z": 1}]}
    k = server.DB.lade(roh)
    k["ort"] = "WR"
    k["mw"][0]["z"] = 2
    assert roh == {"ort": "7044", "mw": [{"z": 1}]}


def test_ausbau_schliesst_einsatz_und_zaehlt_abbau(db):
    """Der Fehler oben, von außen gesehen – schlägt ohne Kopie nur unter PostgreSQL fehl."""
    db.schreiben([{"op": "set", "c": "aufnahmen", "id": U1, "d": {"uid": U1, "bez": "SF HSK63"}}], wer="t", intern=True)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"ort": "WR-A-03", "t": None}}], wer="einr", browser=True)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"aktiv": False, "ort": "zerlegt"}}], wer="einr", browser=True)
    (ein,) = [x for x in alle(db, "einsaetze") if x["uid"] == U1]
    assert ein["bis"] and ein["ziel"] == "WR-A-03"
    assert db.hole("aufnahmen", U1)[0]["zyklen"]["abbau"] >= 1
