# -*- coding: utf-8 -*-
"""
FINDUS – Importe über einen Eingangsordner, solange es keine Live-Verbindung zu WinTool und Prodat gibt.

    <Daten>\\eingang\\wintool\\     Tools.csv, ToolParts.csv, … (Export aus WinTool, Excel/Power Query)
    <Daten>\\eingang\\auftraege\\   *.csv aus Grafana (prodat_auftraege.sql)
    <Daten>\\eingang\\rueckmeldungen\\  *.csv aus prodat_rueckmeldungen.sql (Stückzahlen für die Einsätze)
    <Daten>\\eingang\\preise\\   *.csv aus prodat_preise.sql (Preise der Werkzeugartikel)
    <Daten>\\eingang\\ruestblaetter\\  ruestblaetter.json aus werkzeuge/ruestblatt_excel_lesen.py (Excel-Rüstblätter EMCO)
    <Daten>\\archiv\\JJJJ-MM-TT_HHMM\\<quelle>\\   verarbeitete Dateien + erzeugte JSON
    <Daten>\\fehler\\JJJJ-MM-TT_HHMM\\<quelle>\\   Dateien eines gescheiterten Laufs (zum Nachsehen)

<Daten> = FINDUS_DATEN aus der .env, sonst C:\\FINDUS-Daten (Windows) bzw. daten/ neben server.py.

Ein Lauf (python windows_betrieb.py importieren, unter Windows alle 15 min über die Aufgabenplanung):
  1. Je Quelle prüfen, ob eine vollständige, ruhende Lieferung da ist (Dateien seit 60 s unverändert,
     bei WinTool alle nötigen CSV-Dateien). Sonst nichts tun – das kostet praktisch nichts.
  2. Umwandeln mit dem bekannten Skript (wintool_import.py / auftraege_import.py).
  3. Abgleich mit Herkunft, Feldhoheit, Schutz gegen halbe Exporte (datenqualitaet.abgleichen).
  4. Dateien ins Archiv (bzw. bei Fehler nach fehler\\), danach Regelprüfung der Datenqualität.
Später ersetzt eine Live-Abfrage nur Schritt 1+2; Abgleich, Protokoll und Prüfung bleiben.
Nur Standardbibliothek.
"""
import datetime as dt
import glob
import json
import os
import shutil
import subprocess
import sys
import time

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import datenqualitaet as dq  # noqa: E402
import ruestplan  # noqa: E402

RUHE_S = 60          # Standard; FINDUS_IMPORT_RUHE in der .env (Sekunden, mind. 10)


def _ruhe():
    try:
        return max(10, int(os.environ.get("FINDUS_IMPORT_RUHE") or RUHE_S))
    except ValueError:
        return RUHE_S
WINTOOL_DATEIEN = ["Tools", "ToolParts", "Parts", "Machines", "Classes", "Masks", "CAMs", "CAMtools",
                   "NCMachines", "ToolLists", "ToolList"]


def daten_ordner():
    return os.environ.get("FINDUS_DATEN") or (r"C:\FINDUS-Daten" if os.name == "nt" else os.path.join(HIER, "daten"))


def _ruhig(pfade, jetzt=None):
    jetzt = jetzt or time.time()
    return bool(pfade) and all(jetzt - os.path.getmtime(p) >= _ruhe() for p in pfade)


def lieferung_wintool(ordner):
    """Vollständige WinTool-Lieferung? → Liste der Dateien, sonst (None, Grund)."""
    vorh = {os.path.splitext(n)[0].lower(): os.path.join(ordner, n) for n in os.listdir(ordner) if n.lower().endswith(".csv")}
    fehlt = [n for n in WINTOOL_DATEIEN if n.lower() not in vorh]
    if not vorh:
        return None, None
    if fehlt:
        return None, f"unvollständig, es fehlen {', '.join(n + '.csv' for n in fehlt)}"
    dateien = list(vorh.values())
    return (dateien, None) if _ruhig(dateien) else (None, "wird noch geschrieben")


def lieferung_auftraege(ordner):
    dateien = sorted(glob.glob(os.path.join(ordner, "*.csv")), key=os.path.getmtime)
    if not dateien:
        return None, None
    return (dateien, None) if _ruhig(dateien) else (None, "wird noch geschrieben")


QUELLEN = {
    # Quelle: (Unterordner, Lieferung prüfen, Umwandeln: (dateien, ziel_json) → Befehl)
    "wintool": ("wintool", lieferung_wintool,
                lambda d, z: [sys.executable, os.path.join(HIER, "wintool_import.py"), os.path.dirname(d[0]), z]),
    "prodat_auftraege": ("auftraege", lieferung_auftraege,
                         lambda d, z: [sys.executable, os.path.join(HIER, "auftraege_import.py"), d[-1], z]),
    # Controlling: Stückzahlen je Einsatz und Preise der Werkzeugartikel (prodat_rueckmeldungen.sql / prodat_preise.sql)
    "prodat_rueckmeldungen": ("rueckmeldungen", lieferung_auftraege,
                              lambda d, z: [sys.executable, os.path.join(HIER, "kennzahlen_import.py"), "rueckmeldungen", d[-1], z]),
    "prodat_preise": ("preise", lieferung_auftraege,
                      lambda d, z: [sys.executable, os.path.join(HIER, "kennzahlen_import.py"), "preise", d[-1], z]),
}


def lieferung_json(ordner):
    dateien = sorted(glob.glob(os.path.join(ordner, "*.json")), key=os.path.getmtime)
    if not dateien:
        return None, None
    return (dateien, None) if _ruhig(dateien) else (None, "wird noch geschrieben")


def _ruestblaetter(db, dateien, log):
    """Rüstpläne haben einen eigenen internen Index je Fassung → eigene Übernahme statt Feldabgleich."""
    gesamt = {"status": "ok", "zaehler": {}, "meldung": ""}
    for p in dateien:
        erg = ruestplan.excel_uebernehmen(db, json.load(open(p, encoding="utf-8")), os.path.basename(p), log)
        for k, v in erg["zaehler"].items():
            gesamt["zaehler"][k] = gesamt["zaehler"].get(k, 0) + v
        gesamt["meldung"] = erg["meldung"]
    return gesamt


# Quellen mit eigener Übernahme (ohne Umwandeln/Feldabgleich): Unterordner, Lieferung prüfen, übernehmen(db, dateien, log)
EIGENE = {
    "ruestblaetter": ("ruestblaetter", lieferung_json, _ruestblaetter),
}


def _verschieben(dateien, ziel):
    os.makedirs(ziel, exist_ok=True)
    for p in dateien:
        if os.path.exists(p):
            shutil.move(p, os.path.join(ziel, os.path.basename(p)))


def eingang_verarbeiten(db, log=print, nur=None):
    """Alle Quellen einmal ansehen und vorhandene Lieferungen importieren. Gibt {quelle: ergebnis} zurück."""
    basis = daten_ordner()
    stempel = dt.datetime.now().strftime("%Y-%m-%d_%H%M%S")
    ergebnisse = {}
    # Ist der Datenordner selbst nicht erreichbar, soll der Aufrufer das melden (OSError) – nur einzelne Unterordner werden übersprungen
    os.makedirs(os.path.join(basis, "eingang"), exist_ok=True)
    for quelle, (unter, pruefen, uebernehmen) in EIGENE.items():
        if nur and quelle not in nur:
            continue
        ordner = os.path.join(basis, "eingang", unter)
        try:
            os.makedirs(ordner, exist_ok=True)
            dateien, grund = pruefen(ordner)
        except OSError as e:
            # Ein fehlender/gesperrter Unterordner (z. B. auf einer Freigabe ohne Anlegen-Recht) darf die anderen Quellen nicht aufhalten
            log(f"{quelle}: Ordner {ordner} nicht nutzbar ({e}) – übersprungen. Ordner von Hand anlegen oder Rechte prüfen.")
            ergebnisse[quelle] = {"status": "fehler", "meldung": f"Ordner nicht nutzbar: {e}"}
            continue
        if not dateien:
            if grund:
                log(f"{quelle}: {grund} – später")
            continue
        try:
            erg = uebernehmen(db, dateien, log)
        except Exception as e:  # noqa: BLE001  (defekte Datei: zur Ansicht nach fehler\)
            _verschieben(dateien, os.path.join(basis, "fehler", stempel, unter))
            log(f"{quelle}: FEHLER ({e}) – Dateien nach fehler\\{stempel}\\{unter}")
            ergebnisse[quelle] = {"status": "fehler", "meldung": str(e)}
            continue
        _verschieben(dateien, os.path.join(basis, "archiv", stempel, unter))
        log(f"{quelle}: ok – {erg['meldung']}")
        ergebnisse[quelle] = erg
    for quelle, (unter, pruefen, umwandeln) in QUELLEN.items():
        if nur and quelle not in nur:
            continue
        ordner = os.path.join(basis, "eingang", unter)
        try:
            os.makedirs(ordner, exist_ok=True)
            dateien, grund = pruefen(ordner)
        except OSError as e:
            log(f"{quelle}: Ordner {ordner} nicht nutzbar ({e}) – übersprungen. Ordner von Hand anlegen oder Rechte prüfen.")
            ergebnisse[quelle] = {"status": "fehler", "meldung": f"Ordner nicht nutzbar: {e}"}
            continue
        if not dateien:
            if grund:
                log(f"{quelle}: {grund} – später")
            continue
        archiv = os.path.join(basis, "archiv", stempel, unter)
        os.makedirs(archiv, exist_ok=True)
        ziel = os.path.join(archiv, f"{quelle}.json")
        r = subprocess.run(umwandeln(dateien, ziel), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=HIER,
                           env=dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1"))
        if r.returncode or not os.path.exists(ziel):
            fehler = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["?"]
            _verschieben(dateien, os.path.join(basis, "fehler", stempel, unter))
            log(f"{quelle}: FEHLER beim Umwandeln ({fehler[0]}) – Dateien nach fehler\\{stempel}\\{unter}")
            ergebnisse[quelle] = {"status": "fehler", "meldung": fehler[0]}
            continue
        try:
            erg = dq.abgleichen(db, json.load(open(ziel, encoding="utf-8")), quelle, datei=os.path.basename(dateien[-1]))
        except Exception as e:
            _verschieben(dateien, os.path.join(basis, "fehler", stempel, unter))
            log(f"{quelle}: FEHLER beim Abgleich ({e}) – Dateien nach fehler\\{stempel}\\{unter}")
            ergebnisse[quelle] = {"status": "fehler", "meldung": str(e)}
            continue
        if erg["status"] == "abgebrochen":
            _verschieben(dateien, os.path.join(basis, "fehler", stempel, unter))
            log(f"{quelle}: ABGEBROCHEN – {erg['meldung']} Dateien nach fehler\\{stempel}\\{unter}. "
                f"Ist es Absicht: Dateien zurück in eingang\\{unter} und  python server.py --import … --quelle {quelle} --entfallen-ok")
        else:
            _verschieben(dateien, archiv)
            z = erg["zaehler"]
            log(f"{quelle}: Lauf {erg['lauf']} ok – neu {z['neu']}, geändert {z['geaendert']}, entfallen {z['entfallen']}, "
                f"wieder da {z['wieder_da']}, abgelehnt {z['abgelehnt']}, unverändert {z['unveraendert']}")
        ergebnisse[quelle] = erg
    if any(isinstance(e, dict) and e.get("status") == "ok" for e in ergebnisse.values()):
        offen = dq.pruefen(db)
        log("Datenqualität: " + (", ".join(f"{r} {n}" for r, n in offen.items()) or "keine Befunde"))
    return ergebnisse
