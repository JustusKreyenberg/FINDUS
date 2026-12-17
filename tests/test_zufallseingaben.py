"""Tests mit Zufallseingaben (hypothesis): Leser und Prüfungen müssen mit allem zurechtkommen, was Scanner,
Steuerungen, Zoller und Tippfinger liefern – ohne Absturz und mit festen Eigenschaften.

Bei einem Fehler zeigt hypothesis die kleinste Eingabe, die ihn auslöst; die gehört dann als Beispiel
in tests/beispiele/ oder als eigener Test dazu.
"""
import os
import re
import sys

import pytest

hyp = pytest.importorskip("hypothesis")
from hypothesis import HealthCheck, given, settings, strategies as st  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import ncprogramm as nc  # noqa: E402
import server  # noqa: E402

EINST = settings(max_examples=150, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])

# Bausteine, aus denen NC-Zeilen zusammengewürfelt werden (echte Syntax + Störungen)
NC_TEILE = st.sampled_from([
    "TOOL CALL 10079 Z S4500", 'TOOL CALL "10345" Z', "TOOL CALL Z S5000", "TOOL CALL QS3 Z", "TOOL CALL 10079.1 Z",
    'T="BOHRER_D8"', "T=10345", "T0", "T=R12", "M6", "M30", "; Kommentar T=99999", "(T12 im Kommentar)",
    "CALL PGM TNC:\\SUB\\X.H", "BEGIN PGM AJ00033 MM", "END PGM AJ00033 MM", "L X+0 Y+0 R0 FMAX", "N10", "",
    "; ARTIKEL: 4711", "; MASCHINE: DMG 7044", "; INDEX: b", "; ERSTELLDATUM: 31.12.26", "\t", "ÄÖÜß",
])
NC_TEXT = st.lists(st.one_of(NC_TEILE, st.text(max_size=30)), max_size=40).map("\n".join)
DATEI = st.sampled_from(["AJ00033.H", "AB00012.MPF", "X.SPF", "prog.i", "ohne_endung", "TEST.nc"])


@EINST
@given(NC_TEXT, DATEI)
def test_nc_lesen_stuerzt_nie_ab_und_liste_ist_stimmig(text, datei):
    g = nc.lesen(text, datei)
    assert g["steuerung"] in ("heidenhain", "heidenhain_iso", "siemens", "unbekannt")
    liste = nc.werkzeugliste(g["aufrufe"])
    feste = [a for a in g["aufrufe"] if a["art"] != "variabel"]
    assert sum(p["aufrufe"] for p in liste) == len(feste)                  # kein Aufruf geht verloren
    assert len({p["kw"] for p in liste}) == len(liste)                     # jedes Werkzeug einmal
    assert [p["pos"] for p in liste] == list(range(1, len(liste) + 1))
    assert all(a["kw"] != "0" for a in g["aufrufe"] if a["art"] == "nummer" and g["steuerung"] != "heidenhain")  # T0 = leer


@EINST
@given(NC_TEXT)
def test_pruefsumme_haengt_nicht_an_zeilenenden(text):
    """Gleiches Programm über Netzlaufwerk, Steuerung oder Editor → gleicher interner Index."""
    text = text.replace("\r", "")   # ein einzelnes \r vor \n ist kein Zeilenende-Unterschied (Fund hypothesis 17.12.2026)
    assert nc.pruefsumme(text) == nc.pruefsumme(text.replace("\n", "\r\n"))
    assert nc.pruefsumme(text) == nc.pruefsumme(text + "\n\n")
    assert nc.pruefsumme(text) == nc.pruefsumme("\n".join(z + "  " for z in text.split("\n")))


@EINST
@given(st.binary(max_size=400))
def test_nc_datei_mit_beliebigen_bytes(roh):
    nc.lesen(nc.text_aus_bytes(roh), "x.H")


HEX = st.text(alphabet="0123456789abcdefABCDEF", min_size=14, max_size=14)
TRENNER = st.sampled_from(["", ":", "-", " "])


@EINST
@given(HEX, TRENNER)
def test_chip_uid_in_jeder_schreibweise(rest, trenner):
    """NFC-App, Handscanner und Eingabe von Hand schreiben die UID verschieden – FINDUS macht daraus eine."""
    h = "E0" + rest
    roh = trenner.join(h[i:i + 2] for i in range(0, 16, 2))
    u = server._chip(roh)
    assert u == ":".join(h.upper()[i:i + 2] for i in range(0, 16, 2))
    assert server._chip(u) == u
    assert server.UID_RE.fullmatch(u)


@EINST
@given(st.text(max_size=60))
def test_kennung_norm_ist_stabil(k):
    n = server.kennung_norm(k)
    assert server.kennung_norm(n) == n                                     # zweimal normalisieren ändert nichts
    assert n == n.upper() and not re.search(r"\s", n)


@EINST
@given(st.text(max_size=300))
def test_zoller_beliebige_eingabe_gibt_meldung(tmp_path_factory, roh):
    db = _db(tmp_path_factory)
    assert isinstance(server.zoller_auswerten(db, roh), str)


ZAHL = st.one_of(st.floats(allow_nan=False, allow_infinity=False, width=32).map(lambda f: f"{f:.3f}"),
                 st.sampled_from(["", "NULL", "abc", "1,5", "-0", "1e3"]))


@EINST
@given(st.lists(st.tuples(st.sampled_from(["10067", "10068", "99999", "", "x\"y"]), ZAHL, ZAHL, ZAHL), max_size=4))
def test_zoller_ist_daten_mit_seltsamen_werten(tmp_path_factory, werkzeuge):
    """Echte Struktur, aber Werte wie NULL, Komma, leer: nie ein Absturz, nie ein Messwert, der keine Zahl ist."""
    db = _db(tmp_path_factory)
    db.schreiben([{"op": "set", "c": "exemplare", "id": "E0:04:01:00:00:00:09:01",
                   "d": {"uid": "E0:04:01:00:00:00:09:01", "kw": "10067", "messen": "offen", "aktiv": True}}], wer="t")
    teile = "".join(f'<KomplettWerkzeug Id="{kw.replace(chr(34), "")}" DuploNr="1"><EinstellSchneiden><EinstellSchneide Nr="1">'
                    f'<Laenge1 Wert="{z}"/><Quer Wert="{x}"/><Radius Wert="{r}"/></EinstellSchneide></EinstellSchneiden></KomplettWerkzeug>'
                    for kw, z, x, r in werkzeuge)
    roh = f'<EinstellSystemIstDaten><KopfDaten><Auftrag GUID=""/></KopfDaten><WerkzeugDaten>{teile}</WerkzeugDaten></EinstellSystemIstDaten>'
    assert isinstance(server.zoller_auswerten(db, roh), str)
    e = db.hole("exemplare", "E0:04:01:00:00:00:09:01")[0]
    for m in e.get("mw") or []:
        for f in ("z", "x", "r"):
            assert m.get(f) is None or isinstance(m[f], (int, float)), m


@EINST
@given(st.lists(st.tuples(st.sampled_from(["1", "2"]), st.integers(min_value=1, max_value=12)), max_size=10, unique=True),
       st.sampled_from(["1", "2"]))
def test_platzvorschlag_ist_immer_frei(tmp_path_factory, belegt, mag):
    db = _db(tmp_path_factory)
    db.schreiben([{"op": "set", "c": "exemplare", "id": f"E0:04:01:00:00:00:0{m}:{t:02d}",
                   "d": {"uid": f"E0:04:01:00:00:00:0{m}:{t:02d}", "kw": "1", "ort": "7072", "t": str(t), "magazin": m, "aktiv": True}}
                  for m, t in belegt], wer="t", intern=True)
    t = server.naechster_platz(db, "7072", mag)
    assert (mag, int(t)) not in set(belegt)


@EINST
@given(st.lists(st.fixed_dictionaries({"art": st.text(max_size=12), "menge": st.integers(min_value=1, max_value=999)}), min_size=1, max_size=5))
def test_haenel_auftrag_hat_immer_das_format(pos):
    """Hänel liest: 1. Zeile Kennung in Anführungszeichen, je Position "Nr";"+/-";Menge – Anführungszeichen im Artikel stören nicht."""
    job = server.haenel_job({"kennung": "FINDUS-00001", "pos": pos})
    zeilen = job.split("\r\n")
    assert zeilen[0] == '"FINDUS-00001"' and zeilen[-1] == ""
    for z in zeilen[1:-1]:
        assert re.fullmatch(r'"[^"]*";"[+-]";\d+', z), z


_DBS = {}


def _db(tmp_path_factory):
    """Eine leere SQLite-Datenbank je Beispiel (unter PostgreSQL: dasselbe Schema, vorher geleert)."""
    alt = _DBS.pop("letzte", None)
    if alt is not None:                       # nicht hunderte Verbindungen offen lassen (PostgreSQL)
        alt.con.close()
    pfad = tmp_path_factory.mktemp("h") / "f.db"
    d = _DBS["letzte"] = server.DB(f"sqlite:{pfad}")
    if d.pg:
        d.q("DROP SCHEMA IF EXISTS findus CASCADE")
        d.con.commit()
    d.init()
    return d
