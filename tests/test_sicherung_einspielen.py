"""Rückfall nach einer Umbau-Migration: Sicherung des Schemas findus zurückspielen (db/sicherung_einspielen.py).

Echt gegen PostgreSQL (FINDUS_TEST_PG, in der automatischen Prüfung gesetzt) mit pg_dump/pg_restore; sonst übersprungen.
"""
import os
import shutil
import subprocess
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "db"))
PG = os.environ.get("FINDUS_TEST_PG", "").strip()

pytestmark = pytest.mark.skipif(not (PG and shutil.which("pg_dump") and shutil.which("pg_restore") and shutil.which("psql")),
                                reason="braucht FINDUS_TEST_PG und pg_dump/pg_restore/psql")


def test_sicherung_nach_umbau_zurueckspielen(tmp_path):
    import psycopg
    import migrate
    import sicherung_einspielen
    with psycopg.connect(PG, autocommit=True) as con:
        con.execute("DROP SCHEMA IF EXISTS findus CASCADE; CREATE SCHEMA findus")
        con.execute("CREATE TABLE findus.befund(regel text, id text, erledigt text)")
        con.execute("INSERT INTO findus.befund VALUES('DQ01', 'k1', NULL)")
        con.execute("CREATE SCHEMA IF NOT EXISTS fremd; CREATE TABLE IF NOT EXISTS fremd.bleibt(a int)")
    dump = tmp_path / "findus.dump"
    r = subprocess.run(["pg_dump", "--format=custom", "--no-owner", "-f", str(dump)], env=migrate.verbindung(PG),
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    with psycopg.connect(PG, autocommit=True) as con:              # Umbau: umbenennen, Sicht dazu, Zeile dazu
        con.execute("ALTER TABLE findus.befund RENAME COLUMN id TO dokument_id")
        con.execute("CREATE VIEW findus.v_befund AS SELECT regel FROM findus.befund")
        con.execute("INSERT INTO findus.befund VALUES('DQ02', 'k2', NULL)")
        con.execute("INSERT INTO fremd.bleibt VALUES(1)")
    assert sicherung_einspielen.main(["--datei", str(dump), "--dsn", PG]) == 0
    with psycopg.connect(PG) as con:
        sp = [x[0] for x in con.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='findus' "
                                        "AND table_name='befund' ORDER BY ordinal_position").fetchall()]
        assert sp == ["regel", "id", "erledigt"]
        assert con.execute("SELECT regel FROM findus.befund").fetchall() == [("DQ01",)]
        assert not con.execute("SELECT 1 FROM information_schema.views WHERE table_schema='findus'").fetchone()
        assert con.execute("SELECT count(*) FROM fremd.bleibt").fetchone()[0] == 1   # andere Schemas unberührt
        con.execute("DROP SCHEMA fremd CASCADE")
        con.commit()


def test_fehlende_sicherung_bricht_ab(tmp_path):
    import sicherung_einspielen
    with pytest.raises(SystemExit, match="fehlt oder ist leer"):
        sicherung_einspielen.main(["--datei", str(tmp_path / "gibtsnicht.dump"), "--dsn", PG])
