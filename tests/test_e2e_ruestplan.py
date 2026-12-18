"""Rüstplan im Browser: Revolver im Maßstab, Seitenansicht der Station, Magazin-Skizze (Handygröße, echter Server)."""
import os

from test_e2e_einrichter import anmelden, app, seite  # noqa: F401  (Fixtures)

import ruestplan


def wz(platz, name, halter, schneide, op, al=None, **k):
    d = {"platz": str(platz), "benennung": name, "halter": halter, "schneide": schneide, "operation": op, **k}
    if al:
        d["ausspannlaenge"] = al
    return d


AGW = {"angetrieben": True, "drehzahl_max": 12000}
BLATT = {
    "datei": "RB_T.xlsx", "vorlage": "hyperturn",
    "kopf": {"artikel": "4711", "zeichnung_nr": "0815", "zeichnung_index": "B", "programm": "AU00001", "kst": "7193", "teil": "Testteil"},
    "blaetter": [
        {"art": "revolver", "kanal": "CH2", "seite": "HSP", "kopf": {}, "werkzeuge": [
            wz(1, "HSP_W", "MWLNR2525M-08W", "WNMG 080408EN-M52", "aussen schruppen", 28),
            wz(2, "HSP_V", "SVJCL 2525 M11", "VCGT 110302FN-ALU", "aussen schlichten", 35),
            wz(3, "EINSTICH", "LH224.2525.1", "S224.0200.D2", "Einstechen", 30),
            wz(5, "HSP_INNEN", "A16M-SDUCL 07", "DCGT 070204", "innen schlichten", 45),
            wz(7, "S_12", "WTO AGW 12000 1/min radial", "3472-12", "Fläche fräsen", 32, richtung="radial", **AGW),
            wz(11, "BO_D8", "Bohrhalter", "122793 8", "Bohren", 55),
            wz(12, "SONDER", "", "", "")]},
        {"art": "revolver", "kanal": "CH2", "seite": "GSP", "kopf": {}, "werkzeuge": [
            wz(13, "GSP_W", "A25-AL80-L-W08-IK", "WNMG 080408", "aussen schruppen"),
            wz(14, "GSP_D", "SDJCL 2525 K11", "DCGT 11T302", "aussen schlichten", 35),
            wz(19, "F_6", "WTO AGW 6000 1/min axial", "6992 6.000", "Fase fräsen", 25, richtung="axial", **AGW),
            wz(22, "GSP_SO", "Sauter Doppelhalter", "WNMG 080408EN-M52", "Fase drehen", 28),   # -M52 ist die Sorte, kein Gewinde
            wz(21, "M6", "WTO AGW 6000 1/min axial", "Gewindebohrer M6", "Gewinde M6", 40, richtung="axial", **AGW)]},
        {"art": "magazin", "kanal": "CH1", "seite": "", "kopf": {}, "werkzeuge": [
            wz(1, "S_12", "PG15x120", "3472-12", "Tasche fräsen", 45), wz(2, "X", "", "", "")]},
    ],
}


def test_revolver_station_magazin(seite):  # noqa: F811
    db, url, page = seite
    ruestplan.excel_uebernehmen(db, [BLATT])
    sid = "4711|B|7193|AU00001"
    page.reload()
    page.wait_for_selector(".tiles")
    page.locator('.tile[data-go="ruestplaene"]').click()
    page.locator(f'button[data-p="{sid}"]').click()
    rev = page.locator("svg.rpg")
    rev.wait_for()
    assert rev.locator("[data-rp]").count() == 24 and rev.locator(".pl.v").count() == 7 and rev.locator(".pl.g").count() == 5
    assert "NaN" not in rev.inner_html() and "undefined" not in rev.inner_html()
    bilder = os.environ.get("FINDUS_BILDER")
    if bilder:
        page.screenshot(path=f"{bilder}/revolver.png", full_page=True)
    # Erkennung aus dem Freitext: Maß an der Seitenansicht und was als „angenommen“ ausgewiesen ist
    soll = {1: ("AL 28", ""), 2: ("AL 35", ""), 3: ("AL 30", ""), 5: ("AL 45", ""), 7: ("AL 32", ""), 11: ("AL 55", ""),
            12: ("AL ?", "Schaft 25×25, Ausspannlänge 30"), 13: ("AL 80", ""),          # 80 = Ausladung im Halternamen
            14: ("AL 35", ""), 19: ("AL 25", ""), 21: ("AL 40", ""),
            22: ("AL 28", "Schaft 25×25")}
    gelesen = {1: "Drehhalter außen, Schaft 25×25, Platte W08 R0.8, AL 28", 3: "Stechhalter, Schaft 25×25, Breite 2",
               5: "Bohrstange, Stange Ø 16, Platte D07 R0.4", 7: "Fräser, Ø 12", 11: "Bohrer, Ø 8", 12: "nicht erkannt",
               13: "AL 80 (aus dem Halternamen)", 19: "Fasen/Senken, Ø 6", 21: "Gewindebohrer, Ø 6", 22: "Drehhalter außen, Platte W08"}
    for n, (al, angenommen) in soll.items():
        page.locator(f'svg.rpg [data-rp$="~{n}"]').click()
        st = page.locator(".rpst")
        st.wait_for()
        bild = st.locator("svg").text_content()
        assert f"Platz {n}" in bild and al in bild, (n, bild)
        assert "NaN" not in st.inner_html() and "undefined" not in st.inner_html()
        text = st.locator("figcaption").inner_text()
        assert (angenommen in text) if angenommen else ("Angenommen" not in text), (n, text)
        assert gelesen.get(n, "") in text, (n, text)
        if bilder:
            st.screenshot(path=f"{bilder}/station{n}.png")
    if bilder:                                          # PC-Breite und Dunkelmodus ansehen
        page.set_viewport_size({"width": 1280, "height": 1000})
        page.locator('svg.rpg [data-rp$="~14"]').click()
        page.locator("svg.rpg").scroll_into_view_if_needed()
        page.screenshot(path=f"{bilder}/pc.png")
        page.set_viewport_size({"width": 412, "height": 1000})
        page.evaluate("document.documentElement.dataset.theme='dark'")
        page.locator("svg.rpg").scroll_into_view_if_needed()
        page.screenshot(path=f"{bilder}/dunkel.png")
    page.locator('svg.rpg [data-rp$="~4"]').click()
    assert page.get_by_text("Platz 4 ist frei").is_visible() and page.locator(".rpst").count() == 0
    page.locator('.rpb[data-rp$="~magazin~1"]').click()
    sk = page.locator("figure.sk:not(.rpst)")
    sk.wait_for()
    assert "AL 45" in sk.locator("svg").text_content() and "L 165" in sk.locator("svg").text_content()
    if bilder:
        sk.screenshot(path=f"{bilder}/magazin.png")
    page.locator('.rpb[data-rp$="~magazin~2"]').click()
    assert page.get_by_text("Für eine Skizze fehlen").is_visible()
