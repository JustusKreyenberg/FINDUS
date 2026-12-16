"""Nächtliche Prüfung im Haus (nachtlauf.py, windows_betrieb.py nachtlauf)."""
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import datenqualitaet as dq  # noqa: E402
import nachtlauf  # noqa: E402
import server  # noqa: E402
import windows_betrieb as wb  # noqa: E402


def wintool(*ids):
    return {"kpw": {i: {"id": i, "bez": f"FR-D{i[-1]}", "komp": [{"pos": 1, "nr": "A1", "bez": "Aufnahme"}],
                        "mess": [{"nr": 1, "z": 100, "x": 10, "zmin": 99.9, "zmax": 100.1}]} for i in ids}}


def umgebung(tmp_path, monkeypatch):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    daten = wintool("10001", "10002")
    dq.abgleichen(db, daten, "wintool")
    archiv = tmp_path / "daten" / "archiv" / "2026-12-16_0300" / "wintool"
    archiv.mkdir(parents=True)
    (archiv / "wintool.json").write_text(json.dumps(daten), encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "a.md").write_text("nichts Besonderes\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "-A"], check=True)
    monkeypatch.delenv("FINDUS_SPERRLISTE", raising=False)
    return db, str(tmp_path / "daten"), str(repo)


def test_ruhige_nacht(tmp_path, monkeypatch):
    db, basis, repo = umgebung(tmp_path, monkeypatch)
    alarme, text = nachtlauf.lauf(db, basis, repo, mit_selbsttest=False, heute="2026-12-16")
    assert alarme == [], text
    assert "Probe-Import wintool" in text and "Alles in Ordnung" in text
    assert os.path.exists(os.path.join(basis, "nachtlauf", "2026-12-16.txt"))
    assert dq.abgleichen(db, wintool("10001", "10002"), "wintool")["zaehler"]["neu"] == 0   # Probe hat nichts geschrieben


def test_anstieg_der_befunde_und_sperrliste_melden_alarm(tmp_path, monkeypatch):
    db, basis, repo = umgebung(tmp_path, monkeypatch)
    nachtlauf.lauf(db, basis, repo, mit_selbsttest=False, heute="2026-12-15")
    # über Nacht: 12 Werkzeuge doppelt auf denselben Plätzen (Altbestand) → DQ26 (Schwere fehler) neu
    db.schreiben([{"op": "set", "c": "exemplare", "id": f"E0:04:01:00:00:00:05:{n:02d}",
                   "d": {"uid": f"E0:04:01:00:00:00:05:{n:02d}", "kw": "10001", "ort": "7044", "t": str(n % 6), "aktiv": True}}
                  for n in range(12)], wer="import")
    sperr = tmp_path / "sperrliste.txt"
    sperr.write_text("# Kunden\nBesonderes\n", encoding="utf-8")
    monkeypatch.setenv("FINDUS_SPERRLISTE", str(sperr))
    alarme, text = nachtlauf.lauf(db, basis, repo, mit_selbsttest=False, heute="2026-12-16")
    assert any("Befunde seit der Vornacht" in a for a in alarme), alarme
    assert any("neue Fehler-Regeln DQ26" in a for a in alarme), alarme
    assert any(a.startswith("Datenschutz: sperrliste 1") for a in alarme), alarme
    assert "Besonderes" not in text                                     # der Begriff selbst steht nicht im Bericht
    verlauf = json.load(open(os.path.join(basis, "nachtlauf", "verlauf.json"), encoding="utf-8"))
    assert [v["datum"] for v in verlauf] == ["2026-12-15", "2026-12-16"]


def test_melden_ohne_webhook_tut_nichts(monkeypatch):
    monkeypatch.delenv("FINDUS_NACHT_URL", raising=False)
    monkeypatch.delenv("FINDUS_PUSH_URL", raising=False)
    assert "kein Webhook" in nachtlauf.melden("x")


def test_aufgabe_nachtlauf(monkeypatch):
    monkeypatch.delenv("FINDUS_NACHTLAUF_UM", raising=False)
    assert wb.nachtlauf_uhrzeit() == "03:40"
    monkeypatch.setenv("FINDUS_NACHTLAUF_UM", "aus")
    assert wb.nachtlauf_uhrzeit() is None
    monkeypatch.setenv("FINDUS_NACHTLAUF_UM", "04:15")
    xml = wb.aufgabe_nachtlauf_xml(wb.nachtlauf_uhrzeit())
    assert "T04:15:00" in xml and "nachtlauf" in xml and "<DaysInterval>1</DaysInterval>" in xml
