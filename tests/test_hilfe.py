"""Hilfe der App: jede Ansicht hat einen Text, und die Prüfung erkennt Lücken."""
import importlib.util
import json
import os

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("hilfe_build", os.path.join(REPO, "docs", "hilfe", "build.py"))
hb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hb)


def lade():
    html = open(hb.INDEX, encoding="utf-8").read()
    return json.load(open(hb.QUELLE, encoding="utf-8")), hb.ansichten(html), html


def test_jede_ansicht_hat_hilfe():
    texte, namen, _ = lade()
    assert len(namen) >= 20 and "home" in namen and "pass" in namen
    assert hb.pruefen(texte, namen) == []


def test_fehlender_text_wird_erkannt():
    texte, namen, _ = lade()
    del texte["zoller"]
    assert any("zoller" in f for f in hb.pruefen(texte, namen))


def test_kw_statt_kpw_wird_erkannt():
    texte, namen, _ = lade()
    texte["kpw"]["tipp"] = "Jedes KW hat eine Nummer."
    assert any("KPW" in f for f in hb.pruefen(texte, namen))


def test_oberflaeche_enthaelt_knopf_und_texte():
    texte, _, html = lade()
    assert 'id="hilfe"' in html and 'id="hp"' in html
    assert html.count("/*HILFE-ANFANG*/") == 1
    assert texte["zoller"]["titel"] in html
