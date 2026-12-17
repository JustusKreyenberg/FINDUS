#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FINDUS-Selbsttest gegen eine echte Datenbank – vor allem, um den Server mit PostgreSQL zu prüfen.

    python selbsttest.py                    nimmt FINDUS_TEST_DB aus der .env
    python selbsttest.py --db sqlite:x.db   SQLite (nur zum Vergleich)

Läuft NUR gegen eine Datenbank, deren Name "test" enthält, und leert sie vorher vollständig
(Schema findus wird neu angelegt). Die echten Daten in FINDUS_DB bleiben unberührt.
Prüft: Dokumente schreiben/lesen/abgleichen, Versionskonflikt, Fehler mitten in einer Transaktion,
Verbindungsabbruch (nur PostgreSQL), zwei Prozesse gleichzeitig (Zähler), Benutzer und Anmeldung,
Lagerbeleg-Nummern, Nummerngenerator, Zoller hin und zurück, Importabgleich und Datenqualität, HTTP-API.
"""
import argparse
import http.cookiejar
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import traceback
import urllib.request
from http.server import ThreadingHTTPServer
from urllib.parse import urlparse

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import server  # noqa: E402
import datenqualitaet as dq  # noqa: E402
import windows_betrieb as wb  # noqa: E402

ERGEBNIS = []


def pruefung(name):
    def deko(fn):
        def lauf(*a):
            try:
                fn(*a)
                ERGEBNIS.append((True, name, ""))
                print(f"  ✓ {name}", flush=True)
            except Exception as e:
                ERGEBNIS.append((False, name, f"{type(e).__name__}: {e}"))
                print(f"  ✗ {name}: {type(e).__name__}: {e}", flush=True)
                if os.environ.get("SELBSTTEST_DETAILS"):
                    traceback.print_exc()
        return lauf
    return deko


def soll(bed, text="Bedingung nicht erfüllt"):
    if not bed:
        raise AssertionError(text)


def vorbereiten(url):
    """Testdatenbank leeren und Schema wie im Betrieb aufbauen (Migrationen, dann server.py init)."""
    if url.startswith("postgres"):
        name = urlparse(url).path.lstrip("/")
        if "test" not in name.lower():
            sys.exit(f"Abbruch: Datenbank {name!r} enthält nicht 'test' – der Selbsttest leert die Datenbank.")
        db = server.DB(url)
        db.q("DROP SCHEMA IF EXISTS findus CASCADE")
        db.con.commit()
        psql = wb.pg_bin("psql")
        if psql:
            r = subprocess.run([sys.executable, os.path.join(wb.REPO, "db", "migrate.py"), "findus", "--dsn", url,
                                "--psql", psql], capture_output=True, text=True)
            print("  Migrationen:", "eingespielt" if r.returncode == 0 else f"FEHLER {r.stderr.strip()}")
        else:
            print("  Migrationen: psql nicht gefunden – nur server.py --init")
    else:
        pfad = url.replace("sqlite:", "")
        if os.path.exists(pfad):
            os.remove(pfad)
    db = server.DB(url)
    db.init()
    return db


# ------------------------------------------------------------------ Prüfungen
@pruefung("Dokumente schreiben, lesen, ergänzen, löschen, Abgleich der Geräte")
def p_dokumente(db):
    r = db.schreiben([{"op": "set", "c": "kpw", "id": "10001", "d": {"bez": "Fräser Ø10 – äöüß", "d": 10}},
                      {"op": "set", "c": "exemplare", "id": "E0:01", "d": {"kw": "10001", "aktiv": True}}], wer="test")
    soll(r[0]["v"] == 1)
    db.schreiben([{"op": "update", "c": "kpw", "id": "10001", "d": {"standard": True}}])
    db.schreiben([{"op": "merge", "c": "kpw", "id": "10001", "d": {"d": 12}}])
    d, v = db.hole("kpw", "10001")
    soll(d == {"bez": "Fräser Ø10 – äöüß", "d": 12, "standard": True} and v == 3, f"gelesen: {d}, Version {v}")
    soll(db.finde("exemplare", lambda x: x.get("kw") == "10001") == ["E0:01"])
    s = db.sync(0)
    soll({x["id"] for x in s["docs"]} >= {"10001", "E0:01"} and s["nr"] >= 4)
    db.schreiben([{"op": "delete", "c": "exemplare", "id": "E0:01"}])
    soll(db.hole("exemplare", "E0:01") == (None, None))
    soll(any(x["id"] == "E0:01" and x["d"] is None for x in db.sync(s["nr"])["docs"]), "Löschung nicht im Abgleich")


@pruefung("Versionskonflikt: nichts geschrieben, danach weiter nutzbar")
def p_konflikt(db):
    _, v = db.hole("kpw", "10001")
    try:
        db.schreiben([{"op": "update", "c": "kpw", "id": "10001", "d": {"x": 1}},
                      {"op": "update", "c": "kpw", "id": "10001", "d": {"y": 1}, "ifVersion": v}])
        raise AssertionError("Konflikt nicht erkannt")
    except KeyError:
        pass
    d, v2 = db.hole("kpw", "10001")
    soll("x" not in d and v2 == v, "Teil der Transaktion wurde trotz Konflikt geschrieben")


@pruefung("SQL-Fehler mitten in der Transaktion: Verbindung bleibt nutzbar")
def p_sqlfehler(db):
    with db.lock:
        try:
            db.q("SELECT * FROM {T}gibt_es_nicht")
        except Exception:
            pass                                   # absichtlich: Transaktion steht jetzt auf Fehler
    soll(db.hole("kpw", "10001")[0] is not None)


@pruefung("Verbindungsabbruch zu PostgreSQL: Server verbindet sich neu")
def p_abbruch(db):
    if not db.pg:
        return
    with db.lock:
        try:
            db.q("SELECT pg_terminate_backend(pg_backend_pid())")
        except Exception:
            pass
    soll(db.hole("kpw", "10001")[0] is not None, "nach dem Abbruch kein Zugriff")


@pruefung("Zwei Prozesse gleichzeitig (Server + Import): keine doppelte Änderungsnummer")
def p_parallel(db):
    zweite = server.DB(db.url)
    nrn = []
    def schreiber(d, k):
        for i in range(30):
            d.schreiben([{"op": "set", "c": "buchungen", "id": f"p{k}-{i}", "d": {"ts": server.jetzt(), "typ": "Test"}}])
    t = [threading.Thread(target=schreiber, args=(d, k)) for k, d in ((1, db), (2, zweite))]
    [x.start() for x in t]
    [x.join() for x in t]
    with db.lock:
        rows = db.q("SELECT nr FROM {T}dokument WHERE sammlung='buchungen' AND substr(id, 1, 1) = 'p'", all=True)
        db.con.commit()
    nrn = [r[0] for r in rows]
    soll(len(nrn) == 60 and len(set(nrn)) == 60, f"{len(nrn)} Einträge, {len(set(nrn))} verschiedene Nummern")


@pruefung("Benutzer: anlegen, Anmeldung, Sitzung, Rollen, Passwort ändern")
def p_benutzer(db):
    db.benutzer_anlegen("adm", "Test Admin", "admin", "geheim-123")
    tok = db.login("adm", "geheim-123")
    soll(tok and db.sitzung(tok)["admin"])
    soll(db.login("adm", "falsch") is None)
    db.benutzer_speichern("wr1", "Test Werkzeugraum", ["werkzeugraum", "einrichter"], pw="anfang-123", wer="adm")
    soll([b["rollen"] for b in db.benutzer_liste() if b["kuerzel"] == "wr1"] == [["werkzeugraum", "einrichter"]])
    db.passwort_aendern("wr1", "anfang-123", "neu-12345")
    soll(db.login("wr1", "neu-12345"))
    db.logout(tok)
    soll(db.sitzung(tok) is None)


@pruefung("Lagerbeleg: Belegnummer vom Server, Hänel-Auftrag vorbereitet")
def p_beleg(db):
    r = db.schreiben([{"op": "add", "c": "lagerbelege", "d": {"richtung": "-", "kst": "7044",
                       "pos": [{"art": "100200", "hl": "100200", "menge": 2}]}}], wer="adm")
    b, _ = db.hole("lagerbelege", r[0]["id"])
    soll(b["kennung"].startswith("FINDUS-") and b["status"] == "vorbereitet" and '"100200";"-";2' in b["job"])


@pruefung("Nummerngenerator Rüstkisten")
def p_nummern(db):
    ids = server.nummern_vergeben(db, "kiste", 3, wer="adm")
    soll(len(set(ids)) == 3 and all(db.hole("kisten", i)[0] for i in ids), f"{ids}")


@pruefung("Zoller: Messauftrag schreiben, Ist-Daten zurück, Messwert am Exemplar")
def p_zoller(db):
    uid = "E0:04:01:5A:3C:21:7F:09"
    db.schreiben([{"op": "set", "c": "kpw", "id": "10067", "d": {"bez": "FR-D10", "mess": [{"z": 123.4, "x": 10, "fokus": "21"}]}},
                  {"op": "set", "c": "exemplare", "id": uid, "d": {"kw": "10067", "messen": "offen", "aktiv": True}}])
    ordner = tempfile.mkdtemp()
    try:
        sid = server.zoller_messauftrag(db, ordner, uid)
        soll(sid and os.listdir(ordner), "keine Datei")
        ist = (f'<EinstellSystemIstDaten><KopfDaten><Auftrag GUID="{sid}"/><EinstellSystem HostName="Test"/></KopfDaten>'
               '<WerkzeugDaten><KomplettWerkzeug Id="10067" DuploNr="1"><EinstellSchneiden><EinstellSchneide Nr="1">'
               '<Laenge1 Wert="123.456"/><Quer Wert="5.004"/><Radius Wert="0.5"/></EinstellSchneide></EinstellSchneiden>'
               '</KomplettWerkzeug></WerkzeugDaten></EinstellSystemIstDaten>')
        erg = server.zoller_auswerten(db, ist)
        server.zoller_roh_speichern(db, ist, erg)
        e, _ = db.hole("exemplare", uid)
        soll(erg.startswith("ok") and e["messen"] == "ok" and abs(e["mw"][-1]["x"] - 10.008) < 1e-9, erg)
    finally:
        shutil.rmtree(ordner, ignore_errors=True)


@pruefung("Importabgleich, Änderungsprotokoll, Datenqualität")
def p_datenqualitaet(db):
    k = {str(20000 + i): {"id": str(20000 + i), "bez": "x", "komp": [{"nr": "A"}], "mess": [{"z": 1}]} for i in range(50)}
    w = {"1": {"id": "1", "ident": "DM1", "pos": [{"t": 20000, "kw": "20000"}, {"t": 99, "kw": "99999"}]}}
    e1 = dq.abgleichen(db, {"kpw": k, "werkzeuglisten": w}, "wintool", datei="selbsttest.json")
    soll(e1["status"] == "ok" and e1["zaehler"]["neu"] == 51, dq.bericht(e1))
    k["20001"]["bez"] = "geändert"
    del k["20049"]
    e2 = dq.abgleichen(db, {"kpw": k, "werkzeuglisten": w}, "wintool")
    soll(e2["zaehler"]["geaendert"] == 1 and e2["zaehler"]["entfallen"] == 1, dq.bericht(e2))
    aend = dq.lauf_aenderungen(db, e2["lauf"])
    soll(any(a["art"] == "geaendert" and a["felder"][0]["feld"] == "bez" for a in aend), f"{aend}")
    offen = dq.pruefen(db)
    soll(offen.get("DQ01") == 1, f"Befunde: {offen}")
    soll(dq.uebersicht(db)["befunde_gesamt"] == sum(offen.values()))


def freier_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pruefung("HTTP-API: Anmeldung, Abgleich, Schreiben, Datenqualität")
def p_http(db):
    server.H.db = db
    port = freier_port()
    srv = ThreadingHTTPServer(("127.0.0.1", port), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        basis = f"http://127.0.0.1:{port}"
        def anfrage(pfad, daten=None):
            req = urllib.request.Request(basis + pfad, data=json.dumps(daten).encode() if daten is not None else None,
                                         headers={"Content-Type": "application/json"})
            with op.open(req, timeout=20) as r:
                return json.loads(r.read() or b"null")
        soll(anfrage("/api/login", {"kuerzel": "adm", "passwort": "geheim-123"})["admin"])
        soll(len(anfrage("/api/sync?since=0")["docs"]) > 0)
        res = anfrage("/api/write", {"ops": [{"op": "set", "c": "kpw", "id": "30001", "d": {"bez": "über HTTP"}}]})
        soll(res["res"][0]["v"] == 1)
        soll(len(anfrage("/api/datenqualitaet")["regeln"]) == len(dq.REGELN))
        soll(anfrage("/api/datenqualitaet/pruefen", {}).get("offen") is not None)
    finally:
        srv.shutdown()
        srv.server_close()


def main():
    wb.env_lesen()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.environ.get("FINDUS_TEST_DB"),
                    help="Testdatenbank (Standard: FINDUS_TEST_DB aus der .env)")
    a = ap.parse_args()
    if not a.db:
        sys.exit("Keine Testdatenbank: FINDUS_TEST_DB in der .env fehlt (windows\\1_postgres_einrichten.bat legt sie an).")
    print(f"FINDUS-Selbsttest gegen {'PostgreSQL ' + a.db.rsplit('@', 1)[-1] if a.db.startswith('postgres') else a.db}")
    db = vorbereiten(a.db)
    for p in (p_dokumente, p_konflikt, p_sqlfehler, p_abbruch, p_parallel, p_benutzer, p_beleg, p_nummern,
              p_zoller, p_datenqualitaet, p_http):
        p(db)
    fehler = [e for e in ERGEBNIS if not e[0]]
    print(f"\n{len(ERGEBNIS) - len(fehler)} von {len(ERGEBNIS)} Prüfungen bestanden.")
    if fehler:
        print("Bitte die Zeilen mit ✗ an Claude geben (enthalten keine Zugangsdaten).")
    sys.exit(1 if fehler else 0)


if __name__ == "__main__":
    main()
