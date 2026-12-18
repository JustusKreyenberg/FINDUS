"""Ort getrennt: der Server führt maschine_nr und lagerort_id neben `ort` nach (Regel_OrtGetrennt, Migration 0011)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

U = "E0:04:01:00:00:00:00:31"


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    return d


def ex(db):
    return db.hole("exemplare", U)[0]


@pytest.mark.parametrize("ort,maschine,lager", [
    ("WR-A-03", None, "WR-A-03"),
    ("RK-00012", None, "RK-00012"),
    ("7044", "7044", None),
    ("zerlegt", None, None),
    ("", None, None),
])
def test_ort_wird_getrennt(db, ort, maschine, lager):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": ort, "aktiv": True, "mw": []}}], wer="test", intern=True)
    x = ex(db)
    assert x.get("maschine_nr") == maschine and x.get("lagerort_id") == lager
    assert x["ort"] == ort, "ort bleibt unverändert stehen"


def test_umlagern_und_ausbau_fuehren_die_felder_nach(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": "WR-A-03", "aktiv": True, "mw": []}}], wer="test", intern=True)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "7044"}}], wer="test", intern=True)
    assert (ex(db).get("maschine_nr"), ex(db).get("lagerort_id")) == ("7044", None)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U, "d": {"ort": "RK-00001"}}], wer="test", intern=True)
    assert (ex(db).get("maschine_nr"), ex(db).get("lagerort_id")) == (None, "RK-00001")


def test_vom_browser_geschickte_felder_werden_ueberschrieben(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U, "d": {"uid": U, "kw": "10079", "ort": "WR-A-03", "maschine_nr": "9999", "lagerort_id": "X", "aktiv": True, "mw": []}}], wer="test", intern=True)
    assert (ex(db).get("maschine_nr"), ex(db).get("lagerort_id")) == (None, "WR-A-03")


def test_kisten_stehen_an_ort_oder_maschine(db):
    db.schreiben([{"op": "set", "c": "kisten", "id": "RK-00001", "d": {"nr": "RK-00001", "ort": "7158"}}], wer="test", intern=True)
    k = db.hole("kisten", "RK-00001")[0]
    assert k["maschine_nr"] == "7158" and "lagerort_id" not in k
    db.schreiben([{"op": "update", "c": "kisten", "id": "RK-00001", "d": {"ort": "WR-B-01"}}], wer="test", intern=True)
    k = db.hole("kisten", "RK-00001")[0]
    assert k["lagerort_id"] == "WR-B-01" and "maschine_nr" not in k
