#!/usr/bin/env python3
"""Feldnamen der FINDUS-Datenbank prüfen (Regel_Feldbenennung, Verzeichnis in ontologie/quelle.py).

    python db/feldnamen.py                         nur das Verzeichnis prüfen (Regeln FN01–FN10, in sich schlüssig)
    python db/feldnamen.py --dsn postgresql://…    zusätzlich die echte Datenbank (Schema findus) gegen das Soll

Geprüft wird:
  Verzeichnis  jeder Name in FELDER, TABELLEN, SICHTEN, DOKUMENTFELDER folgt der Syntax, jedes Wort steht im WORTSCHATZ
               oder im FELD_GLOSSAR, die Endung passt zum Typ (_am, _unix, _dauer, ist_/hat_, Einheit), kein verbotener
               Name, jede Spalte von TABELLEN/SICHTEN und jedes Ziel in DOKUMENTFELDER steht in FELDER.
  Datenbank    genau die Tabellen, Sichten und Spalten aus TABELLEN/SICHTEN (Reihenfolge egal), Datentyp passt zum Typ.
  Dokumente    dokumente_pruefen(): Felder, die in Dokumente geschrieben werden, stehen in DOKUMENTFELDER (tests/conftest.py).

Rückgabe 0 = alles in Ordnung, 1 = Abweichungen (Liste auf der Ausgabe). Nur Standardbibliothek (+ psycopg für --dsn).
"""
import argparse
import importlib.util
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HIER)

NAME_RE = re.compile(r"^_?[a-z][a-z0-9]*(_[a-z0-9]+)*$")
MAX_LAENGE = 40
TYPEN = {"text", "ganzzahl", "zahl", "wahr", "zeitpunkt", "datum", "dauer", "unix", "json", "objekt", "liste"}
# Datentyp in PostgreSQL/SQLite → erlaubte Typen aus FELDER
DB_TYP = {
    "text": {"text", "zeitpunkt", "datum"},          # Zeitpunkte in Tabellen als ISO-Text (FN04)
    "character varying": {"text"},
    "integer": {"ganzzahl", "zahl"}, "bigint": {"ganzzahl", "zahl"}, "smallint": {"ganzzahl", "zahl"},
    "numeric": {"zahl", "ganzzahl"}, "double precision": {"zahl", "unix"}, "real": {"zahl"},
    "boolean": {"wahr"},
    "timestamp with time zone": {"zeitpunkt"}, "timestamp without time zone": {"zeitpunkt"},
    "date": {"datum"}, "interval": {"dauer"},
    "jsonb": {"json"}, "json": {"json"},
}
DB_TYP_SQLITE = {"text": {"text", "zeitpunkt", "datum", "json"}, "integer": {"ganzzahl", "zahl"}, "bigint": {"ganzzahl"},
                 "boolean": {"wahr"}, "double precision": {"zahl", "unix"}}


def quelle():
    """ontologie/quelle.py laden (die Ontologie ist die einzige Quelle des Verzeichnisses)."""
    spec = importlib.util.spec_from_file_location("quelle", os.path.join(REPO, "ontologie", "quelle.py"))
    q = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(q)
    return q


def name_pruefen(name, q, wo):
    """Syntax und Wörter eines Namens (FN01, FN02). → Liste der Fehler."""
    f = []
    if not NAME_RE.fullmatch(name) or len(name) > MAX_LAENGE:
        f.append(f"{wo}: „{name}“ verletzt FN01 (snake_case, ASCII, ≤ {MAX_LAENGE} Zeichen)")
        return f
    worte = set(q.WORTSCHATZ) | set(q.FELD_GLOSSAR)
    fremd = [w for w in name.lstrip("_").split("_") if w not in worte]
    if fremd:
        f.append(f"{wo}: „{name}“ – Wort {', '.join(fremd)} steht nicht im WORTSCHATZ/FELD_GLOSSAR (FN02)")
    if name in q.FELD_SYNONYME_VERBOTEN:
        f.append(f"{wo}: „{name}“ ist ein verbotener Name, richtig: {q.FELD_SYNONYME_VERBOTEN[name]}")
    return f


def feld_pruefen(name, typ, einheit, q):
    """Endung passt zum Typ und zur Einheit (FN04–FN06)."""
    f, wo = [], "FELDER"
    if typ not in TYPEN:
        f.append(f"{wo}: „{name}“ hat unbekannten Typ {typ!r}")
    endung = {"zeitpunkt": "_am", "datum": "_am", "unix": "_unix", "dauer": "_dauer"}.get(typ)
    if endung and not name.endswith(endung):
        f.append(f"{wo}: „{name}“ ist {typ}, muss auf {endung} enden (FN04)")
    if not endung and any(name.endswith(e) for e in ("_am", "_unix", "_dauer")) and not (typ == "zahl" and name.endswith("_unix")):
        f.append(f"{wo}: „{name}“ endet wie ein Zeitfeld, ist aber {typ} (FN04)")
    if typ == "wahr" and not name.startswith(("ist_", "hat_")):
        f.append(f"{wo}: „{name}“ ist Ja/Nein, muss mit ist_ oder hat_ beginnen (FN05)")
    if typ != "wahr" and name.startswith(("ist_", "hat_")):
        f.append(f"{wo}: „{name}“ beginnt mit ist_/hat_, ist aber {typ} (FN05)")
    if einheit and typ != "unix" and not (name == einheit or name.endswith("_" + einheit)):
        f.append(f"{wo}: „{name}“ hat die Einheit {einheit}, muss auf _{einheit} enden (FN06)")
    if name.startswith("anzahl_") and typ != "ganzzahl":
        f.append(f"{wo}: „{name}“ ist eine Zählung, muss ganzzahl sein (FN07)")
    return f


def verzeichnis_pruefen(q=None):
    """Das Verzeichnis in sich: Regeln, Vollständigkeit, keine Widersprüche. → Liste der Fehler."""
    q = q or quelle()
    f = []
    for w in q.WORTSCHATZ:
        if not re.fullmatch(r"[a-z][a-z0-9]*", w):
            f.append(f"WORTSCHATZ: „{w}“ ist kein einzelnes Wort in Kleinbuchstaben")
    doppelt = set(q.WORTSCHATZ) & set(q.FELD_GLOSSAR)
    if doppelt:
        f.append(f"WORTSCHATZ und FELD_GLOSSAR enthalten beide: {', '.join(sorted(doppelt))}")
    for n, (typ, einheit, bedeutung) in q.FELDER.items():
        f += name_pruefen(n, q, "FELDER")
        f += feld_pruefen(n, typ, einheit, q)
        if not bedeutung or len(bedeutung) < 5:
            f.append(f"FELDER: „{n}“ braucht eine Bedeutung")
    benutzt = set()
    for art, objekte in (("TABELLEN", q.TABELLEN), ("SICHTEN", q.SICHTEN)):
        for o, spalten in objekte.items():
            f += name_pruefen(o, q, art)
            if art == "SICHTEN" and not o.startswith("v_"):
                f.append(f"SICHTEN: „{o}“ muss mit v_ beginnen (FN09)")
            if len(set(spalten)) != len(spalten):
                f.append(f"{art}: {o} hat doppelte Spalten")
            for s in spalten:
                benutzt.add(s)
                if s not in q.FELDER:
                    f.append(f"{art}: {o}.{s} steht nicht in FELDER (FN03)")
                if art == "SICHTEN" and s in ("id", "nr"):
                    f.append(f"SICHTEN: {o}.{s} – in Sichten heißt der Schlüssel <gegenstand>_id/_nr (FN08)")
    for c, m in q.DOKUMENTFELDER.items():
        fremd = tuple(q.FREMDFORMATE.get(c, []))
        for alt, neu in m.items():
            for teil in neu.replace("[]", "").split("."):
                benutzt.add(teil)
                if teil not in q.FELDER:
                    f.append(f"DOKUMENTFELDER: {c}.{alt} → {neu}: „{teil}“ steht nicht in FELDER (FN03)")
            if alt.split(".")[0].replace("[]", "") in fremd and "." in alt:
                f.append(f"DOKUMENTFELDER: {c}.{alt} liegt in einem Fremdformat und wird nicht eingetragen (FN10)")
    for n in sorted(set(q.FELDER) - benutzt):
        f.append(f"FELDER: „{n}“ wird nirgends benutzt – streichen oder in TABELLEN/SICHTEN/DOKUMENTFELDER verwenden")
    return f


VERWEIS_RE = re.compile(r"(_id|_nr)$|^uid")


def _ziele(q, von):
    """Feldpfade einer Sammlung bzw. Spalten einer Tabelle nach der Konvention."""
    if von in q.TABELLEN:
        return set(q.TABELLEN[von])
    return {p.replace("[]", "") for p in q.DOKUMENTFELDER.get(von, {}).values()}


def beziehungen_pruefen(q=None):
    """ER-Modell (BEZIEHUNGEN, ENTITAETEN, EXTERNE_SCHLUESSEL) in sich und gegen die Felder. → Liste der Fehler."""
    q = q or quelle()
    f = []
    ziele_ok = set(q.ENTITAETEN) | set(q.EXTERNE_ENTITAETEN) | {"*"}
    for c in q.DOKUMENTFELDER:
        if c not in q.ENTITAETEN:
            f.append(f"ENTITAETEN: Sammlung {c} fehlt (Schlüssel und Bedeutung eintragen)")
    for e, (schluessel, text) in q.ENTITAETEN.items():
        if e not in q.DOKUMENTFELDER and e not in q.TABELLEN:
            f.append(f"ENTITAETEN: {e} ist weder Sammlung noch Tabelle")
        elif schluessel not in q.FELDER:
            f.append(f"ENTITAETEN: Schlüssel {e}.{schluessel} steht nicht in FELDER")
    for n in q.EXTERNE_SCHLUESSEL:
        if n not in q.FELDER:
            f.append(f"EXTERNE_SCHLUESSEL: {n} steht nicht in FELDER")
    gedeckt = {}
    for von, feld, nach, art, pflicht, pruefen, text in q.BEZIEHUNGEN:
        wo = f"BEZIEHUNGEN {von}.{feld} → {nach}"
        if von not in q.ENTITAETEN:
            f.append(f"{wo}: {von} steht nicht in ENTITAETEN")
        if nach not in ziele_ok:
            f.append(f"{wo}: Ziel {nach} unbekannt")
        if art not in ("n:1", "1:1"):
            f.append(f"{wo}: Art {art!r} – erlaubt n:1 oder 1:1")
        if not (pruefen in (True, False) or re.fullmatch(r"DQ\d\d", str(pruefen))):
            f.append(f"{wo}: pruefen muss True, False oder eine Regel DQxx sein")
        if pruefen is True and nach in q.EXTERNE_ENTITAETEN:
            f.append(f"{wo}: Verweise in fremde Systeme kann FINDUS nicht prüfen (pruefen=False)")
        for teil in feld.split("+"):
            pfad = teil.replace("[]", "")
            if pfad not in _ziele(q, von):
                f.append(f"{wo}: Feld {teil} gibt es in {von} nicht (DOKUMENTFELDER/TABELLEN, Namen nach der Konvention)")
            gedeckt.setdefault(von, set()).add(pfad)
    for c in list(q.DOKUMENTFELDER) + list(q.TABELLEN):
        schluessel = q.ENTITAETEN.get(c, ("",))[0]
        for pfad in sorted(_ziele(q, c)):
            letzter = pfad.split(".")[-1]
            if pfad.startswith("_") or not VERWEIS_RE.search(letzter) or pfad in ("id", "nr"):
                continue
            if pfad == schluessel or pfad in gedeckt.get(c, ()) or letzter in q.EXTERNE_SCHLUESSEL:
                continue
            f.append(f"Verweisfeld {c}.{pfad} hat keinen Eintrag in BEZIEHUNGEN (oder EXTERNE_SCHLUESSEL, wenn es auf ein fremdes System zeigt)")
    return f


def schema_pruefen(ist, q=None, sqlite=False, nur_tabellen=False, ohne=()):
    """ist = {objekt: (art, [(spalte, datentyp), …])}, art 'tabelle' oder 'sicht'. → Liste der Abweichungen.
    nur_tabellen: Sichten nicht verlangen (die legen nur die Migrationen an, nicht server.py).
    ohne: Tabellen, die fehlen dürfen (schema_version legt nur migrate.py an, zoller_datei erst der Zoller-Ordner)."""
    q = q or quelle()
    f = []
    soll = {**{t: ("tabelle", s) for t, s in q.TABELLEN.items()},
            **({} if nur_tabellen else {v: ("sicht", s) for v, s in q.SICHTEN.items()})}
    for o in sorted(set(ist) - set(soll)):
        if not (nur_tabellen and ist[o][0] == "sicht"):
            f.append(f"Datenbank: {ist[o][0]} {o} steht nicht in ontologie/quelle.py TABELLEN/SICHTEN")
    for o, (art, spalten) in soll.items():
        if o not in ist:
            if o not in ohne:
                f.append(f"Datenbank: {art} {o} fehlt")
            continue
        da = dict(ist[o][1])
        for s in spalten:
            if s not in da:
                f.append(f"Datenbank: {o}.{s} fehlt")
        for s, dt in ist[o][1]:
            if s not in spalten:
                f.append(f"Datenbank: {o}.{s} steht nicht im Soll (ontologie/quelle.py) – Namen nach FELD_REGELN wählen und eintragen")
                continue
            typ = q.FELDER.get(s, ("?",))[0]
            erlaubt = (DB_TYP_SQLITE if sqlite else DB_TYP).get(dt.lower())
            if erlaubt is not None and typ not in erlaubt:
                f.append(f"Datenbank: {o}.{s} ist {dt}, laut FELDER aber {typ}")
    return f


def ist_postgres(dsn):
    import psycopg
    with psycopg.connect(dsn) as con:
        rows = con.execute(
            "SELECT c.table_name, t.table_type, c.column_name, c.data_type FROM information_schema.columns c "
            "JOIN information_schema.tables t USING (table_schema, table_name) WHERE c.table_schema = 'findus' "
            "ORDER BY c.table_name, c.ordinal_position").fetchall()
    ist = {}
    for t, typ, s, dt in rows:
        ist.setdefault(t, ("sicht" if typ == "VIEW" else "tabelle", []))[1].append((s, dt))
    return ist


def ist_db(db):
    """Ist-Schema über eine server.DB-Verbindung (SQLite oder PostgreSQL)."""
    ist = {}
    if db.pg:
        for t, typ, s, dt in db.q("SELECT c.table_name, t.table_type, c.column_name, c.data_type FROM information_schema.columns c "
                                  "JOIN information_schema.tables t USING (table_schema, table_name) WHERE c.table_schema='findus' "
                                  "ORDER BY c.table_name, c.ordinal_position", all=True):
            ist.setdefault(t, ("sicht" if typ == "VIEW" else "tabelle", []))[1].append((s, dt))
        return ist
    for (t, typ) in db.q("SELECT name, type FROM sqlite_master WHERE type IN ('table','view') AND name NOT LIKE 'sqlite_%'", all=True):
        ist[t] = ("sicht" if typ == "view" else "tabelle",
                  [(r[1], (r[2] or "text").lower()) for r in db.q(f"PRAGMA table_info({t})", all=True)])
    return ist


def dokumente_pruefen(gesehen, q=None):
    """gesehen = {sammlung: {feldpfad, …}} (Pfade wie in DOKUMENTFELDER, Listen als name[].feld). → unbekannte Felder."""
    q = q or quelle()
    f = []
    for c, pfade in sorted(gesehen.items()):
        bekannt = q.DOKUMENTFELDER.get(c, {})
        ziele = set(bekannt.values())
        fremd = tuple(q.FREMDFORMATE.get(c, []))
        for p in sorted(pfade):
            if p in bekannt or p in ziele:
                continue
            kopf = p.split(".")[0].replace("[]", "")
            if kopf in fremd and p != kopf:
                continue
            letzter = p.replace("[]", "").split(".")[-1]
            hinweis = (f" (Name ist konform, Eintrag fehlt)" if letzter in q.FELDER else
                       f" – „{letzter}“ verletzt die Konvention oder fehlt in FELDER")
            f.append(f"Dokumentfeld {c}.{p} steht nicht in DOKUMENTFELDER{hinweis}")
    return f


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dsn", help="postgresql://… – zusätzlich die echte Datenbank prüfen (nach den Migrationen)")
    a = ap.parse_args(argv)
    q = quelle()
    fehler = verzeichnis_pruefen(q) + beziehungen_pruefen(q)
    if a.dsn:
        fehler += schema_pruefen(ist_postgres(a.dsn), q)
    for x in fehler:
        print("✗", x)
    n_spalten = sum(len(s) for s in q.TABELLEN.values()) + sum(len(s) for s in q.SICHTEN.values())
    print(f"{'Abweichungen: ' + str(len(fehler)) if fehler else '✓ Feldnamen in Ordnung'} – {len(q.FELDER)} Felder, "
          f"{len(q.TABELLEN)} Tabellen, {len(q.SICHTEN)} Sichten ({n_spalten} Spalten), "
          f"{sum(len(m) for m in q.DOKUMENTFELDER.values())} Dokumentfelder"
          + (f", davon {sum(1 for m in q.DOKUMENTFELDER.values() for x, y in m.items() if x != y)} noch umzubenennen" if True else "")
          + (" – Datenbank geprüft" if a.dsn else ""))
    return 1 if fehler else 0


if __name__ == "__main__":
    sys.exit(main())
