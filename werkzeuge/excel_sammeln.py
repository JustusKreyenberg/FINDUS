#!/usr/bin/env python3
"""Excel-Dateien aus einer verschachtelten Ordnerstruktur herausziehen (anonymisiert).

Zweck: Initialdaten Drehen (Excel-Rüstblätter). Claude soll die Blätter auswerten können,
ohne Kundendaten zu sehen. Das Skript läuft im Haus und tut Folgendes:

  * Es sucht rekursiv alle .xls, .xlsx und .xlsm im Quellordner. Die Quelle wird NUR GELESEN.
  * Jede Datei wird als neue .xlsx in den Zielordner geschrieben, nur mit Zellwerten:
      - neutraler Name RB_00001.xlsx usw. (Original-Datei- und Ordnernamen fallen weg)
      - ohne Bilder, Makros, Kommentare, Verknüpfungen, Dokumenteigenschaften (Autor, Firma)
      - Begriffe aus der Schwärzliste (z. B. Kundennamen) werden in Zellen und Blattnamen
        durch [GESCHWÄRZT] ersetzt (Groß-/Kleinschreibung egal)
      - verbundene Zellen bleiben verbunden (wichtig, um das Layout zu verstehen)
      - der Wert neben „Kunde:“ und die Spalte „Kunde“ unter Tabellenköpfen werden geleert ([ENTFERNT]),
        auch wenn der Kunde nicht in der Schwärzliste steht.
      - Teilename, Autor-Kürzel und Namensspalten bleiben (interne Daten, Entscheidung Anwender 18.12.2026).
        Mit --streng werden auch sie geleert (bei Autor/Datum bleibt das Datum), z. B. für Weitergabe nach außen.
  * Inhaltlich gleiche Blätter werden nur einmal geschrieben (Duplikate stehen im Index).
  * index.csv im Zielordner: neutrale Kennzahlen je Datei – darf an Claude gegeben werden.
  * Die Zuordnung RB-Nummer → Originalpfad steht in einer EIGENEN Datei NEBEN dem
    Zielordner (…_zuordnung_NICHT_WEITERGEBEN.csv). Diese Datei nicht freigeben.

Aufruf (Windows, Eingabeaufforderung):
  py excel_sammeln.py --quelle "R:\\Ruestblaetter" --ziel "C:\\FINDUS\\Ausgabe\\excel" --schwaerzliste kunden.txt
  py excel_sammeln.py --quelle "R:\\Ruestblaetter" --nur-zaehlen

Benötigt: Python 3.8+, openpyxl (xlsx/xlsm), xlrd (nur für alte .xls):
  py -m pip install openpyxl xlrd

Schwärzliste: Textdatei (UTF-8), ein Begriff je Zeile, Zeilen mit # werden ignoriert.
Begriffe kürzer als 3 Zeichen werden ignoriert (sonst würde zu viel geschwärzt).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import os
import re
import sys
from pathlib import Path

ENDUNGEN = {".xls", ".xlsx", ".xlsm"}
SCHWARZ = "[GESCHWÄRZT]"
ENTFERNT = "[ENTFERNT]"
# Beschriftung → was mit dem Wert rechts daneben passiert ("leer" = ganz entfernen, "datum" = nur Datum behalten)
KUNDE_FELDER = [(re.compile(r"^\s*(kunde|kundenname)\s*:\s*$", re.I), "leer")]
STRENG_FELDER = [(re.compile(r"^\s*(teilename|teil|teilbezeichnung|bezeichnung des teils)\s*:\s*$", re.I), "leer"),
                 (re.compile(r"^\s*(autor|ersteller|erstellt von|bearbeiter|geprüft von|freigabe)\b.*:\s*$", re.I), "datum")]
# Spaltenköpfe (ohne Doppelpunkt): alle Werte darunter leeren
KUNDE_SPALTEN = {"kunde", "kunden", "kundenname"}
STRENG_SPALTEN = {"name", "namenskürzel", "kürzel", "mitarbeiter", "erstellt von", "teilename", "teilbezeichnung"}
DATUM = re.compile(r"\d{1,2}\.\d{1,2}\.\d{2,4}|\d{4}-\d{2}-\d{2}")


def schutz_felder(zellen, streng=False):
    """Leert den Kunden (Wert neben „Kunde:“, Spalte „Kunde“). Mit streng auch Teilename, Autor und Namensspalten.
    Ändert zellen an Ort und Stelle, gibt die Anzahl entfernter Werte zurück."""
    SCHUTZFELDER = KUNDE_FELDER + (STRENG_FELDER if streng else [])
    SCHUTZSPALTEN = KUNDE_SPALTEN | (STRENG_SPALTEN if streng else set())
    n = 0
    for (r, c), v in sorted(zellen.items()):
        if not isinstance(v, str):
            continue
        art = next((a for m, a in SCHUTZFELDER if m.match(v)), None)
        if art:
            for cc in range(c + 1, c + 8):          # erster Wert rechts daneben (bis zur nächsten Beschriftung)
                w = zellen.get((r, cc))
                if w is None:
                    continue
                if isinstance(w, str) and w.strip().endswith(":"):
                    break
                if art == "datum":
                    d = DATUM.findall(str(w))
                    zellen[(r, cc)] = " / ".join(d) if d else (w if isinstance(w, (dt.date, dt.datetime)) else ENTFERNT)
                else:
                    zellen[(r, cc)] = ENTFERNT
                n += 1
                break
        elif v.strip().lower() in SCHUTZSPALTEN:
            leer = 0
            for rr in range(r + 1, r + 200):        # Spalte darunter leeren, bis 3 leere Zeilen folgen
                if (rr, c) in zellen:
                    zellen[(rr, c)] = ENTFERNT
                    n += 1
                    leer = 0
                else:
                    leer += 1
                    if leer >= 3:
                        break
    return n


def schwaerz_muster(pfad: Path | None):
    if not pfad:
        return None
    begriffe = []
    for zeile in pfad.read_text(encoding="utf-8-sig").splitlines():
        z = zeile.strip()
        if z and not z.startswith("#") and len(z) >= 3:
            begriffe.append(z)
    if not begriffe:
        return None
    begriffe.sort(key=len, reverse=True)  # längere zuerst ("Muster GmbH" vor "Muster")
    return re.compile("|".join(re.escape(b) for b in begriffe), re.IGNORECASE)


def finde_dateien(quelle: Path):
    for wurzel, ordner, dateien in os.walk(quelle):
        ordner[:] = sorted(o for o in ordner if not o.startswith("."))
        for d in sorted(dateien):
            p = Path(wurzel) / d
            if d.startswith("~$") or d.startswith("."):
                continue  # Sperrdateien von Excel
            if p.suffix.lower() in ENDUNGEN:
                yield p


def lies_xlsx(p: Path):
    """→ Liste von (Blattname, {(zeile, spalte): wert}, [verbundene Bereiche], hat_bilder)."""
    import openpyxl
    wb = openpyxl.load_workbook(p, data_only=True, read_only=False, keep_vba=False)
    blaetter = []
    for ws in wb.worksheets:
        zellen = {}
        for row in ws.iter_rows():
            for c in row:
                if c.value is not None and str(c.value).strip() != "":
                    zellen[(c.row, c.column)] = c.value
        merged = [str(r) for r in ws.merged_cells.ranges]
        bilder = len(getattr(ws, "_images", []))
        blaetter.append((ws.title, zellen, merged, bilder))
    wb.close()
    return blaetter


def lies_xls(p: Path):
    import xlrd
    try:
        wb = xlrd.open_workbook(str(p), formatting_info=True)
    except NotImplementedError:
        wb = xlrd.open_workbook(str(p))
    blaetter = []
    for sh in wb.sheets():
        zellen = {}
        for r in range(sh.nrows):
            for c in range(sh.ncols):
                cell = sh.cell(r, c)
                v = cell.value
                if cell.ctype == xlrd.XL_CELL_EMPTY or (isinstance(v, str) and not v.strip()):
                    continue
                if cell.ctype == xlrd.XL_CELL_DATE:
                    try:
                        v = xlrd.xldate.xldate_as_datetime(v, wb.datemode)
                    except Exception:
                        pass
                elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                    v = bool(v)
                elif cell.ctype == xlrd.XL_CELL_ERROR:
                    continue
                zellen[(r + 1, c + 1)] = v
        merged = []
        for (r0, r1, c0, c1) in getattr(sh, "merged_cells", []) or []:
            from openpyxl.utils import get_column_letter as L
            merged.append(f"{L(c0 + 1)}{r0 + 1}:{L(c1)}{r1}")
        blaetter.append((sh.name, zellen, merged, 0))
    return blaetter


def schwaerze(wert, muster):
    if muster is None or not isinstance(wert, str):
        return wert, 0
    neu, n = muster.subn(SCHWARZ, wert)
    return neu, n


def schreibe(blaetter, ziel: Path, muster, streng=False):
    import openpyxl
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    wb.properties.creator = ""
    wb.properties.lastModifiedBy = ""
    treffer = 0
    namen = set()
    h = hashlib.sha256()
    entfernt = 0
    for i, (titel, zellen, merged, _b) in enumerate(blaetter, 1):
        entfernt += schutz_felder(zellen, streng)
        t, n = schwaerze(titel, muster)
        treffer += n
        t = re.sub(r"[\[\]\*\?/\\:]", "_", t)[:28] or f"Blatt{i}"
        if t.lower() in namen:
            t = f"{t[:24]}_{i}"
        namen.add(t.lower())
        ws = wb.create_sheet(t)
        for (r, c), v in sorted(zellen.items()):
            v, n = schwaerze(v, muster)
            treffer += n
            ws.cell(row=r, column=c, value=v)
            h.update(f"{i}|{r}|{c}|{v!r}\n".encode("utf-8", "replace"))
        for rng in merged:
            try:
                ws.merge_cells(rng)
            except Exception:
                pass
    if not blaetter:
        wb.create_sheet("leer")
    return wb, treffer, h.hexdigest(), entfernt


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--quelle", required=True, type=Path, help="Ordner mit den Rüstblättern (wird nur gelesen)")
    ap.add_argument("--ziel", type=Path, help="Zielordner für die anonymisierten Kopien (wird angelegt, muss leer sein)")
    ap.add_argument("--schwaerzliste", type=Path, help="Textdatei mit zu schwärzenden Begriffen, einer je Zeile")
    ap.add_argument("--nur-zaehlen", action="store_true", help="nur zählen, nichts schreiben")
    ap.add_argument("--streng", action="store_true",
                    help="auch Teilename, Autor-Kürzel und Namensspalten leeren (Standard: nur Kunde)")
    ap.add_argument("--max", type=int, default=0, help="höchstens so viele Dateien (0 = alle), zum Ausprobieren")
    a = ap.parse_args(argv)

    if not a.quelle.is_dir():
        sys.exit(f"Quellordner nicht gefunden: {a.quelle}")

    if a.nur_zaehlen:
        anzahl, groesse, je_endung = 0, 0, {}
        for p in finde_dateien(a.quelle):
            anzahl += 1
            groesse += p.stat().st_size
            je_endung[p.suffix.lower()] = je_endung.get(p.suffix.lower(), 0) + 1
        print(f"{anzahl} Excel-Dateien, zusammen {groesse / 1e6:.1f} MB")
        for e, n in sorted(je_endung.items()):
            print(f"  {e}: {n}")
        return 0

    if not a.ziel:
        sys.exit("Bitte --ziel angeben (oder --nur-zaehlen).")
    ziel = a.ziel.resolve()
    quelle = a.quelle.resolve()
    if ziel == quelle or quelle in ziel.parents:
        sys.exit("Der Zielordner darf nicht im Quellordner liegen.")
    if ziel.exists() and any(ziel.iterdir()):
        sys.exit(f"Zielordner ist nicht leer: {ziel}")
    ziel.mkdir(parents=True, exist_ok=True)
    zuordnung_pfad = ziel.parent / f"{ziel.name}_zuordnung_NICHT_WEITERGEBEN.csv"

    try:
        import openpyxl  # noqa: F401
    except ImportError:
        sys.exit("openpyxl fehlt: py -m pip install openpyxl xlrd")

    muster = schwaerz_muster(a.schwaerzliste)
    if a.schwaerzliste and muster is None:
        print("Hinweis: Schwärzliste ist leer – es wird nichts geschwärzt.")
    if not a.schwaerzliste:
        print("Hinweis: keine Schwärzliste angegeben – Zellinhalte werden NICHT geschwärzt.")

    gesehen = {}  # Inhalts-Hash → RB-Nummer
    zeilen_index, zeilen_zuordnung = [], []
    nr = 0
    zaehler = {"geschrieben": 0, "duplikat": 0, "fehler": 0}
    for p in finde_dateien(quelle):
        if a.max and nr >= a.max:
            break
        nr += 1
        rb = f"RB_{nr:05d}"
        st = p.stat()
        rel = p.relative_to(quelle)
        info = {
            "rb_nr": rb,
            "endung": p.suffix.lower(),
            "geaendert": dt.datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m"),
            "groesse_kb": round(st.st_size / 1024),
            "ordnerebene": len(rel.parts) - 1,
            "blaetter": "", "zellen": "", "bilder_im_original": "",
            "geschwaerzt": "", "entfernt": "", "duplikat_von": "", "datei": "", "fehler": "",
        }
        try:
            blaetter = lies_xls(p) if p.suffix.lower() == ".xls" else lies_xlsx(p)
            wb, treffer, h, entfernt = schreibe(blaetter, ziel, muster, a.streng)
            info.update(blaetter=len(blaetter), zellen=sum(len(b[1]) for b in blaetter),
                        bilder_im_original=sum(b[3] for b in blaetter), geschwaerzt=treffer, entfernt=entfernt)
            if h in gesehen:
                info["duplikat_von"] = gesehen[h]
                zaehler["duplikat"] += 1
            else:
                gesehen[h] = rb
                wb.save(ziel / f"{rb}.xlsx")
                info["datei"] = f"{rb}.xlsx"
                zaehler["geschrieben"] += 1
        except Exception as e:  # z. B. kennwortgeschützt, defekt, xlrd fehlt
            msg = type(e).__name__
            if isinstance(e, ImportError):
                msg = "xlrd fehlt (py -m pip install xlrd)"
            info["fehler"] = msg
            zaehler["fehler"] += 1
        zeilen_index.append(info)
        zeilen_zuordnung.append({"rb_nr": rb, "originalpfad": str(p)})
        if nr % 100 == 0:
            print(f"  {nr} Dateien …")

    with open(ziel / "index.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=list(zeilen_index[0].keys()) if zeilen_index else ["rb_nr"], delimiter=";")
        w.writeheader()
        w.writerows(zeilen_index)
    with open(zuordnung_pfad, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=["rb_nr", "originalpfad"], delimiter=";")
        w.writeheader()
        w.writerows(zeilen_zuordnung)

    print(f"\n{nr} Dateien gelesen: {zaehler['geschrieben']} geschrieben, "
          f"{zaehler['duplikat']} Duplikate übersprungen, {zaehler['fehler']} Fehler.")
    print(f"Freigeben für Claude:   {ziel}")
    print(f"NICHT weitergeben:      {zuordnung_pfad}")
    print("Bitte vor der Freigabe zwei, drei Dateien stichprobenartig öffnen und auf Kundennamen prüfen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
