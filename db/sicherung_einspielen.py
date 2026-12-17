#!/usr/bin/env python3
"""Sicherung (pg_dump, Format custom) für das Schema findus zurückspielen – nach einer gescheiterten Umbau-Migration.

    python db/sicherung_einspielen.py --datei /pfad/findus_2026-12-17.dump [--dsn postgresql://…] [--schema findus]

Löscht das Schema findus (mit allem, was die Umbau-Migration angelegt hat) und spielt es aus der Sicherung neu ein.
Nur das Schema findus – andere Schemas derselben Datenbank (z. B. luna) bleiben unberührt. Der Dienst muss vorher
angehalten sein (aktualisieren.sh / windows_betrieb.py machen das selbst).

Verbindung: --dsn, sonst FINDUS_DB. pg_restore und psql aus dem PATH oder über --bin (Ordner der PostgreSQL-Programme).
Rückgabe 0 = zurückgespielt.
"""
import argparse
import os
import shutil
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
from migrate import verbindung  # noqa: E402  (Zugangsdaten über Umgebung, nie auf der Kommandozeile)


def programm(name, ordner=None):
    for kand in ([os.path.join(ordner, name), os.path.join(ordner, name + ".exe")] if ordner else []):
        if os.path.isfile(kand):
            return kand
    return shutil.which(name)


def einspielen(datei, dsn, schema="findus", ordner=None):
    if not os.path.isfile(datei) or os.path.getsize(datei) == 0:
        raise SystemExit(f"Sicherung {datei} fehlt oder ist leer")
    psql, restore = programm("psql", ordner), programm("pg_restore", ordner)
    if not psql or not restore:
        raise SystemExit("psql/pg_restore nicht gefunden (PostgreSQL-bin-Ordner in den PATH oder --bin angeben)")
    env = verbindung(dsn)
    # Sicherung → SQL des einen Schemas. Einstellungen, die nur neuere Server kennen (pg_dump neuer als der Server,
    # z. B. transaction_timeout), fallen weg. Dann alles in EINER Transaktion: Schema leeren und neu einspielen –
    # scheitert etwas, bleibt die Datenbank, wie sie war.
    r = subprocess.run([restore, "--no-owner", "-n", schema, "-f", "-", datei], env=env, capture_output=True,
                       text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"pg_restore: {r.stderr.strip()[-500:]}")
    sql = "\n".join(z for z in r.stdout.splitlines() if not z.startswith(("SET transaction_timeout", "\\restrict", "\\unrestrict")))
    sql = f'DROP SCHEMA IF EXISTS "{schema}" CASCADE;\nCREATE SCHEMA "{schema}";\n' + sql
    r = subprocess.run([psql, "-X", "-q", "-v", "ON_ERROR_STOP=1", "--single-transaction", "-f", "-"], input=sql, env=env,
                       capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise SystemExit(f"Zurückspielen gescheitert, Datenbank unverändert: {r.stderr.strip()[-500:]}")
    print(f"Schema {schema} aus {datei} zurückgespielt.")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--datei", required=True)
    ap.add_argument("--dsn", default=os.environ.get("FINDUS_DB"))
    ap.add_argument("--schema", default="findus")
    ap.add_argument("--bin", help="Ordner mit psql/pg_restore")
    a = ap.parse_args(argv)
    if not a.dsn or not a.dsn.startswith("postgres"):
        raise SystemExit("Keine PostgreSQL-Verbindung (--dsn oder FINDUS_DB)")
    return einspielen(a.datei, a.dsn, a.schema, a.bin)


if __name__ == "__main__":
    sys.exit(main())
