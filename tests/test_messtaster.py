"""Messtaster: Katalog, Konfigurator mit Passprüfung, Systeme, Exemplare, Kalibrierstand, Wechsel, Bedarf, Rechte.

Alle Nummern und Maße sind erfunden (kein Zeiss-Katalog im Repo); der Katalog wird im Betrieb vom Messraum gepflegt.
"""
import json
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import messtaster as mt  # noqa: E402
import server  # noqa: E402

QS = {"id": "qs1", "admin": False, "rollen": ["qs"], "schreiben": True}
EINR = {"id": "ei1", "admin": False, "rollen": ["einrichter"], "schreiben": True}
ADM = {"id": "ad", "admin": True, "rollen": ["admin"], "schreiben": True}

STERN = ["-Z", "+Y", "+X", "-Y", "-X"]
HEUTE = datetime.now(timezone.utc)
KAL = (HEUTE - timedelta(days=8)).strftime("%Y-%m-%d")           # Kalibrierdatum: vor 8 Tagen (nur ein Datum = Ende dieses Tages)


def nach(tage):
    """Zeitpunkt 'tage' nach dem Kalibrierdatum als ISO-Text (für kalibrierstatus/status_alle)."""
    return (datetime.fromisoformat(KAL) + timedelta(days=tage, hours=23)).strftime("%Y-%m-%dT%H:%M:%SZ")


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([{"op": "set", "c": "orte", "id": "MR-A", "d": {"id": "MR-A", "name": "Messraum Schrank A", "art": "regal"}}],
                wer="test", intern=True)
    el = [
        {"element_nr": "T-WT-1", "elementart": "wechselteller", "bezeichnung": "Wechselteller", "gewinde_aus": "M3 X",
         "gewicht_g": 10, "hoechstgewicht_g": 40},
        {"element_nr": "T-VL-50", "elementart": "verlaengerung", "bezeichnung": "Verlängerung 50", "gewinde_ein": "M3 X",
         "gewinde_aus": "M3 X", "gewicht_g": 6, "laenge_mm": 50},
        {"element_nr": "T-WF-1", "elementart": "wuerfel", "bezeichnung": "Würfel", "gewinde_ein": "M3 X", "gewicht_g": 5,
         "anschluesse": [{"antastrichtung": r, "gewinde": "M2"} for r in STERN]},
        {"element_nr": "T-WF-3", "elementart": "wuerfel", "bezeichnung": "Würfel 3 Anschlüsse", "gewinde_ein": "M3 X", "gewicht_g": 4,
         "anschluesse": [{"antastrichtung": r, "gewinde": "M2"} for r in ("-Z", "+X", "-X")]},
        {"element_nr": "T-ST-10", "elementart": "taststift", "bezeichnung": "Taststift Ø1", "gewinde_ein": "M2", "gewicht_g": 1,
         "kugel_durchmesser_mm": 1.0, "laenge_mm": 20, "messlaenge_mm": 15, "schaft_durchmesser_mm": 0.8},
        {"element_nr": "T-ST-20", "elementart": "taststift", "bezeichnung": "Taststift Ø2", "gewinde_ein": "M2", "gewicht_g": 1.5,
         "kugel_durchmesser_mm": 2.0, "laenge_mm": 30},
        {"element_nr": "T-ST-M3", "elementart": "taststift", "bezeichnung": "Taststift M3", "gewinde_ein": "M3 X", "gewicht_g": 2,
         "kugel_durchmesser_mm": 3.0},
        {"element_nr": "T-SCH", "elementart": "schraube", "bezeichnung": "Schraube M2", "gewinde_ein": "M2", "gewicht_g": 0.2},
        {"element_nr": "T-WT-LEICHT", "elementart": "wechselteller", "bezeichnung": "leichter Teller", "gewinde_aus": "M3 X",
         "hoechstgewicht_g": 12},
    ]
    for e in el:
        mt.element_speichern(d, e, QS)
    return d


def stern(n=5, wuerfel="T-WF-1", stift="T-ST-10", verl=("T-VL-50",), wt="T-WT-1"):
    return {"wechselteller": wt, "verlaengerungen": list(verl), "wuerfel": wuerfel,
            "staebe": [{"antastrichtung": r, "element_nr": stift} for r in STERN[:n]]}


def alle(db, c):
    return [db.hole(c, i)[0] for i in db.finde(c, lambda d: True)]


# ---------------------------------------------------------------- Katalog
def test_katalog_pflichtangaben(db):
    with pytest.raises(ValueError, match="Art wählen"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "kugel"}, QS)
    with pytest.raises(ValueError, match="Anschluss nach außen"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "verlaengerung", "gewinde_ein": "M3"}, QS)
    with pytest.raises(ValueError, match="Kugel-Ø"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "taststift", "gewinde_ein": "M2"}, QS)
    with pytest.raises(ValueError, match="mindestens einen Anschluss"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "wuerfel", "gewinde_ein": "M3"}, QS)
    with pytest.raises(ValueError, match="doppelt"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "wuerfel", "gewinde_ein": "M3", "anschluesse": [
            {"antastrichtung": "+X", "gewinde": "M2"}, {"antastrichtung": "+X", "gewinde": "M2"}]}, QS)
    with pytest.raises(ValueError, match="Bestellnummer"):
        mt.element_speichern(db, {"element_nr": "", "elementart": "schraube", "gewinde_ein": "M2"}, QS)
    with pytest.raises(ValueError, match="Gewicht"):
        mt.element_speichern(db, {"element_nr": "X1", "elementart": "schraube", "gewinde_ein": "M2", "gewicht_g": "schwer"}, QS)


def test_katalog_hersteller_und_komma(db):
    d = mt.element_speichern(db, {"element_nr": " x-9 ", "elementart": "schraube", "gewinde_ein": "M2", "gewicht_g": "0,25"}, QS)
    assert d["element_nr"] == "X-9" and d["hersteller"] == "Zeiss" and d["gewicht_g"] == 0.25


def test_element_in_benutzung_behaelt_gewinde(db):
    mt.system_anlegen(db, stern(), QS)
    with pytest.raises(ValueError, match="steckt in 1 Tastersystem"):
        mt.element_speichern(db, {"element_nr": "T-ST-10", "elementart": "taststift", "gewinde_ein": "M3", "kugel_durchmesser_mm": 1}, QS)
    d = mt.element_speichern(db, {"element_nr": "T-ST-10", "elementart": "taststift", "gewinde_ein": "M2", "bezeichnung": "neu benannt",
                                  "kugel_durchmesser_mm": 1.0}, QS)
    assert d["bezeichnung"] == "neu benannt"          # Beschreibung darf sich ändern


# ---------------------------------------------------------------- Konfigurator
def test_sterntaster_ok(db):
    p = mt.pruefen(db, stern())
    assert p["ok"], p["fehler"]
    assert [a["name"] for a in p["antastelemente"]] == ["1_-Z", "2_+Y", "3_+X", "4_-Y", "5_-X"]
    assert [s["elementart"] for s in p["stueckliste"]] == ["wechselteller", "verlaengerung", "wuerfel"] + ["taststift"] * 5
    assert [s["position"] for s in p["stueckliste"]] == list(range(1, 9))
    assert p["gewicht_g"] == 10 + 6 + 5 + 5 * 1                    # unter dem Höchstgewicht von 40 g
    assert p["antastelemente"][0]["kugel_durchmesser_mm"] == 1.0 and p["vorhanden"] is None


def test_einzeltaster_ohne_wuerfel(db):
    p = mt.pruefen(db, {"wechselteller": "T-WT-1", "verlaengerungen": [], "staebe": [{"element_nr": "T-ST-M3"}]})
    assert p["ok"], p["fehler"]
    assert [a["name"] for a in p["antastelemente"]] == ["1_-Z"] and p["konfiguration"]["staebe"][0]["antastrichtung"] == "-Z"
    q = mt.pruefen(db, {"wechselteller": "T-WT-1", "staebe": [{"element_nr": "T-ST-10"}]})     # M2 passt nicht an M3 X
    assert not q["ok"] and "passt nicht" in q["fehler"][0]
    r = mt.pruefen(db, {"wechselteller": "T-WT-1", "staebe": [{"element_nr": "T-ST-M3"}, {"element_nr": "T-ST-M3"}]})
    assert not r["ok"] and any("genau einen Taststift" in f for f in r["fehler"])


def test_gewinde_passt_nicht(db):
    p = mt.pruefen(db, stern(stift="T-ST-M3"))
    assert not p["ok"] and any("Würfel-Anschluss -Z" in f and "T-ST-M3" in f for f in p["fehler"])
    q = mt.pruefen(db, {**stern(), "verlaengerungen": []})          # Wechselteller M3 X → Würfel M3 X: passt auch ohne Verlängerung
    assert q["ok"]
    r = mt.pruefen(db, {"wechselteller": "T-WT-1", "wuerfel": "T-WF-1", "staebe": []})
    assert not r["ok"] and any("mindestens ein Taststift" in f for f in r["fehler"])


def test_gewinde_vergleich_ignoriert_leerzeichen_und_gross_klein(db):
    mt.element_speichern(db, {"element_nr": "T-VL-X", "elementart": "verlaengerung", "gewinde_ein": "m3x", "gewinde_aus": "M3 X"}, QS)
    assert mt.pruefen(db, stern(verl=("T-VL-X",)))["ok"]


def test_richtung_doppelt_und_fehlender_anschluss(db):
    k = stern(2)
    k["staebe"][1]["antastrichtung"] = "-Z"
    p = mt.pruefen(db, k)
    assert not p["ok"] and any("zweimal belegt" in f for f in p["fehler"])
    q = mt.pruefen(db, stern(wuerfel="T-WF-3"))                      # dieser Würfel hat nur -Z, +X, -X
    assert not q["ok"] and any("keinen Anschluss in Richtung +Y" in f for f in q["fehler"])
    r = mt.pruefen(db, {**stern(1), "staebe": [{"antastrichtung": "+Z", "element_nr": "T-ST-10"}]})
    assert not r["ok"] and any("unbekannt" in f for f in r["fehler"])


def test_falsche_art_und_unbekanntes_element(db):
    p = mt.pruefen(db, {**stern(), "wuerfel": "T-ST-10"})
    assert not p["ok"] and any("ist ein Taststift, hier gehört ein Würfel hin" in f for f in p["fehler"])
    q = mt.pruefen(db, {**stern(), "wechselteller": "GIBTS-NICHT"})
    assert not q["ok"] and any("gibt es im Katalog nicht" in f for f in q["fehler"])
    assert not mt.pruefen(db, {})["ok"]


def test_zu_schwer_und_unvollstaendiges_gewicht(db):
    p = mt.pruefen(db, stern(wt="T-WT-LEICHT"))                     # Höchstgewicht 12 g, Teller ohne Gewicht
    assert not p["ok"] and any("Zu schwer" in f for f in p["fehler"])
    assert any("Gewicht" in w for w in p["warnungen"])


def test_schrauben_verschliessen_freie_wuerfelanschluesse(db):
    k = stern(3)
    k["schrauben"] = [{"antastrichtung": "-Y", "element_nr": "T-SCH"}, {"antastrichtung": "-X", "element_nr": "T-SCH"}]
    p = mt.pruefen(db, k)
    assert p["ok"], p["fehler"]
    assert [s["elementart"] for s in p["stueckliste"]][-2:] == ["schraube", "schraube"]
    k["schrauben"] = [{"antastrichtung": "+X", "element_nr": "T-SCH"}]              # schon mit Taststift belegt
    assert any("schon mit einem Taststift belegt" in f for f in mt.pruefen(db, k)["fehler"])
    k["schrauben"] = [{"antastrichtung": "", "element_nr": "T-SCH"}]               # lose Schraube = Zubehör
    assert mt.pruefen(db, k)["ok"]


# ---------------------------------------------------------------- Systeme
def test_system_anlegen_gleiche_kombination_nur_einmal(db):
    a = mt.system_anlegen(db, stern(), QS)
    assert a["system_nr"] == "TS-00001" and not a["schon"] and a["bezeichnung"] == "Sterntaster, 5 Antastelemente"
    # gleiche Elemente, andere Eingabereihenfolge → dasselbe System
    k = stern()
    k["staebe"].reverse()
    b = mt.system_anlegen(db, k, QS)
    assert b["schon"] and b["system_nr"] == "TS-00001"
    assert len(alle(db, "taster_systeme")) == 1
    c = mt.system_anlegen(db, {**stern(), "staebe": stern()["staebe"][:4]}, QS)
    assert c["system_nr"] == "TS-00002"
    assert mt.pruefen(db, stern())["vorhanden"] == "TS-00001"


def test_system_mit_eigener_nummer(db):
    s = mt.system_anlegen(db, {**stern(3), "system_nr": "qt42001", "bezeichnung": "Stern 3"}, QS)
    assert s["system_nr"] == "QT42001" and s["bezeichnung"] == "Stern 3"
    with pytest.raises(ValueError, match="gibt es schon"):
        mt.system_anlegen(db, {**stern(4), "system_nr": "QT42001"}, QS)


def test_system_nicht_moeglich(db):
    with pytest.raises(ValueError, match="Diese Kombination geht nicht"):
        mt.system_anlegen(db, stern(stift="T-ST-M3"), QS)
    assert alle(db, "taster_systeme") == []


def test_einzeltaster_bezeichnung(db):
    s = mt.system_anlegen(db, {"wechselteller": "T-WT-1", "staebe": [{"element_nr": "T-ST-M3"}]}, QS)
    assert s["bezeichnung"] == "Einzeltaster Ø3"


# ---------------------------------------------------------------- Exemplare, Ort, Status
def test_exemplar_anlegen_bewegen(db):
    s = mt.system_anlegen(db, stern(), QS)
    e = mt.exemplar_anlegen(db, {"system_nr": s["system_nr"], "ort": "MR-A", "kalibrierintervall_tage": 90}, QS)
    assert e["exemplar_nr"] == "TE-00001" and e["status"] == "frei" and e["ort"] == "MR-A" and e["kalibrierintervall_tage"] == 90
    assert e["konfiguration"] == s["konfiguration"]
    with pytest.raises(LookupError):
        mt.exemplar_anlegen(db, {"system_nr": "TS-99999"}, QS)
    with pytest.raises(LookupError, match="nicht angelegt"):
        mt.exemplar_anlegen(db, {"system_nr": s["system_nr"], "ort": "NIRGENDS"}, QS)
    d = mt.bewegen(db, {"exemplar_nr": "TE-00001", "ort": "7300"}, QS)               # an die Messmaschine
    assert d["status"] == "im_einsatz" and d["ort"] == "7300"
    d = mt.bewegen(db, {"exemplar_nr": "TE-00001", "ort": "MR-A"}, QS)               # zurück ins Lager
    assert d["status"] == "frei"
    d = mt.bewegen(db, {"exemplar_nr": "TE-00001", "status": "gesperrt", "notiz": "Kugel locker"}, QS)
    assert d["status"] == "gesperrt" and d["notiz"] == "Kugel locker" and d["ort"] == "MR-A"
    with pytest.raises(ValueError, match="Messmaschine"):
        mt.bewegen(db, {"exemplar_nr": "TE-00001", "status": "im_einsatz"}, QS)
    d = mt.bewegen(db, {"exemplar_nr": "TE-00001", "status": "ausgemustert"}, QS)
    assert d["status"] == "ausgemustert" and d["ort"] == "" and d["ist_aktiv"] is False
    with pytest.raises(ValueError, match="bleibt ausgemustert"):
        mt.bewegen(db, {"exemplar_nr": "TE-00001", "ort": "7300"}, QS)
    assert any(b["typ"] == "Messtaster" for b in alle(db, "buchungen"))


def anlegen(db, **kw):
    s = mt.system_anlegen(db, kw.pop("konfig", stern()), QS)
    return mt.exemplar_anlegen(db, {"system_nr": s["system_nr"], **kw}, QS)["exemplar_nr"]


# ---------------------------------------------------------------- Kalibrierung
def werte(*nr_ds):
    return [{"antastelement_nr": n, "durchmesser_effektiv_mm": d, "formabweichung_mm": 0.0004} for n, d in nr_ds]


def test_kalibrierstand_nie_ok_faellig(db):
    nr = anlegen(db, kalibrierintervall_tage=90)
    assert mt.kalibrierstatus(db.hole("taster_exemplare", nr)[0])["status"] == "nie"
    alle5 = werte((1, 1.0012), (2, 0.9987), (3, 1.0003), (4, 1.0021), (5, 0.9995))
    st = mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": KAL, "messmaschine_nr": "7300", "messwerte": alle5}, QS)
    assert st["status"] == "ok" and st["je_antastelement"][0]["durchmesser_effektiv_mm"] == 1.0012
    e = db.hole("taster_exemplare", nr)[0]
    assert mt.kalibrierstatus(e, nach(60))["status"] == "ok"
    f = mt.kalibrierstatus(e, nach(95))
    assert f["status"] == "faellig" and f["je_antastelement"][0]["faellig_am"] == (datetime.fromisoformat(KAL) + timedelta(days=90)).date().isoformat()
    # nur zwei Antastelemente kalibriert → die übrigen sind noch „nie“
    nr2 = anlegen(db, konfig=stern(4))
    mt.kalibrieren(db, {"exemplar_nr": nr2, "messwerte": werte((1, 1.0), (2, 1.0))}, QS)
    je = {a["name"]: a["status"] for a in mt.kalibrierstatus(db.hole("taster_exemplare", nr2)[0])["je_antastelement"]}
    assert je == {"1_-Z": "ok", "2_+Y": "ok", "3_+X": "nie", "4_-Y": "nie"}


def test_ohne_intervall_wird_nichts_faellig(db):
    nr = anlegen(db)
    mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": "2020-01-01", "messwerte": werte(*[(i, 1.0) for i in range(1, 6)])}, QS)
    assert mt.kalibrierstatus(db.hole("taster_exemplare", nr)[0], nach(0))["status"] == "ok"


def test_kalibrieren_prueft_eingaben(db):
    nr = anlegen(db)
    with pytest.raises(ValueError, match="Mindestens einen Messwert"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": []}, QS)
    with pytest.raises(ValueError, match="gibt es an diesem Messtaster nicht"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((9, 1.0))}, QS)
    with pytest.raises(ValueError, match="doppelt"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((1, 1.0), (1, 1.0))}, QS)
    with pytest.raises(ValueError, match="passt nicht zur Kugel"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((1, 10.0))}, QS)
    mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((1, 1.2)), "trotzdem": True}, QS)       # bewusst gespeichert
    with pytest.raises(ValueError, match="Zukunft"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": "2099-01-01", "messwerte": werte((1, 1.0))}, QS)
    with pytest.raises(ValueError, match="ungültig"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": "gestern", "messwerte": werte((1, 1.0))}, QS)
    with pytest.raises(ValueError, match="Maschinennummer"):
        mt.kalibrieren(db, {"exemplar_nr": nr, "messmaschine_nr": "Zeiss", "messwerte": werte((1, 1.0))}, QS)


# ---------------------------------------------------------------- Wechsel
def kalibriert(db, nr, am=KAL):
    mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": am, "messwerte": werte(*[(i, 1.0) for i in range(1, 6)])}, QS)


def test_taststift_wechsel_macht_nur_sein_antastelement_ungueltig(db):
    nr = anlegen(db)
    kalibriert(db, nr)
    d = mt.wechseln(db, {"exemplar_nr": nr, "position": 6, "element_nr": "T-ST-10", "grund": "Verschleiß"}, QS)   # Position 6 = 3_+X
    w = d["wechsel"][0]
    assert (w["elementart"], w["element_nr_alt"], w["element_nr_neu"], w["betrifft"]) == ("taststift", "T-ST-10", "T-ST-10", "3_+X")
    je = {a["name"]: a["status"] for a in mt.kalibrierstatus(d)["je_antastelement"]}
    assert je == {"1_-Z": "ok", "2_+Y": "ok", "3_+X": "nach_wechsel", "4_-Y": "ok", "5_-X": "ok"}
    assert mt.kalibrierstatus(d)["status"] == "nach_wechsel"
    mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((3, 1.0))}, QS)                        # neu kalibriert
    assert mt.kalibrierstatus(db.hole("taster_exemplare", nr)[0])["status"] == "ok"


def test_verlaengerung_wechsel_macht_alles_ungueltig_und_wechselt_das_element(db):
    mt.element_speichern(db, {"element_nr": "T-VL-100", "elementart": "verlaengerung", "gewinde_ein": "M3 X", "gewinde_aus": "M3 X"}, QS)
    nr = anlegen(db)
    kalibriert(db, nr)
    d = mt.wechseln(db, {"exemplar_nr": nr, "position": 2, "element_nr": "T-VL-100", "grund": "Umbau"}, QS)
    assert d["konfiguration"]["verlaengerungen"] == ["T-VL-100"]
    assert {a["status"] for a in mt.kalibrierstatus(d)["je_antastelement"]} == {"nach_wechsel"}


def test_wechsel_prueft_passung_und_art(db):
    nr = anlegen(db)
    with pytest.raises(ValueError, match="passt dort nicht"):
        mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-M3", "grund": "Bruch"}, QS)
    with pytest.raises(ValueError, match="hier gehört ein Taststift hin|passt dort nicht"):
        mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-WF-1", "grund": "Bruch"}, QS)
    with pytest.raises(ValueError, match="Position 99"):
        mt.wechseln(db, {"exemplar_nr": nr, "position": 99, "element_nr": "T-ST-10", "grund": "Bruch"}, QS)
    with pytest.raises(ValueError, match="Grund"):
        mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-10", "grund": ""}, QS)
    with pytest.raises(ValueError, match="Sonstiges"):
        mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-10", "grund": "Sonstiges"}, QS)
    assert db.hole("taster_exemplare", nr)[0]["wechsel"] == []


def test_wechsel_auf_anderen_stift_aendert_nur_dieses_exemplar(db):
    nr = anlegen(db)
    d = mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-20", "grund": "Umbau"}, QS)     # 1_-Z jetzt Ø2
    assert d["konfiguration"]["staebe"][0]["element_nr"] == "T-ST-20"
    assert db.hole("taster_systeme", "TS-00001")[0]["konfiguration"]["staebe"][0]["element_nr"] == "T-ST-10"       # Rezept bleibt
    with pytest.raises(ValueError, match="passt nicht zur Kugel"):                                                 # neue Kugel Ø2
        mt.kalibrieren(db, {"exemplar_nr": nr, "messwerte": werte((1, 1.0))}, QS)


# ---------------------------------------------------------------- Bedarf je Messprogramm
def test_bedarf_und_bereitschaft(db):
    nr = anlegen(db, kalibrierintervall_tage=90)
    mt.bedarf_speichern(db, {"messprogramm_nr": "mp-100", "maschine_nr": "7300", "systeme": [{"system_nr": "TS-00001", "bemerkung": "Taster 1"}]}, QS)
    st = mt.status_alle(db, nach(10))
    assert st["bedarf"]["MP-100"] == {"ist_bereit": False, "systeme": [{"system_nr": "TS-00001", "anzahl_exemplare": 1, "verfuegbar": []}]}
    kalibriert(db, nr)
    st = mt.status_alle(db, nach(10))
    assert st["bedarf"]["MP-100"]["ist_bereit"] and st["bedarf"]["MP-100"]["systeme"][0]["verfuegbar"] == [nr]
    assert st["exemplare"][nr]["status"] == "ok"
    mt.bewegen(db, {"exemplar_nr": nr, "ort": "7301"}, QS)                       # an einer anderen Messmaschine im Einsatz
    assert not mt.status_alle(db, nach(10))["bedarf"]["MP-100"]["ist_bereit"]
    mt.bewegen(db, {"exemplar_nr": nr, "ort": "7300"}, QS)                       # an der Maschine des Programms: zählt
    assert mt.status_alle(db, nach(10))["bedarf"]["MP-100"]["ist_bereit"]
    assert not mt.status_alle(db, nach(200))["bedarf"]["MP-100"]["ist_bereit"]   # Kalibrierung fällig


def test_bedarf_prueft_systeme(db):
    with pytest.raises(LookupError, match="TS-1"):
        mt.bedarf_speichern(db, {"messprogramm_nr": "MP-1", "systeme": [{"system_nr": "TS-1"}]}, QS)
    d = mt.bedarf_speichern(db, {"messprogramm_nr": "MP-1", "systeme": []}, QS)
    assert d["systeme"] == []
    assert mt.status_alle(db)["bedarf"]["MP-1"]["ist_bereit"] is False


# ---------------------------------------------------------------- Rechte, Datenschutz
def test_nur_qs_und_admin_pflegen(db):
    for f, j in ((mt.element_speichern, {"element_nr": "N1", "elementart": "schraube", "gewinde_ein": "M2"}),
                 (mt.system_anlegen, stern()), (mt.bedarf_speichern, {"messprogramm_nr": "MP-1"})):
        with pytest.raises(PermissionError, match="QS / Messraum"):
            f(db, j, EINR)
    assert mt.system_anlegen(db, stern(), ADM)["system_nr"] == "TS-00001"
    nr = anlegen(db)
    for f, j in ((mt.bewegen, {"exemplar_nr": nr, "status": "gesperrt"}), (mt.kalibrieren, {"exemplar_nr": nr, "messwerte": werte((1, 1.0))}),
                 (mt.wechseln, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-10", "grund": "Bruch"}),
                 (mt.exemplar_anlegen, {"system_nr": "TS-00001"})):
        with pytest.raises(PermissionError):
            f(db, j, EINR)


def test_keine_person_in_den_daten(db):
    nr = anlegen(db)
    kalibriert(db, nr)
    mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-10", "grund": "Bruch"}, QS)
    for c in ("taster_elemente", "taster_systeme", "taster_exemplare", "taster_bedarf"):
        assert "qs1" not in json.dumps(alle(db, c))


def test_browser_schreibt_nicht_direkt(db):
    with pytest.raises(ValueError, match="schreibt nur der Server"):
        db.schreiben([{"op": "set", "c": "taster_systeme", "id": "X", "d": {"system_nr": "X"}}], wer="qs1")


def test_nur_datum_heute_zaehlt_als_jetzt(db):
    """Heute kalibriert und heute gewechselt: Die Kalibrierung danach darf nicht vor dem Wechsel liegen."""
    nr = anlegen(db)
    mt.wechseln(db, {"exemplar_nr": nr, "position": 4, "element_nr": "T-ST-10", "grund": "Verschleiß"}, QS)
    heute = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    mt.kalibrieren(db, {"exemplar_nr": nr, "kalibriert_am": heute, "messwerte": werte(*[(i, 1.0) for i in range(1, 6)])}, QS)
    assert mt.kalibrierstatus(db.hole("taster_exemplare", nr)[0])["status"] == "ok"
