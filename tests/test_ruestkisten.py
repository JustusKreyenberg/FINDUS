"""Orte, Rüstkisten, Nummernkreise, Scan und Bewegungen in server.py (Konzept docs/WERKZEUGRAUM-BEREITSTELLUNG.md)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

UID = "E0:04:01:5A:3C:21:7F:09"


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "orte", "id": "WR", "d": {"art": "bereich", "name": "Werkzeugraum"}},
        {"op": "set", "c": "orte", "id": "A", "d": {"art": "regal", "name": "Regal A", "eltern": "WR"}},
        {"op": "set", "c": "orte", "id": "A-03-02", "d": {"art": "fach", "name": "Fach A-03-02", "eltern": "A"}},
        {"op": "set", "c": "orte", "id": "VR", "d": {"art": "regal", "name": "Vorbereitungsregal", "eltern": "WR"}},
        {"op": "set", "c": "exemplare", "id": UID, "d": {"kw": "10067", "ort": "VR", "aktiv": True}},
    ], wer="test")
    return d


def test_nummerngenerator_kisten(db):
    ids = server.nummern_vergeben(db, "kiste", 3, wer="test")
    assert ids == ["RK-00001", "RK-00002", "RK-00003"]
    assert server.nummern_vergeben(db, "kiste", 1) == ["RK-00004"]
    k, _ = db.hole("kisten", "RK-00002")
    assert k["status"] == "frei" and k["auftrag"] is None


def test_kisten_nur_ueber_generator(db):
    with pytest.raises(ValueError):
        db.schreiben([{"op": "set", "c": "kisten", "id": "RK-99999", "d": {}}], wer="browser")


def test_kpw_kreis_erst_nach_festlegung(db, monkeypatch):
    monkeypatch.delenv("FINDUS_KPW_START", raising=False)
    with pytest.raises(ValueError, match="noch nicht festgelegt"):
        server.nummern_vergeben(db, "kpw", 1)
    monkeypatch.setenv("FINDUS_KPW_START", "14082")
    assert server.nummern_vergeben(db, "kpw", 2) == ["14082", "14083"]


def test_ortsbaum_wird_geprueft(db):
    with pytest.raises(ValueError, match="fehlt"):
        db.schreiben([{"op": "set", "c": "orte", "id": "B-01-01", "d": {"art": "fach", "eltern": "B"}}])
    with pytest.raises(ValueError, match="ungültig"):
        db.schreiben([{"op": "set", "c": "orte", "id": "7044", "d": {"art": "fach"}}])   # reine Ziffern = Maschine
    with pytest.raises(ValueError, match="Kreis"):
        db.schreiben([{"op": "update", "c": "orte", "id": "WR", "d": {"eltern": "A"}}])
    with pytest.raises(ValueError, match="Unterorte"):
        db.schreiben([{"op": "delete", "c": "orte", "id": "A"}])


def test_scan_aufloesen(db):
    server.nummern_vergeben(db, "kiste", 17)
    assert server.scan_aufloesen(db, "FINDUS:RK:00017")["id"] == "RK-00017"
    assert server.scan_aufloesen(db, "findus:ort:a-03-02")["typ"] == "ort"
    assert server.scan_aufloesen(db, "FINDUS:MA:7044") == {"typ": "maschine", "id": "7044", "daten": None}
    assert server.scan_aufloesen(db, "e004015a3c217f09")["typ"] == "chip"
    assert server.scan_aufloesen(db, "RK-00003")["typ"] == "kiste"
    assert server.scan_aufloesen(db, "FINDUS:RK:00999")["typ"] == "unbekannt"


def test_rfid_kennung_fuer_kiste(db):
    server.nummern_vergeben(db, "kiste", 1)
    server.kennung_zuordnen(db, "RK-00001", "E0:04:01:00:00:00:00:AA")
    assert server.scan_aufloesen(db, "E0040100000000AA")["id"] == "RK-00001"
    with pytest.raises(ValueError, match="Werkzeug-Chip"):
        server.kennung_zuordnen(db, "RK-00001", UID)


def test_werkzeug_in_kiste_und_kiste_wandert(db):
    server.nummern_vergeben(db, "kiste", 1)
    server.kiste_binden(db, "RK-00001", "105733", "20", "7193")
    server.bewegen(db, UID, "FINDUS:RK:00001")
    assert db.hole("exemplare", UID)[0]["ort"] == "RK-00001"
    server.bewegen(db, "FINDUS:RK:00001", "FINDUS:ORT:VR")
    server.bewegen(db, "FINDUS:RK:00001", "FINDUS:MA:7193")
    assert db.hole("kisten", "RK-00001")[0]["ort"] == "7193"
    assert db.hole("exemplare", UID)[0]["ort"] == "RK-00001"      # Inhalt zeigt weiter auf die Kiste
    with pytest.raises(ValueError, match="Einbau an der Maschine"):
        server.bewegen(db, UID, "FINDUS:MA:7193")
    with pytest.raises(ValueError, match="noch 1 Werkzeuge"):
        server.kiste_freigeben(db, "RK-00001")
    server.bewegen(db, UID, "FINDUS:ORT:A-03-02")
    server.kiste_freigeben(db, "RK-00001")
    assert db.hole("kisten", "RK-00001")[0]["status"] == "frei"


def test_kiste_nicht_doppelt_binden(db):
    server.nummern_vergeben(db, "kiste", 1)
    server.kiste_binden(db, "RK-00001", "105733", "20")
    server.kiste_binden(db, "RK-00001", "105733", "20")          # derselbe Auftrag: ok
    with pytest.raises(ValueError, match="gehört noch"):
        server.kiste_binden(db, "RK-00001", "105999", "10")


def test_etiketten_maschinen_aus_db(db):
    db.schreiben([
        {"op": "set", "c": "auftraege", "id": "600-20", "d": {"abk": "600", "ag": "20", "m": "7158", "wkz": []}},
        {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:09:01", "d": {"kw": "10067", "ort": "7044", "aktiv": True}},
    ], wer="test")
    assert server.maschinen_bekannt(db) == ["7044", "7158"]          # Auftrag und Exemplar an der Maschine, nicht das Regal VR
    pdf = server.etiketten_pdf(db, "maschine")
    assert pdf.startswith(b"%PDF") and b"(7044)" in pdf and b"(7158)" in pdf and b"/Count 1" in pdf
    assert b"(7232)" not in server.etiketten_pdf(db, "maschine", ids=["7044"])   # nur die gewünschte
    with pytest.raises(LookupError):
        server.etiketten_pdf(db, "maschine", ids=["§§§"])                          # ungültige Nummer wird verworfen


def test_etiketten_pdf_aus_db(db):
    server.nummern_vergeben(db, "kiste", 3)
    pdf = server.etiketten_pdf(db, "kiste", von=1, bis=3)
    assert pdf.startswith(b"%PDF") and b"/Count 1" in pdf
    pdf = server.etiketten_pdf(db, "ort", unter="WR")
    assert b"(A-03-02)" in pdf
    with pytest.raises(LookupError):
        server.etiketten_pdf(db, "kiste", ids=["RK-55555"])
