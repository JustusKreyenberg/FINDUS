#!/usr/bin/env python3
"""Datenbank-Migrationen für die eigenen Datenbanken (FINDUS, LUNA) einspielen.

    python db/migrate.py findus              fehlende Migrationen einspielen
    python db/migrate.py findus --status     nur anzeigen, was eingespielt ist und was fehlt
    python db/migrate.py luna --dsn postgresql://luna:PASSWORT@host/luna

Verbindung: --dsn oder Umgebungsvariable (FINDUS_DB bzw. LUNA_DSN, siehe .env.example).
Liegt im Repo-Hauptordner eine .env, werden ihre Werte gelesen (vorhandene Umgebungsvariablen haben Vorrang).

Braucht nur Python und das Programm psql (gehört zu PostgreSQL). Unter Windows liegt psql meist in
"C:\\Program Files\\PostgreSQL\\16\\bin" – entweder in den PATH aufnehmen oder --psql angeben.

Jede Datei db/migrations/<datenbank>/NNNN_name.sql läuft in einer eigenen Transaktion. Danach steht sie
mit Prüfsumme in <schema>.schema_version. Eine eingespielte Datei wird nie mehr geändert: Weicht die
Prüfsumme ab, bricht das Skript mit einer Meldung ab. Prodat wird nie migriert.
"""
import argparse
import hashlib
import os
import re
import shutil
import subprocess
import sys
from urllib.parse import unquote, urlparse

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HIER)
DATENBANKEN = {  # Name -> (Schema, Umgebungsvariable)
    "findus": ("findus", "FINDUS_DB"),
    "luna": ("luna", "LUNA_DSN"),
}
DATEINAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


def env_datei_lesen():
    p = os.path.join(REPO, ".env")
    if not os.path.isfile(p):
        return
    for zeile in open(p, encoding="utf-8"):
        zeile = zeile.strip()
        if zeile and not zeile.startswith("#") and "=" in zeile:
            k, v = zeile.split("=", 1)
            if v.strip():
                os.environ.setdefault(k.strip(), v.strip())


def migrationen(db):
    ordner = os.path.join(HIER, "migrations", db)
    liste = []
    for n in sorted(os.listdir(ordner)):
        if not n.endswith(".sql"):
            continue
        m = DATEINAME.match(n)
        if not m:
            sys.exit(f"Ungültiger Dateiname {db}/{n}: erwartet NNNN_kleinbuchstaben.sql")
        p = os.path.join(ordner, n)
        liste.append((int(m.group(1)), n[:-4], p, hashlib.sha256(open(p, "rb").read()).hexdigest()))
    nummern = [nr for nr, *_ in liste]
    if nummern != list(range(1, len(nummern) + 1)):
        sys.exit(f"Migrationen in {db}/ müssen lückenlos ab 0001 nummeriert sein: {nummern}")
    return liste


def verbindung(dsn):
    """postgresql://benutzer:passwort@host:port/db -> Umgebung für psql (Passwort nicht auf der Befehlszeile)."""
    u = urlparse(dsn)
    if u.scheme not in ("postgresql", "postgres"):
        sys.exit("Die Verbindung muss mit postgresql:// beginnen.")
    env = dict(os.environ)
    for k, v in (("PGHOST", u.hostname), ("PGPORT", u.port), ("PGUSER", u.username),
                 ("PGPASSWORD", u.password), ("PGDATABASE", u.path.lstrip("/"))):
        if v:
            env[k] = unquote(str(v))
    env["PGOPTIONS"] = "--client-min-messages=warning"
    return env


def psql(prog, env, eingabe):
    r = subprocess.run([prog, "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1", "--single-transaction", "-f", "-"],
                       input=eingabe, env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        sys.exit(f"psql meldet einen Fehler:\n{r.stderr.strip()}")
    return r.stdout


def lit(s):
    return "'" + s.replace("'", "''") + "'"


def main():
    # Ausgabe immer als UTF-8: Läuft das Skript im Hintergrund (Aktualisieren auf Windows, Ausgabe in eine Pipe),
    # nimmt Python sonst cp1252, und das Häkchen ✓ bricht das Skript ab (Fehler vom 14.12.2026, vor jeder Änderung).
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    ap = argparse.ArgumentParser(description="Migrationen für FINDUS / LUNA einspielen")
    ap.add_argument("datenbank", choices=sorted(DATENBANKEN))
    ap.add_argument("--dsn", help="postgresql://… (sonst aus FINDUS_DB bzw. LUNA_DSN)")
    ap.add_argument("--status", action="store_true", help="nur anzeigen, nichts einspielen")
    ap.add_argument("--psql", default=os.environ.get("PSQL") or "psql", help="Pfad zu psql")
    a = ap.parse_args()

    env_datei_lesen()
    schema, var = DATENBANKEN[a.datenbank]
    dsn = a.dsn or os.environ.get(var)
    if not dsn:
        sys.exit(f"Keine Verbindung: --dsn angeben oder {var} setzen (siehe .env.example).")
    prog = shutil.which(a.psql) or (a.psql if os.path.isfile(a.psql) else None)
    if not prog:
        sys.exit("psql nicht gefunden: PostgreSQL-bin-Ordner in den PATH aufnehmen oder --psql angeben.")
    env = verbindung(dsn)
    liste = migrationen(a.datenbank)
    tabelle = f"{schema}.schema_version"

    vorbereitung = (f"CREATE SCHEMA IF NOT EXISTS {schema};\n"
                    f"CREATE TABLE IF NOT EXISTS {tabelle}(nr integer PRIMARY KEY, name text NOT NULL, "
                    f"pruefsumme text NOT NULL, eingespielt_am timestamptz NOT NULL DEFAULT now());\n"
                    # Feldnamen-Konvention (17.12.2026): ältere Datenbanken haben noch „eingespielt“
                    f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = {lit(schema)} "
                    f"AND table_name = 'schema_version' AND column_name = 'eingespielt') THEN "
                    f"ALTER TABLE {tabelle} RENAME COLUMN eingespielt TO eingespielt_am; END IF; END $$;\n")
    if a.status:  # nichts anlegen, nur lesen
        vorbereitung = ""
        vorhanden = psql(prog, env, f"SELECT to_regclass({lit(tabelle)}) IS NOT NULL;").strip() == "t"
        roh = psql(prog, env, f"SELECT nr, name, pruefsumme FROM {tabelle} ORDER BY nr;") if vorhanden else ""
    else:
        roh = psql(prog, env, vorbereitung + f"SELECT nr, name, pruefsumme FROM {tabelle} ORDER BY nr;")
    drin = {}
    for zeile in filter(None, roh.splitlines()):
        nr, name, summe = zeile.split("|")
        drin[int(nr)] = (name, summe)

    for nr, name, _, summe in liste:
        if nr in drin and (drin[nr][0] != name or drin[nr][1] != summe):
            sys.exit(f"{name}: wurde nach dem Einspielen geändert (oder umbenannt). Eingespielte Dateien nie ändern, "
                     f"Korrekturen als neue Datei anlegen.")
    unbekannt = sorted(set(drin) - {nr for nr, *_ in liste})
    if unbekannt:
        sys.exit(f"In der Datenbank stehen Migrationen, die es im Repo nicht gibt: {unbekannt}. Repo aktualisieren.")

    fehlend = [m for m in liste if m[0] not in drin]
    for nr, name, *_ in liste:
        print(f"  {'✓' if nr in drin else '·'} {name}")
    if a.status:
        print(f"{len(drin)} eingespielt, {len(fehlend)} fehlen.")
        return
    for nr, name, pfad, summe in fehlend:
        sql = open(pfad, encoding="utf-8").read()
        psql(prog, env, f"{sql}\n;\nINSERT INTO {tabelle}(nr, name, pruefsumme) VALUES ({nr}, {lit(name)}, {lit(summe)});\n")
        print(f"  eingespielt: {name}")
    print("Datenbank ist auf dem neuesten Stand." if not fehlend else f"{len(fehlend)} Migration(en) eingespielt.")


if __name__ == "__main__":
    main()
