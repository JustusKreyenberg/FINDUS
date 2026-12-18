"""Inventar der Aufnahmen: Inventarnummer (eindeutig), Anschaffung, Ausmustern mit Grund, Rückgängig (Bereich 9)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

U1 = "E0:04:01:00:00:00:00:11"
U2 = "E0:04:01:00:00:00:00:12"
EX = {"uid": U1, "kw": "10079", "bez": "FR-D8", "ort": "WR-A-03", "st": 100, "aktiv": True, "mw": []}
WR = dict(rollen=["werkzeugraum"], admin=False, wer="wr")


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([{"op": "set", "c": "aufnahmen", "id": U1, "d": {"uid": U1, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}},
                 {"op": "set", "c": "aufnahmen", "id": U2, "d": {"uid": U2, "typ": "500", "bez": "SCHR-D8x80", "aktiv": True}}], wer="wr")
    return d


def a(db, uid=U1):
    return db.hole("aufnahmen", uid)[0]


def test_inventarnummer_und_anschaffung_speichern(db):
    server.aufnahme_inventar(db, U1, {"inv": " I-0815 ", "angeschafft_am": "2024-03-05"}, **WR)
    assert (a(db)["inv"], a(db)["angeschafft_am"]) == ("I-0815", "2024-03-05")
    # nur die mitgeschickten Felder ändern sich
    server.aufnahme_inventar(db, U1, {"angeschafft_am": ""}, **WR)
    assert a(db)["inv"] == "I-0815" and "angeschafft_am" not in a(db)
    assert any(db.hole("buchungen", i)[0]["typ"] == "Inventar" for i in db.finde("buchungen", lambda d: True))


def test_inventarnummer_ist_eindeutig(db):
    server.aufnahme_inventar(db, U1, {"inv": "I-0815"}, **WR)
    with pytest.raises(ValueError, match="schon eine andere Aufnahme"):
        server.aufnahme_inventar(db, U2, {"inv": "i-0815"}, **WR)           # Groß-/Kleinschreibung egal
    server.aufnahme_inventar(db, U1, {"inv": "I-0815"}, **WR)               # dieselbe Aufnahme darf sie behalten
    server.aufnahme_inventar(db, U1, {"inv": ""}, **WR)                     # leeren geht
    server.aufnahme_inventar(db, U2, {"inv": "I-0815"}, **WR)               # jetzt frei


@pytest.mark.parametrize("datum", ["05.03.2024", "2024-13-01", "morgen", "2999-01-01"])
def test_anschaffungsdatum_wird_geprueft(db, datum):
    with pytest.raises(ValueError):
        server.aufnahme_inventar(db, U1, {"angeschafft_am": datum}, **WR)


def test_nur_berechtigte_rollen(db):
    for rollen in (["einrichter"], ["bediener"], ["programmierer"], []):
        with pytest.raises(PermissionError):
            server.aufnahme_inventar(db, U1, {"inv": "X"}, rollen=rollen, admin=False, wer="x")
    server.aufnahme_inventar(db, U1, {"inv": "L1"}, rollen=["lager"], admin=False, wer="x")
    server.aufnahme_inventar(db, U1, {"inv": "A1"}, rollen=[], admin=True, wer="x")
    with pytest.raises(LookupError):
        server.aufnahme_inventar(db, "E0:04:01:00:00:00:00:99", {"inv": "X"}, **WR)


def test_ausmustern_nur_ohne_aufgebautes_werkzeug(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U1, "d": EX}], wer="wr")
    with pytest.raises(ValueError, match="erst zerlegen"):
        server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": "Rundlauf nicht mehr in Toleranz"}, **WR)
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"aktiv": False, "ort": "zerlegt"}}], wer="wr")
    with pytest.raises(ValueError, match="Grund"):
        server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": " "}, **WR)
    server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": "Rundlauf nicht mehr in Toleranz"}, **WR)
    x = a(db)
    assert x["aktiv"] is False and x["ausmusterung_grund"].startswith("Rundlauf") and len(x["ausgemustert_am"]) == 10
    with pytest.raises(ValueError, match="schon ausgemustert"):
        server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": "nochmal"}, **WR)


def test_ausmusterung_rueckgaengig(db):
    server.aufnahme_inventar(db, U1, {"inv": "I-1", "aktion": "speichern"}, **WR)
    server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": "Bruch"}, **WR)
    server.aufnahme_inventar(db, U1, {"aktion": "wieder_in_betrieb"}, **WR)
    x = a(db)
    assert x["aktiv"] is True and "ausgemustert_am" not in x and "ausmusterung_grund" not in x and x["inv"] == "I-1"
    with pytest.raises(ValueError, match="nicht ausgemustert"):
        server.aufnahme_inventar(db, U1, {"aktion": "wieder_in_betrieb"}, **WR)


def test_ausgemusterte_aufnahme_behaelt_zaehler_und_wartungen(db):
    db.schreiben([{"op": "set", "c": "exemplare", "id": U1, "d": EX}], wer="wr")
    server.aufnahme_wartung(db, U1, "Rundlauf geprüft", wer="wr")
    db.schreiben([{"op": "update", "c": "exemplare", "id": U1, "d": {"aktiv": False, "ort": "zerlegt"}}], wer="wr")
    server.aufnahme_inventar(db, U1, {"aktion": "ausmustern", "grund": "Verlust"}, **WR)
    x = a(db)
    assert x["zyklen"]["aufbau"] == 1 and len(x["wartungen"]) == 1


def test_unbekannte_aktion_und_leere_eingabe(db):
    with pytest.raises(ValueError):
        server.aufnahme_inventar(db, U1, {"aktion": "löschen"}, **WR)
    with pytest.raises(ValueError, match="Nichts zu speichern"):
        server.aufnahme_inventar(db, U1, {}, **WR)
