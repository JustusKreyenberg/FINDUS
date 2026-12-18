"""Excel-Rüstblätter EMCO lesen (werkzeuge/ruestblatt_excel_lesen.py, docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md)."""
import json
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "werkzeuge"))
import ruestblatt_excel_lesen as R  # noqa: E402


def _kopf(ws, titel):
    ws["A1"], ws["C1"], ws["G1"], ws["I1"], ws["M1"] = "Teilename:", "Geheimes Teil", "Zeichnungsnr./Index:", "0815/B", titel
    ws["A2"], ws["C2"], ws["G2"], ws["I2"], ws["M2"], ws["O2"] = "Artikelnummer:", 4711, "PGM.:", "4711_RST1", "Spanndruck:", "22 bar"
    ws["A3"], ws["C3"], ws["G3"], ws["I3"] = "Kunde:", "Muster AG", "Maschine/Laufzeit:", "#7158/ 7:00 min"
    ws["A4"], ws["C4"], ws["G4"], ws["I4"] = "Rohteil:", "Ø70 x 95", "Autor/Datum:", "XY / 27.08.2024"
    ws["T3"], ws["V3"], ws["X3"] = "Name", "Datum", "Beschreibung"
    ws["T4"], ws["V4"], ws["X4"] = "XY", "06.08.2026", "Platte getauscht"
    for c, t in zip("ABDGJMPR", ["WKZ PL.", "Benennung", "Bezeichnung\n(Halter)", "Werkzeuge\n(Platten)", "Operation",
                                "Sonstiges", "Bemerkung", "Standzeit"]):
        ws[f"{c}5"] = t


def test_duoturn_blatt_lesen(tmp_path):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "CH2 - Gegenspindel"
    _kopf(ws, "CH2 – Gegenspindel")
    ws.append([14, "S_3", None, "WTO AGW 6000 1/min axial", None, None, "3472-3", None, None, "Kreistasche fräsen",
               None, None, "Ausspannlänge = 21mm", None, None, "Spannzange", None, "300"])
    ws.append([15])
    ws2 = wb.create_sheet("CH1 - Hauptspindel")
    _kopf(ws2, "CH1 – Hauptspindel")
    ws2.append([2, "HSP-D", None, "SDJCL 2525 K11", None, None, "DCGT 11T304", None, None, "Schlichten", None, None, "AL 28mm"])
    ws2["M20"], ws2["A22"], ws2["E22"], ws2["G22"] = "Portal", "3er Fähnchen", "Backen:", "Stangenbacken"
    wb.create_sheet("Zoller")["A1"] = "Werkzeug"
    p = tmp_path / "q" / "RB_00001.xlsx"
    p.parent.mkdir()
    wb.save(p)

    assert R.main(["--quelle", str(p.parent), "--ziel", str(tmp_path / "aus")]) == 0
    d = json.loads((tmp_path / "aus" / "ruestblaetter.json").read_text(encoding="utf-8"))[0]
    alles = json.dumps(d, ensure_ascii=False)
    assert "Muster AG" not in alles                                    # Kunde nie
    assert d["kopf"]["teil"] == "Geheimes Teil" and d["kopf"]["autor"] == "XY / 27.08.2024"   # interne Daten bleiben
    assert d["vorlage"] == "duoturn" and d["kopf"]["kst"] == "7158" and d["kopf"]["laufzeit"] == "7:00 min"
    assert (d["kopf"]["zeichnung_nr"], d["kopf"]["zeichnung_index"]) == ("0815", "B")
    g = d["blaetter"][0]
    assert (g["art"], g["kanal"], g["seite"]) == ("revolver", "CH2", "GSP") and g["kopf"]["spanndruck"] == "22 bar"
    w = g["werkzeuge"]
    assert len(w) == 1 and w[0]["benennung"] == "S_3" and w[0]["ausspannlaenge"] == 21.0
    assert w[0]["angetrieben"] and w[0]["drehzahl_max"] == 6000 and w[0]["richtung"] == "axial"
    assert w[0]["standzeit_wert"] == 300 and w[0]["standzeit_einheit"] == "Stk"
    h = d["blaetter"][1]
    assert h["werkzeuge"][0]["ausspannlaenge"] == 28.0 and h["portal"]["rohteil"]["backen"] == "Stangenbacken"
    assert {"datum": "06.08.2026", "beschreibung": "Platte getauscht", "kuerzel": "XY"} in d["aenderungen"]
    assert "werkzeuge.csv" in [f.name for f in (tmp_path / "aus").iterdir()]
    assert R.main(["--quelle", str(p.parent), "--ziel", str(tmp_path / "streng"), "--streng"]) == 0
    alles = (tmp_path / "streng" / "ruestblaetter.json").read_text(encoding="utf-8")
    assert "Geheimes Teil" not in alles and "XY" not in alles and "27.08.2024" in alles
