#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FINDUS-Server – eigenständiger Betrieb ohne Claude.

Ein Prozess liefert:
  /                 die FINDUS-Oberfläche (static/index.html)
  /api/login        Anmeldung (Kürzel + Passwort), Sitzung per Cookie
  /api/me, /api/logout, /api/profiles
  /api/benutzer     Benutzer und Rollen (GET Liste, POST anlegen/ändern; nur Admin)
  /api/passwort     eigenes Passwort ändern
  /api/sync?since=N geänderte Dokumente seit Änderungsnummer N (die Oberfläche fragt alle 2 s)
  /api/write        Schreibvorgänge (set / update / add / delete), alle oder keiner
  /api/zoller       eingerichtete Zoller; POST /api/zoller/einmessen {uid, geraet[, neu]} – Messauftrag beim Scan am Zoller
  /api/ncprogramm?nr=AJ00033   Programmstände (interner Index), Werkzeugliste, Prüfbericht, Index je Maschine
  POST /api/ncprogramm/ablegen?datei=…[&maschine=7044][&nr=…]  NC-Datei als Body (Programmierer; Einrichter nur mit maschine=)
  POST /api/ncprogramm/uebertragen {nr, maschine[, index]}       Programmstand an einer Maschine vermerken
  /api/datenqualitaet   Regelkatalog, offene Befunde, letzte Importläufe; POST …/pruefen prüft sofort
  /api/importlauf?nr=N  Änderungen eines Importlaufs
  /api/scan?code=   gescannten Code auflösen (Chip, Rüstkiste, Ort, Maschine, RFID-Kennung)
  POST /api/nummern {kreis, anzahl}  Nummerngenerator (Rüstkisten RK-00001 …, KPW-Nummern)
  POST /api/bewegen {was, nach}      Chip → Kiste/Ort, Kiste → Ort/Maschine (Kiste nimmt ihren Inhalt mit)
  POST /api/kiste/binden {kiste, abk, ag, m}, /api/kiste/freigeben {kiste}, /api/kennung {id, kennung}
  /api/etiketten.pdf?art=kiste|ort|vorrichtung|maschine&ids=…&format=L4776&start=1   Etiketten (QR + Klartext) auf Avery-Bögen
  POST /api/foto {artikel, ag, abk, m, vorrichtung, tags, notiz, bild, vorschau}  Rüstfoto oder Hinweis ablegen (fotos.py)
  POST /api/foto/aendern {id, tags|notiz|haupt|status}    Foto pflegen (Einrichter, Admin)
  /api/foto/F-000001.jpg[?k=1]   Bild bzw. Vorschaubild (angemeldet)
  POST /api/vorrichtung {artnr, bez, ort}   Vorrichtung anlegen (QR FINDUS:VR:<Artikelnr>)
  /app/version.json, /app/findus.apk   App-Update für Android (ohne Anmeldung), Quelle --app-ordner
  /CM3Core.Adapters.SettingDevice.Receiver/api/v1/toolMeasurementResult
                    Messergebnisse vom Zoller (gleicher Pfad wie bei ValueFacturing)
Zoller außerdem über Ordner: --zoller-ein ORDNER / --zoller-aus [KST=]ORDNER, je Zoller einmal
(oder FINDUS_ZOLLER_EIN / FINDUS_ZOLLER_AUS, mehrere mit ; getrennt).

Daten: PostgreSQL (Produktion, Paket psycopg) oder SQLite (nur zum Ausprobieren).
Nur Standardbibliothek + psycopg.

Beispiele:
  python server.py --db "postgresql://findus:***@localhost/findus" --init
  python server.py --db ... --benutzer-anlegen jukr "Name" admin
  python server.py --db ... --import daten.json
  python server.py --db ... --import wintool.json --quelle wintool [--probe]
  python server.py --db ... --pruefen
  python server.py --db ... --port 8080
"""
import argparse, copy, hashlib, hmac, http.cookies, json, os, re, secrets, sys, threading, time
import xml.etree.ElementTree as ET
import etiketten
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datenqualitaet as dq  # noqa: E402  (Importabgleich, Regelkatalog, Befunde)
import ncprogramm  # noqa: E402  (NC-Programme ablegen, Werkzeugliste, interner Index je Maschine)
import fotos  # noqa: E402  (Rüstfotos und Hinweise zu Artikel/AG, Maschine, Vorrichtung)
import ruestplan  # noqa: E402  (Rüstpläne je Artikel + Zeichnungsindex + Maschine, interner Index)
import ersatz  # noqa: E402  (Ersatzanforderung bei Bruch/Verschleiß, Arbeitsliste Werkzeugraum, Push)

HIER = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(HIER, "static")
SAMMLUNGEN = {"kpw", "auftraege", "exemplare", "aufnahmen", "verbrauch", "buchungen", "montagen",
              "werkzeuglisten", "ncmaschinen", "komponenten", "lagerbelege", "messauftraege",
              "orte", "kisten", "einsaetze", "rueckmeldungen", "preise", "ncprogramme",
              "fotos", "vorrichtungen", "uebertragungen", "anforderungen", "ruestplaene"}
NUR_SERVER = {"einsaetze",    # schreibt nur der Server selbst (Einsatz öffnen/schließen beim Ortswechsel)
              "ncprogramme",  # nur über ncprogramm.py / /api/ncprogramm (interner Index darf nicht von Hand springen)
              "fotos",        # nur über fotos.py / /api/foto (Bilddatei und Angaben gehören zusammen)
              "uebertragungen",  # Zeilen für die Werkzeugtabelle der Steuerung, entstehen beim Ein-/Ausbau
              "anforderungen",   # Ersatzanforderungen nur über ersatz.py / /api/ersatz (Status mit Zeitstempeln)
              "ruestplaene"}     # nur über ruestplan.py (Import aus Excel, interner Index, führend excel/findus)
SITZUNG_H = 12  # Stunden
UID_RE = re.compile(r"E0(?::?[0-9A-Fa-f]{2}){7}")

def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


# ------------------------------------------------------------------ Datenbank
# ------------------------------------------------------------------ Rollen (docs/ROLLEN.md)
# Eine Person kann mehrere Rollen haben; gespeichert kommagetrennt in benutzer.rolle.
# Wert: (Anzeigename, darf buchen, kurze Beschreibung). Feinere Rechte je Funktion folgen später.
ROLLEN = {
    "admin": ("Administrator / IT", True, "Benutzer und Rollen verwalten; darf alles"),
    "werkzeugraum": ("Werkzeugraum", True, "Montieren, Einmessen, Bereitstellen, Rückgabe; Ausnahmen Stufe 1"),
    "programmierer": ("Programmierer", True, "Legt KPW an, Programme; Ausnahmen Stufe 2"),
    "einrichter": ("Einrichter", True, "Rüsten, Ein- und Ausbau an der Maschine"),
    "bediener": ("Bediener", True, "Verbrauch buchen, Ausbau, Meldungen"),
    "meister": ("Meister / Fertigungsleitung", True, "Prioritäten, Personaleinsatz, Alarme"),
    "lager": ("Lager / Einkauf", True, "Bestand, Bestellvorschläge, Inventur"),
    "qs": ("QS / Messraum", True, "Prüfmittel, Messtaster, Erstteil"),
    "instandhaltung": ("Instandhaltung", True, "Störungen und Wartung"),
    "controller": ("Controlling", False, "Nur lesen; Auswertungen nur zusammengefasst, nie je Person"),
    "lesen": ("Nur lesen", False, "Nur ansehen, nichts buchen"),
}
ROLLEN_ALT = {"maschine": ["einrichter", "bediener"]}   # alte Rolle bis 13.12.2026


def rollen_lesen(text):
    """'werkzeugraum,admin' → ['admin','werkzeugraum'] (Reihenfolge wie ROLLEN, Unbekanntes fällt weg)."""
    roh = text if isinstance(text, (list, tuple)) else str(text or "").split(",")
    menge = set()
    for r in (str(x).strip().lower() for x in roh):
        menge.update(ROLLEN_ALT.get(r, [r]))
    return [r for r in ROLLEN if r in menge]


def rollen_pruefen(rollen):
    roh = rollen if isinstance(rollen, (list, tuple)) else str(rollen or "").split(",")
    roh = [str(x).strip().lower() for x in roh if str(x).strip()]
    falsch = [r for r in roh if r not in ROLLEN and r not in ROLLEN_ALT]
    if falsch:
        raise ValueError("Unbekannte Rolle: " + ", ".join(falsch) + " (erlaubt: " + ", ".join(ROLLEN) + ")")
    r = rollen_lesen(roh)
    if not r:
        raise ValueError("Mindestens eine Rolle wählen")
    return r


class DB:
    """Dünne Schicht über psycopg (PostgreSQL) oder sqlite3 (Test)."""

    def __init__(self, url):
        self.lock = threading.Lock()      # ein Schreiber zur Zeit – reicht für < 100 Nutzer
        self._wl = None                   # Index NC-Programm -> Werkzeugliste
        self.pg = url.startswith("postgres")
        self.url = url
        if self.pg:
            import psycopg
            self.con = psycopg.connect(url, autocommit=False)
            self.ph = "%s"
            self.T = "findus."
        else:
            import sqlite3
            self.con = sqlite3.connect(url.replace("sqlite:", "") or "findus.db", check_same_thread=False)
            self.ph = "?"
            self.T = ""

    def _pg_bereit(self):
        """Dauerbetrieb: PostgreSQL kann neu starten (Windows-Update, Wartung) oder eine Abfrage kann scheitern.
        Abgebrochene Verbindung → neu verbinden; Transaktion im Fehlerzustand → zurücksetzen.
        Läuft nur zu Beginn einer Abfrage; eine laufende Transaktion, deren Verbindung abreißt, scheitert vorher selbst."""
        import psycopg
        if self.con.closed or self.con.broken:
            sys.stderr.write(f"{jetzt()} PostgreSQL-Verbindung verloren – verbinde neu\n")
            self.con = psycopg.connect(self.url, autocommit=False)
        elif self.con.info.transaction_status == psycopg.pq.TransactionStatus.INERROR:
            self.con.rollback()

    def q(self, sql, args=(), one=False, all=False):
        sql = sql.replace("{T}", self.T).replace("{J}", "jsonb" if self.pg else "text").replace("?", self.ph)
        if self.pg:
            self._pg_bereit()
        cur = self.con.cursor()
        cur.execute(sql, args)
        if one:
            return cur.fetchone()
        if all:
            return cur.fetchall()
        return cur

    def init(self):
        with self.lock:
            if self.pg:
                self.q("CREATE SCHEMA IF NOT EXISTS findus")
            self._spalten_umbenennen()
            js = "jsonb" if self.pg else "text"
            self.q(f"""CREATE TABLE IF NOT EXISTS {{T}}dokument(
                sammlung text NOT NULL, id text NOT NULL, daten {js} NOT NULL,
                version integer NOT NULL DEFAULT 1, nr bigint NOT NULL,
                ist_geloescht boolean NOT NULL DEFAULT false, geaendert_am text NOT NULL,
                PRIMARY KEY (sammlung, id))""")
            self.q("CREATE INDEX IF NOT EXISTS dokument_nr ON {T}dokument(nr)")
            self.q("""CREATE TABLE IF NOT EXISTS {T}zaehler(name text PRIMARY KEY, wert bigint NOT NULL)""")
            self.q("""CREATE TABLE IF NOT EXISTS {T}benutzer(
                kuerzel text PRIMARY KEY, name text NOT NULL, rolle text NOT NULL,
                passwort_hash text NOT NULL, ist_aktiv boolean NOT NULL DEFAULT true)""")
            self.q("""CREATE TABLE IF NOT EXISTS {T}sitzung(
                token text PRIMARY KEY, benutzer_kuerzel text NOT NULL, gueltig_bis_unix double precision NOT NULL)""")
            self.q(f"""CREATE TABLE IF NOT EXISTS {{T}}zoller_roh(
                nr {"bigserial" if self.pg else "integer"} PRIMARY KEY, eingegangen_am text NOT NULL,
                inhalt text NOT NULL, ergebnis text)""")
            # Importläufe und Datenqualität (Migration 0004, Logik in datenqualitaet.py)
            self.q(f"""CREATE TABLE IF NOT EXISTS {{T}}importlauf(
                nr {"bigserial" if self.pg else "integer"} PRIMARY KEY, quelle text NOT NULL, datei text,
                beginn_am text NOT NULL, ende_am text, status text NOT NULL,
                anzahl_neu integer NOT NULL DEFAULT 0, anzahl_geaendert integer NOT NULL DEFAULT 0,
                anzahl_unveraendert integer NOT NULL DEFAULT 0, anzahl_entfallen integer NOT NULL DEFAULT 0,
                anzahl_wieder_da integer NOT NULL DEFAULT 0, anzahl_abgelehnt integer NOT NULL DEFAULT 0, meldung text)""")
            self.q(f"""CREATE TABLE IF NOT EXISTS {{T}}importaenderung(
                importlauf_nr bigint NOT NULL, sammlung text NOT NULL, dokument_id text NOT NULL,
                aenderungsart text NOT NULL, felder {js},
                PRIMARY KEY (importlauf_nr, sammlung, dokument_id))""")
            self.q("""CREATE TABLE IF NOT EXISTS {T}befund(
                regel text NOT NULL, sammlung text NOT NULL, dokument_id text NOT NULL, schwere text NOT NULL,
                text text NOT NULL, erstmals_am text NOT NULL, zuletzt_am text NOT NULL, erledigt_am text,
                PRIMARY KEY (regel, sammlung, dokument_id))""")
            if not self.q("SELECT wert FROM {T}zaehler WHERE name='nr'", one=True):
                self.q("INSERT INTO {T}zaehler(name,wert) VALUES('nr',0)")
            self.con.commit()
            self._platz_index()

    # Feldnamen nach der Konvention (ontologie/quelle.py, Regel_Feldbenennung). Alte Datenbanken – SQLite des
    # Prototyps, PostgreSQL ohne Migration 0009 – werden beim Start umgestellt; dieselbe Liste steht in 0009.
    UMBENENNUNG = {
        "dokument": {"geloescht": "ist_geloescht", "geaendert": "geaendert_am"},
        "benutzer": {"pw": "passwort_hash", "aktiv": "ist_aktiv"},
        "sitzung": {"kuerzel": "benutzer_kuerzel", "bis": "gueltig_bis_unix"},
        "zoller_roh": {"eingang": "eingegangen_am"},
        "zoller_datei": {"name": "datei", "mtime": "geaendert_unix"},
        "importlauf": {"start": "beginn_am", "ende": "ende_am", "neu": "anzahl_neu", "geaendert": "anzahl_geaendert",
                       "unveraendert": "anzahl_unveraendert", "entfallen": "anzahl_entfallen",
                       "wieder_da": "anzahl_wieder_da", "abgelehnt": "anzahl_abgelehnt"},
        "importaenderung": {"lauf": "importlauf_nr", "id": "dokument_id", "art": "aenderungsart"},
        "befund": {"id": "dokument_id", "erstmals": "erstmals_am", "zuletzt": "zuletzt_am", "erledigt": "erledigt_am"},
    }

    def spalten(self, tabelle):
        """Spaltennamen einer Tabelle im Schema findus (PostgreSQL) bzw. der SQLite-Datei; leer, wenn es sie nicht gibt."""
        if self.pg:
            return [r[0] for r in self.q("SELECT column_name FROM information_schema.columns WHERE table_schema='findus' "
                                         "AND table_name=? ORDER BY ordinal_position", (tabelle,), all=True)]
        return [r[1] for r in self.q(f"PRAGMA table_info({tabelle})", all=True)]

    def _spalten_umbenennen(self):
        for t, m in self.UMBENENNUNG.items():
            da = set(self.spalten(t))
            for alt, neu in m.items():
                if alt in da and neu not in da:
                    self.q(f"ALTER TABLE {{T}}{t} RENAME COLUMN {alt} TO {neu}")
        self.con.commit()

    PLATZ_INDEX_PG = ("CREATE UNIQUE INDEX IF NOT EXISTS exemplar_platz_eindeutig ON findus.dokument "
                      "((daten->>'ort'), (COALESCE(daten->>'magazin','1')), (daten->>'t')) "
                      "WHERE sammlung='exemplare' AND NOT ist_geloescht AND (daten->>'ort') ~ '^[0-9]{3,6}$' "
                      "AND COALESCE(daten->>'aktiv','true')<>'false' AND COALESCE(daten->>'t','')<>'' "
                      "AND COALESCE(daten->>'altbestand','false')<>'true'")
    PLATZ_INDEX_SQLITE = ("CREATE UNIQUE INDEX IF NOT EXISTS exemplar_platz_eindeutig ON dokument("
                          "CAST(json_extract(daten,'$.ort') AS TEXT), CAST(COALESCE(json_extract(daten,'$.magazin'),'1') AS TEXT), "
                          "CAST(json_extract(daten,'$.t') AS TEXT)) "
                          "WHERE sammlung='exemplare' AND NOT ist_geloescht "
                          "AND length(CAST(json_extract(daten,'$.ort') AS TEXT)) BETWEEN 3 AND 6 "
                          "AND CAST(json_extract(daten,'$.ort') AS TEXT) NOT GLOB '*[^0-9]*' "
                          "AND COALESCE(json_extract(daten,'$.aktiv'),1)<>0 "
                          "AND COALESCE(CAST(json_extract(daten,'$.t') AS TEXT),'')<>'' "
                          "AND COALESCE(json_extract(daten,'$.altbestand'),0)<>1")

    def _platz_index(self):
        """Eindeutiger Index „ein Platz je Maschine und Magazin“ (Migration 0008). Liegen schon doppelt belegte
        Plätze in der Datenbank, wird er nicht angelegt; die Datenqualität meldet sie dann als DQ26."""
        try:
            self.q(self.PLATZ_INDEX_PG if self.pg else self.PLATZ_INDEX_SQLITE)
            self.con.commit()
        except Exception as e:                 # doppelte Plätze im Bestand: erst bereinigen (DQ26)
            self.con.rollback()
            sys.stderr.write(f"{jetzt()} Index exemplar_platz_eindeutig nicht angelegt (doppelt belegte Plätze, siehe DQ26): {e}\n")

    def naechster_zaehler(self, name):
        if not self.q("SELECT wert FROM {T}zaehler WHERE name=?", (name,), one=True):
            self.q("INSERT INTO {T}zaehler(name,wert) VALUES(?,0)", (name,))
        self.q("UPDATE {T}zaehler SET wert=wert+1 WHERE name=?", (name,))
        return self.q("SELECT wert FROM {T}zaehler WHERE name=?", (name,), one=True)[0]

    def naechste_nr(self):
        self.q("UPDATE {T}zaehler SET wert=wert+1 WHERE name='nr'")
        return self.q("SELECT wert FROM {T}zaehler WHERE name='nr'", one=True)[0]

    @staticmethod
    def lade(x):
        """JSON aus der Datenbank → eigenes dict. PostgreSQL liefert jsonb schon als dict; ohne Kopie wären alter
        und neuer Stand in schreiben() dasselbe Objekt, und Ein-/Ausbau würden nicht erkannt (Einsatz bliebe offen)."""
        return copy.deepcopy(x) if isinstance(x, dict) else json.loads(x)

    def dump(self, d):
        return json.dumps(d, ensure_ascii=False) if not self.pg else json.dumps(d, ensure_ascii=False)

    # --- Dokumente
    def sync(self, seit, nur=None, limit_buchungen=500):
        with self.lock:
            stand = self.q("SELECT wert FROM {T}zaehler WHERE name='nr'", one=True)[0]
            rows = self.q("SELECT sammlung,id,daten,version,ist_geloescht FROM {T}dokument WHERE nr>? ORDER BY nr",
                          (seit,), all=True)
            self.con.commit()
        docs = [{"c": r[0], "id": r[1], "d": None if r[4] else self.lade(r[2]), "v": r[3]} for r in rows
                if not nur or r[0] in nur]
        if seit == 0:  # Erstabruf: Journal auf die letzten Einträge begrenzen
            b = [x for x in docs if x["c"] == "buchungen" and x["d"]]
            b.sort(key=lambda x: x["d"].get("ts", ""), reverse=True)
            keep = {x["id"] for x in b[:limit_buchungen]}
            docs = [x for x in docs if x["c"] != "buchungen" or x["id"] in keep]
            docs = [x for x in docs if x["d"] is not None]
        return {"nr": stand, "docs": docs}

    def schreiben(self, ops, wer="", intern=False, browser=False):
        """Alle Operationen in einer Transaktion. Fehler → nichts geschrieben.
        intern=True: Aufruf aus dem Server selbst (z. B. Nummerngenerator), nicht vom Browser.
        browser=True: Aufruf über /api/write. Dann darf kein Exemplar auf eine Maschine wechseln – eingebaut
        wird nur per Scan an der Maschine (/api/einbau, Regel_EinbauScan), sonst fehlen Platz-, Auftrags- und Messprüfung.
        Importe (wer = "import" bzw. "import:<quelle>") legen Werkzeuge an Maschinen als Altbestand an:
        Einsatz ja, Zeile für die Werkzeugtabelle nur mit Status "altbestand" (wird nie in die Steuerung geschrieben)."""
        res = []
        ist_import = wer == "import" or str(wer).startswith("import:")
        warte, aussen = list(ops), len(ops)   # hinten angehängt: Folge-Operationen des Servers (Einsätze)
        with self.lock:
            try:
                pos = 0
                while pos < len(warte):
                    op, eigen = warte[pos], pos >= aussen
                    pos += 1
                    c, art = op.get("c"), op.get("op")
                    if c not in SAMMLUNGEN:
                        raise ValueError(f"unbekannte Sammlung {c!r}")
                    if c in NUR_SERVER and not (eigen or intern):
                        raise ValueError(f"{c} schreibt nur der Server (Einsätze beim Ein- und Ausbau, NC-Programme beim Ablegen)")
                    i = op.get("id") or secrets.token_hex(10)
                    if not isinstance(i, str) or len(i) > 200:
                        raise ValueError("ungültige id")
                    row = self.q("SELECT daten,version,ist_geloescht FROM {T}dokument WHERE sammlung=? AND id=?"
                                 + (" FOR UPDATE" if self.pg else ""), (c, i), one=True)
                    vorh = row is not None and not row[2]
                    if "ifVersion" in op and (not vorh or row[1] != op["ifVersion"]):
                        raise KeyError(f"{c}/{i} wurde inzwischen geändert")
                    if art in ("set", "add"):
                        daten = op.get("d") or {}
                    elif art == "merge":
                        # Import ergänzen: vorhandene Felder (Fortschritt, Werkzeugliste) bleiben, neue Werte überschreiben
                        daten = self.lade(row[0]) if vorh else {}
                        daten.update(op.get("d") or {})
                    elif art == "update":
                        if not vorh:
                            raise KeyError(f"{c}/{i} gibt es nicht")
                        daten = self.lade(row[0])
                        for k, v in (op.get("d") or {}).items():
                            if isinstance(v, dict) and v.get("__delete__"):
                                daten.pop(k, None)
                            else:
                                daten[k] = v
                    elif art == "delete":
                        daten = None
                    else:
                        raise ValueError(f"unbekannte Operation {art!r}")
                    if c in ("werkzeuglisten", "ncprogramme"):
                        self._wl = None
                    if c == "kisten" and art in ("set", "add", "merge") and not intern:
                        raise ValueError("Rüstkisten nur über den Nummerngenerator anlegen")
                    if c == "vorrichtungen" and art in ("set", "add", "merge") and not intern:
                        raise ValueError("Vorrichtungen nur über „Vorrichtung anlegen“ (/api/vorrichtung)")
                    if c == "orte":
                        self._ort_pruefen(i, daten)
                    if c == "buchungen" and daten is not None and art == "add":
                        daten["wer"] = wer  # nie dem Browser glauben
                    if c == "lagerbelege" and daten is not None and art == "add":
                        # Belegnummer vergibt nur der Server (fortlaufend, keine Doppelvergabe)
                        n = self.naechster_zaehler("beleg")
                        praefix = wer.upper() if BELEG_KENNUNG == "benutzer" and wer else "FINDUS"
                        daten["kennung"] = f"{praefix}-{n:05d}"
                        daten["wer"] = wer
                        daten["status"] = "vorbereitet"
                        daten["job"] = haenel_job(daten)
                        daten["prodat"] = prodat_lagerabgang(daten)
                    if c == "aufnahmen" and daten is not None and not (eigen or intern or wer == "import"):
                        # Zähler und Wartungen führt nur der Server – der Browser kann sie nicht überschreiben
                        alt_a = self.lade(row[0]) if vorh else {}
                        for f in ("zyklen", "wartungen"):
                            if f in alt_a:
                                daten[f] = alt_a[f]
                            else:
                                daten.pop(f, None)
                    if c == "exemplare":
                        alt_e = self.lade(row[0]) if vorh else None
                        if daten is not None:
                            a_ort, n_ort = str((alt_e or {}).get("ort") or ""), str(daten.get("ort") or "")
                            auf_maschine = daten.get("aktiv", True) is not False and ist_maschine(n_ort)
                            if browser and not eigen and auf_maschine and n_ort != a_ort:
                                raise ValueError(f"Einbau in #{n_ort} nur per Scan an der Maschine (Chip + Maschinen-QR): "
                                                 "dort prüft FINDUS Platz, Auftrag und Messung")
                            if ist_import and auf_maschine:
                                daten["altbestand"] = True       # Altbestand: Platz nicht geprüft, nichts an die Steuerung
                            elif not ist_import and (not auf_maschine or n_ort != a_ort):
                                daten.pop("altbestand", None)
                            self._platz_pruefen(i, daten)
                        warte += self._einsatz_folgen(i, alt_e, daten, altbestand=ist_import)
                        warte += self._zyklus_folgen(i, alt_e, daten)
                    if c in ("exemplare", "kisten") and daten is not None:
                        ort_trennen(daten)
                    nr = self.naechste_nr()
                    ver = (row[1] + 1) if row else 1
                    js = self.dump(daten if daten is not None else {})
                    if row:
                        self.q("UPDATE {T}dokument SET daten=CAST(? AS {J}),version=?,nr=?,ist_geloescht=?,geaendert_am=? WHERE sammlung=? AND id=?",
                               (js, ver, nr, daten is None, jetzt(), c, i))
                    else:
                        self.q("INSERT INTO {T}dokument(sammlung,id,daten,version,nr,ist_geloescht,geaendert_am) VALUES(?,?,CAST(? AS {J}),?,?,?,?)",
                               (c, i, js, ver, nr, daten is None, jetzt()))
                    if not eigen:
                        res.append({"id": i, "v": ver})
                self.con.commit()
            except Exception:
                self.con.rollback()
                raise
        return res

    # --- Auf- und Abbauten je Aufnahme (Ontologie: Spannzyklus). Läuft innerhalb von schreiben() (Sperre gehalten).
    def _zyklus_folgen(self, uid, alt, neu):
        """Aufnahme leer → Werkzeug aufgebaut = Aufbau; aufgebaut → zerlegt/gelöscht = Abbau.
        Das Exemplar trägt die UID der Aufnahme (Chip fest an der Aufnahme). Ohne Aufnahme-Dokument wird nichts gezählt."""
        war = alt is not None and alt.get("aktiv", True) is not False
        ist = neu is not None and neu.get("aktiv", True) is not False
        if war == ist:
            return []
        r = self.q("SELECT daten FROM {T}dokument WHERE sammlung='aufnahmen' AND id=? AND NOT ist_geloescht", (uid,), one=True)
        if not r:
            return []
        a, ts = self.lade(r[0]), jetzt()
        z = dict(a.get("zyklen") or {})
        if "aufbau" not in z:              # erster Zähler: Altbestand aus den archivierten Montagen nachzählen
            jetzt_auf = (alt or {}).get("zusammengebaut")
            n = sum(1 for (d,) in self.q("SELECT daten FROM {T}dokument WHERE sammlung='montagen' AND NOT ist_geloescht", all=True)
                    if (lambda m: m.get("uid") == uid and not (war and jetzt_auf and m.get("zusammengebaut") == jetzt_auf))(self.lade(d)))
            z = {"aufbau": n + (1 if war else 0), "abbau": n, "seit_wartung": n + (1 if war else 0), "nachgezaehlt": n > 0 or war}
        if ist:
            z["aufbau"] = z.get("aufbau", 0) + 1
            z["seit_wartung"] = z.get("seit_wartung", 0) + 1
            z["letzter_aufbau"] = ts
        else:
            z["abbau"] = z.get("abbau", 0) + 1
            z["letzter_abbau"] = ts
        return [{"op": "update", "c": "aufnahmen", "id": uid, "d": {"zyklen": z}}]

    # --- Einsätze (Ontologie: Einsatz). Läuft innerhalb von schreiben() (Sperre gehalten).
    def _platz_pruefen(self, uid, e):
        """Ein Platz (T) je Maschine und Magazin ist höchstens einmal belegt (Regel_PlatzEindeutig).
        Gilt für jeden Schreibweg außer Altbestand aus dem Import; die Datenbank sichert es zusätzlich mit dem
        eindeutigen Index exemplar_platz_eindeutig ab (Migration 0008). Läuft innerhalb von schreiben()."""
        m, t = str(e.get("ort") or ""), str(e.get("t") if e.get("t") is not None else "").strip()
        if e.get("aktiv", True) is False or not ist_maschine(m) or not t or e.get("altbestand"):
            return
        mag = str(e.get("magazin") or "1")
        ort = "daten->>'ort'" if self.pg else "CAST(json_extract(daten,'$.ort') AS TEXT)"
        for j, d in self.q("SELECT id,daten FROM {T}dokument WHERE sammlung='exemplare' AND NOT ist_geloescht AND id<>? AND "
                           + ort + "=?", (uid, m), all=True):
            d = self.lade(d)
            if (d.get("aktiv", True) is not False and not d.get("altbestand") and str(d.get("magazin") or "1") == mag
                    and str(d.get("t") if d.get("t") is not None else "").strip() == t):
                raise ValueError(f"Platz T{t} an #{m}{' Magazin ' + mag if mag != '1' else ''} ist schon belegt "
                                 f"(KPW {d.get('kw')}, Chip …{str(j)[-5:]}) – anderen Platz wählen oder erst ausbauen")

    def _einsatz_folgen(self, uid, alt, neu, altbestand=False):
        """Ortswechsel eines Exemplars → Einsatz schließen und/oder öffnen. Ändert neu (Exemplar) mit.
        Ein Einsatz beginnt, wenn das Exemplar auf eine Maschine kommt, und endet, sobald es sie verlässt
        (andere Maschine, Lager, Rüstkiste, zerlegt, gelöscht). Personen werden nicht gespeichert."""
        ops, ts = [], jetzt()
        a_ort = str((alt or {}).get("ort") or "")
        aktiv = neu is not None and neu.get("aktiv", True) is not False
        n_ort = str(neu.get("ort") or "") if aktiv else ""
        abk = ag = None
        if neu is not None:                       # Auftragsbezug ist nur ein Hinweis für den Einsatz, kein Exemplarfeld
            abk, ag = neu.pop("abk", None), neu.pop("ag", None)
        offen = (alt or {}).get("einsatz")
        if offen and (n_ort != a_ort or not aktiv):
            letzte = ((neu or alt).get("mw") or [{}])[-1]
            schluss = {"bis": ts, "st_bis": (neu or alt).get("st"), "ziel": n_ort or ("zerlegt" if neu is not None else "gelöscht")}
            if str(letzte.get("q", "")).startswith("Ausbau"):
                schluss.update(vz=letzte.get("vz"), vx=letzte.get("vx"), zustand=letzte.get("zustand"))
            ops.append({"op": "update", "c": "einsaetze", "id": offen, "d": schluss})
            if ist_maschine(a_ort):
                ops.append(self._uebertragung(a_ort, uid, alt, "ausbau", ts, altbestand))
            if neu is not None:
                neu["einsatz"] = None
            offen = None
        if offen and neu is not None and "einsatz" not in neu:   # "set" ohne das Feld: Verweis behalten
            neu["einsatz"] = offen
        if neu is not None and ist_maschine(n_ort) and (n_ort != a_ort or not offen):
            if abk in (None, ""):
                abk, ag, soll = self._auftrag_fuer(n_ort, neu.get("kw"))
            else:
                soll = self._auftrag_fuer(n_ort, neu.get("kw"), abk, ag)[2]
            i = f"{self.naechster_zaehler('einsatz'):07d}"
            ops.append({"op": "set", "c": "einsaetze", "id": i, "d": {
                "id": i, "uid": uid, "kw": str(neu.get("kw") or ""), "m": n_ort, "t": neu.get("t"),
                "abk": str(abk) if abk not in (None, "") else None, "ag": str(ag) if ag not in (None, "") else None,
                "von": ts, "bis": None, "st_von": neu.get("st"), "standzeit_soll_min": soll,
                **({"altbestand": True} if altbestand else {})}})
            neu["einsatz"] = i
            ops.append(self._uebertragung(n_ort, uid, neu, "einbau", ts, altbestand))
        return ops

    def _uebertragung(self, m, uid, e, art, ts, altbestand=False):
        """Zeile für die Werkzeugtabelle der Steuerung (Name = KPW, Länge/Radius aus der letzten Messung).
        Status 'vorbereitet': geschrieben wird erst mit der Maschinenanbindung (LSV2/OPC UA, Bereich 7).
        Status 'altbestand': aus einem Import; steht schon so in der Steuerung und wird nie geschrieben."""
        letzte = ((e or {}).get("mw") or [{}])[-1]
        e = e or {}
        zeile = {"T": e.get("t"), "NAME": str(e.get("kw") or ""), "MAGAZIN": str(e.get("magazin") or "1")}
        if e.get("duplo"):                    # Schwesterwerkzeug: gleicher Name, Ersatz für den Platz ersatz_fuer (Heidenhain RT, Siemens Duplo)
            zeile.update(DUPLO=e.get("duplo"), ERSATZ_FUER=e.get("ersatz_fuer"))
        if art == "einbau":
            zeile.update(L=letzte.get("z"), R=letzte.get("r"), DL=letzte.get("vz") or 0, DR=letzte.get("vx") or 0)
        i = f"{self.naechster_zaehler('uebertragung'):07d}"
        return {"op": "set", "c": "uebertragungen", "id": i, "d": {
            "id": i, "ts": ts, "m": m, "uid": uid, "kw": zeile["NAME"], "art": art,
            "status": "altbestand" if altbestand else "vorbereitet", "zeile": zeile}}

    def _auftrag_fuer(self, m, kw, abk=None, ag=None):
        """(ABK, AG, Soll-Standzeit min) des Auftrags an Maschine m, der dieses KPW braucht.
        Mit abk/ag nur die Soll-Standzeit dazu. Ohne Treffer (None, None, None)."""
        treffer = []
        for (d,) in self.q("SELECT daten FROM {T}dokument WHERE sammlung='auftraege' AND NOT ist_geloescht", all=True):
            d = self.lade(d)
            if abk not in (None, ""):
                if str(d.get("abk")) != str(abk) or (ag not in (None, "") and str(d.get("ag")) != str(ag)):
                    continue
            elif str(d.get("m")) != str(m) or (d.get("phase") or "offen") == "fertig":
                continue
            w = next((w for w in d.get("wkz") or [] if str(w.get("kw")) == str(kw)), None)
            if w is None and abk in (None, ""):
                continue
            rang = {"maschine": 0, "teil": 1, "vorbereitet": 2}.get(d.get("phase") or "offen", 3)
            treffer.append((rang, str(d.get("start") or ""), d, w or {}))
        if not treffer:
            return (abk, ag, None) if abk not in (None, "") else (None, None, None)
        _, _, d, w = min(treffer, key=lambda x: x[:2])
        return d.get("abk"), d.get("ag"), w.get("standzeit")

    def _ort_pruefen(self, i, daten):
        """Orte bilden einen Baum (Bereich → Regal → Fach). Läuft innerhalb von schreiben() (Sperre gehalten)."""
        if daten is None:
            kinder = [r for r in self.q("SELECT daten FROM {T}dokument WHERE sammlung='orte' AND NOT ist_geloescht", all=True)
                      if self.lade(r[0]).get("eltern") == i]
            if kinder:
                raise ValueError(f"Ort {i} hat noch {len(kinder)} Unterorte")
            return
        if not ORT_RE.fullmatch(i) or i.startswith("RK-") or i.isdigit():
            raise ValueError(f"Ort-Code {i!r} ungültig: Großbuchstaben, Ziffern und -, nicht nur Ziffern, nicht RK-…")
        daten["id"] = i                     # die Oberfläche sieht nur die Daten, nicht den Schlüssel
        if daten.get("art") not in ORT_ARTEN:
            raise ValueError(f"Ort-Art muss {', '.join(ORT_ARTEN)} sein")
        e = daten.get("eltern")
        gesehen = {i}
        while e:
            if e in gesehen:
                raise ValueError(f"Ort {i}: Kreis in der Ortsstruktur")
            gesehen.add(e)
            r = self.q("SELECT daten,ist_geloescht FROM {T}dokument WHERE sammlung='orte' AND id=?", (e,), one=True)
            if not r or r[1]:
                raise ValueError(f"übergeordneter Ort {e} fehlt")
            e = self.lade(r[0]).get("eltern")

    def hole(self, c, i):
        with self.lock:
            r = self.q("SELECT daten,version,ist_geloescht FROM {T}dokument WHERE sammlung=? AND id=?", (c, i), one=True)
            self.con.commit()
        return (self.lade(r[0]), r[1]) if r and not r[2] else (None, None)

    def finde(self, c, pred):
        """IDs aller (nicht gelöschten) Dokumente einer Sammlung, für die pred(daten) gilt."""
        with self.lock:
            rows = self.q("SELECT id,daten FROM {T}dokument WHERE sammlung=? AND NOT ist_geloescht", (c,), all=True)
            self.con.commit()
        return [r[0] for r in rows if pred(self.lade(r[1]))]

    def werkzeugliste(self, ident, nur_wintool=False):
        """Neueste WinTool-Werkzeugliste zu einer NC-Programmnummer (Index wird bei Änderungen neu gebaut).
        Gibt es keine, kommt die Liste aus dem zuletzt abgelegten Programmstand (ncprogramm.py) im selben Format,
        mit quelle='findus' und dem internen Index. WinTool bleibt im Parallellauf zuerst."""
        wl = self._wintool_liste(ident)
        if wl or nur_wintool:
            return wl
        d, _ = self.hole("ncprogramme", ident)
        if not d or not d.get("staende"):
            return None
        s = max(d["staende"], key=lambda x: x["index"])
        return {"id": f"findus:{ident}", "ident": ident, "nc_maschine": d.get("nc_maschine", ""), "quelle": "findus",
                "index": s["index"], "geaendert": s["ts"], "pos": [{"t": p["t"], "kw": p["kw"]} for p in s["werkzeuge"]]}

    def _wintool_liste(self, ident):
        with self.lock:
            if self._wl is None:
                rows = self.q("SELECT daten FROM {T}dokument WHERE sammlung='werkzeuglisten' AND NOT ist_geloescht", all=True)
                self.con.commit()
                idx = {}
                for d in (self.lade(r[0]) for r in rows):
                    k = d.get("ident")
                    if k and (k not in idx or d.get("geaendert", "") > idx[k].get("geaendert", "")):
                        idx[k] = d
                self._wl = idx
            return self._wl.get(ident)

    # --- Benutzer
    @staticmethod
    def pw_hash(pw, salz=None):
        salz = salz or secrets.token_hex(16)
        h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salz.encode(), 200_000).hex()
        return f"pbkdf2${salz}${h}"

    def benutzer_anlegen(self, kuerzel, name, rolle, pw):
        """Kommandozeile: legt an oder setzt zurück (Passwort neu, wieder aktiv). rolle = eine oder mehrere, kommagetrennt."""
        rollen = rollen_pruefen(rolle)
        with self.lock:
            self.q("DELETE FROM {T}benutzer WHERE kuerzel=?", (kuerzel,))
            self.q("INSERT INTO {T}benutzer(kuerzel,name,rolle,passwort_hash) VALUES(?,?,?,?)",
                   (kuerzel, name, ",".join(rollen), self.pw_hash(pw)))
            self.con.commit()

    def benutzer_liste(self):
        with self.lock:
            rows = self.q("SELECT kuerzel,name,rolle,ist_aktiv FROM {T}benutzer ORDER BY kuerzel", all=True)
            self.con.commit()
        return [{"kuerzel": k, "name": n, "rollen": rollen_lesen(r), "aktiv": bool(a)} for k, n, r, a in rows]

    def benutzer_speichern(self, kuerzel, name, rollen, aktiv=True, pw=None, wer=None):
        """Benutzerverwaltung (nur Admin): anlegen oder ändern. Ohne Passwort bleibt das alte."""
        kuerzel = str(kuerzel or "").strip().lower()
        name = str(name or "").strip()
        if not re.fullmatch(r"[a-z0-9._-]{2,20}", kuerzel):
            raise ValueError("Kürzel: 2–20 Zeichen, nur a–z, 0–9, Punkt, Strich")
        if not name or len(name) > 80:
            raise ValueError("Name fehlt")
        rollen = rollen_pruefen(rollen)
        if pw is not None and pw != "" and len(pw) < 8:
            raise ValueError("Passwort: mindestens 8 Zeichen")
        aktiv = bool(aktiv)
        with self.lock:
            try:
                da = self.q("SELECT 1 FROM {T}benutzer WHERE kuerzel=?", (kuerzel,), one=True)
                if da:
                    self.q("UPDATE {T}benutzer SET name=?, rolle=?, ist_aktiv=? WHERE kuerzel=?",
                           (name, ",".join(rollen), aktiv, kuerzel))
                else:
                    if not pw:
                        raise ValueError("Neuer Benutzer braucht ein Passwort")
                    self.q("INSERT INTO {T}benutzer(kuerzel,name,rolle,passwort_hash,ist_aktiv) VALUES(?,?,?,?,?)",
                           (kuerzel, name, ",".join(rollen), self.pw_hash(pw), aktiv))
                if pw:
                    self.q("UPDATE {T}benutzer SET passwort_hash=? WHERE kuerzel=?", (self.pw_hash(pw), kuerzel))
                admins = [r for r, a in self.q("SELECT rolle,ist_aktiv FROM {T}benutzer", all=True)
                          if a and "admin" in rollen_lesen(r)]
                if not admins:
                    raise ValueError("Es muss mindestens ein aktiver Administrator bleiben")
                if not aktiv or (pw and kuerzel != wer):   # deaktiviert oder Passwort zurückgesetzt: Sitzungen beenden
                    self.q("DELETE FROM {T}sitzung WHERE benutzer_kuerzel=?", (kuerzel,))
                self.con.commit()
            except Exception:
                self.con.rollback()
                raise
        return {"kuerzel": kuerzel, "name": name, "rollen": rollen, "aktiv": aktiv, "neu": not da}

    def passwort_aendern(self, kuerzel, alt, neu):
        if len(neu or "") < 8:
            raise ValueError("Neues Passwort: mindestens 8 Zeichen")
        with self.lock:
            r = self.q("SELECT passwort_hash FROM {T}benutzer WHERE kuerzel=?", (kuerzel,), one=True)
            if not r or not hmac.compare_digest(self.pw_hash(alt or "", r[0].split("$")[1]), r[0]):
                self.con.commit()
                raise PermissionError("Altes Passwort falsch")
            self.q("UPDATE {T}benutzer SET passwort_hash=? WHERE kuerzel=?", (self.pw_hash(neu), kuerzel))
            self.con.commit()

    def login(self, kuerzel, pw):
        with self.lock:
            r = self.q("SELECT passwort_hash,ist_aktiv FROM {T}benutzer WHERE kuerzel=?", (kuerzel,), one=True)
            if not r or not r[1]:
                self.con.commit(); return None
            _, salz, h = r[0].split("$")
            if not hmac.compare_digest(self.pw_hash(pw, salz), r[0]):
                self.con.commit(); return None
            tok = secrets.token_urlsafe(32)
            self.q("DELETE FROM {T}sitzung WHERE gueltig_bis_unix<?", (time.time(),))
            self.q("INSERT INTO {T}sitzung(token,benutzer_kuerzel,gueltig_bis_unix) VALUES(?,?,?)", (tok, kuerzel, time.time() + SITZUNG_H * 3600))
            self.con.commit()
            return tok

    def sitzung(self, tok):
        if not tok:
            return None
        with self.lock:
            r = self.q("SELECT s.benutzer_kuerzel,b.name,b.rolle FROM {T}sitzung s JOIN {T}benutzer b ON b.kuerzel=s.benutzer_kuerzel "
                       "WHERE s.token=? AND s.gueltig_bis_unix>? AND b.ist_aktiv", (tok, time.time()), one=True)
            self.con.commit()
        if not r:
            return None
        rollen = rollen_lesen(r[2])
        return {"id": r[0], "name": r[1], "rolle": ",".join(rollen), "rollen": rollen,
                "rollen_namen": [ROLLEN[x][0] for x in rollen],
                "admin": "admin" in rollen, "schreiben": any(ROLLEN[x][1] for x in rollen)}

    def logout(self, tok):
        with self.lock:
            self.q("DELETE FROM {T}sitzung WHERE token=?", (tok,)); self.con.commit()

    def namen(self, ids):
        if not ids:
            return {}
        with self.lock:
            rows = self.q("SELECT kuerzel,name FROM {T}benutzer", all=True); self.con.commit()
        m = dict(rows)
        return {i: {"name": m.get(i, i)} for i in ids}


# ------------------------------------------------------------------ Lagerbelege (Hänel / Prodat)
BELEG_KENNUNG = "findus"   # "findus" → FINDUS-00001, "benutzer" → <KÜRZEL>-00001
PRODAT_LAGERORT = "HU | WKZ"

def _menge(x):
    x = float(x or 0)
    return str(int(x)) if x == int(x) else str(x).replace(".", ",")

def haenel_job(b):
    """Hänel-Auftragsdatei: 1. Zeile Kennung (Freitext), dann je Position "Hänel-Artikelnr";"+/-";Menge."""
    zeilen = [f'"{b["kennung"]}"']
    for p in b.get("pos") or []:
        art = str(p.get("hl") or p.get("art") or "").replace('"', "")
        zeilen.append(f'"{art}";"{b.get("richtung", "-")}";{_menge(p.get("menge"))}')
    return "\r\n".join(zeilen) + "\r\n"

def prodat_lagerabgang(b):
    """Vorbereiteter Prodat-Lagerabgang je Position (Tabelle lifsch). Testphase: wird NICHT geschrieben."""
    return [{"l_aknr": p.get("prodat") or p.get("art"), "l_lgort": PRODAT_LAGERORT, "l_abgg": p.get("menge"),
             "l_ks_abt": b.get("kst") or None, "abk": b.get("abk") or None, "l_azutx": b["kennung"]}
            for p in b.get("pos") or []] if b.get("richtung", "-") == "-" else []

def haenel_job_schreiben(db, ordner, beleg_id):
    """Nur wenn --haenel-aus gesetzt ist: .job-Datei für den Hänel ablegen und Beleg auf 'gesendet' setzen."""
    b, _ = db.hole("lagerbelege", beleg_id)
    if not b or b.get("status") != "vorbereitet":
        return
    ziel = os.path.join(ordner, b["kennung"] + ".job")
    tmp = ziel + ".tmp"
    with open(tmp, "w", encoding="cp1252", errors="replace", newline="") as f:
        f.write(b["job"])
    os.replace(tmp, ziel)  # erst vollständig schreiben, dann umbenennen – Hänel liest keine halbe Datei
    db.schreiben([{"op": "update", "c": "lagerbelege", "id": beleg_id,
                   "d": {"status": "gesendet", "gesendet": jetzt(), "datei": os.path.basename(ziel)}}], wer="server")


# ------------------------------------------------------------------ Zoller
def _wert(el, name):
    x = el.find(name)
    v = x.get("Wert") if x is not None else None
    try:
        return None if v in (None, "", "NULL") else float(v.replace(",", "."))
    except ValueError:
        return None


def _pilot_nach_ist(root):
    """Pilot-eigenes Format (Data/SettingSheet mit gemessenen Stufen) → EinstellSystemIstDaten.
    So schreibt Pilot das Einrichteblatt über die Kommunikation „Lokale Festplatte“ (Hyperion 7229, Testmaschine M-2010,
    Dateien XMLReinhausenFormatter_N.xml, 17.12.2026): Z = Step/ZActual, X = XActual (Radius), RadiusActual,
    Angle1Actual/Angle2Actual; TFK-Felder am Tool; LongComment wie bei der Auftrag-GUID. Erste gemessene Stufe je Tool."""
    blatt = root.find("SettingSheet")
    ist = ET.Element("EinstellSystemIstDaten")
    kopf = ET.SubElement(ist, "KopfDaten")
    ET.SubElement(kopf, "Auftrag", GUID=(blatt.findtext("LongComment") or blatt.findtext("SettingSheetId") or "").strip())
    ET.SubElement(kopf, "EinstellSystem", HostName=(blatt.findtext("MachineName") or "").strip())
    wd = ET.SubElement(ist, "WerkzeugDaten")
    for t in blatt.iter("Tool"):
        # Prüfschritte (IsCheckStep, z. B. Ø-Kontrolle hinter der Spitze beim Gewindebohrer) liefern nicht das Längenmaß
        # des Werkzeugs – VF gibt in den Ist-Daten nur die eigentliche Messstufe aus (geprüft am Hyperion 18.12.2026)
        stufe = next((st for st in t.findall("Step") if (st.findtext("ZActual") or "").strip()
                      and (st.findtext("IsCheckStep") or "").strip().lower() != "true"), None)
        kw = ET.SubElement(wd, "KomplettWerkzeug", Id=(t.findtext("ToolId") or "").strip(), DuploNr=(t.findtext("DuploNo") or "1").strip())
        for f in t:
            if f.tag.startswith("ValueFacturingTFK"):
                ET.SubElement(kw, f.tag).text = f.text
        if stufe is None:
            continue                                        # ohne gemessene Stufe → „keine Messwerte“
        sn = ET.SubElement(ET.SubElement(kw, "EinstellSchneiden"), "EinstellSchneide", Nr="1")
        for ziel, quelle in (("Laenge1", "ZActual"), ("Quer", "XActual"), ("Radius", "RadiusActual"),
                             ("Winkel1", "Angle1Actual"), ("Winkel2", "Angle2Actual")):
            ET.SubElement(sn, ziel, Wert=(stufe.findtext(quelle) or "NULL").strip() or "NULL")
    return ist


def zoller_auswerten(db, roh):
    """Zoller-Ist-Daten → Messwerte an den Exemplaren. Gibt eine Klartext-Meldung zurück.

    Format (ValueFacturing-Schnittstelle des Zoller, geprüft an echten Dateien KST 7229):
      <EinstellSystemIstDaten><KopfDaten><Auftrag GUID=".."/><EinstellSystem HostName=".."/></KopfDaten>
      <WerkzeugDaten><KomplettWerkzeug Id="<KPW>" DuploNr="1"><EinstellSchneiden><EinstellSchneide Nr="1">
        <Laenge1 Wert=".."/> (Z)  <Quer Wert=".."/> (X als RADIUS)  <Radius/> (Schneidenradius)  <Winkel1/> <Winkel2/>
      … <ValueFacturingTFK1..5> (aus dem Messauftrag zurückgespiegelt)
    Zuordnung zum Exemplar: 1) Messauftrag von FINDUS (GUID), 2) Chip-UID in TFK1, 3) einziges offenes Exemplar des KPW.
    Daneben das Pilot-eigene Format Data/SettingSheet (Ausgabe über „Lokale Festplatte“), siehe _pilot_nach_ist.
    """
    try:
        root = ET.fromstring(roh.encode("utf-8") if isinstance(roh, str) else roh)
    except ET.ParseError as e:
        return f"kein gültiges XML: {e}"
    if root.tag.split("}")[-1] == "Data" and root.find("SettingSheet") is not None:
        root = _pilot_nach_ist(root)
    if root.tag.split("}")[-1] != "EinstellSystemIstDaten":
        return f"unbekanntes Format ({root.tag.split('}')[-1]}), erwartet EinstellSystemIstDaten oder Data/SettingSheet"
    kopf = root.find("KopfDaten")
    guid = (kopf.find("Auftrag").get("GUID") if kopf is not None and kopf.find("Auftrag") is not None else "") or ""
    host = (kopf.find("EinstellSystem").get("HostName") if kopf is not None and kopf.find("EinstellSystem") is not None else "") or ""
    host = ZOLLER_HOSTS.get(host, host)     # Gerätename im Zoller (MachineName) → Kostenstelle
    # GUID = LongComment des Messauftrags (Test am Hyperion 17.12.2026). FINDUS schreibt dort die Messauftragsnummer;
    # ältere FINDUS-Aufträge hatten die Chip-UID darin – dann hilft TFK3 (= Messauftragsnummer) weiter.
    auftrag, _ = db.hole("messauftraege", str(int(guid))) if guid.isdigit() else (None, None)
    meldungen = []
    for k in root.iter("KomplettWerkzeug"):
        kw, duplo = k.get("Id", ""), k.get("DuploNr", "1")
        # Pilot schreibt leere TFK-Felder als „Leer“ (VF-Ausgabe 18.12.2026)
        tfk = {t.tag[-4:]: ("" if (t.text or "").strip() == "Leer" else (t.text or "").strip())
               for t in k if t.tag.startswith("ValueFacturingTFK")}
        if not auftrag and tfk.get("TFK3", "").isdigit():
            auftrag, _ = db.hole("messauftraege", str(int(tfk["TFK3"])))
            if auftrag and not guid.isdigit():
                guid = tfk["TFK3"]
        uid = None
        if auftrag:
            uid = next((p["uid"] for p in auftrag.get("pos", []) if str(p.get("kw")) == kw and str(p.get("duplo", "1")) == duplo), None)
        if not uid:
            m = UID_RE.search(tfk.get("TFK1", "")) or re.fullmatch(r"E0[0-9A-Fa-f]{14}", tfk.get("TFK1", ""))
            if m:
                h = re.sub(r"[^0-9A-Fa-f]", "", m.group(0)).upper()
                uid = ":".join(h[i:i + 2] for i in range(0, 16, 2))
        if not uid:
            offen = db.finde("exemplare", lambda d: str(d.get("kw")) == kw and d.get("messen") == "offen" and d.get("aktiv", True))
            if len(offen) == 1:
                uid = offen[0]
            elif len(offen) > 1:
                meldungen.append(f"KPW {kw}: {len(offen)} offene Exemplare – nicht eindeutig")
                continue
        if not uid:
            meldungen.append(f"KPW {kw}: kein Exemplar in FINDUS")
            continue
        e, v = db.hole("exemplare", uid)
        if not e:
            meldungen.append(f"KPW {kw}: Chip {uid} unbekannt")
            continue
        s1 = k.find("EinstellSchneiden/EinstellSchneide")
        if s1 is None:
            meldungen.append(f"KPW {kw}: keine Messwerte")
            continue
        quer = _wert(s1, "Quer")
        mw = {"q": "Zoller", "ts": jetzt(), "z": _wert(s1, "Laenge1") or 0.0,
              "x": round(2 * quer, 4) if quer is not None else 0.0,   # Zoller liefert X als Radius, FINDUS führt Ø
              "r": _wert(s1, "Radius") or 0.0, "w1": _wert(s1, "Winkel1"), "w2": _wert(s1, "Winkel2"),
              "vz": 0, "vx": 0, "auftrag": guid,
              # Ausgabe über eine Testmaschine (z. B. M-2010) liefert keinen HostName → Zoller aus dem Messauftrag
              "geraet": host or (auftrag or {}).get("geraet") or (e.get("zoller") or {}).get("geraet", "")}
        # Pilot schreibt über „Lokale Festplatte“ je Ausgabe zwei gleiche Dateien (…_1.xml, …_2.xml) und überschreibt sie
        # bei der nächsten Ausgabe; dieselbe Messung darf nur einmal am Exemplar landen (18.12.2026).
        letzte = (e.get("mw") or [{}])[-1]
        if all(letzte.get(f) == mw[f] for f in ("q", "z", "x", "r", "w1", "w2", "auftrag")):
            meldungen.append(f"KPW {kw}: Messung schon übernommen")
            continue
        erledigt = {str(int(s)) for s in (guid if guid.isdigit() else "", (e.get("zoller") or {}).get("sid", "")) if str(s).isdigit()}
        auftrags_ops = [{"op": "update", "c": "messauftraege", "id": a, "d": {"status": "erledigt", "erledigt": jetzt()}}
                        for a in sorted(erledigt) if db.hole("messauftraege", a)[0]]
        db.schreiben([{"op": "update", "c": "exemplare", "id": uid, "ifVersion": v,
                       "d": {"mw": (e.get("mw") or []) + [mw], "messen": "ok", "zoller": {"__delete__": True}}}] + auftrags_ops + [
                      {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Messung",
                       "text": f"KPW {kw}: Z {mw['z']:.3f} Ø {mw['x']:.3f} R {mw['r']:.3f} (Zoller {host}, Auftrag {guid})"}}],
                     wer="zoller")
        meldungen.append(f"ok: KPW {kw} Chip {uid}")
    return "; ".join(meldungen) or "keine Werkzeuge in der Datei"


def zoller_roh_speichern(db, txt, erg):
    with db.lock:
        db.q("INSERT INTO {T}zoller_roh(eingegangen_am,inhalt,ergebnis) VALUES(?,?,?)", (jetzt(), txt, erg))
        db.con.commit()


def zoller_ordner_beobachten(db, ordner, takt=5, ab=0.0):
    """Ist-Daten, die der Zoller als XML in einen (Share-)Ordner legt, einlesen.
    Der Ordner wird nicht verändert; gelesene Dateien merkt sich FINDUS (Name + Änderungszeit)."""
    with db.lock:
        db.q("CREATE TABLE IF NOT EXISTS {T}zoller_datei(datei text PRIMARY KEY, geaendert_unix double precision NOT NULL, ergebnis text)")
        db.con.commit()
    while True:
        try:
            for n in sorted(os.listdir(ordner)):
                p = os.path.join(ordner, n)
                if not n.lower().endswith(".xml") or not os.path.isfile(p):
                    continue
                mt = os.path.getmtime(p)
                if mt < ab:                       # ältere Dateien (z. B. VF-Archiv) nicht nachträglich einlesen
                    continue
                if time.time() - mt < 2:          # Zoller schreibt evtl. noch
                    continue
                schluessel = os.path.join(ordner, n)
                with db.lock:
                    r = (db.q("SELECT geaendert_unix FROM {T}zoller_datei WHERE datei=?", (schluessel,), one=True)
                         or db.q("SELECT geaendert_unix FROM {T}zoller_datei WHERE datei=?", (n,), one=True))  # Einträge vor 13.12.2026: nur Dateiname
                    db.con.commit()
                if r and abs(r[0] - mt) < 0.001:
                    continue
                roh = open(p, "rb").read()
                txt = roh.decode("utf-8-sig", "replace") if not roh.startswith(b"\xff\xfe") else roh.decode("utf-16")
                erg = zoller_auswerten(db, txt)
                zoller_roh_speichern(db, txt, f"[Datei {n}] {erg}")
                with db.lock:
                    db.q("DELETE FROM {T}zoller_datei WHERE datei=? OR datei=?", (n, schluessel))
                    db.q("INSERT INTO {T}zoller_datei(datei,geaendert_unix,ergebnis) VALUES(?,?,?)", (schluessel, mt, erg))
                    db.con.commit()
                sys.stderr.write(f"{jetzt()} Zoller-Datei {n}: {erg}\n")
        except Exception as e:  # Share kurz weg o. Ä. – weiter versuchen
            sys.stderr.write(f"{jetzt()} Zoller-Ordner: {e}\n")
        time.sleep(takt)


def _liste(text):
    return [t.strip() for t in (text or "").split(";") if t.strip()]


def zoller_ausgaenge(angaben):
    """['7229=/pfad/a', '/pfad/b'] → {'7229': '/pfad/a', 'Zoller2': '/pfad/b'}. Reihenfolge bleibt, der erste ist der Standard.
    Ein Windows-Pfad wie C:\\Zoller zählt nicht als KST=, weil vor dem = nur Buchstaben, Ziffern und _ stehen dürfen."""
    aus = {}
    for i, t in enumerate(angaben or [], 1):
        m = re.fullmatch(r"(\w+)=(.+)", t)
        aus[m.group(1) if m else f"Zoller{i}"] = m.group(2) if m else t
    return aus


# Adapter am Zoller je Aufnahme (Spindeladapter, Liste am Hyperion 7229, 17.12.2026). Doppelte Aufnahmen am Gerät
# (1/10 HSK63, 2/12 BBT30, 11/13/14 BMT55) → vorerst der erste. Anders über FINDUS_ZOLLER_ADAPTER, z. B.
# "HSK63=1;BBT30=2;BMT55=11;VDI25=20;VDI30=60", je Gerät "7202:VDI30=60;…" (Gerät vor dem Doppelpunkt).
ZOLLER_ADAPTER = {"HSK63": "1", "BBT30": "2", "BMT55": "11", "VDI25": "20", "VDI30": "60"}


def aufnahme_kurz(traeger):
    """WinTool-Maschinentyp/Aufnahme → Kürzel: '01 HSK-A-063' → 'HSK63', 'BBT 30' → 'BBT30', 'VDI-D25' → 'VDI25'."""
    t = re.sub(r"[^A-Z0-9]", "", str(traeger or "").upper())
    m = re.search(r"(HSK|BBT|BMT|VDI|SK)[A-Z]?0*(100|125|160|\d{2})", t)
    return f"{m.group(1)}{m.group(2)}" if m else ""


def zoller_adapter(traeger, geraet=""):
    """Adapter-Nr. am Zoller für die Aufnahme des KPW, oder '' wenn unbekannt (dann wählt der Bediener am Zoller)."""
    tabelle = dict(ZOLLER_ADAPTER)
    for teil in _liste(os.environ.get("FINDUS_ZOLLER_ADAPTER")):
        ger, _, paar = teil.rpartition(":")
        if ger and ger != str(geraet):
            continue
        a, _, n = paar.partition("=")
        if a.strip() and n.strip():
            tabelle[aufnahme_kurz(a) or a.strip().upper()] = n.strip()
    return tabelle.get(aufnahme_kurz(traeger), "")


# Pilot-Schneidenformen am Hyperion 7229 (Auswahlliste 18.12.2026): 0–246 ohne diese Nummern
ZOLLER_FORMEN = set(range(247)) - {184, 193, 194, 200, 213, 236, 239, 240, 241, 242}


def zoller_form(fokus):
    """WinTool-Fokus → Pilot-Schneidenform. VF reicht den Fokus 1:1 durch (ZollerSchneidenForm.js); Pilot kennt die
    Nummer aber nur ohne führende Null: „05“ zeigt Pilot als „SF 05“ und bricht beim Messen mit einem
    Objektverweis-Fehler ab, „5“ läuft (Tests 90000004/90000007, 18.12.2026)."""
    f = str(fokus or "").strip()
    if not f:
        return ""
    if not f.isdigit() or int(f) not in ZOLLER_FORMEN:
        raise ValueError(f"Schneidenform „{f}“ gibt es am Zoller nicht (Pilot kennt 0–246 mit Lücken).")
    return str(int(f))


# WinTool-Klasse → VF-Werkzeuggruppe und Fertigungsverfahren (VF WerkzeugGruppenKlasseundFertigungsVerfahren.js)
ZOLLER_WGK = {
    **dict.fromkeys(("010101", "010102", "010104", "010105", "010201", "010401"), (1001, 1)),    # Bohrer
    **dict.fromkeys(("010202", "010501", "010502"), (1002, 1)),                                  # Vollbohrer/WPL-Bohrer
    "010103": (1003, 1),                                                                         # Stufenbohrer
    **dict.fromkeys(("030101", "030102", "030103", "030104", "030105", "030106", "030107", "030108",
                     "030301", "030302"), (1004, 1)),                                            # Gewindebohrer/-former
    **dict.fromkeys(("010301", "010302", "010303"), (1005, 1)),                                  # Reibahlen
    **dict.fromkeys(("010601", "010602", "010603", "010609"), (1008, 1)),                        # Ausspindeln
    "010402": (1010, 1),                                                                         # Kegelsenker
    **dict.fromkeys(("020101", "020102", "020107", "020301", "020302", "020502"), (5001, 5)),    # Fräser
    **dict.fromkeys(("020201", "020203"), (5002, 5)), "020202": (5003, 5),                       # Eck-/Planmesserkopf
    **dict.fromkeys(("020106", "020113", "020205", "020401", "020402", "020403"), (5004, 5)),    # Scheiben/Sägen
    **dict.fromkeys(("020103", "020109"), (5005, 5)), "020108": (5006, 5),                       # Kugel, Viertelkreis
    **dict.fromkeys(("020104", "020105", "020110", "020111", "020204"), (5007, 5)),              # Fasen/Entgraten
    "020112": (5008, 5), **dict.fromkeys(("030201", "030202", "030203", "030204"), (5010, 5)),   # Form, Gewindefräser
    "020206": (5020, 5),                                                                         # Hochvorschub
}


def zoller_gruppe(klasse):
    """WinTool-Klasse → (VF-Werkzeuggruppe, Fertigungsverfahren 1 Bohren / 4 Drehen / 5 Fräsen). Unbekannte Klassen:
    04xxxx/05xxxx Drehen, 01xxxx/03xxxx Bohren, sonst Fräsen (Gruppe 0)."""
    k = str(klasse or "").strip()[:6]
    if k in ZOLLER_WGK:
        return ZOLLER_WGK[k]
    if k.startswith(("04", "05")):
        return (0, 4)
    if k.startswith("01") or k.startswith(("0301", "0303")):
        return (0, 1)
    return (0, 5)


def zoller_verfahren(klasse):
    return zoller_gruppe(klasse)[1]


def zoller_messmodus(verfahren, form, gruppe=0):
    """Messmodus wie VF (ZollerMsrMode.js): Bohren mit Spitze (Form 5/38/39) und Drehen → MoveCross, Ausspindeln
    (1008) → Preset, sonst Cris 360°. Ohne Angabe nimmt Pilot einen Modus, mit dem der Gewindebohrer 10153 nicht
    messbar war („Fehler im Schneidenablauf“, 90000007); VF schickt für ihn Measure2dMoveCross."""
    if verfahren == 4 or (verfahren == 1 and form in ("5", "38", "39")):
        return "Measure2dMoveCross"
    if gruppe in (1008, 1009):
        return "Measure2dPreset"
    return "Measure2dCris360"


def zoller_toleranz_standard(gruppe, verfahren):
    """Toleranzen, wenn WinTool kein Min/Max hat (VF LaengenOber/UnterTol.js, QuerOber/UnterTol.js):
    (Z unten, Z oben, X ±) – None = keine Toleranz. X nur bei Fräsern."""
    if gruppe in (5001, 5004, 5007):
        z = (-0.2, 3)
    elif gruppe == 5002:
        z = (-0.3, 0.5)
    elif verfahren == 1:
        z = (-0.2, None)
    elif verfahren == 4:
        z = (-2, 2)
    else:
        z = (None, None)
    return z[0], z[1], (0.3 if gruppe in (5001, 5002, 5004, 5005) else None)


def zoller_pruefschritt(k, m, gruppe, form_wt):
    """Prüfschritt (IsCheckStep) wie VF vor die Messung: nur Bohrer (1001) und Gewindebohrer (1004), WinTool-Form
    nicht 4/14/104/21 (ZollerCheckStep.js). Werte nach VF Global/Common/CheckStep*.js:
      Bohrer:        Form 34, FocusArea.1, MoveCenter, CountEdges = Zähne, Z = Z − Spitzenlänge
                     (Spitzenlänge = tan(90° − Spitzenwinkel/2) · Ø/2), X = Ø/2 ± 0,05 (oder WinTool-Toleranz),
                     Messfenster Breite Ø/3 bei Ø < 12, Suchlauf Z an
      Gewindebohrer: Form 57, FocusNo, Cris 360°, Z = Z − Gewindeanschnitt − 1, X = Ø/2 ± 0,1, Suchlauf Z aus
    Fehlt ein Wert (Spitzenwinkel, Anschnitt, Ø), entfällt der Prüfschritt – die Messung läuft auch ohne."""
    if gruppe not in (1001, 1004) or form_wt in ("4", "14", "104", "21"):
        return None
    try:
        z, d = float(m.get("z")), float(k.get("d") or 0)
    except (TypeError, ValueError):
        return None
    if d <= 0:
        return None
    xmax, xmin = m.get("xmax"), m.get("xmin")
    if gruppe == 1001:
        sw = float(k.get("spitzenwinkel") or 0)
        if sw <= 0:
            return None
        import math
        zp = round(z - math.tan(math.radians(90 - sw / 2)) * d / 2, 3)
        tol = 0.05
        felder = [f"<CountEdges>{int(k.get('zaehne') or 0)}</CountEdges>" if int(k.get("zaehne") or 0) else "",
                  "<CES>34</CES>", "<Focus>FocusArea.1</Focus>", "<MsrMode>Measure2dMoveCenter</MsrMode>",
                  f"<MsrRangeWidth>{min(round(d / 3, 1), 3.6) if d < 12 else 3.6:g}</MsrRangeWidth>",
                  "<MsrRangeHeight>3.6</MsrRangeHeight>"]
        suchlauf_z = "True"
    else:
        an = k.get("anschnitt")
        if not an:
            return None
        zp = round(z - float(an) - 1.0, 3)
        tol = 0.1
        felder = ["<CES>57</CES>", "<Focus>FocusNo</Focus>", "<MsrMode>Measure2dCris360</MsrMode>",
                  "<MsrRangeWidth>3.6</MsrRangeWidth>", "<MsrRangeHeight>3.6</MsrRangeHeight>"]
        suchlauf_z = "False"
    ot = (float(xmax) - d) / 2 if xmax not in (None, "") else tol
    ut = (float(xmin) - d) / 2 if xmin not in (None, "") else -tol
    return ("<Step><Position>1</Position><CorrectionSwitchZ>1</CorrectionSwitchZ>" + "".join(felder) +
            f"<ZNominal>{zp:g}</ZNominal><XNominal>{d / 2:g}</XNominal><XUpperTol>{ot:g}</XUpperTol><XLowerTol>{ut:g}</XLowerTol>"
            "<TwistAngle>0</TwistAngle><TwistAngleIsAbsolute>False</TwistAngleIsAbsolute><DoMeasure>True</DoMeasure>"
            "<DoPrint>False</DoPrint><IsCheckStep>True</IsCheckStep><TurnDirectionClockwise>False</TurnDirectionClockwise>"
            f"<SearchFocusPosition>False</SearchFocusPosition><SearchRunZ>{suchlauf_z}</SearchRunZ><SearchRunX>False</SearchRunX>"
            "<SearchRunXSide>0</SearchRunXSide><SearchRunXMode>0</SearchRunXMode><AutoEdgeCheck>False</AutoEdgeCheck>"
            "<DoLintFilter>False</DoLintFilter><DoRotation>True</DoRotation><DoIgnore>False</DoIgnore>"
            '<MsrProgram OwnerTypeFullName="Zoller.Program.ProgStandard.ProgDefault"></MsrProgram></Step>')


def zoller_messauftrag(db, ordner, uid, geraet=""):
    """Messauftrag (Soll-Daten) für den Zoller ablegen – Format wie die ValueFacturing-Solldaten
    (<Data><SettingSheet>…, Beispiel KST 7229 00010683_10683.xml). Zoller-X = Radius → WinTool-Ø / 2.
    Am Hyperion geprüft (17.12.2026): LongComment kommt als Auftrag-GUID in den Ist-Daten zurück (hier steht die
    Messauftragsnummer), TFK1 (Chip-UID) und TFK3 werden zurückgespiegelt, CES = Schneidenform ist Pflicht
    (ohne startet das Messprogramm nicht), Pilot legt einen unbekannten Werkzeugdatensatz selbst an."""
    e, _ = db.hole("exemplare", uid)
    if not e:
        return None
    kw = str(e.get("kw"))
    k, _ = db.hole("kpw", kw)
    k = k or {}
    mess = k.get("mess") or [{}]
    standard_form = os.environ.get("FINDUS_ZOLLER_SCHNEIDENFORM", "").strip()
    if not any(m.get("fokus") for m in mess) and not standard_form:
        raise ValueError(f"KPW {kw} hat keine Messvorgabe mit Fokus (Schneidenform) – am Zoller würde die Messung "
                         "nicht starten. Bitte die Messvorgabe in WinTool pflegen.")
    adapter = zoller_adapter(k.get("traeger"), geraet)
    from xml.sax.saxutils import escape as x
    with db.lock:
        n = db.naechster_zaehler("messauftrag")
        db.con.commit()
    sid = f"{90000000 + n:08d}"      # 9xxxxxxx: eigener Nummernkreis, kollidiert nicht mit ValueFacturing
    def zahl(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None
    gruppe, verfahren = zoller_gruppe(k.get("klasse"))
    tz_u, tz_o, tx = zoller_toleranz_standard(gruppe, verfahren)
    schritte = []
    for m in mess:
        z, d = zahl(m.get("z")), zahl(m.get("x"))
        form_wt = zoller_form(m.get("fokus") or standard_form)
        # Prüfschritt nur vor der ersten Stufe (VF: Tools.cshtml, CheckStepStandardMP000)
        pruef = zoller_pruefschritt(k, m, gruppe, form_wt) if not schritte else None
        if pruef:
            schritte.append(pruef)
        form = form_wt
        t = [f"<Position>{len(schritte) + 1}</Position>", "<CorrectionSwitchZ>1</CorrectionSwitchZ>"]
        if form:
            t.append(f"<CES>{form}</CES>")
        # Stufenfelder wie die VF-Vorlage StandardMP000 (Horizontal); Messmodus nach ZollerMsrMode.js
        t += ["<Focus>FocusNo</Focus>", f"<MsrMode>{zoller_messmodus(verfahren, form, gruppe)}</MsrMode>",
              "<MsrRangeWidth>3.6</MsrRangeWidth>", "<MsrRangeHeight>3.6</MsrRangeHeight>"]
        if z is not None:
            t.append(f"<ZNominal>{z:g}</ZNominal>")
            # WinTool-Min/Max, sonst die VF-Standardtoleranz der Werkzeuggruppe
            zo = zahl(m["zmax"]) - z if zahl(m.get("zmax")) is not None else tz_o
            zu = zahl(m["zmin"]) - z if zahl(m.get("zmin")) is not None else tz_u
            if zo is not None: t.append(f"<ZUpperTol>{zo:g}</ZUpperTol>")
            if zu is not None: t.append(f"<ZLowerTol>{zu:g}</ZLowerTol>")
        # X = Radius; 0 ist gültig (Bohrer/Gewindebohrer mit Form 5: VF sendet XNominal 0)
        t.append(f"<XNominal>{(d or 0) / 2:g}</XNominal>")
        if d and not pruef:      # VF: X-Toleranz an der Messstufe nur ohne Prüfschritt
            xo = (zahl(m["xmax"]) - d) / 2 if zahl(m.get("xmax")) is not None else tx
            xu = (zahl(m["xmin"]) - d) / 2 if zahl(m.get("xmin")) is not None else (-tx if tx else None)
            if xo is not None: t.append(f"<XUpperTol>{xo:g}</XUpperTol>")
            if xu is not None: t.append(f"<XLowerTol>{xu:g}</XLowerTol>")
        t += ["<RadiusResMode>0</RadiusResMode>", "<Angle1ResMode>0</Angle1ResMode>", "<Angle2ResMode>0</Angle2ResMode>",
              "<TwistAngle>0</TwistAngle>", "<TwistAngleIsAbsolute>False</TwistAngleIsAbsolute>",
              "<DoMeasure>True</DoMeasure>", "<DoPrint>True</DoPrint>", "<IsCheckStep>False</IsCheckStep>",
              "<TurnDirectionClockwise>False</TurnDirectionClockwise>", "<SearchFocusPosition>False</SearchFocusPosition>",
              "<SearchRunZ>True</SearchRunZ>", "<SearchRunX>False</SearchRunX>", "<SearchRunXSide>0</SearchRunXSide>",
              "<SearchRunXMode>0</SearchRunXMode>", "<AutoEdgeCheck>False</AutoEdgeCheck>",
              "<AutoEdgeCheckTransmittedLight>False</AutoEdgeCheckTransmittedLight>", "<DoLintFilter>False</DoLintFilter>",
              "<DoRotation>True</DoRotation>", "<DoIgnore>False</DoIgnore>",
              '<MsrProgram OwnerTypeFullName="Zoller.Program.ProgStandard.ProgDefault"></MsrProgram>']
        schritte.append("<Step>" + "".join(t) + "</Step>")
    uidk = uid.replace(":", "")
    inhalt = ('<?xml version="1.0" encoding="utf-8" standalone="yes"?>\n<Data><SettingSheet>'
              f'<SettingSheetId>{sid}</SettingSheetId><LongComment>{sid}</LongComment><Name>FINDUS</Name>'
              '<NCProgrammNo></NCProgrammNo><ToolList><ToolInList><Position>1</Position><Tool>'
              f'<ToolId>{x(kw)}</ToolId><TNo>{x(kw)}</TNo><Description>{x(str(e.get("bez") or k.get("bez") or ""))}</Description>'
              '<LabelSelect>3</LabelSelect><ToolInv>1</ToolInv><MagazinPosition>-</MagazinPosition><DuploNo>1</DuploNo>'
              '<Wobble>False</Wobble><DxfDisplayMode>0</DxfDisplayMode><VerifiedForMeasuring>True</VerifiedForMeasuring>'
              f'<ValueFacturingTFK1>{x(uidk)}</ValueFacturingTFK1><ValueFacturingTFK2>1|1</ValueFacturingTFK2>'
              f'<ValueFacturingTFK3>{sid}</ValueFacturingTFK3>'
              # Adapter wie VF: <Adapter><AdapterId> im Tool – Pilot wählt ihn dann vor (VF-Datei am Hyperion 18.12.2026).
              # AdapterId/UsedAdapterId direkt am Tool und <Adapter> auf Blattebene wirkten nicht (Tests 90000002–90000005).
              + (f'<Adapter><AdapterId>{x(adapter)}</AdapterId></Adapter>' if adapter else '')
              + "".join(schritte) + '</Tool></ToolInList></ToolList></SettingSheet></Data>\n')
    name = f"{sid}_{kw}.xml"
    tmp = os.path.join(ordner, name + ".tmp")
    with open(tmp, "w", encoding="utf-8-sig") as f:     # erst die Datei – klappt das nicht, bleibt FINDUS unverändert
        f.write(inhalt)
    os.replace(tmp, os.path.join(ordner, name))
    ts = jetzt()
    db.schreiben([{"op": "set", "c": "messauftraege", "id": str(int(sid)),
                   "d": {"sid": sid, "ts": ts, "geraet": geraet, "status": "offen", "datei": name,
                         "pos": [{"kw": kw, "duplo": "1", "uid": uid}]}},
                  {"op": "update", "c": "exemplare", "id": uid,
                   "d": {"messen": "offen", "zoller": {"sid": sid, "geraet": geraet, "ts": ts}}}], wer="server")
    return sid


ZOLLER_NAMEN = {"7229": "Hyperion 500", "7202": "Venturion 450"}
# Gerätename im Zoller (<MachineName> im Einrichteblatt, HostName in den VF-Ist-Daten) → Kostenstelle (VF-Befund Abschnitt 7)
ZOLLER_HOSTS = {"Zoller-Hyp-1": "7229", "Zoller-Vent-1": "7202"}


def zoller_geraete(ausgaenge):
    return [{"kst": k, "name": ZOLLER_NAMEN.get(k, k)} for k in ausgaenge]


def zoller_einmessen(db, ausgaenge, uid, geraet="", neu=False, wer=""):
    """Scan am Zoller → Messauftrag für dieses Exemplar an dieses Gerät.
    Höchstens ein offener Auftrag je Exemplar: erneuter Scan am selben Zoller nutzt ihn weiter (keine zweite Datei),
    an einem anderen Zoller (oder mit neu=True) wird er ersetzt."""
    if not ausgaenge:
        raise ValueError("kein Zoller eingerichtet (--zoller-aus)")
    geraet = str(geraet or next(iter(ausgaenge)))
    if geraet not in ausgaenge:
        raise ValueError(f"Zoller {geraet} ist am Server nicht eingerichtet")
    e, _ = db.hole("exemplare", uid)
    if not e or e.get("aktiv") is False:
        raise LookupError(f"Chip {uid} hat kein aufgebautes Werkzeug")
    alt = e.get("zoller") or {}
    if alt.get("sid") and alt.get("geraet") == geraet and not neu:
        return {"sid": alt["sid"], "geraet": geraet, "neu": False}
    sid = zoller_messauftrag(db, ausgaenge[geraet], uid, geraet)
    ops = []
    if alt.get("sid") and db.hole("messauftraege", str(int(alt["sid"])))[0]:
        ops.append({"op": "update", "c": "messauftraege", "id": str(int(alt["sid"])),
                    "d": {"status": "ersetzt", "ersetzt_durch": sid}})
    ops.append({"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Messauftrag",
                "text": f"KPW {e.get('kw')} (Chip …{uid[-5:]}): Messauftrag {sid} an Zoller {geraet}"
                        + (f", ersetzt {alt['sid']}" if alt.get("sid") else "")}})
    db.schreiben(ops, wer=wer or "server")
    return {"sid": sid, "geraet": geraet, "neu": True, "ersetzt": alt.get("sid")}


def zoller_zurueckziehen(db, uid, wer=""):
    """Offenen Messauftrag zurückziehen (z. B. am falschen Zoller gescannt). Die Datei im Zoller-Ordner bleibt liegen
    (FINDUS löscht dort nichts); eine Messung darauf wird trotzdem noch über die Chip-UID zugeordnet."""
    e, v = db.hole("exemplare", uid)
    if not e:
        raise LookupError(f"Chip {uid} hat kein aufgebautes Werkzeug")
    alt = e.get("zoller") or {}
    if not alt.get("sid"):
        return {"ok": True, "text": "kein offener Messauftrag"}
    ops = [{"op": "update", "c": "exemplare", "id": uid, "ifVersion": v, "d": {"zoller": {"__delete__": True}}},
           {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Messauftrag",
            "text": f"KPW {e.get('kw')} (Chip …{uid[-5:]}): Messauftrag {alt['sid']} zurückgezogen"}}]
    if db.hole("messauftraege", str(int(alt["sid"])))[0]:
        ops.insert(1, {"op": "update", "c": "messauftraege", "id": str(int(alt["sid"])), "d": {"status": "zurückgezogen"}})
    db.schreiben(ops, wer=wer or "server")
    return {"ok": True, "text": f"Messauftrag {alt['sid']} zurückgezogen"}


# ------------------------------------------------------------------ Orte, Rüstkisten, Nummernkreise
# Ein Exemplar (Chip) liegt in einer Rüstkiste (ort = "RK-00017"), auf einem Ort (ort = "A-03-02")
# oder in einer Maschine (ort = "7044"). Eine Kiste steht auf einem Ort oder an einer Maschine;
# wird sie bewegt, wandert ihr Inhalt mit, weil die Exemplare nur auf die Kiste zeigen.
ORT_RE = re.compile(r"[A-Z0-9][A-Z0-9-]{0,39}")


def chip_aus(db, code):
    """Gescannten Chip (oder leer) → UID eines Exemplars bzw. None. Anderes als ein Chip → Fehler."""
    if code in (None, ""):
        return None
    a = scan_aufloesen(db, code)
    if a["typ"] != "chip":
        raise ValueError("Chip des Werkzeugs scannen")
    return a["id"]


def ort_trennen(d):
    """Der Ort steht in `ort` (Maschinennummer, Lagerort oder Rüstkiste). Der Server führt zusätzlich die getrennten Felder:
    maschine_nr (nur an einer Maschine) und lagerort_id (Lagerort oder Rüstkiste). Leser stellen nach und nach auf sie um;
    `ort` bleibt bis dahin unverändert stehen (Regel_OrtGetrennt)."""
    ort = str(d.get("ort") or "")
    d.pop("maschine_nr", None)
    d.pop("lagerort_id", None)
    if not ort or ort == "zerlegt":
        return
    d["maschine_nr" if ist_maschine(ort) else "lagerort_id"] = ort


def ist_maschine(ort):
    """Maschinen sind Kostenstellen (nur Ziffern, z. B. 7044); Lagerorte dürfen nicht nur aus Ziffern bestehen."""
    return bool(re.fullmatch(r"\d{3,6}", str(ort or "")))


ORT_ARTEN = ("bereich", "regal", "fach")
KISTE_RE = re.compile(r"RK-\d{5}")
NUMMERNKREISE = {
    "kiste": {"praefix": "RK-", "stellen": 5, "zaehler": "kiste"},
    # KPW-Nummern: FINDUS führend (Regel_KPWNummernkreis). Start erst festlegen (FINDUS_KPW_START), dann freigeben.
    "kpw": {"praefix": "", "stellen": 0, "zaehler": "kpw", "start_env": "FINDUS_KPW_START"},
}


def kennung_norm(k):
    """QR-Text oder RFID-UID vergleichbar machen: Großbuchstaben, ohne Leerzeichen; reine Hex-UIDs ohne Trenner."""
    k = str(k or "").strip().upper()
    h = re.sub(r"[^0-9A-F]", "", k)
    return h if re.fullmatch(r"[0-9A-F]{2}([:\- ]?[0-9A-F]{2}){3,}", k) else re.sub(r"\s+", "", k)


def _chip(k):
    h = re.sub(r"[^0-9A-Fa-f]", "", str(k or "")).upper()
    return ":".join(h[i:i + 2] for i in range(0, 16, 2)) if len(h) == 16 and h.startswith("E0") else None


def nummern_vergeben(db, kreis, anzahl=1, wer=""):
    """Nächste freie Nummern eines Kreises. Für Rüstkisten wird je Nummer gleich die Kiste angelegt."""
    k = NUMMERNKREISE.get(kreis)
    if not k:
        raise ValueError(f"unbekannter Nummernkreis {kreis!r}")
    anzahl = int(anzahl)
    if not 1 <= anzahl <= 500:
        raise ValueError("Anzahl 1 … 500")
    start = None
    if k.get("start_env"):
        start = os.environ.get(k["start_env"], "").strip()
        if not start.isdigit():
            raise ValueError(f"Nummernkreis {kreis} ist noch nicht festgelegt ({k['start_env']} in der .env setzen)")
    with db.lock:
        try:
            if start and not db.q("SELECT wert FROM {T}zaehler WHERE name=?", (k["zaehler"],), one=True):
                db.q("INSERT INTO {T}zaehler(name,wert) VALUES(?,?)", (k["zaehler"], int(start) - 1))
            nrn = [db.naechster_zaehler(k["zaehler"]) for _ in range(anzahl)]
            db.con.commit()
        except Exception:
            db.con.rollback()
            raise
    ids = [f"{k['praefix']}{n:0{k['stellen']}d}" if k["stellen"] else f"{k['praefix']}{n}" for n in nrn]
    ops = []
    if kreis == "kiste":
        ops += [{"op": "set", "c": "kisten", "id": i, "d": {"nr": i, "status": "frei", "ort": "", "auftrag": None,
                                                            "kennungen": [kennung_norm("FINDUS:RK:" + i[3:])], "angelegt": jetzt()}}
                for i in ids]
    ops.append({"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Nummern",
                "text": f"{kreis}: {ids[0]}" + (f" … {ids[-1]}" if len(ids) > 1 else "") + f" ({len(ids)})"}})
    db.schreiben(ops, wer=wer or "server", intern=True)
    return ids


def scan_aufloesen(db, code):
    """Gescannten Code einordnen → {typ: chip|kiste|ort|maschine|unbekannt, id, daten}."""
    roh = str(code or "").strip()
    m = re.fullmatch(r"FINDUS:(RK|ORT|MA|VR):(.+)", roh, flags=re.I)
    if m:
        art, wert = m.group(1).upper(), m.group(2).strip().upper()
        if art == "RK":
            i = "RK-" + wert.zfill(5) if wert.isdigit() else wert
            d, _ = db.hole("kisten", i)
            return {"typ": "kiste" if d else "unbekannt", "id": i, "daten": d}
        if art == "ORT":
            d, _ = db.hole("orte", wert)
            return {"typ": "ort" if d else "unbekannt", "id": wert, "daten": d}
        if art == "VR":
            d, _ = db.hole("vorrichtungen", wert)
            return {"typ": "vorrichtung" if d else "unbekannt", "id": wert, "daten": d}
        return {"typ": "maschine", "id": wert, "daten": None}
    u = _chip(roh)
    if u and (db.hole("exemplare", u)[0] or db.hole("aufnahmen", u)[0]):
        return {"typ": "chip", "id": u, "daten": db.hole("exemplare", u)[0]}
    kn = kennung_norm(roh)
    for c, typ in (("kisten", "kiste"), ("orte", "ort"), ("vorrichtungen", "vorrichtung")):
        treffer = db.finde(c, lambda d: kn in (d.get("kennungen") or []))
        if treffer:
            return {"typ": typ, "id": treffer[0], "daten": db.hole(c, treffer[0])[0]}
    if u:
        return {"typ": "chip", "id": u, "daten": None}
    up = roh.upper()
    if KISTE_RE.fullmatch(up):
        d, _ = db.hole("kisten", up)
        return {"typ": "kiste" if d else "unbekannt", "id": up, "daten": d}
    if up.isdigit():
        return {"typ": "maschine", "id": up, "daten": None}
    d, _ = db.hole("orte", up)
    return {"typ": "ort" if d else "unbekannt", "id": up, "daten": d}


def kiste_inhalt(db, kid):
    return db.finde("exemplare", lambda d: d.get("ort") == kid and d.get("aktiv", True) is not False)


def bewegen(db, was, nach, wer=""):
    """Chip → Rüstkiste oder Ort; Rüstkiste → Ort oder Maschine. Einbau in die Maschine bleibt beim Buchen (T-Nummer)."""
    a, b = scan_aufloesen(db, was), scan_aufloesen(db, nach)
    if b["typ"] == "unbekannt":
        raise LookupError(f"Ziel {b['id']} ist nicht angelegt")
    if a["typ"] == "chip":
        e, v = db.hole("exemplare", a["id"])
        if not e or e.get("aktiv") is False:
            raise LookupError(f"Chip {a['id']} hat kein aufgebautes Werkzeug")
        if b["typ"] == "maschine":
            raise ValueError("Einbau in die Maschine an der Maschine: Ansicht „Einbau an der Maschine“, Chip + Maschinen-QR")
        if b["typ"] not in ("kiste", "ort"):
            raise ValueError("Ein Werkzeug kann nur in eine Rüstkiste oder auf einen Ort")
        if e.get("ort") == b["id"]:
            return {"ok": True, "text": f"KPW {e.get('kw')} ist schon in {b['id']}"}
        text = f"KPW {e.get('kw')} (Chip …{a['id'][-5:]}): {e.get('ort') or '–'} → {b['id']}"
        db.schreiben([{"op": "update", "c": "exemplare", "id": a["id"], "ifVersion": v, "d": {"ort": b["id"]}},
                      {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Bewegung", "text": text}}], wer=wer)
        return {"ok": True, "text": text}
    if a["typ"] == "kiste":
        if b["typ"] not in ("ort", "maschine"):
            raise ValueError("Eine Rüstkiste kann nur auf einen Ort oder an eine Maschine")
        k, v = db.hole("kisten", a["id"])
        n = len(kiste_inhalt(db, a["id"]))
        text = f"Rüstkiste {a['id']} ({n} Werkzeuge): {k.get('ort') or '–'} → {('#' if b['typ'] == 'maschine' else '') + b['id']}"
        db.schreiben([{"op": "update", "c": "kisten", "id": a["id"], "ifVersion": v, "d": {"ort": b["id"]}},
                      {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Bewegung", "text": text}}], wer=wer)
        return {"ok": True, "text": text}
    if a["typ"] == "vorrichtung":
        if b["typ"] not in ("ort", "maschine"):
            raise ValueError("Eine Vorrichtung kann nur auf einen Ort oder an eine Maschine")
        d, v = db.hole("vorrichtungen", a["id"])
        if d.get("ort") == b["id"]:
            return {"ok": True, "text": f"Vorrichtung {a['id']} ist schon dort"}
        text = f"Vorrichtung {a['id']}: {ortname(d.get('ort'))} → {ortname(b['id'])}"
        db.schreiben([{"op": "update", "c": "vorrichtungen", "id": a["id"], "ifVersion": v, "d": {"ort": b["id"], "bewegt": jetzt()}},
                      {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Vorrichtung", "text": text}}], wer=wer)
        return {"ok": True, "text": text}
    raise ValueError("Zuerst den Chip, die Rüstkiste oder die Vorrichtung scannen")


def naechster_platz(db, m, magazin="1", start=1):
    """Vorschlag für den Platz (T) an Maschine m: kleinster freier Platz ab start im Magazin."""
    belegt = {str(d.get("t")) for d in (db.hole("exemplare", i)[0] for i in db.finde(
        "exemplare", lambda d: str(d.get("ort")) == str(m) and str(d.get("magazin") or "1") == str(magazin) and d.get("aktiv") is not False))}
    t = start
    while str(t) in belegt:
        t += 1
    return str(t)


def einbau(db, chip, maschine, trotzdem=False, platz=None, magazin=None, wer=""):
    """Einbau an der Maschine: Chip + Maschinen-QR (Reihenfolge egal). Erst hier kommt das Exemplar auf die Maschine,
    der Einsatz beginnt und die Zeile für die Werkzeugtabelle wird vorbereitet. Das Buchen am Auftrag stellt nur bereit (ziel).
    Name in der Tabelle = KPW (so ruft das NC-Programm auf), T = Platz: vergibt der Einrichter, Vorschlag = nächster freier.
    Magazin: bei Maschinen mit zwei Revolvern (EMCO Twin) 1 oder 2; Platz und Schwesterwerkzeug gelten je Magazin.
    Hinweise (andere Maschine vorgesehen, kein Auftrag, nicht gemessen, Schwesterwerkzeug) brauchen trotzdem=True
    und werden protokolliert. Ein belegter Platz sperrt."""
    a, b = scan_aufloesen(db, chip), scan_aufloesen(db, maschine)
    if a["typ"] == "maschine" and b["typ"] == "chip":
        a, b = b, a
    if b["typ"] != "maschine":
        raise ValueError("Maschinen-QR scannen (FINDUS:MA:…)")
    if a["typ"] != "chip":
        raise ValueError("Chip des Werkzeugs scannen")
    e, v = db.hole("exemplare", a["id"])
    if not e or e.get("aktiv") is False:
        raise LookupError(f"Chip {a['id']} hat kein aufgebautes Werkzeug")
    m, kw = b["id"], str(e.get("kw") or "")
    mag = str(magazin or (e.get("ziel") or {}).get("magazin") or "1")
    if str(e.get("ort")) == m:
        return {"ok": True, "schon": True, "text": f"KPW {kw} ist schon an #{m} (T{e.get('t')})"}
    z = e.get("ziel") or {}
    hinweise = []
    if z.get("m") and str(z["m"]) != m:
        hinweise.append(f"vorgesehen für #{z['m']}, nicht für #{m}")
        z = {}
    abk, ag = z.get("abk"), z.get("ag")
    if not z:
        abk, ag, _ = db._auftrag_fuer(m, kw)
        if abk is None:
            hinweise.append(f"kein offener Auftrag an #{m} braucht KPW {kw}")
    if not (e.get("mw") or []):
        hinweise.append("nicht gemessen")
    dort = [db.hole("exemplare", i)[0] for i in db.finde("exemplare", lambda d: str(d.get("ort")) == m and d.get("aktiv") is not False
                                                       and str(d.get("magazin") or "1") == mag)]
    gleich = sorted((d for d in dort if str(d.get("kw")) == kw), key=lambda d: int(d.get("duplo") or 1))
    if gleich:
        hinweise.append(f"KPW {kw} ist schon an #{m} (T{gleich[0].get('t')}) – als Schwesterwerkzeug einbauen "
                        f"(Ersatz bei Standzeitende oder Bruchkontrolle)?")
    t = str(platz).strip() if platz not in (None, "") else naechster_platz(db, m, mag)
    if not re.fullmatch(r"\d{1,4}", t):
        raise ValueError("Platz (T) als Zahl angeben")
    for d in dort:
        if str(d.get("t")) == t and d.get("uid") != a["id"]:
            raise ValueError(f"Platz T{t} an #{m}{' Magazin ' + mag if mag != '1' else ''} ist schon belegt "
                             f"(KPW {d.get('kw')}, Chip …{str(d.get('uid'))[-5:]}) – anderen Platz wählen oder erst ausbauen")
    if hinweise and not trotzdem:
        return {"ok": False, "frage": "; ".join(hinweise), "hinweise": hinweise, "platz": t}
    d_neu = {"ort": m, "t": t, "magazin": mag, "ziel": None, "abk": abk, "ag": ag, "duplo": None, "ersatz_fuer": None}
    if gleich:
        d_neu.update(duplo=max(int(g.get("duplo") or 1) for g in gleich) + 1, ersatz_fuer=gleich[-1].get("t"))
    text = (f"KPW {kw} (Chip …{a['id'][-5:]}) an #{m}{' Magazin ' + mag if mag != '1' else ''} eingebaut, T{t}"
            + (f", Schwesterwerkzeug {d_neu['duplo']} (Ersatz für T{d_neu['ersatz_fuer']})" if gleich else "")
            + (f" – Ausnahme: {'; '.join(h for h in hinweise if not h.startswith('KPW '))}" if [h for h in hinweise if not h.startswith('KPW ')] else ""))
    db.schreiben([{"op": "update", "c": "exemplare", "id": a["id"], "ifVersion": v, "d": d_neu},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Einbau", "text": text}}], wer=wer, intern=True)
    phase = None
    if abk not in (None, ""):                 # Auftrag erst „an Maschine“, wenn alle Werkzeuge eingebaut sind
        for oid in db.finde("auftraege", lambda d: str(d.get("abk")) == str(abk) and str(d.get("ag")) == str(ag)):
            o, ov = db.hole("auftraege", oid)
            da = {str(d.get("kw")) for d in (db.hole("exemplare", x)[0] for x in db.finde("exemplare", lambda d: str(d.get("ort")) == m))}
            phase = "maschine" if all(str(w.get("kw")) in da for w in o.get("wkz") or []) else "teil"
            if (o.get("phase") or "offen") not in ("fertig", phase):
                db.schreiben([{"op": "update", "c": "auftraege", "id": oid, "ifVersion": ov, "d": {"phase": phase}}], wer=wer)
    erl = ersatz.nach_einbau(db, m, kw, a["id"], wer=wer)   # Ersatzanforderung für Maschine + KPW ist damit erledigt
    if erl:
        text += f" – Ersatzanforderung {erl} erledigt"
    return {"ok": True, "text": text, "t": t, "magazin": mag, "duplo": d_neu["duplo"], "phase": phase, "anforderung": erl}


def ortname(o):
    return ("#" + o) if ist_maschine(o) else (o or "–")


VORRICHTUNG_RE = re.compile(r"[A-Z0-9][A-Z0-9._-]{0,39}")


def vorrichtung_anlegen(db, artnr, bez="", ort="", wer=""):
    """Vorrichtung mit ihrer Artikelnummer anlegen. Kennung = QR FINDUS:VR:<Artikelnr>."""
    artnr = re.sub(r"^ART\.?\s*", "", str(artnr or "").strip().upper())
    if not VORRICHTUNG_RE.fullmatch(artnr):
        raise ValueError("Artikelnummer der Vorrichtung: Großbuchstaben, Ziffern, . _ - (bis 40 Zeichen)")
    if db.hole("vorrichtungen", artnr)[0]:
        raise ValueError(f"Vorrichtung {artnr} gibt es schon")
    ort = str(ort or "").strip().upper()
    if ort and not (ist_maschine(ort) or db.hole("orte", ort)[0]):
        raise LookupError(f"Ort {ort} ist nicht angelegt")
    kn = kennung_norm("FINDUS:VR:" + artnr)
    d = {"artnr": artnr, "bez": str(bez or "").strip()[:120], "ort": ort, "kennungen": [kn], "verwendung": [], "angelegt": jetzt()}
    db.schreiben([{"op": "set", "c": "vorrichtungen", "id": artnr, "d": d},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Vorrichtung",
                   "text": f"Vorrichtung {artnr} angelegt" + (f" ({ortname(ort)})" if ort else "")}}], wer=wer or "server", intern=True)
    return d


def kiste_binden(db, kid, abk, ag, m="", wer=""):
    """Freie Rüstkiste an Auftrag/AG binden. Ein Auftrag darf mehrere Kisten haben."""
    k, v = db.hole("kisten", kid)
    if not k:
        raise LookupError(f"Rüstkiste {kid} gibt es nicht")
    abk, ag = str(abk or "").strip(), str(ag or "").strip()
    if not abk:
        raise ValueError("Auftrag (ABK) fehlt")
    a = k.get("auftrag") or {}
    if a and (str(a.get("abk")), str(a.get("ag"))) != (abk, ag):
        raise ValueError(f"Rüstkiste {kid} gehört noch zu ABK {a.get('abk')} AG {a.get('ag')} – erst freigeben")
    db.schreiben([{"op": "update", "c": "kisten", "id": kid, "ifVersion": v,
                   "d": {"auftrag": {"abk": abk, "ag": ag, "m": str(m or "")}, "status": "belegt", "gebunden": jetzt()}},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Rüstkiste",
                   "text": f"{kid} an ABK {abk} AG {ag}" + (f" (#{m})" if m else "")}}], wer=wer)
    return {"ok": True}


def kiste_freigeben(db, kid, wer=""):
    k, v = db.hole("kisten", kid)
    if not k:
        raise LookupError(f"Rüstkiste {kid} gibt es nicht")
    n = len(kiste_inhalt(db, kid))
    if n:
        raise ValueError(f"In Rüstkiste {kid} liegen noch {n} Werkzeuge – erst einlagern, umsetzen oder zerlegen")
    db.schreiben([{"op": "update", "c": "kisten", "id": kid, "ifVersion": v,
                   "d": {"auftrag": None, "status": "frei", "gebunden": {"__delete__": True}}},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Rüstkiste", "text": f"{kid} freigegeben"}}], wer=wer)
    return {"ok": True}


def wartung_faellig(a):
    """'faellig', 'bald' (ab 90 % des Intervalls) oder None. Intervall in Aufbauten (Spannzyklen)."""
    try:
        alle = int((a or {}).get("wartung_alle") or 0)
    except (TypeError, ValueError):
        return None
    n = ((a or {}).get("zyklen") or {}).get("seit_wartung", 0)
    if alle <= 0:
        return None
    return "faellig" if n >= alle else "bald" if n >= 0.9 * alle else None


def aufnahme_wartung(db, uid, notiz="", wer=""):
    """Wartung/Prüfung einer Aufnahme erfassen (z. B. Spannkraft und Rundlauf geprüft): Zähler „seit Wartung“ auf 0."""
    uid = _chip(uid) or str(uid or "")
    a, v = db.hole("aufnahmen", uid)
    if not a:
        raise LookupError(f"Aufnahme {uid} gibt es nicht")
    notiz = str(notiz or "").strip()[:300]
    z = dict(a.get("zyklen") or {})
    stand = z.get("aufbau", 0)
    z["seit_wartung"], z["letzte_wartung"] = 0, jetzt()
    w = (a.get("wartungen") or []) + [{"ts": z["letzte_wartung"], "bei_aufbau": stand, "notiz": notiz}]
    db.schreiben([{"op": "update", "c": "aufnahmen", "id": uid, "ifVersion": v, "d": {"zyklen": z, "wartungen": w[-50:]}},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Wartung",
                   "text": f"Aufnahme {a.get('bez') or ''} (Chip …{uid[-5:]}) gewartet bei {stand} Aufbauten" + (f": {notiz}" if notiz else "")}}],
                 wer=wer, intern=True)
    return {"ok": True, "bei_aufbau": stand}


INVENTAR_ROLLEN = {"werkzeugraum", "lager"}   # dazu Admin: Inventar der Aufnahmen pflegen (Entscheidung 19.12.2026: nur Hinweis bei Wartung)


def aufnahme_inventar(db, uid, j, rollen=(), admin=False, wer=""):
    """Inventar einer Aufnahme pflegen. j["aktion"]:
      speichern          inv (Inventarnummer, eindeutig), angeschafft_am (JJJJ-MM-TT) – nur die mitgeschickten Felder
      ausmustern         grund (Pflicht); nur wenn kein Werkzeug auf der Aufnahme aufgebaut ist
      wieder_in_betrieb  macht eine Ausmusterung rückgängig
    Ausgemusterte Aufnahmen bleiben mit Zählern und Wartungen erhalten (Nachweis), tauchen aber nicht mehr zum Aufbauen auf."""
    if not (admin or set(rollen) & INVENTAR_ROLLEN):
        raise PermissionError("Inventar pflegen dürfen Werkzeugraum, Lager/Einkauf und Admin")
    uid = _chip(uid) or str(uid or "")
    a, v = db.hole("aufnahmen", uid)
    if not a:
        raise LookupError(f"Aufnahme {uid} gibt es nicht")
    name = f"{a.get('bez') or 'Aufnahme'} (Chip …{uid[-5:]})"
    aktion = str((j or {}).get("aktion") or "speichern")
    d, text = {}, ""
    if aktion == "speichern":
        if "inv" in j:
            inv = str(j.get("inv") or "").strip()[:30]
            if inv:
                for i in db.finde("aufnahmen", lambda x: str(x.get("inv") or "").strip().casefold() == inv.casefold()):
                    if i != uid:
                        raise ValueError(f"Inventarnummer {inv} hat schon eine andere Aufnahme (Chip …{i[-5:]})")
            d["inv"] = inv
        if "angeschafft_am" in j:
            roh = str(j.get("angeschafft_am") or "").strip()
            if roh:
                try:
                    tag = datetime.strptime(roh, "%Y-%m-%d").date()
                except ValueError:
                    raise ValueError("Anschaffungsdatum als JJJJ-MM-TT angeben")
                if tag > datetime.now(timezone.utc).date():
                    raise ValueError("Das Anschaffungsdatum liegt in der Zukunft")
            d["angeschafft_am"] = roh or {"__delete__": True}
        if not d:
            raise ValueError("Nichts zu speichern")
        text = f"{name}: Inventar gespeichert" + (f", Inv. {d['inv']}" if d.get("inv") else "")
    elif aktion == "ausmustern":
        if a.get("aktiv") is False:
            raise ValueError(f"{name} ist schon ausgemustert")
        e = db.hole("exemplare", uid)[0]
        if e and e.get("aktiv", True) is not False:
            raise ValueError(f"Auf der Aufnahme ist noch KPW {e.get('kw')} aufgebaut – erst zerlegen")
        grund = str(j.get("grund") or "").strip()
        if len(grund) < 3:
            raise ValueError("Grund der Ausmusterung angeben")
        d = {"aktiv": False, "ausgemustert_am": jetzt()[:10], "ausmusterung_grund": grund[:200]}
        text = f"{name} ausgemustert: {grund[:200]}"
    elif aktion == "wieder_in_betrieb":
        if a.get("aktiv") is not False:
            raise ValueError(f"{name} ist nicht ausgemustert")
        d = {"aktiv": True, "ausgemustert_am": {"__delete__": True}, "ausmusterung_grund": {"__delete__": True}}
        text = f"{name} wieder in Betrieb genommen"
    else:
        raise ValueError("aktion muss speichern, ausmustern oder wieder_in_betrieb sein")
    db.schreiben([{"op": "update", "c": "aufnahmen", "id": uid, "ifVersion": v, "d": d},
                  {"op": "add", "c": "buchungen", "d": {"ts": jetzt(), "typ": "Inventar", "text": text}}], wer=wer, intern=True)
    return {"ok": True, "text": text}


def kennung_zuordnen(db, ziel, kennung, wer=""):
    """Weitere Kennung (z. B. RFID-UID) für eine Rüstkiste oder einen Ort. Eine Kennung gehört genau einem Objekt."""
    kn = kennung_norm(kennung)
    if len(kn) < 4:
        raise ValueError("Kennung zu kurz")
    c = "kisten" if KISTE_RE.fullmatch(str(ziel)) else "vorrichtungen" if db.hole("vorrichtungen", str(ziel))[0] else "orte"
    d, v = db.hole(c, ziel)
    if not d:
        raise LookupError(f"{ziel} gibt es nicht")
    for cc in ("kisten", "orte", "vorrichtungen"):
        for i in db.finde(cc, lambda x: kn in (x.get("kennungen") or [])):
            if i != ziel:
                raise ValueError(f"Kennung gehört schon zu {i}")
    if _chip(kn) and (db.hole("exemplare", _chip(kn))[0] or db.hole("aufnahmen", _chip(kn))[0]):
        raise ValueError("Diese UID ist ein Werkzeug-Chip")
    if kn in (d.get("kennungen") or []):
        return {"ok": True}
    db.schreiben([{"op": "update", "c": c, "id": ziel, "ifVersion": v, "d": {"kennungen": (d.get("kennungen") or []) + [kn]}}],
                 wer=wer, intern=True)
    return {"ok": True}


def maschinen_bekannt(db):
    """Maschinennummern, die in FINDUS vorkommen: Maschine der Aufträge und Exemplare, die an einer Maschine stehen
    (ort = vierstellige Nummer). Eine eigene Maschinenliste gibt es nicht, sie kommt aus Prodat über die Aufträge."""
    nr = set()
    for i in db.finde("auftraege", lambda d: True):
        m = str((db.hole("auftraege", i)[0] or {}).get("m") or "").strip()
        if m:
            nr.add(m)
    for i in db.finde("exemplare", lambda d: bool(re.fullmatch(r"\d{4}", str(d.get("ort") or "")))):
        nr.add(str(db.hole("exemplare", i)[0]["ort"]))
    return sorted(nr)


def etiketten_pdf(db, art, ids=None, von=None, bis=None, unter=None, format=None, start=1):
    """PDF mit Etiketten für Rüstkisten (art=kiste) oder Orte (art=ort)."""
    if art == "kiste":
        if not ids and von:
            ids = [f"RK-{n:05d}" for n in range(int(von), int(bis or von) + 1)]
        ids = [i for i in ids or [] if db.hole("kisten", i)[0]]
        et = [etiketten.etikett_kiste(i) for i in ids]
    elif art == "ort":
        alle = {i: db.hole("orte", i)[0] for i in db.finde("orte", lambda d: True)}
        if unter:
            def drunter(i):
                e = alle.get(i, {}).get("eltern")
                while e:
                    if e == unter:
                        return True
                    e = alle.get(e, {}).get("eltern")
                return False
            ids = sorted(i for i in alle if drunter(i) and alle[i].get("art") == "fach") or sorted(i for i in alle if drunter(i))
        et = []
        for i in ids or []:
            d = alle.get(i)
            if not d:
                continue
            kette, e = [], d.get("eltern")
            while e and e in alle:
                kette.insert(0, alle[e].get("name") or e)
                e = alle[e].get("eltern")
            fuss = "" if re.fullmatch(r"[A-Z]+-\d+-\d+", i) else " · ".join(kette)
            et.append(etiketten.etikett_ort(i, fuss, {"bereich": "Bereich", "regal": "Regal", "fach": "Fach"}.get(d.get("art"), "Ort")))
    elif art == "vorrichtung":
        et = []
        for i in ids or sorted(db.finde("vorrichtungen", lambda d: True)):
            d = db.hole("vorrichtungen", i)[0]
            if d:
                et.append(etiketten.etikett_vorrichtung(i, d.get("bez", "")))
    elif art == "maschine":
        nr = ids or maschinen_bekannt(db)
        nr = sorted({str(i).strip().upper() for i in nr if re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z-]{0,11}", str(i).strip())})
        et = [etiketten.etikett_maschine(i) for i in nr]
    else:
        raise ValueError("art muss kiste, ort, vorrichtung oder maschine sein")
    if not et:
        raise LookupError("keine passenden Einträge für Etiketten")
    return etiketten.pdf_etiketten(et, format or etiketten.STANDARD_FORMAT[art], int(start or 1))


# ------------------------------------------------------------------ App-Update (Android)
APP_TYP = "application/vnd.android.package-archive"


def _app_info_pruefen(info):
    """version.json der App: nur eine signierte App mit Versionsnummer und Prüfsumme wird angeboten."""
    if not isinstance(info, dict) or not info.get("signiert"):
        return None
    try:
        code = int(info["versionCode"])
    except (KeyError, TypeError, ValueError):
        return None
    sha = str(info.get("sha256", "")).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", sha):
        return None
    return {"versionCode": code, "versionName": str(info.get("versionName") or code), "sha256": sha}


def app_pakete(ordner):
    """Alle App-Stände im Ordner: findus-app*.zip (so wie von GitHub Actions heruntergeladen)
    oder lose findus.apk + version.json. Liefert [(info, lesen)] – lesen() gibt die APK-Bytes."""
    import zipfile
    funde = []
    if not ordner or not os.path.isdir(ordner):
        return funde
    for n in sorted(os.listdir(ordner)):
        pfad = os.path.join(ordner, n)
        if n.lower().endswith(".zip"):
            try:
                with zipfile.ZipFile(pfad) as z:
                    namen = {os.path.basename(x): x for x in z.namelist()}
                    if "version.json" not in namen or "findus.apk" not in namen:
                        continue
                    info = _app_info_pruefen(json.loads(z.read(namen["version.json"])))
            except (zipfile.BadZipFile, OSError, ValueError):
                continue
            if info:
                funde.append((info, lambda p=pfad, m=namen["findus.apk"]: zipfile.ZipFile(p).read(m)))
    lose = os.path.join(ordner, "version.json"), os.path.join(ordner, "findus.apk")
    if all(os.path.isfile(x) for x in lose):
        try:
            with open(lose[0], encoding="utf-8") as f:
                info = _app_info_pruefen(json.load(f))
        except (OSError, ValueError):
            info = None
        if info:
            funde.append((info, lambda p=lose[1]: open(p, "rb").read()))
    return funde


def app_neueste(ordner):
    """Höchste Version im Ordner, deren APK zur Prüfsumme passt – oder (None, None)."""
    for info, lesen in sorted(app_pakete(ordner), key=lambda x: -x[0]["versionCode"]):
        try:
            apk = lesen()
        except OSError:
            continue
        if hashlib.sha256(apk).hexdigest() == info["sha256"]:
            return dict(info, groesse=len(apk)), apk
    return None, None


# ------------------------------------------------------------------ HTTP
class H(BaseHTTPRequestHandler):
    db: DB = None
    zoller_aus = {}      # Gerät (KST) → Ordner für Messaufträge; der erste Eintrag ist der Standard
    haenel_aus = None
    app_ordner = None    # Ordner mit dem aktuellen App-Stand (findus-app.zip von GitHub)
    foto_ordner = None   # Ordner der Rüstfotos (None = fotos.ordner())
    server_version = "FINDUS"

    def log_message(self, fmt, *a):
        sys.stderr.write("%s %s\n" % (jetzt(), fmt % a))

    def antwort(self, code, obj=None, typ="application/json; charset=utf-8", body=None, kopf=(), cache="no-store"):
        b = body if body is not None else json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", typ)
        self.send_header("Content-Length", str(len(b)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        for k, v in kopf:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)

    def token(self):
        c = http.cookies.SimpleCookie(self.headers.get("Cookie", ""))
        return c["findus"].value if "findus" in c else None

    def lesen(self, maxb=2_000_000):
        n = int(self.headers.get("Content-Length") or 0)
        if n > maxb:
            raise ValueError("zu groß")
        return self.rfile.read(n) if n else b""

    def do_GET(self):
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            return self.datei("index.html", "text/html; charset=utf-8")
        if u.path.startswith("/static/"):
            n = os.path.basename(u.path)
            typ = {"svg": "image/svg+xml", "png": "image/png", "js": "text/javascript; charset=utf-8",
                   "css": "text/css; charset=utf-8",
                   "ttf": "font/ttf", "woff2": "font/woff2"}.get(n.rsplit(".", 1)[-1], "application/octet-stream")
            return self.datei(n, typ)
        if u.path in ("/app/version.json", "/app/findus.apk"):
            # ohne Anmeldung: die App fragt beim Start nach einer neueren Version
            info, apk = app_neueste(H.app_ordner)
            if not info:
                return self.antwort(404, {"fehler": "keine App zum Verteilen auf dem Server"})
            if u.path.endswith(".json"):
                return self.antwort(200, info)
            return self.antwort(200, body=apk, typ=APP_TYP,
                                kopf=[("Content-Disposition", f'attachment; filename="findus-{info["versionName"]}.apk"')])
        me = self.db.sitzung(self.token())
        if u.path == "/api/me":
            return self.antwort(200, me) if me else self.antwort(401, {"fehler": "nicht angemeldet"})
        if not me:
            return self.antwort(401, {"fehler": "nicht angemeldet"})
        if u.path == "/api/sync":
            qs = parse_qs(u.query)
            seit = int((qs.get("since") or ["0"])[0])
            nur = set(filter(None, (qs.get("c") or [""])[0].split(","))) or None
            return self.antwort(200, self.db.sync(seit, nur))
        if u.path == "/api/werkzeugliste":
            ident = (parse_qs(u.query).get("ident") or [""])[0]
            return self.antwort(200, self.db.werkzeugliste(ident))
        if u.path == "/api/ersatz/offen":
            # Für die Hintergrund-Abfrage der Android-App (Meldung bei neuer Ersatzanforderung, ohne Google-Dienste)
            if not (me["admin"] or "werkzeugraum" in me["rollen"]):
                return self.antwort(403, {"fehler": "nur Werkzeugraum"})
            offen = [a for a in ersatz.liste(self.db) if a.get("status") == "offen"]
            return self.antwort(200, {"offen": [{"id": a["id"], "text": ersatz.push_text(a), "steht": bool(a.get("steht"))} for a in offen]})
        if u.path == "/api/zoller":
            return self.antwort(200, {"geraete": zoller_geraete(H.zoller_aus)})
        if u.path == "/api/ncprogramm":
            nr = (parse_qs(u.query).get("nr") or [""])[0].strip().upper()
            d, v = self.db.hole(ncprogramm.SAMMLUNG, nr)
            if d is None:
                return self.antwort(404, {"fehler": f"NC-Programm {nr} unbekannt"})
            return self.antwort(200, d | {"v": v, "je_maschine": ncprogramm.stand_je_maschine(d)})
        if u.path == "/api/datenqualitaet":
            return self.antwort(200, dq.uebersicht(self.db))
        if u.path == "/api/importlauf":
            try:
                nr = int((parse_qs(u.query).get("nr") or ["0"])[0])
            except ValueError:
                return self.antwort(400, {"fehler": "nr fehlt"})
            return self.antwort(200, {"nr": nr, "aenderungen": dq.lauf_aenderungen(self.db, nr)})
        m_foto = re.fullmatch(r"/api/foto/(F-\d{6})\.jpg", u.path)
        if m_foto:
            p = fotos.datei_pfad(self.db, m_foto.group(1), klein=(parse_qs(u.query).get("k") or [""])[0] == "1", wo=H.foto_ordner)
            if not p:
                return self.antwort(404, {"fehler": "Foto nicht gefunden"})
            with open(p, "rb") as f:     # Fotos ändern sich nie (neue Fassung = neues Foto) → darf zwischengespeichert werden
                return self.antwort(200, body=f.read(), typ="image/jpeg", cache="private, max-age=31536000, immutable")
        if u.path == "/api/scan":
            code = (parse_qs(u.query).get("code") or [""])[0]
            r = scan_aufloesen(self.db, code)
            if r["typ"] == "kiste":
                r["inhalt"] = kiste_inhalt(self.db, r["id"])
            return self.antwort(200, r)
        if u.path == "/api/etiketten.pdf":
            qs = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                pdf = etiketten_pdf(self.db, qs.get("art"), [x for x in qs.get("ids", "").split(",") if x],
                                    qs.get("von"), qs.get("bis"), qs.get("unter"), qs.get("format"), qs.get("start", 1))
            except LookupError as e:
                return self.antwort(404, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
            return self.antwort(200, body=pdf, typ="application/pdf",
                                kopf=[("Content-Disposition", f'inline; filename="FINDUS-Etiketten-{qs.get("art")}.pdf"')])
        if u.path == "/api/etiketten/formate":
            return self.antwort(200, {"formate": {k: f["name"] for k, f in etiketten.FORMATE.items()},
                                      "standard": etiketten.STANDARD_FORMAT})
        if u.path == "/api/benutzer":
            if not me["admin"]:
                return self.antwort(403, {"fehler": "nur Administrator"})
            return self.antwort(200, {"benutzer": self.db.benutzer_liste(),
                                      "rollen": [{"id": k, "name": v[0], "schreiben": v[1], "text": v[2]} for k, v in ROLLEN.items()]})
        if u.path == "/api/profiles":
            ids = [x for x in (parse_qs(u.query).get("ids") or [""])[0].split(",") if x]
            return self.antwort(200, self.db.namen(ids))
        self.antwort(404, {"fehler": "unbekannt"})

    def datei(self, name, typ):
        p = os.path.join(STATIC, name)
        if not os.path.isfile(p):
            return self.antwort(404, {"fehler": "Datei fehlt"})
        with open(p, "rb") as f:
            self.antwort(200, body=f.read(), typ=typ)

    def do_POST(self):
        u = urlparse(self.path)
        try:
            roh = self.lesen(64_000_000 if u.path == "/api/ncprogramm/ablegen" else 16_000_000 if u.path == "/api/foto" else 2_000_000)
        except ValueError:
            return self.antwort(413, {"fehler": "zu groß"})
        if u.path.endswith("/toolMeasurementResult"):
            txt = roh.decode("utf-8", "replace")
            erg = zoller_auswerten(self.db, txt)
            zoller_roh_speichern(self.db, txt, erg)
            self.log_message("Zoller: %s", erg)
            return self.antwort(200, {"ergebnis": erg})
        if u.path == "/api/login":
            try:
                j = json.loads(roh or b"{}")
            except ValueError:
                return self.antwort(400, {"fehler": "ungültig"})
            tok = self.db.login(str(j.get("kuerzel", "")).strip().lower(), str(j.get("passwort", "")))
            if not tok:
                time.sleep(1)
                return self.antwort(401, {"fehler": "Kürzel oder Passwort falsch"})
            sec = "; Secure" if self.headers.get("X-Forwarded-Proto") == "https" else ""
            return self.antwort(200, self.db.sitzung(tok), kopf=[(
                "Set-Cookie", f"findus={tok}; HttpOnly; SameSite=Lax; Path=/; Max-Age={SITZUNG_H*3600}{sec}")])
        me = self.db.sitzung(self.token())
        if not me:
            return self.antwort(401, {"fehler": "nicht angemeldet"})
        if u.path == "/api/logout":
            self.db.logout(self.token())
            return self.antwort(200, {}, kopf=[("Set-Cookie", "findus=; Path=/; Max-Age=0")])
        if u.path == "/api/benutzer":
            if not me["admin"]:
                return self.antwort(403, {"fehler": "nur Administrator"})
            try:
                j = json.loads(roh or b"{}")
                r = self.db.benutzer_speichern(j.get("kuerzel"), j.get("name"), j.get("rollen") or [],
                                               j.get("aktiv", True), j.get("passwort") or None, wer=me["id"])
                self.log_message("Benutzer %s gespeichert von %s: %s", r["kuerzel"], me["id"], ",".join(r["rollen"]))
                return self.antwort(200, r)
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
        if u.path == "/api/passwort":
            try:
                j = json.loads(roh or b"{}")
                self.db.passwort_aendern(me["id"], str(j.get("alt", "")), str(j.get("neu", "")))
                return self.antwort(200, {})
            except PermissionError as e:
                time.sleep(1)
                return self.antwort(403, {"fehler": str(e)})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
        if u.path == "/api/write":
            if not me["schreiben"]:
                return self.antwort(403, {"fehler": "nur Leserechte"})
            try:
                ops = json.loads(roh).get("ops") or []
                res = self.db.schreiben(ops, wer=me["id"], browser=True)
                if H.haenel_aus:
                    for op, r in zip(ops, res):
                        if op.get("c") == "lagerbelege" and op.get("op") == "add":
                            try:
                                haenel_job_schreiben(self.db, H.haenel_aus, r["id"])
                            except OSError as e:
                                self.log_message("Hänel-Auftrag nicht geschrieben: %s", e)
                return self.antwort(200, {"res": res})
            except KeyError as e:
                return self.antwort(409, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
        if u.path == "/api/datenqualitaet/pruefen":
            if not (me["admin"] or "werkzeugraum" in me["rollen"]):
                return self.antwort(403, {"fehler": "nur Admin oder Werkzeugraum"})
            return self.antwort(200, {"offen": dq.pruefen(self.db)})
        aktionen = {
            "/api/nummern": lambda j: {"ids": nummern_vergeben(self.db, str(j.get("kreis", "")), j.get("anzahl", 1), wer=me["id"])},
            "/api/einbau": lambda j: einbau(self.db, j.get("chip"), j.get("maschine"), bool(j.get("trotzdem")), j.get("platz"), j.get("magazin"), wer=me["id"]),
            "/api/platz": lambda j: {"platz": naechster_platz(self.db, str(j.get("maschine", "")), str(j.get("magazin") or "1"))},
            "/api/bewegen": lambda j: bewegen(self.db, j.get("was"), j.get("nach"), wer=me["id"]),
            "/api/kiste/binden": lambda j: kiste_binden(self.db, str(j.get("kiste", "")), j.get("abk"), j.get("ag"), j.get("m"), wer=me["id"]),
            "/api/kiste/freigeben": lambda j: kiste_freigeben(self.db, str(j.get("kiste", "")), wer=me["id"]),
            "/api/kennung": lambda j: kennung_zuordnen(self.db, str(j.get("id", "")), j.get("kennung"), wer=me["id"]),
            "/api/aufnahme/wartung": lambda j: aufnahme_wartung(self.db, j.get("uid"), j.get("notiz"), wer=me["id"]),
            "/api/aufnahme/inventar": lambda j: aufnahme_inventar(self.db, j.get("uid"), j, rollen=me["rollen"], admin=me["admin"], wer=me["id"]),
            "/api/vorrichtung": lambda j: vorrichtung_anlegen(self.db, j.get("artnr"), j.get("bez"), j.get("ort"), wer=me["id"]),
            "/api/ruestplan/fuehrend": lambda j: ruestplan.fuehrend_setzen(self.db, j.get("id"), j.get("fuehrend"), me),
            "/api/foto": lambda j: fotos.ablegen(self.db, j, H.foto_ordner),
            "/api/foto/aendern": lambda j: fotos.aendern(self.db, j.get("id"), j, me),
            "/api/ersatz": lambda j: ersatz.anfordern(self.db, j, chip=chip_aus(self.db, j.get("chip")), wer=me["id"]),
            "/api/ersatz/bearbeiten": lambda j: ersatz.bearbeiten(self.db, j, chip=chip_aus(self.db, j.get("chip")),
                                                                  rollen=me["rollen"], admin=me["admin"], wer=me["id"]),
        }
        if u.path in aktionen:
            if not me["schreiben"]:
                return self.antwort(403, {"fehler": "nur Leserechte"})
            try:
                return self.antwort(200, aktionen[u.path](json.loads(roh or b"{}")))
            except KeyError as e:          # Versionskonflikt: inzwischen von jemand anderem geändert
                return self.antwort(409, {"fehler": str(e).strip("'\"")})
            except PermissionError as e:
                return self.antwort(403, {"fehler": str(e)})
            except LookupError as e:
                return self.antwort(404, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
            except OSError as e:           # z. B. Foto-Ordner nicht beschreibbar
                self.log_message("%s: %s", u.path, e)
                return self.antwort(503, {"fehler": "Speichern auf dem Server nicht möglich – bitte Bescheid geben"})
        if u.path in ("/api/ncprogramm/ablegen", "/api/ncprogramm/uebertragen"):
            # Ablegen: Rohtext der NC-Datei im Body, ?datei=…&maschine=…&nr=… (maschine = zurück von dieser Maschine)
            if not (me["admin"] or set(me["rollen"]) & {"programmierer", "einrichter"}):
                return self.antwort(403, {"fehler": "nur Programmierer, Einrichter oder Admin"})
            qs = {k: v[0] for k, v in parse_qs(u.query).items()}
            try:
                if u.path.endswith("/ablegen"):
                    if not qs.get("maschine") and not (me["admin"] or "programmierer" in me["rollen"]):
                        return self.antwort(403, {"fehler": "neue Fassungen legt der Programmierer ab; Einrichter nur mit maschine="})
                    r = ncprogramm.ablegen(self.db, ncprogramm.text_aus_bytes(roh), qs.get("datei", ""), qs.get("maschine"), qs.get("nr"))
                else:
                    j = json.loads(roh or b"{}")
                    r = ncprogramm.uebertragen(self.db, str(j.get("nr", "")), j.get("maschine"), j.get("index"))
                return self.antwort(200, r)
            except KeyError as e:
                return self.antwort(409, {"fehler": str(e).strip("'\"")})
            except LookupError as e:
                return self.antwort(404, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
        if u.path == "/api/zoller/zurueckziehen":
            if not me["schreiben"]:
                return self.antwort(403, {"fehler": "nur Leserechte"})
            try:
                j = json.loads(roh or b"{}")
                return self.antwort(200, zoller_zurueckziehen(self.db, str(j.get("uid", "")), wer=me["id"]))
            except LookupError as e:
                return self.antwort(404, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
        if u.path == "/api/zoller/einmessen":
            if not me["schreiben"]:
                return self.antwort(403, {"fehler": "nur Leserechte"})
            try:
                j = json.loads(roh or b"{}")
                return self.antwort(200, zoller_einmessen(self.db, H.zoller_aus, str(j.get("uid", "")),
                                                          str(j.get("geraet") or ""), bool(j.get("neu")), wer=me["id"]))
            except LookupError as e:
                return self.antwort(404, {"fehler": str(e).strip("'\"")})
            except (ValueError, TypeError) as e:
                return self.antwort(400, {"fehler": str(e)})
            except OSError as e:
                self.log_message("Zoller-Messauftrag nicht geschrieben: %s", e)
                return self.antwort(503, {"fehler": "Zoller-Ordner nicht erreichbar – Messauftrag nicht geschrieben"})
        self.antwort(404, {"fehler": "unbekannt"})


def pruefen_regelmaessig(db, takt):
    time.sleep(30)                                    # Start nicht verzögern
    while True:
        try:
            offen = dq.pruefen(db)
            sys.stderr.write(f"{jetzt()} Datenqualität: {sum(offen.values())} offene Befunde\n")
        except Exception as e:
            sys.stderr.write(f"{jetzt()} Datenqualität: Prüfung fehlgeschlagen: {e}\n")
        time.sleep(takt)


def main():
    ap = argparse.ArgumentParser(description="FINDUS-Server")
    ap.add_argument("--db", default=os.environ.get("FINDUS_DB", "sqlite:findus.db"),
                    help="postgresql://benutzer:passwort@host/datenbank  oder  sqlite:datei.db (nur Test)")
    ap.add_argument("--host", default="127.0.0.1", help="hinter Reverse-Proxy: 127.0.0.1 lassen")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--init", action="store_true", help="Tabellen anlegen")
    ap.add_argument("--benutzer-anlegen", nargs=3, metavar=("KUERZEL", "NAME", "ROLLE"),
                    help="ROLLE: eine oder mehrere, kommagetrennt (" + ", ".join(ROLLEN) + "); Passwort wird abgefragt")
    ap.add_argument("--import", dest="imp", metavar="DATEI", help="Testdaten (JSON) laden")
    ap.add_argument("--zoller-ein", metavar="ORDNER", action="append",
                    help="Ordner, in den ein Zoller Ist-Daten (XML) legt – wird alle 5 s gelesen. Mehrfach angeben für mehrere Zoller. "
                         "Standard: Umgebungsvariable FINDUS_ZOLLER_EIN (mehrere mit ; getrennt)")
    ap.add_argument("--zoller-aus", metavar="[KST=]ORDNER", action="append",
                    help="Ordner für Messaufträge (Soll-Daten) an einen Zoller, z. B. 7229=/mnt/zoller7229/SollDaten. "
                         "Mehrfach angeben für mehrere Zoller; der erste ist der Standard. Standard: FINDUS_ZOLLER_AUS (mit ; getrennt)")
    ap.add_argument("--zoller-ab", metavar="JJJJ-MM-TT", help="nur Ist-Dateien ab diesem Datum einlesen (Standard: heute)")
    ap.add_argument("--app-ordner", metavar="ORDNER", default=os.environ.get("FINDUS_APP_DIR") or os.path.join(HIER, "app"),
                    help="Ordner mit findus-app.zip (Download aus GitHub Actions) – Handys bieten das Update an")
    ap.add_argument("--foto-ordner", metavar="ORDNER", default=None,
                    help="Ordner der Rüstfotos (Standard: FINDUS_FOTO_DIR, sonst <FINDUS_DATEN>/fotos) – in die Sicherung aufnehmen")
    ap.add_argument("--haenel-aus", metavar="ORDNER",
                    help="Ordner, in den der Hänel .job-Aufträge liest. OHNE diese Angabe werden Lagerbelege nur vorbereitet (Testphase). NICHT zusammen mit Lagerabgängen in Prodat verwenden: Prodat schickt den Hänel-Auftrag dann selbst (doppelte Buchung).")
    ap.add_argument("--beleg-kennung", choices=["findus", "benutzer"], default="findus",
                    help="Kennung im Hänel-Auftrag: FINDUS-00001 (Standard) oder <Kürzel>-00001")
    ap.add_argument("--ergaenzen", action="store_true",
                    help="mit --import ohne --quelle: vorhandene Einträge ergänzen statt ersetzen (alter Weg)")
    ap.add_argument("--quelle", choices=sorted(dq.QUELLEN),
                    help="mit --import: Abgleich mit Herkunft, Feldhoheit und Änderungsprotokoll (empfohlen). "
                         "In der Quelle fehlende Datensätze werden als entfallen markiert, nicht gelöscht")
    ap.add_argument("--probe", action="store_true", help="mit --quelle: nur anzeigen und protokollieren, nichts schreiben")
    ap.add_argument("--entfallen-ok", action="store_true",
                    help="mit --quelle: auch dann übernehmen, wenn mehr als 20 %% der Datensätze entfallen würden")
    ap.add_argument("--pruefen", action="store_true", help="Regelkatalog Datenqualität jetzt ausführen und Befunde ausgeben")
    ap.add_argument("--pruefen-takt", type=int, default=60, metavar="MIN",
                    help="Server: Regelkatalog alle MIN Minuten prüfen (0 = aus, Standard 60)")
    a = ap.parse_args()
    db = DB(a.db)
    db.init()
    if a.benutzer_anlegen:
        import getpass
        k, n, r = a.benutzer_anlegen
        pw = os.environ.get("FINDUS_PW") or getpass.getpass(f"Passwort für {k}: ")
        try:
            db.benutzer_anlegen(k.lower(), n, r, pw)
        except ValueError as e:
            sys.exit(str(e))
        print(f"Benutzer {k} angelegt ({', '.join(rollen_pruefen(r))})")
        return
    if a.imp:
        daten = json.load(open(a.imp, encoding="utf-8"))
        if a.quelle:
            erg = dq.abgleichen(db, daten, a.quelle, datei=os.path.basename(a.imp), probe=a.probe, entfallen_ok=a.entfallen_ok)
            print(dq.bericht(erg))
            if erg["status"] == "abgebrochen":
                sys.exit(2)
            if erg["status"] == "ok":
                print("Datenqualität:", ", ".join(f"{r} {n}" for r, n in dq.pruefen(db).items()) or "keine Befunde")
            return
        ops = [{"op": "merge" if a.ergaenzen else "set", "c": c, "id": i, "d": d} for c, docs in daten.items() for i, d in docs.items()]
        for k in range(0, len(ops), 200):
            db.schreiben(ops[k:k + 200], wer="import")
        print(f"{len(ops)} Dokumente importiert (ohne Abgleich – für Stammdaten besser --quelle verwenden)")
        return
    if a.pruefen:
        offen = dq.pruefen(db)
        for r in dq.REGELN:
            if offen.get(r.id):
                print(f"{r.id}  {r.schwere:8s} {offen[r.id]:6d}  {r.titel}")
        print(f"{sum(offen.values())} offene Befunde" if offen else "keine Befunde")
        return
    if a.init:
        print("Tabellen angelegt")
        return
    H.db = db
    H.zoller_aus = zoller_ausgaenge(a.zoller_aus or _liste(os.environ.get("FINDUS_ZOLLER_AUS")))
    zoller_ein = a.zoller_ein or _liste(os.environ.get("FINDUS_ZOLLER_EIN"))
    H.haenel_aus = a.haenel_aus
    H.app_ordner = a.app_ordner
    H.foto_ordner = a.foto_ordner or fotos.ordner()
    print(f"Rüstfotos: {H.foto_ordner}")
    app_info, _ = app_neueste(a.app_ordner)
    print(f"App-Update: {'Version ' + app_info['versionName'] + ' wird angeboten' if app_info else 'keine signierte App in ' + a.app_ordner}")
    global BELEG_KENNUNG
    BELEG_KENNUNG = a.beleg_kennung
    print(f"Hänel-Aufträge: {'nach ' + a.haenel_aus if a.haenel_aus else 'nur vorbereitet (Testphase, keine Datei)'}")
    ab = datetime.strptime(a.zoller_ab, "%Y-%m-%d").timestamp() if a.zoller_ab else \
        datetime.now().replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
    for ordner in zoller_ein:
        threading.Thread(target=zoller_ordner_beobachten, args=(db, ordner, 5, ab), daemon=True).start()
        print(f"Zoller-Ist-Daten aus {ordner}")
    for geraet, ordner in H.zoller_aus.items():
        print(f"Zoller-Messaufträge für {geraet} nach {ordner}")
    if a.pruefen_takt > 0:
        threading.Thread(target=pruefen_regelmaessig, args=(db, a.pruefen_takt * 60), daemon=True).start()
        print(f"Datenqualität: Prüfung alle {a.pruefen_takt} min")
    srv = ThreadingHTTPServer((a.host, a.port), H)
    print(f"FINDUS läuft auf http://{a.host}:{a.port}  (Datenbank: {'PostgreSQL' if db.pg else 'SQLite'})")
    srv.serve_forever()


if __name__ == "__main__":
    main()
