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


def test_kopf_lesen_ohne_autor():
    k = nc.kopf(ARC)
    assert k == {"maschine_text": "EMCO HYPERTURN 7193", "maschine": "7193", "postprozessor": "EMCO_HT65_V3",
                 "artikel": "ZN999001", "teilename": "Testteil", "kundennummer": "4711", "zeichnung": "ZN999001",
                 "zeichnungsindex": "C", "erstellt": "2026-12-03", "spannung": "Spannzange 42, Anschlag 60"}
    assert "Testautor" not in json.dumps(k)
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
