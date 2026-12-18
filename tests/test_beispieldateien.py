"""Beispieldateien gegen ihren Sollstand (tests/beispiele/README.md).

    python -m pytest -q tests/test_beispieldateien.py                  prüfen
    FINDUS_SOLL_NEU=1 python -m pytest -q tests/test_beispieldateien.py   Sollstände neu schreiben (danach ansehen!)
"""
import json
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BEISPIELE = os.path.join(REPO, "tests", "beispiele")
sys.path.insert(0, os.path.join(REPO, "findus", "server"))
import lsv2_test  # noqa: E402
import ncprogramm  # noqa: E402
import server  # noqa: E402


def nc_lesen(pfad, tmp_path):
    text = ncprogramm.text_aus_bytes(open(pfad, "rb").read())
    g = ncprogramm.lesen(text, os.path.basename(pfad))
    g["werkzeugliste"] = ncprogramm.werkzeugliste(g["aufrufe"])
    g["pruefsumme"] = ncprogramm.pruefsumme(text)
    return g


def zoller_lesen(pfad, tmp_path):
    """Frische Datenbank: zu jedem KPW der Datei ein offenes Exemplar, außer KPW 99999 (muss als unbekannt gemeldet werden)."""
    import re
    roh = open(pfad, encoding="utf-8-sig").read()
    db = server.DB(f"sqlite:{tmp_path / 'zoller.db'}")
    db.init()
    ops = []
    for n, kw in enumerate(dict.fromkeys(a or b for a, b in re.findall(r'KomplettWerkzeug Id="(\d+)"|<ToolId>(\d+)</ToolId>', roh)), 1):
        if kw == "99999":
            continue
        uid = "E0:04:01:5A:3C:21:7F:09" if n == 1 else f"E0:04:01:00:00:00:09:{n:02d}"
        ops.append({"op": "set", "c": "exemplare", "id": uid, "d": {"uid": uid, "kw": kw, "messen": "offen", "aktiv": True}})
    db.schreiben(ops, wer="test")
    meldung = server.zoller_auswerten(db, roh)
    mw = {}
    for i in db.finde("exemplare", lambda d: True):
        e = db.hole("exemplare", i)[0]
        mw[e["kw"]] = [{k: v for k, v in m.items() if k != "ts"} for m in e.get("mw") or []]
    return {"meldung": meldung, "messwerte": dict(sorted(mw.items()))}


def tabelle_lesen(pfad, tmp_path):
    kopf, spalten, zeilen = lsv2_test.tabelle_lesen(pfad)
    return {"kopf": kopf, "spalten": spalten, "zeilen": zeilen}


LESER = {"nc": nc_lesen, "zoller": zoller_lesen, "heidenhain_tabelle": tabelle_lesen}


def faelle():
    for art in sorted(LESER):
        ordner = os.path.join(BEISPIELE, art)
        for n in sorted(os.listdir(ordner)) if os.path.isdir(ordner) else []:
            if not n.endswith(".soll.json") and not n.startswith("."):
                yield pytest.param(art, os.path.join(ordner, n), id=f"{art}/{n}")


@pytest.mark.parametrize("art,pfad", list(faelle()))
def test_beispieldatei(art, pfad, tmp_path):
    ist = json.loads(json.dumps(LESER[art](pfad, tmp_path), ensure_ascii=False, sort_keys=True))
    soll_pfad = pfad + ".soll.json"
    if os.environ.get("FINDUS_SOLL_NEU"):
        with open(soll_pfad, "w", encoding="utf-8") as f:
            json.dump(ist, f, ensure_ascii=False, indent=1, sort_keys=True)
            f.write("\n")
        pytest.skip("Sollstand neu geschrieben – bitte ansehen")
    assert os.path.isfile(soll_pfad), f"Sollstand fehlt: FINDUS_SOLL_NEU=1 python -m pytest -q {os.path.relpath(__file__, REPO)}"
    soll = json.load(open(soll_pfad, encoding="utf-8"))
    assert ist == soll, f"{os.path.relpath(pfad, REPO)} wird anders gelesen als im Sollstand"


def test_jedes_format_hat_beispiele():
    for art in LESER:
        assert [f for f in os.listdir(os.path.join(BEISPIELE, art)) if not f.endswith(".soll.json")], f"keine Beispiele in {art}/"
