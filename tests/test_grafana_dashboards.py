"""Grafana-Dashboards für die FINDUS-Datenbank (findus/grafana/): aktuell, sauber aufgebaut, Abfragen laufen.

- Die JSON-Dateien sind genau das, was findus/grafana/erzeugen.py erzeugt.
- Keine feste Datenquelle, Abfragen nur auf Sichten findus.v_*, keine Personenfelder.
- Mit FINDUS_TEST_PG läuft jede Abfrage gegen eine frisch migrierte PostgreSQL (die Prüfung mit Daten steht in
  db/upgrade_pruefen.py, Schritt 6).
"""
import importlib.util
import os
import re
import shutil
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GRAFANA = os.path.join(REPO, "findus", "grafana")


def laden(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(GRAFANA, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


erzeugen = laden("erzeugen")
pruefen = laden("pruefen")


def test_json_ist_aktuell():
    for name, d in erzeugen.alle().items():
        assert open(os.path.join(GRAFANA, name), encoding="utf-8").read() == erzeugen.text(d), \
            f"{name} ist nicht aktuell: python3 findus/grafana/erzeugen.py ausführen"


def test_aufbau():
    uids = set()
    for name, d in pruefen.dashboards().items():
        assert d["uid"] not in uids
        uids.add(d["uid"])
        assert d["title"].startswith("FINDUS")
        ids = [p["id"] for p in d["panels"]]
        assert len(ids) == len(set(ids)), f"{name}: doppelte Panel-IDs"
        titel = [p["title"] for p in d["panels"] if p["type"] != "row"]
        assert len(titel) == len(set(titel)), f"{name}: doppelte Titel"
        # Datenquelle nur über die Variable, nie fest (jede Installation hat eine andere)
        text = open(os.path.join(GRAFANA, name), encoding="utf-8").read()
        assert text.count('"uid": "${ds}"') >= len(titel)
        assert not re.search(r'"uid": "(?!\$\{ds\}|findus)[a-z0-9]{10,}"', text)
        assert any(v["name"] == "ds" and v["type"] == "datasource" for v in d["templating"]["list"])
        for p in d["panels"]:
            g = p["gridPos"]
            assert 0 <= g["x"] and g["x"] + g["w"] <= 24, f"{name}: {p['title']} ragt aus dem Raster"


def test_nur_sichten_und_keine_personenfelder():
    verboten = re.compile(r"\b(who|msign|gsign|usign|windowsuser|wintooluser|signed|gezaehlt_von|freigegeben_von|nc_von)\b", re.I)
    for name, d in pruefen.dashboards().items():
        for titel, sql in pruefen.abfragen(d):
            tabellen = re.findall(r"\bfindus\.(\w+)", sql)
            assert tabellen, f"{name} · {titel}: keine findus-Sicht in der Abfrage"
            assert all(t.startswith("v_") for t in tabellen), f"{name} · {titel}: Abfrage nicht auf eine Sicht: {tabellen}"
            assert not verboten.search(sql), f"{name} · {titel}: Personenfeld in der Abfrage"


def test_makros_werden_ersetzt():
    sql = pruefen.makros_ersetzen("SELECT 1 WHERE $__timeFilter(x) AND m ~ '^(${maschine:pipe})$'")
    assert "$__" not in sql and "${" not in sql
    with pytest.raises(ValueError):
        pruefen.makros_ersetzen("SELECT ${unbekannt}")


@pytest.mark.skipif(not os.environ.get("FINDUS_TEST_PG"), reason="FINDUS_TEST_PG nicht gesetzt")
@pytest.mark.skipif(not shutil.which("psql"), reason="psql fehlt (db/migrate.py braucht es)")
def test_abfragen_laufen_gegen_migrierte_postgresql():
    dsn = os.environ["FINDUS_TEST_PG"]
    # conftest.py leert vor jedem Test das Schema findus; die Migrationen bauen es auf (wie auf einer neuen Server-VM)
    r = subprocess.run([sys.executable, os.path.join(REPO, "db", "migrate.py"), "findus", "--dsn", dsn],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    fehler, zeilen = pruefen.pruefen(dsn)
    assert not fehler, "\n".join(fehler)
    assert len(zeilen) >= 30
