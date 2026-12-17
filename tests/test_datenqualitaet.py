"""Importabgleich (Herkunft, Feldhoheit, entfallen, Schutz, Probelauf) und Regelkatalog der Datenqualität."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import datenqualitaet as dq  # noqa: E402
import server  # noqa: E402


def neue_db(tmp_path):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    return db


def kpw(i, **kw):
    d = {"id": i, "bez": f"FR-D{i[-1]}", "komp": [{"pos": 1, "nr": "A1", "bez": "Aufnahme"}],
         "mess": [{"nr": 1, "z": 100, "x": 10, "zmin": 99.9, "zmax": 100.1}]}
    d.update(kw)
    return d


def wintool(*ids, **extra):
    return {"kpw": {i: kpw(i) for i in ids}, **extra}


def zeilen(db, sql):
    with db.lock:
        r = db.q(sql, all=True)
        db.con.commit()
    return r


def test_erster_lauf_und_unveraendert(tmp_path):
    db = neue_db(tmp_path)
    erg = dq.abgleichen(db, wintool("10001", "10002"), "wintool")
    assert erg["status"] == "ok" and erg["zaehler"]["neu"] == 2
    d, _ = db.hole("kpw", "10001")
    assert d["_herkunft"]["quelle"] == "wintool" and d["_herkunft"]["lauf"] == erg["lauf"]
    nr_vorher = zeilen(db, "SELECT wert FROM zaehler WHERE name='nr'")[0][0]
    erg2 = dq.abgleichen(db, wintool("10001", "10002"), "wintool")
    assert erg2["zaehler"]["unveraendert"] == 2 and erg2["zaehler"]["geaendert"] == 0
    # nichts geschrieben → die Geräte laden nichts neu
    assert zeilen(db, "SELECT wert FROM zaehler WHERE name='nr'")[0][0] == nr_vorher


def test_feldhoheit_findus_felder_bleiben_quellfelder_verschwinden(tmp_path):
    db = neue_db(tmp_path)
    dq.abgleichen(db, {"kpw": {"10001": kpw("10001", al=55)}}, "wintool")
    db.schreiben([{"op": "update", "c": "kpw", "id": "10001", "d": {"standard": True}}])
    erg = dq.abgleichen(db, {"kpw": {"10001": kpw("10001", bez="FR-D1 neu")}}, "wintool")   # al fehlt jetzt
    d, _ = db.hole("kpw", "10001")
    assert d["standard"] is True                 # FINDUS führt
    assert d["bez"] == "FR-D1 neu"
    assert "al" not in d                         # Quelle liefert es nicht mehr
    felder = {f["feld"] for f in dq.lauf_aenderungen(db, erg["lauf"])[0]["felder"]}
    assert felder == {"bez", "al"}


def test_entfallen_markieren_und_wieder_da(tmp_path):
    db = neue_db(tmp_path)
    dq.abgleichen(db, wintool(*[str(10000 + i) for i in range(30)]), "wintool")
    erg = dq.abgleichen(db, wintool(*[str(10000 + i) for i in range(29)]), "wintool")
    assert erg["zaehler"]["entfallen"] == 1
    d, _ = db.hole("kpw", "10029")
    assert d is not None and d["_herkunft"]["entfallen"]     # nicht gelöscht, nur markiert
    erg = dq.abgleichen(db, wintool(*[str(10000 + i) for i in range(30)]), "wintool")
    assert erg["zaehler"]["wieder_da"] == 1
    assert "entfallen" not in db.hole("kpw", "10029")[0]["_herkunft"]


def test_schutz_gegen_massenhaft_entfallen(tmp_path):
    db = neue_db(tmp_path)
    alle = [str(10000 + i) for i in range(100)]
    dq.abgleichen(db, wintool(*alle), "wintool")
    erg = dq.abgleichen(db, wintool(*alle[:50]), "wintool")       # halber Export
    assert erg["status"] == "abgebrochen"
    assert "entfallen" not in db.hole("kpw", alle[-1])[0]["_herkunft"]
    erg = dq.abgleichen(db, wintool(*alle[:50]), "wintool", entfallen_ok=True)
    assert erg["status"] == "ok" and erg["zaehler"]["entfallen"] == 50


def test_probelauf_schreibt_nichts(tmp_path):
    db = neue_db(tmp_path)
    erg = dq.abgleichen(db, wintool("10001"), "wintool", probe=True)
    assert erg["status"] == "probe" and erg["zaehler"]["neu"] == 1
    assert db.hole("kpw", "10001")[0] is None
    assert dq.lauf_aenderungen(db, erg["lauf"])[0]["art"] == "neu"


def test_eingangspruefung_und_fremde_quelle(tmp_path):
    db = neue_db(tmp_path)
    erg = dq.abgleichen(db, {"auftraege": {"1-10": {"doc": "1-10", "abk": "1", "ag": "10"}}}, "prodat_auftraege")
    assert erg["zaehler"]["abgelehnt"] == 1                       # KST (m) fehlt
    erg = dq.abgleichen(db, {"kpw": {"10001": kpw("10002")}}, "wintool")
    assert erg["zaehler"]["abgelehnt"] == 1                       # ID passt nicht zum Schlüssel
    try:
        dq.abgleichen(db, {"auftraege": {}}, "wintool")
        assert False, "falsche Sammlung für die Quelle muss abgelehnt werden"
    except ValueError:
        pass


def test_alte_prodat_auftraege_werden_uebernommen(tmp_path):
    db = neue_db(tmp_path)
    alt = {"doc": "500-10", "abk": "500", "ag": "10", "m": "7044", "quelle": "prodat", "nc": "DM1234"}
    db.schreiben([{"op": "set", "c": "auftraege", "id": "500-10", "d": dict(alt, phase="teil")},
                  {"op": "set", "c": "auftraege", "id": "600-10", "d": {"doc": "600-10", "abk": "600", "ag": "10", "m": "7044", "quelle": "prodat"}}])
    erg = dq.abgleichen(db, {"auftraege": {"500-10": alt}}, "prodat_auftraege")
    assert erg["zaehler"]["entfallen"] == 1                       # 600-10 vor der Umstellung importiert, jetzt weg
    d = db.hole("auftraege", "500-10")[0]
    assert d["phase"] == "teil" and d["_herkunft"]["quelle"] == "prodat_auftraege"


def test_regelkatalog_befunde_und_erledigt(tmp_path):
    db = neue_db(tmp_path)
    dq.abgleichen(db, {"kpw": {"10001": kpw("10001"), "10002": kpw("10002", komp=[]), "10003": kpw("10003")},
                       "werkzeuglisten": {"1": {"id": "1", "ident": "DM1", "pos": [{"t": 10001, "kw": "10001"}, {"t": 10003, "kw": "10003"}, {"t": 9, "kw": "19999"}]}}},
                  "wintool")
    db.schreiben([{"op": "set", "c": "exemplare", "id": "E0:01", "d": {"kw": "10001", "messen": "ok", "aktiv": True}},
                  {"op": "set", "c": "auftraege", "id": "7-10", "d": {"abk": "7", "ag": "10", "m": "7044", "nc": "DM2"}}])
    offen = dq.pruefen(db)
    assert offen.get("DQ01") == 1                 # KPW 19999 fehlt
    assert offen.get("DQ06") == 1                 # 10002 ohne Stückliste
    assert offen.get("DQ09") == 1                 # T9 ≠ 19999 in sonst passender Liste
    assert offen.get("DQ16") == 1                 # gemessen ohne Messwert
    assert offen.get("DQ02") == 1                 # NC DM2 ohne Werkzeugliste
    assert offen.get("DQ18")                      # Prodat/Verbrauch noch nie importiert
    ue = dq.uebersicht(db)
    assert ue["befunde_gesamt"] == sum(offen.values())
    assert ue["befunde"][0]["schwere"] == "fehler"
    # Befund beheben → beim nächsten Lauf erledigt
    db.schreiben([{"op": "update", "c": "exemplare", "id": "E0:01", "d": {"mw": [{"z": 1}]}}])
    assert "DQ16" not in dq.pruefen(db)
    assert zeilen(db, "SELECT erledigt_am FROM befund WHERE regel='DQ16'")[0][0] is not None


def test_regelnummern_eindeutig():
    ids = [r.id for r in dq.REGELN]
    assert len(ids) == len(set(ids)) and all(i.startswith("DQ") for i in ids)
