#!/usr/bin/env python3
"""EMCO-Rüstblätter aus Excel lesen → strukturierte Daten (JSON + CSV) für den Import in FINDUS.

Grundlage: Auswertung von 141 anonymisierten Blättern (docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md).
Erkannt werden die zwei Vorlagen der EMCO-Maschinen und die alte Vorlage:
  * Hyperturn (7193, 7194, 7232 …): Blätter „Hauptspindel“, „Gegenspindel“ (Revolver CHAN2, Plätze 1–12 / 13–24),
    „Magazin 1 + Portal“, „Magazin 2“, „Magazin 3“ (Frässpindel CHAN1), „Sonstiges“, „Zoller“, „aktuelle Änderung(en)“
  * Duoturn/Twin (7158, 7159 …): „CH1 – Hauptspindel“, „CH1 – Gegenspindel“, „CH2 – Hauptspindel“, „CH2 – Gegenspindel“
  * alt (bis ca. 2021): ein Blatt mit „WKZ PL.“-Tabelle und Spalte „Futter, Zange“

Datenschutz: Der Kunde wird nie übernommen (wie excel_sammeln.py). Teilename, Autor-Kürzel und Kürzel in den
Änderungen bleiben (interne Daten, Entscheidung Anwender 18.12.2026); mit --streng fallen auch sie weg.

Für FINDUS: --ziel auf den Eingangsordner <FINDUS_DATEN>\\eingang\\ruestblaetter zeigen lassen. Der Server
übernimmt ruestblaetter.json beim nächsten Importlauf (Sammlung ruestplaene, findus/server/ruestplan.py).

Aufruf (Windows, Eingabeaufforderung):
  py ruestblatt_excel_lesen.py --quelle "C:\\…\\Excel-EMCO-Findus" --ziel "C:\\…\\Ausgabe\\ruestblaetter"
Ergebnis im Zielordner:
  ruestblaetter.json   je Datei: Kopf, Werkzeugzeilen je Blatt, Portal, Prüfmittel, Änderungen
  werkzeuge.csv        eine Zeile je Werkzeug (zum Prüfen in Excel)
  bericht.txt          Zahlen, nicht erkannte Blätter, Zeilen ohne Ausspannlänge usw.

Benötigt: openpyxl, für .xls zusätzlich xlrd.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import excel_sammeln  # noqa: E402  (Lesen von .xls/.xlsx und Schutz der Felder)

# Spaltenköpfe der Werkzeugtabelle (Anfang des Textes) → Feld
SPALTEN = [("platz", r"WKZ\s*PL"), ("benennung", r"Benennung"), ("halter", r"Bezeichnung"),
           ("schneide", r"Werkzeuge"), ("operation", r"Operation"), ("futter", r"Futter"),
           ("sonstiges", r"Sonstiges"), ("bemerkung", r"Bemerkung"), ("standzeit", r"Standzeit")]
# Kopffelder (Beschriftung → Feld). Der Kunde fehlt absichtlich.
KOPF = [("teil", r"Teil(ename|bezeichnung)?\s*:"), ("autor", r"Autor|Erstellt von"), ("artikel", r"Artikelnummer"), ("zeichnung", r"Zeichnung"), ("programm", r"PGM|Programmnr"),
        ("maschine", r"Maschine"), ("rohteil", r"Rohteil"), ("werkstoff", r"Werkstoff"),
        ("spanndruck", r"Spanndruck"), ("spannbacken", r"Spannbacken"), ("backenposition", r"Backenposition"),
        ("distanzstuecke", r"Distanzst"), ("reduzierbuchsen", r"Reduzierbuchsen"), ("vorrichtung", r"Vorricht")]
GLOBAL_KOPF = {"teil", "autor", "artikel", "zeichnung", "programm", "maschine", "rohteil", "werkstoff"}

AL_RE = re.compile(r"(?:\bAL\b|Ausspann\w*|Auskragung)\s*[=:]?\s*(\d+(?:[.,]\d+)?)\s*(?:mm)?", re.I)
AGW_RE = re.compile(r"\bAGW\b", re.I)
DREHZAHL_RE = re.compile(r"(\d{3,5})\s*(?:1/min|U/min|rpm)", re.I)
STANDZEIT_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(stk|stück|teile|min|m\b)?", re.I)
MASCHINE_RE = re.compile(r"#?\s*(7\d{3})")
LAUFZEIT_RE = re.compile(r"(\d{1,2}:\d{2}(?::\d{2})?\s*(?:min)?|\d+\s*min(?:\s*\d+\s*s(?:ec)?)?)", re.I)


def txt(v):
    if v is None:
        return ""
    if isinstance(v, (dt.datetime, dt.date)):
        return v.strftime("%d.%m.%Y")
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return re.sub(r"\s+", " ", str(v)).strip()


def zahl(s):
    try:
        return float(str(s).replace(",", "."))
    except ValueError:
        return None


def rechts(z, r, c, bis=8):
    """Erster Wert rechts neben (r, c), bis zur nächsten Beschriftung."""
    for cc in range(c + 1, c + bis):
        w = z.get((r, cc))
        if w is None:
            continue
        t = txt(w)
        return "" if t.endswith(":") else t
    return ""


def blatt_art(titel, kopftitel):
    t = (titel + " " + kopftitel).lower()
    kanal = "CH1" if "ch1" in t else "CH2" if "ch2" in t or "chan2" in t else "CH1" if "chan1" in t else ""
    if "magazin" in t:
        return {"art": "magazin", "kanal": kanal or "CH1", "seite": "", "portal": "portal" in t}
    if "gegenspindel" in t:
        return {"art": "revolver", "kanal": kanal or "CH2", "seite": "GSP", "portal": False}
    if "hauptspindel" in t:
        return {"art": "revolver", "kanal": kanal or "CH2", "seite": "HSP", "portal": False}
    return {"art": "unbekannt", "kanal": kanal, "seite": "", "portal": False}


def werkzeugzeile(roh):
    z = {k: v for k, v in roh.items() if v}
    text = " ".join(roh.get(k, "") for k in ("sonstiges", "bemerkung", "futter"))
    m = AL_RE.search(text)
    if m:
        z["ausspannlaenge"] = zahl(m.group(1))
    if AGW_RE.search(roh.get("halter", "")):
        z["angetrieben"] = True
        d = DREHZAHL_RE.search(roh.get("halter", ""))
        if d:
            z["drehzahl_max"] = int(d.group(1))
        h = roh.get("halter", "").lower()
        z["richtung"] = "axial" if "axial" in h else "radial" if "radial" in h else ""
    s = roh.get("standzeit", "")
    if s:
        m = STANDZEIT_RE.search(s)
        if m:
            z["standzeit_wert"] = zahl(m.group(1))
            e = (m.group(2) or "").lower()
            z["standzeit_einheit"] = "min" if e == "min" else "m" if e == "m" else "Stk"
    return z


def lies_blatt(titel, z):
    # Kopfzeile der Werkzeugtabelle: „WKZ PL.“ in Spalte A, oder (wenn A leer ist) „Operation“ + „Bezeichnung“/„Werkzeuge“
    kopfzeile = next((r for (r, c), v in sorted(z.items()) if c == 1 and re.match(r"WKZ\s*PL", txt(v), re.I)), None)
    if not kopfzeile:
        zeilen_mit = {}
        for (r, c), v in z.items():
            t = txt(v)
            if re.match(r"Operation", t, re.I):
                zeilen_mit.setdefault(r, set()).add("op")
            elif re.match(r"Bezeichnung|Werkzeuge", t, re.I):
                zeilen_mit.setdefault(r, set()).add("wz")
        kopfzeile = min((r for r, m in zeilen_mit.items() if m == {"op", "wz"}), default=None)
    if not kopfzeile:
        return None
    spalten = {"platz": 1}
    for (r, c), v in z.items():
        if r == kopfzeile:
            for k, p in SPALTEN:
                if k not in spalten and re.match(p, txt(v), re.I):
                    spalten[k] = c
    kopf = {}
    for (r, c), v in sorted(z.items()):
        t = txt(v)
        if not t.endswith(":") and not (r < kopfzeile and c in (2, 4, 7, 13, 16)):
            continue
        for k, p in KOPF:
            if k not in kopf and re.match(p, t, re.I):
                w = rechts(z, r, c)
                if w and w != "-" and w != "–":
                    kopf[k] = w
    kopftitel = txt(z.get((1, 13), ""))
    art = blatt_art(titel, kopftitel)
    zeilen, portal, r = [], {}, kopfzeile + 1
    letzte = max((rr for rr, _ in z), default=kopfzeile)
    while r <= letzte:
        p = txt(z.get((r, 1), ""))
        if any(txt(z.get((r, c), "")) == "Portal" for c in range(1, 30)):
            portal = lies_portal(z, r)
            break
        if re.fullmatch(r"\d{1,3}", p):
            roh = {k: txt(z.get((r, c), "")) for k, c in spalten.items()}
            if any(v for k, v in roh.items() if k != "platz"):
                zeilen.append(werkzeugzeile(roh))
        r += 1
    return {"blatt": titel, **art, "kopf": kopf, "werkzeuge": zeilen, "portal": portal}


def lies_portal(z, r0):
    """Block „Portal“ unter der Magazin-/CH1-Tabelle: Palette, Rohteil- und Fertigteil-Spannung."""
    out = {}
    for (r, c), v in sorted(z.items()):
        if r <= r0 or r > r0 + 10:
            continue
        t = txt(v)
        if t.endswith(":"):
            seite = "rohteil" if c < 12 else "fertigteil"
            w = rechts(z, r, c, 5)
            if w and w not in ("-", "–"):
                out.setdefault(seite, {})[t.rstrip(":").lower()] = w
        elif c == 1 and r == r0 + 2 and t:
            out["palette"] = t
    return out


def lies_sonstiges(z):
    """Blatt „Sonstiges“: Mess- und Prüfmittel (Spalte A ab „Mess- & Prüfmittel“), Zeiss-Messprogramm ja/nein."""
    out, pruef, an = {}, [], False
    for (r, c), v in sorted(z.items()):
        t = txt(v)
        if c == 1:
            if re.match(r"Mess", t, re.I):
                an = True
                continue
            if re.match(r"Info|Reklamation", t, re.I):
                an = False
            elif an and t:
                pruef.append(t)
        if re.search(r"Zeiss", t, re.I):
            w = rechts(z, r, c, 6)
            if w:
                out["zeiss_messprogramm"] = w.upper().startswith("J")
    if pruef:
        out["pruefmittel"] = pruef
    return out


def lies_aenderungen(z):
    """Blatt „aktuelle Änderung(en)“ und Änderungshistorie: Datum, Kostenstelle, Beschreibung, Korrektur, Ergebnis.
    Die Spalte „Name“ (Kürzel) wird als kuerzel übernommen, mit --streng ist sie schon leer."""
    kopf = None
    for (r, c), v in sorted(z.items()):
        if txt(v).lower() == "datum":
            kopf = r
            break
    if not kopf:
        return []
    spalten = {txt(v).lower(): c for (r, c), v in z.items() if r == kopf and txt(v)}
    felder = {k: spalten[k] for k in ("datum", "kostenstelle", "beschreibung", "korrektur", "ergebnis", "grund", "name")
              if k in spalten}
    out = []
    for r in range(kopf + 1, kopf + 200):
        e = {k: txt(z.get((r, c), "")) for k, c in felder.items()}
        e = {k: v for k, v in e.items() if v and not set(v) <= set("□ ")}
        if e.get("grund", "").startswith("Oberfläche Maß"):   # leere Ankreuzvorlage
            e.pop("grund")
        if "name" in e:
            e["kuerzel"] = e.pop("name")
        if set(e) - {"grund", "kuerzel"}:
            out.append(e)
    return out


def lies_datei(p: Path, streng=False):
    blaetter = excel_sammeln.lies_xls(p) if p.suffix.lower() == ".xls" else excel_sammeln.lies_xlsx(p)
    erg = {"datei": p.name, "geaendert_am": dt.datetime.fromtimestamp(p.stat().st_mtime).isoformat(timespec="seconds"),
           "blaetter": [], "kopf": {}, "sonstiges": {}, "aenderungen": [], "nicht_erkannt": []}
    for titel, zellen, _m, _b in blaetter:
        excel_sammeln.schutz_felder(zellen, streng)
        b = lies_blatt(titel, zellen)
        if b:
            for k, v in b["kopf"].items():
                if k in GLOBAL_KOPF:
                    erg["kopf"].setdefault(k, v)
            erg["blaetter"].append(b)
            erg["aenderungen"] += lies_aenderungen({k: v for k, v in zellen.items() if k[1] >= 18})
        elif re.match(r"Sonstiges", titel, re.I):
            erg["sonstiges"] = lies_sonstiges(zellen)
        elif titel.lower() in ("zoller", "falsch"):     # Zoller-Blatt ist in allen Dateien leer; „falsch“ = verworfene Kopie
            continue
        else:
            ae = lies_aenderungen(zellen)              # „aktuelle Änderung(en)“, „Änderungen“, oft auch „Tabelle1“
            erg["aenderungen"] += ae
            if not ae and len(zellen) > 8 and not any(txt(v) == "Name" for v in zellen.values()):
                erg["nicht_erkannt"].append(titel)
    k = erg["kopf"]
    m = MASCHINE_RE.search(k.get("maschine", ""))
    if m:
        k["kst"] = m.group(1)
    lz = LAUFZEIT_RE.search(k.get("maschine", ""))
    if lz:
        k["laufzeit"] = lz.group(1)
    if "zeichnung" in k:
        zi = re.match(r"\s*(\S+?)\s*(?:[/ ]\s*|\s+INDEX:\s*)([A-Z0-9]{1,3})\b", k["zeichnung"], re.I)
        if zi:
            k["zeichnung_nr"], k["zeichnung_index"] = zi.group(1), zi.group(2).upper()
    erg["vorlage"] = ("duoturn" if any(b["blatt"].upper().startswith("CH") for b in erg["blaetter"])
                      else "hyperturn" if any(b["art"] == "magazin" for b in erg["blaetter"])
                      else "alt" if erg["blaetter"] else "keine")
    return erg


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--quelle", required=True, type=Path)
    ap.add_argument("--ziel", required=True, type=Path, help="Ausgabeordner, für FINDUS <FINDUS_DATEN>\\eingang\\ruestblaetter")
    ap.add_argument("--streng", action="store_true", help="auch Teilename, Autor und Kürzel weglassen")
    a = ap.parse_args(argv)
    a.ziel.mkdir(parents=True, exist_ok=True)
    alle, zeilen, fehler = [], [], []
    for p in excel_sammeln.finde_dateien(a.quelle):
        try:
            e = lies_datei(p, a.streng)
        except Exception as ex:  # defekt, kennwortgeschützt
            fehler.append(f"{p.name}: {type(ex).__name__}")
            continue
        alle.append(e)
        for b in e["blaetter"]:
            for w in b["werkzeuge"]:
                zeilen.append({"datei": e["datei"], "vorlage": e["vorlage"], "kst": e["kopf"].get("kst", ""),
                               "artikel": e["kopf"].get("artikel", ""), "blatt": b["blatt"], "art": b["art"],
                               "kanal": b["kanal"], "seite": b["seite"], **w})
    (a.ziel / "ruestblaetter.json").write_text(json.dumps(alle, ensure_ascii=False, indent=1), encoding="utf-8")
    felder = ["datei", "vorlage", "kst", "artikel", "blatt", "art", "kanal", "seite", "platz", "benennung", "halter",
              "schneide", "operation", "ausspannlaenge", "angetrieben", "drehzahl_max", "richtung", "standzeit",
              "standzeit_wert", "standzeit_einheit", "sonstiges", "bemerkung", "futter"]
    with open(a.ziel / "werkzeuge.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=felder, delimiter=";", extrasaction="ignore")
        w.writeheader()
        w.writerows(zeilen)
    v = Counter(e["vorlage"] for e in alle)
    mit_al = sum(1 for z in zeilen if z.get("ausspannlaenge"))
    bericht = [f"{len(alle)} Dateien, {len(zeilen)} Werkzeugzeilen",
               "Vorlagen: " + ", ".join(f"{k} {n}" for k, n in v.most_common()),
               f"Maschinen (KST): " + ", ".join(f"{k} {n}" for k, n in Counter(e['kopf'].get('kst', '?') for e in alle).most_common()),
               f"Ausspannlänge erkannt: {mit_al} von {len(zeilen)}",
               f"Standzeit eingetragen: {sum(1 for z in zeilen if z.get('standzeit'))}",
               f"Angetriebene Werkzeuge (AGW): {sum(1 for z in zeilen if z.get('angetrieben'))}",
               f"Änderungseinträge: {sum(len(e['aenderungen']) for e in alle)}",
               "Ohne Werkzeugtabelle: " + (", ".join(e["datei"] for e in alle if not e["blaetter"]) or "–"),
               "Nicht erkannte Blätter: " + (", ".join(f"{e['datei']}:{t}" for e in alle for t in e["nicht_erkannt"]) or "–"),
               "Fehler: " + (", ".join(fehler) or "–")]
    (a.ziel / "bericht.txt").write_text("\n".join(bericht) + "\n", encoding="utf-8")
    print("\n".join(bericht))
    return 0


if __name__ == "__main__":
    sys.exit(main())
