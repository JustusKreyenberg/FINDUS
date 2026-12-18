# -*- coding: utf-8 -*-
"""
Etiketten für Rüstkisten und Fächer: QR-Code + PDF, nur Standardbibliothek.

QR-Code nach ISO/IEC 18004, Fehlerkorrektur M, Version 1–10, Modus alphanumerisch (Großbuchstaben,
Ziffern, Leerzeichen und $%*+-./:) oder Byte. Inhalt der FINDUS-Codes: FINDUS:RK:00017, FINDUS:ORT:A-03-02.

PDF: A4-Bögen von Avery Zweckform (Laser). Die Ränder entsprechen den Standardmaßen der Bögen.
Vor dem ersten Druck einmal auf Normalpapier drucken und gegen den Bogen halten.
"""
import re

# ------------------------------------------------------------------ QR-Code
_ALNUM = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ $%*+-./:"
# Version → (EC-Bytes je Block, [(Anzahl Blöcke, Datenbytes je Block), …]) für Stufe M
_BLOECKE = {1: (10, [(1, 16)]), 2: (16, [(1, 28)]), 3: (26, [(1, 44)]), 4: (18, [(2, 32)]),
            5: (24, [(2, 43)]), 6: (16, [(4, 27)]), 7: (18, [(4, 31)]), 8: (22, [(2, 38), (2, 39)]),
            9: (22, [(3, 36), (2, 37)]), 10: (26, [(4, 43), (1, 44)])}
_AUSRICHT = {1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
             7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50]}
_REST = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}

# Galois-Feld GF(256), Polynom 0x11D
_EXP, _LOG = [0] * 512, [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gmul(a, b):
    return 0 if a == 0 or b == 0 else _EXP[_LOG[a] + _LOG[b]]


def _rs(daten, n):
    """Reed-Solomon: n Korrekturbytes zu den Datenbytes."""
    gen = [1]
    for i in range(n):
        neu = [0] * (len(gen) + 1)
        for j, g in enumerate(gen):
            neu[j] ^= g
            neu[j + 1] ^= _gmul(g, _EXP[i])
        gen = neu
    rest = list(daten) + [0] * n
    for i in range(len(daten)):
        f = rest[i]
        if f:
            for j in range(1, len(gen)):
                rest[i + j] ^= _gmul(gen[j], f)
    return rest[len(daten):]


def _bits_rein(text, version):
    alnum = all(c in _ALNUM for c in text)
    bits = []

    def add(wert, n):
        bits.extend((wert >> (n - 1 - i)) & 1 for i in range(n))

    if alnum:
        add(0b0010, 4)
        add(len(text), 9 if version < 10 else 11)
        for i in range(0, len(text) - 1, 2):
            add(_ALNUM.index(text[i]) * 45 + _ALNUM.index(text[i + 1]), 11)
        if len(text) % 2:
            add(_ALNUM.index(text[-1]), 6)
    else:
        roh = text.encode("utf-8")
        add(0b0100, 4)
        add(len(roh), 8 if version < 10 else 16)
        for b in roh:
            add(b, 8)
    return bits


def _kapazitaet(version):
    return sum(a * d for a, d in _BLOECKE[version][1])


def _codewoerter(text):
    for v in range(1, 11):
        bits = _bits_rein(text, v)
        cap = _kapazitaet(v) * 8
        if len(bits) <= cap:
            break
    else:
        raise ValueError(f"Text zu lang für einen QR-Code bis Version 10: {text!r}")
    bits += [0] * min(4, cap - len(bits))
    bits += [0] * (-len(bits) % 8)
    daten = [int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8)]
    fuell = [0xEC, 0x11]
    while len(daten) < cap // 8:
        daten.append(fuell[(len(daten) - len(bits) // 8) % 2])
    ec, gruppen = _BLOECKE[v]
    bloecke, pos = [], 0
    for anzahl, n in gruppen:
        for _ in range(anzahl):
            bloecke.append(daten[pos:pos + n])
            pos += n
    ecb = [_rs(b, ec) for b in bloecke]
    aus = []
    for i in range(max(len(b) for b in bloecke)):
        aus += [b[i] for b in bloecke if i < len(b)]
    for i in range(ec):
        aus += [b[i] for b in ecb]
    return v, aus


def _bch(wert, gen, bits_gen):
    w = wert << (bits_gen - 1)
    while w.bit_length() >= bits_gen:
        w ^= gen << (w.bit_length() - bits_gen)
    return w


_MASKEN = [lambda r, c: (r + c) % 2 == 0, lambda r, c: r % 2 == 0, lambda r, c: c % 3 == 0,
           lambda r, c: (r + c) % 3 == 0, lambda r, c: (r // 2 + c // 3) % 2 == 0,
           lambda r, c: (r * c) % 2 + (r * c) % 3 == 0, lambda r, c: ((r * c) % 2 + (r * c) % 3) % 2 == 0,
           lambda r, c: ((r + c) % 2 + (r * c) % 3) % 2 == 0]


def _grundmuster(v):
    n = 17 + 4 * v
    m = [[None] * n for _ in range(n)]

    def finder(r0, c0):
        for r in range(-1, 8):
            for c in range(-1, 8):
                rr, cc = r0 + r, c0 + c
                if 0 <= rr < n and 0 <= cc < n:
                    innen = 0 <= r <= 6 and 0 <= c <= 6
                    m[rr][cc] = innen and (r in (0, 6) or c in (0, 6) or (2 <= r <= 4 and 2 <= c <= 4))

    finder(0, 0)
    finder(0, n - 7)
    finder(n - 7, 0)
    for i in range(8, n - 8):
        m[6][i] = m[i][6] = i % 2 == 0
    pos = _AUSRICHT[v]
    for r in pos:
        for c in pos:
            if (r, c) in ((pos[0], pos[0]), (pos[0], pos[-1]), (pos[-1], pos[0])):
                continue  # Ecken liegen im Suchmuster
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    m[r + dr][c + dc] = max(abs(dr), abs(dc)) != 1
    m[n - 8][8] = True  # dunkles Modul
    # Format- und Versionsbereiche reservieren
    for i in range(9):
        if m[8][i] is None:
            m[8][i] = False
        if m[i][8] is None:
            m[i][8] = False
    for i in range(8):
        if m[8][n - 1 - i] is None:
            m[8][n - 1 - i] = False
        if m[n - 1 - i][8] is None:
            m[n - 1 - i][8] = False
    if v >= 7:
        for i in range(6):
            for j in range(3):
                m[i][n - 11 + j] = False
                m[n - 11 + j][i] = False
    return m


def _format_setzen(m, maske):
    n = len(m)
    f = (0b00 << 3) | maske                       # Stufe M = 00
    f = ((f << 10) | _bch(f, 0x537, 11)) ^ 0x5412
    b = [(f >> i) & 1 == 1 for i in range(15)]  # b[0] = niedrigstes Bit
    for i in range(6):
        m[i][8] = b[i]
    m[7][8] = b[6]
    m[8][8] = b[7]
    m[8][7] = b[8]
    for i in range(9, 15):
        m[8][14 - i] = b[i]
    for i in range(8):
        m[8][n - 1 - i] = b[i]
    for i in range(8, 15):
        m[n - 15 + i][8] = b[i]


def _version_setzen(m, v):
    if v < 7:
        return
    n = len(m)
    w = (v << 12) | _bch(v, 0x1F25, 13)
    for i in range(18):
        bit = (w >> i) & 1 == 1
        r, c = i // 3, i % 3
        m[r][n - 11 + c] = bit
        m[n - 11 + c][r] = bit


def _strafe(m):
    n = len(m)
    s = 0
    for linien in (m, [list(z) for z in zip(*m)]):
        for z in linien:
            lauf, farbe = 1, z[0]
            for x in z[1:]:
                if x == farbe:
                    lauf += 1
                else:
                    if lauf >= 5:
                        s += lauf - 2
                    lauf, farbe = 1, x
            if lauf >= 5:
                s += lauf - 2
            t = "".join("1" if x else "0" for x in z)
            s += 40 * (len(re.findall("(?=10111010000)", t)) + len(re.findall("(?=00001011101)", t)))
    for r in range(n - 1):
        for c in range(n - 1):
            if m[r][c] == m[r + 1][c] == m[r][c + 1] == m[r + 1][c + 1]:
                s += 3
    dunkel = sum(sum(1 for x in z if x) for z in m)
    s += abs(dunkel * 20 // (n * n) - 10) * 10
    return s


def qr_matrix(text):
    """QR-Code als Liste von Zeilen (True = dunkel), ohne Ruhezone."""
    v, cw = _codewoerter(text)
    basis = _grundmuster(v)
    n = len(basis)
    frei = [[basis[r][c] is None for c in range(n)] for r in range(n)]
    bits = [(b >> (7 - i)) & 1 for b in cw for i in range(8)] + [0] * _REST[v]
    m = [[bool(x) for x in z] for z in basis]
    i, aufw = 0, True
    c = n - 1
    while c > 0:
        if c == 6:
            c -= 1
        for k in range(n):
            r = n - 1 - k if aufw else k
            for cc in (c, c - 1):
                if frei[r][cc]:
                    m[r][cc] = i < len(bits) and bits[i] == 1
                    i += 1
        aufw = not aufw
        c -= 2
    beste = None
    for nr, fn in enumerate(_MASKEN):
        t = [[(not x) if frei[r][cc] and fn(r, cc) else x for cc, x in enumerate(z)] for r, z in enumerate(m)]
        _format_setzen(t, nr)
        _version_setzen(t, v)
        s = _strafe(t)
        if beste is None or s < beste[0]:
            beste = (s, t)
    return beste[1]


# ------------------------------------------------------------------ Bögen (Maße in mm)
FORMATE = {
    "L4776": {"name": "Avery Zweckform L4776 (Folie, 99,1 × 42,3 mm, 12 je Bogen)",
              "b": 99.1, "h": 42.3, "sp": 2, "ze": 6, "links": 4.65, "oben": 21.6, "dx": 101.6, "dy": 42.3},
    "L4773": {"name": "Avery Zweckform L4773 (Folie, 63,5 × 33,9 mm, 24 je Bogen)",
              "b": 63.5, "h": 33.9, "sp": 3, "ze": 8, "links": 7.25, "oben": 12.9, "dx": 66.0, "dy": 33.9},
    "3474": {"name": "Avery Zweckform 3474 (Papier, 70 × 37 mm, 24 je Bogen – Probedruck)",
             "b": 70.0, "h": 37.0, "sp": 3, "ze": 8, "links": 0.0, "oben": 0.5, "dx": 70.0, "dy": 37.0},
}
STANDARD_FORMAT = {"kiste": "L4776", "ort": "L4773", "vorrichtung": "L4776", "maschine": "L4776"}
PT = 72 / 25.4


def etikett_kiste(nr):
    """Inhalt eines Rüstkisten-Etiketts. nr = 'RK-00017'."""
    return {"qr": f"FINDUS:RK:{nr[3:] if nr.startswith('RK-') else nr}", "kopf": "FINDUS · Rüstkiste",
            "nummer": nr, "gross_ab": max(0, len(nr) - 3), "fuss": "Werk 2 · bei Rückgabe Kiste scannen"}


def etikett_ort(code, fuss="", art="Fach"):
    """Inhalt eines Ort-Etiketts. code = 'A-03-02'; art = Fach, Regal oder Bereich."""
    if not fuss:
        m = re.fullmatch(r"([A-Z]+)-0*(\d+)-0*(\d+)", code)
        fuss = f"Regal {m.group(1)} · Ebene {m.group(2)} · Platz {m.group(3)}" if m else ""
    return {"qr": f"FINDUS:ORT:{code}", "kopf": f"FINDUS · {art}", "nummer": code, "gross_ab": None, "fuss": fuss}


def etikett_vorrichtung(artnr, bez=""):
    """Inhalt eines Vorrichtungs-Etiketts. artnr = Artikelnummer der Vorrichtung."""
    return {"qr": f"FINDUS:VR:{artnr}", "kopf": "FINDUS · Vorrichtung", "nummer": artnr, "gross_ab": None,
            "fuss": (bez or "Werk 2 · vor dem Rüsten scannen")[:48]}


def etikett_maschine(nr):
    """Inhalt eines Maschinen-Etiketts. nr = Maschinennummer (Kostenstelle), z. B. '7044'. Der QR-Code
    (FINDUS:MA:<nr>) wird beim Einbau gescannt (Regel_EinbauScan)."""
    nr = str(nr).strip().upper()
    return {"qr": f"FINDUS:MA:{nr}", "kopf": "FINDUS · Maschine", "nummer": nr, "gross_ab": None,
            "fuss": "Werk 2 · beim Einbau scannen"}


# Zeichenbreiten Helvetica-Bold (1/1000 em) für die großen Nummern
_HB = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", [722, 722, 722, 722, 667, 611, 778, 722, 278, 556, 722, 611, 833,
                                              722, 778, 667, 778, 722, 667, 611, 722, 667, 944, 667, 667, 611]))
_HB.update({d: 556 for d in "0123456789"})
_HB.update({"-": 333, " ": 278, ".": 278, "/": 278, ":": 333, "_": 556})


def _breite(s):
    return sum(_HB.get(c, 722) for c in s) / 1000


def _txt(s):
    b = s.encode("cp1252", "replace")
    return "(" + b.decode("latin-1").replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)") + ")"


def _etikett_zeichnen(e, x0, y0, f):
    """PDF-Befehle für ein Etikett; (x0, y0) = linke untere Ecke in pt."""
    b, h = f["b"] * PT, f["h"] * PT
    rand = 3 * PT
    qrm = qr_matrix(e["qr"])
    n = len(qrm)
    qgross = min(h - 2 * rand, b * 0.42)
    mod = qgross / n
    qx, qy = x0 + rand, y0 + (h - qgross) / 2
    cmd = ["0 g"]
    for r, zeile in enumerate(qrm):
        c = 0
        while c < n:
            if zeile[c]:
                s = c
                while c < n and zeile[c]:
                    c += 1
                cmd.append(f"{qx + s * mod:.3f} {qy + (n - 1 - r) * mod:.3f} {(c - s) * mod:.3f} {mod:.3f} re")
            else:
                c += 1
    cmd.append("f")
    tx = qx + qgross + 2.5 * PT
    breite = x0 + b - rand - tx
    klein = max(6.0, min(9.0, h / 12))
    nr = e["nummer"]
    # Größe so wählen, dass die Nummer in die Breite passt (letzte Ziffern bei Kisten 1,3-fach)
    ab = e["gross_ab"]
    einheiten = _breite(nr[:ab]) + 1.3 * _breite(nr[ab:]) if ab else _breite(nr)
    gr = min(breite / einheiten, h * 0.42)
    mitte = y0 + h / 2
    cmd.append(f"BT /F1 {klein:.2f} Tf {tx:.2f} {mitte + gr * 0.55:.2f} Td {_txt(e['kopf'])} Tj ET")
    if ab:
        cmd.append(f"BT /F2 {gr:.2f} Tf {tx:.2f} {mitte - gr * 0.38:.2f} Td {_txt(nr[:ab])} Tj "
                   f"/F2 {gr * 1.3:.2f} Tf {_txt(nr[ab:])} Tj ET")
    else:
        cmd.append(f"BT /F2 {gr:.2f} Tf {tx:.2f} {mitte - gr * 0.38:.2f} Td {_txt(nr)} Tj ET")
    if e.get("fuss"):
        fg = klein
        while fg > 5 and len(e["fuss"]) * fg * 0.5 > breite:  # Helvetica ≈ 0,5 em je Zeichen
            fg -= 0.25
        cmd.append(f"BT /F1 {fg:.2f} Tf {tx:.2f} {mitte - gr * 0.38 - fg * 1.9:.2f} Td {_txt(e['fuss'])} Tj ET")
    return cmd


def pdf_etiketten(etiketten, format="L4776", start=1):
    """PDF (bytes) mit allen Etiketten auf A4-Bögen. start = erste freie Position auf dem ersten Bogen (1 = oben links)."""
    if format not in FORMATE:
        raise ValueError(f"unbekanntes Format {format!r}, bekannt: {', '.join(FORMATE)}")
    f = FORMATE[format]
    je = f["sp"] * f["ze"]
    if not 1 <= int(start) <= je:
        raise ValueError(f"Startposition 1…{je}")
    if not etiketten:
        raise ValueError("keine Etiketten")
    plaetze = [None] * (int(start) - 1) + list(etiketten)
    seiten = []
    for s in range(0, len(plaetze), je):
        cmd = []
        for i, e in enumerate(plaetze[s:s + je]):
            if e is None:
                continue
            sp, ze = i % f["sp"], i // f["sp"]
            x0 = (f["links"] + sp * f["dx"]) * PT
            y0 = (297 - f["oben"] - ze * f["dy"] - f["h"]) * PT
            cmd += _etikett_zeichnen(e, x0, y0, f)
        seiten.append("\n".join(cmd).encode("latin-1"))
    # PDF zusammensetzen
    obj = []
    obj.append(b"<< /Type /Catalog /Pages 2 0 R >>")
    kids = " ".join(f"{5 + 2 * i} 0 R" for i in range(len(seiten)))
    obj.append(f"<< /Type /Pages /Kids [{kids}] /Count {len(seiten)} >>".encode())
    obj.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>")
    obj.append(b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>")
    for i, inhalt in enumerate(seiten):
        obj.append((f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {210 * PT:.2f} {297 * PT:.2f}] "
                    f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {6 + 2 * i} 0 R >>").encode())
        obj.append(f"<< /Length {len(inhalt)} >>\nstream\n".encode() + inhalt + b"\nendstream")
    aus = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    pos = []
    for i, o in enumerate(obj, 1):
        pos.append(len(aus))
        aus += f"{i} 0 obj\n".encode() + o + b"\nendobj\n"
    xref = len(aus)
    aus += f"xref\n0 {len(obj) + 1}\n0000000000 65535 f \n".encode()
    for p in pos:
        aus += f"{p:010d} 00000 n \n".encode()
    aus += f"trailer\n<< /Size {len(obj) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
    return bytes(aus)
