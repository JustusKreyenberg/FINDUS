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


def pytest_report_header(config):
    return "Datenbank für server.DB: " + ("PostgreSQL (FINDUS_TEST_PG)" if PG else "SQLite")
