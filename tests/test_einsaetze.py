"""Einsätze: Der Server öffnet und schließt sie selbst, sobald ein Exemplar auf eine Maschine kommt bzw. sie verlässt.
Dazu Stückzahlen und Preise aus Prodat über den Eingangsordner (kennzahlen_import.py)."""
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import importe  # noqa: E402
import server  # noqa: E402

U = "E0:04:01:00:00:00:00:01"


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": "WR-A-03", "t": None, "st": 100, "aktiv": True, "mw": []}},
        {"op": "set", "c": "auftraege", "id": "500-10", "d": {"doc": "500-10", "abk": "500", "ag": "10", "m": "7044",
                                                             "phase": "vorbereitet", "wkz": [{"kw": "10079", "standzeit": 60}]}},
    ], wer="test")
    return d


def einsaetze(db):
    return sorted((db.hole("einsaetze", i)[0] for i in db.finde("einsaetze", lambda d: True)), key=lambda e: e["id"])


def test_einbau_oeffnet_einsatz_mit_auftrag_und_soll_standzeit(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044", "t": 5}}], wer="wr")
    (e,) = einsaetze(db)
    assert (e["m"], e["t"], e["abk"], e["ag"], e["standzeit_soll_min"], e["st_von"], e["bis"]) == ("7044", 5, "500", "10", 60, 100, None)
    assert "wer" not in e                                            # keine Personen im Einsatz
    assert db.hole("exemplare", U)[0]["einsatz"] == e["id"]


def test_ausbau_schliesst_mit_werten_aus_dem_ausbau(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044", "t": 5, "abk": "500", "ag": "10"}}], wer="wr")
    mw = [{"q": "Ausbau #7044", "vz": -0.01, "vx": 0.002, "zustand": "verschlissen"}]
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "WR-A-03", "t": None, "st": 40, "mw": mw}}], wer="wr")
    (e,) = einsaetze(db)
    assert e["bis"] and (e["st_bis"], e["vz"], e["vx"], e["zustand"], e["ziel"]) == (40, -0.01, 0.002, "verschlissen", "WR-A-03")
    ex = db.hole("exemplare", U)[0]
    assert ex["einsatz"] is None and "abk" not in ex and "ag" not in ex


def test_umbuchen_auf_andere_maschine_schliesst_und_oeffnet(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044"}}], wer="wr")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7137", "t": 3}}], wer="wr")
    a, b = einsaetze(db)
    assert a["bis"] and a["ziel"] == "7137"
    assert b["m"] == "7137" and b["bis"] is None and b["abk"] is None   # an 7137 braucht kein Auftrag das KPW


def test_aenderung_ohne_ortswechsel_laesst_einsatz_offen(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044"}}], wer="wr")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"st": 80}}], wer="wr")
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": "7044", "st": 70}}], wer="wr")
    (e,) = einsaetze(db)
    assert e["bis"] is None and db.hole("exemplare", U)[0]["einsatz"] == e["id"]


def test_zerlegen_und_loeschen_schliessen(db):
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044"}}], wer="wr")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"aktiv": False, "ort": "zerlegt"}}], wer="wr")
    assert einsaetze(db)[0]["ziel"] == "zerlegt"


def test_einsaetze_schreibt_nur_der_server(db):
    with pytest.raises(ValueError):
        db.schreiben([{"op": "set", "c": "einsaetze", "id": "x", "d": {}}], wer="wr")


def test_rueckgabe_enthaelt_nur_eigene_operationen(db):
    res = db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044"}}], wer="wr")
    assert len(res) == 1 and res[0]["id"] == U


def test_lager_und_kiste_sind_keine_maschine():
    assert server.ist_maschine("7044") and not server.ist_maschine("A-03-02") and not server.ist_maschine("RK-00001")
    assert not server.ist_maschine("") and not server.ist_maschine(None)


# ------------------------------------------------------------------ Prodat: Stückzahlen und Preise

def _alt(p):
    t = time.time() - 120
    os.utime(p, (t, t))


def test_rueckmeldungen_und_preise_ueber_eingangsordner(tmp_path, monkeypatch, db):
    monkeypatch.setenv("FINDUS_DATEN", str(tmp_path / "daten"))
    importe.eingang_verarbeiten(db, log=lambda t: None)
    rm = tmp_path / "daten" / "eingang" / "rueckmeldungen" / "r.csv"
    rm.write_text("id;abk;ag;kst;anf;ende;stk;auss;ruest;ag_fertig;efftime_h;ba_minr\n"
                  "9001;500;10;7044;2026-12-14 06:00;2026-12-14 08:00;25;1;false;false;2,0;1234\n", encoding="utf-8")
    pr = tmp_path / "daten" / "eingang" / "preise" / "p.csv"
    pr.write_text("art;preis;datum;lieferant;bestellung\nBO-D6,8;12,50;2026-11-02;LIEF;777\nOHNE;0;;;\n", encoding="cp1252")
    _alt(rm), _alt(pr)
    erg = importe.eingang_verarbeiten(db, log=lambda t: None)
    assert erg["prodat_rueckmeldungen"]["status"] == "ok" and erg["prodat_preise"]["status"] == "ok"
    r = db.hole("rueckmeldungen", "9001")[0]
    assert (r["abk"], r["ag"], r["stk"], r["auss"], r["ruest"], r["ende"]) == ("500", "10", 25, 1, False, "2026-12-14T08:00")
    assert "ba_minr" not in r and "minr" not in r                    # keine Personenfelder
    assert db.hole("preise", "BO-D6,8")[0]["preis"] == 12.5
    assert db.hole("preise", "OHNE")[0] is None                       # Preis 0 wird nicht übernommen


def test_rueckmeldungen_sind_kein_vollstaendiger_export(tmp_path, monkeypatch, db):
    """Gleitendes Zeitfenster: Rückmeldungen, die im nächsten Export fehlen, bleiben stehen."""
    import datenqualitaet as dq
    a = {"rueckmeldungen": {str(i): {"id": str(i), "abk": "1", "ag": "10", "kst": "7044", "ende": "2026-12-01T10:00", "stk": 1}
                            for i in range(50)}}
    assert dq.abgleichen(db, a, "prodat_rueckmeldungen")["status"] == "ok"
    b = {"rueckmeldungen": {"99": {"id": "99", "abk": "1", "ag": "10", "kst": "7044", "ende": "2026-12-14T10:00", "stk": 1}}}
    erg = dq.abgleichen(db, b, "prodat_rueckmeldungen")
    assert erg["status"] == "ok" and erg["zaehler"]["entfallen"] == 0
    assert db.hole("rueckmeldungen", "0")[0] is not None
