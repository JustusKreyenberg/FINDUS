"""Rüstfotos, Hinweise und Vorrichtungen (findus/server/fotos.py, server.py; Konzept docs/RUESTFOTOS.md)."""
import base64
import json
import os
import sys
import threading
import urllib.request
from http.server import ThreadingHTTPServer

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import fotos  # noqa: E402
import server  # noqa: E402


def jpeg(breite=4, hoehe=3, exif=True):
    """Kleines, formal gültiges JPEG: SOI, APP0, (APP1 mit GPS-Text), COM, DQT, SOF0, SOS + Daten, EOI."""
    seg = lambda m, inhalt: b"\xff" + bytes([m]) + (len(inhalt) + 2).to_bytes(2, "big") + inhalt
    teile = [b"\xff\xd8", seg(0xE0, b"JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")]
    if exif:
        teile.append(seg(0xE1, b"Exif\x00\x00GPS 53.7N 10.0E Geraet XY"))
        teile.append(seg(0xFE, b"Kommentar"))
    teile.append(seg(0xDB, b"\x00" + bytes(64)))
    teile.append(seg(0xC0, b"\x08" + hoehe.to_bytes(2, "big") + breite.to_bytes(2, "big") + b"\x01\x01\x11\x00"))
    teile.append(seg(0xDA, b"\x01\x01\x00\x00\x3f\x00") + b"\x12\x34\x56" + b"\xff\xd9")
    return b"".join(teile)


B64 = lambda b: base64.b64encode(b).decode()
EINRICHTER = {"id": "er1", "admin": False, "rollen": ["einrichter"]}
BEDIENER = {"id": "bd1", "admin": False, "rollen": ["bediener"]}


@pytest.fixture
def db(tmp_path):
    d = server.DB(f"sqlite:{tmp_path / 'findus.db'}")
    d.init()
    d.schreiben([{"op": "set", "c": "orte", "id": "WR", "d": {"art": "bereich", "name": "Werkzeugraum"}},
                 {"op": "set", "c": "orte", "id": "V-01", "d": {"art": "regal", "name": "Vorrichtungsregal", "eltern": "WR"}}],
                wer="test")
    return d


def test_jpeg_metadaten_werden_entfernt():
    b, w, h = fotos.jpeg_bereinigen(jpeg(640, 480))
    assert (w, h) == (640, 480)
    assert b"GPS" not in b and b"Kommentar" not in b and b"Exif" not in b
    assert b.startswith(b"\xff\xd8") and b.endswith(b"\xff\xd9") and b"JFIF" in b
    with pytest.raises(ValueError):
        fotos.jpeg_bereinigen(b"\x89PNG....")
    with pytest.raises(ValueError):
        fotos.jpeg_bereinigen(jpeg()[:40])


def test_foto_ablegen_und_datei(db, tmp_path):
    wo = str(tmp_path / "fotos")
    d = fotos.ablegen(db, {"artikel": "Art. 4711-a", "ag": "20", "abk": "110692", "m": "7044",
                           "tags": ["Nullpunkt/Bezug", "Aufspannung", "Aufspannung"], "notiz": "Anschlag links",
                           "bild": B64(jpeg(1600, 1200)), "vorschau": "data:image/jpeg;base64," + B64(jpeg(320, 240))}, wo)
    assert d["id"] == "F-000001" and d["artikel"] == "4711-A" and d["ag"] == "20"
    assert d["tags"] == ["Aufspannung", "Nullpunkt/Bezug"]          # feste Reihenfolge, keine Doppelten
    assert (d["breite"], d["hoehe"]) == (1600, 1200)
    assert "wer" not in d                                             # keine Person am Foto
    p = fotos.datei_pfad(db, "F-000001", wo=wo)
    assert p and open(p, "rb").read().startswith(b"\xff\xd8") and b"GPS" not in open(p, "rb").read()
    assert fotos.datei_pfad(db, "F-000001", klein=True, wo=wo).endswith("_k.jpg")
    assert fotos.datei_pfad(db, "../etc", wo=wo) is None
    assert db.hole("fotos", "F-000001")[0]["status"] == "aktiv"


def test_hinweis_ohne_foto_und_pflichtangaben(db, tmp_path):
    wo = str(tmp_path / "fotos")
    d = fotos.ablegen(db, {"artikel": "4711", "ag": "30", "notiz": "Spanndruck 30 bar"}, wo)
    assert "datei" not in d and fotos.datei_pfad(db, d["id"], wo=wo) is None
    with pytest.raises(ValueError, match="Foto oder Hinweis"):
        fotos.ablegen(db, {"artikel": "4711", "ag": "30"}, wo)
    with pytest.raises(ValueError, match="Artikel oder Vorrichtung"):
        fotos.ablegen(db, {"notiz": "x"}, wo)
    with pytest.raises(ValueError, match="Unbekannter Tag"):
        fotos.ablegen(db, {"artikel": "4711", "notiz": "x", "tags": ["Kunde"]}, wo)
    with pytest.raises(ValueError, match="kein JPEG"):
        fotos.ablegen(db, {"artikel": "4711", "bild": B64(b"GIF89a....")}, wo)


def test_fotos_schreibt_nur_der_server(db):
    with pytest.raises(ValueError, match="nur der Server"):
        db.schreiben([{"op": "set", "c": "fotos", "id": "F-999999", "d": {}}], wer="browser")


def test_pflege_rechte_hauptfoto_und_veraltet(db, tmp_path):
    wo = str(tmp_path / "fotos")
    a = fotos.ablegen(db, {"artikel": "4711", "ag": "20", "m": "7044", "bild": B64(jpeg())}, wo)
    b = fotos.ablegen(db, {"artikel": "4711", "ag": "20", "m": "7158", "bild": B64(jpeg())}, wo)
    c = fotos.ablegen(db, {"artikel": "4711", "ag": "30", "bild": B64(jpeg())}, wo)
    with pytest.raises(PermissionError):
        fotos.aendern(db, a["id"], {"haupt": True}, BEDIENER)
    fotos.aendern(db, a["id"], {"haupt": True}, EINRICHTER)
    fotos.aendern(db, c["id"], {"haupt": True}, EINRICHTER)
    fotos.aendern(db, b["id"], {"haupt": True}, EINRICHTER)       # nur ein Hauptfoto je Artikel + AG
    assert not db.hole("fotos", a["id"])[0]["haupt"] and db.hole("fotos", b["id"])[0]["haupt"]
    assert db.hole("fotos", c["id"])[0]["haupt"]                   # anderer AG bleibt
    fotos.aendern(db, b["id"], {"status": "veraltet"}, EINRICHTER)
    x = db.hole("fotos", b["id"])[0]
    assert x["status"] == "veraltet" and not x["haupt"] and x["veraltet_seit"]
    with pytest.raises(ValueError, match="veraltet"):
        fotos.aendern(db, b["id"], {"haupt": True}, EINRICHTER)
    # Reihenfolge: gleiche Maschine vor anderen, veraltete nur auf Wunsch und am Ende
    assert [f["id"] for f in fotos.fuer(db, "4711", "20", m="7044")] == [a["id"]]
    assert [f["id"] for f in fotos.fuer(db, "4711", "20", m="7044", alle=True)] == [a["id"], b["id"]]
    fotos.aendern(db, b["id"], {"status": "aktiv", "tags": ["Fertigteil"], "notiz": "neu"}, EINRICHTER)
    y = db.hole("fotos", b["id"])[0]
    assert y["status"] == "aktiv" and "veraltet_seit" not in y and y["tags"] == ["Fertigteil"]


def test_vorrichtung_anlegen_scannen_bewegen(db, tmp_path):
    d = server.vorrichtung_anlegen(db, "Art. 900123", "Spannvorrichtung OP20", "V-01", wer="test")
    assert d["kennungen"] == ["FINDUS:VR:900123"] and d["ort"] == "V-01"
    with pytest.raises(ValueError, match="gibt es schon"):
        server.vorrichtung_anlegen(db, "900123")
    with pytest.raises(LookupError):
        server.vorrichtung_anlegen(db, "900124", ort="X-99")
    with pytest.raises(ValueError, match="nur über"):
        db.schreiben([{"op": "set", "c": "vorrichtungen", "id": "1", "d": {}}], wer="browser")
    r = server.scan_aufloesen(db, "FINDUS:VR:900123")
    assert r["typ"] == "vorrichtung" and r["id"] == "900123"
    assert server.scan_aufloesen(db, "FINDUS:VR:777")["typ"] == "unbekannt"
    t = server.bewegen(db, "FINDUS:VR:900123", "FINDUS:MA:7044", wer="test")
    assert "#7044" in t["text"] and db.hole("vorrichtungen", "900123")[0]["ort"] == "7044"
    server.nummern_vergeben(db, "kiste", 1)
    with pytest.raises(ValueError, match="Ort oder an eine Maschine"):
        server.bewegen(db, "FINDUS:VR:900123", "RK-00001")
    server.kennung_zuordnen(db, "900123", "E0:04:01:00:00:00:12:34")
    assert server.scan_aufloesen(db, "E004010000001234")["typ"] == "vorrichtung"
    # Foto zur Vorrichtung mit Artikel → Verwendung wird mitgeführt
    fotos.ablegen(db, {"artikel": "4711", "ag": "20", "vorrichtung": "900123", "notiz": "Bolzen B oben"}, str(tmp_path))
    assert db.hole("vorrichtungen", "900123")[0]["verwendung"] == [{"artikel": "4711", "ag": "20"}]
    with pytest.raises(LookupError):
        fotos.ablegen(db, {"artikel": "4711", "vorrichtung": "555", "notiz": "x"}, str(tmp_path))
    pdf = server.etiketten_pdf(db, "vorrichtung", ["900123"])
    assert pdf.startswith(b"%PDF")


def test_http_hochladen_und_abrufen(db, tmp_path):
    """Über den echten HTTP-Server: hochladen (Bediener darf), Bild abrufen, pflegen nur Einrichter."""
    db.benutzer_anlegen("bd", "Bediener Test", "bediener", "geheim123")
    server.H.db, server.H.foto_ordner = db, str(tmp_path / "fotos")
    srv = ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    basis = f"http://127.0.0.1:{srv.server_port}"
    try:
        def rufe(pfad, daten=None, tok=None):
            q = urllib.request.Request(basis + pfad, data=json.dumps(daten).encode() if daten is not None else None,
                                       headers={"Content-Type": "application/json", **({"Cookie": "findus=" + tok} if tok else {})})
            try:
                with urllib.request.urlopen(q) as r:
                    return r.status, r.read(), r.headers
            except urllib.error.HTTPError as e:
                return e.code, e.read(), e.headers
        tok = db.login("bd", "geheim123")
        s, b, _ = rufe("/api/foto", {"artikel": "4711", "ag": "20", "tags": ["Aufspannung"], "bild": B64(jpeg(800, 600))}, tok)
        assert s == 200, b
        fid = json.loads(b)["id"]
        s, b, h = rufe(f"/api/foto/{fid}.jpg", tok=tok)
        assert s == 200 and b.startswith(b"\xff\xd8") and h["Content-Type"] == "image/jpeg" and "immutable" in h["Cache-Control"]
        assert rufe(f"/api/foto/{fid}.jpg")[0] == 401                        # ohne Anmeldung kein Bild
        assert rufe("/api/foto/F-123456.jpg", tok=tok)[0] == 404
        assert rufe("/api/foto/aendern", {"id": fid, "haupt": True}, tok)[0] == 403
        assert rufe("/api/foto", {"artikel": "4711"}, tok)[0] == 400
    finally:
        srv.shutdown()
