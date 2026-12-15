# -*- coding: utf-8 -*-
"""
Rüstfotos – Fotos und Hinweise zu Aufspannungen, Vorrichtungen und Rüstsituationen (Konzept docs/RUESTFOTOS.md).

Ein Foto (oder ein Hinweis ohne Bild) hängt an
  - Artikel + Arbeitsgang (die Aufspannung ergibt sich aus dem AG) – so findet FINDUS es beim nächsten Auftrag,
  - optional der Maschine, auf der es aufgenommen wurde (gleiche Maschine wird zuerst gezeigt),
  - optional einer Vorrichtung (eigene Artikelnummer, QR FINDUS:VR:<Artikelnr>).

Datenschutz: Es wird nicht gespeichert, wer ein Foto aufgenommen oder geändert hat. EXIF-Daten (GPS, Gerät, Zeit)
werden beim Ablegen entfernt. Im Fotodialog steht der Hinweis, keine Personen zu fotografieren.

Bilder liegen als Dateien im Foto-Ordner (FINDUS_FOTO_DIR, sonst <FINDUS_DATEN>/fotos), die Angaben dazu als
Dokument in der Sammlung „fotos“. Fotos werden nie gelöscht, nur als „veraltet“ markiert.

Nur Standardbibliothek.
"""
import base64
import binascii
import os
import re
from datetime import datetime, timezone

SAMMLUNG = "fotos"
# Feste Tag-Liste (erster Entwurf, Anwender 14.12.2026). Reihenfolge = Reihenfolge in der App.
TAGS = ["Aufspannung", "Vorrichtung", "Spannmittel/Backen", "Nullpunkt/Bezug", "Anschlag/Ausrichtung",
        "Werkzeugsituation", "Achtung/Kollision", "Messen/Prüfen", "Fertigteil"]
# Wer Fotos pflegen darf (Tags/Hinweis ändern, Hauptfoto, veraltet). Erst einmal jeder Einrichter (Anwender 14.12.2026).
PFLEGE_ROLLEN = {"einrichter", "admin"}
MAX_BILD = 8_000_000          # Bytes nach dem Verkleinern in der App (üblich 200–600 kB)
MAX_VORSCHAU = 400_000
MAX_NOTIZ = 1000
ID_RE = re.compile(r"F-\d{6}")
ARTIKEL_RE = re.compile(r"[A-Z0-9][A-Z0-9._-]{0,39}")
_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def ordner():
    """Foto-Ordner. Liegt bewusst außerhalb des Programmordners (Aktualisieren kopiert nur Code)."""
    o = os.environ.get("FINDUS_FOTO_DIR")
    if not o:
        daten = os.environ.get("FINDUS_DATEN") or (r"C:\FINDUS-Daten" if os.name == "nt"
                                                   else os.path.join(os.path.dirname(os.path.abspath(__file__)), "daten"))
        o = os.path.join(daten, "fotos")
    return o


# ------------------------------------------------------------------ JPEG prüfen und bereinigen
def jpeg_bereinigen(b):
    """Prüft ein JPEG und entfernt Metadaten (EXIF/GPS, XMP, ICC, Kommentare): APP1…APP15 und COM.
    Gibt (bytes, breite, hoehe) zurück. Wirft ValueError, wenn es kein lesbares JPEG ist."""
    if not isinstance(b, (bytes, bytearray)) or b[:2] != b"\xff\xd8":
        raise ValueError("kein JPEG-Bild")
    out, i, n, breite, hoehe = bytearray(b"\xff\xd8"), 2, len(b), None, None
    while i < n:
        if b[i] != 0xFF:
            raise ValueError("JPEG beschädigt")
        while i < n and b[i] == 0xFF:      # Füllbytes
            i += 1
        if i >= n:
            break
        m = b[i]
        i += 1
        if m == 0xD9:                       # Ende ohne Bilddaten
            raise ValueError("JPEG ohne Bilddaten")
        if 0xD0 <= m <= 0xD7 or m == 0x01:
            out += bytes((0xFF, m))
            continue
        if i + 2 > n:
            raise ValueError("JPEG beschädigt")
        laenge = int.from_bytes(b[i:i + 2], "big")
        if laenge < 2 or i + laenge > n:
            raise ValueError("JPEG beschädigt")
        seg = b[i:i + laenge]
        if m == 0xDA:                       # Start of Scan: Rest unverändert übernehmen
            if not breite or not hoehe:
                raise ValueError("JPEG ohne Bildgröße")
            out += b"\xff\xda" + b[i:]
            return bytes(out), breite, hoehe
        if m in _SOF and laenge >= 7:
            hoehe, breite = int.from_bytes(seg[3:5], "big"), int.from_bytes(seg[5:7], "big")
        if not (0xE1 <= m <= 0xEF or m == 0xFE):
            out += bytes((0xFF, m)) + seg
        i += laenge
    raise ValueError("JPEG ohne Bilddaten")


def _b64(s, maxb, was):
    if not s:
        return None
    s = str(s)
    if s.startswith("data:"):
        s = s.split(",", 1)[-1]
    try:
        b = base64.b64decode(s, validate=True)
    except (binascii.Error, ValueError):
        raise ValueError(f"{was}: ungültige Daten")
    if len(b) > maxb:
        raise ValueError(f"{was} zu groß ({len(b) // 1000} kB, höchstens {maxb // 1000} kB)")
    return b


def _artikel(x):
    x = str(x or "").strip().upper()
    x = re.sub(r"^ART\.?\s*", "", x)
    if x and not ARTIKEL_RE.fullmatch(x):
        raise ValueError(f"Artikelnummer ungültig: {x[:40]}")
    return x


def _tags(t):
    t = [str(x).strip() for x in (t or []) if str(x).strip()]
    falsch = [x for x in t if x not in TAGS]
    if falsch:
        raise ValueError("Unbekannter Tag: " + ", ".join(falsch))
    return [x for x in TAGS if x in t]          # feste Reihenfolge, keine Doppelten


def _notiz(t):
    t = str(t or "").strip()
    if len(t) > MAX_NOTIZ:
        raise ValueError(f"Hinweis zu lang (höchstens {MAX_NOTIZ} Zeichen)")
    return t


def _schreiben_datei(pfad, daten):
    os.makedirs(os.path.dirname(pfad), exist_ok=True)
    tmp = pfad + ".tmp"
    with open(tmp, "wb") as f:
        f.write(daten)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, pfad)


# ------------------------------------------------------------------ Ablegen, ändern, lesen
def ablegen(db, j, wo=None):
    """Foto oder Hinweis ablegen. j: {artikel, ag, abk, m, vorrichtung, tags, notiz, bild (base64 JPEG), vorschau (base64 JPEG)}.
    Ohne Bild muss ein Hinweis da sein. Gibt das neue Dokument zurück (mit id)."""
    wo = wo or ordner()
    artikel = _artikel(j.get("artikel"))
    ag = str(j.get("ag") or "").strip()[:10]
    vr = _artikel(j.get("vorrichtung"))
    if not artikel and not vr:
        raise ValueError("Artikel oder Vorrichtung fehlt")
    if ag and not artikel:
        raise ValueError("Arbeitsgang ohne Artikel")
    if vr and not db.hole("vorrichtungen", vr)[0]:
        raise LookupError(f"Vorrichtung {vr} ist nicht angelegt")
    m = str(j.get("m") or "").strip()
    if m and not re.fullmatch(r"\d{3,6}", m):
        raise ValueError("Maschine ungültig")
    abk = str(j.get("abk") or "").strip()[:20]
    tags, notiz = _tags(j.get("tags")), _notiz(j.get("notiz"))
    bild = _b64(j.get("bild"), MAX_BILD, "Bild")
    vorschau = _b64(j.get("vorschau"), MAX_VORSCHAU, "Vorschaubild")
    if not bild and not notiz:
        raise ValueError("Foto oder Hinweis fehlt")
    if vorschau and not bild:
        raise ValueError("Vorschaubild ohne Foto")
    breite = hoehe = None
    if bild:
        bild, breite, hoehe = jpeg_bereinigen(bild)
        vorschau = jpeg_bereinigen(vorschau)[0] if vorschau else None

    with db.lock:
        try:
            fid = f"F-{db.naechster_zaehler('foto'):06d}"
            db.con.commit()
        except Exception:
            db.con.rollback()
            raise
    ts = jetzt()
    d = {"id": fid, "artikel": artikel, "ag": ag, "abk": abk, "m": m, "vorrichtung": vr, "tags": tags, "notiz": notiz,
         "ts": ts, "status": "aktiv", "haupt": False}
    if bild:
        rel = f"{ts[:4]}/{fid}.jpg"
        _schreiben_datei(os.path.join(wo, rel), bild)
        d.update(datei=rel, bytes=len(bild), breite=breite, hoehe=hoehe)
        if vorschau:
            relk = f"{ts[:4]}/{fid}_k.jpg"
            _schreiben_datei(os.path.join(wo, relk), vorschau)
            d["vorschau"] = relk
    ops = [{"op": "set", "c": SAMMLUNG, "id": fid, "d": d}]
    if vr and artikel:                       # Verwendung der Vorrichtung mitführen (für welchen Artikel/AG)
        v, ver = db.hole("vorrichtungen", vr)
        verw = list(v.get("verwendung") or [])
        if not any(x.get("artikel") == artikel and str(x.get("ag") or "") == ag for x in verw):
            verw.append({"artikel": artikel, "ag": ag})
            ops.append({"op": "update", "c": "vorrichtungen", "id": vr, "ifVersion": ver, "d": {"verwendung": verw}})
    db.schreiben(ops, wer="server", intern=True)
    return d


def darf_pflegen(me):
    return bool(me) and (bool(me.get("admin")) or bool(set(me.get("rollen") or []) & PFLEGE_ROLLEN))


def aendern(db, fid, j, me):
    """Tags, Hinweis, Hauptfoto oder Status ändern. Nur PFLEGE_ROLLEN. Ein Hauptfoto je Artikel + AG
    (bei Fotos nur zur Vorrichtung: je Vorrichtung)."""
    if not darf_pflegen(me):
        raise PermissionError("Fotos pflegen dürfen Einrichter und Administratoren")
    fid = str(fid or "").strip().upper()
    d, v = db.hole(SAMMLUNG, fid)
    if not d:
        raise LookupError(f"Foto {fid} gibt es nicht")
    neu = {}
    if "tags" in j:
        neu["tags"] = _tags(j.get("tags"))
    if "notiz" in j:
        neu["notiz"] = _notiz(j.get("notiz"))
        if not neu["notiz"] and not d.get("datei"):
            raise ValueError("Ein Hinweis ohne Foto braucht Text – sonst als veraltet markieren")
    if "status" in j:
        if j["status"] not in ("aktiv", "veraltet"):
            raise ValueError("Status aktiv oder veraltet")
        neu["status"] = j["status"]
        if j["status"] == "veraltet":
            neu["haupt"] = False
            neu["veraltet_seit"] = jetzt()
        else:
            neu["veraltet_seit"] = {"__delete__": True}
    ops = []
    if "haupt" in j:
        h = bool(j["haupt"])
        if h and (neu.get("status") or d.get("status")) == "veraltet":
            raise ValueError("Ein veraltetes Foto kann kein Hauptfoto sein")
        if h and not d.get("datei"):
            raise ValueError("Nur ein Foto kann Hauptfoto sein, kein Hinweis")
        neu["haupt"] = h
        if h:
            gleich = (lambda x: x.get("artikel") == d.get("artikel") and str(x.get("ag") or "") == str(d.get("ag") or "")) \
                if d.get("artikel") else (lambda x: not x.get("artikel") and x.get("vorrichtung") == d.get("vorrichtung"))
            for i in db.finde(SAMMLUNG, lambda x: x.get("haupt") and gleich(x)):
                if i != fid:
                    ops.append({"op": "update", "c": SAMMLUNG, "id": i, "d": {"haupt": False}})
    if not neu:
        return d
    neu["geaendert"] = jetzt()
    ops.insert(0, {"op": "update", "c": SAMMLUNG, "id": fid, "ifVersion": v, "d": neu})
    db.schreiben(ops, wer="server", intern=True)
    return db.hole(SAMMLUNG, fid)[0]


def datei_pfad(db, fid, klein=False, wo=None):
    """Pfad zur Bilddatei eines Fotos (oder None). Nur Pfade, die der Server selbst geschrieben hat."""
    fid = str(fid or "").upper()
    if not ID_RE.fullmatch(fid):
        return None
    d, _ = db.hole(SAMMLUNG, fid)
    if not d:
        return None
    rel = (d.get("vorschau") if klein else None) or d.get("datei")
    if not rel:
        return None
    wo = os.path.realpath(wo or ordner())
    p = os.path.realpath(os.path.join(wo, rel))
    return p if p.startswith(wo + os.sep) and os.path.isfile(p) else None


def fuer(db, artikel=None, ag=None, vorrichtung=None, m=None, alle=False):
    """Fotos zu Artikel (+ AG) bzw. Vorrichtung in Anzeigereihenfolge: Hauptfoto, gleiche Maschine, neueste zuerst.
    Veraltete nur mit alle=True (dann am Ende)."""
    artikel, vr = _artikel(artikel), _artikel(vorrichtung)
    ag = str(ag or "").strip()

    def passt(x):
        if not alle and x.get("status") == "veraltet":
            return False
        if artikel and x.get("artikel") != artikel:
            return False
        if artikel and ag and str(x.get("ag") or "") != ag:
            return False
        if vr and x.get("vorrichtung") != vr:
            return False
        return bool(artikel or vr)
    L = [db.hole(SAMMLUNG, i)[0] for i in db.finde(SAMMLUNG, passt)]
    L.sort(key=lambda x: x.get("ts", ""), reverse=True)
    L.sort(key=lambda x: (x.get("status") == "veraltet", not x.get("haupt"), not (m and x.get("m") == str(m))))
    return L
