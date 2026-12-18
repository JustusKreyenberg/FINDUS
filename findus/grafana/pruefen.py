#!/usr/bin/env python3
"""Führt jede Abfrage der FINDUS-Dashboards gegen eine PostgreSQL aus (Bereich 3/16).

    python3 findus/grafana/pruefen.py --dsn postgresql://findus:PASSWORT@localhost:5432/findus_test

Die Grafana-Makros werden dafür ersetzt: `$__timeFilter(spalte)` → `spalte >= now() - interval '10 years'`,
`$__timeFrom()` / `$__timeTo()` → Zeitpunkte, `${maschine:pipe}` → `.*` (alle). So fängt die automatische Prüfung
Abfragen ab, die nach einer Migration nicht mehr zu den Sichten passen, bevor Grafana sie anzeigt.
Gibt die Liste der Fehler zurück (leer = alles läuft).
"""
import argparse
import json
import os
import re
import sys

HIER = os.path.dirname(os.path.abspath(__file__))


def dashboards():
    """{Dateiname: Dashboard} – die eingecheckten JSON-Dateien."""
    return {n: json.load(open(os.path.join(HIER, n), encoding="utf-8")) for n in sorted(os.listdir(HIER)) if n.endswith(".json")}


def abfragen(d):
    """Alle SQL-Abfragen eines Dashboards: (Titel, SQL). Dazu die Abfragen der Variablen."""
    for v in d.get("templating", {}).get("list", []):
        if v.get("type") == "query":
            yield ("Variable " + v["name"], v["query"])
    for p in d.get("panels", []):
        for t in p.get("targets", []):
            yield (p["title"], t["rawSql"])


def makros_ersetzen(sql):
    sql = re.sub(r"\$__timeFilter\(([^)]+)\)", r"\1 >= now() - interval '10 years'", sql)
    sql = sql.replace("$__timeFrom()", "(now() - interval '10 years')").replace("$__timeTo()", "now()")
    sql = sql.replace("${maschine:pipe}", ".*")
    rest = re.findall(r"\$\{?\w+[:\w]*\}?", sql)
    if rest:
        raise ValueError(f"nicht ersetzte Grafana-Variable oder -Makro: {sorted(set(rest))}")
    return sql


def pruefen(dsn):
    """Jede Abfrage ausführen. Gibt (fehler, zeilen) zurück: zeilen = {(Datei, Titel): Anzahl Zeilen}."""
    import psycopg
    fehler, zeilen = [], {}
    with psycopg.connect(dsn, autocommit=True) as con:
        for datei, d in dashboards().items():
            for titel, sql in abfragen(d):
                try:
                    cur = con.execute(makros_ersetzen(sql))
                    zeilen[(datei, titel)] = len(cur.fetchall())
                except Exception as e:
                    fehler.append(f"{datei} · {titel}: {type(e).__name__}: {str(e).splitlines()[0]}")
    return fehler, zeilen


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dsn", default=os.environ.get("FINDUS_DB"), required=not os.environ.get("FINDUS_DB"))
    a = ap.parse_args()
    fehler, zeilen = pruefen(a.dsn)
    for (datei, titel), n in zeilen.items():
        print(f"  {datei}: {titel}: {n} Zeilen")
    if fehler:
        print("\n✗ Abfragen mit Fehler:\n  " + "\n  ".join(fehler))
        sys.exit(1)
    print(f"\n✓ {len(zeilen)} Abfragen laufen")


if __name__ == "__main__":
    main()
