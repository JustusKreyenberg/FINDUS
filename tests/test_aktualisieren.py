"""Prüft findus/server/aktualisieren.sh mit einem Wegwerf-Repo: einspielen, nichts tun, zurückrollen, Sicherung vor Migration."""
import os
import shutil
import subprocess

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKRIPT = os.path.join(REPO, "findus", "server", "aktualisieren.sh")

pytestmark = pytest.mark.skipif(not (shutil.which("bash") and shutil.which("git") and shutil.which("flock")),
                                reason="bash, git und flock nötig (Linux)")


def git(cwd, *args):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=cwd, check=True,
                   capture_output=True)


def schreiben(pfad, text):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    with open(pfad, "w") as f:
        f.write(text)


def stub(pfad, zeile):
    schreiben(pfad, f"#!/bin/sh\necho {zeile} >> \"$PROTOKOLL\"\n")
    os.chmod(pfad, 0o755)


@pytest.fixture
def umgebung(tmp_path):
    quelle = tmp_path / "quelle"
    schreiben(str(quelle / "findus/server/server.py"), "gut 1\n")
    schreiben(str(quelle / "findus/server/requirements.txt"), "psycopg\n")
    schreiben(str(quelle / "db/migrate.py"), "# platzhalter\n")
    schreiben(str(quelle / "db/migrations/findus/0001_start.sql"), "SELECT 1;\n")
    schreiben(str(quelle / "README.md"), "x\n")
    git(quelle, "init", "-q", "-b", "main")
    git(quelle, "add", "-A")
    git(quelle, "commit", "-q", "-m", "Start")
    spiegel = tmp_path / "spiegel"
    git(tmp_path, "clone", "-q", "--bare", str(quelle), str(spiegel))
    ziel = tmp_path / "ziel"
    ziel.mkdir()
    schreiben(str(ziel / "app/version.json"), "{}")          # Laufzeitdatei, muss bleiben
    protokoll = tmp_path / "protokoll.txt"
    protokoll.write_text("")
    stub(str(tmp_path / "systemctl"), "neustart")
    stub(str(tmp_path / "sicherung"), "sicherung")
    stub(str(tmp_path / "python"), "migration")
    env = {k: v for k, v in os.environ.items() if k != "FINDUS_DB"}
    env.update({
        "FINDUS_REPO": str(spiegel), "FINDUS_ZIEL": str(ziel), "FINDUS_STAND_DIR": str(tmp_path / "stand"),
        "FINDUS_ENV": str(tmp_path / "gibtsnicht.env"), "FINDUS_EIGENTUEMER": "",
        "FINDUS_SYSTEMCTL": str(tmp_path / "systemctl"), "FINDUS_PIP": "true",
        "FINDUS_PYTHON": str(tmp_path / "python"), "FINDUS_SICHERUNG": str(tmp_path / "sicherung"),
        "FINDUS_GESUND_BEFEHL": f"grep -q gut {ziel}/server.py", "FINDUS_GESUND_VERSUCHE": "1",
        "PROTOKOLL": str(protokoll),
    })

    class U:
        pass
    u = U()
    u.quelle, u.ziel, u.protokoll, u.env, u.stand = quelle, ziel, protokoll, env, tmp_path / "stand"

    def lauf(*args, ok=True):
        r = subprocess.run(["bash", SKRIPT, *args], env=env, capture_output=True, text=True)
        assert (r.returncode == 0) == ok, r.stdout + r.stderr
        return r.stdout
    u.lauf = lauf

    def commit(datei, text, nachricht="Änderung"):
        schreiben(str(quelle / datei), text)
        git(quelle, "add", "-A")
        git(quelle, "commit", "-q", "-m", nachricht)
    u.commit = commit
    u.server = lambda: (ziel / "server.py").read_text()
    u.aufrufe = lambda: protokoll.read_text().split()
    return u


def test_erster_lauf_spielt_ein_und_laesst_laufzeitdateien(umgebung):
    umgebung.lauf()
    assert umgebung.server() == "gut 1\n"
    assert (umgebung.ziel / "app/version.json").exists()
    assert (umgebung.ziel / "STAND").exists()
    assert not (umgebung.ziel / "README.md").exists()        # nur findus/server/ wird kopiert
    assert umgebung.aufrufe() == ["neustart"]


def test_ohne_neuen_stand_passiert_nichts(umgebung):
    umgebung.lauf()
    umgebung.lauf()
    assert umgebung.aufrufe() == ["neustart"]


def test_nur_doku_geaendert_kein_neustart(umgebung):
    umgebung.lauf()
    umgebung.commit("README.md", "neu\n")
    umgebung.lauf()
    assert umgebung.aufrufe() == ["neustart"]


def test_neuer_stand_wird_eingespielt(umgebung):
    umgebung.lauf()
    umgebung.commit("findus/server/server.py", "gut 2\n")
    assert "Neu auf main" in umgebung.lauf("--pruefen")
    assert umgebung.server() == "gut 1\n"                     # --pruefen ändert nichts
    umgebung.lauf()
    assert umgebung.server() == "gut 2\n"
    assert umgebung.aufrufe() == ["neustart", "neustart"]


def test_kaputter_stand_wird_zurueckgerollt(umgebung):
    umgebung.lauf()
    stand = (umgebung.stand / "stand").read_text()
    umgebung.commit("findus/server/server.py", "kaputt\n")
    out = umgebung.lauf(ok=False)
    assert "wieder ein" in out and "läuft wieder" in out
    assert umgebung.server() == "gut 1\n"
    assert (umgebung.stand / "stand").read_text() == stand


def test_sicherung_vor_migration(umgebung):
    umgebung.env["FINDUS_DB"] = "postgresql://findus:PASSWORT@localhost/findus"
    umgebung.lauf()
    umgebung.protokoll.write_text("")
    umgebung.commit("db/migrations/findus/0002_neu.sql", "SELECT 2;\n")
    umgebung.lauf()
    assert umgebung.aufrufe() == ["sicherung", "migration", "neustart"]


def test_umgeschriebenes_main_wird_abgelehnt(umgebung):
    umgebung.lauf()
    git(umgebung.quelle, "checkout", "-q", "--orphan", "neu")
    git(umgebung.quelle, "commit", "-q", "-m", "fremd")
    git(umgebung.quelle, "branch", "-f", "main", "neu")
    out = umgebung.lauf(ok=False)
    assert "baut nicht auf" in out
    assert umgebung.server() == "gut 1\n"


def test_zurueck_auf_vorherigen_stand(umgebung):
    umgebung.lauf()
    umgebung.commit("findus/server/server.py", "gut 2\n")
    umgebung.lauf()
    umgebung.lauf("--zurueck")
    assert umgebung.server() == "gut 1\n"
    assert "Eingespielt" in umgebung.lauf("--stand")
