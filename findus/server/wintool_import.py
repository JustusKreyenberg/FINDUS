#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WinTool-CSV (Export-Makro) -> FINDUS-Importdatei (JSON für  server.py --import).

Übernommen werden:
  kpw            alle Komplettwerkzeuge mit Stückliste, Geometrie, Träger, Klasse, CAM-Übertragung
  werkzeuglisten Werkzeuglisten je NC-Programm (Ident) mit T-Nummer und KPW
  ncmaschinen    NC-Maschinen (Kürzel = erste zwei Buchstaben der NC-Programmnummer)
  komponenten    eigene Komponenten (WinTool Anwender), auch unbenutzte – für den Werkzeugbau
Nicht übernommen: Kataloge (Hoffmann, CERATIZIT …), Personenfelder, Kunden-/Artikeltexte der NC-Mappen.

Aufruf:  python wintool_import.py <Ordner mit den CSV> <Ausgabe.json>
"""
import csv, json, sys, os
from collections import defaultdict
csv.field_size_limit(10**8)

def lies(ordner, name):
    p = os.path.join(ordner, name + ".csv")
    with open(p, encoding="cp1252", errors="replace", newline="") as f:
        return list(csv.DictReader(f))

def zahl(v):
    try:
        x = float(v)
        return int(x) if x == int(x) else round(x, 4)
    except (TypeError, ValueError):
        return None

def main(ordner, ziel):
    T = lies(ordner, "Tools"); TP = lies(ordner, "ToolParts"); P = lies(ordner, "Parts")
    M = {m["Nr"]: m["Name"] for m in lies(ordner, "Machines")}
    KL = {c["Nr"]: c["Name"] for c in lies(ordner, "Classes")}
    MK = {m["Nr"]: m["Text"] for m in lies(ordner, "Masks")}
    CAM = {c["ID"]: c["Name"] for c in lies(ordner, "CAMs")}
    eigene = {p["ID"]: p for p in P if p["OwnerNr"] == "0"}

    cam = defaultdict(list)
    for c in lies(ordner, "CAMtools"):
        if c["Transferred"] == "1":
            cam[c["ToolNr"]].append(CAM.get(c["CamID"], c["CamID"]))

    stl = defaultdict(list)
    for r in TP:
        stl[r["ToolNr"]].append(r)

    def komp(r):
        p = eigene.get(r["PartID"], {})
        g = {k: zahl(p.get(s)) for k, s in (("dmc", "DMC"), ("len", "Length"), ("cl", "CLength"), ("ul", "UseLength"),
                                            ("neck", "NeckDia"), ("zmax", "ZMax"), ("z", "Teeth"),
                                            ("znose", "ZNose"))}   # ZNose: beim Gewindebohrer der Anschnitt (VF: AnschittGewinde)
        return {"pos": zahl(r["Pos"]), "nr": p.get("UNr") or r["PartID"], "bez": p.get("Descript", ""),
                "menge": zahl(r["Nbr"]) or 1, "schneide": p.get("Cutter") == "1", "adapter": p.get("Adapter") == "1",
                "typ": MK.get(p.get("MaskNr", ""), ""), "g": {k: v for k, v in g.items() if v}}

    def messpunkte(t):
        """Messvorgabe für das Einstellgerät (Zoller): bis zu 3 Messpunkte je Komplettwerkzeug.
        Z = Soll-Länge, X = Soll-Durchmesser (0 = nur Länge), R = Schneidenradius, Min/Max = Toleranz,
        fokus/prog = Messfokus und Messprogramm am Einstellgerät (Codes aus WinTool, Bedeutung je Gerät)."""
        mp = []
        for i in ("1", "2", "3"):
            z, x = zahl(t.get("Z" + i)), zahl(t.get("X" + i))
            if not z and not x:
                continue
            p = {"nr": int(i), "z": z, "x": x, "fokus": t.get("Focus" + i, "").strip(), "prog": t.get("Prog" + i, "").strip(),
                 "awv": zahl(t.get("AWV" + i))}
            if i == "1":
                p.update({"r": zahl(t.get("R1")), "zmin": zahl(t.get("Z1Min")), "zmax": zahl(t.get("Z1Max")),
                          "xmin": zahl(t.get("X1Min")), "xmax": zahl(t.get("X1Max")),
                          "rmin": zahl(t.get("R1Min")), "rmax": zahl(t.get("R1Max"))})
            mp.append({k: v for k, v in p.items() if v not in (None, "", 0)} | {"nr": int(i)})
        return mp

    kpw = {}
    for t in T:
        rows = sorted(stl.get(t["Nr"], []), key=lambda r: zahl(r["Pos"]) or 0)
        al = next((zahl(r["AdjZVal"]) for r in rows if zahl(r["AdjZVal"])), None)
        kpw[t["Nr"]] = {
            "id": t["Nr"], "bez": t["Descript"], "d": zahl(t["DMC"]) or 0,
            "laenge": zahl(t["Z1"]) or zahl(t["Length"]) or 0, "al": al,
            "r": zahl(t["CRadius"]) or 0, "zaehne": zahl(t["Teeth"]) or 0,
            "spitzenwinkel": zahl(t.get("CArc")) or 0,
            "traeger": M.get(t["MachineNr"], ""), "klasse": KL.get(t["ClassNr"], ""),
            "sorte": t["Sort"], "bauform": t["Design"], "stichwort": t["KeyWord"],
            "kuehlung": zahl(t["CoolentType"]) or 0, "standzeit": zahl(t["ToolLife"]) or 0,
            "wt_locked": t["Locked"] == "1", "bevorzugt": t["Preferred"] == "1",
            "cam": sorted(set(cam.get(t["Nr"], []))),
            "angelegt": t["GDate"], "geaendert": t["MDate"],
            "komp": [komp(r) for r in rows],
            # Gewindeanschnitt aus der schneidenden Komponente (VF GewindeAnschnitt.js: Komponente Klasse 0301xx, Feld ZNOSE)
            "anschnitt": next((zahl(eigene.get(r["PartID"], {}).get("ZNose")) for r in rows
                               if eigene.get(r["PartID"], {}).get("Cutter") == "1" and zahl(eigene.get(r["PartID"], {}).get("ZNose"))), None),
            "mess": messpunkte(t),
        }

    NM = lies(ordner, "NCMachines")
    ncm = {}
    for n in NM:
        code = n["Name"].split(" - ")[0].strip()
        ncm[code] = {"code": code, "name": n["Name"].split(" - ", 1)[-1].strip(), "wt_nr": n["Nr"]}

    TL = lies(ordner, "ToolLists"); TLP = defaultdict(list)
    for r in lies(ordner, "ToolList"):
        TLP[r["ToolListNr"]].append(r)
    wl = {}
    for l in TL:
        pos = sorted(TLP.get(l["Nr"], []), key=lambda r: zahl(r["Pos"]) or 0)
        ident = l["Ident"].strip()
        wl[l["Nr"]] = {"id": l["Nr"], "ident": ident, "nc_maschine": ident[:2] if ident[:2].isalpha() else "",
                       "bez": l["Descript"], "angelegt": l["GDate"], "geaendert": l["MDate"],
                       "pos": [{"t": zahl(r["T"]), "kw": r["ToolNr"], "d": zahl(r["D"]), "h": zahl(r["H"])} for r in pos]}

    benutzt = {r["PartID"] for r in TP}
    komponenten = {}
    for i, p in eigene.items():
        nr = p.get("UNr") or i
        komponenten[nr] = {"nr": nr, "wt_id": i, "bez": p["Descript"], "typ": MK.get(p["MaskNr"], ""),
                           "adapter": p["Adapter"] == "1", "schneide": p["Cutter"] == "1",
                           "hersteller_nr": p["MID"], "dmc": zahl(p["DMC"]), "len": zahl(p["Length"]),
                           "benutzt": i in benutzt}

    out = {"kpw": kpw, "werkzeuglisten": wl, "ncmaschinen": ncm, "komponenten": komponenten}
    with open(ziel, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    print({k: len(v) for k, v in out.items()}, f"{os.path.getsize(ziel)/1e6:.1f} MB")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
