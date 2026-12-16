# -*- coding: utf-8 -*-
"""FINDUS – nächtliche Prüfung mit echten Daten im Haus (Test-PC / Server-VM). Echte Daten dürfen nicht zu GitHub,
deshalb läuft dieser Teil der Prüfung hier und nicht in der automatischen Prüfung.

    python nachtlauf.py                      alles (so läuft es nachts über die Aufgabenplanung, 03:40)
    python nachtlauf.py --ohne-selbsttest    ohne Selbsttest gegen findus_test

Schritte:
  1. Probe-Import: die neueste archivierte Lieferung je Quelle (WinTool, Prodat-Aufträge) noch einmal mit
     --probe gegen die Datenbank abgleichen – schreibt nichts. Ein abgebrochener Abgleich oder abgelehnte
     Datensätze sind ein Alarm.
  2. Datenqualität: Regelkatalog über die ganze Datenbank, Vergleich mit der Vornacht. Alarm, wenn die Zahl der
     offenen Befunde deutlich steigt (≥ 20 % und ≥ 10) oder eine Regel mit Schwere „fehler“ neu Befunde hat.
  3. Selbsttest gegen FINDUS_TEST_DB (nur eine Datenbank mit „test“ im Namen; wird dabei geleert).
  4. Datenschutz: Repo-Klon mit der Sperrliste FINDUS_SPERRLISTE (Datei nur auf diesem PC, nie im Repo).

Ergebnis: <Daten>\\nachtlauf\\JJJJ-MM-TT.txt und verlauf.json (60 Nächte). Bei Alarm geht eine Nachricht an
FINDUS_NACHT_URL bzw. FINDUS_PUSH_URL (JSON mit „text“, z. B. Teams-Workflow), sonst nur die Datei.
Rückgabe 0 = alles gut, 1 = Alarm.
"""
import argparse
import datetime as dt
import glob
import json
import os
import subprocess
import sys
import urllib.request

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HIER)
import datenqualitaet as dq  # noqa: E402
import datenschutz  # noqa: E402
import importe  # noqa: E402

ANSTIEG_PROZENT = 20
ANSTIEG_MIN = 10
VERLAUF_NAECHTE = 60


def neueste_lieferungen(basis):
    """{quelle: pfad der neuesten umgewandelten JSON im Archiv} für WinTool und Prodat-Aufträge."""
    aus = {}
    for quelle in ("wintool", "prodat_auftraege"):
        unter = importe.QUELLEN[quelle][0]
        kand = glob.glob(os.path.join(basis, "archiv", "*", unter, f"{quelle}.json"))
        if kand:
            aus[quelle] = max(kand, key=os.path.getmtime)
    return aus


def probe_importe(db, basis, bericht, alarme):
    for quelle, pfad in neueste_lieferungen(basis).items():
        try:
            erg = dq.abgleichen(db, json.load(open(pfad, encoding="utf-8")), quelle, datei=os.path.basename(pfad), probe=True)
        except Exception as e:  # noqa: BLE001
            alarme.append(f"Probe-Import {quelle}: FEHLER {e}")
            continue
        z = erg["zaehler"]
        alter = (dt.datetime.now() - dt.datetime.fromtimestamp(os.path.getmtime(pfad))).days
        bericht.append(f"Probe-Import {quelle} ({alter} Tage alt): {erg['status']} – neu {z['neu']}, geändert {z['geaendert']}, "
                       f"entfallen {z['entfallen']}, abgelehnt {z['abgelehnt']}")
        if erg["status"] == "abgebrochen":
            alarme.append(f"Probe-Import {quelle} abgebrochen: {erg.get('meldung')}")
        elif z["abgelehnt"]:
            alarme.append(f"Probe-Import {quelle}: {z['abgelehnt']} Datensätze abgelehnt")
        if alter > 3:
            bericht.append(f"  Hinweis: letzte Lieferung {quelle} ist {alter} Tage alt – kommt der Export noch?")


def datenqualitaet(db, vorher, bericht, alarme):
    offen = dq.pruefen(db)
    schwere = {r.id: r.schwere for r in dq.REGELN}
    titel = {r.id: r.titel for r in dq.REGELN}
    gesamt, gesamt_vorher = sum(offen.values()), sum((vorher or {}).values())
    bericht.append(f"Datenqualität: {gesamt} offene Befunde (Vornacht {gesamt_vorher if vorher is not None else '–'})")
    for r, n in offen.items():
        d = n - (vorher or {}).get(r, 0)
        bericht.append(f"  {r} {schwere.get(r, '?'):8s} {n:6d}" + (f"  ({d:+d})" if vorher is not None and d else "") + f"  {titel.get(r, '')}")
    if vorher is not None:
        anstieg = gesamt - gesamt_vorher
        if anstieg >= ANSTIEG_MIN and anstieg >= gesamt_vorher * ANSTIEG_PROZENT / 100:
            alarme.append(f"Datenqualität: {anstieg:+d} Befunde seit der Vornacht ({gesamt_vorher} → {gesamt})")
        neu_fehler = [r for r, n in offen.items() if schwere.get(r) == "fehler" and n and not vorher.get(r)]
        if neu_fehler:
            alarme.append("Datenqualität: neue Fehler-Regeln " + ", ".join(f"{r} ({offen[r]})" for r in neu_fehler))
    return offen


def selbsttest(bericht, alarme):
    url = os.environ.get("FINDUS_TEST_DB", "")
    if not url or "test" not in url.rsplit("/", 1)[-1]:
        bericht.append("Selbsttest: übersprungen (FINDUS_TEST_DB fehlt oder heißt nicht …test…)")
        return
    r = subprocess.run([sys.executable, os.path.join(HIER, "selbsttest.py"), "--db", url], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", cwd=HIER, env=dict(os.environ, PYTHONIOENCODING="utf-8"), timeout=900)
    letzte = [z for z in r.stdout.splitlines() if "Prüfungen bestanden" in z or z.strip().startswith("✗")]
    bericht.append("Selbsttest: " + ("; ".join(letzte) or f"Rückgabe {r.returncode}"))
    if r.returncode:
        alarme.append("Selbsttest gegen findus_test fehlgeschlagen: " + "; ".join(letzte[-3:]))


def datenschutz_pruefen(repo, bericht, alarme):
    pfad = os.environ.get("FINDUS_SPERRLISTE", "").strip()
    sperr = datenschutz.sperrliste_lesen(pfad) if pfad and os.path.isfile(pfad) else None
    try:
        f = datenschutz.pruefen(repo, sperr)
    except RuntimeError as e:
        bericht.append(f"Datenschutz: übersprungen ({e})")
        return
    n = {k: len(v) for k, v in f.items() if v}
    bericht.append("Datenschutz: " + (", ".join(f"{k} {v}" for k, v in n.items()) if n else "keine Funde")
                   + ("" if sperr else " (ohne Sperrliste – FINDUS_SPERRLISTE setzen)"))
    for k, v in f.items():
        bericht += [f"  {k}: {x}" for x in v[:20]]
    if n:
        alarme.append("Datenschutz: " + ", ".join(f"{k} {v}" for k, v in n.items()) + " – Details im Nachtlauf-Bericht")


def melden(text, url=None):
    url = url or os.environ.get("FINDUS_NACHT_URL") or os.environ.get("FINDUS_PUSH_URL", "")
    if not url.strip():
        return "kein Webhook (FINDUS_NACHT_URL)"
    try:
        req = urllib.request.Request(url.strip(), data=json.dumps({"titel": "FINDUS Nachtlauf", "text": text}, ensure_ascii=False).encode("utf-8"),
                                     headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=15) as r:
            return f"gemeldet (HTTP {r.status})"
    except Exception as e:  # noqa: BLE001
        return f"Meldung fehlgeschlagen: {e}"


def lauf(db, basis, repo, mit_selbsttest=True, heute=None):
    """Ein Nachtlauf. → (alarme, berichtstext)"""
    heute = heute or dt.date.today().isoformat()
    ordner = os.path.join(basis, "nachtlauf")
    os.makedirs(ordner, exist_ok=True)
    vp = os.path.join(ordner, "verlauf.json")
    verlauf = json.load(open(vp, encoding="utf-8")) if os.path.exists(vp) else []
    vorher = next((v["befunde"] for v in reversed(verlauf) if v["datum"] < heute), None)
    bericht, alarme = [f"FINDUS Nachtlauf {heute}"], []
    for name, f in (("Probe-Import", lambda: probe_importe(db, basis, bericht, alarme)),
                    ("Selbsttest", lambda: selbsttest(bericht, alarme) if mit_selbsttest else bericht.append("Selbsttest: aus")),
                    ("Datenschutz", lambda: datenschutz_pruefen(repo, bericht, alarme))):
        try:
            f()
        except Exception as e:  # noqa: BLE001 – ein Schritt darf die anderen nicht verhindern
            alarme.append(f"{name}: unerwarteter Fehler {type(e).__name__}: {e}")
    try:
        offen = datenqualitaet(db, vorher, bericht, alarme)
    except Exception as e:  # noqa: BLE001
        offen = {}
        alarme.append(f"Datenqualität: unerwarteter Fehler {type(e).__name__}: {e}")
    bericht.insert(1, ("ALARM: " + " | ".join(alarme)) if alarme else "Alles in Ordnung.")
    verlauf = [v for v in verlauf if v["datum"] != heute] + [{"datum": heute, "befunde": offen, "alarme": alarme}]
    json.dump(verlauf[-VERLAUF_NAECHTE:], open(vp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    text = "\n".join(bericht) + "\n"
    open(os.path.join(ordner, f"{heute}.txt"), "w", encoding="utf-8").write(text)
    return alarme, text


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--db", default=os.environ.get("FINDUS_DB"))
    ap.add_argument("--ohne-selbsttest", action="store_true")
    a = ap.parse_args(argv)
    if not a.db:
        sys.exit("FINDUS_DB fehlt (.env)")
    import server
    db = server.DB(a.db)
    db.init()
    alarme, text = lauf(db, importe.daten_ordner(), datenschutz.REPO, mit_selbsttest=not a.ohne_selbsttest)
    print(text)
    if alarme:
        print(melden(f"FINDUS Nachtlauf: {len(alarme)} Alarm(e) – " + " | ".join(alarme)))
    return 1 if alarme else 0


if __name__ == "__main__":
    sys.exit(main())
