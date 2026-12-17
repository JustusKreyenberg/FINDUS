# -*- coding: utf-8 -*-
"""
FINDUS – Importabgleich und Datenqualität.

Ein Import läuft in vier Schritten:  Quelle → Eingangsprüfung → Abgleich (Unterschiede) → Übernahme.

  Herkunft     Jeder importierte Datensatz trägt das Feld "_herkunft":
                 {"quelle": "wintool", "lauf": 12, "am": "...", "hash": "...", ["entfallen": "..."]}
  Feldhoheit   Die Quelle führt alle Felder, die sie liefert. Ausnahme: die Felder in FINDUS_FELDER führt
               FINDUS selbst (z. B. Phase eines Auftrags, Kennzeichen Standardwerkzeug); kein Import überschreibt sie.
               Ein Feld, das die Quelle nicht mehr liefert, verschwindet auch in FINDUS.
  Unverändert  Gleiche Prüfsumme → nichts schreiben. Die Geräte laden dann auch nichts neu.
  Entfallen    Fehlt ein Datensatz in einer vollständigen Quelle, wird er nicht gelöscht, sondern
               als "_herkunft.entfallen" markiert. Taucht er wieder auf, verschwindet die Markierung.
  Schutz       Würde ein Lauf mehr als 20 % (mindestens 20) Datensätze einer Sammlung als entfallen markieren,
               bricht er ab (abgeschnittener Export, falscher Ordner). Absichtlich: --entfallen-ok.
  Fremde Quelle  Gehört ein Datensatz schon einer anderen Quelle, wird er nicht überschrieben (abgelehnt).
  Probelauf    --probe zeigt und protokolliert, was sich ändern würde, ohne etwas zu schreiben.

Jeder Lauf steht in der Tabelle importlauf, seine Änderungen in importaenderung.
Danach prüft der Regelkatalog (REGELN) die ganze Datenbank und schreibt die Befunde in die Tabelle befund.
Die Prüfung läuft außerdem stündlich im Server und auf Wunsch mit  server.py --pruefen.

Nur Standardbibliothek. Wird von server.py benutzt, braucht dessen DB-Klasse.
"""
import os
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _zeit(t):
    try:
        return datetime.fromisoformat(str(t).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


# ------------------------------------------------------------------ Quellen und Feldhoheit
QUELLEN = {
    "wintool": {
        "titel": "WinTool-Export (wintool_import.py)",
        "sammlungen": {"kpw", "werkzeuglisten", "ncmaschinen", "komponenten"},
        "vollstaendig": True,          # der Export enthält immer alles → Fehlendes ist entfallen
        "max_alter_h": 7 * 24,
    },
    "prodat_auftraege": {
        "titel": "Prodat-Aufträge (prodat_auftraege.sql → auftraege_import.py)",
        "sammlungen": {"auftraege"},
        "vollstaendig": True,          # alle offenen AG der nächsten 6 Wochen → Fehlendes ist erledigt/gesperrt/verschoben
        "max_alter_h": 24,
        # Aufträge aus Importen vor dem 13.12.2026 tragen noch keine _herkunft, aber quelle = prodat
        "alt_erkennen": lambda c, d: d.get("quelle") == "prodat",
    },
    "verbrauch": {
        "titel": "Verbrauchswerkzeuge (verbrauch_import.py: Hänel, Prodat-Bestand, WinTool)",
        "sammlungen": {"verbrauch"},
        "vollstaendig": True,
        "max_alter_h": 30 * 24,
    },
    "prodat_rueckmeldungen": {
        "titel": "Prodat-Rückmeldungen (prodat_rueckmeldungen.sql → kennzahlen_import.py)",
        "sammlungen": {"rueckmeldungen"},
        "vollstaendig": False,         # gleitendes Zeitfenster: ältere Rückmeldungen bleiben stehen
        "max_alter_h": 24,
    },
    "prodat_preise": {
        "titel": "Prodat-Preise Werkzeugartikel (prodat_preise.sql → kennzahlen_import.py)",
        "sammlungen": {"preise"},
        "vollstaendig": False,         # letzter bekannter Preis bleibt, auch wenn der Artikel nicht mehr bestellt wird
        "max_alter_h": 30 * 24,
    },
}

# Felder, die FINDUS führt. Ein Import lässt sie stehen, auch wenn die Quelle sie liefern sollte.
FINDUS_FELDER = {
    "kpw": {"standard"},                    # Kennzeichen Standardwerkzeug
    "auftraege": {"phase", "wkz", "wl"},    # Fortschritt, Werkzeugliste des Auftrags inkl. Standzeiten
    "verbrauch": set(),                     # Bestand führt (noch) die Quelle: Hänel/Prodat, siehe README
    "werkzeuglisten": set(), "ncmaschinen": set(), "komponenten": set(),
    "rueckmeldungen": set(), "preise": set(),
}

# Schlüsselfeld je Sammlung (muss zur ID passen) und Pflichtfelder der Eingangsprüfung
SCHLUESSEL = {"kpw": "id", "werkzeuglisten": "id", "ncmaschinen": "code", "komponenten": "nr",
              "auftraege": "doc", "verbrauch": "art", "rueckmeldungen": "id", "preise": "art"}
PFLICHT = {"kpw": ("id",), "werkzeuglisten": ("ident",), "ncmaschinen": ("code",), "komponenten": ("nr",),
           "auftraege": ("abk", "ag", "m"), "verbrauch": ("art",),
           "rueckmeldungen": ("id", "abk", "ag", "kst"), "preise": ("art", "preis")}

ENTFALLEN_ANTEIL = 0.20
ENTFALLEN_MIN = 20
PORTION = 200


def pruefsumme(d):
    return hashlib.sha1(json.dumps(d, sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:12]


def eingang_pruefen(c, i, d):
    """Blockierende Fehler eines einzelnen Datensatzes (sonst None). Alles Weitere prüft der Regelkatalog."""
    if not isinstance(d, dict):
        return "kein Objekt"
    if not i or len(i) > 200:
        return "ungültige ID"
    for f in PFLICHT.get(c, ()):
        if d.get(f) in (None, ""):
            return f"Pflichtfeld {f} fehlt"
    s = SCHLUESSEL.get(c)
    if s and d.get(s) not in (None, "") and str(d[s]) != i:
        return f"ID {i} passt nicht zu {s} = {d[s]}"
    if "_herkunft" in d:
        return "Feld _herkunft darf nicht aus der Quelle kommen"
    return None


def _kurz(v):
    if isinstance(v, str):
        return v if len(v) <= 60 else v[:57] + "…"
    if v is None or isinstance(v, (bool, int, float)):
        return v
    return f"<{type(v).__name__}>"


def unterschiede(alt, neu, max_felder=30):
    aus = []
    for k in sorted(set(alt) | set(neu)):
        if k == "_herkunft" or alt.get(k) == neu.get(k):
            continue
        aus.append({"feld": k, "alt": _kurz(alt.get(k)), "neu": _kurz(neu.get(k))})
        if len(aus) >= max_felder:
            aus.append({"feld": "…", "alt": None, "neu": None})
            break
    return aus


# ------------------------------------------------------------------ Datenbankzugriffe
def _alle(db, c):
    """{id: (daten, version)} aller nicht gelöschten Dokumente einer Sammlung."""
    with db.lock:
        rows = db.q("SELECT id,daten,version FROM {T}dokument WHERE sammlung=? AND NOT ist_geloescht", (c,), all=True)
        db.con.commit()
    return {r[0]: (db.lade(r[1]), r[2]) for r in rows}


def _lauf_beginnen(db, quelle, datei, ts, probe):
    with db.lock:
        if db.pg:
            nr = db.q("INSERT INTO {T}importlauf(quelle,datei,beginn_am,status) VALUES(?,?,?,?) RETURNING nr",
                      (quelle, datei, ts, "probe" if probe else "laeuft"), one=True)[0]
        else:
            nr = db.q("INSERT INTO {T}importlauf(quelle,datei,beginn_am,status) VALUES(?,?,?,?)",
                      (quelle, datei, ts, "probe" if probe else "laeuft")).lastrowid
        db.con.commit()
    return nr


def _lauf_beenden(db, nr, status, z, meldung, aenderungen):
    with db.lock:
        try:
            for c, i, art, felder in aenderungen:
                db.q("INSERT INTO {T}importaenderung(importlauf_nr,sammlung,dokument_id,aenderungsart,felder) VALUES(?,?,?,?,CAST(? AS {J}))",
                     (nr, c, i, art, json.dumps(felder, ensure_ascii=False) if felder is not None else None))
            db.q("UPDATE {T}importlauf SET ende_am=?,status=?,anzahl_neu=?,anzahl_geaendert=?,anzahl_unveraendert=?,anzahl_entfallen=?,anzahl_wieder_da=?,"
                 "anzahl_abgelehnt=?,meldung=? WHERE nr=?",
                 (jetzt(), status, z["neu"], z["geaendert"], z["unveraendert"], z["entfallen"], z["wieder_da"],
                  z["abgelehnt"], meldung, nr))
            db.con.commit()
        except Exception:
            db.con.rollback()
            raise


# ------------------------------------------------------------------ Abgleich
def _baue(c, quelle, lauf, ts, neu, alt):
    """Neues Dokument aus Quelldaten + FINDUS-eigenen Feldern des alten Dokuments."""
    eigene = {k: alt[k] for k in FINDUS_FELDER.get(c, ()) if alt and k in alt}
    return {**neu, **eigene, "_herkunft": {"quelle": quelle, "lauf": lauf, "am": ts, "hash": pruefsumme(neu)}}


def _gehoert(q, quelle, c, d):
    h = d.get("_herkunft") or {}
    if h.get("quelle"):
        return h["quelle"] == quelle
    f = q.get("alt_erkennen")
    return bool(f and f(c, d))


def abgleichen(db, daten, quelle, datei="", probe=False, entfallen_ok=False):
    """Importdatei (wie --import: {sammlung: {id: daten}}) mit der Datenbank abgleichen und übernehmen.
    Gibt {"lauf", "status", "zaehler", "meldung", "je_sammlung"} zurück. Wirft ValueError bei falscher Quelle."""
    if quelle not in QUELLEN:
        raise ValueError(f"unbekannte Quelle {quelle!r}, bekannt: {', '.join(sorted(QUELLEN))}")
    q = QUELLEN[quelle]
    fremd = set(daten) - q["sammlungen"]
    if fremd:
        raise ValueError(f"Quelle {quelle} liefert keine Sammlung(en) {', '.join(sorted(fremd))}")
    ts = jetzt()
    lauf = _lauf_beginnen(db, quelle, datei, ts, probe)
    z = Counter(neu=0, geaendert=0, unveraendert=0, entfallen=0, wieder_da=0, abgelehnt=0)
    aenderungen, auftraege, je_sammlung, hinweise = [], [], {}, []
    uebernommen = 0
    for c in sorted(daten):
        zc = Counter()
        docs = {str(i): d for i, d in (daten[c] or {}).items()}
        bestand = _alle(db, c)
        eigene_ids = {i for i, (d, _) in bestand.items() if _gehoert(q, quelle, c, d)}
        for i, neu in docs.items():
            grund = eingang_pruefen(c, i, neu)
            alt, ver = bestand.get(i, (None, None))
            aq = ((alt or {}).get("_herkunft") or {}).get("quelle")
            if not grund and aq and aq != quelle:
                grund = f"Datensatz gehört der Quelle {aq}"
            if grund:
                zc["abgelehnt"] += 1
                aenderungen.append((c, i, "abgelehnt", [{"grund": grund}]))
                continue
            herk = (alt or {}).get("_herkunft") or {}
            if alt is not None and herk.get("hash") == pruefsumme(neu) and not herk.get("entfallen"):
                zc["unveraendert"] += 1
                continue
            doc = _baue(c, quelle, lauf, ts, neu, alt)
            if alt is None:
                art, felder = "neu", None
            else:
                art = "wieder_da" if herk.get("entfallen") else "geaendert"
                felder = unterschiede(alt, doc)
                if art == "geaendert" and not felder:   # nur Herkunft ergänzt (erster Lauf nach Umstellung)
                    art = None
                    uebernommen += 1
            if art:
                zc[art] += 1
                aenderungen.append((c, i, art, felder))
            else:
                zc["unveraendert"] += 1
            auftraege.append((c, i, neu, ver))
        weg = []
        if q["vollstaendig"]:
            for i in sorted(eigene_ids - set(docs)):
                alt, ver = bestand[i]
                if (alt.get("_herkunft") or {}).get("entfallen"):
                    continue
                weg.append((c, i, ver))
                zc["entfallen"] += 1
                aenderungen.append((c, i, "entfallen", None))
        grenze = max(ENTFALLEN_MIN, ENTFALLEN_ANTEIL * len(eigene_ids))
        if zc["entfallen"] > grenze and not entfallen_ok:
            hinweise.append(f"{c}: {zc['entfallen']} von {len(eigene_ids)} Datensätzen würden entfallen "
                            f"(Grenze {int(grenze)}) – Export vollständig? Absichtlich: --entfallen-ok")
        je_sammlung[c] = dict(zc)
        z.update(zc)
        auftraege += [(c, i, None, ver) for c, i, ver in weg]

    if hinweise:
        status, meldung = "abgebrochen", "Nichts übernommen. " + " ".join(hinweise)
    else:
        status = "probe" if probe else "ok"
        meldung = (f"Probelauf, nichts geschrieben. " if probe else "") + \
                  (f"{uebernommen} Datensätze ohne Änderung übernommen (Herkunft ergänzt)." if uebernommen else "")
        if not probe:
            try:
                _schreiben(db, quelle, lauf, ts, auftraege)
            except Exception as e:
                _lauf_beenden(db, lauf, "abgebrochen", z, f"Fehler beim Schreiben: {e}", aenderungen)
                raise
    _lauf_beenden(db, lauf, status, z, meldung.strip() or None, aenderungen)
    return {"lauf": lauf, "status": status, "zaehler": dict(z), "meldung": meldung.strip(), "je_sammlung": je_sammlung}


def _schreiben(db, quelle, lauf, ts, auftraege):
    """Portionsweise schreiben, jede Portion mit Versionsprüfung. Hat jemand in FINDUS zwischendurch ein
    Dokument geändert (z. B. Standardwerkzeug gesetzt), wird es frisch gelesen und einzeln neu aufgebaut,
    damit die FINDUS-eigenen Felder erhalten bleiben."""
    def bauen(c, i, neu, ver, frisch):
        if frisch:
            alt, ver = db.hole(c, i)
        else:
            alt = _cache.get((c, i))
        if neu is None:
            if alt is None:
                return None
            herk = dict(alt.get("_herkunft") or {})
            herk.update(quelle=quelle, entfallen=ts, lauf_entfallen=lauf)
            op = {"op": "update", "c": c, "id": i, "d": {"_herkunft": herk}}
        else:
            op = {"op": "set", "c": c, "id": i, "d": _baue(c, quelle, lauf, ts, neu, alt)}
        if ver is not None:
            op["ifVersion"] = ver
        return op

    # aktueller Stand für alle betroffenen Dokumente (einmal je Sammlung gelesen)
    _cache = {}
    for c in {a[0] for a in auftraege}:
        for i, (d, _) in _alle(db, c).items():
            _cache[(c, i)] = d
    wer = f"import:{quelle}"
    for k in range(0, len(auftraege), PORTION):
        teil = auftraege[k:k + PORTION]
        ops = [o for o in (bauen(c, i, neu, ver, False) for c, i, neu, ver in teil) if o]
        try:
            db.schreiben(ops, wer=wer)
        except KeyError:                              # Versionskonflikt in der Portion → einzeln, frisch gelesen
            for c, i, neu, ver in teil:
                op = bauen(c, i, neu, ver, True)
                if op:
                    db.schreiben([op], wer=wer)


# ------------------------------------------------------------------ Regelkatalog
class Regel:
    def __init__(self, id, titel, schwere, sammlung, zustaendig, beschreibung, fn):
        self.id, self.titel, self.schwere, self.sammlung = id, titel, schwere, sammlung
        self.zustaendig, self.beschreibung, self.fn = zustaendig, beschreibung, fn

    def info(self):
        return {k: getattr(self, k) for k in ("id", "titel", "schwere", "sammlung", "zustaendig", "beschreibung")}


REGELN = []


def regel(id, titel, schwere, sammlung, zustaendig, beschreibung):
    def deko(fn):
        REGELN.append(Regel(id, titel, schwere, sammlung, zustaendig, beschreibung, fn))
        return fn
    return deko


def _herk(d):
    return d.get("_herkunft") or {}


def _aktiv(d):
    """Quelldatensatz, der in der Quelle noch vorhanden ist."""
    return not _herk(d).get("entfallen")


def _zahl(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


class Kontext:
    """Alle Dokumente der geprüften Sammlungen, einmal gelesen."""
    SAMMLUNGEN = ("kpw", "werkzeuglisten", "auftraege", "exemplare", "verbrauch", "komponenten", "ncmaschinen", "ncprogramme")

    def __init__(self, db):
        self.db = db
        self.d = {c: {i: d for i, (d, _) in _alle(db, c).items()} for c in self.SAMMLUNGEN}
        self.wl_je_nc = defaultdict(list)
        for i, w in self.d["werkzeuglisten"].items():
            if w.get("ident") and _aktiv(w):
                self.wl_je_nc[w["ident"]].append(i)
        self.kpw_in_wl = {str(p.get("kw")) for w in self.d["werkzeuglisten"].values() if _aktiv(w)
                          for p in w.get("pos") or []}
        self.kpw_mit_exemplar = {str(e.get("kw")) for e in self.d["exemplare"].values() if e.get("aktiv", True)}
        with db.lock:
            rows = db.q("SELECT quelle,status,beginn_am,ende_am FROM {T}importlauf WHERE status<>'probe' ORDER BY nr", all=True)
            db.con.commit()
        self.laeufe = rows


def _offen(a):
    return (a.get("phase") or "offen") != "fertig"


@regel("DQ01", "Werkzeugliste verweist auf unbekanntes KPW", "fehler", "werkzeuglisten", "Programmierer",
       "Eine Position der Werkzeugliste nennt ein Komplettwerkzeug, das es in FINDUS nicht gibt oder das in WinTool entfallen ist.")
def _dq01(k):
    for i, w in k.d["werkzeuglisten"].items():
        if not _aktiv(w):
            continue
        fehlt = sorted({str(p.get("kw")) for p in w.get("pos") or []
                        if p.get("kw") and (str(p["kw"]) not in k.d["kpw"] or not _aktiv(k.d["kpw"][str(p["kw"])]))})
        if fehlt:
            yield i, f"NC {w.get('ident')}: KPW {', '.join(fehlt[:10])}{' …' if len(fehlt) > 10 else ''} fehlt"


@regel("DQ02", "Auftrag mit NC-Nummer ohne Werkzeugliste", "warnung", "auftraege", "Programmierer",
       "Offener Arbeitsgang mit NC-Programmnummer, für die es keine Werkzeugliste gibt. Der Werkzeugraum kann nicht vorbereiten.")
def _dq02(k):
    for i, a in k.d["auftraege"].items():
        if (a.get("nc") and _offen(a) and _aktiv(a) and not a.get("wkz") and a["nc"] not in k.wl_je_nc
                and not (k.d["ncprogramme"].get(a["nc"]) or {}).get("staende")):
            yield i, f"ABK {a.get('abk')} AG {a.get('ag')}: keine Werkzeugliste zu NC {a['nc']}"


@regel("DQ03", "Auftrag in Prodat nicht mehr offen, in FINDUS noch offen", "warnung", "auftraege", "Werkzeugraum",
       "Der Arbeitsgang fehlt im letzten Prodat-Import (erledigt, gesperrt oder später als 6 Wochen), steht in FINDUS aber nicht auf fertig.")
def _dq03(k):
    for i, a in k.d["auftraege"].items():
        if _herk(a).get("entfallen") and _offen(a):
            yield i, f"ABK {a.get('abk')} AG {a.get('ag')}: seit {_herk(a)['entfallen'][:10]} nicht mehr in Prodat, Phase {a.get('phase') or 'offen'}"


@regel("DQ04", "Exemplar zu unbekanntem KPW", "fehler", "exemplare", "Werkzeugraum",
       "Ein aufgebautes Werkzeug (Chip) verweist auf ein Komplettwerkzeug, das es in FINDUS nicht gibt.")
def _dq04(k):
    for i, e in k.d["exemplare"].items():
        if e.get("aktiv", True) and e.get("kw") and str(e["kw"]) not in k.d["kpw"]:
            yield i, f"Chip …{i[-5:]}: KPW {e['kw']} unbekannt"


@regel("DQ05", "KPW in WinTool entfallen, Exemplar noch aufgebaut", "fehler", "exemplare", "Werkzeugraum",
       "Das Komplettwerkzeug wurde in WinTool gelöscht, ein Exemplar ist aber noch aufgebaut oder auf einer Maschine.")
def _dq05(k):
    for i, e in k.d["exemplare"].items():
        kp = k.d["kpw"].get(str(e.get("kw")))
        if e.get("aktiv", True) and kp and not _aktiv(kp):
            yield i, f"Chip …{i[-5:]}: KPW {e['kw']} seit {_herk(kp)['entfallen'][:10]} nicht mehr in WinTool"


@regel("DQ06", "KPW ohne Stückliste", "warnung", "kpw", "Programmierer",
       "Komplettwerkzeug ohne Komponenten. Es kann weder montiert noch einer Aufnahme (Chip) zugeordnet werden.")
def _dq06(k):
    for i, p in k.d["kpw"].items():
        if _aktiv(p) and not p.get("komp"):
            yield i, f"KPW {i}: keine Stückliste"


@regel("DQ07", "Benutztes KPW ohne Messvorgabe", "hinweis", "kpw", "Programmierer",
       "Komplettwerkzeug, das in einer Werkzeugliste steht oder aufgebaut ist, hat keine Messvorgabe. Der Zoller-Messauftrag hat dann keine Sollwerte.")
def _dq07(k):
    for i, p in k.d["kpw"].items():
        if _aktiv(p) and not p.get("mess") and (i in k.kpw_in_wl or i in k.kpw_mit_exemplar):
            yield i, f"KPW {i}: keine Messvorgabe"


@regel("DQ08", "Messvorgabe unplausibel", "warnung", "kpw", "Programmierer",
       "Sollwert außerhalb der eigenen Toleranz (Min > Soll oder Max < Soll) oder Länge/Durchmesser negativ.")
def _dq08(k):
    for i, p in k.d["kpw"].items():
        if not _aktiv(p):
            continue
        for m in p.get("mess") or []:
            z, x = _zahl(m.get("z")), _zahl(m.get("x"))
            fehler = []
            if z is not None and z < 0: fehler.append("Z < 0")
            if x is not None and x < 0: fehler.append("Ø < 0")
            for soll, lo, hi, n in ((z, m.get("zmin"), m.get("zmax"), "Z"), (x, m.get("xmin"), m.get("xmax"), "Ø")):
                lo, hi = _zahl(lo), _zahl(hi)
                if soll is not None and lo is not None and lo > soll: fehler.append(f"{n}min > {n}")
                if soll is not None and hi is not None and hi < soll: fehler.append(f"{n}max < {n}")
            if fehler:
                yield i, f"KPW {i} Messpunkt {m.get('nr', 1)}: {', '.join(fehler)}"
                break


@regel("DQ09", "T-Nummer ≠ KPW-Nummer", "hinweis", "werkzeuglisten", "Programmierer",
       "In einer Werkzeugliste, die sonst T-Nummer = KPW-Nummer folgt (Fräsen), weichen einzelne Positionen ab. Für die Übertragung zur Maschine gilt T-Nummer = KPW-Nummer.")
def _dq09(k):
    for i, w in k.d["werkzeuglisten"].items():
        if not _aktiv(w):
            continue
        pos = [p for p in w.get("pos") or [] if p.get("t") not in (None, "") and str(p.get("kw", "")).isdigit()]
        ab = [f"T{p.get('t')}→{p.get('kw')}" for p in pos if _zahl(p["t"]) != _zahl(p["kw"])]
        # Nur Listen, die überwiegend T = KPW folgen (Fräsen). Drehlisten mit Revolverplätzen als T fallen heraus.
        if ab and len(ab) < len(pos) / 2:
            yield i, f"NC {w.get('ident')}: {len(ab)} Abweichung(en), z. B. {', '.join(ab[:3])}"


@regel("DQ10", "Mehrere Werkzeuglisten zu einer NC-Nummer", "hinweis", "werkzeuglisten", "Programmierer",
       "Zu einer NC-Programmnummer gibt es mehrere Werkzeuglisten. FINDUS nimmt die zuletzt geänderte.")
def _dq10(k):
    for nc, ids in k.wl_je_nc.items():
        if len(ids) > 1:
            yield nc, f"NC {nc}: {len(ids)} Werkzeuglisten ({', '.join(sorted(ids)[:5])})"


@regel("DQ11", "Verbrauchswerkzeug ohne Hänel-Nummer", "warnung", "verbrauch", "Lager/Einkauf",
       "Ohne harmonisierte Hänel-Nummer (art.ak_nrhl) kann FINDUS keinen Hänel-Auftrag erzeugen.")
def _dq11(k):
    v = {i: d for i, d in k.d["verbrauch"].items() if _aktiv(d)}
    if v and not any(d.get("hl") for d in v.values()):
        yield "*", "Hänel-Nummern fehlen ganz: prodat_haenel_nummern.sql ausführen und verbrauch_import.py neu laufen lassen"
        return
    for i, d in v.items():
        if not d.get("hl"):
            yield i, f"Artikel {i}: keine Hänel-Nummer"


@regel("DQ12", "Bestand Hänel ≠ Prodat", "hinweis", "verbrauch", "Lager/Einkauf",
       "Der Hänel-Bestand weicht vom Prodat-Bestand ab (Lagerort HU | WKZ).")
def _dq12(k):
    for i, d in k.d["verbrauch"].items():
        b, p = _zahl(d.get("bestand")), _zahl(d.get("bestand_prodat"))
        if _aktiv(d) and b is not None and p is not None and b != p and "ohne Hänel-Platz" not in str(d.get("lagerort")):
            yield i, f"Artikel {i}: Hänel {b:g}, Prodat {p:g}"


@regel("DQ13", "Verbrauchswerkzeug nur über die Bezeichnung erkannt", "hinweis", "verbrauch", "Werkzeugraum",
       "Kein WinTool-Satz zum Artikel; als schneidend erkannt nur über den Text. Bitte prüfen oder in WinTool/FINDUS als Komponente anlegen.")
def _dq13(k):
    for i, d in k.d["verbrauch"].items():
        if _aktiv(d) and d.get("erkannt") == "Text":
            yield i, f"Artikel {i}: Typ {d.get('typ')} nur aus der Bezeichnung"


@regel("DQ14", "Stücklistenposition ohne Komponentendaten", "hinweis", "kpw", "Programmierer",
       "Eine Position der Stückliste ist kein eigener WinTool-Artikel (Katalogteil) und hat in FINDUS weder Bezeichnung noch Komponentensatz.")
def _dq14(k):
    for i, p in k.d["kpw"].items():
        if not _aktiv(p):
            continue
        leer = [str(x.get("nr")) for x in p.get("komp") or [] if not x.get("bez") and str(x.get("nr")) not in k.d["komponenten"]]
        if leer:
            yield i, f"KPW {i}: {len(leer)} Position(en) ohne Daten ({', '.join(leer[:3])})"


@regel("DQ15", "Auftrag mit unplausiblen Plandaten", "warnung", "auftraege", "Meister/Fertigungsleitung",
       "Plan-Ende liegt vor Plan-Start oder die Menge ist nicht größer als 0.")
def _dq15(k):
    for i, a in k.d["auftraege"].items():
        if not (_aktiv(a) and _offen(a)):
            continue
        f = []
        if a.get("start") and a.get("ende") and str(a["ende"]) < str(a["start"]):
            f.append("Ende vor Start")
        if "menge" in a and (_zahl(a["menge"]) or 0) <= 0:
            f.append(f"Menge {a['menge']}")
        if f:
            yield i, f"ABK {a.get('abk')} AG {a.get('ag')}: {', '.join(f)}"


@regel("DQ16", "Exemplar gemessen ohne Messwert", "warnung", "exemplare", "Werkzeugraum",
       "Das Exemplar steht auf 'gemessen', hat aber keinen Messwert.")
def _dq16(k):
    for i, e in k.d["exemplare"].items():
        if e.get("aktiv", True) and e.get("messen") == "ok" and not e.get("mw"):
            yield i, f"Chip …{i[-5:]} (KPW {e.get('kw')}): gemessen, aber kein Messwert"


@regel("DQ17", "Stammdatensatz ohne Herkunft", "hinweis", "*", "Admin/IT",
       "In einer Sammlung, die aus einer Quelle kommt, gibt es Datensätze ohne Herkunft (z. B. Testdaten aus dem Prototyp oder vor der Umstellung importiert).")
def _dq17(k):
    for c in ("kpw", "werkzeuglisten", "komponenten", "ncmaschinen", "verbrauch", "auftraege"):
        docs = k.d[c]
        if not any("_herkunft" in d for d in docs.values()):
            continue                                  # Sammlung noch nie mit Herkunft importiert
        ohne = [i for i, d in docs.items() if "_herkunft" not in d and not (c == "auftraege" and d.get("quelle") != "prodat")]
        if ohne:
            yield f"{c}", f"{c}: {len(ohne)} Datensätze ohne Herkunft (z. B. {', '.join(sorted(ohne)[:3])})"


@regel("DQ18", "Import veraltet", "warnung", "importlauf", "Admin/IT",
       "Der letzte erfolgreiche Import einer Quelle ist älter als erlaubt (WinTool 7 Tage, Prodat-Aufträge 1 Tag, Verbrauch 30 Tage) oder lief noch nie.")
def _dq18(k):
    letzte = {}
    for quelle, status, start, ende in k.laeufe:
        if status == "ok":
            letzte[quelle] = ende or start
    for quelle, q in QUELLEN.items():
        t = _zeit(letzte.get(quelle))
        if t is None:
            yield quelle, f"{q['titel']}: noch kein erfolgreicher Lauf"
        elif datetime.now(timezone.utc) - t > timedelta(hours=q["max_alter_h"]):
            yield quelle, f"{q['titel']}: letzter Lauf {t.astimezone().strftime('%d.%m.%Y %H:%M')}"


@regel("DQ19", "Import abgebrochen", "fehler", "importlauf", "Admin/IT",
       "Der letzte Lauf einer Quelle wurde abgebrochen (z. B. zu viele entfallene Datensätze) oder hängt seit über einer Stunde.")
def _dq19(k):
    letzter = {}
    for quelle, status, start, ende in k.laeufe:
        letzter[quelle] = (status, start)
    for quelle, (status, start) in letzter.items():
        t = _zeit(start)
        if status == "abgebrochen":
            yield quelle, f"{quelle}: letzter Lauf abgebrochen"
        elif status == "laeuft" and t and datetime.now(timezone.utc) - t > timedelta(hours=1):
            yield quelle, f"{quelle}: Lauf hängt seit {t.astimezone().strftime('%d.%m.%Y %H:%M')}"


# ------------------------------------------------------------------ NC-Programme (ncprogramm.py, 14.12.2026)
def _neuester(p):
    st = p.get("staende") or []
    return max(st, key=lambda s: s["index"]) if st else None


@regel("DQ20", "NC-Programm ruft Werkzeug ohne gültige KPW-ID auf", "fehler", "ncprogramme", "Programmierer",
       "Im neuesten Stand eines abgelegten NC-Programms steht ein Werkzeugaufruf, der kein (aktives) KPW ist: unbekannte Nummer, Name oder entfallenes KPW. Platznummern alter Programme meldet DQ21.")
def _dq20(k):
    for i, p in k.d["ncprogramme"].items():
        s = _neuester(p)
        f = [b for b in (s or {}).get("befunde") or [] if b.get("schwere") == "fehler"]
        if f:
            yield i, f"NC {i} Index {s['index']}: " + "; ".join(b["text"] for b in f[:3]) + (" …" if len(f) > 3 else "")


@regel("DQ21", "NC-Programm ruft Werkzeuge über Platznummer oder Variable auf", "warnung", "ncprogramme", "Programmierer",
       "Altprogramm: Werkzeugaufruf über die Platznummer (T kleiner als der KPW-Nummernkreis) oder eine Variable. FINDUS kann daraus keine Werkzeugliste bilden; beim nächsten Überarbeiten auf KPW-ID umstellen (Regel_ToolCallName).")
def _dq21(k):
    for i, p in k.d["ncprogramme"].items():
        s = _neuester(p)
        w = [b for b in (s or {}).get("befunde") or [] if b.get("schwere") == "warnung" and ("Platznummer" in b["text"] or "Variable" in b["text"])]
        if w:
            yield i, f"NC {i} Index {s['index']}: {len(w)} Aufruf(e), z. B. {w[0]['text']}"


@regel("DQ22", "Maschine fährt nicht den neuesten Programmstand", "hinweis", "ncprogramme", "Programmierer",
       "An einer Maschine läuft ein älterer interner Index als der neueste – z. B. wurde das Programm an einer anderen Maschine optimiert. Prüfen, ob die Optimierung übernommen werden soll.")
def _dq22(k):
    for i, p in k.d["ncprogramme"].items():
        s = _neuester(p)
        alt = sorted(m for m, x in (p.get("maschinen") or {}).items() if s and x != s["index"])
        if alt:
            wo = f" (optimiert an {s['maschine']})" if s.get("maschine") else ""
            yield i, f"NC {i}: neuester Index {s['index']}{wo}, " + ", ".join(f"{m} auf {p['maschinen'][m]}" for m in alt)


@regel("DQ23", "Werkzeugliste aus dem NC-Programm weicht von WinTool ab", "hinweis", "ncprogramme", "Programmierer",
       "Parallellauf: Die von FINDUS aus dem Programm gelesene Werkzeugliste enthält andere KPW als die WinTool-Werkzeugliste derselben NC-Nummer. Zeigt, ob das Auslesen zuverlässig ist und ob WinTool gepflegt wurde.")
def _dq23(k):
    for i, p in k.d["ncprogramme"].items():
        s, ids = _neuester(p), k.wl_je_nc.get(i)
        if not s or not ids:
            continue
        w = max((k.d["werkzeuglisten"][x] for x in ids), key=lambda d: d.get("geaendert") or "")
        wt = {str(x.get("kw")) for x in w.get("pos") or [] if x.get("kw")}
        nc = {x["kw"] for x in s.get("werkzeuge") or []}
        if wt != nc:
            t = [f"nur im Programm: {', '.join(sorted(nc - wt)[:8])}" if nc - wt else "",
                 f"nur in WinTool: {', '.join(sorted(wt - nc)[:8])}" if wt - nc else ""]
            yield i, f"NC {i} Index {s['index']}: " + "; ".join(x for x in t if x)


@regel("DQ24", "NC-Programm passt laut Programmkopf nicht zum Auftrag", "fehler", "auftraege", "Programmierer",
       "Der Programmkopf des neuesten abgelegten Stands nennt einen anderen Artikel oder Zeichnungsindex als der Auftrag mit dieser NC-Nummer (Fehler) oder eine andere Maschine (als Fehler gezählt, im Prüfbericht Warnung). Vor dem Rüsten klären: falsches Programm, alter Index oder umgeplanter Auftrag?")
def _dq24(k):
    import ncprogramm
    for i, a in k.d["auftraege"].items():
        nr = str(a.get("nc") or "").upper()
        p = k.d["ncprogramme"].get(nr)
        if not p or (a.get("phase") or "offen") == "fertig":
            continue
        s = _neuester(p)
        b = ncprogramm.kopf_abgleich((s or {}).get("kopf") or p.get("kopf") or {}, a)
        if b:
            yield i, f"NC {nr} Index {s['index'] if s else '?'}: " + "; ".join(x["text"] for x in b)


@regel("DQ25", "NC-Programm gehört zu einer anderen kinematischen Gruppe als die Maschine", "warnung", "auftraege", "Programmierer",
       "Die zwei Buchstaben der NC-Nummer (z. B. AB) sind die kinematische Gruppe, für die das Programm gemacht ist. Der Auftrag ist an einer Maschine einer anderen Gruppe geplant (Prodat ksv.ks_kinematic_group) – das Programm ist dort nicht ohne Weiteres lauffähig. Umgeplanter Auftrag, falsche NC-Nummer oder bewusst auf einer gleichwertigen Maschine? Bekannt ähnliche Gruppen (z. B. MillTap AR / DMP AE) erzeugen keinen Befund.")
def _dq25(k):
    import ncprogramm
    for i, a in k.d["auftraege"].items():
        if (a.get("phase") or "offen") == "fertig":
            continue
        b = [x for x in ncprogramm.gruppe_abgleich(a.get("nc"), a) if x["schwere"] != "hinweis"]
        if b:
            yield i, b[0]["text"]


@regel("DQ26", "Platz an einer Maschine doppelt belegt", "fehler", "exemplare", "Werkzeugraum",
       "Zwei aufgebaute Werkzeuge stehen an derselben Maschine im selben Magazin auf demselben Platz (T). Neue Einbauten verhindert FINDUS; "
       "die Regel findet Fälle aus dem Altbestand (Import) oder aus der Zeit vor dem eindeutigen Index. Klären, welches Werkzeug wirklich "
       "dort steckt, das andere ausbauen bzw. umbuchen.")
def _dq26(k):
    import re
    je_platz = defaultdict(list)
    for i, e in k.d["exemplare"].items():
        m, t = str(e.get("ort") or ""), str(e.get("t") if e.get("t") is not None else "").strip()
        if e.get("aktiv", True) is not False and re.fullmatch(r"\d{3,6}", m) and t:
            je_platz[(m, str(e.get("magazin") or "1"), t)].append(i)
    for (m, mag, t), ids in je_platz.items():
        if len(ids) > 1:
            kws = ", ".join(sorted(str(k.d["exemplare"][i].get("kw") or "?") for i in ids))
            for i in sorted(ids):
                yield i, f"#{m}{' Magazin ' + mag if mag != '1' else ''} T{t}: {len(ids)} Werkzeuge (KPW {kws})"


# ---------------------------------------------------------------- DQ27: Verweise ins Leere (aus dem ER-Modell)
DATENMODELL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datenmodell.json")


def _werte(d, pfad):
    """Alle Werte unter einem Feldpfad (a.b, Listen werden durchlaufen); leere Werte fallen weg."""
    teile = pfad.split(".")
    stufe = [d]
    for t in teile:
        weiter = []
        for x in stufe:
            if isinstance(x, list):
                x = [y.get(t) for y in x if isinstance(y, dict)]
                weiter += [y for y in x if y is not None]
            elif isinstance(x, dict) and x.get(t) is not None:
                weiter.append(x[t])
        stufe = [y for x in weiter for y in (x if isinstance(x, list) else [x])]
    return [str(v) for v in stufe if v not in (None, "") and not isinstance(v, (dict, list))]


@regel("DQ27", "Verweis ins Leere", "warnung", "*", "Admin/IT",
       "Ein Datensatz verweist auf einen anderen, den es in FINDUS nicht gibt (z. B. Einsatz auf ein unbekanntes Exemplar, "
       "Ersatzanforderung auf ein unbekanntes KPW, Lagerort auf einen fehlenden übergeordneten Ort). Welche Verweise geprüft "
       "werden, steht im ER-Modell (ontologie/quelle.py BEZIEHUNGEN, pruefen=True; Bild in ontologie/ER-MODELL.md).")
def _dq27(k):
    import json
    try:
        dm = json.load(open(DATENMODELL, encoding="utf-8"))
    except (OSError, ValueError):
        return
    cache = {}

    def alle(c):
        if c not in cache:
            cache[c] = k.d[c] if c in k.d else {i: d for i, (d, _) in _alle(k.db, c).items()}
        return cache[c]
    for b in dm["beziehungen"]:
        if b["pruefen"] is not True or "+" in b["feld"]:
            continue
        von, nach = b["von"], b["nach"]
        heute = dm["heute"].get(von, {}).get(b["feld"].replace("[]", ""), b["feld"].replace("[]", ""))
        ziele = alle(nach)
        for i, d in alle(von).items():
            for v in _werte(d, heute):
                if v not in ziele:
                    yield f"{von}/{i}", f"{von} {i}: {heute} = {v} – gibt es in {nach} nicht ({b['bedeutung']})"


def pruefen(db):
    """Regelkatalog über die ganze Datenbank; schreibt die Befunde. Gibt {regel: anzahl offen} zurück."""
    k = Kontext(db)
    gefunden = {}
    for r in REGELN:
        for i, text in r.fn(k):
            s = r.sammlung if r.sammlung != "*" else "stammdaten"
            gefunden[(r.id, s, str(i))] = (r.schwere, text)
    ts = jetzt()
    with db.lock:
        try:
            vorh = {(a, b, c): e for a, b, c, e in db.q("SELECT regel,sammlung,dokument_id,erledigt_am FROM {T}befund", all=True)}
            for key, (schwere, text) in gefunden.items():
                if key not in vorh:
                    db.q("INSERT INTO {T}befund(regel,sammlung,dokument_id,schwere,text,erstmals_am,zuletzt_am) VALUES(?,?,?,?,?,?,?)",
                         (*key, schwere, text, ts, ts))
                elif vorh[key] is not None:           # war erledigt, ist wieder da
                    db.q("UPDATE {T}befund SET schwere=?,text=?,erstmals_am=?,zuletzt_am=?,erledigt_am=NULL "
                         "WHERE regel=? AND sammlung=? AND dokument_id=?", (schwere, text, ts, ts, *key))
                else:
                    db.q("UPDATE {T}befund SET schwere=?,text=?,zuletzt_am=? WHERE regel=? AND sammlung=? AND dokument_id=?",
                         (schwere, text, ts, *key))
            for key, erledigt in vorh.items():
                if erledigt is None and key not in gefunden:
                    db.q("UPDATE {T}befund SET erledigt_am=? WHERE regel=? AND sammlung=? AND dokument_id=?", (ts, *key))
            db.con.commit()
        except Exception:
            db.con.rollback()
            raise
    return dict(sorted(Counter(key[0] for key in gefunden).items()))


# ------------------------------------------------------------------ Abfragen für API und Ausgabe
def uebersicht(db, max_befunde=2000):
    with db.lock:
        bef = db.q("SELECT regel,sammlung,dokument_id,schwere,text,erstmals_am,zuletzt_am FROM {T}befund WHERE erledigt_am IS NULL "
                   "ORDER BY CASE schwere WHEN 'fehler' THEN 0 WHEN 'warnung' THEN 1 ELSE 2 END, regel, dokument_id", all=True)
        laeufe = db.q("SELECT nr,quelle,datei,beginn_am,ende_am,status,anzahl_neu,anzahl_geaendert,anzahl_unveraendert,anzahl_entfallen,anzahl_wieder_da,anzahl_abgelehnt,meldung "
                      "FROM {T}importlauf ORDER BY nr DESC LIMIT 20", all=True)
        db.con.commit()
    anzahl = Counter(b[0] for b in bef)
    sp = ("nr", "quelle", "datei", "start", "ende", "status", "neu", "geaendert", "unveraendert", "entfallen",
          "wieder_da", "abgelehnt", "meldung")
    return {
        "regeln": [r.info() | {"offen": anzahl.get(r.id, 0)} for r in REGELN],
        "befunde": [dict(zip(("regel", "sammlung", "id", "schwere", "text", "erstmals", "zuletzt"), b)) for b in bef[:max_befunde]],
        "befunde_gesamt": len(bef),
        "laeufe": [dict(zip(sp, l)) for l in laeufe],
    }


def lauf_aenderungen(db, nr, max_zeilen=5000):
    with db.lock:
        rows = db.q("SELECT sammlung,dokument_id,aenderungsart,felder FROM {T}importaenderung WHERE importlauf_nr=? ORDER BY sammlung,aenderungsart,dokument_id",
                    (nr,), all=True)
        db.con.commit()
    return [{"sammlung": s, "id": i, "art": a, "felder": db.lade(f) if isinstance(f, str) else f}
            for s, i, a, f in rows[:max_zeilen]]


def bericht(erg):
    """Klartext für die Konsole nach einem Import."""
    z = erg["zaehler"]
    zeilen = [f"Importlauf {erg['lauf']} ({erg['status']}): neu {z['neu']}, geändert {z['geaendert']}, "
              f"unverändert {z['unveraendert']}, entfallen {z['entfallen']}, wieder da {z['wieder_da']}, abgelehnt {z['abgelehnt']}"]
    for c, zc in sorted(erg["je_sammlung"].items()):
        zeilen.append(f"  {c}: " + ", ".join(f"{k} {v}" for k, v in sorted(zc.items()) if v))
    if erg.get("meldung"):
        zeilen.append("  " + erg["meldung"])
    return "\n".join(zeilen)
