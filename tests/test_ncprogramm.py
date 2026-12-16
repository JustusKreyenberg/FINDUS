"""NC-Programme ablegen: Werkzeugliste aus den Werkzeugaufrufen, Prüfbericht, interner Index je Maschine."""
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import datenqualitaet as dq  # noqa: E402
import ncprogramm as nc  # noqa: E402
import server  # noqa: E402

HH = """0  BEGIN PGM AJ00033 MM
1  BLK FORM 0.1 Z X+0 Y+0 Z-40
2  TOOL CALL 10079 Z S4500 F800 ; Planfraeser
3  L Z+100 R0 FMAX M3
4  TOOL CALL Z S5000 ; nur Drehzahl
5  TOOL CALL "10345" Z S8000
6  CALL PGM TNC:\\SUB\\TASCHE.H
7  TOOL CALL 10079.1 Z S4500
8  TOOL CALL 12 Z S3000
9  TOOL CALL QS3 Z
10 END PGM AJ00033 MM
"""

SIEMENS = """; Programm AB00012
N10 T="10079" ; Fraeser
N20 M6
N30 T=10345 M6
N40 T0
N50 TRANS X0 Y0
N60 T="BOHRER_D8" M6
N70 M30
"""


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([
        {"op": "set", "c": "kpw", "id": "10079", "d": {"kw": "10079", "mess": [{"z": 100}]}},
        {"op": "set", "c": "kpw", "id": "10345", "d": {"kw": "10345"}},
        {"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:00:01", "d": {"uid": "x", "kw": "10079", "aktiv": True}},
    ], wer="test")
    return d


def test_heidenhain_werkzeugaufrufe():
    g = nc.lesen(HH, "AJ00033.H")
    assert g["steuerung"] == "heidenhain" and g["nr"] == "AJ00033"
    assert [(a["kw"], a["art"]) for a in g["aufrufe"]] == [
        ("10079", "nummer"), ("10345", "nummer"), ("10079", "nummer"), ("12", "nummer"), (None, "variabel")]
    assert g["aufrufe"][2]["index"] == 1                          # Index-Werkzeug 10079.1 gehört zu KPW 10079
    assert g["unterprogramme"] == ["TNC:\\SUB\\TASCHE.H"]
    wl = nc.werkzeugliste(g["aufrufe"])
    assert [(p["pos"], p["kw"], p["aufrufe"]) for p in wl] == [(1, "10079", 2), (2, "10345", 1), (3, "12", 1)]


def test_siemens_werkzeugaufrufe():
    g = nc.lesen(SIEMENS, "AB00012.MPF")
    assert g["steuerung"] == "siemens" and g["nr"] == "AB00012"
    assert [(a["kw"], a["art"]) for a in g["aufrufe"]] == [("10079", "nummer"), ("10345", "nummer"), ("BOHRER_D8", "name")]


def test_pruefsumme_ignoriert_zeilenenden():
    assert nc.pruefsumme("A\r\nB  \r\n\r\n") == nc.pruefsumme("A\nB\n")
    assert nc.pruefsumme("A\nB\n") != nc.pruefsumme("A\nC\n")


def test_pruefsumme_doppelt_umgewandelte_zeilenenden():
    """Befund Zufallstest 16.12.2026: "\r\n" ein zweites Mal umgewandelt ergibt "\r\r\n" – das bleibt ein Zeilenende."""
    text = "\r\nTOOL CALL 10079 Z S4500"
    assert nc.pruefsumme(text) == nc.pruefsumme(text.replace("\n", "\r\n"))
    assert nc.pruefsumme("A\r\r\nB\r\r\n") == nc.pruefsumme("A\nB\n")
    assert nc.pruefsumme("A\rB\r") == nc.pruefsumme("A\nB\n")
    assert nc.pruefsumme("A\r  \nB") == nc.pruefsumme("A\nB")         # Leerzeichen zwischen CR und LF


def test_pruefbericht(db):
    r = nc.ablegen(db, HH, "AJ00033.H")
    b = {x["text"] for x in r["stand"]["befunde"]}
    assert "KPW 10345: kein Exemplar aufgebaut – Werkzeugraum muss montieren" in b
    assert "KPW 10345: keine Messvorgabe für den Zoller" in b
    assert any("T12 ist keine KPW-ID" in x for x in b)
    assert any("über Variable" in x for x in b)
    assert any("Unterprogramme" in x for x in b)
    assert not any("10079" in x for x in b)                       # bekannt, mit Exemplar und Messvorgabe


def test_index_je_maschine(db):
    r1 = nc.ablegen(db, HH, "AJ00033.H")
    assert (r1["index"], r1["neu"], r1["stand"]["quelle"]) == (1, True, "programmierer")
    assert nc.ablegen(db, HH.replace("\n", "\r\n"), "AJ00033.H")["neu"] is False     # gleicher Inhalt: kein neuer Index
    nc.uebertragen(db, "AJ00033", "7044")
    nc.uebertragen(db, "AJ00033", "7137")
    # an 7044 optimiert (Vorschub geändert, ein Werkzeug weniger) und zurückgesichert
    optimiert = HH.replace("F800", "F950").replace('5  TOOL CALL "10345" Z S8000\n', "")
    r2 = nc.ablegen(db, optimiert, "AJ00033.H", maschine="7044")
    assert (r2["index"], r2["stand"]["basis"], r2["stand"]["maschine"]) == (2, 1, "7044")
    assert r2["stand"]["aenderung"] == {"dazu": [], "weg": ["10345"]}
    assert any("noch nicht an 7137" in m for m in r2["meldungen"])
    jm = r2["maschinen"]
    assert jm["7044"]["aktuell"] and not jm["7137"]["aktuell"]
    assert jm["7137"]["text"] == "Index 1, neuester ist 2 (optimiert an 7044)"
    # derselbe optimierte Stand wird an 7137 eingespielt → kein neuer Index, 7137 steht auf 2
    r3 = nc.ablegen(db, optimiert, "AJ00033.H", maschine="7137")
    assert (r3["index"], r3["neu"]) == (2, False) and r3["maschinen"]["7137"]["aktuell"]
    # neue Fassung vom Programmierer nach einer Optimierung an der Maschine → Rückfrage
    r4 = nc.ablegen(db, optimiert + "; neu\n", "AJ00033.H")
    assert r4["index"] == 3 and any("an Maschine 7137 optimiert" in m or "an Maschine 7044 optimiert" in m for m in r4["meldungen"])


def test_ohne_nummer_und_falsche_maschine(db):
    with pytest.raises(ValueError):
        nc.ablegen(db, HH.replace("AJ00033", "TEST"), "test.h")
    assert nc.ablegen(db, HH.replace("AJ00033", "TEST"), "test.h", nr="aj00034")["nr"] == "AJ00034"
    with pytest.raises(ValueError):
        nc.ablegen(db, HH, "AJ00033.H", maschine="DMG 1")


def test_browser_darf_ncprogramme_nicht_schreiben(db):
    with pytest.raises(ValueError):
        db.schreiben([{"op": "set", "c": "ncprogramme", "id": "AJ00033", "d": {"staende": []}}], wer="x")


def test_werkzeugliste_aus_findus_wenn_wintool_fehlt(db):
    nc.ablegen(db, HH, "AJ00033.H")
    wl = db.werkzeugliste("AJ00033")
    assert wl["quelle"] == "findus" and wl["index"] == 1 and [p["kw"] for p in wl["pos"]] == ["10079", "10345", "12"]
    db.schreiben([{"op": "set", "c": "werkzeuglisten", "id": "1", "d": {"id": "1", "ident": "AJ00033", "pos": [{"t": 10079, "kw": "10079"}]}}], wer="t")
    assert db.werkzeugliste("AJ00033").get("quelle") is None                         # Parallellauf: WinTool zuerst


def test_regeln(db):
    db.schreiben([{"op": "set", "c": "werkzeuglisten", "id": "1", "d": {"id": "1", "ident": "AJ00033", "pos": [{"t": 10079, "kw": "10079"}]}}], wer="t")
    nc.ablegen(db, HH, "AJ00033.H")
    nc.uebertragen(db, "AJ00033", "7137")
    nc.ablegen(db, HH.replace("F800", "F900"), "AJ00033.H", maschine="7044")
    offen = dq.pruefen(db)
    assert offen.get("DQ21") == 1 and offen.get("DQ22") == 1 and offen.get("DQ23") == 1 and "DQ20" not in offen
    nc.ablegen(db, HH.replace("10345", "19999"), "AJ00033.H")
    assert dq.pruefen(db).get("DQ20") == 1


def test_ordner_liest_nur(db, tmp_path):
    o = tmp_path / "nc"
    (o / "sub").mkdir(parents=True)
    (o / "AJ00033.H").write_text(HH)
    (o / "sub" / "AB00012.MPF").write_bytes(SIEMENS.encode("cp1252"))
    (o / "liesmich.pdf").write_text("x")
    assert nc.ordner_lesen(db, str(o)) == {"neu": 2, "unveraendert": 0, "fehler": []}
    assert nc.ordner_lesen(db, str(o)) == {"neu": 0, "unveraendert": 2, "fehler": []}
    assert sorted(os.listdir(o)) == ["AJ00033.H", "liesmich.pdf", "sub"]


def test_kommandozeile_lesen(tmp_path, capsys):
    p = tmp_path / "AJ00033.H"
    p.write_text(HH)
    nc.main(["lesen", str(p)])
    out = json.loads(capsys.readouterr().out)
    assert out["nr"] == "AJ00033" and len(out["werkzeuge"]) == 3


def test_api_rechte_und_ablauf(tmp_path, monkeypatch):
    import threading
    from http.server import ThreadingHTTPServer
    from test_server import Client
    d = server.DB(f"sqlite:{tmp_path / 'f.db'}")
    d.init()
    for k, rolle in (("pg", "programmierer"), ("er", "einrichter"), ("wr", "werkzeugraum")):
        d.benutzer_anlegen(k, f"Test {rolle}", rolle, "geheim-" + k)
    monkeypatch.setattr(server.H, "db", d)
    monkeypatch.setattr(server.H, "log_message", lambda *a: None)
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=httpd.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
    port = httpd.server_address[1]
    try:
        def an(k):
            c = Client(port)
            assert c.anmelden(k, "geheim-" + k)[0] == 200
            return c
        pg, er, wr = an("pg"), an("er"), an("wr")
        roh = HH.encode("cp1252")
        assert wr.post("/api/ncprogramm/ablegen?datei=AJ00033.H", roh=roh)[0] == 403
        assert er.post("/api/ncprogramm/ablegen?datei=AJ00033.H", roh=roh)[0] == 403      # neue Fassung nur Programmierer
        s, r = pg.post("/api/ncprogramm/ablegen?datei=AJ00033.H", roh=roh)
        assert s == 200 and r["index"] == 1
        assert pg.post("/api/ncprogramm/uebertragen", {"nr": "AJ00033", "maschine": "7137"})[0] == 200
        s, r = er.post("/api/ncprogramm/ablegen?datei=AJ00033.H&maschine=7044", roh=roh.replace(b"F800", b"F900"))
        assert s == 200 and r["index"] == 2
        s, r = wr.get("/api/ncprogramm?nr=aj00033")
        assert s == 200 and r["je_maschine"]["7137"]["aktuell"] is False and r["aktuell"] == 2
        assert wr.get("/api/ncprogramm?nr=XX99999")[0] == 404
        assert pg.post("/api/ncprogramm/ablegen?datei=x.h", roh=b"TOOL CALL 1 Z")[0] == 400
    finally:
        httpd.shutdown()
        httpd.server_close()


# ------------------------------------------------------------------ Programmkopf (15.12.2026)
ARC = """%_N_1_MAIN_MPF
;$PATH=/_N_WKS_DIR/_N_X_WPD
; MASCHINE: EMCO HYPERTURN 7193
; POSTPROZESSOR: EMCO_HT65_V3
; ARTIKELNUMMER: ZN999001
; TEILENAME: Testteil
; KUNDENNUMMER: 4711
; ZEICHNUNGSNUMMER: ZN999001
; ZEICHNUNGSINDEX: c
; AUTOR/ERSTELLDATUM: Testautor / 03.12.26
; SPANNUNG: Spannzange 42, Anschlag 60
N10 T="10079"
N20 M6
N30 M30
"""


def test_kopf_lesen_mit_autor():
    k = nc.kopf(ARC)
    assert k == {"maschine_text": "EMCO HYPERTURN 7193", "maschine": "7193", "postprozessor": "EMCO_HT65_V3",
                 "artikel": "ZN999001", "teilename": "Testteil", "kundennummer": "4711", "zeichnung": "ZN999001",
                 "zeichnungsindex": "C", "erstellt": "2026-12-03", "autor": "Testautor",
                 "spannung": "Spannzange 42, Anschlag 60"}   # Autor gespeichert (Entscheidung Anwender 16.12.2026)
    assert nc.kopf(HH) == {}                       # Heidenhain ohne Kopf
    # Kommentare der Arbeitsgänge weiter hinten zählen nicht
    assert nc.kopf("\n" * 300 + "; ARTIKELNUMMER: X1\n") == {}


def test_kopf_abgleich_mit_auftrag(db):
    a = {"abk": "500", "ag": "10", "m": "7193", "artikel": "ZN999001", "nc": "AU00001"}
    k = nc.kopf(ARC)
    assert nc.kopf_abgleich(k, a) == []
    assert nc.kopf_abgleich(k, dict(a, zeichnungsindex="D"))[0]["text"].endswith("verlangt Index D")
    b = nc.kopf_abgleich(k, dict(a, artikel="ZN999002", m="7194"))
    assert [x["schwere"] for x in b] == ["fehler", "warnung"]
    assert nc.kopf_abgleich({}, a) == []          # ohne Kopf keine Behauptung
    # beim Ablegen: Befund im Prüfbericht, Kopf am Stand und am Programm, Regel DQ24
    db.schreiben([{"op": "set", "c": "auftraege", "id": "500-10", "d": dict(a, artikel="ZN999002")}], wer="t")
    r = nc.ablegen(db, ARC, "AU00001.MPF")
    assert r["stand"]["kopf"]["zeichnungsindex"] == "C" and db.hole("ncprogramme", "AU00001")[0]["kopf"]["artikel"] == "ZN999001"
    assert any(b.get("kopf") and "Artikel ZN999001" in b["text"] for b in r["stand"]["befunde"])
    dq.pruefen(db)
    assert any(x[0] == "DQ24" for x in db.q("SELECT regel FROM {T}befund WHERE erledigt IS NULL", all=True))
    # neue Fassung mit anderem Zeichnungsindex wird gemeldet
    r2 = nc.ablegen(db, ARC.replace("INDEX: c", "INDEX: D"), "AU00001.MPF")
    assert "Zeichnungsindex C → D" in r2["meldungen"]


# ------------------------------------------------------------------ Kopf im Klammerformat (16.12.2026)
# Anonymisiert nach echten Programmen der DMU 50 eVo (iTNC 530) und einer Hermle (TNC 640):
# Artikel, Teilename, Kunde und Autor sind ersetzt.
HH_DMU = """1 BEGIN PGM 31 MM
2 ; (ARTIKELNUMMER)(ZN999003)
3 ; (TEILENAME)(Testteil Oben)
4 ; (KUNDENNUMMER)(---)
5 ; (ZEICHNUNGSNUMMER)(ZN999003)
6 ; (ZEICHNUNGSINDEX)(-)
7 ; (AUTOR/ERSTELLDATUM)(ABCD / 28-NOV-2024 - 10:17:13)
8 ; (SPANNUNG)(2/2)
9 ; (AENDERUNG)(---)
10 ;Welche Maschine: DMU50EVO-BEST 7044/7046
11 ;Kunde: XXXXXXXX
12 ;Einrichter/Datum: XXXX / TT.MM.JJJJ
13 ;--> 10107 - Artnr:MK-D63 / SL min.=18mm / AL min.=50mm / Zz=5
14 CALL PGM TNC:\\WORK\\BEST.H
15 ;VFSTART;(BITTE NICHT LOESCHEN)
16 * --> MK-D63 ID:10107
17 TOOL CALL "10107" Z S12000
18 TOOL DEF "10647"
19 TOOL CALL "10647" Z S16000
20 TOOL CALL  Z S5000
21 TOOL CALL  Z DR-1.75 ;SCHNITT D= 2.5
22 ;VFENDE;(BITTE NICHT LOESCHEN)
23 LBL 156 ; WZ Status
24 TOOL CALL 0 Z
25 LBL 0
26 END PGM AC00154 MM
"""

HH_HERMLE = """0 BEGIN PGM AB00999 MM
1 ; (ARTIKELNUMMER)(ZN999004)
2 ; (TEILENAME)(Testteil unten 2.x/3.x )
3 ; (KUNDENNUMMER)(11)
4 ; (ZEICHNUNGSNUMMER)(ZN999004_018A)
5 ; (ZEICHNUNGSINDEX)()
6 ; (AUTOR/ERSTELLDATUM)(WXYZ / 15-SEP-2025 - 13:00:22)
7 ; (SPANNUNG)(1/2)
8 ; WELCHE MASCHINE: Hermle C250
9 ;VFSTART;(BITTE NICHT LOESCHEN)
10 TOOL CALL "10401" Z S12000
11 TOOL CALL "11138" Z S10004
12 ;VFENDE;(BITTE NICHT LOESCHEN)
13 M30 M31
14 END PGM AB00999 MM
"""


def test_kopf_klammerformat_dmu():
    k = nc.kopf(HH_DMU)
    assert k == {"artikel": "ZN999003", "teilename": "Testteil Oben", "zeichnung": "ZN999003",   # „-“/„---“ = leer
                 "erstellt": "2024-11-28", "autor": "ABCD", "spannung": "2/2",
                 "maschine_text": "DMU50EVO-BEST 7044/7046", "maschine": "7044", "maschinen": ["7044", "7046"]}
    assert "XXXX" not in json.dumps(k)            # „Kunde:“ und „Einrichter/Datum:“ sind keine Kopffelder


def test_kopf_klammerformat_hermle():
    k = nc.kopf(HH_HERMLE)
    assert k["artikel"] == "ZN999004" and k["erstellt"] == "2025-09-15" and k["spannung"] == "1/2"
    assert k["maschine_text"] == "Hermle C250" and "maschine" not in k     # keine Kostenstelle im Kopf
    assert "zeichnungsindex" not in k                                        # „()“ = leer, nichts behaupten
    assert k["autor"] == "WXYZ"
    # ohne Kostenstelle keine Maschinen-Warnung
    assert nc.kopf_abgleich(k, {"abk": "1", "ag": "10", "m": "7246", "artikel": "ZN999004"}) == []


def test_kopf_mehrere_maschinen_abgleich():
    k = nc.kopf(HH_DMU)
    a = {"abk": "1", "ag": "10", "artikel": "ZN999003"}
    assert nc.kopf_abgleich(k, dict(a, m="7044")) == []
    assert nc.kopf_abgleich(k, dict(a, m="7046")) == []                       # zweite Maschine im Kopf passt auch
    b = nc.kopf_abgleich(k, dict(a, m="7137"))
    assert b[0]["schwere"] == "warnung" and "#7044/#7046" in b[0]["text"]


def test_heidenhain_tool_call_0_und_ohne_nummer():
    g = nc.lesen(HH_DMU, "AC00154.H")
    assert [w["kw"] for w in nc.werkzeugliste(g["aufrufe"])] == ["10107", "10647"]   # TOOL CALL 0 Z zählt nicht
    assert g["nr"] == "AC00154" and g["unterprogramme"] == ["TNC:\\WORK\\BEST.H"]
    g2 = nc.lesen(HH_HERMLE, "AB00999.H")
    assert g2["nr"] == "AB00999" and [w["kw"] for w in nc.werkzeugliste(g2["aufrufe"])] == ["10401", "11138"]


# ------------------------------------------------------------------ kinematische Gruppe (16.12.2026)
def test_gruppe_abgleich():
    a = {"abk": "1", "ag": "10", "m": "7246", "kin_gruppe": "AB"}
    assert nc.gruppe("AB00772") == "AB" and nc.gruppe("") == ""
    assert nc.gruppe_abgleich("AB00772", a) == []                       # gleiche Gruppe: 1:1 übertragbar
    b = nc.gruppe_abgleich("AC00154", a)
    assert b[0]["schwere"] == "warnung" and "Gruppe AC" in b[0]["text"] and "(Gruppe AB)" in b[0]["text"]
    # MillTap (AR) / DMP (AE): ähnlich genug, nur Hinweis
    assert nc.gruppe_abgleich("AR00001", dict(a, kin_gruppe="AE"))[0]["schwere"] == "hinweis"
    assert nc.gruppe_abgleich("AE00001", dict(a, kin_gruppe="AR"))[0]["schwere"] == "hinweis"
    assert nc.gruppe_abgleich("AC00154", dict(a, kin_gruppe="")) == []  # ohne Gruppe am Auftrag nichts behaupten
    # mit Gruppe am Auftrag entscheidet die Gruppe, nicht die Kostenstelle im Kopf
    k = nc.kopf(HH_DMU)
    assert nc.kopf_abgleich(k, {"abk": "1", "ag": "10", "m": "7137", "artikel": "ZN999003", "kin_gruppe": "AC"}) == []
    assert nc.kopf_abgleich(k, {"abk": "1", "ag": "10", "m": "7137", "artikel": "ZN999003"})[0]["schwere"] == "warnung"


def test_dq25_kinematische_gruppe(db):
    db.schreiben([{"op": "set", "c": "auftraege", "id": "700-10",
                   "d": {"abk": "700", "ag": "10", "m": "7246", "nc": "AC00154", "kin_gruppe": "AB"}},
                  {"op": "set", "c": "auftraege", "id": "701-10",
                   "d": {"abk": "701", "ag": "10", "m": "7247", "nc": "AB00999", "kin_gruppe": "AB"}},
                  {"op": "set", "c": "auftraege", "id": "702-10",                     # ähnliche Gruppe: kein Befund
                   "d": {"abk": "702", "ag": "10", "m": "7087", "nc": "AR00001", "kin_gruppe": "AE"}}], wer="t")
    dq.pruefen(db)
    ids = [x[0] for x in db.q("SELECT id FROM {T}befund WHERE regel='DQ25' AND erledigt IS NULL", all=True)]
    assert ids == ["700-10"]
    # Prüfbericht beim Ablegen nennt den Gruppenfehler auch
    r = nc.ablegen(db, HH_DMU, "AC00154.H")
    assert any("nicht 1:1 übertragbar" in b["text"] for b in r["stand"]["befunde"])
