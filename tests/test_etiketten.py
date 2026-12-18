"""QR-Code und PDF für Etiketten (findus/server/etiketten.py, nur Standardbibliothek)."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "findus", "server"))
import etiketten  # noqa: E402


def format_bits(m):
    """Formatinformation aus der ersten Kopie lesen (Bit 0 = niedrigstes)."""
    b = [m[i][8] for i in range(6)] + [m[7][8], m[8][8], m[8][7]] + [m[8][14 - i] for i in range(9, 15)]
    return sum(1 << i for i, x in enumerate(b) if x) ^ 0x5412


@pytest.mark.parametrize("text,version", [("FINDUS:RK:00017", 1), ("FINDUS:ORT:A-03-02", 1), ("x" * 20, 2), ("x" * 150, 8)])
def test_groesse_und_format(text, version):
    m = etiketten.qr_matrix(text)
    assert len(m) == 17 + 4 * version
    f = format_bits(m)
    assert f >> 13 == 0b00                      # Fehlerkorrektur M
    assert etiketten._bch(f >> 10, 0x537, 11) == f & 0x3FF
    n = len(m)                                  # zweite Kopie gleich der ersten
    zweite = [m[8][n - 1 - i] for i in range(8)] + [m[n - 15 + i][8] for i in range(8, 15)]
    assert sum(1 << i for i, x in enumerate(zweite) if x) ^ 0x5412 == f


def test_qr_wird_gelesen():
    cv2 = pytest.importorskip("cv2")
    np = pytest.importorskip("numpy")
    det = cv2.QRCodeDetector()
    for t in ["FINDUS:RK:00017", "FINDUS:ORT:A-03-02", "FINDUS:MA:7044", "kleine buchstaben", "Z" * 60, "y" * 200]:
        m = etiketten.qr_matrix(t)
        n, s = len(m), 8
        img = np.full(((n + 8) * s, (n + 8) * s), 255, np.uint8)
        for r, z in enumerate(m):
            for c, x in enumerate(z):
                if x:
                    img[(r + 4) * s:(r + 5) * s, (c + 4) * s:(c + 5) * s] = 0
        assert det.detectAndDecode(img)[0] == t


def test_pdf_seiten_und_startposition():
    et = [etiketten.etikett_kiste(f"RK-{i:05d}") for i in range(1, 15)]
    pdf = etiketten.pdf_etiketten(et, "L4776", start=12)       # 1 auf Bogen 1, 12 auf Bogen 2, 1 auf Bogen 3
    assert pdf.startswith(b"%PDF-1.4") and pdf.rstrip().endswith(b"%%EOF") and b"/Count 3" in pdf
    with pytest.raises(ValueError):
        etiketten.pdf_etiketten(et, "L4776", start=13)
    with pytest.raises(ValueError):
        etiketten.pdf_etiketten(et, "XYZ")


def test_etikett_inhalte():
    e = etiketten.etikett_kiste("RK-00017")
    assert e["qr"] == "FINDUS:RK:00017" and e["nummer"][e["gross_ab"]:] == "017"
    assert etiketten.etikett_ort("A-03-02")["fuss"] == "Regal A · Ebene 3 · Platz 2"


def test_etikett_maschine():
    e = etiketten.etikett_maschine(" 7044 ")
    assert e["qr"] == "FINDUS:MA:7044" and e["nummer"] == "7044" and e["gross_ab"] is None
    assert etiketten.STANDARD_FORMAT["maschine"] == "L4776"
    # gleiches Etikett wie bei Kisten: lässt sich als PDF setzen
    assert etiketten.pdf_etiketten([e], "L4776").startswith(b"%PDF-1.4")
