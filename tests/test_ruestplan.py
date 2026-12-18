"""Rüstpläne aus Excel-Rüstblättern (findus/server/ruestplan.py, importe.py: eingang\\ruestblaetter)."""
import copy
import json
import os
import sys
import time

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import importe  # noqa: E402
import ncprogramm  # noqa: E402
import ruestplan  # noqa: E402
import server  # noqa: E402

BLATT = {
    "datei": "RB_00001.xlsx", "vorlage": "duoturn",
    "kopf": {"artikel": "4711", "zeichnung": "0815/B", "zeichnung_nr": "0815", "zeichnung_index": "B",
             "programm": "4711_RST1", "maschine": "#7158/ 7:00 min", "kst": "7158", "laufzeit": "7:00 min",
             "rohteil": "Ø70 x 95", "teil": "Testteil", "autor": "XY / 27.08.2024"},
    "blaetter": [
        {"blatt": "CH2 - Gegenspindel", "art": "revolver", "kanal": "CH2", "seite": "GSP",
         "kopf": {"spanndruck": "10 bar", "spannbacken": "weiche Backen"},
         "werkzeuge": [{"platz": "14", "benennung": "S_3", "halter": "WTO AGW 6000 1/min axial", "schneide": "3472-3",
                        "operation": "Kreistasche fräsen", "sonstiges": "Ausspannlänge = 21mm", "ausspannlaenge": 21.0,
                        "angetrieben": True, "drehzahl_max": 6000, "richtung": "axial", "standzeit": "300",
                        "standzeit_wert": 300, "standzeit_einheit": "Stk"}], "portal": {}},
        {"blatt": "CH1 - Hauptspindel", "art": "revolver", "kanal": "CH1", "seite": "HSP", "kopf": {},
         "werkzeuge": [{"platz": "2", "benennung": "HSP-D", "halter": "SDJCL 2525 K11", "schneide": "DCGT 11T304"}],
         "portal": {"palette": "3er Fähnchen", "rohteil": {"backen": "Stangenbacken"}}},
    ],
    "sonstiges": {"pruefmittel": ["Lehrdorn M6"]},
    "aenderungen": [{"datum": "06.08.2026", "beschreibung": "Platte getauscht", "kuerzel": "XY"}],
}


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    return d


def test_uebernehmen_fassungen_und_index(db):
    e = ruestplan.excel_uebernehmen(db, [BLATT])
    assert e["zaehler"]["neu"] == 1
    sid = "4711|B|7158|4711_RST1"
    d = db.hole("ruestplaene", sid)[0]
    assert d["aktueller_index"] == 1 and d["fuehrende_quelle"] == "excel" and d["zeichnungsindex"] == "B" and d["maschine_nr"] == "7158"
    st = d["staende"][-1]["fassung"]
    w = {(x["kanal"], x["platz"]): x for x in st["werkzeuge"]}
    assert w[("CH2", "14")]["station"] == 2 and w[("CH2", "14")]["soll_standzeit_stueck"] == 300 and w[("CH2", "14")]["esprit_name"] == "S_3"
    assert w[("CH2", "14")]["ausspannlaenge_mm"] == 21 and w[("CH2", "14")]["ist_angetrieben"]
    assert w[("CH1", "2")]["station"] == 2 and st["portal"] == {"palette": "3er Fähnchen", "rohteil_spannung": {"backen": "Stangenbacken"}}
    assert st["spannungen"] == [{"kanal": "CH2", "seite": "GSP", "spanndruck": "10 bar", "spannbacken": "weiche Backen"}]
    assert st["teilename"] == "Testteil" and st["aenderungen"][0]["mitarbeiter_kuerzel"] == "XY"
    assert d["nc_programm"] == {"nc_nr": "4711_RST1", "ist_abgelegt": False}

    assert ruestplan.excel_uebernehmen(db, [BLATT])["zaehler"]["unveraendert"] == 1   # gleicher Inhalt → kein neuer Index
    b2 = copy.deepcopy(BLATT)
    b2["blaetter"][0]["werkzeuge"][0]["standzeit_wert"] = 400
    assert ruestplan.excel_uebernehmen(db, [b2])["zaehler"]["neue_fassung"] == 1
    d = db.hole("ruestplaene", sid)[0]
    assert d["aktueller_index"] == 2 and [s["index"] for s in d["staende"]] == [1, 2]

    # anderes Programm (andere Aufspannung) = eigener Rüstplan, nicht neue Fassung
    b4 = copy.deepcopy(BLATT)
    b4["kopf"]["programm"] = "%4711_SP3_SP4."
    ruestplan.excel_uebernehmen(db, [b4])
    assert db.hole("ruestplaene", "4711|B|7158|4711_SP3_SP4")[0]["aktueller_index"] == 1
    assert db.hole("ruestplaene", sid)[0]["aktueller_index"] == 2
    # Reihenfolge nach Dateidatum: die neuere Datei wird aktuelle Fassung
    a1, a2 = copy.deepcopy(BLATT), copy.deepcopy(BLATT)
    a1["kopf"]["artikel"], a2["kopf"]["artikel"] = "999", "999"
    a1["geaendert_am"], a2["geaendert_am"] = "2026-05-01T10:00:00", "2025-01-01T10:00:00"
    a1["kopf"]["rohteil"], a2["kopf"]["rohteil"] = "neu", "alt"
    ruestplan.excel_uebernehmen(db, [a1, a2])
    d9 = db.hole("ruestplaene", "999|B|7158|4711_RST1")[0]
    assert d9["aktueller_index"] == 2 and d9["staende"][-1]["fassung"]["rohteil"] == "neu"

    # anderer Zeichnungsindex = eigener Rüstplan
    b3 = copy.deepcopy(BLATT)
    b3["kopf"]["zeichnung_index"] = "C"
    ruestplan.excel_uebernehmen(db, [b3])
    assert db.hole("ruestplaene", "4711|C|7158|4711_RST1")[0]["aktueller_index"] == 1


def test_findus_fuehrend_ignoriert_excel_und_rechte(db):
    ruestplan.excel_uebernehmen(db, [BLATT])
    with pytest.raises(PermissionError):
        ruestplan.fuehrend_setzen(db, "4711|B|7158|4711_RST1", "findus", {"id": "b", "rollen": ["bediener"]})
    ruestplan.fuehrend_setzen(db, "4711|B|7158|4711_RST1", "findus", {"id": "e", "rollen": ["einrichter"]})
    b2 = copy.deepcopy(BLATT)
    b2["kopf"]["rohteil"] = "Ø80"
    assert ruestplan.excel_uebernehmen(db, [b2])["zaehler"]["findus_fuehrend"] == 1
    assert db.hole("ruestplaene", "4711|B|7158|4711_RST1")[0]["aktueller_index"] == 1
    with pytest.raises(ValueError, match="nur der Server"):
        db.schreiben([{"op": "set", "c": "ruestplaene", "id": "x", "d": {}}], wer="browser")


def test_ohne_maschine_und_nc_index(db):
    nc = "BEGIN PGM 4711_RST1 MM\nTOOL CALL 12345 Z S1000\nEND PGM 4711_RST1 MM\n"
    ncprogramm.ablegen(db, nc, "4711_RST1.H", maschine="7158", nr="4711_RST1")
    b = copy.deepcopy(BLATT)
    ruestplan.excel_uebernehmen(db, [b])
    d = db.hole("ruestplaene", "4711|B|7158|4711_RST1")[0]
    assert d["nc_programm"]["ist_abgelegt"] and d["nc_programm"]["nc_index"] == 1 and d["staende"][-1]["nc_index"] == 1
    b["kopf"].pop("kst")
    b["kopf"]["maschine"] = "DuoTurn"
    e = ruestplan.excel_uebernehmen(db, [b])
    assert e["zaehler"]["ohne_maschine"] == 1 and db.hole("ruestplaene", "4711|B|?|4711_RST1")[0]


def test_eingang_ruestblaetter(tmp_path, monkeypatch, db):
    monkeypatch.setenv("FINDUS_DATEN", str(tmp_path / "daten"))
    importe.eingang_verarbeiten(db, log=lambda t: None)
    p = tmp_path / "daten" / "eingang" / "ruestblaetter" / "ruestblaetter.json"
    p.write_text(json.dumps([BLATT]), encoding="utf-8")
    t = time.time() - 120
    os.utime(p, (t, t))
    meld = []
    erg = importe.eingang_verarbeiten(db, log=meld.append)
    assert erg["ruestblaetter"]["zaehler"]["neu"] == 1 and not p.exists()
    assert any("ruestblaetter: ok" in m for m in meld)
    assert list((tmp_path / "daten" / "archiv").glob("*/ruestblaetter/ruestblaetter.json"))


def test_gesperrter_ordner_haelt_andere_quellen_nicht_auf(tmp_path, monkeypatch, db):
    """Kann der Dienst einen Unterordner nicht anlegen (Freigabe ohne Rechte), laufen die anderen Quellen weiter."""
    monkeypatch.setenv("FINDUS_DATEN", str(tmp_path / "daten"))
    echt = os.makedirs

    def makedirs(p, *a, **k):
        if p.endswith("ruestblaetter"):
            raise PermissionError(5, "Zugriff verweigert", p)
        return echt(p, *a, **k)
    monkeypatch.setattr(importe.os, "makedirs", makedirs)
    meld = []
    erg = importe.eingang_verarbeiten(db, log=meld.append)
    assert erg["ruestblaetter"]["status"] == "fehler"
    assert any("ruestblaetter: Ordner" in m and "übersprungen" in m for m in meld)
    assert (tmp_path / "daten" / "eingang" / "wintool").is_dir()      # andere Quellen wurden trotzdem angesehen
