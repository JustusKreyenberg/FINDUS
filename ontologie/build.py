# -*- coding: utf-8 -*-
"""Erzeugt cncnow.ttl, ONTOLOGIE.md, ontologie_pg.sql und cncnow.json aus quelle.py.
Aufruf: python3 build.py [ausgabeordner]"""
import json, os, sys, importlib.util
from collections import defaultdict

hier = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("quelle", os.path.join(hier, "quelle.py"))
Q = importlib.util.module_from_spec(spec); spec.loader.exec_module(Q)
aus = sys.argv[1] if len(sys.argv) > 1 else hier
os.makedirs(aus, exist_ok=True)

KL = {k["id"]: k for k in Q.K}
PR = {p["id"]: p for p in Q.P_}
IN = {i["id"]: i for i in Q.I_}

# ------------------------------------------------------------ Prüfung
fehler = []
alle = list(KL) + list(PR) + list(IN) + [a[0] for a in Q.ANNOT]
dop = {x for x in alle if alle.count(x) > 1}
if dop: fehler.append(f"doppelte IDs: {sorted(dop)}")
for k in Q.K:
    if k["ober"] and k["ober"] not in KL: fehler.append(f"Klasse {k['id']}: Oberklasse {k['ober']} fehlt")
    if k["modul"] not in Q.MODULE: fehler.append(f"Klasse {k['id']}: Modul {k['modul']} unbekannt")
    for v in k.get("verwechsle", []):
        if v not in KL: fehler.append(f"Klasse {k['id']}: verwechsle {v} fehlt")
for p in Q.P_:
    if p["domain"] and p["domain"] not in KL: fehler.append(f"Eigenschaft {p['id']}: Domain {p['domain']} fehlt")
    if p["art"] == "obj" and p["range"] and p["range"] not in KL: fehler.append(f"Eigenschaft {p['id']}: Range {p['range']} fehlt")
for i in Q.I_:
    if i["klasse"] not in KL: fehler.append(f"Instanz {i['id']}: Klasse {i['klasse']} fehlt")
    for prop, val in i["props"]:
        if prop not in PR: fehler.append(f"Instanz {i['id']}: Eigenschaft {prop} fehlt"); continue
        ist_ref = isinstance(val, tuple)
        if PR[prop]["art"] == "obj" and not ist_ref: fehler.append(f"Instanz {i['id']}: {prop} braucht Verweis")
        if PR[prop]["art"] == "dat" and ist_ref: fehler.append(f"Instanz {i['id']}: {prop} braucht Literal")
        if ist_ref and val[1] not in IN and val[1] not in KL: fehler.append(f"Instanz {i['id']}: Verweis {val[1]} fehlt")
for _, _, ids in Q.BEGRIFFSFALLEN:
    for x in ids:
        if x not in KL: fehler.append(f"Begriffsfalle: {x} fehlt")
if fehler:
    print("FEHLER:\n  " + "\n  ".join(fehler)); sys.exit(1)

def vorfahren(kid):
    out = []
    while KL[kid]["ober"]:
        kid = KL[kid]["ober"]; out.append(kid)
    return out

# Domain-Prüfung der Instanzen (Warnung)
warn = []
for i in Q.I_:
    kette = [i["klasse"]] + vorfahren(i["klasse"])
    for prop, val in i["props"]:
        d = PR[prop]["domain"]
        if d and d not in kette: warn.append(f"{i['id']} ({i['klasse']}) nutzt {prop} mit Domain {d}")
        r = PR[prop]["range"]
        if PR[prop]["art"] == "obj" and r and val[1] in IN:
            zk = IN[val[1]]["klasse"]
            if r not in [zk] + vorfahren(zk): warn.append(f"{i['id']}.{prop} → {val[1]} ({zk}) passt nicht zu Range {r}")

# ------------------------------------------------------------ Turtle
def lit(s, lang="de"):
    s = str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'"{s}"@{lang}' if lang else f'"{s}"'

def typlit(prop, v):
    r = PR[prop]["range"]
    if r in ("xsd:decimal", "xsd:integer"):
        return f'"{v}"^^{r}'
    return lit(v, None)

T = []
T.append(f"""@prefix cnc:     <{Q.BASIS}> .
@prefix owl:     <http://www.w3.org/2002/07/owl#> .
@prefix rdf:     <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .
@prefix rdfs:    <http://www.w3.org/2000/01/rdf-schema#> .
@prefix skos:    <http://www.w3.org/2004/02/skos/core#> .
@prefix xsd:     <http://www.w3.org/2001/XMLSchema#> .
@prefix dcterms: <http://purl.org/dc/terms/> .

# Erzeugt aus quelle.py – nicht von Hand ändern.

<{Q.BASIS.rstrip('#')}> a owl:Ontology ;
    rdfs:label {lit('CNCnow – Ontologie Fertigung Werk 2 (EMCO, Esprit, Prodat)')} ;
    owl:versionInfo "{Q.VERSION}" ;
    dcterms:modified "{Q.STAND}" ;
    rdfs:comment {lit('Gemeinsame Begriffe für Rüstblatt, Portal, Plantafel und Prodat-Auswertungen.')} .
""")
for aid, al, ad in Q.ANNOT:
    T.append(f"cnc:{aid} a owl:AnnotationProperty ;\n    rdfs:label {lit(al)} ;\n    rdfs:comment {lit(ad)} .\n")

for mod in Q.MODULE:
    T.append(f"\n# {'=' * 66}\n# Modul {mod}: {Q.MODULE[mod]}\n# {'=' * 66}\n")
    for k in [k for k in Q.K if k["modul"] == mod]:
        z = [f"cnc:{k['id']} a owl:Class", f"rdfs:label {lit(k['label'])}"]
        if k["ober"]: z.append(f"rdfs:subClassOf cnc:{k['ober']}")
        z.append(f"skos:definition {lit(k['definition'])}")
        for s in k.get("synonyme", []): z.append(f"skos:altLabel {lit(s)}")
        if k.get("prodat"): z.append(f"cnc:prodat {lit(k['prodat'], None)}")
        if k.get("quelle"): z.append(f"cnc:quelle {lit(k['quelle'], None)}")
        for v in k.get("verwechsle", []): z.append(f"cnc:nichtVerwechselnMit cnc:{v}")
        z.append(f"cnc:status {lit(k.get('status', 'dokumentiert'))}")
        z.append(f"cnc:modul {lit(mod, None)}")
        T.append(" ;\n    ".join(z) + " .\n")

T.append(f"\n# {'=' * 66}\n# Eigenschaften\n# {'=' * 66}\n")
for p in Q.P_:
    typ = "owl:ObjectProperty" if p["art"] == "obj" else "owl:DatatypeProperty"
    z = [f"cnc:{p['id']} a {typ}", f"rdfs:label {lit(p['label'])}"]
    if p["domain"]: z.append(f"rdfs:domain cnc:{p['domain']}")
    if p["range"]: z.append(f"rdfs:range {p['range'] if p['art'] == 'dat' else 'cnc:' + p['range']}")
    if p["definition"]: z.append(f"skos:definition {lit(p['definition'])}")
    if p.get("prodat"): z.append(f"cnc:prodat {lit(p['prodat'], None)}")
    if p.get("status"): z.append(f"cnc:status {lit(p['status'])}")
    T.append(" ;\n    ".join(z) + " .\n")

T.append(f"\n# {'=' * 66}\n# Instanzen\n# {'=' * 66}\n")
for i in Q.I_:
    z = [f"cnc:{i['id']} a owl:NamedIndividual, cnc:{i['klasse']}", f"rdfs:label {lit(i['label'])}"]
    for prop, val in i["props"]:
        z.append(f"cnc:{prop} " + (f"cnc:{val[1]}" if isinstance(val, tuple) else typlit(prop, val)))
    if i["status"]: z.append(f"cnc:status {lit(i['status'])}")
    if i["notiz"]: z.append(f"rdfs:comment {lit(i['notiz'])}")
    T.append(" ;\n    ".join(z) + " .\n")
open(os.path.join(aus, "cncnow.ttl"), "w", encoding="utf-8").write("\n".join(T))

# ------------------------------------------------------------ JSON
json.dump(dict(version=Q.VERSION, stand=Q.STAND, basis=Q.BASIS, module=Q.MODULE, klassen=Q.K, eigenschaften=Q.P_,
               instanzen=[dict(i, props=[[p, (v[1] if isinstance(v, tuple) else v), isinstance(v, tuple)] for p, v in i["props"]]) for i in Q.I_],
               begriffsfallen=Q.BEGRIFFSFALLEN, offen=Q.OFFEN,
               datenbank=dict(regeln=Q.FELD_REGELN, glossar=Q.FELD_GLOSSAR, wortschatz=Q.WORTSCHATZ,
                              felder={n: dict(typ=t, einheit=e, bedeutung=b) for n, (t, e, b) in Q.FELDER.items()},
                              tabellen=Q.TABELLEN, sichten=Q.SICHTEN, fremdformate=Q.FREMDFORMATE,
                              synonyme_verboten=Q.FELD_SYNONYME_VERBOTEN, dokumentfelder=Q.DOKUMENTFELDER,
                              entitaeten={e: dict(schluessel=k, bedeutung=t) for e, (k, t) in Q.ENTITAETEN.items()},
                              externe_entitaeten=Q.EXTERNE_ENTITAETEN, externe_schluessel=Q.EXTERNE_SCHLUESSEL,
                              beziehungen=[dict(von=v, feld=f, nach=n, art=a, pflicht=p, pruefen=pr, bedeutung=t)
                                           for v, f, n, a, p, pr, t in Q.BEZIEHUNGEN])),
          open(os.path.join(aus, "cncnow.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------ ER-Modell (logisch)
def er_mermaid(bereich=None):
    """Mermaid-erDiagram aus ENTITAETEN/BEZIEHUNGEN. Mit bereich: dessen Entitäten mit Schlüssel (PK) und Verweisfeldern
    (FK), dazu die Ziele in anderen Bereichen als leere Kästen. Ohne bereich: Übersicht aller Entitäten ohne Felder."""
    drin = set(Q.ER_BEREICHE[bereich]) if bereich else set(Q.ENTITAETEN)
    fk = defaultdict(list)
    for von, feld, nach, *_ in Q.BEZIEHUNGEN:
        for teil in feld.split("+"):
            n, blatt = teil.replace("[]", "").replace(".", "_"), teil.replace("[]", "").split(".")[-1]
            if (n, blatt) not in fk[von]:
                fk[von].append((n, blatt))
    z, leer = ["erDiagram"], set()
    linien = []
    for von, feld, nach, art, pflicht, pruefen, text in Q.BEZIEHUNGEN:
        ziel = "dokument" if nach == "*" else nach
        if von not in drin:
            continue
        if ziel not in drin:
            leer.add(ziel)
        rechts = "o|" if art == "1:1" else "o{"
        links = "||" if pflicht else "|o"
        linien.append(f'    {ziel} {links}--{rechts} {von} : "{feld}"')
    for e in [x for x in Q.ENTITAETEN if x in drin]:
        schl = Q.ENTITAETEN[e][0]
        if not bereich:
            z.append(f"    {e}")
            continue
        attr = [f"        {Q.FELDER.get(schl, ('text',))[0]} {schl} PK"]
        for n, blatt in fk.get(e, []):
            if n != schl:
                attr.append(f"        {Q.FELDER.get(blatt, ('text',))[0]} {n} FK")
            elif attr[0].endswith(" PK"):
                attr[0] += ", FK"
        z.append(f"    {e} {{\n" + "\n".join(attr) + "\n    }")
    for e in sorted(leer):
        z.append(f"    {e}")
    return "\n".join(z + linien) + "\n"


ER = er_mermaid()
ER_BEREICHE = {b: er_mermaid(b) for b in Q.ER_BEREICHE}
ER_MD = ("# FINDUS – ER-Modell (logisch)\n\n"
         f"Erzeugt aus `ontologie/quelle.py` (ENTITAETEN, BEZIEHUNGEN, ER_BEREICHE) – nicht von Hand ändern.\n\n"
         "FINDUS speichert fast alles als JSON in der Tabelle `dokument`; die Struktur steckt in den Verweisen zwischen den "
         "Sammlungen. Feldnamen in der Zielform nach der Konvention (Regel_Feldbenennung); die heutigen Namen stehen in "
         "`DOKUMENTFELDER`. Kästen `prodat_…` sind Dinge in Prodat, `dokument` ist ein beliebiger Datensatz. "
         "`||` = Verweis muss gesetzt sein, `|o` = darf fehlen; `o{` = viele, `o|` = höchstens einer. "
         "Leere Kästen gehören zu einem anderen Bereich.\n\n"
         "## Übersicht\n\n```mermaid\n" + ER + "```\n\n"
         + "".join(f"## {b}\n\n```mermaid\n{d}```\n\n" for b, d in ER_BEREICHE.items())
         + "## Verweise\n\n| von | Feld | nach | Art | Pflicht | Geprüft | Bedeutung |\n|---|---|---|---|---|---|---|\n"
         + "".join(f"| {v} | `{f}` | {n if n != '*' else 'Dokument (Sammlung im Datensatz)'} | {a} | {'ja' if p else 'nein'} | "
                   f"{'DQ27' if pr is True else (pr or '–')} | {t} |\n" for v, f, n, a, p, pr, t in Q.BEZIEHUNGEN)
         + "\n## Entitäten\n\n| Sammlung/Tabelle | Schlüssel | Bedeutung |\n|---|---|---|\n"
         + "".join(f"| {e} | `{k}` | {t} |\n" for e, (k, t) in Q.ENTITAETEN.items())
         + "".join(f"| {e} | – | {t} |\n" for e, t in Q.EXTERNE_ENTITAETEN.items()))
open(os.path.join(aus, "ER-MODELL.md"), "w", encoding="utf-8").write(ER_MD)

# Für den Server (läuft ohne ontologie/): Verweise und die Zuordnung Zielname → heutiger Feldpfad (DQ27)
_server = os.path.join(os.path.dirname(aus), "findus", "server")
if os.path.isdir(_server):
    json.dump({"hinweis": "Erzeugt aus ontologie/quelle.py (build.py) – nicht von Hand ändern.",
               "entitaeten": {e: k for e, (k, _) in Q.ENTITAETEN.items()},
               "beziehungen": [dict(von=v, feld=f, nach=n, art=a, pflicht=p, pruefen=pr, bedeutung=t)
                               for v, f, n, a, p, pr, t in Q.BEZIEHUNGEN],
               "heute": {c: {neu.replace("[]", ""): alt.replace("[]", "") for alt, neu in m.items()}
                         for c, m in Q.DOKUMENTFELDER.items()}},
              open(os.path.join(_server, "datenmodell.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ------------------------------------------------------------ Markdown
def esc(s): return str(s or "").replace("|", "\\|").replace("\n", " ")
lab = lambda x: KL[x]["label"] if x in KL else (IN[x]["label"] if x in IN else x)
M = []
M.append(f"""# CNCnow-Ontologie v{Q.VERSION} – Übersicht

Stand: {Q.STAND}. **Erzeugt aus `claude/ontologie/quelle.py` – Änderungen dort machen, dann `python3 build.py`.**

## Wozu und wie benutzen

Gemeinsames Vokabular für alle Projekte rund um Werk 2 (Henstedt-Ulzburg): Rüstblatt-Pipeline, Portal-Beladung, Plantafel, Prodat/Grafana-Auswertungen, FINDUS-Werkzeugverwaltung.
- **Andere Projekte (Claude):** diese Datei zu Beginn lesen. Begriffe so verwenden wie hier definiert; bei neuen Begriffen hier ergänzen.
- **Werkzeuge:** `cncnow.ttl` (OWL/SKOS, Turtle) lässt sich in Protégé, GraphDB oder Python/rdflib laden. `cncnow.json` für Skripte.
- **PostgreSQL:** `ontologie_pg.sql` legt das Schema `ontologie` an – **nur in einer eigenen Datenbank** (z. B. der künftigen Plantafel-DB), **nicht in Prodat** (dort keine neuen Tabellen/Views).
- **Status:** bestätigt · dokumentiert · Annahme · Vorschlag · offen. Nur „bestätigt“ ist an der Maschine/im Test verifiziert.
- **Personen:** keine Namen und keine einzelnen MA-Nummern in der Ontologie, nur Rollen und Fähigkeiten (Betriebsrat).

Umfang: {len(Q.K)} Begriffe (Klassen), {len(Q.P_)} Beziehungen/Merkmale, {len(Q.I_)} konkrete Einträge (Maschinen, Parameter, Regeln …).

## Kernzusammenhang

```mermaid
flowchart LR
  ABK[Fertigungsauftrag ABK] -->|fertigtArtikel| ART[Artikel]
  ABK -->|hatArbeitsgang| PAG[Prodat-AG]
  PAG -->|geplantAuf| KS[Kostenstelle = Maschine]
  ZN[Zeichnung] -->|beschreibtArtikel| ART
  ZN -->|hatMerkmal| MK[Prüfmerkmal]
  NAG[NC-Arbeitsgang] -->|nutztWerkzeug| WZ[Werkzeug]
  NAG -->|laeuftInKanal| KA[NC-Kanal]
  MK -->|entstehtIn| NAG
  MK -->|korrigierbarUeber| KR[Korrekturregister]
  WZ -->|hatRegister| KR
  BG[Werkzeugbaugruppe] -->|traegtWerkzeug| WZ
  BG -->|bestehtAus| WK[Werkzeugkomponente]
  WK -->|entsprichtInventar| INV[Inventarposition]
  ST[Revolverstation / Magazin] -->|bestuecktMit| BG
  KS -->|hatKanal| KA
  ARC[ARC-Archiv] -->|enthaeltProgramm| NC[NC-Programm]
  NC -->|schreibt/liest| RG[RG-Parameter]
  RB[Rüstblatt] -->|erzeugtAus| ARC
  EX[Werkzeugexemplar + Chip] -->|istExemplarVon| KW[Komplettwerkzeug KW]
  KW -.->|ist eine| BG
  EX -->|hatMesswert| MW[Messwert]
  EX -->|hatEinsatz| EI[Einsatz]
  EI -->|einsatzAn| KS
  EI -->|einsatzFuer| ABK
```

## Begriffsfallen (häufige Verwechslungen)

| Begriff | Unterscheidung |
|---|---|
""")
for b, t, _ in Q.BEGRIFFSFALLEN: M.append(f"| **{esc(b)}** | {esc(t)} |\n")

for mod, mb in Q.MODULE.items():
    M.append(f"\n## Modul `{mod}` – {mb}\n\n| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |\n|---|---|---|---|---|\n")
    for k in [k for k in Q.K if k["modul"] == mod]:
        syn = f" <br>*auch: {', '.join(k['synonyme'])}*" if k.get("synonyme") else ""
        vw = f" ⚠ nicht verwechseln mit {', '.join(lab(v) for v in k['verwechsle'])}." if k.get("verwechsle") else ""
        M.append(f"| **{esc(k['label'])}** (`{k['id']}`){syn} | {esc(lab(k['ober'])) if k['ober'] else '–'} | {esc(k['definition'])}{esc(vw)} | {esc(k.get('prodat',''))} | {k.get('status','dokumentiert')} |\n")

M.append("\n## Beziehungen\n\n| ID | Bedeutung | von | nach | Prodat |\n|---|---|---|---|---|\n")
for p in [p for p in Q.P_ if p["art"] == "obj"]:
    M.append(f"| `{p['id']}` | {esc(p['label'])}{(' – ' + esc(p['definition'])) if p['definition'] else ''} | {esc(lab(p['domain'])) if p['domain'] else 'beliebig'} | {esc(lab(p['range'])) if p['range'] else 'beliebig'} | {esc(p.get('prodat',''))} |\n")
M.append("\n## Merkmale (Datenfelder)\n\n| ID | Bedeutung | für | Typ |\n|---|---|---|---|\n")
for p in [p for p in Q.P_ if p["art"] == "dat"]:
    M.append(f"| `{p['id']}` | {esc(p['label'])}{(' – ' + esc(p['definition'])) if p['definition'] else ''} | {esc(lab(p['domain'])) if p['domain'] else 'beliebig'} | {p['range']} |\n")

M.append("\n## Konkrete Einträge\n")
grp = defaultdict(list)
for i in Q.I_: grp[i["klasse"]].append(i)
for k in Q.K:
    if k["id"] not in grp: continue
    M.append(f"\n### {k['label']}\n\n| ID | Bezeichnung | Angaben | Status |\n|---|---|---|---|\n")
    for i in grp[k["id"]]:
        ang = "; ".join(f"{p}: {lab(v[1]) if isinstance(v, tuple) else v}" for p, v in i["props"])
        if i["notiz"]: ang += (" — " if ang else "") + i["notiz"]
        M.append(f"| `{i['id']}` | {esc(i['label'])} | {esc(ang)} | {i['status'] or 'dokumentiert'} |\n")

# Datenbank: Konvention und Feldverzeichnis
M.append("\n## Datenbank: Feldnamen\n\nEinzige Quelle: `FELDER`, `TABELLEN`, `SICHTEN`, `DOKUMENTFELDER` in `quelle.py`. "
         "Die automatische Prüfung (`db/feldnamen.py`) vergleicht die echte Datenbank damit.\n\n### Regeln\n\n"
         + "".join(f"- **{i}** {t}\n" for i, t in Q.FELD_REGELN)
         + "\n### Abkürzungen\n\n" + ", ".join(f"`{k}` {v}" for k, v in Q.FELD_GLOSSAR.items()) + "\n"
         + "\n### Tabellen und Sichten (Schema findus)\n\n| Tabelle/Sicht | Spalten |\n|---|---|\n"
         + "".join(f"| `{t}` | {', '.join(sp)} |\n" for t, sp in {**Q.TABELLEN, **Q.SICHTEN}.items())
         + "\n### Feldverzeichnis\n\n| Name | Typ | Einheit | Bedeutung |\n|---|---|---|---|\n"
         + "".join(f"| `{n}` | {t} | {e} | {esc(b)} |\n" for n, (t, e, b) in sorted(Q.FELDER.items()))
         + "\n### Dokumentfelder: heute → nach der Konvention (Umbau nach dem Pilot)\n\n| Sammlung | heute | neu |\n|---|---|---|\n"
         + "".join(f"| {c} | `{a}` | `{b}` |\n" for c, m in sorted(Q.DOKUMENTFELDER.items()) for a, b in m.items() if a != b)
         + "\n### Verbotene Namen\n\n" + ", ".join(f"`{a}` → `{b}`" for a, b in Q.FELD_SYNONYME_VERBOTEN.items()) + "\n"
         + "\n### ER-Modell (logisch)\n\nÜbersicht; je Bereich mit Schlüsseln und Verweisfeldern in `ER-MODELL.md`.\n\n```mermaid\n" + ER + "```\n")

M.append("\n## Offene Punkte (Ontologie-relevant)\n\n" + "".join(f"- {o}\n" for o in Q.OFFEN))
M.append("""
## Pflege

1. Neuen Begriff/Eintrag in `quelle.py` ergänzen (C, P oder I), Status setzen.
2. `python3 build.py` – prüft, dass alle Verweise existieren, und schreibt alle vier Ausgaben neu.
3. Geänderte Dateien wieder unter `claude/ontologie/` im Projekt speichern.
4. Versionsnummer in `quelle.py` erhöhen, wenn sich Bedeutungen ändern (nicht nur Ergänzungen).

Quellen: claude/ruestblatt-anleitung.md, claude/esprit-dateiformat-notizen.md, claude/portal-konzept.md, claude/plantafel/plantafel-konzept.md, claude/plantafel/alarmierung-und-material.md, Handout_Prodat_Grafana.md, FINDUS-Gespräch und -Prototyp (23.–27.11.2026).
""")
open(os.path.join(aus, "ONTOLOGIE.md"), "w", encoding="utf-8").write("".join(M))

# ------------------------------------------------------------ PostgreSQL
def q(s): return "NULL" if s is None else "'" + str(s).replace("'", "''") + "'"
S = [f"""-- CNCnow-Ontologie v{Q.VERSION} ({Q.STAND}) – erzeugt aus quelle.py
-- NUR in einer eigenen PostgreSQL-Datenbank ausführen, NICHT in Prodat.
-- Wiederholbar: löscht und füllt das Schema ontologie neu.

BEGIN;
DROP SCHEMA IF EXISTS ontologie CASCADE;
CREATE SCHEMA ontologie;

CREATE TABLE ontologie.modul (id text PRIMARY KEY, beschreibung text);
CREATE TABLE ontologie.klasse (
  id text PRIMARY KEY, label text NOT NULL, oberklasse text REFERENCES ontologie.klasse(id),
  modul text REFERENCES ontologie.modul(id), definition text, prodat text, quelle text,
  status text, synonyme text[], nicht_verwechseln_mit text[]);
CREATE TABLE ontologie.eigenschaft (
  id text PRIMARY KEY, label text NOT NULL, art text CHECK (art IN ('obj','dat')),
  domain text REFERENCES ontologie.klasse(id), range text, definition text, prodat text, status text);
CREATE TABLE ontologie.instanz (
  id text PRIMARY KEY, klasse text NOT NULL REFERENCES ontologie.klasse(id), label text NOT NULL,
  status text, notiz text);
CREATE TABLE ontologie.aussage (
  nr serial PRIMARY KEY, subjekt text NOT NULL REFERENCES ontologie.instanz(id),
  eigenschaft text NOT NULL REFERENCES ontologie.eigenschaft(id),
  objekt text,      -- Verweis auf instanz.id oder klasse.id (bei obj)
  wert text);       -- Literal (bei dat)
CREATE INDEX ON ontologie.aussage (eigenschaft, objekt);
CREATE TABLE ontologie.begriffsfalle (begriff text PRIMARY KEY, erklaerung text, klassen text[]);
-- Feldverzeichnis der FINDUS-Datenbank (Regel_Feldbenennung)
CREATE TABLE ontologie.feld (name text PRIMARY KEY, typ text NOT NULL, einheit text, bedeutung text NOT NULL);
CREATE TABLE ontologie.feld_spalte (objekt text NOT NULL, art text NOT NULL CHECK (art IN ('tabelle','sicht')),
  position integer NOT NULL, spalte text NOT NULL REFERENCES ontologie.feld(name), PRIMARY KEY (objekt, position));
CREATE TABLE ontologie.feld_dokument (sammlung text NOT NULL, heute text NOT NULL, neu text NOT NULL, PRIMARY KEY (sammlung, heute));
CREATE TABLE ontologie.entitaet (name text PRIMARY KEY, schluessel text, bedeutung text, extern boolean NOT NULL);
CREATE TABLE ontologie.beziehung (nr serial PRIMARY KEY, von text NOT NULL, feld text NOT NULL, nach text NOT NULL,
  art text NOT NULL, pflicht boolean NOT NULL, pruefen text, bedeutung text);
"""]
for m, b in Q.MODULE.items(): S.append(f"INSERT INTO ontologie.modul VALUES ({q(m)},{q(b)});\n")
for n, (t, e, b) in Q.FELDER.items(): S.append(f"INSERT INTO ontologie.feld VALUES ({q(n)},{q(t)},{q(e or None)},{q(b)});\n")
for art, objekte in (("tabelle", Q.TABELLEN), ("sicht", Q.SICHTEN)):
    for o, sp in objekte.items():
        S += [f"INSERT INTO ontologie.feld_spalte VALUES ({q(o)},{q(art)},{i + 1},{q(x)});\n" for i, x in enumerate(sp)]
for c, m in Q.DOKUMENTFELDER.items():
    S += [f"INSERT INTO ontologie.feld_dokument VALUES ({q(c)},{q(a)},{q(b)});\n" for a, b in m.items()]
S += [f"INSERT INTO ontologie.entitaet VALUES ({q(e)},{q(k)},{q(t)},false);\n" for e, (k, t) in Q.ENTITAETEN.items()]
S += [f"INSERT INTO ontologie.entitaet VALUES ({q(e)},NULL,{q(t)},true);\n" for e, t in Q.EXTERNE_ENTITAETEN.items()]
S += [f"INSERT INTO ontologie.beziehung(von,feld,nach,art,pflicht,pruefen,bedeutung) VALUES ({q(v)},{q(f)},{q(n)},{q(a)},"
      f"{'true' if p else 'false'},{q(str(pr))},{q(t)});\n" for v, f, n, a, p, pr, t in Q.BEZIEHUNGEN]
# Klassen in Reihenfolge Oberklasse vor Unterklasse
fertig, rest = set(), list(Q.K)
while rest:
    for k in list(rest):
        if not k["ober"] or k["ober"] in fertig:
            arr = lambda xs: "ARRAY[" + ",".join(q(x) for x in xs) + "]::text[]" if xs else "NULL"
            S.append(f"INSERT INTO ontologie.klasse VALUES ({q(k['id'])},{q(k['label'])},{q(k['ober'])},{q(k['modul'])},{q(k['definition'])},{q(k.get('prodat'))},{q(k.get('quelle'))},{q(k.get('status','dokumentiert'))},{arr(k.get('synonyme'))},{arr(k.get('verwechsle'))});\n")
            fertig.add(k["id"]); rest.remove(k)
for p in Q.P_:
    S.append(f"INSERT INTO ontologie.eigenschaft VALUES ({q(p['id'])},{q(p['label'])},{q(p['art'])},{q(p['domain'])},{q(p['range'])},{q(p['definition'])},{q(p.get('prodat'))},{q(p.get('status'))});\n")
for i in Q.I_:
    S.append(f"INSERT INTO ontologie.instanz VALUES ({q(i['id'])},{q(i['klasse'])},{q(i['label'])},{q(i['status'] or 'dokumentiert')},{q(i['notiz'])});\n")
for i in Q.I_:
    for prop, val in i["props"]:
        if isinstance(val, tuple): S.append(f"INSERT INTO ontologie.aussage (subjekt,eigenschaft,objekt) VALUES ({q(i['id'])},{q(prop)},{q(val[1])});\n")
        else: S.append(f"INSERT INTO ontologie.aussage (subjekt,eigenschaft,wert) VALUES ({q(i['id'])},{q(prop)},{q(val)});\n")
for b, t, ids in Q.BEGRIFFSFALLEN:
    S.append(f"INSERT INTO ontologie.begriffsfalle VALUES ({q(b)},{q(t)},ARRAY[{','.join(q(x) for x in ids)}]::text[]);\n")
S.append("""COMMIT;

-- Beispiele -------------------------------------------------------------
-- Alle Unterbegriffe von Werkzeugkomponente:
-- WITH RECURSIVE b AS (SELECT id, label, 0 AS tiefe FROM ontologie.klasse WHERE id = 'Werkzeugkomponente'
--   UNION ALL SELECT k.id, k.label, b.tiefe+1 FROM ontologie.klasse k JOIN b ON k.oberklasse = b.id)
-- SELECT repeat('  ', tiefe) || label FROM b;
--
-- Welche Programme schreiben/lesen welche RG-Parameter?
-- SELECT s.label AS programm, a.eigenschaft, o.label AS parameter, w.wert AS bedeutung
-- FROM ontologie.aussage a JOIN ontologie.instanz s ON s.id = a.subjekt JOIN ontologie.instanz o ON o.id = a.objekt
-- LEFT JOIN ontologie.aussage w ON w.subjekt = o.id AND w.eigenschaft = 'bedeutung'
-- WHERE a.eigenschaft IN ('schreibt','liest') ORDER BY 1,3;
--
-- Maschinenstammdaten als Tabelle (z. B. für Grafana):
-- SELECT i.label, max(a.wert) FILTER (WHERE a.eigenschaft='maschinentyp') AS typ,
--        max(a.wert) FILTER (WHERE a.eigenschaft='leistungsgrad')::numeric AS leistungsgrad
-- FROM ontologie.instanz i JOIN ontologie.aussage a ON a.subjekt = i.id
-- WHERE i.klasse IN ('Maschine','DrehFraeszentrum') GROUP BY i.label;
--
-- Welches System wird durch welches abgelöst?
-- SELECT s.label AS alt, o.label AS neu FROM ontologie.aussage a
-- JOIN ontologie.instanz s ON s.id = a.subjekt JOIN ontologie.instanz o ON o.id = a.objekt
-- WHERE a.eigenschaft = 'ersetztDurch';
""")
open(os.path.join(aus, "ontologie_pg.sql"), "w", encoding="utf-8").write("".join(S))

print(f"OK: {len(Q.K)} Klassen, {len(Q.P_)} Eigenschaften, {len(Q.I_)} Instanzen, "
      f"{sum(len(i['props']) for i in Q.I_)} Aussagen")
for w in warn: print("WARNUNG:", w)
