#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LUNA – Stammdaten-Import aus alten Ausfuhr-XMLs (DEXPDF)
=======================================================
Liest eine oder mehrere ATLAS-Ausfuhranmeldungen (DEXPDF-XML) und zieht daraus
Artikel- und Kundenstammdaten für die LUNA-Datenbank. So lässt sich der Grundstock
der Stammdaten aus bereits abgegebenen Anmeldungen aufbauen, ohne Prodat-Anbindung.

Ausgabe (ins --out-dir):
  artikel.csv        – zum Sichten/Nachpflegen (z. B. Gewicht ergänzen)
  kunden.csv
  luna_upsert.sql    – INSERT ... ON CONFLICT DO UPDATE für luna.artikel / luna.kunde

Optional direkt in die DB:  --dsn "postgresql://user:pw@host/luna"  (benötigt psycopg2)

Aufruf:
  python3 xml_import.py proben/*.xml --out-dir ausgabe
Grenzen:
  - Kunden-Nr/Lieferanten-Nr stehen NICHT in der XML (nur auf der Proforma) →
    bleiben leer, Hinweis wird gesetzt.
  - Stückgewicht ist aus der XML nicht ableitbar (keine Stückzahl je GoodsItem) →
    gewicht_stk_kg bleibt leer und muss nachgepflegt werden.
  - Die descriptionOfGoods ist Freitext; die Zerlegung ist tolerant, aber der
    Original-Text wird in notiz mitgeführt, damit nichts verloren geht.
"""

import argparse
import csv
import glob
import os
import re
import xml.etree.ElementTree as ET

ART_RE = re.compile(r"^\s*([0-9][0-9]{5,}\-?[0-9A-Za-z]*)")          # führende Artikel-Nr
ZG_RE = re.compile(r"Zeichnungsnummer[:\s]*([0-9A-Za-z_./\-]+)", re.I)
WN_RE = re.compile(r"Warentarifnummer[:\s]*([0-9]{8})", re.I)
MAT_RE = re.compile(r"\baus\s+([A-ZÄÖÜ][a-zäöüß]+)", re.U)


def text(el, pfad):
    x = el.find(pfad)
    return x.text.strip() if x is not None and x.text else None


def parse_beschreibung(desc):
    """Zerlegt die descriptionOfGoods tolerant in ihre Bestandteile."""
    d = {"artikel": None, "bezeichnung": None, "zeichnung": None,
         "warennummer": None, "material": None, "zusatz": None,
         "dual_use": False, "roh": desc}
    if not desc:
        return d
    m = ART_RE.match(desc)
    if m:
        d["artikel"] = m.group(1)
    m = ZG_RE.search(desc)
    if m:
        d["zeichnung"] = m.group(1)
    m = WN_RE.search(desc)
    if m:
        d["warennummer"] = m.group(1)
    # Klammer-Zusatz (medizinischer Hinweis o. Ä.)
    kl = re.search(r"\(([^)]*)\)", desc)
    if kl:
        inhalt = kl.group(1)
        # Warentarifnummer-Teil raus, Rest ist Zusatz
        rest = re.sub(r"Warentarifnummer[:\s]*[0-9]{8}[,;]?\s*", "", inhalt).strip(" ,;")
        if rest:
            d["zusatz"] = rest
            mm = MAT_RE.search(rest)
            if mm:
                d["material"] = mm.group(1)
    d["dual_use"] = bool(re.search(r"(?<!kein )DUAL-USE", desc, re.I)) and \
        not re.search(r"kein\s+DUAL-USE", desc, re.I)
    # Bezeichnung: Artikel-Präfix entfernen, dann ersten Textblock nehmen.
    # Zwei Formate: Nov "ART; BEZ, Zeichnungsnummer…"  ·  Sept "ART (BEZ; Zeichnungsnummer:…)"
    bez = desc
    if d["artikel"] and (m := ART_RE.match(bez)):
        bez = bez[len(m.group(0)):]
    bez = bez.strip(" ;,.-")
    if bez.startswith("("):                       # Sept-Format: Bezeichnung in der Klammer
        bez = bez[1:].strip()
    # bis zum ersten Trenner (Zeichnungsnummer / Klammer / ";" / ", Zeichnung")
    schnitt = len(bez)
    for trenner in [";", "(", ", Zeichnung", "Zeichnungsnummer"]:
        i = bez.find(trenner)
        if i != -1:
            schnitt = min(schnitt, i)
    d["bezeichnung"] = bez[:schnitt].strip(" ;,.-") or None
    return d


def eine_xml(pfad):
    tree = ET.parse(pfad)
    root = tree.getroot()
    gs = root.find("GoodsShipment")
    hinweise = []

    # --- Kunde (Consignee) ---
    kunde = None
    con = gs.find("Consignment/Consignee") if gs is not None else None
    if con is not None:
        kunde = {
            "kunden_nr": None,
            "name": text(con, "name"),
            "strasse": text(con, "Address/streetAndNumber"),
            "plz": text(con, "Address/postcode"),
            "ort": text(con, "Address/city"),
            "land_code": text(con, "Address/country"),
            "land": None,
            "quelle": f"XML-Import {os.path.basename(pfad)}",
        }
        if not kunde.get("kunden_nr"):
            hinweise.append("Kunden-Nr fehlt in XML (nur auf Proforma) – bitte ergänzen")

    # --- Artikel (GoodsItems) ---
    artikel = []
    for gi in (gs.findall("GoodsItem") if gs is not None else []):
        desc = text(gi, "Commodity/descriptionOfGoods")
        hs6 = text(gi, "Commodity/CommodityCode/harmonizedSystemSubHeadingCode") or ""
        kn = text(gi, "Commodity/CommodityCode/combinedNomenclatureCode") or ""
        ursprung = text(gi, "Origin/countryOfOrigin") or "DE"
        p = parse_beschreibung(desc)
        # Warennummer bevorzugt aus CommodityCode (zuverlässig), sonst aus Text
        wn = (hs6 + kn)[:8] if (hs6 and len(hs6 + kn) >= 8) else p["warennummer"]
        artikel.append({
            "artikel_nr": p["artikel"],
            "bezeichnung": p["bezeichnung"],
            "zeichnung": p["zeichnung"],
            "zg_index": None,
            "warennummer": wn,
            "ursprung": ursprung,
            "gewicht_stk_kg": None,
            "material": p["material"],
            "xml_zusatz": p["zusatz"],
            "dual_use": p["dual_use"],
            "notiz": "Original-Warentext: " + (p["roh"] or ""),
            "quelle": f"XML-Import {os.path.basename(pfad)}",
        })
        if not p["artikel"]:
            hinweise.append("Artikel-Nr nicht erkennbar in: " + (desc or "")[:40])
    return kunde, artikel, hinweise


def sql_escape(v):
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "true" if v else "false"
    return "'" + str(v).replace("'", "''") + "'"


def main():
    ap = argparse.ArgumentParser(description="LUNA Stammdaten-Import aus Ausfuhr-XML")
    ap.add_argument("xml", nargs="+", help="eine oder mehrere DEXPDF-XML (Globs erlaubt)")
    ap.add_argument("--out-dir", default=".")
    ap.add_argument("--dsn", help="optional: PostgreSQL-DSN für direkten Upsert (psycopg2)")
    args = ap.parse_args()

    pfade = []
    for muster in args.xml:
        pfade.extend(sorted(glob.glob(muster)) or [muster])

    kunden, artikel, hinweise = {}, {}, []
    for pfad in pfade:
        k, alist, hs = eine_xml(pfad)
        if k and k.get("name"):
            kunden[(k["name"].lower(), k.get("land_code"))] = k
        for a in alist:
            if a["artikel_nr"]:
                artikel[a["artikel_nr"]] = a           # letzter gewinnt (neueste Daten)
        hinweise += [f"{os.path.basename(pfad)}: {h}" for h in hs]

    # Dubletten-Verdacht: gleiche Zeichnungsnummer, aber unterschiedliche Artikel-Nr
    nach_zg = {}
    for a in artikel.values():
        if a.get("zeichnung"):
            nach_zg.setdefault(a["zeichnung"], set()).add(a["artikel_nr"])
    for zg, nrn in nach_zg.items():
        if len(nrn) > 1:
            hinweise.append(f"Mögliche Dublette/Tippfehler: Zeichnung {zg} unter {sorted(nrn)}")

    os.makedirs(args.out_dir, exist_ok=True)
    kfields = ["kunden_nr", "name", "strasse", "plz", "ort", "land", "land_code",
               "lieferanten_nr", "eori", "quelle"]
    afields = ["artikel_nr", "bezeichnung", "zeichnung", "zg_index", "warennummer",
               "ursprung", "gewicht_stk_kg", "einheit", "material", "xml_zusatz",
               "dual_use", "notiz", "quelle"]

    with open(os.path.join(args.out_dir, "kunden.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=kfields, extrasaction="ignore")
        w.writeheader()
        for k in kunden.values():
            w.writerow(k)
    with open(os.path.join(args.out_dir, "artikel.csv"), "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=afields, extrasaction="ignore")
        w.writeheader()
        for a in artikel.values():
            a = dict(a); a.setdefault("einheit", "Stk")
            w.writerow(a)

    # Upsert-SQL
    with open(os.path.join(args.out_dir, "luna_upsert.sql"), "w", encoding="utf-8") as fh:
        fh.write("-- Von xml_import.py erzeugt. Vor dem Lauf Stammdaten sichten (CSV).\n")
        fh.write("-- Kunden-Nr ist Pflicht-PK: hier Platzhalter, bitte ersetzen.\nBEGIN;\n")
        for k in kunden.values():
            knr = k.get("kunden_nr") or ("TODO-" + re.sub(r"\W+", "", (k["name"] or "KD"))[:12])
            fh.write(
                "INSERT INTO luna.kunde (kunden_nr,name,strasse,plz,ort,land_code,quelle) VALUES ("
                + ",".join(sql_escape(v) for v in [knr, k["name"], k.get("strasse"),
                  k.get("plz"), k.get("ort"), k.get("land_code"), k.get("quelle")])
                + ") ON CONFLICT (kunden_nr) DO UPDATE SET name=EXCLUDED.name,"
                  "strasse=EXCLUDED.strasse,plz=EXCLUDED.plz,ort=EXCLUDED.ort,"
                  "land_code=EXCLUDED.land_code;\n")
        for a in artikel.values():
            fh.write(
                "INSERT INTO luna.artikel (artikel_nr,bezeichnung,zeichnung,warennummer,"
                "ursprung,material,xml_zusatz,dual_use,notiz,quelle) VALUES ("
                + ",".join(sql_escape(v) for v in [a["artikel_nr"], a["bezeichnung"],
                  a.get("zeichnung"), a.get("warennummer"), a.get("ursprung"),
                  a.get("material"), a.get("xml_zusatz"), a.get("dual_use"),
                  a.get("notiz"), a.get("quelle")])
                + ") ON CONFLICT (artikel_nr) DO UPDATE SET bezeichnung=EXCLUDED.bezeichnung,"
                  "zeichnung=EXCLUDED.zeichnung,warennummer=EXCLUDED.warennummer,"
                  "ursprung=EXCLUDED.ursprung,material=EXCLUDED.material,"
                  "xml_zusatz=EXCLUDED.xml_zusatz,dual_use=EXCLUDED.dual_use;\n")
        fh.write("COMMIT;\n")

    print(f"Dateien gelesen : {len(pfade)}")
    print(f"Kunden          : {len(kunden)}")
    print(f"Artikel         : {len(artikel)}")
    if hinweise:
        print("Hinweise:")
        for h in dict.fromkeys(hinweise):
            print("  -", h)

    if args.dsn:
        try:
            import psycopg2
        except ImportError:
            print("psycopg2 nicht installiert – überspringe DB-Upsert, nutze luna_upsert.sql.")
            return
        with psycopg2.connect(args.dsn) as con, con.cursor() as cur:
            cur.execute(open(os.path.join(args.out_dir, "luna_upsert.sql"), encoding="utf-8").read())
        print("DB-Upsert ausgeführt.")


if __name__ == "__main__":
    main()
