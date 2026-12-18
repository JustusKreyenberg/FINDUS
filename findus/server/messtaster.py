# -*- coding: utf-8 -*-
"""
Messtaster (Zeiss-Tastersysteme) – Verwaltung und Konfigurator (Konzept docs/MESSTASTER.md, Idee findus/zeiss-taster.md).

Aufbau wie bei den Werkzeugen, nur ohne RFID: Die Nummer wird eingetippt oder aus der Liste gewählt.

  Katalog      taster_elemente   Tasterelement mit Hersteller-Bestellnummer: Wechselteller, Verlängerung, Würfel, Taststift, Schraube.
                                 Jedes Element hat Gewinde-Anschlüsse; daran prüft der Konfigurator, was zusammenpasst.
  Tastersystem taster_systeme    Das Rezept (wie ein Komplettwerkzeug): Stückliste der Elemente und die Antastelemente
                                 (1_-Z, 2_+Y …). Gleiche Elemente in gleicher Richtung ergeben dasselbe System.
  Exemplar     taster_exemplare  Ein wirklich vorhandener Taster (TE-00001): Ort und Status, Kalibrierhistorie je
                                 Antastelement, Wechselhistorie (Taststift, Kugel, Würfel … getauscht).
  Bedarf       taster_bedarf     Welche Tastersysteme ein Messprogramm braucht und ob ein kalibriertes Exemplar frei ist.

Aufbau eines Tasters (Konfigurator, von der Maschine weg):
  Wechselteller → Verlängerung (beliebig viele) → Würfel mit Taststiften je Richtung (Sterntaster)
                                               oder → ein Taststift (Einzeltaster, Richtung -Z).
  Passprüfung: Das Gewinde nach außen (gewinde_aus) eines Gliedes muss zum Gewinde nach innen (gewinde_ein) des nächsten
  passen; ein Würfel hat je Richtung einen eigenen Anschluss; jede Richtung nur einmal; Gesamtgewicht gegen das
  Höchstgewicht des Wechseltellers.

Kalibrierung: Je Antastelement ein Ø effektiv und die Formabweichung mit Datum. Ein Wechsel macht die Kalibrierung ungültig
(Taststift: nur dieses Antastelement, Wechselteller/Verlängerung/Würfel: alle). Mit Kalibrierintervall wird sie außerdem fällig.

Datenschutz: Es wird nicht gespeichert, wer kalibriert oder gewechselt hat. Das Buchungsjournal trägt wie überall das Kürzel.
Nur Standardbibliothek.
"""
import hashlib
import re
from datetime import datetime, timedelta, timezone

ELEMENTE, SYSTEME, EXEMPLARE, BEDARF = "taster_elemente", "taster_systeme", "taster_exemplare", "taster_bedarf"
ELEMENTARTEN = {"wechselteller": "Wechselteller", "verlaengerung": "Verlängerung", "wuerfel": "Würfel",
                "taststift": "Taststift", "schraube": "Schraube"}
# Richtungen der Antastelemente (Zeiss-Zuordnung probe_mapping.csv: 1_-Z, 2_+Y, 3_+X, 4_-Y, 5_-X). Reihenfolge = Vorgabe der Nummerierung.
RICHTUNGEN = ["-Z", "+Y", "+X", "-Y", "-X"]
STATUS = {"frei": "frei", "im_einsatz": "im Einsatz", "gesperrt": "gesperrt", "ausgemustert": "ausgemustert"}
GRUENDE = ["Verschleiß", "Bruch", "Kollision", "Umbau", "Sonstiges"]
# Wer Katalog, Systeme, Exemplare, Kalibrierung und Bedarf pflegen darf (Anwender 18.12.2026: QS / Messraum; Feinheiten → Bereich 16)
PFLEGE_ROLLEN = {"qs", "admin"}
NR_RE = re.compile(r"[A-Z0-9][A-Z0-9._/-]{0,39}")
MASCHINE_RE = re.compile(r"\d{3,6}")
MAX_TEXT = 500


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def darf(me):
    if not (me and (me.get("admin") or set(me.get("rollen") or []) & PFLEGE_ROLLEN)):
        raise PermissionError("Messtaster pflegen dürfen QS / Messraum und Administratoren")


# ------------------------------------------------------------------ Eingaben prüfen
def _nr(x, was="Nummer", optional=False):
    x = str(x or "").strip().upper()
    if not x:
        if optional:
            return ""
        raise ValueError(f"{was} fehlt")
    if not NR_RE.fullmatch(x):
        raise ValueError(f"{was} ungültig: {x[:40]} (Buchstaben, Ziffern und . _ / - , höchstens 40 Zeichen)")
    return x


def _text(x, was, maxl=MAX_TEXT):
    x = str(x or "").strip()
    if len(x) > maxl:
        raise ValueError(f"{was} zu lang (höchstens {maxl} Zeichen)")
    return x


def _zahl(x, was, optional=True, positiv=False):
    if x in ("", None):
        if optional:
            return None
        raise ValueError(f"{was} fehlt")
    try:
        z = float(str(x).replace(",", "."))
    except ValueError:
        raise ValueError(f"{was} als Zahl angeben")
    if z != z or z in (float("inf"), float("-inf")):
        raise ValueError(f"{was} als Zahl angeben")
    if z < 0 or (positiv and z == 0):
        raise ValueError(f"{was} muss {'größer als' if positiv else 'mindestens'} 0 sein")
    return round(z, 4)


def _gewinde(x, was, pflicht):
    x = _text(x, was, 30)
    if pflicht and not x:
        raise ValueError(f"{was} fehlt")
    return x


def _gw(x):
    """Gewinde zum Vergleichen: Groß-/Kleinschreibung und Leerzeichen zählen nicht (M3 XXT = m3xxt)."""
    return re.sub(r"\s+", "", str(x or "").upper())


def _zeit(x, was="Zeitpunkt"):
    """ISO-Zeitpunkt oder Datum → UTC-Text. Leer = jetzt. Mehr als einen Tag in der Zukunft ist ein Tippfehler."""
    if not x:
        return jetzt()
    x = str(x).strip()
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", x):
            # Nur ein Datum: heute = jetzt (sonst läge die Kalibrierung vor einem Wechsel von heute früh), früher = Ende dieses Tages
            tag = datetime.fromisoformat(x).date()
            if tag == datetime.now(timezone.utc).date():
                return jetzt()
            x = f"{x}T23:59:59+00:00"
        t = datetime.fromisoformat(x.replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(f"{was} ungültig (z. B. 2026-12-18 oder 2026-12-18T08:30)")
    if t.tzinfo is None:
        t = t.replace(tzinfo=timezone.utc)
    t = t.astimezone(timezone.utc)
    if t > datetime.now(timezone.utc) + timedelta(days=1):
        raise ValueError(f"{was} liegt in der Zukunft")
    return t.isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _ort(db, ort):
    """'' = unbekannt, Maschinennummer (Messmaschine) oder ein angelegter Lagerort."""
    ort = str(ort or "").strip()
    if not ort or MASCHINE_RE.fullmatch(ort):
        return ort
    if not db.hole("orte", ort)[0]:
        raise LookupError(f"Ort {ort} ist nicht angelegt (Lagerort wählen oder Maschinennummer eingeben)")
    return ort


def _nummer_vergeben(db, name, praefix):
    with db.lock:
        try:
            n = db.naechster_zaehler(name)
            db.con.commit()
        except Exception:
            db.con.rollback()
            raise
    return f"{praefix}-{n:05d}"


def _journal(ts, text):
    return {"op": "add", "c": "buchungen", "d": {"ts": ts, "typ": "Messtaster", "text": text}}


# ------------------------------------------------------------------ Katalog
def element_speichern(db, j, me):
    """Tasterelement anlegen oder ändern (Schlüssel = Bestellnummer des Herstellers). Gewinde und Art lassen sich nicht mehr
    ändern, sobald das Element in einem Tastersystem oder Exemplar steckt – sonst stimmt dort die Passprüfung nicht mehr."""
    darf(me)
    nr = _nr(j.get("element_nr"), "Bestellnummer")
    art = str(j.get("elementart") or "")
    if art not in ELEMENTARTEN:
        raise ValueError("Art wählen: " + ", ".join(ELEMENTARTEN.values()))
    d = {"element_nr": nr, "elementart": art, "bezeichnung": _text(j.get("bezeichnung"), "Bezeichnung", 120),
         "hersteller": _text(j.get("hersteller"), "Hersteller", 40) or "Zeiss", "material": _text(j.get("material"), "Material", 40),
         "form": _text(j.get("form"), "Form", 40), "ist_aktiv": j.get("ist_aktiv") is not False,
         "laenge_mm": _zahl(j.get("laenge_mm"), "Länge"), "gewicht_g": _zahl(j.get("gewicht_g"), "Gewicht"),
         "notiz": _text(j.get("notiz"), "Notiz")}
    d["gewinde_ein"] = _gewinde(j.get("gewinde_ein"), "Anschluss zur Maschine (Gewinde)", art in ("verlaengerung", "wuerfel", "taststift", "schraube"))
    d["gewinde_aus"] = _gewinde(j.get("gewinde_aus"), "Anschluss nach außen (Gewinde)", art in ("wechselteller", "verlaengerung"))
    if art in ("taststift", "schraube", "wuerfel"):
        d["gewinde_aus"] = ""
    if art == "wechselteller":
        d["hoechstgewicht_g"] = _zahl(j.get("hoechstgewicht_g"), "Höchstgewicht")
    if art == "taststift":
        d["kugel_durchmesser_mm"] = _zahl(j.get("kugel_durchmesser_mm"), "Kugel-Ø", optional=False, positiv=True)
        d["messlaenge_mm"] = _zahl(j.get("messlaenge_mm"), "Messlänge")
        d["schaft_durchmesser_mm"] = _zahl(j.get("schaft_durchmesser_mm"), "Schaft-Ø")
    if art == "wuerfel":
        anschl, gesehen = [], set()
        for a in j.get("anschluesse") or []:
            r = str(a.get("antastrichtung") or "").strip().upper()
            if r not in RICHTUNGEN:
                raise ValueError("Richtung des Würfelanschlusses: " + ", ".join(RICHTUNGEN))
            if r in gesehen:
                raise ValueError(f"Richtung {r} ist doppelt")
            gesehen.add(r)
            anschl.append({"antastrichtung": r, "gewinde": _gewinde(a.get("gewinde"), f"Gewinde {r}", True)})
        if not anschl:
            raise ValueError("Ein Würfel braucht mindestens einen Anschluss (Richtung mit Gewinde)")
        d["anschluesse"] = sorted(anschl, key=lambda a: RICHTUNGEN.index(a["antastrichtung"]))
    alt, ver = db.hole(ELEMENTE, nr)
    ts = jetzt()
    if alt:
        gebraucht = _verwendung(db, nr)
        if gebraucht and any(alt.get(f) != d.get(f) for f in ("elementart", "gewinde_ein", "gewinde_aus", "anschluesse")):
            raise ValueError(f"{nr} steckt in {gebraucht} – Art und Gewinde lassen sich nicht mehr ändern. "
                             "Stattdessen ein neues Element mit eigener Nummer anlegen.")
        d["angelegt_am"] = alt.get("angelegt_am") or ts
    else:
        d["angelegt_am"] = ts
    d["geaendert_am"] = ts
    op = {"op": "set", "c": ELEMENTE, "id": nr, "d": d}
    if alt:
        op["ifVersion"] = ver
    db.schreiben([op, _journal(ts, f"Tasterelement {nr} ({ELEMENTARTEN[art]}) {'geändert' if alt else 'angelegt'}")],
                 wer=me.get("id", ""), intern=True)
    return d


def _belegung(k):
    """Alle Element-Nummern einer Konfiguration."""
    n = [k.get("wechselteller"), k.get("wuerfel")] + list(k.get("verlaengerungen") or [])
    n += [s.get("element_nr") for s in (k.get("staebe") or []) + (k.get("schrauben") or [])]
    return {x for x in n if x}


def _verwendung(db, nr):
    """Wo steckt das Element? → Text wie '2 Tastersystemen und 1 Exemplar' oder ''."""
    s = len(db.finde(SYSTEME, lambda d: nr in _belegung(d.get("konfiguration") or {})))
    e = len(db.finde(EXEMPLARE, lambda d: nr in _belegung(d.get("konfiguration") or {})))
    teile = []
    if s:
        teile.append(f"{s} Tastersystem" + ("en" if s != 1 else ""))
    if e:
        teile.append(f"{e} Exemplar" + ("en" if e != 1 else ""))
    return " und ".join(teile)


# ------------------------------------------------------------------ Konfigurator
def konfig_lesen(j):
    """Eingabe des Konfigurators → feste Form. Akzeptiert die Konfiguration selbst oder ein Objekt mit 'konfiguration'."""
    k = j.get("konfiguration") if isinstance(j.get("konfiguration"), dict) else j

    def liste(name):
        out = []
        for s in k.get(name) or []:
            if not isinstance(s, dict):
                raise ValueError(f"{name}: Einträge brauchen antastrichtung und element_nr")
            nr = _nr(s.get("element_nr"), "Element", optional=True)
            if nr:
                out.append({"antastrichtung": str(s.get("antastrichtung") or "").strip().upper(), "element_nr": nr})
        return out

    return {"wechselteller": _nr(k.get("wechselteller"), "Wechselteller", optional=True),
            "verlaengerungen": [_nr(x, "Verlängerung") for x in (k.get("verlaengerungen") or []) if str(x or "").strip()],
            "wuerfel": _nr(k.get("wuerfel"), "Würfel", optional=True),
            "staebe": liste("staebe"), "schrauben": liste("schrauben")}


def pruefen(db, j):
    """Passprüfung einer Konfiguration, schreibt nichts. Gibt zurück: ok, fehler, warnungen, konfiguration (normalisiert),
    stueckliste, antastelemente, gewicht_g, schluessel (gleiche Elemente in gleicher Richtung = gleicher Schlüssel) und
    vorhanden (Nummer des Tastersystems mit demselben Schlüssel, sonst None)."""
    k = konfig_lesen(j)
    fehler, warn, kat = [], [], {}

    def el(nr, art, wo):
        if nr not in kat:
            kat[nr] = db.hole(ELEMENTE, nr)[0]
        d = kat[nr]
        if not d:
            fehler.append(f"{wo}: {nr} gibt es im Katalog nicht")
            return None
        if d.get("elementart") != art:
            fehler.append(f"{wo}: {nr} ist ein {ELEMENTARTEN.get(d.get('elementart'), '?')}, hier gehört ein {ELEMENTARTEN[art]} hin")
            return None
        if d.get("ist_aktiv") is False:
            warn.append(f"{nr} ist im Katalog als nicht mehr verwendet markiert")
        return d

    def passt(aussen, innen, von, nach):
        if _gw(aussen) != _gw(innen):
            fehler.append(f"{von} (Gewinde {aussen or '–'}) passt nicht an {nach} (Gewinde {innen or '–'})")

    teile = []                                    # (Art, Katalogeintrag, Richtung) in Aufbaureihenfolge
    wt = el(k["wechselteller"], "wechselteller", "Wechselteller") if k["wechselteller"] else None
    if not k["wechselteller"]:
        fehler.append("Wechselteller wählen")
    if wt:
        teile.append(("wechselteller", wt, None))
    kette = wt
    for i, nr in enumerate(k["verlaengerungen"], 1):
        v = el(nr, "verlaengerung", f"Verlängerung {i}")
        if v:
            if kette:
                passt(kette.get("gewinde_aus"), v.get("gewinde_ein"), _name(kette), f"Verlängerung {nr}")
            teile.append(("verlaengerung", v, None))
            kette = v
    wf = None
    staebe = []
    if k["wuerfel"]:
        wf = el(k["wuerfel"], "wuerfel", "Würfel")
        if wf:
            if kette:
                passt(kette.get("gewinde_aus"), wf.get("gewinde_ein"), _name(kette), f"Würfel {k['wuerfel']}")
            teile.append(("wuerfel", wf, None))
        if not k["staebe"]:
            fehler.append("Am Würfel fehlt mindestens ein Taststift")
        belegt = set()
        anschl = {a["antastrichtung"]: a["gewinde"] for a in (wf or {}).get("anschluesse") or []}
        for s in k["staebe"]:
            r, nr = s["antastrichtung"], s["element_nr"]
            if r not in RICHTUNGEN:
                fehler.append(f"Taststift {nr}: Richtung {r or '–'} unbekannt (erlaubt: {', '.join(RICHTUNGEN)})")
                continue
            if r in belegt:
                fehler.append(f"Richtung {r} ist zweimal belegt")
                continue
            belegt.add(r)
            t = el(nr, "taststift", f"Taststift {r}")
            if wf and r not in anschl:
                fehler.append(f"Der Würfel {k['wuerfel']} hat keinen Anschluss in Richtung {r}")
            elif t and wf:
                passt(anschl[r], t.get("gewinde_ein"), f"Würfel-Anschluss {r}", f"Taststift {nr}")
            if t:
                staebe.append((r, nr, t))
        for s in k["schrauben"]:
            r, nr = s["antastrichtung"], s["element_nr"]
            sc = el(nr, "schraube", f"Schraube {r or ''}".strip())
            if not r:
                continue                           # lose Schraube (Zubehör): keine Prüfung
            if r not in anschl:
                fehler.append(f"Schraube {nr}: Der Würfel hat keinen Anschluss in Richtung {r}")
            elif r in belegt:
                fehler.append(f"Schraube {nr}: Richtung {r} ist schon mit einem Taststift belegt")
            elif sc:
                passt(anschl[r], sc.get("gewinde_ein"), f"Würfel-Anschluss {r}", f"Schraube {nr}")
                belegt.add(r)
    else:
        if k["schrauben"]:
            fehler.append("Schrauben verschließen Würfelanschlüsse – ohne Würfel nicht möglich")
        if len(k["staebe"]) != 1:
            fehler.append("Ohne Würfel genau einen Taststift wählen (Einzeltaster)")
        for s in k["staebe"][:1]:
            r = s["antastrichtung"] or "-Z"
            if r != "-Z":
                fehler.append("Ein Einzeltaster ohne Würfel zeigt nach -Z")
            t = el(s["element_nr"], "taststift", "Taststift")
            if t:
                if kette:
                    passt(kette.get("gewinde_aus"), t.get("gewinde_ein"), _name(kette), f"Taststift {s['element_nr']}")
                staebe.append(("-Z", s["element_nr"], t))
    for r, nr, t in staebe:
        teile.append(("taststift", t, r))
    for s in k["schrauben"]:
        d = kat.get(s["element_nr"])
        if d and d.get("elementart") == "schraube":
            teile.append(("schraube", d, s["antastrichtung"] or None))
    # Normalisierte Konfiguration: Einzeltaster bekommt die Richtung -Z ausdrücklich
    if not k["wuerfel"] and len(k["staebe"]) == 1:
        k["staebe"][0]["antastrichtung"] = "-Z"
    stueck = [{"position": i, "elementart": a, "element_nr": d["element_nr"], "bezeichnung": d.get("bezeichnung") or "",
               **({"antastrichtung": r} if r else {})} for i, (a, d, r) in enumerate(teile, 1)]
    anta = [{"antastelement_nr": i, "name": f"{i}_{r}", "antastrichtung": r, "element_nr": nr,
             "kugel_durchmesser_mm": t.get("kugel_durchmesser_mm"), "messlaenge_mm": t.get("messlaenge_mm")}
            for i, (r, nr, t) in enumerate(staebe, 1)]
    gewichte = [d.get("gewicht_g") for _, d, _ in teile]
    gewicht = round(sum(g for g in gewichte if g is not None), 3) if teile else None
    if teile and any(g is None for g in gewichte):
        warn.append("Bei mindestens einem Element ist kein Gewicht hinterlegt – das Gesamtgewicht ist unvollständig")
    if wt and wt.get("hoechstgewicht_g") and gewicht is not None and gewicht > wt["hoechstgewicht_g"]:
        fehler.append(f"Zu schwer: {gewicht:g} g, der Wechselteller trägt höchstens {wt['hoechstgewicht_g']:g} g")
    sk = "|".join([k["wechselteller"], *k["verlaengerungen"], k["wuerfel"],
                   *sorted(f"{s['antastrichtung']}={s['element_nr']}" for s in k["staebe"]),
                   *sorted(f"S{s['antastrichtung']}={s['element_nr']}" for s in k["schrauben"])])
    schluessel = hashlib.sha1(sk.encode("utf-8")).hexdigest()[:12]
    vorh = db.finde(SYSTEME, lambda d: d.get("schluessel") == schluessel) if not fehler else []
    return {"ok": not fehler, "fehler": fehler, "warnungen": warn, "konfiguration": k, "stueckliste": stueck,
            "antastelemente": anta, "gewicht_g": gewicht, "schluessel": schluessel, "vorhanden": vorh[0] if vorh else None}


def _name(d):
    return f"{ELEMENTARTEN.get(d.get('elementart'), 'Element')} {d.get('element_nr')}"


def system_anlegen(db, j, me):
    """Tastersystem aus einer geprüften Konfiguration anlegen. Gibt es die Kombination schon, kommt dieses System mit schon=True
    zurück (nichts wird doppelt angelegt). Nummer: eigene (z. B. die Zeiss-Nummer QT42001) oder TS-00001 fortlaufend."""
    darf(me)
    p = pruefen(db, j)
    if not p["ok"]:
        raise ValueError("Diese Kombination geht nicht: " + "; ".join(p["fehler"]))
    if p["vorhanden"]:
        return dict(db.hole(SYSTEME, p["vorhanden"])[0], schon=True)
    nr = _nr(j.get("system_nr"), "Systemnummer", optional=True)
    if nr:
        if db.hole(SYSTEME, nr)[0]:
            raise ValueError(f"Die Systemnummer {nr} gibt es schon")
    else:
        nr = _nummer_vergeben(db, "taster_system", "TS")
    n = len(p["antastelemente"])
    bez = _text(j.get("bezeichnung"), "Bezeichnung", 120) or (
        f"Sterntaster, {n} Antastelement{'e' if n != 1 else ''}" if p["konfiguration"]["wuerfel"]
        else "Einzeltaster Ø%g" % (p["antastelemente"][0]["kugel_durchmesser_mm"] or 0))
    ts = jetzt()
    d = {"system_nr": nr, "bezeichnung": bez, "schluessel": p["schluessel"], "konfiguration": p["konfiguration"],
         "stueckliste": p["stueckliste"], "antastelemente": p["antastelemente"], "gewicht_g": p["gewicht_g"],
         "ist_aktiv": True, "notiz": _text(j.get("notiz"), "Notiz"), "angelegt_am": ts, "geaendert_am": ts}
    db.schreiben([{"op": "set", "c": SYSTEME, "id": nr, "d": d}, _journal(ts, f"Tastersystem {nr} angelegt: {bez}")],
                 wer=me.get("id", ""), intern=True)
    return dict(d, schon=False)


# ------------------------------------------------------------------ Exemplare
def exemplar_anlegen(db, j, me):
    darf(me)
    sn = _nr(j.get("system_nr"), "Tastersystem")
    s = db.hole(SYSTEME, sn)[0]
    if not s:
        raise LookupError(f"Tastersystem {sn} gibt es nicht")
    ort = _ort(db, j.get("ort"))
    tage = j.get("kalibrierintervall_tage")
    tage = None if tage in ("", None) else int(_zahl(tage, "Kalibrierintervall in Tagen", positiv=True))
    nr = _nummer_vergeben(db, "taster_exemplar", "TE")
    ts = jetzt()
    d = {"exemplar_nr": nr, "system_nr": sn, "konfiguration": s["konfiguration"], "ort": ort,
         "status": "im_einsatz" if MASCHINE_RE.fullmatch(ort) else "frei", "ist_aktiv": True, "kalibrierintervall_tage": tage,
         "notiz": _text(j.get("notiz"), "Notiz"), "kalibrierungen": [], "wechsel": [], "angelegt_am": ts, "geaendert_am": ts}
    db.schreiben([{"op": "set", "c": EXEMPLARE, "id": nr, "d": d}, _journal(ts, f"Messtaster {nr} angelegt (System {sn})")],
                 wer=me.get("id", ""), intern=True)
    return d


def _exemplar(db, j):
    nr = _nr(j.get("exemplar_nr"), "Exemplar")
    d, ver = db.hole(EXEMPLARE, nr)
    if not d:
        raise LookupError(f"Messtaster {nr} gibt es nicht")
    return nr, d, ver


def bewegen(db, j, me):
    """Ort (Lagerort oder Messmaschine) und/oder Status ändern. Ohne Status: Maschine → im Einsatz, Lagerort → frei."""
    darf(me)
    nr, d, ver = _exemplar(db, j)
    neu = {}
    if "ort" in j:
        neu["ort"] = _ort(db, j.get("ort"))
    status = str(j.get("status") or "").strip()
    if status and status not in STATUS:
        raise ValueError("Status: " + ", ".join(STATUS))
    ort = neu.get("ort", d.get("ort") or "")
    if not status and "ort" in j and d.get("status") != "ausgemustert":
        status = "im_einsatz" if MASCHINE_RE.fullmatch(ort) else ("frei" if d.get("status") == "im_einsatz" else "")
    if d.get("status") == "ausgemustert" and status != "ausgemustert" and (status or "ort" in j):
        raise ValueError("Ein ausgemusterter Messtaster bleibt ausgemustert")
    if status == "im_einsatz" and not MASCHINE_RE.fullmatch(ort):
        raise ValueError("Im Einsatz heißt: an einer Messmaschine – Maschinennummer als Ort angeben")
    if status == "ausgemustert":
        neu["ort"], ort = "", ""
        neu["ist_aktiv"] = False
    if status:
        neu["status"] = status
    if "notiz" in j:
        neu["notiz"] = _text(j.get("notiz"), "Notiz")
    if "kalibrierintervall_tage" in j:
        t = j.get("kalibrierintervall_tage")
        neu["kalibrierintervall_tage"] = None if t in ("", None) else int(_zahl(t, "Kalibrierintervall in Tagen", positiv=True))
    if not neu:
        return d
    ts = jetzt()
    neu["geaendert_am"] = ts
    text = f"Messtaster {nr}: " + ", ".join(
        x for x in (f"Ort {neu['ort'] or '–'}" if "ort" in neu else "", f"Status {STATUS[neu['status']]}" if "status" in neu else "") if x) \
        if ("ort" in neu or "status" in neu) else f"Messtaster {nr} geändert"
    db.schreiben([{"op": "update", "c": EXEMPLARE, "id": nr, "ifVersion": ver, "d": neu}, _journal(ts, text)],
                 wer=me.get("id", ""), intern=True)
    return db.hole(EXEMPLARE, nr)[0]


def kalibrieren(db, j, me):
    """Kalibrierung erfassen: je Antastelement Ø effektiv und Formabweichung. j: {exemplar_nr, kalibriert_am, messmaschine_nr,
    messwerte: [{antastelement_nr, durchmesser_effektiv_mm, formabweichung_mm}], trotzdem}. Ein Ø, der um mehr als 5 %
    (mindestens 0,05 mm) vom Kugel-Ø abweicht, wird abgelehnt (Tippfehler), außer mit trotzdem=True."""
    darf(me)
    nr, d, ver = _exemplar(db, j)
    if d.get("status") == "ausgemustert":
        raise ValueError("Ausgemusterte Messtaster werden nicht mehr kalibriert")
    anta = {a["antastelement_nr"]: a for a in pruefen(db, {"konfiguration": d["konfiguration"]})["antastelemente"]}
    am = _zeit(j.get("kalibriert_am"), "Datum der Kalibrierung")
    mm = _nr(j.get("messmaschine_nr"), "Messmaschine", optional=True)
    if mm and not MASCHINE_RE.fullmatch(mm):
        raise ValueError("Messmaschine als Maschinennummer angeben (z. B. 7300)")
    neu, gesehen = [], set()
    for m in j.get("messwerte") or []:
        try:
            an = int(m.get("antastelement_nr"))
        except (TypeError, ValueError):
            raise ValueError("Antastelement-Nummer fehlt")
        if an not in anta:
            raise ValueError(f"Antastelement {an} gibt es an diesem Messtaster nicht (1–{len(anta)})")
        if an in gesehen:
            raise ValueError(f"Antastelement {an} ist doppelt")
        gesehen.add(an)
        ds = _zahl(m.get("durchmesser_effektiv_mm"), f"Ø effektiv von {anta[an]['name']}", optional=False, positiv=True)
        fa = _zahl(m.get("formabweichung_mm"), f"Formabweichung von {anta[an]['name']}")
        kugel = anta[an].get("kugel_durchmesser_mm")
        if kugel and abs(ds - kugel) > max(0.05 * kugel, 0.05) and not j.get("trotzdem"):
            raise ValueError(f"{anta[an]['name']}: Ø effektiv {ds:g} passt nicht zur Kugel Ø {kugel:g} – Tippfehler? "
                             "Stimmt der Wert, trotzdem speichern.")
        e = {"kalibriert_am": am, "antastelement_nr": an, "durchmesser_effektiv_mm": ds}
        if fa is not None:
            e["formabweichung_mm"] = fa
        if mm:
            e["messmaschine_nr"] = mm
        neu.append(e)
    if not neu:
        raise ValueError("Mindestens einen Messwert eintragen (Ø effektiv je Antastelement)")
    ts = jetzt()
    liste = sorted((d.get("kalibrierungen") or []) + neu, key=lambda e: (e["kalibriert_am"], e["antastelement_nr"]))
    db.schreiben([{"op": "update", "c": EXEMPLARE, "id": nr, "ifVersion": ver, "d": {"kalibrierungen": liste, "geaendert_am": ts}},
                  _journal(ts, f"Messtaster {nr} kalibriert: " + ", ".join(anta[e["antastelement_nr"]]["name"] for e in neu))],
                 wer=me.get("id", ""), intern=True)
    return kalibrierstatus(db.hole(EXEMPLARE, nr)[0])


def wechseln(db, j, me):
    """Ein Element tauschen (Verschleiß, Bruch, Kollision, Umbau). j: {exemplar_nr, position, element_nr, grund, notiz}.
    Das neue Element muss dieselbe Art haben und passen. Die Kalibrierung wird ungültig: bei einem Taststift für sein
    Antastelement, bei Wechselteller, Verlängerung, Würfel und Schraube für alle."""
    darf(me)
    nr, d, ver = _exemplar(db, j)
    if d.get("status") == "ausgemustert":
        raise ValueError("Ausgemusterte Messtaster werden nicht mehr umgebaut")
    grund = str(j.get("grund") or "").strip()
    if grund not in GRUENDE:
        raise ValueError("Grund wählen: " + ", ".join(GRUENDE))
    notiz = _text(j.get("notiz"), "Notiz")
    if grund == "Sonstiges" and not notiz:
        raise ValueError("Bei „Sonstiges“ bitte kurz beschreiben, was getauscht wurde")
    neu_nr = _nr(j.get("element_nr"), "Neues Element")
    alt = pruefen(db, {"konfiguration": d["konfiguration"]})
    try:
        pos = int(j.get("position"))
    except (TypeError, ValueError):
        raise ValueError("Position fehlt")
    st = next((s for s in alt["stueckliste"] if s["position"] == pos), None)
    if not st:
        raise ValueError(f"Position {pos} gibt es an diesem Messtaster nicht")
    k = {**d["konfiguration"], "verlaengerungen": list(d["konfiguration"].get("verlaengerungen") or []),
         "staebe": [dict(s) for s in d["konfiguration"].get("staebe") or []],
         "schrauben": [dict(s) for s in d["konfiguration"].get("schrauben") or []]}
    art, betrifft = st["elementart"], "alle"
    if art == "wechselteller":
        k["wechselteller"] = neu_nr
    elif art == "wuerfel":
        k["wuerfel"] = neu_nr
    elif art == "verlaengerung":
        i = sum(1 for s in alt["stueckliste"] if s["elementart"] == "verlaengerung" and s["position"] < pos)
        k["verlaengerungen"][i] = neu_nr
    else:
        liste = k["staebe"] if art == "taststift" else k["schrauben"]
        for s in liste:
            if (s["antastrichtung"] or None) == st.get("antastrichtung") and s["element_nr"] == st["element_nr"]:
                s["element_nr"] = neu_nr
                break
        if art == "taststift":
            betrifft = next(a["name"] for a in alt["antastelemente"] if a["antastrichtung"] == st["antastrichtung"])
    neu = pruefen(db, {"konfiguration": k})
    if not neu["ok"]:
        raise ValueError(f"{neu_nr} passt dort nicht: " + "; ".join(neu["fehler"]))
    ts = jetzt()
    eintrag = {"wechsel_am": ts, "position": pos, "elementart": art, "element_nr_alt": st["element_nr"], "element_nr_neu": neu_nr,
               "grund": grund, "betrifft": betrifft}
    if notiz:
        eintrag["notiz"] = notiz
    db.schreiben([{"op": "update", "c": EXEMPLARE, "id": nr, "ifVersion": ver,
                   "d": {"konfiguration": neu["konfiguration"], "wechsel": (d.get("wechsel") or []) + [eintrag], "geaendert_am": ts}},
                  _journal(ts, f"Messtaster {nr}: {ELEMENTARTEN[art]} {st['element_nr']} → {neu_nr} ({grund})"
                               + (f", betrifft {betrifft}" if betrifft != "alle" else ""))],
                 wer=me.get("id", ""), intern=True)
    return db.hole(EXEMPLARE, nr)[0]


def kalibrierstatus(e, jetzt_iso=None):
    """Kalibrierstand eines Exemplars je Antastelement. status je Antastelement und gesamt (schlechtester):
    ok, faellig (Intervall abgelaufen), nach_wechsel (seit dem letzten Wechsel nicht neu kalibriert), nie (noch nie kalibriert).
    Einzige Berechnung – die Oberfläche holt sie über /api/taster/status."""
    jetzt_ = datetime.fromisoformat((jetzt_iso or jetzt()).replace("Z", "+00:00"))
    tage = e.get("kalibrierintervall_tage")
    k = e.get("konfiguration") or {}
    staebe = k.get("staebe") or []
    namen = []
    for i, s in enumerate(staebe, 1):
        r = s.get("antastrichtung") or "-Z"
        namen.append((i, f"{i}_{r}"))
    wechsel = e.get("wechsel") or []
    je = []
    for nr, name in namen:
        eigene = [x for x in e.get("kalibrierungen") or [] if x.get("antastelement_nr") == nr]
        letzte = max(eigene, key=lambda x: x["kalibriert_am"]) if eigene else None
        seit = max([w["wechsel_am"] for w in wechsel if w.get("betrifft") in ("alle", name)] or [""])
        if not letzte:
            st = "nie"
        elif seit and letzte["kalibriert_am"] < seit:
            st = "nach_wechsel"
        elif tage and jetzt_ - datetime.fromisoformat(letzte["kalibriert_am"].replace("Z", "+00:00")) > timedelta(days=tage):
            st = "faellig"
        else:
            st = "ok"
        je.append({"antastelement_nr": nr, "name": name, "status": st,
                   "letzte_am": letzte["kalibriert_am"] if letzte else None,
                   "durchmesser_effektiv_mm": letzte["durchmesser_effektiv_mm"] if letzte else None,
                   "formabweichung_mm": letzte.get("formabweichung_mm") if letzte else None,
                   "faellig_am": (datetime.fromisoformat(letzte["kalibriert_am"].replace("Z", "+00:00")) + timedelta(days=tage)
                                  ).date().isoformat() if letzte and tage else None})
    rang = ["ok", "faellig", "nach_wechsel", "nie"]
    gesamt = max((x["status"] for x in je), key=rang.index) if je else "nie"
    return {"status": gesamt, "je_antastelement": je}


# ------------------------------------------------------------------ Bedarf je Messprogramm
def bedarf_speichern(db, j, me):
    """Welche Tastersysteme ein Messprogramm braucht. j: {messprogramm_nr, bezeichnung, maschine_nr, systeme: [{system_nr, bemerkung}]}."""
    darf(me)
    nr = _nr(j.get("messprogramm_nr"), "Messprogramm")
    mm = _nr(j.get("maschine_nr"), "Messmaschine", optional=True)
    if mm and not MASCHINE_RE.fullmatch(mm):
        raise ValueError("Messmaschine als Maschinennummer angeben (z. B. 7300)")
    sys_, gesehen = [], set()
    for s in j.get("systeme") or []:
        sn = _nr(s.get("system_nr"), "Tastersystem", optional=True)
        if not sn or sn in gesehen:
            continue
        if not db.hole(SYSTEME, sn)[0]:
            raise LookupError(f"Tastersystem {sn} gibt es nicht")
        gesehen.add(sn)
        e = {"system_nr": sn}
        b = _text(s.get("bemerkung"), "Bemerkung", 200)
        if b:
            e["bemerkung"] = b
        sys_.append(e)
    alt, ver = db.hole(BEDARF, nr)
    ts = jetzt()
    d = {"messprogramm_nr": nr, "bezeichnung": _text(j.get("bezeichnung"), "Bezeichnung", 120), "maschine_nr": mm, "systeme": sys_,
         "angelegt_am": (alt or {}).get("angelegt_am") or ts, "geaendert_am": ts}
    op = {"op": "set", "c": BEDARF, "id": nr, "d": d}
    if alt:
        op["ifVersion"] = ver
    db.schreiben([op, _journal(ts, f"Messprogramm {nr}: {len(sys_)} Tastersystem(e) hinterlegt")], wer=me.get("id", ""), intern=True)
    return d


def status_alle(db, jetzt_iso=None):
    """Abgeleitete Stände für die Oberfläche: Kalibrierstand je Exemplar und Bereitschaft je Messprogramm.
    Ein Exemplar ist verfügbar, wenn es frei ist (oder an der Messmaschine des Programms im Einsatz) und alle Antastelemente
    gültig kalibriert sind."""
    ex = [db.hole(EXEMPLARE, i)[0] for i in db.finde(EXEMPLARE, lambda d: True)]
    ex = [e for e in ex if e]
    kal = {e["exemplar_nr"]: kalibrierstatus(e, jetzt_iso) for e in ex}
    bedarf = {}
    for i in db.finde(BEDARF, lambda d: True):
        b = db.hole(BEDARF, i)[0]
        if not b:
            continue
        zeilen, bereit = [], True
        for s in b.get("systeme") or []:
            mit = [e for e in ex if e.get("system_nr") == s["system_nr"] and e.get("status") != "ausgemustert"]
            ok = [e["exemplar_nr"] for e in mit if kal[e["exemplar_nr"]]["status"] == "ok"
                  and (e.get("status") == "frei" or (e.get("status") == "im_einsatz" and b.get("maschine_nr") and str(e.get("ort")) == b["maschine_nr"]))]
            bereit = bereit and bool(ok)
            zeilen.append({"system_nr": s["system_nr"], "anzahl_exemplare": len(mit), "verfuegbar": ok})
        bedarf[b["messprogramm_nr"]] = {"ist_bereit": bereit and bool(zeilen), "systeme": zeilen}
    return {"exemplare": kal, "bedarf": bedarf}
