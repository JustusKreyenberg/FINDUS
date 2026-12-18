# -*- coding: utf-8 -*-
"""
Rüstpläne – was beim Rüsten einer Maschine für einen Artikel gilt: Spannung je Spindel, Portal, Werkzeuge je Platz
(Revolver/Magazin), Ausspannlänge, Soll-Standzeit, Prüfmittel, Änderungen. Konzept docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md.

Bezug (Entscheidung Anwender 18.12.2026): Artikel + Zeichnungsindex + Maschine + NC-Programm, dazu zwei Indizes:
  - interner Index des Rüstplans: steigt mit jeder inhaltlich neuen Fassung (wie bei den NC-Programmen),
  - interner Index des NC-Programms an dieser Maschine (ncprogramme.maschinen[kst]) zum Zeitpunkt der Fassung.
Ist die Maschine unbekannt (im Excel nur „DuoTurn“ o. ä.), steht „?“ im Schlüssel; künftig muss sie angegeben werden.
Die NC-Nummer gehört in den Schlüssel, weil ein Artikel an derselben Maschine oft mehrere Aufspannungen mit eigenem
Programm hat (…_SP1_SP2 / …_SP3_SP4, _1SP / _2SP). Fehlt sie, steht „-“.

Weg weg von Excel (Anwender 18.12.2026):
  Stufe 1  parallel: Excel bleibt führend, FINDUS übernimmt jede neue Fassung (fuehrend = "excel")
  Stufe 2  FINDUS führend: Pflege in FINDUS, Ausdruck als Tabelle; Excel-Importe werden für diesen Plan ignoriert
  Stufe 3  nur digital in der Rüstumgebung (Revolver als Bild mit anklickbaren Plätzen, später mit Scan)

Eingang: ruestblaetter.json aus werkzeuge/ruestblatt_excel_lesen.py in <FINDUS_DATEN>\\eingang\\ruestblaetter (importe.py).
Nur Standardbibliothek. Schreibt nur der Server (Sammlung ruestplaene in NUR_SERVER).
"""
import hashlib
import json
import re
from datetime import datetime, timezone

SAMMLUNG = "ruestplaene"
# Feldnamen nach Regel_Feldbenennung (ontologie/quelle.py FELDER / DOKUMENTFELDER["ruestplaene"])
PORTAL_FELDER = {"backen": "backen", "distanzstücke": "distanzstuecke", "distanzstuecke": "distanzstuecke", "bemerkung": "bemerkung"}


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _norm(x):
    return re.sub(r"\s+", "", str(x or "")).upper()


def nc_norm(x):
    """NC-Nummer wie im Rüstblatt → Schlüsselteil: Großbuchstaben, ohne Leerzeichen, ohne führendes % und Endpunkt."""
    return _norm(x).lstrip("%").rstrip(".")


def schluessel(artikel, zeichnung_index, kst, nc=""):
    return f"{_norm(artikel) or '?'}|{_norm(zeichnung_index) or '-'}|{_norm(kst) or '?'}|{nc_norm(nc) or '-'}"


def pruefsumme(inhalt):
    return hashlib.sha256(json.dumps(inhalt, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()[:16]


def _int(x):
    try:
        return int(float(str(x).replace(",", ".")))
    except (TypeError, ValueError):
        return None


def werkzeug(w, b):
    """Werkzeugzeile aus dem Leseskript → Eintrag im Rüstplan."""
    platz = _int(w.get("platz"))
    e = {"kanal": b.get("kanal") or "", "werkzeugtraeger": b.get("art") if b.get("art") in ("revolver", "magazin") else "revolver",
         "seite": b.get("seite") or "", "platz": str(platz) if platz else "",
         "esprit_name": w.get("benennung", ""), "halter": w.get("halter", "") or w.get("futter", ""),
         "schneide": w.get("schneide", ""), "operation": w.get("operation", ""),
         "bemerkung": " · ".join(x for x in (w.get("sonstiges", ""), w.get("bemerkung", "")) if x)}
    if e["werkzeugtraeger"] == "revolver" and platz:
        e["station"] = (platz - 1) % 12 + 1          # BMT-Revolver mit 12 Stationen; 13–24 = zweiter Platz (Gegenspindel)
    for k_alt, k_neu in (("ausspannlaenge", "ausspannlaenge_mm"), ("angetrieben", "ist_angetrieben"),
                         ("drehzahl_max", "hoechstdrehzahl"), ("richtung", "antriebsrichtung"), ("standzeit", "standzeit_text")):
        if w.get(k_alt) not in (None, ""):
            e[k_neu] = w[k_alt]
    if w.get("standzeit_wert") is not None and (w.get("standzeit_einheit") or "Stk") == "Stk":
        e["soll_standzeit_stueck"] = w["standzeit_wert"]
    return {k: v for k, v in e.items() if v not in ("", None)}


def aus_excel(datei):
    """Ein Eintrag aus ruestblaetter.json → (schluessel, kopf, inhalt)."""
    k = datei.get("kopf") or {}
    spannung, portal, wz = [], {}, []
    for b in datei.get("blaetter") or []:
        bk = b.get("kopf") or {}
        sp = {f: bk[f] for f in ("spanndruck", "spannbacken", "backenposition", "distanzstuecke", "reduzierbuchsen") if bk.get(f)}
        if sp and b.get("art") == "revolver":
            spannung.append({"kanal": b.get("kanal", ""), "seite": b.get("seite", ""), **sp})
        if b.get("portal"):
            portal = b["portal"]
        wz += [werkzeug(w, b) for w in b.get("werkzeuge") or []]
    wz.sort(key=lambda w: (w.get("kanal", ""), w.get("werkzeugtraeger", ""), _int(w.get("platz")) or 0, w.get("seite", "")))
    s = datei.get("sonstiges") or {}
    pt = {}
    if portal.get("palette"):
        pt["palette"] = portal["palette"]
    for alt, neu in (("rohteil", "rohteil_spannung"), ("fertigteil", "fertigteil_spannung")):
        x = {PORTAL_FELDER[f.lower()]: v for f, v in (portal.get(alt) or {}).items() if f.lower() in PORTAL_FELDER}
        if x:
            pt[neu] = x
    ae = []
    for a in datei.get("aenderungen") or []:
        ae.append({n: a[k] for k, n in (("datum", "datum_text"), ("kostenstelle", "maschine_nr"), ("grund", "aenderungsgrund"),
                                        ("beschreibung", "beschreibung"), ("korrektur", "korrektur"), ("ergebnis", "ergebnis"),
                                        ("kuerzel", "mitarbeiter_kuerzel")) if a.get(k)})
    fassung = {"teilename": k.get("teil", ""), "ersteller": k.get("autor", ""), "nc_nr": nc_norm(k.get("programm")),
               "laufzeit_text": k.get("laufzeit", ""), "rohteil": k.get("rohteil", ""), "werkstoff": k.get("werkstoff", ""),
               "maschine_text": k.get("maschine", ""), "spannungen": spannung, "portal": pt, "werkzeuge": wz,
               "pruefmittel": s.get("pruefmittel") or [], "hat_zeiss_messprogramm": s.get("zeiss_messprogramm"),
               "aenderungen": ae}
    fassung = {f: v for f, v in fassung.items() if v not in ("", None, [], {})}
    kopf = {"artikel_nr": _norm(k.get("artikel")), "zeichnung_nr": k.get("zeichnung_nr") or k.get("zeichnung", ""),
            "zeichnungsindex": _norm(k.get("zeichnung_index")), "maschine_nr": _norm(k.get("kst")), "vorlage": datei.get("vorlage", "")}
    return schluessel(kopf["artikel_nr"], kopf["zeichnungsindex"], kopf["maschine_nr"], fassung.get("nc_nr")), kopf, fassung


def nc_bezug(db, nc_nr, kst):
    """NC-Programm in der FINDUS-Ablage und sein interner Index an dieser Maschine (falls bekannt)."""
    nr = _norm(nc_nr)
    if not nr:
        return None
    d, _ = db.hole("ncprogramme", nr)
    if not d:
        return {"nc_nr": nr, "ist_abgelegt": False}
    st = [s.get("index") for s in d.get("staende") or [] if s.get("index")]
    out = {"nc_nr": nr, "ist_abgelegt": True, "nc_index": (d.get("maschinen") or {}).get(kst) if kst else None,
           "neuester_index": max(st) if st else None}
    return {k: v for k, v in out.items() if v is not None}


def excel_uebernehmen(db, dateien, datei_name="", log=print):
    """Einträge aus ruestblaetter.json übernehmen. Neue Fassung nur bei geändertem Inhalt (interner Index + 1).
    Rüstpläne, die FINDUS schon führt, bleiben unverändert. Gibt {status, zaehler, meldung} zurück."""
    z = {"neu": 0, "neue_fassung": 0, "unveraendert": 0, "findus_fuehrend": 0, "ohne_artikel": 0, "ohne_maschine": 0,
         "ohne_zeichnungsindex": 0}
    ts = jetzt()
    # Ältere Excel-Dateien zuerst, damit die neueste Datei die aktuelle Fassung wird (geaendert_am aus dem Leseskript)
    for e in sorted(dateien, key=lambda x: str(x.get("geaendert_am") or "")):
        sid, kopf, fassung = aus_excel(e)
        if not kopf["artikel_nr"]:
            z["ohne_artikel"] += 1
            continue
        z["ohne_maschine"] += not kopf["maschine_nr"]
        z["ohne_zeichnungsindex"] += not kopf["zeichnungsindex"]
        ps = pruefsumme(fassung)
        doc, ver = db.hole(SAMMLUNG, sid)
        if doc and doc.get("fuehrende_quelle") == "findus":
            z["findus_fuehrend"] += 1
            continue
        staende = list((doc or {}).get("staende") or [])
        if staende and staende[-1].get("pruefsumme") == ps:
            z["unveraendert"] += 1
            continue
        index = max((s.get("index", 0) for s in staende), default=0) + 1
        nc = nc_bezug(db, fassung.get("nc_nr"), kopf["maschine_nr"])
        stand = {"index": index, "pruefsumme": ps, "quelle": "excel", "datei": e.get("datei") or datei_name, "erfasst_am": ts,
                 "fassung": fassung}
        if (nc or {}).get("nc_index"):
            stand["nc_index"] = nc["nc_index"]
        staende.append(stand)
        neu = {"id": sid, **{k: v for k, v in kopf.items() if v}, "fuehrende_quelle": (doc or {}).get("fuehrende_quelle") or "excel",
               "aktueller_index": index, "staende": staende[-20:], "geaendert_am": ts}
        if nc:
            neu["nc_programm"] = nc
        if doc:
            neu["angelegt_am"] = doc.get("angelegt_am") or ts
            op = {"op": "set", "c": SAMMLUNG, "id": sid, "ifVersion": ver, "d": neu}
            z["neue_fassung"] += 1
        else:
            neu["angelegt_am"] = ts
            op = {"op": "set", "c": SAMMLUNG, "id": sid, "d": neu}
            z["neu"] += 1
        db.schreiben([op], wer="import", intern=True)
    meldung = (f"neu {z['neu']}, neue Fassung {z['neue_fassung']}, unverändert {z['unveraendert']}, "
               f"FINDUS führend {z['findus_fuehrend']}, ohne Maschine {z['ohne_maschine']}, "
               f"ohne Zeichnungsindex {z['ohne_zeichnungsindex']}, ohne Artikel {z['ohne_artikel']}")
    return {"status": "ok", "zaehler": z, "meldung": meldung}


def fuehrend_setzen(db, sid, wert, me):
    """Stufe 2: FINDUS übernimmt die Führung für diesen Rüstplan (Excel-Importe werden ignoriert) – oder zurück."""
    if wert not in ("excel", "findus"):
        raise ValueError("führend: excel oder findus")
    if not me or not (me.get("admin") or set(me.get("rollen") or []) & {"programmierer", "meister", "einrichter"}):
        raise PermissionError("Führung umstellen dürfen Einrichter, Programmierer, Meister und Admin")
    d, v = db.hole(SAMMLUNG, sid)
    if not d:
        raise LookupError(f"Rüstplan {sid} gibt es nicht")
    db.schreiben([{"op": "update", "c": SAMMLUNG, "id": sid, "ifVersion": v, "d": {"fuehrende_quelle": wert, "geaendert_am": jetzt()}}],
                 wer=me["id"], intern=True)
    return db.hole(SAMMLUNG, sid)[0]
