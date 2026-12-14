"""Prodat-Kennzahlen (CSV) -> FINDUS-Importdatei, für das Controlling der Werkzeug-Einsätze.

    python kennzahlen_import.py rueckmeldungen rueckmeldungen.csv rueckmeldungen.json   (aus prodat_rueckmeldungen.sql)
    python kennzahlen_import.py preise preise.csv preise.json                           (aus prodat_preise.sql)
    python server.py --import rueckmeldungen.json --quelle prodat_rueckmeldungen
    python server.py --import preise.json --quelle prodat_preise

Normalerweise nicht von Hand: CSV in <Daten>\\eingang\\rueckmeldungen\\ bzw. \\preise\\ legen, importe.py erledigt den Rest.
Nimmt Komma, Semikolon oder Tab, UTF-8 oder Windows-1252 (wie auftraege_import.py).
Personenfelder (ba_minr u. a.) werden nicht übernommen, auch wenn sie in der CSV stehen.
"""
import csv
import io
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from auftraege_import import ganz, wahr, zahl, zeit  # noqa: E402

FELDER = {
    "rueckmeldungen": {"id": ("id", "ba_id"), "abk": ("abk", "ba_ix"), "ag": ("ag", "ba_op"), "kst": ("kst", "ba_ks"),
                       "anf": ("anf", "ba_anf"), "ende": ("ende", "ba_end"), "stk": ("stk", "ba_stk"),
                       "auss": ("auss", "ba_auss"), "ruest": ("ruest", "ba_ruest"), "ag_fertig": ("ag_fertig", "ba_ende"),
                       "efftime_h": ("efftime_h", "ba_efftime")},
    "preise": {"art": ("art", "ld_aknr"), "preis": ("preis", "ld_ep"), "datum": ("datum", "ld_datum"),
               "lieferant": ("lieferant", "ld_kn"), "bestellung": ("bestellung", "ld_id")},
}
PFLICHT = {"rueckmeldungen": ("id", "abk", "ag", "kst", "ende"), "preise": ("art", "preis")}


def lesen(pfad, art):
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
    for ziel, namen in FELDER[art].items():
        s = next((spalten[n] for n in namen if n in spalten), None)
        if s:
            zuord[ziel] = s
    fehlt = [f for f in PFLICHT[art] if f not in zuord]
    if fehlt:
        sys.exit(f"Spalten fehlen: {', '.join(fehlt)}. Gefunden: {', '.join(spalten)}")
    return [{z: (r.get(s) or "").strip() for z, s in zuord.items()} for r in zeilen]


def rueckmeldungen(zeilen):
    aus = {}
    for r in zeilen:
        i = ganz(r["id"])
        if not i or not zeit(r.get("ende", "")):
            continue
        aus[i] = {"id": i, "abk": ganz(r["abk"]), "ag": ganz(r["ag"]), "kst": ganz(r["kst"]),
                  "anf": zeit(r.get("anf", "")), "ende": zeit(r["ende"]),
                  "stk": zahl(r.get("stk") or "0") or 0, "auss": zahl(r.get("auss") or "0") or 0,
                  "ruest": wahr(r.get("ruest", "")), "ag_fertig": wahr(r.get("ag_fertig", "")),
                  "efftime_h": zahl(r["efftime_h"]) if r.get("efftime_h") else None}
    return {"rueckmeldungen": aus}


def preise(zeilen):
    aus = {}
    for r in zeilen:
        art, p = r["art"], zahl(r.get("preis") or "")
        if not art or not isinstance(p, (int, float)) or p <= 0:
            continue
        d = {"art": art, "preis": p, "quelle": "prodat_bestellung"}
        if zeit(r.get("datum", "")):
            d["datum"] = zeit(r["datum"])[:10]
        if r.get("lieferant"):
            d["lieferant"] = r["lieferant"]
        if r.get("bestellung"):
            d["bestellung"] = ganz(r["bestellung"])
        aus[art] = d
    return {"preise": aus}


def main():
    if len(sys.argv) < 4 or sys.argv[1] not in FELDER:
        sys.exit(__doc__)
    art, ein, aus = sys.argv[1:4]
    daten = (rueckmeldungen if art == "rueckmeldungen" else preise)(lesen(ein, art))
    json.dump(daten, open(aus, "w", encoding="utf-8"), ensure_ascii=False)
    print(f"{len(daten[art])} {art} -> {aus}")


if __name__ == "__main__":
    main()
