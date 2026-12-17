"""ER-Modell (ontologie/quelle.py ENTITAETEN/BEZIEHUNGEN): in sich schlüssig, Diagramm erzeugt, DQ27 findet Verweise ins Leere."""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "findus", "server"))
sys.path.insert(0, os.path.join(REPO, "db"))
import datenqualitaet as dq  # noqa: E402
import feldnamen  # noqa: E402
import server  # noqa: E402

Q = feldnamen.quelle()


def test_beziehungen_schluessig_und_jedes_verweisfeld_erklaert():
    fehler = feldnamen.beziehungen_pruefen(Q)
    assert not fehler, "\n".join(fehler)


def test_datenmodell_fuer_den_server_ist_aktuell():
    dm = json.load(open(os.path.join(REPO, "findus", "server", "datenmodell.json"), encoding="utf-8"))
    assert [(b["von"], b["feld"], b["nach"], b["pruefen"]) for b in dm["beziehungen"]] == \
           [(v, f, n, p) for v, f, n, a, pf, p, t in Q.BEZIEHUNGEN], "python3 ontologie/build.py ausführen"
    assert dm["heute"]["exemplare"]["ziel.anforderung_nr"] == "ziel.anf"


def test_diagramm_enthaelt_alle_verweise():
    er = open(os.path.join(REPO, "ontologie", "ER-MODELL.md"), encoding="utf-8").read()
    for v, f, n, *_ in Q.BEZIEHUNGEN:
        assert f' {v} : "{f}"' in er, f"{v}.{f} fehlt im Diagramm"
    assert all(set(Q.ER_BEREICHE[b]) <= set(Q.ENTITAETEN) for b in Q.ER_BEREICHE)
    alle = [e for b in Q.ER_BEREICHE.values() for e in b]
    assert sorted(alle) == sorted(Q.ENTITAETEN.keys() - {"dokument"}) and len(alle) == len(set(alle)), \
        "jede Entität genau einem Bereich in ER_BEREICHE zuordnen"


def test_werte_unter_feldpfaden():
    d = {"ziel": {"anf": "EA-1"}, "pos": [{"uid": "A"}, {"uid": ""}, {"uid": "B"}], "kw": 10079, "leer": None}
    assert dq._werte(d, "ziel.anf") == ["EA-1"]
    assert dq._werte(d, "pos.uid") == ["A", "B"]
    assert dq._werte(d, "kw") == ["10079"] and dq._werte(d, "leer") == [] and dq._werte(d, "fehlt.x") == []


def test_dq27_verweis_ins_leere(tmp_path):
    db = server.DB(f"sqlite:{tmp_path / 'f.db'}")
    db.init()
    u = "E0:04:01:00:00:00:07:01"
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "10079", "d": {"id": "10079", "bez": "Fräser"}},
        {"op": "set", "c": "orte", "id": "WR", "d": {"name": "Werkzeugraum", "art": "bereich"}},
        {"op": "set", "c": "orte", "id": "WR-A", "d": {"name": "Regal A", "art": "regal", "eltern": "WR"}},
    ], wer="test", intern=True)
    # Altbestand am Server vorbei: übergeordneter Ort fehlt (die API lehnt das heute ab)
    db.q("INSERT INTO {T}dokument(sammlung,id,daten,version,nr,geaendert_am) VALUES(?,?,?,?,?,?)",
         ("orte", "WR-B", '{"name": "Regal B", "art": "regal", "eltern": "WR-X"}', 1, 999999, "2026-12-17T08:00:00Z"))
    db.con.commit()
    db.schreiben([
        {"op": "set", "c": "einsaetze", "id": "E1", "d": {"uid": u, "kw": "10079", "m": "7044", "von": "2026-12-17T08:00:00Z"}},
        {"op": "set", "c": "anforderungen", "id": "EA-00001", "d": {"kw": "99999", "m": "7044", "status": "offen"}},
    ], wer="test", intern=True)
    offen = dq.pruefen(db)
    ids = {r[0] for r in db.q("SELECT dokument_id FROM {T}befund WHERE regel='DQ27' AND erledigt_am IS NULL", all=True)}
    assert ids == {"orte/WR-B", "einsaetze/E1", "anforderungen/EA-00001"}, ids
    assert offen["DQ27"] == 3
    db.schreiben([{"op": "set", "c": "exemplare", "id": u, "d": {"uid": u, "kw": "10079", "ort": "WR-A", "aktiv": True}}],
                 wer="test", intern=True)
    assert dq.pruefen(db)["DQ27"] == 2                                      # Exemplar da → Einsatz in Ordnung
