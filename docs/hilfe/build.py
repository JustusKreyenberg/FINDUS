#!/usr/bin/env python3
"""Hilfetexte der App: eine Quelle, zwei Ausgaben.

Quelle:   docs/hilfe/texte.json   (je Ansicht der App: titel, wozu, schritte, scan, tipp)
Ausgabe:  findus/server/static/index.html  – Block zwischen /*HILFE-ANFANG*/ und /*HILFE-ENDE*/ (Knopf „?“)
          docs/HILFE.md                    – dieselben Texte zum Lesen und Ausdrucken

Texte nur in texte.json ändern, dann:  python3 docs/hilfe/build.py
Danach das Artifact „FINDUS Prototyp“ mit der neuen index.html veröffentlichen.
Die Prüfung auf GitHub meldet, wenn eine Ansicht keinen Text hat oder die Ausgaben veraltet sind.
"""
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HIER))
QUELLE = os.path.join(HIER, "texte.json")
INDEX = os.path.join(REPO, "findus", "server", "static", "index.html")
MD = os.path.join(REPO, "docs", "HILFE.md")
FELDER = {"titel", "wozu", "schritte", "scan", "tipp"}

# Reihenfolge und Gruppen für die gedruckte Hilfe
GRUPPEN = [
    ("Grundlagen", ["home", "scan"]),
    ("Werkzeug: vom Chip bis zum Zerlegen", ["erfassen", "init", "neu", "zoller", "pass", "aufnahme", "messen", "ausbau", "zerlegen"]),
    ("Aufträge und Maschinen", ["auftraege", "auftrag", "buchen", "einbau", "masch", "lager", "suche", "bau", "engpass"]),
    ("Ersatz bei Bruch und Verschleiß", ["ersatz", "anf", "anfd"]),
    ("Rüsten: Rüstpläne, Fotos, Hinweise, Vorrichtungen", ["ruestplaene", "ruestplan", "ruesten", "foto", "fotobild", "vorrichtungen", "vorrichtung"]),
    ("Lager und Stammdaten", ["nach", "kisten", "kiste", "kpw", "stamm"]),
    ("Weitere Funktionen", ["ruest", "stand", "journal", "report"]),
    ("Messtaster", ["taster", "tkonfig", "tkatalog", "tsystem", "texemplar", "tbedarf"]),
    ("Programme und Datenqualität", ["nc", "ncp", "dq"]),
    ("Anmeldung und Verwaltung", ["konto", "benutzer", "nutzer"]),
]


def ansichten(index_html):
    """Namen aller Ansichten im Objekt V der Oberfläche (oberste Ebene)."""
    i = index_html.index("const V={") + len("const V=")
    tiefe, k, namen = 0, i, []
    while True:
        c = index_html[k]
        if c in "{([":
            tiefe += 1
        elif c in "})]":
            tiefe -= 1
            if tiefe == 0:
                break
        elif tiefe == 1 and index_html[k - 1] in ",{\n":
            m = re.match(r"\s*([a-zA-Z_]\w*)\s*\(", index_html[k:k + 40])
            if m:
                namen.append(m.group(1))
        k += 1
    if index_html[i] == "{":
        m = re.match(r"\{\s*([a-zA-Z_]\w*)\s*\(", index_html[i:i + 40])
        if m and m.group(1) not in namen:
            namen.insert(0, m.group(1))
    return list(dict.fromkeys(namen))


def pruefen(texte, namen):
    fehler = []
    for n in namen:
        if n not in texte:
            fehler.append(f"Ansicht „{n}“ hat keinen Hilfetext in docs/hilfe/texte.json")
    for n, t in texte.items():
        if n not in namen:
            fehler.append(f"Hilfetext „{n}“ gehört zu keiner Ansicht der App")
        if not t.get("titel") or not t.get("wozu"):
            fehler.append(f"„{n}“: titel und wozu sind Pflicht")
        if set(t) - FELDER:
            fehler.append(f"„{n}“: unbekannte Felder {sorted(set(t) - FELDER)}")
        if not isinstance(t.get("schritte", []), list):
            fehler.append(f"„{n}“: schritte muss eine Liste sein")
        if re.search(r"\bKW\b", json.dumps(t, ensure_ascii=False)):
            fehler.append(f"„{n}“: KPW schreiben, nie „KW“")
    gruppiert = [n for _, liste in GRUPPEN for n in liste]
    for n in texte:
        if n not in gruppiert:
            fehler.append(f"„{n}“ fehlt in GRUPPEN (docs/hilfe/build.py)")
    return fehler


def markdown(texte):
    z = ["# FINDUS – Hilfe", "",
         "Diese Texte erscheinen in der App unter dem **?** oben rechts, jeweils für die Ansicht, in der man gerade ist.",
         "Erzeugt aus `docs/hilfe/texte.json` – Änderungen dort machen, dann `python3 docs/hilfe/build.py`.", ""]
    for gruppe, liste in GRUPPEN:
        z += [f"## {gruppe}", ""]
        for n in liste:
            t = texte[n]
            z += [f"### {t['titel']}", "", t["wozu"], ""]
            if t.get("schritte"):
                z += [f"{i}. {s}" for i, s in enumerate(t["schritte"], 1)] + [""]
            if t.get("scan"):
                z += [f"**Chip scannen:** {t['scan']}", ""]
            if t.get("tipp"):
                z += [f"> {t['tipp']}", ""]
    return "\n".join(z)


def main():
    texte = json.load(open(QUELLE, encoding="utf-8"))
    html = open(INDEX, encoding="utf-8").read()
    fehler = pruefen(texte, ansichten(html))
    if fehler:
        sys.exit("Hilfe unvollständig:\n  " + "\n  ".join(fehler))
    block = "/*HILFE-ANFANG*/const HILFE=" + json.dumps(texte, ensure_ascii=False, separators=(",", ":")) + ";/*HILFE-ENDE*/"
    neu, n = re.subn(r"/\*HILFE-ANFANG\*/.*?/\*HILFE-ENDE\*/", lambda _: block, html, flags=re.S)
    if n != 1:
        sys.exit("Marke /*HILFE-ANFANG*/ … /*HILFE-ENDE*/ fehlt in index.html (oder steht mehrfach drin)")
    if neu != html:
        open(INDEX, "w", encoding="utf-8").write(neu)
    open(MD, "w", encoding="utf-8").write(markdown(texte))
    print(f"Hilfe: {len(texte)} Ansichten → index.html und docs/HILFE.md")


if __name__ == "__main__":
    main()
