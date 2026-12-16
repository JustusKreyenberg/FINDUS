#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FINDUS – NC-Programme ablegen (Rolle Programmierer, ersetzt das Auslesen durch ValueFacturing
und die Werkzeugliste in WinTool).

Je NC-Programmnummer (Sammlung ncprogramme, id = z. B. AJ00033) führt FINDUS:
  staende   jede inhaltlich neue Fassung bekommt einen **internen Index** (1, 2, 3 …), erkannt an der
            Prüfsumme. Mit Quelle (Programmierer oder Maschine X), Basis-Index, Werkzeugliste und Prüfbericht.
  maschinen welcher Index an welcher Maschine (Kostenstelle) läuft. Kommt ein an Maschine X optimiertes
            Programm zurück, steigt der Index nur für X; Maschine Y bleibt sichtbar auf dem alten Stand.
Die NC-Datei selbst speichert FINDUS nicht (wo die Programme liegen, ist noch offen) – nur Prüfsumme,
Dateiname und das, was daraus gelesen wurde. Personen werden nicht gespeichert.

Werkzeugliste = Werkzeugaufrufe in der Reihenfolge des ersten Aufrufs:
  Heidenhain Klartext  TOOL CALL 12345 Z S… / TOOL CALL "12345" … (Index-Werkzeug 12345.1 → KPW 12345)
  Heidenhain DIN/ISO, Siemens   T12345 / T=12345 / T="12345" (Werkzeugwechsel mit M6)
Aufrufe über Platznummern (Altprogramme), Namen oder Variablen werden gemeldet, nicht geraten.

Aufruf:
  python ncprogramm.py --db URL ablegen DATEI… [--maschine 7044] [--nr AJ00033]
  python ncprogramm.py --db URL ordner ORDNER [--maschine 7044]      (liest nur, verschiebt nichts)
  python ncprogramm.py --db URL uebertragen AJ00033 7044 [--index 2]  (Programmstand an Maschine vermerken)
  python ncprogramm.py --db URL zeigen AJ00033
  python ncprogramm.py lesen DATEI                                    (ohne Datenbank: nur auslesen)
Nur Standardbibliothek.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

SAMMLUNG = "ncprogramme"
ENDUNGEN = {".h", ".i", ".mpf", ".spf", ".nc", ".txt", ".ptp"}
NC_NR = re.compile(r"([A-Z]{2}\d{5})")          # Regel_NCNummer: Maschinenkürzel + 5-stellige laufende Nummer
KPW_MIN = 10000                                  # WinTool-Nummernkreis 10000–14081, FINDUS setzt fort

RE_TOOL_CALL = re.compile(r'\bTOOL\s+CALL\b\s*(?:"([^"]*)"|(QS?\d+)\b|(\d+(?:\.\d+)?)(?=\s|$))?', re.I)
RE_CALL_PGM = re.compile(r"\bCALL\s+PGM\s+(\S+)", re.I)
RE_T = re.compile(r'(?<![A-Za-z0-9_$])T\s*(?:=\s*"([^"]*)"|=\s*(R\d+|\d+)|(\d+))(?![A-Za-z0-9_])')
RE_SIEMENS_CALL = re.compile(r'\b(?:EXTCALL|CALL)\s*\(?\s*"([^"]+)"', re.I)
RE_BEGIN_PGM = re.compile(r"\bBEGIN\s+PGM\s+(\S+)", re.I)

# Programmkopf. Zwei Formate: Esprit-Postprozessor „; SCHLÜSSEL: Wert“ (siehe docs/esprit-dateiformat-notizen.md) und
# Heidenhain-Postprozessor der Fräsmaschinen „; (SCHLÜSSEL)(Wert)“ (DMU, Hermle; Zusatzzeile „; Welche Maschine: …“).
# Nur diese Felder werden übernommen. Vom Feld AUTOR/ERSTELLDATUM werden Kürzel und Datum gespeichert
# (Entscheidung Anwender 16.12.2026; nur in der FINDUS-Datenbank im Haus, keine Auswertung über Personen).
# Teilename und Kundennummer bleiben ebenfalls in der FINDUS-Datenbank im Haus.
KOPF_FELDER = {
    "MASCHINE": "maschine_text", "WELCHE MASCHINE": "maschine_text", "POSTPROZESSOR": "postprozessor",
    "ARTIKELNUMMER": "artikel", "ARTIKELNR": "artikel", "ARTIKEL": "artikel",
    "ZEICHNUNGSNUMMER": "zeichnung", "ZEICHNUNGSNR": "zeichnung", "ZEICHNUNG": "zeichnung",
    "ZEICHNUNGSINDEX": "zeichnungsindex", "INDEX": "zeichnungsindex",
    "SPANNUNG": "spannung", "AUFSPANNUNG": "spannung",
    "TEILENAME": "teilename", "KUNDENNUMMER": "kundennummer",
    "AUTOR/ERSTELLDATUM": "erstellt", "ERSTELLDATUM": "erstellt", "DATUM": "erstellt", "AUTOR": "autor",
}
RE_KOPF = re.compile(r"^\s*(?:N\d+\s+)?(?:\d+\s+)?[;(*]\s*([A-ZÄÖÜ/][A-ZÄÖÜ/ ]*?)\s*[:=]\s*(.*?)\s*\)?\s*$", re.I)
RE_KOPF_KLAMMER = re.compile(r"^\s*(?:\d+\s+)?;\s*\(\s*([A-ZÄÖÜ/][A-ZÄÖÜ/ ]*?)\s*\)\s*\((.*)\)\s*$", re.I)
RE_DATUM = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{2,4})|(\d{4})-(\d{2})-(\d{2})|(\d{1,2})-([A-ZÄ]{3})-(\d{4})", re.I)
MONATE = {m: i for i, ms in enumerate(["JAN", "FEB", "MAR MÄR", "APR", "MAY MAI", "JUN", "JUL", "AUG", "SEP",
                                         "OCT OKT", "NOV", "DEC DEZ"], 1) for m in ms.split()}
RE_KST = re.compile(r"(?<!\d)(\d{4})(?!\d)")
KOPF_ZEILEN = 200          # der Kopf steht vorn; weiter unten stehen Kommentare der Arbeitsgänge


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# ------------------------------------------------------------------ Datei lesen (ohne Datenbank)
def text_aus_bytes(b):
    """NC-Dateien sind meist ANSI (cp1252), manche UTF-8."""
    try:
        return b.decode("utf-8")
    except UnicodeDecodeError:
        return b.decode("cp1252", "replace")


def normalisieren(text):
    r"""Zeilenenden und Leerzeichen am Zeilenende spielen keine Rolle (Steuerung, Editor, Netzwerkfreigabe).

    "\r\r\n" zählt als ein Zeilenende: So sieht eine CRLF-Datei aus, die ein zweites Mal umgewandelt wurde
    (FTP im Textmodus, Editor). Stehen zwischen "\r" und "\n" nur Leerzeichen, ist es ebenfalls ein Zeilenende
    (Leerzeichen am Zeilenende zählen nicht). Ein einzelnes "\r" (alte Steuerungen) ist ein Zeilenende."""
    text = re.sub(r"\r[\r \t]*\n", "\n", text).replace("\r", "\n")
    zeilen = [z.rstrip() for z in text.split("\n")]
    while zeilen and not zeilen[-1]:
        zeilen.pop()
    return "\n".join(zeilen) + "\n"


def pruefsumme(text):
    return hashlib.sha256(normalisieren(text).encode("utf-8")).hexdigest()


def steuerung(text, datei=""):
    ext = os.path.splitext(datei)[1].lower()
    if RE_BEGIN_PGM.search(text) or ext == ".h":
        return "heidenhain"
    if ext == ".i":
        return "heidenhain_iso"
    if ext in (".mpf", ".spf"):
        return "siemens"
    return "siemens" if re.search(r"\bM0?6\b", text) else "unbekannt"


def _ohne_kommentar(zeile, art):
    if art == "heidenhain":
        return zeile.split(";", 1)[0]
    zeile = zeile.split(";", 1)[0]
    return re.sub(r"\([^)]*\)", "", zeile) if art == "heidenhain_iso" else zeile


def _einordnen(roh, art_aufruf):
    """→ (kw, index, art). art: nummer | name | variabel"""
    if art_aufruf == "variabel":
        return None, None, "variabel"
    s = roh.strip()
    m = re.fullmatch(r"(\d+)(?:\.(\d+))?", s)
    if m:
        return m.group(1), int(m.group(2)) if m.group(2) else None, "nummer"
    return s, None, "name"


def kopf(text):
    """Programmkopf → {artikel, zeichnung, zeichnungsindex, maschine, maschinen, maschine_text, spannung,
    postprozessor, erstellt, autor, teilename, kundennummer} (nur vorhandene Felder). Erster Wert je Feld gilt.
    maschinen nur, wenn der Kopf mehrere Kostenstellen nennt (dann gilt jede davon als passend)."""
    k = {}
    for zeile in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")[:KOPF_ZEILEN]:
        m = RE_KOPF_KLAMMER.match(zeile) or RE_KOPF.match(zeile)
        if not m:
            continue
        schluessel = re.sub(r"\s+", " ", m.group(1).strip().upper())
        feld, wert = KOPF_FELDER.get(schluessel), m.group(2).strip().strip('"').strip()
        if re.fullmatch(r"-+", wert):                # „-“ / „---“ = keine Angabe
            wert = ""
        if not feld or not wert or feld in k:
            continue
        if feld == "erstellt" and "/" in wert and schluessel == "AUTOR/ERSTELLDATUM":
            autor = wert.split("/", 1)[0].strip()      # „ABCD / 28-NOV-2024 - 10:17:13“ → Kürzel ABCD
            if autor and not re.fullmatch(r"-+|X+", autor, re.I) and "autor" not in k:
                k["autor"] = autor[:40]
        if feld == "erstellt":                       # Datum
            d = RE_DATUM.search(wert)
            if not d:
                continue
            if d.group(1):
                j = int(d.group(3)) + (2000 if len(d.group(3)) == 2 else 0)
                wert = f"{j:04d}-{int(d.group(2)):02d}-{int(d.group(1)):02d}"
            elif d.group(4):
                wert = f"{d.group(4)}-{d.group(5)}-{d.group(6)}"
            else:                                    # 28-NOV-2024 (Heidenhain-Postprozessor)
                mo = MONATE.get(d.group(8).upper())
                if not mo:
                    continue
                wert = f"{d.group(9)}-{mo:02d}-{int(d.group(7)):02d}"
        elif feld == "zeichnungsindex":
            wert = wert.upper()
        elif feld == "artikel":
            wert = re.sub(r"^ART\.?\s*", "", wert.upper())
        k[feld] = wert[:120]
    if k.get("maschine_text"):
        ks = RE_KST.findall(k["maschine_text"])     # „DMU50EVO-BEST 7044/7046“ → 7044, 7046; „Hermle C250“ → keine
        if ks:
            k["maschine"] = ks[0]
        if len(ks) > 1:
            k["maschinen"] = list(dict.fromkeys(ks))
    return k


def gruppe(nr):
    """Programmgruppe = kinematische Gruppe = die zwei Buchstaben der NC-Nummer (AB00772 → AB)."""
    m = NC_NR.search(str(nr or "").upper())
    return m.group(1)[:2] if m else ""


# Gruppen, deren Maschinen sich nur außerhalb des Fertigungsprogramms unterscheiden (z. B. eine Option in der
# Automation): Programme laufen dort mit Vorsicht auch. Anwender 16.12.2026: MillTap (AR) und DMP (AE).
# Gleiche Liste in static/index.html (GRUPPEN_AEHNLICH).
GRUPPEN_AEHNLICH = [{"AE", "AR"}]


def gruppen_aehnlich(g1, g2):
    return any(g1 in s and g2 in s for s in GRUPPEN_AEHNLICH)


def gruppe_abgleich(nr, auftrag):
    """Regel_KinematischeGruppe: Ein Programm läuft 1:1 auf jeder Maschine seiner kinematischen Gruppe.
    Andere Gruppe (Prodat ksv.ks_kinematic_group) = Warnung, denn manchmal sind Maschinen ähnlich genug.
    Bekannt ähnliche Gruppen (GRUPPEN_AEHNLICH) = nur Hinweis. Ohne Gruppe am Auftrag wird nichts behauptet."""
    a = auftrag or {}
    g, ka = gruppe(nr), str(a.get("kin_gruppe") or "").strip().upper()
    if not g or not ka or g == ka:
        return []
    wo = f"ABK {a.get('abk')} AG {a.get('ag')} ist an #{a.get('m')} (Gruppe {ka}) geplant"
    if gruppen_aehnlich(g, ka):
        return [{"schwere": "hinweis", "text": f"Programm {str(nr).upper()} gehört zur Gruppe {g}, {wo} – ähnliche Maschine, "
                                               f"Programm läuft mit Vorsicht auch dort"}]
    return [{"schwere": "warnung", "text": f"Programm {str(nr).upper()} gehört zur kinematischen Gruppe {g}, {wo} – "
                                           f"nicht 1:1 übertragbar, nur wenn die Maschinen gleichwertig sind"}]


def kopf_abgleich(k, auftrag):
    """Passt der Programmkopf zum Auftrag (gleiche NC-Nummer)? Liste von Befunden {schwere, text}.
    Ohne Kopf oder ohne Angabe im Auftrag wird nichts behauptet. Die Maschine aus dem Kopf wird nur geprüft,
    wenn der Auftrag keine kinematische Gruppe trägt – sonst entscheidet gruppe_abgleich()."""
    b, a = [], auftrag or {}
    wo = f"ABK {a.get('abk')} AG {a.get('ag')}"
    roh = str(a.get("art") or "")
    art = str(a.get("artikel") or (re.sub(r"^Art\.\s*", "", roh) if roh.startswith("Art.") else "")).strip().upper()
    if k.get("artikel") and art and k["artikel"] != art:
        b.append({"schwere": "fehler", "text": f"Programm ist für Artikel {k['artikel']}, {wo} für Artikel {art}"})
    zi = str(a.get("zeichnungsindex") or "").strip().upper()
    if k.get("zeichnungsindex") and zi and k["zeichnungsindex"] != zi:
        b.append({"schwere": "fehler", "text": f"Programm ist für Zeichnungsindex {k['zeichnungsindex']}, {wo} verlangt Index {zi}"})
    erlaubt = k.get("maschinen") or ([k["maschine"]] if k.get("maschine") else [])
    if erlaubt and a.get("m") and not a.get("kin_gruppe") and str(a["m"]) not in erlaubt:
        b.append({"schwere": "warnung", "text": f"Programm ist für #{'/#'.join(erlaubt)} gemacht, {wo} ist an #{a['m']} geplant"})
    return b


def lesen(text, datei=""):
    """Werkzeugaufrufe, Unterprogramme und Programmnummer aus einem NC-Programm."""
    art = steuerung(text, datei)
    aufrufe, unter = [], []
    for nr, zeile in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        z = _ohne_kommentar(zeile, art)
        if not z.strip():
            continue
        if art == "heidenhain":
            for m in RE_TOOL_CALL.finditer(z):
                name, var, num = m.groups()
                if name is None and var is None and num is None:
                    continue                      # TOOL CALL Z S3000: nur Drehzahl/Achse, kein Werkzeugwechsel
                if num is not None and float(num) == 0:
                    continue                      # TOOL CALL 0: Spindel leeren (z. B. nach Bruchkontrolle)
                roh = name if name is not None else (var or num)
                kw, idx, a = _einordnen(roh, "variabel" if var else "")
                aufrufe.append({"zeile": nr, "roh": roh, "kw": kw, "index": idx, "art": a})
            unter += [m.group(1) for m in RE_CALL_PGM.finditer(z)]
        else:
            for m in RE_T.finditer(z):
                name, wert, num = m.groups()
                if wert and wert.upper().startswith("R"):
                    kw, idx, a = None, None, "variabel"
                    roh = wert
                else:
                    roh = name if name is not None else (wert or num)
                    kw, idx, a = _einordnen(roh, "")
                if a == "nummer" and kw == "0":
                    continue                      # T0: Spindel leer
                aufrufe.append({"zeile": nr, "roh": roh, "kw": kw, "index": idx, "art": a})
            unter += [m.group(1) for m in RE_SIEMENS_CALL.finditer(z)]
            unter += [m.group(1) for m in RE_CALL_PGM.finditer(z)]
    m = RE_BEGIN_PGM.search(text)
    kandidaten = [os.path.splitext(os.path.basename(datei))[0], m.group(1) if m else ""]
    nc = next((x.group(1) for k in kandidaten if (x := NC_NR.search(k.upper()))), None)
    return {"steuerung": art, "nr": nc, "name": kandidaten[1] or kandidaten[0],
            "aufrufe": aufrufe, "unterprogramme": sorted(set(unter)), "kopf": kopf(text)}


def werkzeugliste(aufrufe):
    """Je Werkzeug eine Position, Reihenfolge des ersten Aufrufs. Variablen-Aufrufe bleiben außen vor."""
    pos = {}
    for a in aufrufe:
        if a["art"] == "variabel":
            continue
        p = pos.setdefault(a["kw"], {"pos": len(pos) + 1, "kw": a["kw"], "t": a["roh"], "art": a["art"],
                                      "aufrufe": 0, "zeile": a["zeile"]})
        p["aufrufe"] += 1
    return list(pos.values())


# ------------------------------------------------------------------ Prüfbericht (mit Datenbank)
def _sammlung(db, c):
    with db.lock:
        rows = db.q("SELECT id,daten FROM {T}dokument WHERE sammlung=? AND NOT geloescht", (c,), all=True)
        db.con.commit()
    return {r[0]: db.lade(r[1]) for r in rows}


def wintool_liste(db, nr):
    """Werkzeugliste aus WinTool zur selben NC-Nummer (Parallellauf), ohne FINDUS-Ersatz."""
    return db.werkzeugliste(nr, nur_wintool=True)


def pruefbericht(db, liste, gelesen, nr):
    """Befunde zu einer Werkzeugliste: {schwere: fehler|warnung|hinweis, text, kw?}"""
    kpw = _sammlung(db, "kpw")
    exemplare = {}
    for e in _sammlung(db, "exemplare").values():
        if e.get("aktiv", True) is not False and e.get("kw"):
            exemplare[str(e["kw"])] = exemplare.get(str(e["kw"]), 0) + 1
    b = []
    for p in liste:
        kw, k = p["kw"], kpw.get(p["kw"])
        if k is not None and (k.get("_herkunft") or {}).get("entfallen"):
            b.append({"schwere": "fehler", "kw": kw, "text": f"KPW {kw} ist in der Quelle entfallen"})
        elif k is not None:
            if not exemplare.get(kw):
                b.append({"schwere": "hinweis", "kw": kw, "text": f"KPW {kw}: kein Exemplar aufgebaut – Werkzeugraum muss montieren"})
            if not k.get("mess"):
                b.append({"schwere": "hinweis", "kw": kw, "text": f"KPW {kw}: keine Messvorgabe für den Zoller"})
        elif p["art"] == "nummer" and int(kw) < KPW_MIN:
            b.append({"schwere": "warnung", "kw": kw, "text": f"T{kw} ist keine KPW-ID (Aufruf über Platznummer, Altprogramm?)"})
        elif p["art"] == "nummer":
            b.append({"schwere": "fehler", "kw": kw, "text": f"KPW {kw} gibt es in FINDUS nicht"})
        else:
            b.append({"schwere": "fehler", "kw": kw, "text": f"Werkzeugname \"{kw}\" ist keine KPW-ID"})
    var = [a for a in gelesen["aufrufe"] if a["art"] == "variabel"]
    if var:
        b.append({"schwere": "warnung", "text": f"{len(var)} Werkzeugaufruf(e) über Variable (z. B. Zeile {var[0]['zeile']}: {var[0]['roh']}) – nicht auswertbar"})
    if gelesen["unterprogramme"]:
        b.append({"schwere": "hinweis", "text": "ruft Unterprogramme auf, deren Werkzeuge nicht enthalten sind: "
                  + ", ".join(gelesen["unterprogramme"][:5]) + (" …" if len(gelesen["unterprogramme"]) > 5 else "")})
    if not liste:
        b.append({"schwere": "warnung", "text": "keine Werkzeugaufrufe gefunden"})
    k = gelesen.get("kopf") or {}
    for a in _sammlung(db, "auftraege").values():
        if str(a.get("nc") or "").upper() == nr and (a.get("phase") or "offen") != "fertig":
            b += [dict(x, kopf=True) for x in kopf_abgleich(k, a)] + gruppe_abgleich(nr, a)
    if not k:
        b.append({"schwere": "hinweis", "kopf": True, "text": "kein Programmkopf (Artikel, Zeichnungsindex, Maschine) – Abgleich mit dem Auftrag nicht möglich"})
    if gelesen["steuerung"] == "unbekannt":
        b.append({"schwere": "hinweis", "text": "Steuerung nicht erkannt – als Siemens/DIN gelesen"})
    wt = wintool_liste(db, nr)
    if wt:
        a = {p["kw"] for p in liste}
        w = {str(p.get("kw")) for p in wt.get("pos") or [] if p.get("kw")}
        if a != w:
            nur_nc, nur_wt = sorted(a - w), sorted(w - a)
            t = []
            if nur_nc:
                t.append("nur im Programm: " + ", ".join(nur_nc[:8]))
            if nur_wt:
                t.append("nur in WinTool: " + ", ".join(nur_wt[:8]))
            b.append({"schwere": "hinweis", "wintool": True, "text": "Abweichung zur WinTool-Werkzeugliste – " + "; ".join(t)})
    return b


# ------------------------------------------------------------------ Index je Maschine
def _maschine(m):
    m = str(m or "").strip()
    if m and not re.fullmatch(r"\d{3,6}", m):
        raise ValueError(f"Maschine {m!r}: Kostenstelle (nur Ziffern) erwartet")
    return m or None


def stand_je_maschine(doc):
    """{maschine: {index, aktuell, neuester, text}} – zeigt, wo ein Programm noch nicht optimiert ist."""
    st = doc.get("staende") or []
    if not st:
        return {}
    neu = max(s["index"] for s in st)
    quelle = {s["index"]: s for s in st}
    out = {}
    for m, i in sorted((doc.get("maschinen") or {}).items()):
        n = quelle[neu]
        text = "neuester Stand" if i == neu else (
            f"Index {i}, neuester ist {neu}" + (f" (optimiert an {n['maschine']})" if n.get("maschine") else " (Programmierer)"))
        out[m] = {"index": i, "aktuell": i == neu, "neuester": neu, "text": text}
    return out


def ablegen(db, text, datei, maschine=None, nr=None):
    """Programm (neue Fassung vom Programmierer oder zurück von Maschine X) registrieren.
    Gleiche Prüfsumme wie ein bekannter Stand → kein neuer Index (an Maschine X nur vermerken).
    Gibt {nr, index, neu, stand, maschinen, meldungen} zurück."""
    maschine = _maschine(maschine)
    g = lesen(text, datei)
    nr = (nr or g["nr"] or "").strip().upper()
    if not nr:
        raise ValueError(f"{os.path.basename(datei)}: keine NC-Programmnummer (z. B. AJ00033) im Dateinamen oder BEGIN PGM – bitte angeben")
    ps = pruefsumme(text)
    doc, ver = db.hole(SAMMLUNG, nr)
    if doc is None:
        doc, ver = {"nr": nr, "nc_maschine": nr[:2] if nr[:2].isalpha() else "", "staende": [], "maschinen": {}}, None
    doc.setdefault("maschinen", {})
    staende = doc.setdefault("staende", [])
    meldungen = []
    bekannt = next((s for s in staende if s["pruefsumme"] == ps), None)
    if bekannt:
        if maschine and doc["maschinen"].get(maschine) != bekannt["index"]:
            doc["maschinen"][maschine] = bekannt["index"]
            _speichern(db, nr, doc, ver)
            meldungen.append(f"Maschine {maschine} steht jetzt auf Index {bekannt['index']}")
        return {"nr": nr, "index": bekannt["index"], "neu": False, "stand": bekannt,
                "maschinen": stand_je_maschine(doc), "meldungen": meldungen or ["unverändert"]}
    neu = max((s["index"] for s in staende), default=0) + 1
    basis = (doc["maschinen"].get(maschine) if maschine else None) or (neu - 1 or None)
    liste = werkzeugliste(g["aufrufe"])
    stand = {"index": neu, "basis": basis, "pruefsumme": ps, "datei": os.path.basename(datei),
             "quelle": "maschine" if maschine else "programmierer", "maschine": maschine, "ts": jetzt(),
             "steuerung": g["steuerung"], "werkzeuge": liste, "kopf": g["kopf"],
             "befunde": pruefbericht(db, liste, g, nr)}
    vorher = next((s for s in staende if s["index"] == basis), None)
    zi_alt, zi_neu = ((vorher or {}).get("kopf") or {}).get("zeichnungsindex"), g["kopf"].get("zeichnungsindex")
    if zi_alt and zi_neu and zi_alt != zi_neu:
        meldungen.append(f"Zeichnungsindex {zi_alt} → {zi_neu}")
    if vorher:
        a, b = [p["kw"] for p in vorher["werkzeuge"]], [p["kw"] for p in liste]
        dazu, weg = [k for k in b if k not in a], [k for k in a if k not in b]
        stand["aenderung"] = {"dazu": dazu, "weg": weg}
        if dazu or weg:
            meldungen.append("Werkzeugliste geändert: " + ", ".join([f"+{k}" for k in dazu] + [f"−{k}" for k in weg]))
        if not maschine and vorher.get("quelle") == "maschine":
            meldungen.append(f"Achtung: Index {basis} wurde an Maschine {vorher['maschine']} optimiert – "
                             "ist diese Optimierung in der neuen Fassung enthalten?")
    staende.append(stand)
    if maschine:
        doc["maschinen"][maschine] = neu
        andere = [m for m, i in doc["maschinen"].items() if m != maschine and i != neu]
        meldungen.append(f"Index {neu} an Maschine {maschine} optimiert"
                         + (f"; noch nicht an {', '.join(sorted(andere))}" if andere else ""))
    else:
        meldungen.append(f"Index {neu} abgelegt")
    doc["aktuell"] = neu
    if g["kopf"]:
        doc["kopf"] = g["kopf"]                   # Angaben des neuesten Stands, für Auftrag und Einrichter
    _speichern(db, nr, doc, ver)
    return {"nr": nr, "index": neu, "neu": True, "stand": stand, "maschinen": stand_je_maschine(doc), "meldungen": meldungen}


def uebertragen(db, nr, maschine, index=None):
    """Vermerkt, dass ein Programmstand an einer Maschine läuft (später automatisch bei der Übertragung, Bereich 7)."""
    maschine = _maschine(maschine)
    if not maschine:
        raise ValueError("Maschine fehlt")
    doc, ver = db.hole(SAMMLUNG, str(nr).upper())
    if doc is None:
        raise LookupError(f"NC-Programm {nr} unbekannt")
    st = {s["index"] for s in doc.get("staende") or []}
    index = int(index) if index not in (None, "") else max(st)
    if index not in st:
        raise ValueError(f"Index {index} gibt es nicht")
    doc.setdefault("maschinen", {})[maschine] = index
    _speichern(db, doc["nr"], doc, ver)
    return {"nr": doc["nr"], "maschine": maschine, "index": index, "maschinen": stand_je_maschine(doc)}


def _speichern(db, nr, doc, ver):
    op = {"op": "set", "c": SAMMLUNG, "id": nr, "d": doc}
    if ver is not None:
        op["ifVersion"] = ver
    db.schreiben([op], intern=True)


def ordner_lesen(db, ordner, maschine=None):
    """Alle NC-Dateien eines Ordners (mit Unterordnern) registrieren. Liest nur, verschiebt und ändert nichts."""
    erg = {"neu": 0, "unveraendert": 0, "fehler": []}
    for wurzel, _, namen in os.walk(ordner):
        for n in sorted(namen):
            if os.path.splitext(n)[1].lower() not in ENDUNGEN:
                continue
            p = os.path.join(wurzel, n)
            try:
                with open(p, "rb") as f:
                    r = ablegen(db, text_aus_bytes(f.read()), p, maschine)
                erg["neu" if r["neu"] else "unveraendert"] += 1
            except (ValueError, OSError) as e:
                erg["fehler"].append(f"{n}: {e}")
    return erg


# ------------------------------------------------------------------ Kommandozeile
def main(argv=None):
    ap = argparse.ArgumentParser(description="FINDUS – NC-Programme ablegen, Werkzeugliste, Index je Maschine")
    ap.add_argument("--db", default=os.environ.get("FINDUS_DB"))
    sub = ap.add_subparsers(dest="befehl", required=True)
    s = sub.add_parser("lesen"); s.add_argument("datei")
    s = sub.add_parser("ablegen"); s.add_argument("datei", nargs="+"); s.add_argument("--maschine"); s.add_argument("--nr")
    s = sub.add_parser("ordner"); s.add_argument("ordner"); s.add_argument("--maschine")
    s = sub.add_parser("uebertragen"); s.add_argument("nr"); s.add_argument("maschine"); s.add_argument("--index")
    s = sub.add_parser("zeigen"); s.add_argument("nr")
    a = ap.parse_args(argv)
    aus = lambda x: print(json.dumps(x, ensure_ascii=False, indent=1))  # noqa: E731
    if a.befehl == "lesen":
        with open(a.datei, "rb") as f:
            g = lesen(text_aus_bytes(f.read()), a.datei)
        return aus({"nr": g["nr"], "steuerung": g["steuerung"], "werkzeuge": werkzeugliste(g["aufrufe"]),
                    "unterprogramme": g["unterprogramme"]})
    if not a.db:
        ap.error("--db fehlt (oder FINDUS_DB setzen)")
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import server
    db = server.DB(a.db)
    db.init()
    if a.befehl == "ablegen":
        for d in a.datei:
            with open(d, "rb") as f:
                r = ablegen(db, text_aus_bytes(f.read()), d, a.maschine, a.nr)
            aus({k: r[k] for k in ("nr", "index", "neu", "meldungen", "maschinen")} | {"befunde": r["stand"]["befunde"]})
    elif a.befehl == "ordner":
        aus(ordner_lesen(db, a.ordner, a.maschine))
    elif a.befehl == "uebertragen":
        aus(uebertragen(db, a.nr, a.maschine, a.index))
    elif a.befehl == "zeigen":
        d, _ = db.hole(SAMMLUNG, a.nr.upper())
        aus({"fehler": "unbekannt"} if d is None else d | {"je_maschine": stand_je_maschine(d)})


if __name__ == "__main__":
    main()
