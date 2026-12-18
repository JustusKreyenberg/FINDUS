#!/usr/bin/env python3
"""Migrationen MIT DATEN prüfen – so, wie das automatische Aktualisieren auf dem Test-PC und der Server-VM sie einspielt.

    python db/upgrade_pruefen.py --dsn postgresql://findus:PASSWORT@localhost:5432/findus_upgrade [--basis origin/main]

Ablauf (nur gegen eine Wegwerf-Datenbank, deren Name "upgrade" oder "test" enthält – das Schema findus wird gelöscht):
  1. Migrationen auf dem Stand --basis (Git-Ref, Standard origin/main) in eine leere Datenbank einspielen.
  2. Bestand erzeugen: der echte Server-Code spielt einen Arbeitstag durch (Zusammenbau, Einbau-Scan, Ausbau,
     Schwesterwerkzeug, Altbestand-Import, Lagerbeleg, Ersatzanforderung, Rückmeldungen, Preise) – in SQLite – und
     die Dokumente werden in die alte Datenbank übernommen. Dazu zwei Altdaten-Werkzeuge auf demselben Platz.
  3. Neue Migrationen darüber einspielen, ein zweites Mal (darf nichts mehr ändern).
  4. Jede Sicht findus.v_* abfragen: Eine Sicht, die an echten Daten scheitert (z. B. Zahl oder Datum nicht lesbar),
     bricht die Prüfung ab, bevor Grafana es merkt. Die wichtigsten Sichten dürfen nicht leer sein.
  5. Den neuen Server auf dieser Datenbank starten (DB.init), Datenqualität prüfen, Abgleich lesen.
  6. Jede Abfrage der Grafana-Dashboards (findus/grafana/*.json) gegen diese Daten ausführen.

Läuft in der automatischen Prüfung (.github/workflows/pruefen.yml) bei jedem Push. Braucht psql und psycopg.
"""
import argparse
import json
import os
import subprocess
import sys
import tarfile
import tempfile

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HIER)
sys.path.insert(0, os.path.join(REPO, "findus", "server"))

# Dashboard-Tabellen, die mit dem Bestand dieses Arbeitstags Zeilen haben müssen (Datei, Titel)
DASHBOARD_NICHT_LEER = (
    ("findus_controlling.json", "Standzeit je KPW (abgeschlossene Einsätze)"),
    ("findus_controlling.json", "Offene Einsätze"),
    ("findus_controlling.json", "Werkzeugkosten je Auftrag und Teil"),
    ("findus_controlling.json", "Einsätze je Maschine im Zeitraum"),
    ("findus_betrieb.json", "Aktive Anforderungen"),
    ("findus_betrieb.json", "Anforderungen je KPW und Grund"),
    ("findus_betrieb.json", "Ø Aufbauten je Art der Aufnahme"),
    ("findus_betrieb.json", "Zeilen für die Werkzeugtabelle je Status"),
    ("findus_betrieb.json", "Vorbereitet, noch nicht übertragen (älteste zuerst)"),
)

NICHT_LEER = ("v_einsatz", "v_einsatz_je_kpw", "v_rueckmeldung", "v_uebertragung", "v_aufnahme_zyklen", "v_ersatzanforderung")


def schritt(text):
    print(f"▸ {text}", flush=True)


def alte_migrationen(basis, ziel):
    """db/ aus dem Git-Stand basis nach ziel auspacken. Gibt den Pfad zu migrate.py zurück (oder None ohne Basis)."""
    try:
        roh = subprocess.run(["git", "-C", REPO, "archive", "--format=tar", basis, "db"], check=True, capture_output=True).stdout
    except subprocess.CalledProcessError as e:
        sys.exit(f"Git-Stand {basis} nicht lesbar ({e.stderr.decode(errors='replace').strip()}). "
                 "In der Prüfung: git fetch --depth=1 origin main")
    p = os.path.join(ziel, "basis.tar")
    open(p, "wb").write(roh)
    with tarfile.open(p) as t:
        t.extractall(ziel, filter="data")
    return os.path.join(ziel, "db", "migrate.py")


def migrieren(migrate_py, dsn):
    r = subprocess.run([sys.executable, migrate_py, "findus", "--dsn", dsn], capture_output=True, text=True)
    sys.stdout.write("".join("    " + z for z in r.stdout.splitlines(True)[-4:]))
    if r.returncode:
        sys.stderr.write(r.stdout + r.stderr)
        sys.exit(f"Migration fehlgeschlagen ({migrate_py})")
    return r.stdout + r.stderr


def bestand_erzeugen(tmp):
    """Ein Arbeitstag mit dem echten Server-Code in SQLite → Liste der Dokumentzeilen."""
    import server
    import ersatz
    import kennzahlen_import as ki
    db = server.DB(f"sqlite:{os.path.join(tmp, 'bestand.db')}")
    db.init()
    mw = [{"ts": "2026-12-15T08:00:00Z", "q": "Zoller", "z": 152.341, "x": 12.0, "r": 6.001}]
    u = [f"E0:04:01:00:00:00:02:{n:02d}" for n in range(1, 7)]
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "10079", "d": {"id": "10079", "bez": "Fräser D12"}},
        {"op": "set", "c": "kpw", "id": "10080", "d": {"id": "10080", "bez": "Bohrer D8,5"}},
        {"op": "set", "c": "auftraege", "id": "500-10", "d": {"doc": "500-10", "abk": "500", "ag": "10", "m": "7044", "phase": "vorbereitet",
                                                              "start": "2026-12-16", "wkz": [{"kw": "10079", "standzeit": 60}, {"kw": "10080"}]}},
        *({"op": "set", "c": "aufnahmen", "id": x, "d": {"uid": x, "bez": "SF HSK63", "typ": "Schrumpffutter", "wartung_alle": 200}} for x in u),
        {"op": "set", "c": "exemplare", "id": u[0], "d": {"uid": u[0], "kw": "10079", "ort": "WR-A-01", "st": 100, "aktiv": True, "mw": mw}},
        {"op": "set", "c": "exemplare", "id": u[1], "d": {"uid": u[1], "kw": "10079", "ort": "WR-A-01", "st": 100, "aktiv": True, "mw": mw}},
        {"op": "set", "c": "exemplare", "id": u[2], "d": {"uid": u[2], "kw": "10080", "ort": "WR-A-01", "st": 100, "aktiv": True, "mw": mw}},
    ], wer="upgrade")
    server.einbau(db, u[0], "FINDUS:MA:7044", wer="upgrade")                         # Einbau-Scan
    server.einbau(db, u[1], "FINDUS:MA:7044", trotzdem=True, wer="upgrade")          # Schwesterwerkzeug
    server.einbau(db, u[2], "FINDUS:MA:7044", wer="upgrade")
    aus = mw + [{"ts": "2026-12-16T10:00:00Z", "q": "Ausbau #7044", "z": 152.341, "r": 6.001, "vz": -0.01, "vx": 0.002, "zustand": "verschlissen"}]
    db.schreiben([{"op": "update", "c": "exemplare", "id": u[2], "d": {"ort": "WR-A-02", "t": None, "st": 40, "mw": aus}}],
                 wer="upgrade", browser=True)                                        # Ausbau ins Lager
    db.schreiben([{"op": "update", "c": "exemplare", "id": u[2], "d": {"aktiv": False, "ort": "zerlegt"}}], wer="upgrade", browser=True)
    db.schreiben([{"op": "set", "c": "exemplare", "id": u[3], "d": {"uid": u[3], "kw": "10080", "ort": "7066", "t": "10080",
                                                                    "st": 80, "aktiv": True, "mw": mw}}], wer="import:wintool")
    db.schreiben([{"op": "add", "c": "lagerbelege", "d": {"ts": "2026-12-16T09:00:00Z", "kst": "7044", "abk": "500",
                                                          "pos": [{"art": "100200", "menge": 2}]}}], wer="upgrade")
    ersatz.anfordern(db, {"grund": ersatz.GRUENDE[0], "steht": True, "standmenge": "12"}, chip=u[0], wer="upgrade")
    for art, zeilen in (("rueckmeldungen", [{"id": "9001", "abk": "500", "ag": "10", "kst": "7044", "anf": "16.12.2026 06:00",
                                              "ende": "16.12.2026 09:30", "stk": "40", "auss": "1", "ruest": "0"}]),
                        ("preise", [{"art": "100200", "preis": "18,50", "datum": "01.12.2026"}])):
        docs = (ki.rueckmeldungen if art == "rueckmeldungen" else ki.preise)(zeilen)[art]
        db.schreiben([{"op": "set", "c": art, "id": i, "d": d} for i, d in docs.items()], wer="import:prodat_" + art)
    rows = db.q("SELECT sammlung,id,daten,version,nr,ist_geloescht,geaendert_am FROM dokument ORDER BY nr", all=True)
    db.con.close()
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dsn", default=os.environ.get("FINDUS_UPGRADE_DB"))
    ap.add_argument("--basis", default="origin/main", help="Git-Stand der alten Migrationen (Standard origin/main)")
    a = ap.parse_args()
    if not a.dsn or not any(w in a.dsn.rsplit("/", 1)[-1] for w in ("upgrade", "test")):
        sys.exit("--dsn auf eine Wegwerf-Datenbank angeben (Name enthält 'upgrade' oder 'test'); das Schema findus wird gelöscht.")
    import psycopg
    with psycopg.connect(a.dsn, autocommit=True) as con:
        con.execute("DROP SCHEMA IF EXISTS findus CASCADE")
    tmp = tempfile.mkdtemp(prefix="findus-upgrade-")

    schritt(f"1. Migrationen auf dem Stand {a.basis}")
    migrieren(alte_migrationen(a.basis, tmp), a.dsn)

    schritt("2. Bestand aus einem Arbeitstag mit dem echten Server-Code (+ doppelt belegter Platz im Altbestand)")
    rows = bestand_erzeugen(tmp)
    with psycopg.connect(a.dsn) as con:
        # Spaltennamen des Basisstands (vor Migration 0009 noch geloescht/geaendert)
        sp = {r[0] for r in con.execute("SELECT column_name FROM information_schema.columns "
                                        "WHERE table_schema='findus' AND table_name='dokument'").fetchall()}
        gel, gea = ("ist_geloescht", "geaendert_am") if "ist_geloescht" in sp else ("geloescht", "geaendert")
        einfuegen = f"INSERT INTO findus.dokument(sammlung,id,daten,version,nr,{gel},{gea}) VALUES(%s,%s,%s::jsonb,%s,%s,%s,%s)"
        for s, i, d, v, nr, g, ts in rows:
            con.execute(einfuegen, (s, i, d, v, nr, bool(g), ts))
        n = max(r[4] for r in rows)
        # Alte Daten: zwei Werkzeuge auf T5. Hat der Basisstand Migration 0008 schon, verhindert der Index das – dann
        # liegt der zweite auf T6 (die Prüfung des zurückgestellten Index entfällt, weil 0008 nicht erneut läuft).
        schon_0008 = con.execute("SELECT 1 FROM pg_indexes WHERE schemaname='findus' AND indexname='exemplar_platz_eindeutig'").fetchone()
        for k, uid in enumerate(("E0:04:01:00:00:00:03:01", "E0:04:01:00:00:00:03:02")):
            t = str(5 + k) if schon_0008 else "5"
            con.execute(einfuegen, ("exemplare", uid, json.dumps({"uid": uid, "kw": f"1150{k}", "ort": "7137", "t": t, "aktiv": True}),
                                    1, n + 1 + k, False, "2026-12-01"))
        con.execute("UPDATE findus.zaehler SET wert=%s WHERE name='nr'", (n + 2,))
        basis_hat_0008 = bool(schon_0008)
    print(f"    {len(rows) + 2} Dokumente übernommen")

    schritt("3. Neue Migrationen darüber, zweimal")
    aus = migrieren(os.path.join(HIER, "migrate.py"), a.dsn)
    with psycopg.connect(a.dsn) as con:
        idx = con.execute("SELECT 1 FROM pg_indexes WHERE schemaname='findus' AND indexname='exemplar_platz_eindeutig'").fetchone()
    if idx and not basis_hat_0008 and "0008_platz_eindeutig" in aus:
        sys.exit("Migration 0008 hat den Index trotz doppelt belegtem Platz angelegt – der Schutz greift nicht")
    print("    Basisstand hat 0008 schon – doppelter Platz entfällt" if basis_hat_0008 else
          "    doppelt belegter Platz im Altbestand: Migration läuft durch, Index " + ("vorhanden" if idx else "zurückgestellt (DQ26)"))
    zweit = migrieren(os.path.join(HIER, "migrate.py"), a.dsn)
    if "neuesten Stand" not in zweit:
        sys.exit("Zweiter Lauf hat noch etwas eingespielt")

    if "0011_ort_getrennt" in aus:
        with psycopg.connect(a.dsn) as con:
            ohne = con.execute("SELECT count(*) FROM findus.dokument WHERE sammlung='exemplare' AND daten->>'ort'='7137' "
                               "AND COALESCE(daten->>'maschine_nr','')<>'7137'").fetchone()[0]
            lager = con.execute("SELECT count(*) FROM findus.dokument WHERE sammlung='exemplare' AND NOT ist_geloescht "
                                "AND daten->>'ort'='WR-A-01' AND COALESCE(daten->>'lagerort_id','')<>'WR-A-01'").fetchone()[0]
        if ohne or lager:
            sys.exit(f"Migration 0011 hat den Ort nicht getrennt ({ohne} Maschinen, {lager} Lagerorte ohne Feld)")
        print("    Ort getrennt: Altbestand hat maschine_nr bzw. lagerort_id")

    schritt("4. Alle Sichten mit Daten abfragen")
    fehler = []
    with psycopg.connect(a.dsn) as con:
        sichten = [r[0] for r in con.execute(
            "SELECT table_name FROM information_schema.views WHERE table_schema='findus' ORDER BY 1").fetchall()]
        for v in sichten:
            try:
                n = len(con.execute(f'SELECT * FROM findus."{v}" LIMIT 1000').fetchall())
                print(f"    {v}: {n} Zeilen")
                if v in NICHT_LEER and n == 0:
                    fehler.append(f"{v} ist leer, obwohl der Bestand Daten dafür hat")
            except Exception as e:
                con.rollback()
                fehler.append(f"{v}: {type(e).__name__}: {str(e).splitlines()[0]}")
    fehlend = [v for v in NICHT_LEER if v not in sichten]
    fehler += [f"Sicht {v} fehlt" for v in fehlend]

    schritt("5. Neuer Server auf der aktualisierten Datenbank")
    import server
    import datenqualitaet as dq
    db = server.DB(a.dsn)
    db.init()
    offen = dq.pruefen(db)
    print("    Datenqualität:", ", ".join(f"{r} {n}" for r, n in offen.items()) or "keine Befunde")
    if (offen.get("DQ26") or 0) != (0 if basis_hat_0008 else 2):
        fehler.append(f"DQ26 sollte die zwei Altdaten-Werkzeuge auf #7137 T5 melden, meldet {offen.get('DQ26')}")
    if len(db.sync(0)["docs"]) < len(rows):
        fehler.append("Abgleich (sync) liefert weniger Dokumente als übernommen")
    db.schreiben([{"op": "update", "c": "exemplare", "id": "E0:04:01:00:00:00:03:02", "d": {"ort": "WR-A-01", "t": None}}],
                 wer="upgrade", browser=True)                                    # Doppelbelegung auflösen
    db.init()                                                                    # legt den Index jetzt an
    if not db.q("SELECT 1 FROM pg_indexes WHERE schemaname='findus' AND indexname='exemplar_platz_eindeutig'", one=True):
        fehler.append("Index exemplar_platz_eindeutig fehlt nach dem Bereinigen")
    db.con.close()

    schritt("6. Grafana-Dashboards: jede Abfrage gegen diese Daten (findus/grafana/pruefen.py)")
    import importlib.util
    spec = importlib.util.spec_from_file_location("grafana_pruefen", os.path.join(REPO, "findus", "grafana", "pruefen.py"))
    gp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gp)
    gfehler, gzeilen = gp.pruefen(a.dsn)
    fehler += gfehler
    print(f"    {len(gzeilen)} Abfragen, {len(gfehler)} mit Fehler")
    for datei, titel in DASHBOARD_NICHT_LEER:
        if not gfehler and gzeilen.get((datei, titel)) == 0:
            fehler.append(f"Dashboard {datei} · {titel} ist leer, obwohl der Bestand Daten dafür hat")

    if fehler:
        print("\n✗ Upgrade-Prüfung fehlgeschlagen:\n  " + "\n  ".join(fehler))
        sys.exit(1)
    print("\n✓ Upgrade-Prüfung bestanden")


if __name__ == "__main__":
    main()
