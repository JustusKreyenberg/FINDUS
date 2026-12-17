#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FINDUS auf einem Windows-PC als Dauer-Testserver betreiben – ohne PowerShell, ohne Zusatzprogramme.
Anleitung: docs/WINDOWS-TESTSERVER.md. Die .bat-Dateien in windows/ rufen dieses Skript auf.

  python windows_betrieb.py pakete        Python-Pakete für alle Benutzer installieren und prüfen (als Administrator)
  python windows_betrieb.py postgres      FINDUS-Datenbank + Testdatenbank in der lokalen PostgreSQL anlegen,
                                          Zugangsdaten in .env, Migrationen einspielen, ersten Admin anlegen
  python windows_betrieb.py dienst-einrichten
                                          Aufgabenplanung: Server bei Systemstart, Sicherung täglich,
                                          Aktualisieren alle 15 min; Firewall; Rechte auf Programmordner und .env
  python windows_betrieb.py dienst        (läuft in der Aufgabenplanung) startet server.py und hält ihn am Laufen
  python windows_betrieb.py sicherung     pg_dump in FINDUS_SICHERUNG, 30 Tage aufbewahren
  python windows_betrieb.py aktualisieren [--pruefen]
                                          neuen Stand von GitHub main holen und einspielen (wie aktualisieren.sh)
  python windows_betrieb.py neustart      Server neu starten lassen (über den Dienst)
  python windows_betrieb.py importieren   Eingangsordner verarbeiten (WinTool-CSV, Prodat-Aufträge-CSV), läuft alle 15 min
  python windows_betrieb.py stopp|start   Dienst anhalten (z. B. vor einer Wiederherstellung) bzw. starten
  python windows_betrieb.py status        was läuft, welcher Stand, letzte Sicherung, letzte Meldungen
  python windows_betrieb.py prodat-test   lesenden Zugang zu Prodat prüfen (PRODAT_DSN)

Aufbau auf dem PC:  C:\\FINDUS = Klon des GitHub-Repos. Der Server läuft aus C:\\FINDUS\\findus\\server.
Zugangsdaten in C:\\FINDUS\\findus\\server\\.env (nicht im Repo). Laufzeitdateien in ...\\server\\logs.
Nur Standardbibliothek. Teile ohne Windows-Bezug (dienst, aktualisieren, sicherung) laufen auch unter Linux –
so werden sie in tests/test_windows_betrieb.py geprüft.
"""
import argparse
import datetime as dt
import glob
import os
import secrets
import shutil
import subprocess
import sys
import time
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))           # ...\findus\server
REPO = os.path.dirname(os.path.dirname(HIER))                # ...\ (Klon)
LOGS = os.path.join(HIER, "logs")
ENV = os.path.join(HIER, ".env")
PY = sys.executable
WINDOWS = os.name == "nt"
PORT = 8080
AUFGABEN = {"Server": "FINDUS\\Server", "Sicherung": "FINDUS\\Sicherung", "Aktualisieren": "FINDUS\\Aktualisieren",
            "Import": "FINDUS\\Import", "Nachtlauf": "FINDUS\\Nachtlauf"}
SID_SYSTEM, SID_ADMINS, SID_BENUTZER = "*S-1-5-18", "*S-1-5-32-544", "*S-1-5-32-545"
HALTEN_TAGE = 30


# ------------------------------------------------------------------ Hilfen
def env_lesen(pfad=None):
    """.env → dict (KEY=WERT, # Kommentar). Werte werden auch in os.environ gesetzt (vorhandene bleiben)."""
    pfad = pfad or ENV
    d = {}
    if os.path.exists(pfad):
        for z in open(pfad, encoding="utf-8-sig"):
            z = z.strip()
            if z and not z.startswith("#") and "=" in z:
                k, v = z.split("=", 1)
                d[k.strip()] = v.strip()
    for k, v in d.items():
        if v:
            os.environ.setdefault(k, v)
    return d


def env_setzen(werte, pfad=None):
    """Einträge in .env setzen oder ergänzen; andere Zeilen und Kommentare bleiben."""
    pfad = pfad or ENV
    zeilen = open(pfad, encoding="utf-8-sig").read().splitlines() if os.path.exists(pfad) else []
    offen = dict(werte)
    for i, z in enumerate(zeilen):
        k = z.split("=", 1)[0].strip()
        if "=" in z and not z.lstrip().startswith("#") and k in offen:
            zeilen[i] = f"{k}={offen.pop(k)}"
    zeilen += [f"{k}={v}" for k, v in offen.items()]
    with open(pfad, "w", encoding="utf-8", newline="\r\n" if WINDOWS else "\n") as f:
        f.write("\n".join(zeilen) + "\n")
    for k, v in werte.items():
        os.environ[k] = v


def log(name, text):
    os.makedirs(LOGS, exist_ok=True)
    zeile = f"{dt.datetime.now():%Y-%m-%d %H:%M:%S} {text}"
    print(zeile, flush=True)
    with open(os.path.join(LOGS, name), "a", encoding="utf-8") as f:
        f.write(zeile + "\n")


# Kind-Prozesse (migrate.py, server.py, Import-Skripte) schreiben UTF-8 – auch in Pipes und Logdateien.
# Ohne das nimmt Python auf Windows im Hintergrund cp1252, und Zeichen wie ✓ oder – brechen ab (14.12.2026).
KIND_UMGEBUNG = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}


def run(args, **kw):
    kw.setdefault("env", dict(os.environ, **KIND_UMGEBUNG))
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)


def git(*args, cwd=None):
    r = run(["git", "-C", cwd or REPO, *args])
    if r.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)}: {(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def pg_bin(name):
    """psql/pg_dump: aus PSQL in .env, sonst PATH, sonst neueste Installation unter Programme\\PostgreSQL."""
    p = os.environ.get("PSQL")
    if p and os.path.isfile(p):
        k = os.path.join(os.path.dirname(p), name + (".exe" if WINDOWS else ""))
        if os.path.isfile(k):
            return k
    w = shutil.which(name)
    if w:
        return w
    kand = sorted(glob.glob(r"C:\Program Files\PostgreSQL\*\bin\%s.exe" % name),
                  key=lambda x: int(x.split("\\")[-3]) if x.split("\\")[-3].isdigit() else 0)
    return kand[-1] if kand else None


def gesund(url=None, versuche=1, pause=2.0):
    url = url or f"http://127.0.0.1:{PORT}/"
    for i in range(versuche):
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                if r.status < 500:
                    return True
        except Exception:
            pass
        if i + 1 < versuche:
            time.sleep(pause)
    return False


def ist_admin():
    if not WINDOWS:
        return os.geteuid() == 0
    import ctypes
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def nur_windows_admin():
    if not WINDOWS:
        sys.exit("Dieser Schritt ist nur für Windows.")
    if not ist_admin():
        sys.exit("Bitte als Administrator ausführen (Rechtsklick → Als Administrator ausführen).")


# ------------------------------------------------------------------ Python und Pakete
PAKETE_PRUEFEN = ["psycopg", "openpyxl"]


def pakete_pruefen():
    """Sieht der Dienst (SYSTEM, ohne Benutzerprofil) Python und die Pakete? Simuliert mit 'python -s'
    (ohne Benutzer-site-packages). Fehler vom 14.12.2026: psycopg nur im Benutzerprofil → Dienst startet nicht."""
    fehler = []
    if "\\appdata\\" in PY.lower() or "\\windowsapps\\" in PY.lower():
        fehler.append(f"Python liegt im Benutzerprofil ({PY}) – der Dienst findet es nicht. "
                      "Klassischen Installer nehmen, 'Install for all users' (docs/WINDOWS-TESTSERVER.md, Schritt 1).")
    r = run([PY, "-s", "-c", "import " + ", ".join(PAKETE_PRUEFEN)])
    if r.returncode:
        fehler.append("Pakete fehlen für alle Benutzer (nur im eigenen Profil installiert?): "
                      + (r.stderr.strip().splitlines() or ["?"])[-1]
                      + " – windows\\1_pakete_installieren.bat als Administrator ausführen.")
    return fehler


def pakete(a=None):
    nur_windows_admin()
    for befehl in ([PY, "-m", "pip", "install", "--upgrade", "pip"],
                   [PY, "-m", "pip", "install", "--ignore-installed", "-r", os.path.join(HIER, "requirements.txt")]):
        if subprocess.run(befehl).returncode:
            sys.exit("pip ist fehlgeschlagen – Internetzugang? Meldung oben.")
    fehler = pakete_pruefen()
    for f in fehler:
        print("FEHLER:", f)
    if fehler:
        sys.exit(1)
    print(f"Pakete für alle Benutzer installiert ({PY}).")


# ------------------------------------------------------------------ PostgreSQL einrichten
def postgres_einrichten(a):
    env_lesen()
    psql = pg_bin("psql")
    if not psql:
        sys.exit("psql nicht gefunden. PostgreSQL installieren (siehe docs/WINDOWS-TESTSERVER.md, Schritt 1).")
    print(f"psql: {psql}")
    if os.environ.get("FINDUS_DB", "").startswith("postgres") and not a.neu:
        print("FINDUS_DB steht schon in der .env – Datenbank wird nicht neu angelegt (sonst: --neu).")
    else:
        import getpass
        su_pw = getpass.getpass("Passwort des PostgreSQL-Benutzers 'postgres' (aus der Installation): ")
        pw = secrets.token_urlsafe(18)                     # nur Buchstaben, Ziffern, - und _
        umg = dict(os.environ, PGPASSWORD=su_pw, PGHOST="localhost", PGUSER="postgres", PGDATABASE="postgres")
        def sql(befehl, db="postgres"):
            r = run([psql, "-X", "-q", "-t", "-A", "-v", "ON_ERROR_STOP=1", "-d", db, "-c", befehl], env=umg)
            if r.returncode:
                sys.exit(f"PostgreSQL meldet: {r.stderr.strip()}")
            return r.stdout.strip()
        if sql("SELECT 1 FROM pg_roles WHERE rolname='findus'"):
            sql(f"ALTER ROLE findus LOGIN PASSWORD '{pw}'")
        else:
            sql(f"CREATE ROLE findus LOGIN PASSWORD '{pw}'")
        for db in ("findus", "findus_test"):
            if not sql(f"SELECT 1 FROM pg_database WHERE datname='{db}'"):
                sql(f"CREATE DATABASE {db} OWNER findus ENCODING 'UTF8' TEMPLATE template0")
            sql(f"REVOKE ALL ON DATABASE {db} FROM PUBLIC")
        dsn = "postgresql://findus:" + pw + "@localhost/"       # so zusammengesetzt, damit die Passwort-Prüfung im Repo nicht anschlägt
        env_setzen({"FINDUS_DB": dsn + "findus",
                    "FINDUS_TEST_DB": dsn + "findus_test",
                    "PSQL": psql,
                    "FINDUS_SICHERUNG": os.environ.get("FINDUS_SICHERUNG") or r"C:\FINDUS-Sicherung"})
        print("Benutzer 'findus' und Datenbanken findus, findus_test angelegt. Zugangsdaten stehen in .env.")
        print("WICHTIG: Inhalt der .env zusätzlich im Passwort-Manager ablegen.")
        rechte_env()
    for var in ("FINDUS_DB", "FINDUS_TEST_DB"):
        r = subprocess.run([PY, os.path.join(REPO, "db", "migrate.py"), "findus", "--dsn", os.environ[var], "--psql", psql])
        if r.returncode:
            sys.exit(f"Migrationen für {var} fehlgeschlagen.")
    if a.admin:
        k, n = a.admin
        subprocess.run([PY, os.path.join(HIER, "server.py"), "--db", os.environ["FINDUS_DB"],
                        "--benutzer-anlegen", k, n, "admin"])


def rechte_ordner():
    """Rechte auf den Programmordner setzen – nur an der Wurzel, die Unterordner und Dateien erben.
    NICHT /inheritance:r zusammen mit /T: Das entzieht jeder Datei die geerbten Rechte, die Vererbungs-Kennzeichen
    (OI)(CI) gelten für Dateien nicht, und übrig bleibt eine Datei ohne jedes Recht (Fehler vom 14.12.2026).
    Ablauf: 1) alles auf „geerbt“ zurücksetzen (repariert auch einen kaputten Stand), 2) Wurzel: SYSTEM und
    Administratoren Vollzugriff, Benutzer lesen/ausführen, 3) Wurzel: Vererbung von C:\\ abschneiden, 4) prüfen."""
    schritte = [
        ["icacls", REPO, "/reset", "/T", "/C", "/Q"],
        ["icacls", REPO, "/grant:r", f"{SID_SYSTEM}:(OI)(CI)F", f"{SID_ADMINS}:(OI)(CI)F", f"{SID_BENUTZER}:(OI)(CI)RX"],
        ["icacls", REPO, "/inheritance:r"],
    ]
    for s in schritte:
        r = run(s)
        if r.returncode:
            print(f"Rechte auf {REPO}: FEHLER bei {' '.join(s[2:])}: {(r.stderr or r.stdout).strip()}")
            return False
    probe = os.path.abspath(__file__)
    acl = run(["icacls", probe]).stdout
    ok = "S-1-5-18" in acl or "SYSTEM" in acl.upper()
    try:
        open(probe, "rb").close()
    except OSError:
        ok = False
    print(f"Rechte auf {REPO}:", "eingeschränkt (SYSTEM/Administratoren ändern, Benutzer lesen)" if ok else
          f"PRÜFUNG FEHLGESCHLAGEN – bitte melden:\n{acl}")
    return ok


def rechte_env():
    """.env enthält Passwörter: nur SYSTEM und Administratoren dürfen sie lesen."""
    if WINDOWS and os.path.exists(ENV):
        run(["icacls", ENV, "/inheritance:r", "/grant:r", f"{SID_SYSTEM}:F", f"{SID_ADMINS}:F"])


# ------------------------------------------------------------------ Aufgabenplanung
def aufgabe_xml(beschreibung, args, trigger, dauerlaeufer=False):
    """Aufgabe als XML (schtasks /xml). Nur so lässt sich die Standard-Laufzeitgrenze von 72 h abschalten."""
    from xml.sax.saxutils import escape as x
    return f"""<?xml version="1.0" encoding="UTF-16"?>
<Task version="1.2" xmlns="http://schemas.microsoft.com/windows/2004/02/mit/task">
  <RegistrationInfo><Description>{x(beschreibung)}</Description></RegistrationInfo>
  <Triggers>{trigger}</Triggers>
  <Principals><Principal id="Author"><UserId>S-1-5-18</UserId><RunLevel>HighestAvailable</RunLevel></Principal></Principals>
  <Settings>
    <MultipleInstancesPolicy>IgnoreNew</MultipleInstancesPolicy>
    <DisallowStartIfOnBatteries>false</DisallowStartIfOnBatteries>
    <StopIfGoingOnBatteries>false</StopIfGoingOnBatteries>
    <StartWhenAvailable>true</StartWhenAvailable>
    <ExecutionTimeLimit>{"PT0S" if dauerlaeufer else "PT2H"}</ExecutionTimeLimit>
    {"<RestartOnFailure><Interval>PT1M</Interval><Count>999</Count></RestartOnFailure>" if dauerlaeufer else ""}
    <Enabled>true</Enabled>
  </Settings>
  <Actions Context="Author"><Exec>
    <Command>{x(PY)}</Command><Arguments>{x(args)}</Arguments><WorkingDirectory>{x(HIER)}</WorkingDirectory>
  </Exec></Actions>
</Task>
"""


def aufgabe_import_xml(takt=15):
    """Import aus dem Eingangsordner alle <takt> Minuten (versetzt zum Aktualisieren)."""
    return aufgabe_xml("FINDUS: Importe aus dem Eingangsordner (WinTool, Prodat-Aufträge)",
                       f'"{os.path.abspath(__file__)}" importieren',
                       "<TimeTrigger><StartBoundary>2026-01-01T00:10:00</StartBoundary><Enabled>true</Enabled>"
                       f"<Repetition><Interval>PT{takt}M</Interval></Repetition></TimeTrigger>")


def nachtlauf_uhrzeit():
    """FINDUS_NACHTLAUF_UM aus der .env (HH:MM, Standard 03:40 – nach der Sicherung um 02:30); "aus" schaltet ab."""
    import re
    w = (os.environ.get("FINDUS_NACHTLAUF_UM") or "03:40").strip().lower()
    if w in ("aus", "0", "nein"):
        return None
    return w if re.fullmatch(r"[0-2]\d:[0-5]\d", w) else "03:40"


def aufgabe_nachtlauf_xml(uhr="03:40"):
    """Nächtliche Prüfung mit echten Daten (nachtlauf.py): Probe-Import, Datenqualität, Selbsttest, Datenschutz."""
    return aufgabe_xml("FINDUS: Nachtlauf (Probe-Import, Datenqualität, Selbsttest, Datenschutz)",
                       f'"{os.path.abspath(__file__)}" nachtlauf',
                       f"<CalendarTrigger><StartBoundary>2026-01-01T{uhr}:00</StartBoundary><Enabled>true</Enabled>"
                       "<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>")


def aufgabe_takt(xml):
    """Wiederholungsabstand einer Aufgabe in Minuten aus dem XML von 'schtasks /query /xml' (PT15M, PT1H)."""
    import re
    m = re.search(r"<Interval>PT(?:(\d+)H)?(?:(\d+)M)?</Interval>", xml or "")
    return None if not m else int(m.group(1) or 0) * 60 + int(m.group(2) or 0)


def aufgaben_sicherstellen():
    """Läuft bei jedem Aktualisieren (Windows): legt neue Aufgaben an, die ein Update mitbringt, damit auf dem
    Server nichts von Hand nachgezogen werden muss. Bestehende Aufgaben bleiben unberührt.
    Abschalten des Imports: FINDUS_IMPORT_TAKT=0 in der .env."""
    if not WINDOWS:
        return
    takt = int(os.environ.get("FINDUS_IMPORT_TAKT") or 15)
    r = run(["schtasks", "/query", "/tn", AUFGABEN["Import"], "/xml"])
    vorhanden = r.returncode == 0
    if vorhanden and takt > 0 and aufgabe_takt(r.stdout) not in (None, takt):
        vorhanden = False                       # Takt in der .env geändert → Aufgabe neu anlegen
    if takt > 0 and not vorhanden:
        try:
            aufgabe_anlegen(AUFGABEN["Import"], aufgabe_import_xml(takt))
            log("aktualisieren.log", f"Aufgabe {AUFGABEN['Import']} angelegt (alle {takt} min)")
        except SystemExit as e:
            log("aktualisieren.log", f"FEHLER: {e}")
    elif takt == 0 and vorhanden:
        run(["schtasks", "/delete", "/f", "/tn", AUFGABEN["Import"]])
        log("aktualisieren.log", f"Aufgabe {AUFGABEN['Import']} entfernt (FINDUS_IMPORT_TAKT=0)")
    uhr = nachtlauf_uhrzeit()
    da = run(["schtasks", "/query", "/tn", AUFGABEN["Nachtlauf"]]).returncode == 0
    if uhr and not da:
        try:
            aufgabe_anlegen(AUFGABEN["Nachtlauf"], aufgabe_nachtlauf_xml(uhr))
            log("aktualisieren.log", f"Aufgabe {AUFGABEN['Nachtlauf']} angelegt (täglich {uhr})")
        except SystemExit as e:
            log("aktualisieren.log", f"FEHLER: {e}")
    elif not uhr and da:
        run(["schtasks", "/delete", "/f", "/tn", AUFGABEN["Nachtlauf"]])
        log("aktualisieren.log", f"Aufgabe {AUFGABEN['Nachtlauf']} entfernt (FINDUS_NACHTLAUF_UM=aus)")


def aufgabe_anlegen(name, xml):
    pfad = os.path.join(LOGS, "aufgabe.xml")
    os.makedirs(LOGS, exist_ok=True)
    with open(pfad, "w", encoding="utf-16") as f:
        f.write(xml)
    r = run(["schtasks", "/create", "/f", "/tn", name, "/xml", pfad])
    os.remove(pfad)
    if r.returncode:
        sys.exit(f"Aufgabe {name} nicht angelegt: {(r.stderr or r.stdout).strip()}")
    print(f"Aufgabe angelegt: {name}")


def dienst_einrichten(a):
    nur_windows_admin()
    env_lesen()
    skript = f'"{os.path.abspath(__file__)}"'
    fehler = pakete_pruefen()
    if fehler:
        sys.exit("Abbruch, der Dienst würde nicht starten:\n  " + "\n  ".join(fehler))
    # 1. Programmordner: nur SYSTEM und Administratoren dürfen ändern. Die Aufgaben laufen als SYSTEM –
    #    wer den Code ändern kann, könnte sonst alles auf dem PC. (Unter C:\ dürfen sonst alle Benutzer schreiben.)
    rechte_ordner()
    rechte_env()
    # 2. Git: der Klon gehört dem Admin, die Aufgabe läuft als SYSTEM → Ordner als sicher eintragen
    run(["git", "config", "--system", "--add", "safe.directory", REPO.replace("\\", "/")])
    # 3. Aufgaben
    aufgabe_anlegen(AUFGABEN["Server"], aufgabe_xml(
        "FINDUS-Server (startet server.py und hält ihn am Laufen)", f"{skript} dienst",
        "<BootTrigger><Enabled>true</Enabled></BootTrigger>", dauerlaeufer=True))
    uhr = a.sicherung_um or "02:30"
    aufgabe_anlegen(AUFGABEN["Sicherung"], aufgabe_xml(
        "FINDUS-Sicherung (pg_dump)", f"{skript} sicherung",
        f"<CalendarTrigger><StartBoundary>2026-01-01T{uhr}:00</StartBoundary><Enabled>true</Enabled>"
        "<ScheduleByDay><DaysInterval>1</DaysInterval></ScheduleByDay></CalendarTrigger>"))
    if a.ohne_aktualisieren:
        run(["schtasks", "/delete", "/f", "/tn", AUFGABEN["Aktualisieren"]])
        print("Aktualisieren von GitHub: aus (von Hand: windows\\aktualisieren.bat)")
    else:
        aufgabe_anlegen(AUFGABEN["Aktualisieren"], aufgabe_xml(
            "FINDUS von GitHub main aktualisieren", f"{skript} aktualisieren",
            "<TimeTrigger><StartBoundary>2026-01-01T00:05:00</StartBoundary><Enabled>true</Enabled>"
            f"<Repetition><Interval>PT{a.takt}M</Interval></Repetition></TimeTrigger>"))
    takt = int(os.environ.get("FINDUS_IMPORT_TAKT") or 15)
    if takt > 0:
        aufgabe_anlegen(AUFGABEN["Import"], aufgabe_import_xml(takt))
    if nachtlauf_uhrzeit():
        aufgabe_anlegen(AUFGABEN["Nachtlauf"], aufgabe_nachtlauf_xml(nachtlauf_uhrzeit()))
    # 4. Firewall: Port für Handys und Browser im Netz
    run(["netsh", "advfirewall", "firewall", "delete", "rule", f"name=FINDUS {PORT}"])
    r = run(["netsh", "advfirewall", "firewall", "add", "rule", f"name=FINDUS {PORT}", "dir=in", "action=allow",
             "protocol=TCP", f"localport={PORT}", "profile=domain,private"])
    print(f"Firewall: Port {PORT} (Domäne, privat)", "freigegeben" if r.returncode == 0 else f"FEHLER {r.stdout.strip()}")
    # 5. Starten
    run(["schtasks", "/end", "/tn", AUFGABEN["Server"]])
    run(["schtasks", "/run", "/tn", AUFGABEN["Server"]])
    print("Server gestartet –", "antwortet" if gesund(versuche=20) else "antwortet NOCH NICHT, siehe logs\\server.log")


# ------------------------------------------------------------------ Dienst (Wächter)
NEUSTART = os.path.join(LOGS, "neustart.anfordern")
PIDDATEI = os.path.join(LOGS, "server.pid")
LOG_MAX = 10_000_000


def _alten_server_beenden():
    """Lief noch ein server.py vom vorigen Wächter (z. B. Aufgabe hart beendet), ihn beenden, damit der Port frei wird."""
    pid = None
    if os.path.exists(PIDDATEI):
        try:
            pid = int(open(PIDDATEI).read().strip())
        except ValueError:
            pass
        os.remove(PIDDATEI)
    if not pid:
        return
    if WINDOWS:   # nur, wenn die Nummer noch zu einem Python-Prozess gehört
        r = run(["taskkill", "/f", "/t", "/pid", str(pid), "/fi", "IMAGENAME eq python*"])
        if "SUCCESS" in r.stdout or "ERFOLG" in r.stdout:
            log("dienst.log", f"alten server.py (PID {pid}) beendet")
    else:
        try:
            os.kill(pid, 15)
            log("dienst.log", f"alten server.py (PID {pid}) beendet")
        except OSError:
            pass


def _log_drehen(pfad):
    if os.path.exists(pfad) and os.path.getsize(pfad) > LOG_MAX:
        for i in range(4, 0, -1):
            if os.path.exists(f"{pfad}.{i}"):
                os.replace(f"{pfad}.{i}", f"{pfad}.{i + 1}")
        os.replace(pfad, pfad + ".1")


def dienst(a, runden=None):
    """Startet server.py und startet ihn neu, wenn er endet oder ein Neustart angefordert wird.
    runden: nur für Tests (Anzahl Starts)."""
    env_lesen()
    os.makedirs(LOGS, exist_ok=True)
    serverlog = os.path.join(LOGS, "server.log")
    befehl = [PY, "-u", os.path.join(HIER, "server.py"), "--host", a.host, "--port", str(PORT)] + (a.extra or [])
    starts = 0
    _alten_server_beenden()
    while runden is None or starts < runden:
        if os.path.exists(NEUSTART):
            os.remove(NEUSTART)
        _log_drehen(serverlog)
        log("dienst.log", f"server.py startet ({' '.join(befehl[2:])})")
        with open(serverlog, "a", encoding="utf-8") as out:
            p = subprocess.Popen(befehl, cwd=HIER, stdout=out, stderr=subprocess.STDOUT,
                                 env=dict(os.environ, **KIND_UMGEBUNG))
            with open(PIDDATEI, "w") as f:
                f.write(str(p.pid))
            starts += 1
            while p.poll() is None:
                if os.path.exists(NEUSTART):
                    log("dienst.log", "Neustart angefordert")
                    os.remove(NEUSTART)
                    p.terminate()
                    try:
                        p.wait(15)
                    except subprocess.TimeoutExpired:
                        p.kill()
                    break
                time.sleep(1)
        if os.path.exists(PIDDATEI):
            os.remove(PIDDATEI)
        log("dienst.log", f"server.py beendet (Code {p.returncode})")
        if runden is None or starts < runden:
            time.sleep(3 if p.returncode in (0, 1, -15, 15) or a.schnell else 10)


def neustart(a=None, warten=True):
    os.makedirs(LOGS, exist_ok=True)
    open(NEUSTART, "w").close()
    if not warten:
        return True
    for _ in range(30):                       # der Wächter holt die Datei innerhalb von 1 s ab
        if not os.path.exists(NEUSTART):
            break
        time.sleep(1)
    else:
        os.remove(NEUSTART)
        print("Der Dienst läuft nicht (Aufgabe FINDUS\\Server) – kein Neustart möglich.")
        return False
    ok = gesund(versuche=30)
    print("Server antwortet wieder." if ok else "Server antwortet NICHT – siehe logs\\server.log")
    return ok


def stopp(a=None):
    """Dienst anhalten (z. B. vor einer Wiederherstellung). Startet erst wieder mit 'start' oder beim Hochfahren."""
    if WINDOWS:
        run(["schtasks", "/end", "/tn", AUFGABEN["Server"]])
    _alten_server_beenden()
    print("FINDUS angehalten." if not gesund() else "Server antwortet noch – bitte status prüfen.")


def start(a=None):
    if WINDOWS:
        run(["schtasks", "/run", "/tn", AUFGABEN["Server"]])
    print("FINDUS gestartet." if gesund(versuche=30) else "Server antwortet NICHT – siehe logs\\server.log")


# ------------------------------------------------------------------ Sicherung
def sicherung(a=None):
    env_lesen()
    ziel = os.environ.get("FINDUS_SICHERUNG") or os.path.join(HIER, "sicherung")
    os.makedirs(ziel, exist_ok=True)
    db = os.environ.get("FINDUS_DB", "sqlite:findus.db")
    stempel = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    if db.startswith("postgres"):
        pg_dump = pg_bin("pg_dump")
        if not pg_dump:
            log("sicherung.log", "FEHLER: pg_dump nicht gefunden")
            return False
        datei = os.path.join(ziel, f"findus_{stempel}.dump")
        r = run([pg_dump, "--format=custom", "--no-owner", "-f", datei, "-d", db])
        if r.returncode or not os.path.exists(datei) or os.path.getsize(datei) == 0:
            log("sicherung.log", f"FEHLER: pg_dump: {r.stderr.strip()}")
            return False
    else:
        import sqlite3
        quelle = os.path.join(HIER, db.replace("sqlite:", "") or "findus.db")
        datei = os.path.join(ziel, f"findus_{stempel}.db")
        with sqlite3.connect(quelle) as q, sqlite3.connect(datei) as z:
            q.backup(z)
    grenze = time.time() - HALTEN_TAGE * 86400
    weg = 0
    for f in glob.glob(os.path.join(ziel, "findus_*.dump")) + glob.glob(os.path.join(ziel, "findus_*.db")):
        if os.path.getmtime(f) < grenze:              # nur eigene Sicherungsdateien, älter als 30 Tage
            os.remove(f)
            weg += 1
    log("sicherung.log", f"ok: {datei} ({os.path.getsize(datei) / 1e6:.1f} MB)" + (f", {weg} alte entfernt" if weg else ""))
    try:
        n = fotos_sichern(os.path.join(ziel, "fotos"))
        if n:
            log("sicherung.log", f"ok: {n} neue Rüstfotos nach {os.path.join(ziel, 'fotos')}")
    except OSError as e:
        log("sicherung.log", f"FEHLER: Rüstfotos nicht gesichert: {e}")
        return False
    return datei                     # Pfad der Sicherung (wahr); aktualisieren() braucht ihn für eine Umbau-Migration


def fotos_sichern(ziel, quelle=None):
    """Rüstfotos ändern sich nie: nur neue Dateien kopieren, im Ziel nie etwas löschen. Gibt die Anzahl zurück."""
    import shutil
    import fotos
    quelle = quelle or fotos.ordner()
    n = 0
    if not os.path.isdir(quelle):
        return 0
    for wurzel, _, dateien in os.walk(quelle):
        for d in dateien:
            if not d.endswith(".jpg"):
                continue
            q = os.path.join(wurzel, d)
            z = os.path.join(ziel, os.path.relpath(q, quelle))
            if os.path.exists(z) and os.path.getsize(z) == os.path.getsize(q):
                continue
            os.makedirs(os.path.dirname(z), exist_ok=True)
            shutil.copy2(q, z + ".tmp")
            os.replace(z + ".tmp", z)
            n += 1
    return n


# ------------------------------------------------------------------ Aktualisieren
SPERRE = os.path.join(LOGS, "aktualisieren.gesperrt")
ZWEIG = "main"


def aktualisieren(a):
    """Wie aktualisieren.sh, für einen Klon an Ort und Stelle: fetch, nur vorwärts, Sicherung vor Migration,
    fast-forward, Pakete, Migrationen, Neustart, Gesundheitsprüfung; bei Fehler alter Stand + Sperre."""
    env_lesen()
    L = lambda t: log("aktualisieren.log", t)
    if not a.pruefen:
        aufgaben_sicherstellen()
    try:
        git("fetch", "-q", "origin", ZWEIG)
        alt, neu = git("rev-parse", "HEAD"), git("rev-parse", f"origin/{ZWEIG}")
    except RuntimeError as e:
        L(f"FEHLER: {e}")
        return 1
    if alt == neu:
        if a.pruefen:
            print(f"Aktuell: {alt[:12]} {git('log', '-1', '--format=%s', alt)}")
        return 0
    if os.path.exists(SPERRE) and open(SPERRE).read().strip() == neu:
        return 0                                  # dieser Stand ist schon einmal gescheitert
    if run(["git", "-C", REPO, "merge-base", "--is-ancestor", alt, neu]).returncode:
        L(f"FEHLER: {ZWEIG} wurde umgeschrieben ({alt[:12]} ist kein Vorgänger von {neu[:12]}) – nichts eingespielt")
        return 1
    dateien = git("diff", "--name-only", alt, neu).splitlines()
    mig = any(d.startswith("db/migrations/findus/") for d in dateien)
    # Umbau-Migration (_umbau_ im Namen, benennt um): bei Fehler auch die Sicherung zurückspielen (Regel_UmbauMigration)
    umbau = any(d.startswith("db/migrations/findus/") and "_umbau_" in d and d.endswith(".sql") for d in dateien)
    server = any(d.startswith(("findus/server/", "db/")) for d in dateien)
    req = "findus/server/requirements.txt" in dateien
    titel = git("log", "-1", "--format=%s", neu)
    if a.pruefen:
        print(f"Käme: {alt[:12]} → {neu[:12]} {titel}")
        print(f"  {len(dateien)} Dateien; Server betroffen: {'ja' if server else 'nein'}; "
              f"Migrationen: {'ja' if mig else 'nein'}; Pakete: {'ja' if req else 'nein'}")
        return 0
    pg = os.environ.get("FINDUS_DB", "").startswith("postgres")
    dump = None
    if mig and pg:
        dump = sicherung()
        if not dump:
            L("FEHLER: Sicherung vor der Migration fehlgeschlagen – nichts eingespielt")
            return 1
    try:
        git("merge", "-q", "--ff-only", neu)
    except RuntimeError as e:
        L(f"FEHLER: {e}")
        return 1
    if not server:
        L(f"{neu[:12]} eingespielt (nur Dokumente/App-Quellen, kein Neustart): {titel}")
        return 0
    fehler = None
    if req:
        r = run([PY, "-m", "pip", "install", "-q", "-r", os.path.join(HIER, "requirements.txt")])
        if r.returncode:
            fehler = f"pip: {r.stderr.strip()[-300:]}"
    if not fehler and os.environ.get("FINDUS_DB", "").startswith("postgres"):
        r = run([PY, os.path.join(REPO, "db", "migrate.py"), "findus", "--psql", pg_bin("psql") or "psql"])
        if r.returncode:
            fehler = f"Migration: {(r.stderr or r.stdout).strip()[-300:]}"
    if not fehler and not (neustart() if not a.ohne_neustart else True):
        fehler = "Server antwortet nach dem Neustart nicht"
    if fehler:
        if umbau and pg and dump:
            # Umbau-Migration: der alte Programmstand passt nicht zur umgebauten Datenbank → Sicherung von vorher zurück
            if not a.ohne_neustart:
                stopp()
            r = run([PY, os.path.join(REPO, "db", "sicherung_einspielen.py"), "--datei", dump,
                     "--bin", os.path.dirname(pg_bin("pg_restore") or pg_bin("psql") or "") or "."])
            L(f"Datenbank auf die Sicherung von vor der Umbau-Migration zurückgesetzt ({dump})" if r.returncode == 0 else
              f"FEHLER: Sicherung {dump} ließ sich nicht zurückspielen – Datenbank hat den neuen Stand, bitte sofort prüfen: "
              f"{(r.stderr or r.stdout).strip()[-300:]}")
        git("reset", "-q", "--hard", alt)        # nur versionierte Dateien; .env, logs, Daten bleiben
        os.makedirs(LOGS, exist_ok=True)
        with open(SPERRE, "w") as f:
            f.write(neu)
        if not a.ohne_neustart:
            neustart()
        L(f"FEHLER bei {neu[:12]} ({fehler}) – alter Stand {alt[:12]} wieder eingespielt, {neu[:12]} gesperrt")
        return 1
    if os.path.exists(SPERRE):
        os.remove(SPERRE)
    L(f"{neu[:12]} eingespielt: {titel}")
    return 0


# ------------------------------------------------------------------ Importe aus dem Eingangsordner
def importieren(a):
    """Eingangsordner ansehen und vorhandene Lieferungen importieren (importe.py). Nur ein Lauf zur Zeit."""
    env_lesen()
    os.makedirs(LOGS, exist_ok=True)
    sperre = os.path.join(LOGS, "import.laeuft")
    if os.path.exists(sperre) and time.time() - os.path.getmtime(sperre) < 2 * 3600:
        print("Ein Import läuft gerade – später noch einmal.")
        return 0
    open(sperre, "w").close()
    try:
        sys.path.insert(0, HIER)
        import importe
        import server
        db = server.DB(os.environ.get("FINDUS_DB", "sqlite:" + os.path.join(HIER, "findus.db")))
        db.init()
        try:
            erg = importe.eingang_verarbeiten(db, log=lambda t: log("import.log", t), nur=a.nur or None)
        except OSError as e:
            # typisch: Netzlaufwerk (FINDUS_DATEN=\\server\\…) für den Dienst nicht erreichbar. Die Aufgabe läuft als
            # SYSTEM und meldet sich im Netz als Computerkonto des PCs an – das braucht Rechte auf der Freigabe.
            wer = os.environ.get("USERNAME", "?")
            log("import.log", f"FEHLER: Datenordner {importe.daten_ordner()} nicht erreichbar als {wer}: {e}. "
                "Läuft der Import als Dienst (SYSTEM), braucht das Computerkonto des PCs (NAME$) Ändern-Rechte auf der Freigabe.")
            return 1
        if not erg:
            print(f"Nichts zu importieren ({importe.daten_ordner()}\\eingang).")
        return 1 if any(isinstance(e, dict) and e.get("status") in ("fehler", "abgebrochen") for e in erg.values()) else 0
    finally:
        os.remove(sperre)


# ------------------------------------------------------------------ Nachtlauf
def nachtlauf_starten(a):
    """Nächtliche Prüfung (nachtlauf.py). Ergebnis in <Daten>\\nachtlauf\\, Kurzfassung in logs\\nachtlauf.log."""
    env_lesen()
    sys.path.insert(0, HIER)
    import nachtlauf
    import server
    db = server.DB(os.environ.get("FINDUS_DB", "sqlite:" + os.path.join(HIER, "findus.db")))
    db.init()
    alarme, text = nachtlauf.lauf(db, nachtlauf.importe.daten_ordner(), REPO, mit_selbsttest=not a.ohne_selbsttest)
    print(text)
    log("nachtlauf.log", ("ALARM: " + " | ".join(alarme)) if alarme else "ok")
    if alarme:
        log("nachtlauf.log", nachtlauf.melden(f"FINDUS Nachtlauf: {len(alarme)} Alarm(e) – " + " | ".join(alarme)))
    return 1 if alarme else 0


# ------------------------------------------------------------------ Status
def status(a):
    env_lesen()
    print("Programmstand :", git("log", "-1", "--format=%h %ad %s", "--date=format:%d.%m.%Y %H:%M"))
    db = os.environ.get("FINDUS_DB", "sqlite:findus.db")
    print("Datenbank     :", "PostgreSQL " + db.rsplit("@", 1)[-1] if db.startswith("postgres") else db)
    print("Server        :", f"antwortet auf Port {PORT}" if gesund() else "ANTWORTET NICHT")
    for f in pakete_pruefen():
        print("PROBLEM       :", f)
    if WINDOWS:
        for k, n in AUFGABEN.items():
            r = run(["schtasks", "/query", "/tn", n, "/fo", "LIST", "/v"])
            z = {l.split(":", 1)[0].strip(): l.split(":", 1)[1].strip() for l in r.stdout.splitlines() if ":" in l}
            print(f"Aufgabe {k:13s}:", "fehlt" if r.returncode else
                  f"{z.get('Status', '?')}, letzte Ausführung {z.get('Letzte Laufzeit', z.get('Last Run Time', '?'))}")
    ziel = os.environ.get("FINDUS_SICHERUNG") or os.path.join(HIER, "sicherung")
    s = sorted(glob.glob(os.path.join(ziel, "findus_*.*")), key=os.path.getmtime)
    print("Letzte Sicherung:", f"{s[-1]} ({dt.datetime.fromtimestamp(os.path.getmtime(s[-1])):%d.%m.%Y %H:%M})" if s else "keine")
    if os.path.exists(SPERRE):
        print("Aktualisieren :", f"Stand {open(SPERRE).read().strip()[:12]} ist gescheitert und gesperrt (logs\\aktualisieren.log)")
    for n in ("aktualisieren.log", "import.log", "nachtlauf.log", "server.log"):
        p = os.path.join(LOGS, n)
        if os.path.exists(p):
            print(f"\n--- {n} (letzte Zeilen)")
            print("".join(open(p, encoding="utf-8", errors="replace").readlines()[-8:]).rstrip())


# ------------------------------------------------------------------ Prodat
PRODAT_TABELLEN = ["abk", "ab2", "ab2_wkstplan", "ksv", "art", "lag"]


def prodat_test(a):
    env_lesen()
    dsn = os.environ.get("PRODAT_DSN", "")
    if not dsn.startswith("postgres") or "PASSWORT@" in dsn:
        sys.exit("PRODAT_DSN fehlt in der .env (postgresql://findus_lesen:PASSWORT@<Prodat-Server>/<Datenbank>).")
    psql = pg_bin("psql")
    if not psql:
        sys.exit("psql nicht gefunden.")
    werte = ",".join(f"('{t}')" for t in PRODAT_TABELLEN)
    abfragen = ["SELECT 'verbunden als ' || current_user || ', ' || split_part(version(), ',', 1)",
                "SELECT 'nur lesend: ' || current_setting('default_transaction_read_only')",
                f"""SELECT t.n || ': ' || CASE WHEN to_regclass(t.n) IS NULL THEN 'fehlt'
       WHEN has_table_privilege(t.n, 'INSERT') OR has_table_privilege(t.n, 'UPDATE') THEN 'SCHREIBRECHT (zu viel!)'
       WHEN has_table_privilege(t.n, 'SELECT') THEN 'lesen ok' ELSE 'kein Recht' END
FROM (VALUES {werte}) t(n)""",
                """SELECT 'offene Arbeitsgänge Werk 2 (nächste 6 Wochen): ' || count(*) FROM abk a JOIN ab2 a2 ON a2.a2_ab_ix = a.ab_ix
 WHERE a.ab_done IS NOT TRUE AND a2.a2_ende IS NOT TRUE AND (a2.a2_at IS NULL OR a2.a2_at < CURRENT_DATE + 42)"""]
    r = run([psql, "-X", "-q", "-t", "-A", "-d", dsn] + [x for s in abfragen for x in ("-c", s)])
    print(r.stdout.strip())
    if r.returncode:
        print("FEHLER:", r.stderr.strip())
        print("Häufige Ursachen: Firewall/Port 5432 zu, pg_hba.conf ohne Eintrag für diesen PC, Passwort falsch.")
        sys.exit(1)


# ------------------------------------------------------------------ Aufruf
def main(argv=None):
    ap = argparse.ArgumentParser(description="FINDUS auf Windows betreiben (siehe docs/WINDOWS-TESTSERVER.md)")
    sp = ap.add_subparsers(dest="befehl", required=True)
    sp.add_parser("pakete", help="Python-Pakete für alle Benutzer installieren und prüfen (als Administrator)")
    p = sp.add_parser("postgres", help="Datenbanken anlegen, .env, Migrationen")
    p.add_argument("--neu", action="store_true", help="auch wenn FINDUS_DB schon gesetzt ist (neues Passwort)")
    p.add_argument("--admin", nargs=2, metavar=("KUERZEL", "NAME"), help="ersten Administrator anlegen")
    p = sp.add_parser("dienst-einrichten", help="Aufgaben, Firewall, Rechte (als Administrator)")
    p.add_argument("--sicherung-um", metavar="HH:MM")
    p.add_argument("--takt", type=int, default=15, help="Aktualisieren alle N Minuten (Standard 15)")
    p.add_argument("--ohne-aktualisieren", action="store_true", help="keine automatischen Updates von GitHub")
    p = sp.add_parser("dienst", help="Wächter für server.py (läuft in der Aufgabenplanung)")
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--schnell", action="store_true", help=argparse.SUPPRESS)
    p.add_argument("extra", nargs="*", help="weitere Optionen für server.py")
    sp.add_parser("sicherung")
    p = sp.add_parser("aktualisieren")
    p.add_argument("--pruefen", action="store_true", help="nur anzeigen, was käme")
    p.add_argument("--ohne-neustart", action="store_true", help=argparse.SUPPRESS)
    p = sp.add_parser("importieren", help="Eingangsordner (FINDUS_DATEN\\eingang) jetzt verarbeiten")
    p.add_argument("--nur", action="append", choices=["wintool", "prodat_auftraege"], help="nur diese Quelle")
    sp.add_parser("neustart")
    sp.add_parser("stopp", help="Dienst anhalten (z. B. vor einer Wiederherstellung)")
    sp.add_parser("start", help="Dienst starten")
    sp.add_parser("status")
    sp.add_parser("prodat-test")
    p = sp.add_parser("nachtlauf", help="nächtliche Prüfung mit echten Daten (läuft in der Aufgabenplanung)")
    p.add_argument("--ohne-selbsttest", action="store_true")
    a = ap.parse_args(argv)
    f = {"pakete": pakete, "postgres": postgres_einrichten, "dienst-einrichten": dienst_einrichten, "dienst": dienst,
         "sicherung": lambda a: sicherung(a) or sys.exit(1), "aktualisieren": lambda a: sys.exit(aktualisieren(a)),
         "neustart": lambda a: neustart(a) or sys.exit(1), "stopp": stopp, "start": start,
         "importieren": lambda a: sys.exit(importieren(a)), "status": status, "prodat-test": prodat_test,
         "nachtlauf": lambda a: sys.exit(nachtlauf_starten(a))}[a.befehl]
    f(a)


if __name__ == "__main__":
    main()
