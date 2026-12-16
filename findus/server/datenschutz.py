# -*- coding: utf-8 -*-
"""Feste Regeln aus START.md 1.3 im Repo prüfen (nur Standardbibliothek).

    python datenschutz.py [--repo PFAD] [--sperrliste DATEI]

Geprüft werden alle eingecheckten Textdateien:
  ip            keine IP-Adressen (erlaubt: 127.0.0.1, 0.0.0.0, Android-Emulator 10.0.2.2, Doku-Bereiche RFC 5737)
  mac           keine MAC-Adressen (Chip-UIDs mit 8 Bytes sind keine)
  personenfeld  keine Personenfelder aus Prodat/WinTool in Abfragen und Code (Ausnahmen mit Begründung in AUSNAHMEN)
  zugang        keine .env, keine Schlüsseldateien, keine privaten Schlüssel
  sperrliste    Begriffe aus einer Datei AUSSERHALB des Repos (FINDUS_SPERRLISTE): Personennamen, Kundennamen,
                Artikelbezeichnungen – eine Zeile je Begriff, # = Kommentar. Die Meldung nennt nur Datei und Zeile.

Benutzt von tests/test_datenschutz.py (bei jedem Push) und vom Nachtlauf auf dem Test-PC (mit Sperrliste).
Personennamen und MA-Nummern lassen sich ohne Sperrliste nicht sicher erkennen; dafür ist die Sperrliste da.
"""
import argparse
import ipaddress
import os
import re
import subprocess
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HIER))
BINAER = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".ttf", ".otf", ".woff", ".woff2", ".pdf", ".xlsx", ".xls",
          ".docx", ".apk", ".jar", ".zip", ".gz", ".p12", ".jks", ".keystore", ".bin", ".exe", ".dll")

IP_RE = re.compile(r"(?<![\d.])(\d{1,3})\.(\d{1,3})\.(\d{1,3})\.(\d{1,3})(?![\d.])")
IP_ERLAUBT = {"127.0.0.1", "0.0.0.0", "10.0.2.2", "255.255.255.255"}
IP_DOKU = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]
MAC_RE = re.compile(r"(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}([:-]))(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])")

PERSONENFELDER = ["Who", "MSign", "GSign", "USign", "a2w_ncby", "WindowsUser", "WinToolUser", "Signed",
                  "UserIDInserted", "UserIDModified", "l_azutx"]
CODE_ORDNER = ("findus/", "werkzeuge/", "export/", "plantafel/", "portal/", "merkmale/", "db/")
CODE_ENDUNGEN = (".py", ".sql", ".js", ".kts", ".java", ".kt")
# Datei → Felder, die dort mit Begründung vorkommen dürfen
AUSNAHMEN = {
    "findus/server/server.py": {"l_azutx"},                    # schreibt die Belegkennung FINDUS-00001 hinein, liest nie
    "findus/server/prodat_lager_struktur_3.sql": {"l_azutx"},  # nur „Text vorhanden ja/nein“, kein Inhalt
    "findus/server/prodat_lager_struktur_4.sql": {"l_azutx"},  # Analyse im Haus (Befund 11.12.); Ergebnis nicht an Claude
    "findus/server/datenschutz.py": set(PERSONENFELDER),      # diese Liste selbst
    # Entscheidung Anwender 16.12.2026 (START.md 1.3): „Programmiert von“ – der Einrichter muss wissen, wen er fragt
    "findus/server/prodat_auftraege.sql": {"a2w_ncby"},
    "findus/server/auftraege_import.py": {"a2w_ncby"},
}
ZUGANG_DATEI = re.compile(r"(^|/)\.env$|\.(p12|jks|keystore|pfx|pem|key)$|(^|/)id_(rsa|ed25519)$")
PRIVATER_SCHLUESSEL = re.compile("-----BEGIN [A-Z ]*" + "PRIVATE KEY-----")


def eingecheckt(repo=REPO):
    r = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"kein Git-Repo: {repo}")
    return [n for n in r.stdout.split("\n") if n]


def textdateien(repo=REPO):
    for n in eingecheckt(repo):
        p = os.path.join(repo, n)
        if n.lower().endswith(BINAER) or not os.path.isfile(p):
            continue
        try:
            yield n, open(p, encoding="utf-8").read().splitlines()
        except UnicodeDecodeError:
            continue


def _ip_ok(m):
    teile = m.groups()
    if any(len(t) > 1 and t.startswith("0") for t in teile) or any(int(t) > 255 for t in teile):
        return True                                       # Versionsnummern wie 03.01.001.01
    ip = ".".join(teile)
    return ip in IP_ERLAUBT or any(ipaddress.ip_address(ip) in n for n in IP_DOKU)


def _code(n, z):
    """Zeile ohne Kommentar und ohne Hinweistexte („ohne Who …“)."""
    if n.endswith(".sql"):
        z = z.split("--", 1)[0]
    elif n.endswith(".py"):
        z = z.split("#", 1)[0]
    else:
        z = z.split("//", 1)[0]
    return re.sub(r"\"[^\"]*(nicht|NICHT|ohne|Personen)[^\"]*\"", "", z)


def sperrliste_lesen(pfad):
    return [b.strip() for b in open(pfad, encoding="utf-8-sig") if b.strip() and not b.lstrip().startswith("#") and len(b.strip()) >= 3]


def pruefen(repo=REPO, sperrliste=None):
    """→ {kategorie: [„datei:zeile: …“]} – leer heißt: alles in Ordnung."""
    funde = {"ip": [], "mac": [], "personenfeld": [], "zugang": [], "sperrliste": []}
    feld_re = re.compile(r"\b(" + "|".join(PERSONENFELDER) + r")\b")
    muster = [re.compile(r"(?<!\w)" + re.escape(b) + r"(?!\w)", re.I) for b in (sperrliste or [])]
    funde["zugang"] += [f"{n}: Zugangsdaten- oder Schlüsseldatei" for n in eingecheckt(repo) if ZUGANG_DATEI.search(n)]
    for n, zeilen in textdateien(repo):
        code = n.startswith(CODE_ORDNER) and n.endswith(CODE_ENDUNGEN)
        for i, z in enumerate(zeilen, 1):
            funde["ip"] += [f"{n}:{i}: {m.group(0)}" for m in IP_RE.finditer(z) if not _ip_ok(m)]
            if MAC_RE.search(z):
                funde["mac"].append(f"{n}:{i}")
            if PRIVATER_SCHLUESSEL.search(z):
                funde["zugang"].append(f"{n}:{i}: privater Schlüssel")
            if code:
                funde["personenfeld"] += [f"{n}:{i}: {m.group(1)}" for m in feld_re.finditer(_code(n, z))
                                          if m.group(1) not in AUSNAHMEN.get(n, set())]
            if muster and any(m.search(z) for m in muster):
                funde["sperrliste"].append(f"{n}:{i}")
    return funde


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--repo", default=REPO)
    ap.add_argument("--sperrliste", default=os.environ.get("FINDUS_SPERRLISTE"))
    a = ap.parse_args(argv)
    f = pruefen(a.repo, sperrliste_lesen(a.sperrliste) if a.sperrliste else None)
    for k, liste in f.items():
        for x in liste:
            print(f"{k:12s} {x}")
    n = sum(len(v) for v in f.values())
    print(f"{n} Funde" if n else "keine Funde" + ("" if a.sperrliste else " (ohne Sperrliste)"))
    return 1 if n else 0


if __name__ == "__main__":
    sys.exit(main())
