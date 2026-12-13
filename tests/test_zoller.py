"""Zoller-Anbindung in server.py: Messauftrag schreiben, Ist-Daten einlesen und zuordnen, mehrere Zoller."""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import server  # noqa: E402

UID = "E0:04:01:5A:3C:21:7F:09"


def ist_daten(kpw, guid="", tfk1="", quer="5.004", laenge="123.456"):
    """Aufbau wie die echten Dateien des Hyperion 500 (KST 7229), ohne Personen- und Maschinendaten."""
    return (f'<?xml version="1.0" encoding="utf-8"?><EinstellSystemIstDaten>'
            f'<KopfDaten><Auftrag GUID="{guid}"/><EinstellSystem HostName="Zoller-Test"/></KopfDaten>'
            f'<WerkzeugDaten><KomplettWerkzeug Id="{kpw}" DuploNr="1">'
            f'<ValueFacturingTFK1>{tfk1}</ValueFacturingTFK1>'
            f'<EinstellSchneiden><EinstellSchneide Nr="1"><Laenge1 Wert="{laenge}"/><Quer Wert="{quer}"/>'
            f'<Radius Wert="0.5"/><Winkel1 Wert="0"/><Winkel2 Wert="0"/></EinstellSchneide></EinstellSchneiden>'
            f'</KomplettWerkzeug></WerkzeugDaten></EinstellSystemIstDaten>')


def neue_db(tmp_path):
    db = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    db.init()
    db.schreiben([
        {"op": "set", "c": "kpw", "id": "10067", "d": {"bez": "FR-D10", "mess": [{"z": 123.4, "x": 10, "zmax": 123.6, "zmin": 123.2, "fokus": "21"}]}},
        {"op": "set", "c": "exemplare", "id": UID, "d": {"kw": "10067", "messen": "offen", "aktiv": True}},
    ], wer="test")
    return db


def test_messauftrag_und_rueckweg_ueber_guid(tmp_path):
    db = neue_db(tmp_path)
    aus = tmp_path / "soll"
    aus.mkdir()
    server.zoller_messauftrag(db, str(aus), UID)
    dateien = os.listdir(aus)
    assert len(dateien) == 1 and dateien[0].startswith("9") and dateien[0].endswith("_10067.xml")
    inhalt = (aus / dateien[0]).read_text(encoding="utf-8-sig")
    assert "<XNominal>5</XNominal>" in inhalt          # Ø 10 → Radius 5
    assert "<ValueFacturingTFK1>E004015A3C217F09</ValueFacturingTFK1>" in inhalt
    sid = dateien[0].split("_")[0]
    erg = server.zoller_auswerten(db, ist_daten("10067", guid=sid))
    assert erg.startswith("ok"), erg
    e, _ = db.hole("exemplare", UID)
    assert e["messen"] == "ok"
    assert abs(e["mw"][-1]["x"] - 10.008) < 1e-9       # Quer 5,004 → Ø 10,008


def test_zuordnung_ueber_tfk1(tmp_path):
    db = neue_db(tmp_path)
    erg = server.zoller_auswerten(db, ist_daten("10067", tfk1="E004015A3C217F09"))
    assert erg.startswith("ok"), erg


def test_altes_geratenes_format_wird_abgelehnt(tmp_path):
    db = neue_db(tmp_path)
    erg = server.zoller_auswerten(db, f"<ToolMeasurementResult><LongComment>{UID}</LongComment><ZActual>1</ZActual></ToolMeasurementResult>")
    assert erg.startswith("unbekanntes Format")
    e, _ = db.hole("exemplare", UID)
    assert e["messen"] == "offen"


def test_zwei_zoller_mit_gleichem_dateinamen(tmp_path):
    db = neue_db(tmp_path)
    uid2 = "E0:04:01:5A:3C:21:7F:0A"
    db.schreiben([{"op": "set", "c": "exemplare", "id": uid2, "d": {"kw": "10067", "messen": "offen", "aktiv": True}}], wer="test")
    ordner = []
    for name, uid in (("hyperion", UID), ("venturion", uid2)):
        o = tmp_path / name
        o.mkdir()
        (o / "00000001.xml").write_text(ist_daten("10067", tfk1=uid.replace(":", "")), encoding="utf-8")
        alt = time.time() - 10
        os.utime(o / "00000001.xml", (alt, alt))
        ordner.append(str(o))
        threading.Thread(target=server.zoller_ordner_beobachten, args=(db, str(o), 0.2, 0), daemon=True).start()
    for _ in range(50):
        if all(db.hole("exemplare", u)[0]["messen"] == "ok" for u in (UID, uid2)):
            break
        time.sleep(0.1)
    assert db.hole("exemplare", UID)[0]["messen"] == "ok"
    assert db.hole("exemplare", uid2)[0]["messen"] == "ok"


def test_ausgaenge_je_geraet():
    aus = server.zoller_ausgaenge(["7229=/mnt/a", r"C:\Zoller\Soll"])
    assert list(aus) == ["7229", "Zoller2"]
    assert aus["Zoller2"] == r"C:\Zoller\Soll"
