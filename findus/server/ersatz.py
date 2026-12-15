# -*- coding: utf-8 -*-
"""
Ersatzanforderung (Eilanforderung bei Bruch oder vorzeitigem Verschleiß) – Konzept docs/WERKZEUGRAUM-BEREITSTELLUNG.md.

Ablauf:
  1. Einrichter oder Bediener fordert an: Chip des betroffenen Werkzeugs scannen (oder Maschine + KPW wählen),
     Grund antippen (Pflicht), „Maschine steht“ ja/nein, optional Standmenge und Notiz.
  2. FINDUS schlägt die schnellste Lösung vor: ein gemessenes Exemplar desselben KPW, das frei im Lager liegt,
     sonst „neu bauen“.
  3. Der Werkzeugraum arbeitet die Liste nach Priorität ab (Maschine steht → zuerst, dann nach Bedarfszeit),
     übernimmt, stellt ein Exemplar bereit (ziel = Maschine/Auftrag) oder baut neu.
     In der Spätschicht kann der Einrichter ein vorgeschlagenes Exemplar selbst holen.
  4. Sobald ein Exemplar dieses KPW an der Maschine eingebaut wird (server.einbau), ist die Anforderung erledigt.

Status: offen → in_arbeit → bereit → erledigt  (oder storniert). Jeder Wechsel mit Zeitstempel (Reaktionszeit,
Controlling). Personen werden nicht gespeichert (DSGVO/BDSG); im Buchungsjournal steht wie überall das Kürzel.

Push: Jede neue Anforderung geht sofort an alle offenen FINDUS-Oberflächen (Banner beim Werkzeugraum).
Zusätzlich kann der Server sie an einen Webhook schicken (FINDUS_PUSH_URL, z. B. Teams-Workflow oder
Power Automate); ohne Einstellung bleibt es bei der Anzeige in FINDUS.

Nur Standardbibliothek.
"""
import json
import os
import re
import threading
import urllib.request
from datetime import datetime, timezone

SAMMLUNG = "anforderungen"
# Gründe (Liste bestätigt 13.12.2026, docs/WERKZEUGRAUM-BEREITSTELLUNG.md). Reihenfolge = Reihenfolge der Knöpfe.
GRUENDE = ["Bruch", "Schneidenausbruch", "normaler Verschleiß", "Kollision", "Maßabweichung", "Aufbauschneide", "Sonstiges"]
# Diese Gründe verlangen beim beschädigten Exemplar ein neues Einmessen (Regel_NeuEinmessen)
MESSPFLICHT = {"Bruch", "Schneidenausbruch", "Kollision"}
AKTIV = ("offen", "in_arbeit", "bereit")
STATUS_TEXT = {"offen": "offen", "in_arbeit": "in Arbeit", "bereit": "bereitgestellt", "erledigt": "erledigt",
               "storniert": "storniert"}
# Wer Anforderungen bearbeiten darf (übernehmen, bereitstellen). Einrichter: Spätschicht ohne Werkzeugraum.
BEARBEITER = {"werkzeugraum", "einrichter", "meister", "admin"}
MAX_NOTIZ = 500


def jetzt():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def ist_maschine(ort):
    return bool(re.fullmatch(r"\d{3,6}", str(ort or "")))


def _gemessen(e):
    return bool((e or {}).get("mw"))


def prio_schluessel(a):
    """Sortierung der Arbeitsliste: aktive vor erledigten, „Maschine steht“ zuerst, dann früheste Bedarfszeit,
    dann Eingang. Dieselbe Regel steht in index.html (ersPrio)."""
    rang = {"offen": 0, "in_arbeit": 0, "bereit": 1}.get(a.get("status"), 2)
    return (rang, 0 if a.get("steht") else 1, str(a.get("bedarf_ab") or a.get("ts") or ""), str(a.get("ts") or ""))


def liste(db, nur_aktiv=True):
    docs = [db.hole(SAMMLUNG, i)[0] for i in db.finde(SAMMLUNG, lambda d: not nur_aktiv or d.get("status") in AKTIV)]
    return sorted((d for d in docs if d), key=prio_schluessel)


def vorschlaege(db, kw, ohne=None, anf_id=None):
    """Gemessene Exemplare desselben KPW, die frei sind (nicht in einer Maschine, nicht für etwas anderes
    bereitgestellt). Ungemessene stehen dahinter (müssen erst zum Zoller)."""
    kw = str(kw)
    frei = []
    for i in db.finde("exemplare", lambda d: str(d.get("kw")) == kw and d.get("aktiv") is not False):
        e = db.hole("exemplare", i)[0]
        if not e or e.get("uid") == ohne or ist_maschine(e.get("ort")):
            continue
        z = e.get("ziel") or {}
        if z and z.get("anf") != anf_id:
            continue
        frei.append({"uid": e.get("uid"), "ort": e.get("ort"), "gemessen": _gemessen(e)})
    return sorted(frei, key=lambda x: (not x["gemessen"], str(x["ort"] or "")))


def anfordern(db, j, chip=None, wer=""):
    """Neue Ersatzanforderung. chip: aufgelöste Chip-UID des betroffenen Werkzeugs (oder None),
    sonst j['kw'] und j['m']. Gibt die Anforderung zurück; gibt es für Maschine + KPW schon eine offene,
    wird diese zurückgegeben (schon=True) und nur verschärft (Maschine steht)."""
    grund = str(j.get("grund") or "").strip()
    if grund not in GRUENDE:
        raise ValueError("Grund wählen: " + ", ".join(GRUENDE))
    notiz = str(j.get("notiz") or "").strip()[:MAX_NOTIZ]
    if grund == "Sonstiges" and not notiz:
        raise ValueError("Bei „Sonstiges“ bitte kurz beschreiben, was passiert ist")
    steht = bool(j.get("steht"))
    menge = j.get("standmenge")
    if menge in ("", None):
        menge = None
    else:
        try:
            menge = int(float(str(menge).replace(",", ".")))
        except ValueError:
            raise ValueError("Standmenge als Zahl angeben (Stück seit dem letzten Wechsel)")
        if menge < 0:
            raise ValueError("Standmenge darf nicht negativ sein")
    e = None
    if chip:
        e = db.hole("exemplare", chip)[0]
        if not e or e.get("aktiv") is False:
            raise LookupError(f"Chip {chip} hat kein aufgebautes Werkzeug")
        kw = str(e.get("kw") or "")
        m = str(j.get("m") or (e.get("ort") if ist_maschine(e.get("ort")) else "") or "")
    else:
        kw, m = str(j.get("kw") or "").strip(), str(j.get("m") or "").strip()
    if not kw:
        raise ValueError("KPW angeben oder Chip scannen")
    if not ist_maschine(m):
        raise ValueError("Maschine angeben (für welche Maschine wird Ersatz gebraucht?)")
    t = (e or {}).get("t") if e and str(e.get("ort")) == m else j.get("t")
    mag = str((e or {}).get("magazin") or j.get("magazin") or "1")
    # Auftrag: laufender Einsatz des Werkzeugs, sonst der nächste Auftrag an der Maschine, der das KPW braucht
    abk = ag = None
    if e and e.get("einsatz"):
        ein = db.hole("einsaetze", e["einsatz"])[0] or {}
        abk, ag = ein.get("abk"), ein.get("ag")
    if abk in (None, ""):
        abk, ag, _ = db._auftrag_fuer(m, kw)
    start = None
    if abk not in (None, ""):
        for oid in db.finde("auftraege", lambda d: str(d.get("abk")) == str(abk) and str(d.get("ag")) == str(ag)):
            start = (db.hole("auftraege", oid)[0] or {}).get("start")
    ts = jetzt()
    # Doppelte Anforderung (zweites Handy, zweiter Tipp): vorhandene zurückgeben, ggf. auf „steht“ hochstufen
    for i in db.finde(SAMMLUNG, lambda d: d.get("status") in AKTIV and str(d.get("m")) == m and str(d.get("kw")) == kw):
        alt, v = db.hole(SAMMLUNG, i)
        if steht and not alt.get("steht"):
            alt["steht"], alt["bedarf_ab"] = True, ts
            alt.setdefault("verlauf", []).append({"ts": ts, "text": "Maschine steht"})
            db.schreiben([{"op": "update", "c": SAMMLUNG, "id": i, "ifVersion": v,
                           "d": {"steht": True, "bedarf_ab": ts, "verlauf": alt["verlauf"]}}], wer=wer, intern=True)
            melden(db, alt, "dringender")
        return dict(alt, schon=True, vorschlaege=vorschlaege(db, kw, ohne=(e or {}).get("uid"), anf_id=i))
    kp = db.hole("kpw", kw)[0] or {}
    nr = f"EA-{db.naechster_zaehler('anforderung'):05d}"
    # Bedarf ab: Maschine steht → sofort; sonst Auftragsbeginn, wenn der noch in der Zukunft liegt
    bedarf = ts if steht or not start or str(start) < ts[:16] else str(start)
    d = {"id": nr, "ts": ts, "status": "offen", "kw": kw, "bez": kp.get("bez") or (e or {}).get("bez") or "",
         "m": m, "t": t, "magazin": mag, "uid_alt": (e or {}).get("uid"),
         "abk": str(abk) if abk not in (None, "") else None, "ag": str(ag) if ag not in (None, "") else None,
         "grund": grund, "notiz": notiz, "standmenge": menge, "steht": steht, "bedarf_ab": bedarf,
         "messpflicht": grund in MESSPFLICHT,
         "zeiten": {"angefordert": ts}, "verlauf": [{"ts": ts, "text": f"angefordert: {grund}" + (" – Maschine steht" if steht else "")}],
         "loesung": None, "push": None}
    text = (f"Ersatz angefordert {nr}: KPW {kw} für #{m}" + (f" T{t}" if t else "") + f" – {grund}"
            + (" – Maschine steht" if steht else "") + (f" (ABK {abk} AG {ag})" if abk else ""))
    db.schreiben([{"op": "set", "c": SAMMLUNG, "id": nr, "d": d},
                  {"op": "add", "c": "buchungen", "d": {"ts": ts, "typ": "Ersatzanforderung", "text": text}}],
                 wer=wer, intern=True)
    melden(db, d, "neu")
    return dict(d, schon=False, vorschlaege=vorschlaege(db, kw, ohne=d["uid_alt"], anf_id=nr))


def bearbeiten(db, j, chip=None, rollen=(), admin=False, wer=""):
    """Status ändern: aktion = uebernehmen | bereitstellen (mit chip) | bauen | storno | zurueck.
    bereitstellen setzt am Exemplar ziel = Maschine/Auftrag; eingebaut wird wie immer per Scan an der Maschine."""
    i = str(j.get("id") or "")
    a, v = db.hole(SAMMLUNG, i)
    if not a:
        raise LookupError(f"Anforderung {i} gibt es nicht")
    akt = str(j.get("aktion") or "")
    if akt != "storno" and not (admin or set(rollen) & BEARBEITER):
        raise PermissionError("Anforderungen bearbeiten Werkzeugraum, Einrichter oder Meister")
    if a.get("status") not in AKTIV:
        raise ValueError(f"{i} ist schon {STATUS_TEXT.get(a.get('status'), a.get('status'))}")
    ts = jetzt()
    neu = {"zeiten": dict(a.get("zeiten") or {}), "verlauf": list(a.get("verlauf") or [])}
    ops = []
    if akt == "uebernehmen":
        neu["status"] = "in_arbeit"
        neu["zeiten"].setdefault("uebernommen", ts)
        neu["verlauf"].append({"ts": ts, "text": "übernommen"})
    elif akt == "bauen":
        neu["status"] = "in_arbeit"
        neu["zeiten"].setdefault("uebernommen", ts)
        neu["loesung"] = {"art": "bauen"}
        neu["verlauf"].append({"ts": ts, "text": "wird neu gebaut"})
    elif akt == "bereitstellen":
        if not chip:
            raise ValueError("Chip des Ersatzwerkzeugs scannen")
        e, ev = db.hole("exemplare", chip)
        if not e or e.get("aktiv") is False:
            raise LookupError(f"Chip {chip} hat kein aufgebautes Werkzeug")
        if str(e.get("kw")) != str(a.get("kw")):
            raise ValueError(f"Das ist KPW {e.get('kw')}, angefordert ist KPW {a.get('kw')}")
        if chip == a.get("uid_alt"):
            raise ValueError("Das ist das Werkzeug, für das Ersatz angefordert wurde")
        if ist_maschine(e.get("ort")):
            raise ValueError(f"KPW {e.get('kw')} (Chip …{chip[-5:]}) steckt in #{e.get('ort')} – erst dort ausbauen")
        if not _gemessen(e) and not j.get("trotzdem"):
            return {"ok": False, "frage": "Dieses Exemplar ist noch nicht gemessen – erst am Zoller einmessen. Trotzdem bereitstellen?"}
        ziel = {"m": a["m"], "abk": a.get("abk"), "ag": a.get("ag"), "magazin": a.get("magazin") or "1", "anf": i}
        ops.append({"op": "update", "c": "exemplare", "id": chip, "ifVersion": ev, "d": {"ziel": ziel}})
        neu["status"] = "bereit"
        neu["zeiten"].setdefault("uebernommen", ts)
        neu["zeiten"]["bereit"] = ts
        neu["loesung"] = {"art": "exemplar", "uid": chip, "ort": e.get("ort"), "gemessen": _gemessen(e)}
        neu["verlauf"].append({"ts": ts, "text": f"bereitgestellt: Chip …{chip[-5:]} ({e.get('ort') or '–'})"})
    elif akt == "zurueck":                       # bereitgestelltes Exemplar doch nicht – wieder offen
        lo = a.get("loesung") or {}
        if lo.get("uid"):
            ex, exv = db.hole("exemplare", lo["uid"])
            if ex and (ex.get("ziel") or {}).get("anf") == i:
                ops.append({"op": "update", "c": "exemplare", "id": lo["uid"], "ifVersion": exv, "d": {"ziel": None}})
        neu.update(status="offen", loesung=None)
        neu["zeiten"].pop("bereit", None)
        neu["verlauf"].append({"ts": ts, "text": "zurückgesetzt auf offen"})
    elif akt == "storno":
        grund = str(j.get("grund") or "").strip()
        if not grund:
            raise ValueError("Warum wird storniert? (z. B. Werkzeug doch in Ordnung, Auftrag umgeplant)")
        lo = a.get("loesung") or {}
        if lo.get("uid"):
            ex, exv = db.hole("exemplare", lo["uid"])
            if ex and (ex.get("ziel") or {}).get("anf") == i:
                ops.append({"op": "update", "c": "exemplare", "id": lo["uid"], "ifVersion": exv, "d": {"ziel": None}})
        neu["status"] = "storniert"
        neu["zeiten"]["storniert"] = ts
        neu["verlauf"].append({"ts": ts, "text": "storniert: " + grund[:200]})
    else:
        raise ValueError("unbekannte Aktion")
    text = f"{i} (KPW {a['kw']} für #{a['m']}): {neu['verlauf'][-1]['text']}"
    db.schreiben([{"op": "update", "c": SAMMLUNG, "id": i, "ifVersion": v, "d": neu}] + ops
                 + [{"op": "add", "c": "buchungen", "d": {"ts": ts, "typ": "Ersatzanforderung", "text": text}}],
                 wer=wer, intern=True)
    return {"ok": True, "text": text, "status": neu.get("status", a.get("status"))}


def nach_einbau(db, m, kw, uid, wer=""):
    """Von server.einbau nach jedem Einbau: Die älteste aktive Anforderung für Maschine + KPW ist erledigt.
    Gibt die Nummer zurück (oder None)."""
    offen = [d for d in liste(db) if str(d.get("m")) == str(m) and str(d.get("kw")) == str(kw) and d.get("uid_alt") != uid]
    if not offen:
        return None
    # bevorzugt die Anforderung, für die genau dieses Exemplar bereitgestellt war
    a = next((d for d in offen if (d.get("loesung") or {}).get("uid") == uid), offen[0])
    a, v = db.hole(SAMMLUNG, a["id"])
    ts = jetzt()
    z = dict(a.get("zeiten") or {}, erledigt=ts)
    verlauf = list(a.get("verlauf") or []) + [{"ts": ts, "text": f"erledigt: Chip …{uid[-5:]} an #{m} eingebaut"}]
    lo = a.get("loesung") or {}
    if lo.get("uid") != uid:
        lo = {"art": lo.get("art") or "exemplar", "uid": uid}
    db.schreiben([{"op": "update", "c": SAMMLUNG, "id": a["id"], "ifVersion": v,
                   "d": {"status": "erledigt", "zeiten": z, "verlauf": verlauf, "loesung": lo}}], wer=wer, intern=True)
    return a["id"]


# ------------------------------------------------------------------ Push an andere Systeme
def push_text(d, art="neu"):
    kopf = {"neu": "Ersatz angefordert", "dringender": "Ersatz jetzt dringend"}.get(art, "Ersatzanforderung")
    return (f"{kopf} {d['id']}: KPW {d['kw']} {d.get('bez') or ''} für #{d['m']}"
            + (f" T{d['t']}" if d.get("t") else "") + f" – {d.get('grund')}"
            + (" – MASCHINE STEHT" if d.get("steht") else "") + (f" – ABK {d['abk']} AG {d['ag']}" if d.get("abk") else ""))


def melden(db, d, art="neu", url=None, warten=False):
    """Schickt die Anforderung an den Webhook FINDUS_PUSH_URL (JSON mit „text“ – passt zu Teams-Workflows
    und Power Automate „Wenn eine HTTP-Anforderung empfangen wird“). Ohne URL passiert nichts; die Oberfläche
    zeigt neue Anforderungen ohnehin sofort. Läuft im Hintergrund, damit das Handy nicht wartet."""
    url = url or os.environ.get("FINDUS_PUSH_URL", "").strip()
    if not url:
        return None
    nutz = {"text": push_text(d, art), "titel": "FINDUS Ersatzanforderung", "id": d["id"], "kw": d["kw"], "m": d["m"],
            "grund": d.get("grund"), "steht": bool(d.get("steht")), "abk": d.get("abk"), "ag": d.get("ag")}

    def senden():
        ergebnis = {"ts": jetzt(), "art": art}
        try:
            req = urllib.request.Request(url, data=json.dumps(nutz, ensure_ascii=False).encode("utf-8"),
                                         headers={"Content-Type": "application/json"}, method="POST")
            with urllib.request.urlopen(req, timeout=10) as r:
                ergebnis["status"] = "gesendet" if 200 <= r.status < 300 else f"HTTP {r.status}"
        except Exception as ex:  # noqa: BLE001 – Push darf die Anforderung nie scheitern lassen
            ergebnis["status"] = "fehler"
            ergebnis["fehler"] = str(ex)[:200]
        try:
            a, v = db.hole(SAMMLUNG, d["id"])
            if a:
                db.schreiben([{"op": "update", "c": SAMMLUNG, "id": d["id"], "ifVersion": v, "d": {"push": ergebnis}}],
                             wer="push", intern=True)
        except Exception:  # noqa: BLE001
            pass
        return ergebnis

    if warten:
        return senden()
    threading.Thread(target=senden, daemon=True).start()
    return {"status": "unterwegs"}
