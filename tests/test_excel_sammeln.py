import csv
import sys
from pathlib import Path

import openpyxl

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "werkzeuge"))
import excel_sammeln  # noqa: E402


def _blatt(pfad, kopf):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Rüstblatt Testkunde"
    ws["A1"] = kopf
    ws["A3"], ws["B3"], ws["C3"] = "Platz", "Werkzeug", "Ausspannung"
    ws["A4"], ws["B4"], ws["C4"] = "T1", "PCLNL 2525 CNMG 120408", 45
    ws.merge_cells("A1:C1")
    wb.properties.creator = "Jemand"
    pfad.parent.mkdir(parents=True, exist_ok=True)
    wb.save(pfad)


def test_sammeln_schwaerzt_und_entdoppelt(tmp_path):
    q = tmp_path / "quelle"
    _blatt(q / "Testkunde GmbH" / "7193" / "a.xlsx", "Kunde: TESTKUNDE GmbH, Teil 4711")
    _blatt(q / "Testkunde GmbH" / "7194" / "kopie.xlsx", "Kunde: TESTKUNDE GmbH, Teil 4711")  # gleicher Inhalt
    _blatt(q / "Andere" / "b.xlsm", "Kunde: Andere AG")
    (q / "Andere" / "~$b.xlsx").write_bytes(b"lock")
    (q / "Andere" / "notiz.pdf").write_bytes(b"%PDF")
    liste = tmp_path / "kunden.txt"
    liste.write_text("# Kunden\nTestkunde GmbH\nTestkunde\nAndere AG\nab\n", encoding="utf-8")
    z = tmp_path / "Ausgabe" / "excel"

    assert excel_sammeln.main(["--quelle", str(q), "--ziel", str(z), "--schwaerzliste", str(liste)]) == 0

    dateien = sorted(p.name for p in z.iterdir())
    assert dateien == ["RB_00001.xlsx", "RB_00002.xlsx", "index.csv"]
    idx = list(csv.DictReader(open(z / "index.csv", encoding="utf-8-sig"), delimiter=";"))
    assert len(idx) == 3 and idx[2]["duplikat_von"] == "RB_00002"
    zu = tmp_path / "Ausgabe" / "excel_zuordnung_NICHT_WEITERGEBEN.csv"
    assert zu.exists() and "Testkunde GmbH" in zu.read_text(encoding="utf-8-sig")

    alles = ""
    for f in ("RB_00001.xlsx", "RB_00002.xlsx"):
        wb = openpyxl.load_workbook(z / f)
        assert wb.properties.creator in ("", None)
        for ws in wb.worksheets:
            alles += ws.title
            assert "A1:C1" in [str(r) for r in ws.merged_cells.ranges]
            for row in ws.iter_rows(values_only=True):
                alles += " ".join(str(v) for v in row if v is not None)
    assert "testkunde" not in alles.lower() and "Andere AG" not in alles
    assert "[GESCHWÄRZT]" in alles and "CNMG 120408" in alles
    assert "Teil 4711" in alles  # kurze Begriffe (<3 Zeichen) werden nicht geschwärzt


def test_ziel_im_quellordner_verboten(tmp_path):
    q = tmp_path / "q"
    q.mkdir()
    try:
        excel_sammeln.main(["--quelle", str(q), "--ziel", str(q / "aus")])
    except SystemExit as e:
        assert "Quellordner" in str(e)
    else:
        raise AssertionError
