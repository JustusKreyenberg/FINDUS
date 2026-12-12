"""Prüft die Datenbank-Migrationen ohne Datenbank: Dateinamen, Nummerierung, Abgleich mit server.py."""
import os
import re

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MIG = os.path.join(REPO, "db", "migrations")


def dateien(db):
    return sorted(n for n in os.listdir(os.path.join(MIG, db)) if n.endswith(".sql"))


def test_namen_und_nummern():
    for db in ("findus", "luna"):
        namen = dateien(db)
        assert namen, f"keine Migrationen für {db}"
        for i, n in enumerate(namen, 1):
            assert re.fullmatch(r"\d{4}_[a-z0-9_]+\.sql", n), n
            assert int(n[:4]) == i, f"{db}: Lücke oder doppelte Nummer bei {n}"


def test_keine_eigene_transaktion():
    """migrate.py klammert jede Datei selbst in eine Transaktion; BEGIN/COMMIT in der Datei würde das aufbrechen."""
    for db in ("findus", "luna"):
        for n in dateien(db):
            text = open(os.path.join(MIG, db, n), encoding="utf-8").read()
            ohne_funktionen = re.sub(r"\$\$.*?\$\$", "", text, flags=re.S)
            assert not re.search(r"^\s*(BEGIN|COMMIT|ROLLBACK)\s*;", ohne_funktionen, flags=re.M | re.I), n


def test_grundschema_deckt_server_ab():
    """Jede Tabelle, die server.py selbst anlegt, muss auch in den FINDUS-Migrationen stehen."""
    server = open(os.path.join(REPO, "findus", "server", "server.py"), encoding="utf-8").read()
    im_server = set(re.findall(r"CREATE TABLE IF NOT EXISTS \{+T\}+(\w+)", server))
    assert {"dokument", "benutzer", "sitzung"} <= im_server
    migriert = set()
    for n in dateien("findus"):
        text = open(os.path.join(MIG, "findus", n), encoding="utf-8").read()
        migriert |= set(re.findall(r"CREATE TABLE IF NOT EXISTS findus\.(\w+)", text))
    assert im_server <= migriert, f"fehlt in db/migrations/findus: {sorted(im_server - migriert)}"


def test_keine_zugangsdaten_in_serverdateien():
    ordner = os.path.join(REPO, "findus", "server")
    for n in os.listdir(ordner):
        if n.endswith((".bat", ".service", ".sh", ".txt")) or n == "Caddyfile":
            text = open(os.path.join(ordner, n), encoding="utf-8").read()
            assert not re.search(r"postgres(ql)?://[^:\s]+:(?!PASSWORT|GEHEIM|\*\*\*)[^@\s]+@", text), n
