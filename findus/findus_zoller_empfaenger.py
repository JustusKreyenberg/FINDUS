#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FINDUS – Empfänger für Zoller-Messergebnisse (ersetzt den VF-Adapter „Receiver“).

Zoller Pilot schickt nach dem Messen die Ist-Daten per HTTP POST (Zoller-XML).
Ausgelöst wird das in Pilot über
  - „Ausgabe der Daten zur Maschine“ (Modul Einrichteblatt messen / DNC-Betrieb) oder
  - den Dienst DNC-Manager (Modul Werkzeug messen / einstellen),
jeweils mit einem Ein-/Ausgabegerät, dessen URL auf diesen Dienst zeigt.

Der Pfad ist absichtlich derselbe wie bei VF, damit in Pilot nur der Hostname/Port geändert wird:
  POST http://<findus-host>:8080/CM3Core.Adapters.SettingDevice.Receiver/api/v1/toolMeasurementResult?settingDeviceId=<ID>
(Jeder Pfad, der auf /toolMeasurementResult endet, wird angenommen.)

Was passiert mit einer Sendung:
  1. Rohdaten werden sofort als Datei gespeichert (eingang/), dann geparst.
  2. Je Schneide (Step): ToolId, Position, ZActual, XActual, RadiusActual, Angle1/2Actual,
     MeasuredActual, MeasureEndTime.
  3. Die Chip-UID steht im LongComment (JSON {"uid": "..."} oder einfach die UID im Text).
  4. Speichern in PostgreSQL: findus.zoller_eingang, findus.zoller_messung und – wenn das
     Exemplar bekannt ist – findus.messwert (Werkzeugpass).
  5. Datei nach archiv/ bzw. fehler/ verschieben.
  6. Optional (Parallelbetrieb mit VF): Sendung unverändert an VF weiterleiten (--weiterleiten).

Abhängigkeiten: Python ≥ 3.9, psycopg 3 (pip install "psycopg[binary]"). Ohne --dsn läuft der
Dienst ohne Datenbank und legt nur Dateien + JSON ab (zum Ausprobieren).

Aufruf:
  python3 findus_zoller_empfaenger.py --port 8080 --ordner D:\\FINDUS\\zoller \\
      --dsn "postgresql://findus:***@dbserver/findus" [--weiterleiten http://vf-host/CM3Core.Adapters.SettingDevice.Receiver/api/v1/toolMeasurementResult]
"""
import argparse, datetime as dt, json, logging, os, re, shutil, sys, threading, urllib.parse, urllib.request
import xml.etree.ElementTree as ET
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UID_RE = re.compile(r"\bE0(?::?[0-9A-Fa-f]{2}){7}\b")
log = logging.getLogger("findus.zoller")


# ------------------------------------------------------------------ Parsen
def _lokal(tag):
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else tag

def _kind(el, name):
    for c in el:
        if _lokal(c.tag) == name:
            return c
    return None

def _text(el, name):
    c = _kind(el, name)
    return c.text.strip() if c is not None and c.text and c.text.strip() else None

def _zahl(s):
    if s is None:
        return None
    try:
        return float(s.replace(",", "."))
    except ValueError:
        return None

def _zeit(s):
    if not s:
        return None
    try:
        t = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return t if t.tzinfo else t.astimezone()   # ohne Zone = Ortszeit des Servers
    except ValueError:
        return None

def uid_normalisieren(s):
    hexs = re.sub(r"[^0-9A-Fa-f]", "", s).upper()
    return ":".join(hexs[i:i + 2] for i in range(0, 16, 2)) if len(hexs) == 16 else None

def uid_aus_kommentar(text):
    """UID aus LongComment: JSON {"uid": ...} (auch verschachtelt) oder UID irgendwo im Text."""
    if not text:
        return None
    try:
        obj = json.loads(text)
        stapel = [obj]
        while stapel:
            o = stapel.pop()
            if isinstance(o, dict):
                for k, v in o.items():
                    if k.lower() in ("uid", "chip", "chipuid", "chip_uid") and isinstance(v, str):
                        u = uid_normalisieren(v)
                        if u:
                            return u
                    stapel.append(v)
            elif isinstance(o, list):
                stapel.extend(o)
    except (ValueError, TypeError):
        pass
    m = UID_RE.search(text)
    return uid_normalisieren(m.group(0)) if m else None

def parse_zoller_xml(daten: bytes):
    """Liefert eine Liste von Werkzeugen: {tool_id, uid, long_comment, schneiden:[...]}."""
    wurzel = ET.fromstring(daten)
    werkzeuge = []
    for el in wurzel.iter():
        if _lokal(el.tag) != "Tool" or _kind(el, "ToolId") is None:
            continue
        if not any(_lokal(c.tag) == "Step" for c in el) and _kind(el, "LongComment") is None:
            continue   # reiner Verweis (z. B. ToolInList/Tool nur mit ToolId)
        lc = _text(el, "LongComment")
        schneiden = []
        for st in el:
            if _lokal(st.tag) != "Step":
                continue
            schneiden.append(dict(
                schneide=int(_zahl(_text(st, "Position")) or 1),
                laenge_z=_zahl(_text(st, "ZActual")),
                laenge_x=_zahl(_text(st, "XActual")),
                radius=_zahl(_text(st, "RadiusActual")),
                winkel1=_zahl(_text(st, "Angle1Actual")),
                winkel2=_zahl(_text(st, "Angle2Actual")),
                gemessen=_text(st, "MeasuredActual") == "1",
                messende=_zeit(_text(st, "MeasureEndTime")),
            ))
        werkzeuge.append(dict(tool_id=_text(el, "ToolId"), uid=uid_aus_kommentar(lc), long_comment=lc, schneiden=schneiden))
    return werkzeuge

def pruefen(werkzeuge, fenster_min):
    """Plausibilität wie bei VF, aber nichts wird verworfen – nur markiert."""
    jetzt = dt.datetime.now(dt.timezone.utc)
    for w in werkzeuge:
        for s in w["schneiden"]:
            h = []
            if not s["gemessen"]:
                h.append("Schneide nicht gemessen (MeasuredActual ≠ 1)")
            if s["messende"] and fenster_min and abs((jetzt - s["messende"]).total_seconds()) > fenster_min * 60:
                h.append(f"Messzeit außerhalb {fenster_min} min")
            if w["uid"] is None:
                h.append("keine Chip-UID im LongComment")
            s["hinweis"] = "; ".join(h) or None
    return werkzeuge


# ------------------------------------------------------------------ Datenbank
class Datenbank:
    def __init__(self, dsn):
        import psycopg   # erst hier, damit der Dienst ohne DB testbar bleibt
        self.psycopg = psycopg
        self.dsn = dsn
        self.lock = threading.Lock()

    def speichern(self, geraet, datei, status, meldung, roh, werkzeuge):
        """Eine Transaktion je Sendung. Gibt (eingang_id, anzahl_messwerte) zurück."""
        with self.lock, self.psycopg.connect(self.dsn) as con, con.cursor() as cur:
            cur.execute("INSERT INTO findus.zoller_eingang (geraet, datei, status, meldung, roh_xml) "
                        "VALUES (%s,%s,%s,%s,%s) RETURNING id", (geraet, datei, status, meldung, roh))
            eid = cur.fetchone()[0]
            n = 0
            for w in werkzeuge:
                bekannt = False
                if w["uid"]:
                    cur.execute("SELECT 1 FROM findus.exemplar WHERE uid=%s AND zerlegt IS NULL", (w["uid"],))
                    bekannt = cur.fetchone() is not None
                for s in w["schneiden"]:
                    cur.execute(
                        "INSERT INTO findus.zoller_messung (eingang_id, tool_id, uid, schneide, laenge_z, laenge_x, radius, "
                        "winkel1, winkel2, gemessen, messende, hinweis) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id",
                        (eid, w["tool_id"], w["uid"], s["schneide"], s["laenge_z"], s["laenge_x"], s["radius"],
                         s["winkel1"], s["winkel2"], s["gemessen"], s["messende"], s["hinweis"]))
                    mid = cur.fetchone()[0]
                    if bekannt and s["gemessen"]:
                        cur.execute(
                            "INSERT INTO findus.messwert (uid, ts, quelle, schneide, laenge_z, laenge_x, radius, winkel1, winkel2, "
                            "zoller_messung_id) VALUES (%s, COALESCE(%s, now()), %s, %s, %s, %s, %s, %s, %s, %s)",
                            (w["uid"], s["messende"], f"Zoller {geraet}", s["schneide"], s["laenge_z"], s["laenge_x"],
                             s["radius"], s["winkel1"], s["winkel2"], mid))
                        n += 1
            return eid, n


# ------------------------------------------------------------------ Dienst
class Empfaenger:
    def __init__(self, ordner, db=None, weiterleiten=None, fenster_min=10):
        self.ordner, self.db, self.weiterleiten, self.fenster_min = ordner, db, weiterleiten, fenster_min
        for u in ("eingang", "archiv", "fehler"):
            os.makedirs(os.path.join(ordner, u), exist_ok=True)

    def verarbeiten(self, geraet, roh: bytes):
        stempel = dt.datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        name = f"{stempel}_{re.sub(r'[^A-Za-z0-9_-]', '_', geraet or 'unbekannt')}.xml"
        pfad = os.path.join(self.ordner, "eingang", name)
        with open(pfad, "wb") as f:
            f.write(roh)                                   # 1. zuerst sichern
        try:
            werkzeuge = pruefen(parse_zoller_xml(roh), self.fenster_min)
            alle = [s for w in werkzeuge for s in w["schneiden"]]
            if not werkzeuge:
                status, meldung = "fehler", "kein Werkzeug (Tool mit ToolId) im XML gefunden"
            elif any(s["hinweis"] for s in alle):
                einzel = {t for s in alle if s["hinweis"] for t in s["hinweis"].split("; ")}
                status, meldung = "teilweise", "; ".join(sorted(einzel))
            else:
                status, meldung = "ok", None
            n = 0
            if self.db:
                _, n = self.db.speichern(geraet, name, status, meldung, roh.decode("utf-8", "replace"), werkzeuge)
            with open(pfad[:-4] + ".json", "w", encoding="utf-8") as f:
                json.dump(dict(geraet=geraet, status=status, meldung=meldung, werkzeuge=werkzeuge), f,
                          ensure_ascii=False, indent=1, default=str)
            ziel = "fehler" if status == "fehler" else "archiv"
            log.info("%s: %s, %d Werkzeug(e), %d Messwert(e) im Werkzeugpass%s", name, status, len(werkzeuge), n,
                     f" – {meldung}" if meldung else "")
        except Exception as e:                             # Parse- oder DB-Fehler: Datei bleibt erhalten
            status, meldung, ziel, werkzeuge = "fehler", f"{type(e).__name__}: {e}", "fehler", []
            log.exception("%s: Fehler", name)
        for p in (pfad, pfad[:-4] + ".json"):
            if os.path.exists(p):
                shutil.move(p, os.path.join(self.ordner, ziel, os.path.basename(p)))
        if self.weiterleiten:
            threading.Thread(target=self._an_vf, args=(geraet, roh), daemon=True).start()
        return status, meldung, werkzeuge

    def _an_vf(self, geraet, roh):
        url = self.weiterleiten + ("&" if "?" in self.weiterleiten else "?") + "settingDeviceId=" + urllib.parse.quote(geraet or "")
        try:
            req = urllib.request.Request(url, data=roh, method="POST", headers={"Content-Type": "application/xml"})
            with urllib.request.urlopen(req, timeout=15) as r:
                log.info("an VF weitergeleitet: HTTP %s", r.status)
        except Exception as e:
            log.warning("Weiterleitung an VF fehlgeschlagen: %s", e)


def handler_fuer(empf: Empfaenger):
    class H(BaseHTTPRequestHandler):
        def _antwort(self, code, obj):
            body = json.dumps(obj, ensure_ascii=False, default=str).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            self._antwort(200, {"dienst": "FINDUS Zoller-Empfänger", "status": "läuft"})

        def do_POST(self):
            teile = urllib.parse.urlsplit(self.path)
            if not teile.path.rstrip("/").endswith("toolMeasurementResult"):
                return self._antwort(404, {"fehler": "unbekannter Pfad"})
            geraet = urllib.parse.parse_qs(teile.query).get("settingDeviceId", [""])[0]
            laenge = int(self.headers.get("Content-Length") or 0)
            roh = self.rfile.read(laenge) if laenge else b""
            status, meldung, werkzeuge = empf.verarbeiten(geraet, roh)
            # Zoller bekommt immer 200, solange die Daten gesichert sind – sonst wiederholt Pilot evtl. endlos.
            self._antwort(200, {"status": status, "meldung": meldung, "werkzeuge": len(werkzeuge)})

        def log_message(self, fmt, *args):
            log.debug("%s – " + fmt, self.client_address[0], *args)
    return H


def main(argv=None):
    ap = argparse.ArgumentParser(description="FINDUS Zoller-Empfänger")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--ordner", default="zoller_daten", help="Ablage für eingang/, archiv/, fehler/")
    ap.add_argument("--dsn", default=os.environ.get("FINDUS_DSN"), help="PostgreSQL-Verbindung (oder Umgebungsvariable FINDUS_DSN)")
    ap.add_argument("--weiterleiten", help="Parallelbetrieb: Sendung zusätzlich an diese VF-URL schicken")
    ap.add_argument("--fenster", type=int, default=10, help="Plausibilität: max. Minuten zwischen MeasureEndTime und Empfang (0 = aus)")
    ap.add_argument("--datei", help="Nur eine XML-Datei einlesen (Test/Nachimport), kein Server")
    ap.add_argument("--geraet", default="Zoller_01", help="settingDeviceId für --datei")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    db = Datenbank(a.dsn) if a.dsn else None
    if not db:
        log.warning("Ohne --dsn: nur Dateiablage, keine Datenbank.")
    empf = Empfaenger(a.ordner, db, a.weiterleiten, a.fenster)
    if a.datei:
        with open(a.datei, "rb") as f:
            st, meldung, w = empf.verarbeiten(a.geraet, f.read())
        print(json.dumps(dict(status=st, meldung=meldung, werkzeuge=w), ensure_ascii=False, indent=1, default=str))
        return
    srv = ThreadingHTTPServer((a.host, a.port), handler_fuer(empf))
    log.info("Empfänger läuft auf Port %d – Pfad …/toolMeasurementResult?settingDeviceId=…", a.port)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
