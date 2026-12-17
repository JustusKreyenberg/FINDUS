"""findus/server/windows_betrieb.py: .env, Aufgaben-XML, Sicherung, Wächter mit Neustart, Aktualisieren von GitHub.
Die Windows-Teile (schtasks, icacls, netsh) werden nicht ausgeführt; alles andere läuft auch unter Linux."""
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import windows_betrieb as wb  # noqa: E402


def umbiegen(monkeypatch, hier, repo=None):
    logs = os.path.join(hier, "logs")
    for k, v in {"HIER": hier, "LOGS": logs, "ENV": os.path.join(hier, ".env"), "REPO": repo or hier,
                 "NEUSTART": os.path.join(logs, "neustart.anfordern"),
                 "SPERRE": os.path.join(logs, "aktualisieren.gesperrt"),
                 "PIDDATEI": os.path.join(logs, "server.pid")}.items():
        monkeypatch.setattr(wb, k, v)


def test_env_setzen_erhaelt_kommentare(tmp_path, monkeypatch):
    umbiegen(monkeypatch, str(tmp_path))
    (tmp_path / ".env").write_text("# Kommentar\nFINDUS_DB=alt\nANDERES=1\n", encoding="utf-8")
    monkeypatch.delenv("FINDUS_DB", raising=False)
    monkeypatch.delenv("PSQL", raising=False)
    wb.env_setzen({"FINDUS_DB": "neu", "PSQL": "x"})
    text = (tmp_path / ".env").read_text(encoding="utf-8")
    assert "# Kommentar" in text and "FINDUS_DB=neu" in text and "ANDERES=1" in text and "PSQL=x" in text
    assert wb.env_lesen()["FINDUS_DB"] == "neu"


def test_aufgabe_xml_dauerlaeufer_ohne_zeitgrenze():
    x = wb.aufgabe_xml("Test & Co", '"skript.py" dienst', "<BootTrigger><Enabled>true</Enabled></BootTrigger>", True)
    root = ET.fromstring(x.split("?>", 1)[1])
    ns = {"t": "http://schemas.microsoft.com/windows/2004/02/mit/task"}
    assert root.find("t:Settings/t:ExecutionTimeLimit", ns).text == "PT0S"
    assert root.find("t:Principals/t:Principal/t:UserId", ns).text == "S-1-5-18"
    assert root.find("t:RegistrationInfo/t:Description", ns).text == "Test & Co"
    kurz = ET.fromstring(wb.aufgabe_xml("x", "y", "<BootTrigger/>").split("?>", 1)[1])
    assert kurz.find("t:Settings/t:ExecutionTimeLimit", ns).text == "PT2H"


def test_sicherung_sqlite_und_aufraeumen(tmp_path, monkeypatch):
    umbiegen(monkeypatch, str(tmp_path))
    import sqlite3
    with sqlite3.connect(tmp_path / "findus.db") as c:
        c.execute("CREATE TABLE t(x)")
        c.execute("INSERT INTO t VALUES(1)")
    ziel = tmp_path / "sich"
    ziel.mkdir()
    alt = ziel / "findus_2020-01-01_0000.db"
    alt.write_text("alt")
    os.utime(alt, (time.time() - 40 * 86400,) * 2)
    fremd = ziel / "notiz.txt"
    fremd.write_text("bleibt")
    os.utime(fremd, (time.time() - 40 * 86400,) * 2)
    monkeypatch.setenv("FINDUS_DB", "sqlite:findus.db")
    monkeypatch.setenv("FINDUS_SICHERUNG", str(ziel))
    assert wb.sicherung()
    neu = [f for f in os.listdir(ziel) if f.startswith("findus_") and f.endswith(".db")]
    assert len(neu) == 1 and not alt.exists() and fremd.exists()
    with sqlite3.connect(ziel / neu[0]) as c:
        assert c.execute("SELECT x FROM t").fetchone() == (1,)


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


FAKE_SERVER = """import sys, http.server
port = int(sys.argv[sys.argv.index('--port') + 1])
print('fake server', port, flush=True)
http.server.ThreadingHTTPServer(('127.0.0.1', port), http.server.SimpleHTTPRequestHandler).serve_forever()
"""


def test_waechter_startet_und_startet_neu(tmp_path, monkeypatch):
    umbiegen(monkeypatch, str(tmp_path))
    (tmp_path / "server.py").write_text(FAKE_SERVER)
    monkeypatch.setattr(wb, "PORT", freier_port())
    args = wb.main.__globals__["argparse"].Namespace(host="127.0.0.1", extra=[], schnell=True)
    t = threading.Thread(target=wb.dienst, args=(args, 2), daemon=True)
    t.start()
    assert wb.gesund(versuche=40, pause=0.25), "erster Start antwortet nicht"
    assert wb.neustart()                       # Wächter beendet, startet neu, Server antwortet wieder
    deadline = time.time() + 20
    while time.time() < deadline and (tmp_path / "logs" / "dienst.log").read_text().count("startet") < 2:
        time.sleep(0.2)
    log = (tmp_path / "logs" / "dienst.log").read_text()
    assert log.count("server.py startet") == 2 and "Neustart angefordert" in log
    wb.neustart(warten=False)                  # zweite Runde beenden
    t.join(20)
    assert not t.is_alive()


def test_neustart_ohne_dienst(tmp_path, monkeypatch):
    umbiegen(monkeypatch, str(tmp_path))
    monkeypatch.setattr(wb.time, "sleep", lambda s: None)
    assert wb.neustart() is False
    assert not os.path.exists(wb.NEUSTART)


# ------------------------------------------------------------------ Aktualisieren mit Wegwerf-Repos
pytestmark_git = pytest.mark.skipif(not shutil.which("git"), reason="git nötig")


def git(cwd, *a):
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True)


def commit(quelle, pfad, text, msg):
    p = os.path.join(quelle, pfad)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w") as f:
        f.write(text)
    git(quelle, "add", "-A")
    git(quelle, "commit", "-q", "-m", msg)


@pytest.fixture
def klon(tmp_path, monkeypatch):
    quelle = str(tmp_path / "quelle")
    os.makedirs(quelle)
    git(quelle, "init", "-q", "-b", "main")
    commit(quelle, "findus/server/server.py", "v1\n", "start")
    ziel = str(tmp_path / "FINDUS")
    git(str(tmp_path), "clone", "-q", quelle, ziel)
    hier = os.path.join(ziel, "findus", "server")
    umbiegen(monkeypatch, hier, ziel)
    monkeypatch.setenv("FINDUS_DB", "sqlite:findus.db")
    aufrufe = []
    zustand = {"ok": True}
    monkeypatch.setattr(wb, "neustart", lambda a=None, warten=True: aufrufe.append(1) or zustand["ok"])
    return quelle, ziel, aufrufe, zustand


def args(pruefen=False):
    return wb.main.__globals__["argparse"].Namespace(pruefen=pruefen, ohne_neustart=False)


def kopf(ziel):
    return subprocess.run(["git", "-C", ziel, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


@pytestmark_git
def test_aktualisieren_nichts_neu(klon):
    quelle, ziel, aufrufe, zustand = klon
    assert wb.aktualisieren(args()) == 0 and aufrufe == []


@pytestmark_git
def test_aktualisieren_einspielen_und_nur_doku(klon):
    quelle, ziel, aufrufe, zustand = klon
    commit(quelle, "docs/x.md", "doku\n", "nur doku")
    assert wb.aktualisieren(args(pruefen=True)) == 0 and kopf(ziel) != kopf(quelle)   # --pruefen ändert nichts
    assert wb.aktualisieren(args()) == 0
    assert kopf(ziel) == kopf(quelle) and aufrufe == []                               # kein Neustart
    commit(quelle, "findus/server/server.py", "v2\n", "server neu")
    assert wb.aktualisieren(args()) == 0
    assert open(os.path.join(ziel, "findus/server/server.py")).read() == "v2\n" and aufrufe == [1]


@pytestmark_git
def test_aktualisieren_fehler_zurueck_und_sperre(klon):
    quelle, ziel, aufrufe, zustand = klon
    alt = kopf(ziel)
    open(os.path.join(ziel, "findus/server/.env"), "w").write("FINDUS_DB=sqlite:findus.db\n")   # bleibt erhalten
    commit(quelle, "findus/server/server.py", "kaputt\n", "kaputt")
    zustand["ok"] = False
    assert wb.aktualisieren(args()) == 1
    assert kopf(ziel) == alt and open(os.path.join(ziel, "findus/server/server.py")).read() == "v1\n"
    assert os.path.exists(os.path.join(ziel, "findus/server/.env"))
    assert os.path.exists(wb.SPERRE)
    n = len(aufrufe)
    assert wb.aktualisieren(args()) == 0 and len(aufrufe) == n                       # gesperrt: kein neuer Versuch
    zustand["ok"] = True
    commit(quelle, "findus/server/server.py", "v3\n", "repariert")                   # neuer Stand hebt die Sperre auf
    assert wb.aktualisieren(args()) == 0 and kopf(ziel) == kopf(quelle) and not os.path.exists(wb.SPERRE)


@pytestmark_git
def test_aktualisieren_umbau_migration_spielt_sicherung_zurueck(klon, monkeypatch):
    """Regel_UmbauMigration: Umbau-Migration und Server antwortet nicht → Sicherung von vorher zurück, alter Stand, Sperre."""
    quelle, ziel, aufrufe, zustand = klon
    alt = kopf(ziel)
    monkeypatch.setenv("FINDUS_DB", "postgresql://findus:PASSWORT@localhost/findus")
    monkeypatch.setattr(wb, "sicherung", lambda a=None: "C:/FINDUS-Sicherung/findus_vorher.dump")
    monkeypatch.setattr(wb, "stopp", lambda a=None: aufrufe.append("stopp"))
    echt, gerufen = wb.run, []

    def run(args, **kw):
        if any(str(x).endswith(("migrate.py", "sicherung_einspielen.py")) for x in args):
            gerufen.append([os.path.basename(str(x)) for x in args if str(x).endswith(".py")][0])
            return subprocess.CompletedProcess(args, 0, "", "")
        return echt(args, **kw)
    monkeypatch.setattr(wb, "run", run)
    commit(quelle, "db/migrations/findus/0002_umbau_namen.sql", "ALTER TABLE x RENAME COLUMN a TO b;\n", "umbau")
    zustand["ok"] = False
    assert wb.aktualisieren(args()) == 1
    assert gerufen == ["migrate.py", "sicherung_einspielen.py"] and "stopp" in aufrufe
    assert kopf(ziel) == alt


@pytestmark_git
def test_aktualisieren_umgeschriebenes_main(klon):
    quelle, ziel, aufrufe, zustand = klon
    git(quelle, "commit", "-q", "--amend", "-m", "umgeschrieben")
    alt = kopf(ziel)
    assert wb.aktualisieren(args()) == 1 and kopf(ziel) == alt


def test_rechte_ordner_nie_inheritance_r_mit_T(tmp_path, monkeypatch):
    """Fehler vom 14.12.2026: /inheritance:r zusammen mit /T ließ Dateien ohne jedes Recht zurück."""
    umbiegen(monkeypatch, str(tmp_path))
    aufrufe = []

    class R:
        returncode, stderr = 0, ""
        stdout = "C:\\FINDUS NT-AUTORITÄT\\SYSTEM:(I)(F)"

    monkeypatch.setattr(wb, "run", lambda args, **kw: aufrufe.append(args) or R())
    assert wb.rechte_ordner()
    for a in aufrufe:
        assert not ("/inheritance:r" in a and "/T" in a), a
    assert aufrufe[0][2:4] == ["/reset", "/T"]          # erst alles auf geerbt zurück
    assert "/grant:r" in aufrufe[1] and "/T" not in aufrufe[1]
    assert aufrufe[2][2:] == ["/inheritance:r"]


def test_pakete_pruefen_erkennt_benutzerprofil(monkeypatch):
    """Fehler vom 14.12.2026: psycopg nur im Benutzerprofil, der Dienst (SYSTEM) startete nicht."""
    class R:
        def __init__(self, code):
            self.returncode, self.stderr, self.stdout = code, "ModuleNotFoundError: No module named 'psycopg'", ""
    aufrufe = []
    monkeypatch.setattr(wb, "run", lambda args, **kw: aufrufe.append(args) or R(1))
    monkeypatch.setattr(wb, "PY", r"C:\Users\x\AppData\Local\Python\bin\python.exe")
    f = wb.pakete_pruefen()
    assert len(f) == 2 and "Benutzerprofil" in f[0] and "psycopg" in f[1]
    assert aufrufe[0][1] == "-s"                    # ohne Benutzer-site-packages, wie der Dienst
    monkeypatch.setattr(wb, "run", lambda args, **kw: R(0))
    monkeypatch.setattr(wb, "PY", r"C:\Program Files\Python314\python.exe")
    assert wb.pakete_pruefen() == []


def test_import_meldet_unerreichbaren_datenordner(tmp_path, monkeypatch):
    umbiegen(monkeypatch, str(tmp_path))
    datei = tmp_path / "keinordner"
    datei.write_text("x")                                   # eine Datei statt eines Ordners → makedirs scheitert
    monkeypatch.setenv("FINDUS_DATEN", str(datei))
    monkeypatch.setenv("FINDUS_DB", f"sqlite:{tmp_path / 'f.db'}")
    a = wb.main.__globals__["argparse"].Namespace(nur=None)
    assert wb.importieren(a) == 1
    assert "nicht erreichbar" in (tmp_path / "logs" / "import.log").read_text(encoding="utf-8")
    assert not (tmp_path / "logs" / "import.laeuft").exists()


def test_kindprozesse_schreiben_utf8(tmp_path):
    """Fehler vom 14.12.2026: migrate.py brach im Hintergrund (cp1252) am Häkchen ✓ ab, jedes Update wurde zurückgerollt."""
    skript = tmp_path / "k.py"
    skript.write_text("print('\\u2713 \\u2013 \\u2026 Ä')\n", encoding="utf-8")
    r = wb.run([sys.executable, str(skript)], env=dict(os.environ, PYTHONIOENCODING="cp1252"))
    assert r.returncode != 0                                   # so sah es vorher aus
    r = wb.run([sys.executable, str(skript)])                  # Standard: UTF-8 für Kind-Prozesse
    assert r.returncode == 0 and "✓" in r.stdout
    mig = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "db", "migrate.py"),
               encoding="utf-8").read()
    assert 'reconfigure(encoding="utf-8"' in mig


def test_aufgabe_takt_aus_xml():
    assert wb.aufgabe_takt("<Repetition><Interval>PT15M</Interval></Repetition>") == 15
    assert wb.aufgabe_takt("<Interval>PT1M</Interval>") == 1
    assert wb.aufgabe_takt("<Interval>PT1H</Interval>") == 60
    assert wb.aufgabe_takt("nichts") is None


def test_import_ruhezeit_einstellbar(monkeypatch):
    import importe
    monkeypatch.setenv("FINDUS_IMPORT_RUHE", "20")
    assert importe._ruhe() == 20
    monkeypatch.setenv("FINDUS_IMPORT_RUHE", "1")
    assert importe._ruhe() == 10                             # nie kürzer als 10 s
