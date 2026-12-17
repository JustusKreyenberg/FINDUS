"""Einheitliche Feldnamen (Regel_Feldbenennung, Verzeichnis in ontologie/quelle.py, Prüfung in db/feldnamen.py).

- Das Verzeichnis ist in sich schlüssig (Syntax, Wortschatz, Endungen nach Typ, ein Begriff ein Name, alles benutzt).
- Die Datenbank, die server.py anlegt, hat genau die Tabellen und Spalten des Verzeichnisses – mit SQLite und
  (FINDUS_TEST_PG) mit PostgreSQL. Die Sichten prüft die automatische Prüfung nach den Migrationen (db/feldnamen.py --dsn).
- Alte Datenbanken werden beim Start umgestellt, ohne Daten zu verlieren; Migration 0009 und server.py benennen gleich um.
- Felder, die während ALLER Tests in Dokumente geschrieben werden, stehen im Verzeichnis (tests/conftest.py, am Ende des Laufs).
"""
import os
import re
import sys

import pytest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "findus", "server"))
sys.path.insert(0, os.path.join(REPO, "db"))
import feldnamen  # noqa: E402
import server  # noqa: E402

Q = feldnamen.quelle()


def test_verzeichnis_ist_schluessig():
    fehler = feldnamen.verzeichnis_pruefen(Q)
    assert not fehler, "\n".join(fehler)


def test_datenbank_von_server_py_folgt_dem_verzeichnis(tmp_path):
    db = server.DB(f"sqlite:{tmp_path / 'f.db'}")
    db.init()
    fehler = feldnamen.schema_pruefen(feldnamen.ist_db(db), Q, sqlite=not db.pg, nur_tabellen=True,
                                      ohne=("schema_version", "zoller_datei"))
    assert not fehler, "\n".join(fehler)


ALT = {   # Tabellen, wie server.py sie bis 16.12.2026 anlegte
    "dokument": "sammlung text NOT NULL, id text NOT NULL, daten {J} NOT NULL, version integer NOT NULL DEFAULT 1, "
                "nr bigint NOT NULL, geloescht boolean NOT NULL DEFAULT false, geaendert text NOT NULL, PRIMARY KEY (sammlung, id)",
    "benutzer": "kuerzel text PRIMARY KEY, name text NOT NULL, rolle text NOT NULL, pw text NOT NULL, aktiv boolean NOT NULL DEFAULT true",
    "sitzung": "token text PRIMARY KEY, kuerzel text NOT NULL, bis double precision NOT NULL",
    "befund": "regel text NOT NULL, sammlung text NOT NULL, id text NOT NULL, schwere text NOT NULL, text text NOT NULL, "
              "erstmals text NOT NULL, zuletzt text NOT NULL, erledigt text, PRIMARY KEY (regel, sammlung, id)",
    "importlauf": "nr bigint PRIMARY KEY, quelle text NOT NULL, datei text, start text NOT NULL, ende text, status text NOT NULL, "
                  "neu integer NOT NULL DEFAULT 0, geaendert integer NOT NULL DEFAULT 0, unveraendert integer NOT NULL DEFAULT 0, "
                  "entfallen integer NOT NULL DEFAULT 0, wieder_da integer NOT NULL DEFAULT 0, abgelehnt integer NOT NULL DEFAULT 0, meldung text",
    "zoller_datei": "name text PRIMARY KEY, mtime double precision NOT NULL, ergebnis text",
}


def test_alte_datenbank_wird_beim_start_umgestellt(tmp_path):
    db = server.DB(f"sqlite:{tmp_path / 'alt.db'}")
    if db.pg:
        db.q("CREATE SCHEMA IF NOT EXISTS findus")
    for t, sp in ALT.items():
        db.q(f"CREATE TABLE {{T}}{t}({sp})")
    db.q("INSERT INTO {T}dokument(sammlung,id,daten,version,nr,geloescht,geaendert) VALUES('exemplare','E1',CAST(? AS {J}),1,1,?,?)",
         ('{"kw": "10079"}', False, "2026-12-16T10:00:00Z"))
    db.q("INSERT INTO {T}benutzer(kuerzel,name,rolle,pw,aktiv) VALUES('wr','Test','werkzeugraum','x',?)", (True,))
    db.q("INSERT INTO {T}befund(regel,sammlung,id,schwere,text,erstmals,zuletzt) VALUES('DQ01','kpw','1','fehler','t','a','b')")
    db.q("INSERT INTO {T}importlauf(nr,quelle,start,status,neu) VALUES(1,'wintool','2026-12-16','ok',7)")
    db.q("INSERT INTO {T}zoller_datei(name,mtime,ergebnis) VALUES('a.xml',1.5,'ok')")
    db.con.commit()
    db.init()
    fehler = feldnamen.schema_pruefen(feldnamen.ist_db(db), Q, sqlite=not db.pg, nur_tabellen=True, ohne=("schema_version",))
    assert not fehler, "\n".join(fehler)
    assert db.hole("exemplare", "E1")[0] == {"kw": "10079"}                    # Daten bleiben
    assert db.q("SELECT passwort_hash, ist_aktiv FROM {T}benutzer WHERE kuerzel='wr'", one=True)[0] == "x"
    assert db.q("SELECT dokument_id, erstmals_am FROM {T}befund", one=True) == ("1", "a")
    assert db.q("SELECT beginn_am, anzahl_neu FROM {T}importlauf", one=True) == ("2026-12-16", 7)
    assert db.q("SELECT datei, geaendert_unix FROM {T}zoller_datei", one=True) == ("a.xml", 1.5)
    db.init()                                                                   # zweimal: nichts mehr zu tun


def test_migration_0009_benennt_wie_server_py_um():
    sql = open(os.path.join(REPO, "db", "migrations", "findus", "0009_umbau_feldnamen.sql"), encoding="utf-8").read()
    migration = set(re.findall(r"\['(\w+)', '(\w+)', '(\w+)'\]", sql))
    code = {(t, a, n) for t, m in server.DB.UMBENENNUNG.items() for a, n in m.items()}
    assert migration - {("schema_version", "eingespielt", "eingespielt_am")} == code
    for t, a, n in migration:
        assert n in Q.TABELLEN[t], f"{t}.{n} fehlt im Soll"
        assert a not in Q.TABELLEN[t], f"{t}.{a} steht noch im Soll"


def test_umbau_migrationen_heissen_so():
    """Eine Migration, die umbenennt oder löscht, muss _umbau_ im Namen tragen (Rückfall auf die Sicherung, FN11)."""
    for p in sorted(os.listdir(os.path.join(REPO, "db", "migrations", "findus"))):
        if not p.endswith(".sql") or p < "0009":
            continue                                    # ältere Migrationen sind eingespielt und bleiben, wie sie sind
        sql = re.sub(r"--[^\n]*", "", open(os.path.join(REPO, "db", "migrations", "findus", p), encoding="utf-8").read()).upper()
        baut_um = bool(re.search(r"RENAME\s+COLUMN|RENAME\s+TO|DROP\s+COLUMN|DROP\s+TABLE|ALTER\s+COLUMN\s+\w+\s+TYPE", sql))
        assert baut_um == ("_umbau_" in p), f"{p}: {'baut um, braucht _umbau_ im Namen' if baut_um else 'heißt _umbau_, baut aber nicht um'}"


def test_dokumentpruefung_findet_neue_felder():
    gesehen = {"exemplare": {"kw", "kpw_nr", "messwerte[].laenge_mm", "neuesFeld"}, "uebertragungen": {"zeile.NAME"},
               "lagerbelege": {"prodat[].l_aknr"}, "kisten": {"farbe_rot"}}
    f = feldnamen.dokumente_pruefen(gesehen, Q)
    assert len(f) == 2 and "exemplare.neuesFeld" in f[0] + f[1] and "kisten.farbe_rot" in f[0] + f[1]


def test_verzeichnis_meldet_verstoesse():
    """Die Prüfung selbst prüfen: ein Verzeichnis mit Fehlern muss auffallen."""
    import types
    q = types.SimpleNamespace(**{k: getattr(Q, k) for k in ("WORTSCHATZ", "FELD_GLOSSAR", "FREMDFORMATE", "FELD_SYNONYME_VERBOTEN")})
    q.FELDER = {"ende": ("zeitpunkt", "", "Ende"), "aktiv": ("wahr", "", "aktiv?"), "dauer": ("zahl", "min", "Dauer"),
                "starttime": ("text", "", "englisch"), "anzahl_x": ("zahl", "", "Zählung"), "verwaist": ("text", "", "nie benutzt")}
    q.TABELLEN, q.SICHTEN, q.DOKUMENTFELDER = {"t": ["ende", "aktiv", "dauer", "starttime", "anzahl_x"]}, {"sicht": ["id"]}, {}
    text = "\n".join(feldnamen.verzeichnis_pruefen(q))
    for erwartet in ("„ende“ ist zeitpunkt, muss auf _am enden", "„aktiv“ ist Ja/Nein", "„dauer“ hat die Einheit min",
                     "Wort starttime", "„anzahl_x“ ist eine Zählung", "„verwaist“ wird nirgends benutzt",
                     "„sicht“ muss mit v_ beginnen", "sicht.id steht nicht in FELDER", "„aktiv“ ist ein verbotener Name"):
        assert erwartet in text, erwartet
