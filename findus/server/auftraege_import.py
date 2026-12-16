"""Prodat-Aufträge (CSV aus prodat_auftraege.sql) -> FINDUS-Importdatei.

    python auftraege_import.py auftraege.csv auftraege.json
    python server.py --import auftraege.json --ergaenzen

Mit --ergaenzen bleiben in FINDUS gesetzte Felder (Phase, Werkzeugliste, Buchungen) erhalten;
nur die Prodat-Felder werden aktualisiert. Nimmt Komma, Semikolon oder Tab, UTF-8 oder Windows-1252.
"""
import csv
import io
import json
import re
import sys
from datetime import datetime

FELDER = {  # Spaltenname in der CSV -> mögliche Schreibweisen
    "abk": ("abk", "ab_ix"), "ag": ("ag", "a2_n"), "artikelnr": ("artikelnr", "ab_ap_nr"),
    "menge": ("menge", "ab_st_uf1"), "kst": ("kst", "ks"), "kst_bez": ("kst_bez", "ks_bks"),
    "bereich": ("bereich", "ks_bz"), "plan_start": ("plan_start", "a2_at"),
    "plan_ende": ("plan_ende", "a2_et"), "nc": ("nc", "a2_ncnr"), "nc_fertig": ("nc_fertig", "a2w_ncdone"),
    "prio": ("prio", "a2_prio"),
    "zeichnungsindex": ("zeichnungsindex", "zi", "index"),   # optional, sobald der Prodat-Export ihn liefert
    "kin_gruppe": ("kin_gruppe", "ks_kinematic_group"),
    "nc_von": ("nc_von", "a2w_ncby"),                        # wer programmiert hat (Ansprechpartner, 16.12.2026)     # kinematische Gruppe der Maschine (= Programmgruppe AB …)
}


def lesen(pfad):
    roh = open(pfad, "rb").read()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text = roh.decode(enc)
            break
        except UnicodeDecodeError:
            pass
    dialekt = csv.Sniffer().sniff(text[:4000], delimiters=",;\t")
    zeilen = list(csv.DictReader(io.StringIO(text), dialect=dialekt))
    if not zeilen:
        sys.exit("Die CSV-Datei ist leer.")
    spalten = {k.strip().strip('"').lower(): k for k in zeilen[0].keys()}
    zuord = {}
    for ziel, namen in FELDER.items():
        for n in namen:
            if n in spalten:
                zuord[ziel] = spalten[n]
                break
    fehlt = [f for f in ("abk", "ag", "kst") if f not in zuord]
    if fehlt:
        sys.exit(f"Spalten fehlen: {', '.join(fehlt)}. Gefunden: {', '.join(spalten)}")
    return [{z: (r.get(s) or "").strip() for z, s in zuord.items()} for r in zeilen]


def zahl(t):
    t = t.replace(" ", "")
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        t = t.replace(".", "")
    elif "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".")
    else:
        t = t.replace(",", ".")
    try:
        f = float(t)
        return int(f) if f.is_integer() else f
    except ValueError:
        return None


def ganz(t):
    f = zahl(t)
    return str(int(f)) if isinstance(f, (int, float)) else t


def zeit(t):
    if not t:
        return None
    if re.fullmatch(r"\d{10,13}", t):  # Grafana-Export ohne Formatierung: Unix-Zeit (s oder ms)
        return datetime.fromtimestamp(int(t) / (1000 if len(t) == 13 else 1)).isoformat(timespec="minutes")
    t = re.sub(r"(\d{2}:\d{2}:\d{2})\.\d+", r"\1", t.replace("T", " ")).split("+")[0].strip().rstrip("Z")
    for f in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d", "%d.%m.%Y %H:%M:%S", "%d.%m.%Y %H:%M", "%d.%m.%Y"):
        try:
            return datetime.strptime(t, f).isoformat(timespec="minutes")
        except ValueError:
            pass
    return None


def wahr(t):
    return t.strip().lower() in ("true", "t", "1", "ja", "wahr", "yes", "x")


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    auftraege = {}
    for r in lesen(sys.argv[1]):
        abk, ag = ganz(r["abk"]), ganz(r["ag"])
        if not abk or not ag:
            continue
        doc = f"{abk}-{ag}"
        d = {"doc": doc, "abk": abk, "ag": ag, "m": ganz(r["kst"]), "quelle": "prodat",
             "art": ("Art. " + r["artikelnr"]) if r.get("artikelnr") else "",
             "artikel": (r.get("artikelnr") or "").strip(),   # Artikelnummer allein: Bezug der Rüstfotos
             "mname": r.get("kst_bez") or "", "bereich": r.get("bereich") or "",
             "nc": r.get("nc") or "", "ncdone": wahr(r.get("nc_fertig", ""))}
        if r.get("menge"):
            d["menge"] = zahl(r["menge"])
        if zeit(r.get("plan_start", "")):
            d["start"] = zeit(r["plan_start"])
        if zeit(r.get("plan_ende", "")):
            d["ende"] = zeit(r["plan_ende"])
        if r.get("prio"):
            d["prio"] = zahl(r["prio"])
        if (r.get("nc_von") or "").strip():
            d["nc_von"] = r["nc_von"].strip()[:40]
        if (r.get("kin_gruppe") or "").strip():
            d["kin_gruppe"] = r["kin_gruppe"].strip().upper()
        if r.get("zeichnungsindex"):
            d["zeichnungsindex"] = r["zeichnungsindex"].upper()
        auftraege[doc] = d
    json.dump({"auftraege": auftraege}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    mit_nc = sum(1 for d in auftraege.values() if d["nc"])
    print(f"{len(auftraege)} Arbeitsgänge, davon {mit_nc} mit NC-Programmnummer -> {sys.argv[2]}")


if __name__ == "__main__":
    main()
