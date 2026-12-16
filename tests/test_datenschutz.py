"""Feste Regeln aus START.md 1.3 automatisch prüfen – nicht nur befolgen, sondern erzwingen.

Die Prüfung selbst steht in findus/server/datenschutz.py (läuft auch nachts auf dem Test-PC, dort mit Sperrliste).
Ausnahmen mit Begründung: datenschutz.AUSNAHMEN.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "findus", "server"))
import datenschutz  # noqa: E402

HINWEIS = {
    "ip": "IP-Adressen im Repo (Regel 1.3) – durch <Platzhalter> ersetzen",
    "mac": "MAC-Adressen im Repo (Regel 1.3)",
    "personenfeld": "Personenfelder in Abfragen/Code (Regel 1.3, DSGVO/BDSG) – weglassen oder mit Begründung in datenschutz.AUSNAHMEN",
    "zugang": "Zugangsdaten oder Schlüssel im Repo (Regel 1.3)",
    "sperrliste": "Begriffe aus der Sperrliste im Repo (Begriff absichtlich nicht genannt)",
}


@pytest.fixture(scope="module")
def funde():
    if not os.path.isdir(os.path.join(REPO, ".git")):
        pytest.skip("kein Git-Repo")
    pfad = os.environ.get("FINDUS_SPERRLISTE", "").strip()
    return datenschutz.pruefen(REPO, datenschutz.sperrliste_lesen(pfad) if pfad else None)


@pytest.mark.parametrize("art", ["ip", "mac", "personenfeld", "zugang"])
def test_regel(funde, art):
    assert not funde[art], HINWEIS[art] + ":\n" + "\n".join(funde[art])


def test_sperrliste_aus_dem_haus(funde):
    if not os.environ.get("FINDUS_SPERRLISTE", "").strip():
        pytest.skip("FINDUS_SPERRLISTE nicht gesetzt (läuft nachts auf dem Test-PC)")
    assert not funde["sperrliste"], HINWEIS["sperrliste"] + ":\n" + "\n".join(funde["sperrliste"])


def test_pruefung_erkennt_verstoesse(tmp_path):
    """Die Prüfung selbst prüfen: ein Repo mit Verstößen muss auffallen."""
    import subprocess
    r = tmp_path / "r"
    (r / "findus" / "server").mkdir(parents=True)
    (r / "findus" / "server" / "x.sql").write_text("SELECT a2w_ncby FROM ab2; -- Kommentar Who\n", encoding="utf-8")
    ip, mac = ".".join(["10", "20", "30", "40"]), ":".join(["00", "1A", "2B", "3C", "4D", "5E"])   # zusammengesetzt, sonst fände die Prüfung diese Datei
    (r / "notiz.md").write_text(f"Server {ip}, MAC {mac}, Chip E0:04:01:00:00:00:00:01, Paket 03.01.001.01\n"
                                "Kunde Musterfirma\n", encoding="utf-8")
    (r / ".env").write_text("X=1\n", encoding="utf-8")
    subprocess.run(["git", "init", "-q", str(r)], check=True)
    subprocess.run(["git", "-C", str(r), "add", "-A"], check=True)
    f = datenschutz.pruefen(str(r), ["Musterfirma"])
    assert f["ip"] == [f"notiz.md:1: {ip}"]
    assert f["mac"] == ["notiz.md:1"]
    assert f["personenfeld"] == ["findus/server/x.sql:1: a2w_ncby"]          # Kommentar zählt nicht
    assert f["zugang"] == [".env: Zugangsdaten- oder Schlüsseldatei"]
    assert f["sperrliste"] == ["notiz.md:2"]
