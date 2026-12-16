"""findus/server/importe.py: Eingangsordner → Umwandeln → Abgleich → Archiv/Fehler → Datenqualität."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import importe  # noqa: E402
import server  # noqa: E402

CSV = ("abk;ag;artikelnr;menge;kst;kst_bez;bereich;kin_gruppe;plan_start;plan_ende;nc;nc_fertig;nc_von;prio\n"
       "500;10;A1;5;7044;DMG;Werk 2 Fräsen;ac;2026-12-15 06:00;2026-12-15 14:00;DM100;true;ABCD;1\n"
       "500;20;A1;5;7137;DMG;Werk 2 Fräsen;;2026-12-16 06:00;2026-12-16 14:00;;false;;1\n")


def alt(pfad, sekunden=120):
    t = time.time() - sekunden
    os.utime(pfad, (t, t))


def umgebung(tmp_path, monkeypatch):
    monkeypatch.setenv("FINDUS_DATEN", str(tmp_path / "daten"))
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    return db, tmp_path / "daten"


def test_leerer_eingang_tut_nichts(tmp_path, monkeypatch):
    db, daten = umgebung(tmp_path, monkeypatch)
    assert importe.eingang_verarbeiten(db, log=lambda t: None) == {}
    assert (daten / "eingang" / "wintool").is_dir() and (daten / "eingang" / "auftraege").is_dir()


def test_auftraege_import_und_archiv(tmp_path, monkeypatch):
    db, daten = umgebung(tmp_path, monkeypatch)
    meldungen = []
    importe.eingang_verarbeiten(db, log=meldungen.append)          # legt die Ordner an
    datei = daten / "eingang" / "auftraege" / "auftraege.csv"
    datei.write_text(CSV, encoding="utf-8")
    erg = importe.eingang_verarbeiten(db, log=meldungen.append)
    assert erg == {}, "frische Datei (wird evtl. noch geschrieben) darf noch nicht importiert werden"
    alt(datei)
    erg = importe.eingang_verarbeiten(db, log=meldungen.append)
    assert erg["prodat_auftraege"]["status"] == "ok" and erg["prodat_auftraege"]["zaehler"]["neu"] == 2
    a, _ = db.hole("auftraege", "500-10")
    assert a["m"] == "7044" and a["_herkunft"]["quelle"] == "prodat_auftraege"
    assert a["nc_von"] == "ABCD"                                   # Ansprechpartner (erfundenes Kürzel)
    assert a["kin_gruppe"] == "AC" and "kin_gruppe" not in db.hole("auftraege", "500-20")[0]   # kinematische Gruppe
    assert not datei.exists()
    archiv = list((daten / "archiv").glob("*/auftraege/auftraege.csv"))
    assert len(archiv) == 1 and (archiv[0].parent / "prodat_auftraege.json").exists()
    assert any(m.startswith("Datenqualität") for m in meldungen)


def test_kaputte_datei_landet_in_fehler(tmp_path, monkeypatch):
    db, daten = umgebung(tmp_path, monkeypatch)
    importe.eingang_verarbeiten(db, log=lambda t: None)
    datei = daten / "eingang" / "auftraege" / "falsch.csv"
    datei.write_text("x;y\n1;2\n", encoding="utf-8")                # Pflichtspalten fehlen
    alt(datei)
    erg = importe.eingang_verarbeiten(db, log=lambda t: None)
    assert erg["prodat_auftraege"]["status"] == "fehler"
    assert list((daten / "fehler").glob("*/auftraege/falsch.csv"))


def test_wintool_unvollstaendig_wartet(tmp_path, monkeypatch):
    db, daten = umgebung(tmp_path, monkeypatch)
    importe.eingang_verarbeiten(db, log=lambda t: None)
    f = daten / "eingang" / "wintool" / "Tools.csv"
    f.write_text("Nr\n", encoding="cp1252")
    alt(f)
    meldungen = []
    assert importe.eingang_verarbeiten(db, log=meldungen.append) == {}
    assert any("unvollständig" in m and "ToolParts.csv" in m for m in meldungen)
    assert f.exists()                                                  # bleibt liegen, bis alles da ist


def test_abgebrochener_abgleich_landet_in_fehler(tmp_path, monkeypatch):
    db, daten = umgebung(tmp_path, monkeypatch)
    zeilen = "".join(f"{600 + i};10;A;1;7044;DMG;Werk 2;;;;;false;;1\n" for i in range(100))
    kopf = CSV.splitlines()[0] + "\n"
    importe.eingang_verarbeiten(db, log=lambda t: None)
    d1 = daten / "eingang" / "auftraege" / "a.csv"
    d1.write_text(kopf + zeilen, encoding="utf-8")
    alt(d1)
    assert importe.eingang_verarbeiten(db, log=lambda t: None)["prodat_auftraege"]["status"] == "ok"
    d2 = daten / "eingang" / "auftraege" / "b.csv"
    d2.write_text(kopf + "".join(zeilen.splitlines(True)[:10]), encoding="utf-8")   # abgeschnittener Export
    alt(d2)
    erg = importe.eingang_verarbeiten(db, log=lambda t: None)
    assert erg["prodat_auftraege"]["status"] == "abgebrochen"
    assert list((daten / "fehler").glob("*/auftraege/b.csv"))
    assert "entfallen" not in db.hole("auftraege", "699-10")[0]["_herkunft"]
