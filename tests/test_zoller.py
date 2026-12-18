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


def test_einmessen_beim_scan_ein_auftrag_je_exemplar(tmp_path):
    db = neue_db(tmp_path)
    a, b = tmp_path / "7229", tmp_path / "7202"
    a.mkdir()
    b.mkdir()
    aus = server.zoller_ausgaenge([f"7229={a}", f"7202={b}"])
    r1 = server.zoller_einmessen(db, aus, UID, "7229")
    assert r1["neu"] and r1["geraet"] == "7229" and len(os.listdir(a)) == 1
    r2 = server.zoller_einmessen(db, aus, UID, "7229")        # zweiter Scan am selben Zoller: kein zweiter Auftrag
    assert not r2["neu"] and r2["sid"] == r1["sid"] and len(os.listdir(a)) == 1
    r3 = server.zoller_einmessen(db, aus, UID, "7202")        # anderer Zoller: alter Auftrag wird ersetzt
    assert r3["neu"] and r3["ersetzt"] == r1["sid"] and len(os.listdir(b)) == 1
    assert db.hole("messauftraege", str(int(r1["sid"])))[0]["status"] == "ersetzt"
    e, _ = db.hole("exemplare", UID)
    assert e["zoller"]["geraet"] == "7202" and e["zoller"]["sid"] == r3["sid"]
    erg = server.zoller_auswerten(db, ist_daten("10067", guid=r3["sid"]))
    assert erg.startswith("ok"), erg
    e, _ = db.hole("exemplare", UID)
    assert e["messen"] == "ok" and "zoller" not in e
    assert db.hole("messauftraege", str(int(r3["sid"])))[0]["status"] == "erledigt"


def test_einmessen_standard_und_fehler(tmp_path):
    db = neue_db(tmp_path)
    o = tmp_path / "soll"
    o.mkdir()
    aus = server.zoller_ausgaenge([str(o)])
    assert server.zoller_einmessen(db, aus, UID)["geraet"] == "Zoller1"   # ohne Angabe: erster Zoller
    for args, fehler in (((aus, UID, "9999"), ValueError), (({}, UID), ValueError),
                         ((aus, "E0:00:00:00:00:00:00:00"), LookupError)):
        try:
            server.zoller_einmessen(db, *args)
            assert False, args
        except fehler:
            pass


def test_zusammenbau_schreibt_keinen_messauftrag_mehr(tmp_path):
    """Seit 13.12.2026 entsteht der Messauftrag erst beim Scan am Zoller, nicht schon beim Zusammenbau."""
    src = open(server.__file__, encoding="utf-8").read()
    teil = src.split('if u.path == "/api/write":')[1].split('if u.path == "/api/zoller/einmessen"')[0]
    assert "zoller_messauftrag" not in teil


def test_messauftrag_zurueckziehen(tmp_path):
    db = neue_db(tmp_path)
    a = tmp_path / "7229"
    a.mkdir()
    aus = server.zoller_ausgaenge([f"7229={a}"])
    r = server.zoller_einmessen(db, aus, UID, "7229")
    z = server.zoller_zurueckziehen(db, UID, wer="t")
    assert z["ok"] and r["sid"] in z["text"]
    e, _ = db.hole("exemplare", UID)
    assert "zoller" not in e and e["messen"] == "offen"            # bleibt ungemessen, nur kein offener Auftrag mehr
    assert db.hole("messauftraege", str(int(r["sid"])))[0]["status"] == "zurückgezogen"
    assert len(os.listdir(a)) == 1                                   # Datei im Zoller-Ordner bleibt liegen
    assert server.zoller_zurueckziehen(db, UID)["text"] == "kein offener Messauftrag"
    r2 = server.zoller_einmessen(db, aus, UID, "7229")               # danach neuer Auftrag möglich
    assert r2["neu"] and r2["sid"] != r["sid"]


def test_aufnahme_und_adapter(monkeypatch):
    """Adapterliste Hyperion 7229 (17.12.2026): 1 HSK63, 2 BBT30, 11 BMT55, 20 VDI-D25, 60 VDI-30."""
    monkeypatch.delenv("FINDUS_ZOLLER_ADAPTER", raising=False)
    assert server.aufnahme_kurz("01 HSK-A-063") == "HSK63"
    assert server.aufnahme_kurz("HSK-A100") == "HSK100"
    assert server.aufnahme_kurz("BBT 30") == "BBT30" and server.aufnahme_kurz("VDI-D25") == "VDI25"
    assert server.zoller_adapter("01 HSK-A-063") == "1" and server.zoller_adapter("BMT55") == "11"
    assert server.zoller_adapter("Sonderaufnahme") == ""
    monkeypatch.setenv("FINDUS_ZOLLER_ADAPTER", "HSK63=10;7202:VDI30=61")
    assert server.zoller_adapter("01 HSK-A-063") == "10"
    assert server.zoller_adapter("VDI 30", "7202") == "61" and server.zoller_adapter("VDI 30", "7229") == "60"


def test_messauftrag_wie_am_hyperion_geprueft(tmp_path, monkeypatch):
    """Test am Hyperion 17.12.2026: LongComment kommt als GUID zurück → dort steht die Messauftragsnummer;
    Adapter aus der Aufnahme des KPW; ohne Schneidenform (CES) kein Messauftrag."""
    monkeypatch.delenv("FINDUS_ZOLLER_ADAPTER", raising=False)
    monkeypatch.delenv("FINDUS_ZOLLER_SCHNEIDENFORM", raising=False)
    db = neue_db(tmp_path)
    db.schreiben([{"op": "update", "c": "kpw", "id": "10067", "d": {"traeger": "01 HSK-A-063"}}], wer="test")
    aus = tmp_path / "soll"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), UID, "7229")
    inhalt = (aus / f"{sid}_10067.xml").read_text(encoding="utf-8-sig")
    # Adapter wie VF nur als <Adapter><AdapterId> im Tool (VF-Datei am Hyperion 18.12.2026)
    assert f"<LongComment>{sid}</LongComment>" in inhalt and "<Adapter><AdapterId>1</AdapterId></Adapter>" in inhalt
    assert "UsedAdapterId" not in inhalt
    assert "<CES>21</CES>" in inhalt and f"<ValueFacturingTFK3>{sid}</ValueFacturingTFK3>" in inhalt

    db.schreiben([{"op": "set", "c": "kpw", "id": "10068", "d": {"bez": "FR-D8", "mess": [{"x": 8}]}},
                  {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:00:02",
                   "d": {"kw": "10068", "messen": "offen", "aktiv": True}}], wer="test")
    leer = tmp_path / "leer"
    leer.mkdir()
    try:
        server.zoller_messauftrag(db, str(leer), "E0:04:01:00:00:00:00:02")
        assert False, "ohne Schneidenform darf kein Messauftrag entstehen"
    except ValueError as e:
        assert "Schneidenform" in str(e)
    assert os.listdir(leer) == []
    monkeypatch.setenv("FINDUS_ZOLLER_SCHNEIDENFORM", "21")
    sid2 = server.zoller_messauftrag(db, str(leer), "E0:04:01:00:00:00:00:02")
    inhalt2 = (leer / f"{sid2}_10068.xml").read_text(encoding="utf-8-sig")
    assert "<CES>21</CES>" in inhalt2 and "<AdapterId>" not in inhalt2   # Aufnahme unbekannt → Bediener wählt


def test_rueckweg_ohne_hostname_und_uid_als_guid(tmp_path):
    """Ist-Datei wie am 17.12.2026 über die Testmaschine M-2010: GUID = Chip-UID (alter FINDUS-Auftrag),
    HostName leer. Zuordnung über TFK1, Messauftrag über TFK3, Zoller aus dem Messauftrag."""
    db = neue_db(tmp_path)
    aus = tmp_path / "soll"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), UID, "7229")
    ist = ist_daten("10067", guid="E004015A3C217F09", tfk1="E004015A3C217F09").replace(
        'HostName="Zoller-Test"', 'HostName=""').replace(
        "</ValueFacturingTFK1>", f"</ValueFacturingTFK1><ValueFacturingTFK3>{sid}</ValueFacturingTFK3>")
    erg = server.zoller_auswerten(db, ist)
    assert erg.startswith("ok"), erg
    e, _ = db.hole("exemplare", UID)
    assert e["mw"][-1]["geraet"] == "7229" and e["mw"][-1]["auftrag"] == sid
    assert db.hole("messauftraege", str(int(sid)))[0]["status"] == "erledigt"


def test_pilot_format_lokale_festplatte(tmp_path):
    """Pilot schreibt über „Lokale Festplatte“ sein eigenes Format Data/SettingSheet (Hyperion 7229, 17.12.2026).
    FINDUS liest daraus Z/X/R/Winkel der ersten gemessenen Stufe; ungemessene Werkzeuge werden gemeldet."""
    db = neue_db(tmp_path)
    aus = tmp_path / "soll"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), UID, "7229")
    xml = f"""<?xml version="1.0" encoding="utf-8"?><Data><SettingSheet><SettingSheetId>{sid}</SettingSheetId>
      <LongComment>{sid}</LongComment><ToolList>
      <ToolInList><Tool><ToolId>10067</ToolId><DuploNo>1</DuploNo><ValueFacturingTFK1>E004015A3C217F09</ValueFacturingTFK1>
        <ValueFacturingTFK3>{sid}</ValueFacturingTFK3><UsedAdapterId>1</UsedAdapterId>
        <Step><Position>1</Position><ZNominal>123.4</ZNominal><XNominal>5</XNominal><ZActual>123.456</ZActual>
          <XActual>5.004</XActual><RadiusActual>0.5</RadiusActual><Angle1Actual>0</Angle1Actual><Angle2Actual>0</Angle2Actual></Step>
      </Tool></ToolInList>
      <ToolInList><Tool><ToolId>10999</ToolId><DuploNo>1</DuploNo><Step><Position>1</Position><ZNominal>50</ZNominal></Step></Tool></ToolInList>
      </ToolList></SettingSheet></Data>"""
    erg = server.zoller_auswerten(db, xml)
    assert "ok: KPW 10067" in erg and "KPW 10999" in erg, erg
    e, _ = db.hole("exemplare", UID)
    m = e["mw"][-1]
    assert (m["z"], m["x"], m["r"], m["geraet"], m["auftrag"]) == (123.456, 10.008, 0.5, "7229", sid)
    assert db.hole("messauftraege", str(int(sid)))[0]["status"] == "erledigt"


def test_gleiche_messung_nur_einmal(tmp_path):
    """Pilot legt je Ausgabe zwei identische Dateien ab (XMLReinhausenFormatter_1/_2.xml, 18.12.2026) – nur einmal buchen."""
    db = neue_db(tmp_path)
    aus = tmp_path / "soll"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), UID, "7229")
    xml = f"""<Data><SettingSheet><SettingSheetId>{sid}</SettingSheetId><LongComment>{sid}</LongComment><ToolList><ToolInList><Tool>
      <ToolId>10067</ToolId><DuploNo>1</DuploNo><ValueFacturingTFK1>E004015A3C217F09</ValueFacturingTFK1>
      <ValueFacturingTFK3>{sid}</ValueFacturingTFK3><Step><ZActual>143.852</ZActual><XActual>3.89</XActual>
      <RadiusActual>3.478</RadiusActual><Angle1Actual>1.99</Angle1Actual><Angle2Actual>2.82</Angle2Actual></Step>
      </Tool></ToolInList></ToolList></SettingSheet></Data>"""
    assert server.zoller_auswerten(db, xml).startswith("ok")
    assert "schon übernommen" in server.zoller_auswerten(db, xml)
    assert len(db.hole("exemplare", UID)[0]["mw"]) == 1
    assert len(server.zoller_auswerten(db, xml.replace("143.852", "143.861"))) and len(db.hole("exemplare", UID)[0]["mw"]) == 2


def test_schneidenform_ohne_fuehrende_null_und_nur_bekannte():
    """WinTool-Fokus „05“ → Pilot-Form „5“ (sonst Objektverweis-Fehler beim Messen, 18.12.2026); unbekannte Formen
    werden schon in FINDUS abgewiesen statt am Zoller."""
    assert server.zoller_form("05") == "5" and server.zoller_form("21") == "21" and server.zoller_form("") == ""
    for falsch in ("184", "247", "x5"):
        try:
            server.zoller_form(falsch)
            assert False, falsch
        except ValueError as e:
            assert "Schneidenform" in str(e)


def test_messmodus_wie_vf():
    """VF: Gewindebohrer/Bohrer mit Form 5 → MoveCross, Fräser → Cris 360° (VF-Datei 10153/10165, 18.12.2026)."""
    assert server.zoller_verfahren("030102  Gewindebohrer-M-SL") == 1
    assert server.zoller_verfahren("010101  Bohrer") == 1 and server.zoller_verfahren("020101  Schaftfräser") == 5
    assert server.zoller_verfahren("040101  Außen links") == 4 and server.zoller_verfahren("") == 5
    assert server.zoller_messmodus(1, "5") == "Measure2dMoveCross"
    assert server.zoller_messmodus(5, "21") == "Measure2dCris360" and server.zoller_messmodus(1, "4") == "Measure2dCris360"
    assert server.zoller_messmodus(4, "") == "Measure2dMoveCross"


def test_messauftrag_gewindebohrer_wie_vf(tmp_path):
    """Stufe für den Gewindebohrer 10153 so, wie VF sie schreibt (Stufe 2 der VF-Datei, ohne den Prüfschritt):
    CES 5, MoveCross, Z 150, X 0, Suchlauf Z an, Adapter im Tool."""
    db = neue_db(tmp_path)
    db.schreiben([{"op": "set", "c": "kpw", "id": "10153",
                   "d": {"bez": "GWB-TEST", "klasse": "030102  Gewindebohrer-M-SL", "traeger": "01 HSK-A-063",
                         "mess": [{"nr": 1, "z": 150, "fokus": "05", "prog": "1"}]}},
                  {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:00:03",
                   "d": {"kw": "10153", "messen": "offen", "aktiv": True}}], wer="test")
    aus = tmp_path / "soll"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), "E0:04:01:00:00:00:00:03", "7229")
    inhalt = (aus / f"{sid}_10153.xml").read_text(encoding="utf-8-sig")
    for teil in ("<CES>5</CES>", "<Focus>FocusNo</Focus>", "<MsrMode>Measure2dMoveCross</MsrMode>",
                 "<MsrRangeWidth>3.6</MsrRangeWidth>", "<ZNominal>150</ZNominal>", "<XNominal>0</XNominal>",
                 "<SearchRunZ>True</SearchRunZ>", "<SearchRunX>False</SearchRunX>", "<IsCheckStep>False</IsCheckStep>",
                 "<Adapter><AdapterId>1</AdapterId></Adapter>"):
        assert teil in inhalt, teil
    import xml.etree.ElementTree as ET
    ET.fromstring(inhalt.encode("utf-8"))


def test_pilot_ausgabe_mit_pruefschritt_vf_auftrag(tmp_path):
    """Echte Pilot-Ausgabe eines VF-Auftrags (anonymisiert, 18.12.2026): Stufe 1 ist ein Prüfschritt (Z = Soll 147,1,
    nur Ø geprüft), Stufe 2 die Messung (Z 150,526). FINDUS nimmt Stufe 2 wie VF; TFK „Leer“ = leer;
    MachineName Zoller-Hyp-1 = Kostenstelle 7229; ungemessenes Werkzeug wird gemeldet."""
    db = neue_db(tmp_path)
    pfad = os.path.join(os.path.dirname(__file__), "beispiele", "zoller", "pilot_vf_auftrag_pruefschritt.xml")
    ist = server._pilot_nach_ist(ET_parse(pfad))
    kw = ist.find("WerkzeugDaten/KomplettWerkzeug")
    assert kw.get("Id") == "10153" and ist.find("KopfDaten/EinstellSystem").get("HostName") == "Zoller-Hyp-1"
    assert kw.find("EinstellSchneiden/EinstellSchneide/Laenge1").get("Wert") == "150.526"
    assert kw.find("EinstellSchneiden/EinstellSchneide/Quer").get("Wert") == "0"
    zweites = ist.findall("WerkzeugDaten/KomplettWerkzeug")[1]
    assert zweites.get("Id") == "10165" and zweites.find("EinstellSchneiden") is None


def test_vf_ist_tfk_leer_und_hostname(tmp_path):
    """VF-Ist-Format aus Pilot (XMLReinhausenFormatter_2, 18.12.2026): TFK „Leer“, HostName Zoller-Hyp-1 → 7229."""
    db = neue_db(tmp_path)
    xml = """<EinstellSystemIstDaten><KopfDaten><Auftrag GUID="59549"/><EinstellSystem HostName="Zoller-Hyp-1"/></KopfDaten>
      <WerkzeugDaten><KomplettWerkzeug Id="10067" DuploNr="1"><ValueFacturingTFK1>Leer</ValueFacturingTFK1>
      <ValueFacturingTFK3>166297</ValueFacturingTFK3><EinstellSchneiden><EinstellSchneide Nr="1"><Laenge1 Wert="150.526"/>
      <Quer Wert="0"/><Radius Wert="0"/><Winkel1 Wert="26.21"/><Winkel2 Wert="29.6"/></EinstellSchneide></EinstellSchneiden>
      </KomplettWerkzeug></WerkzeugDaten></EinstellSystemIstDaten>"""
    erg = server.zoller_auswerten(db, xml)
    e, _ = db.hole("exemplare", UID)
    assert "ok: KPW 10067" in erg, erg
    assert e["mw"][-1]["z"] == 150.526 and e["mw"][-1]["geraet"] == "7229"


def ET_parse(pfad):
    import xml.etree.ElementTree as ET
    return ET.parse(pfad).getroot()


def _messauftrag(tmp_path, kw, kpw):
    db = neue_db(tmp_path)
    uid = "E0:04:01:00:00:00:00:09"
    db.schreiben([{"op": "set", "c": "kpw", "id": kw, "d": kpw},
                  {"op": "set", "c": "exemplare", "id": uid, "d": {"kw": kw, "messen": "offen", "aktiv": True}}], wer="test")
    aus = tmp_path / f"soll{kw}"
    aus.mkdir()
    sid = server.zoller_messauftrag(db, str(aus), uid, "7229")
    import xml.etree.ElementTree as ET
    return ET.fromstring((aus / f"{sid}_{kw}.xml").read_text(encoding="utf-8-sig").encode("utf-8")).findall(".//Step")


def test_pruefschritt_wie_vf(tmp_path):
    """Prüfschritt und Toleranzen wie in den VF-Dateien vom Hyperion (18.12.2026, Aufträge 59549/59551):
    Gewindebohrer Z − Anschnitt − 1 mit Form 57/Cris 360°, Bohrer Z − Spitzenlänge mit Form 34/MoveCenter,
    Fräser ohne Prüfschritt mit Z +3/−0,2 und X ±0,3."""
    hsk = {"traeger": "01 HSK-A-063"}
    # M8 (10153): Anschnitt 1,9 → 147,1
    st = _messauftrag(tmp_path, "10153", {**hsk, "klasse": "030102  Gewindebohrer-M-SL", "d": 8, "anschnitt": 1.9,
                                          "mess": [{"nr": 1, "z": 150, "fokus": "05"}]})
    p, m = st
    assert [p.findtext(f) for f in ("Position", "CES", "MsrMode", "ZNominal", "XNominal", "XUpperTol", "XLowerTol",
                                    "IsCheckStep", "SearchRunZ", "DoPrint")] == \
        ["1", "57", "Measure2dCris360", "147.1", "4", "0.1", "-0.1", "True", "False", "False"]
    assert [m.findtext(f) for f in ("Position", "CES", "MsrMode", "ZNominal", "ZLowerTol", "XNominal", "IsCheckStep")] == \
        ["2", "5", "Measure2dMoveCross", "150", "-0.2", "0", "False"]
    assert m.find("XUpperTol") is None and m.find("ZUpperTol") is None
    # M12×1,5 (11105): Anschnitt 4,5 → 164,5
    p, m = _messauftrag(tmp_path, "11105", {**hsk, "klasse": "030106  Gewindebohrer-M-F-SL", "d": 12, "anschnitt": 4.5,
                                            "mess": [{"nr": 1, "z": 170, "fokus": "05"}]})
    assert (p.findtext("ZNominal"), p.findtext("XNominal"), m.findtext("ZNominal")) == ("164.5", "6", "170")
    # Bohrer Ø 11,5, 140° (10914): 163 − tan(20°)·5,75 = 160,907
    p, m = _messauftrag(tmp_path, "10914", {**hsk, "klasse": "010101  Bohrer", "d": 11.5, "spitzenwinkel": 140,
                                            "zaehne": 1, "mess": [{"nr": 1, "z": 163, "fokus": "05"}]})
    assert [p.findtext(f) for f in ("CountEdges", "CES", "Focus", "MsrMode", "MsrRangeWidth", "ZNominal", "XNominal",
                                    "XUpperTol", "XLowerTol", "SearchRunZ", "IsCheckStep")] == \
        ["1", "34", "FocusArea.1", "Measure2dMoveCenter", "3.6", "160.907", "5.75", "0.05", "-0.05", "True", "True"]
    assert (m.findtext("CES"), m.findtext("ZNominal"), m.findtext("ZLowerTol")) == ("5", "163", "-0.2")
    # Fräser (10165): kein Prüfschritt, VF-Standardtoleranzen
    (m,) = _messauftrag(tmp_path, "10165", {**hsk, "klasse": "020101  Schaftfräser", "d": 8,
                                           "mess": [{"nr": 1, "z": 144, "x": 8, "fokus": "21"}]})
    assert [m.findtext(f) for f in ("CES", "MsrMode", "ZUpperTol", "ZLowerTol", "XNominal", "XUpperTol", "XLowerTol")] == \
        ["21", "Measure2dCris360", "3", "-0.2", "4", "0.3", "-0.3"]
    # ohne Anschnitt kein Prüfschritt, die Messung bleibt
    (m,) = _messauftrag(tmp_path, "10999", {**hsk, "klasse": "030102  Gewindebohrer-M-SL", "d": 8,
                                           "mess": [{"nr": 1, "z": 150, "fokus": "05"}]})
    assert m.findtext("IsCheckStep") == "False" and m.findtext("Position") == "1"
