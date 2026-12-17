"""Gemeinsame Einstellungen für alle Tests.

PostgreSQL statt SQLite: Ist FINDUS_TEST_PG gesetzt (z. B. postgresql://findus:PASSWORT@localhost:5432/findus),
laufen alle Tests, die server.DB("sqlite:…") anlegen, gegen diese PostgreSQL. Vor jedem Test wird das Schema
findus geleert, danach werden alle Verbindungen geschlossen. So prüft die automatische Prüfung den Server-Code
gegen beide Datenbanken (SQLite = Prototyp, PostgreSQL = Betrieb).

    FINDUS_TEST_PG=postgresql://findus:PASSWORT@localhost:5432/findus python -m pytest -q tests/

Nur eine Wegwerf-Datenbank angeben: Das Schema findus wird bei jedem Test gelöscht.
"""
import os
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "findus", "server"))

PG = os.environ.get("FINDUS_TEST_PG", "").strip()
_offen = []

if PG:
    import server  # noqa: E402

    _orig_init = server.DB.__init__

    def _init(self, url):
        if str(url).startswith("sqlite:"):
            url = PG
        _orig_init(self, url)
        _offen.append(self)

    server.DB.__init__ = _init


def _beendet(*a, **k):
    raise RuntimeError("Test beendet – Datenbank geschlossen")


def _schema_leeren():
    import psycopg
    with psycopg.connect(PG, autocommit=True) as con:
        con.execute("DROP SCHEMA IF EXISTS findus CASCADE")


@pytest.fixture(autouse=True)
def _postgres_je_test():
    if not PG:
        yield
        return
    _schema_leeren()
    yield
    while _offen:
        d = _offen.pop()
        try:
            d.con.close()
        except Exception:
            pass
        d.q = _beendet           # Hintergrund-Threads eines Tests (z. B. Zoller-Ordner) verbinden sich sonst neu


# ---------------------------------------------------------------- Dokumentfelder während aller Tests sammeln
# Jedes Feld, das irgendein Test in ein Dokument schreibt (auch Folge-Dokumente wie Einsätze), muss im Verzeichnis
# ontologie/quelle.py DOKUMENTFELDER stehen (Regel_Feldbenennung). Geprüft am Ende des Laufs; ein unbekanntes Feld
# lässt den Lauf scheitern. Neue Felder gleich nach der Konvention benennen und eintragen.
GESEHEN = {}


def _sammeln(c, d, pfad=""):
    if not isinstance(d, dict):
        return
    for k, v in d.items():
        if c == "ncprogramme" and pfad == "maschinen.":       # Schlüssel sind Maschinennummern
            continue
        GESEHEN.setdefault(c, set()).add(pfad + k)
        if pfad.count(".") < 1:
            if isinstance(v, dict) and k not in ("maschinen", "felder"):
                _sammeln(c, v, pfad + k + ".")
            elif isinstance(v, list) and v and isinstance(v[0], dict):
                _sammeln(c, v[0], pfad + k + "[].")


def _dokumente_beobachten():
    import json
    import server
    if getattr(server.DB, "_feldnamen_beobachtet", False):
        return
    orig = server.DB.q

    def q(self, sql, args=(), *a, **k):
        if args and ("UPDATE {T}dokument SET daten" in sql or "INSERT INTO {T}dokument" in sql):
            c, js = (args[5], args[0]) if sql.startswith("UPDATE") else (args[0], args[2])
            try:
                _sammeln(c, json.loads(js))
            except (TypeError, ValueError):
                pass
        return orig(self, sql, args, *a, **k)
    server.DB.q = q
    server.DB._feldnamen_beobachtet = True


_dokumente_beobachten()


def pytest_sessionfinish(session, exitstatus):
    if not GESEHEN or session.config.option.collectonly:
        return
    sys.path.insert(0, os.path.join(REPO, "db"))
    import feldnamen
    fehler = feldnamen.dokumente_pruefen(GESEHEN)
    if fehler:
        print("\n\nDokumentfelder ohne Eintrag in ontologie/quelle.py DOKUMENTFELDER (Regel_Feldbenennung):\n  "
              + "\n  ".join(fehler))
        session.exitstatus = 1


def pytest_report_header(config):
    return "Datenbank für server.DB: " + ("PostgreSQL (FINDUS_TEST_PG)" if PG else "SQLite")
