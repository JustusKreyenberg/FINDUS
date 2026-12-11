"""Zeichnung mit Prüfblasen farbig nach Werkzeug markieren und eine Legenden-/Merkmalsseite anhängen.

markieren(zeichnung_pdf, blasen, zuordnung, werkzeuge, ausgabe_pdf, layout)
  blasen     : {nr: {p, cx, cy, r}}            aus zuordnung.blasen()
  zuordnung  : {nr: {merkmal, werkzeug, ag, sicherheit}}   werkzeug = ID, 'ALLG' oder None (offen)
  werkzeuge  : Liste dicts {id, art, bez, turret} in Einsatzreihenfolge
  layout     : Abschnitt "zeichnung" aus layout.json
"""
import io
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor, white, black

ALLG = 'ALLG'


def markieren(src, B, Z, werkzeuge, out, L, titel=''):
    pal = L.get('palette')
    grey, offen = L.get('farbe_allgemein', '#9aa0a6'), L.get('farbe_offen', '#ff0000')
    order = [w['id'] for w in werkzeuge]
    used = sorted({v['werkzeug'] for v in Z.values() if v.get('werkzeug') not in (None, ALLG)},
                  key=lambda t: order.index(t) if t in order else 99)
    COL = {t: pal[i % len(pal)] for i, t in enumerate(used)}
    COL[ALLG], COL[None] = grey, offen
    info = {w['id']: w for w in werkzeuge}
    fs = L.get('etikett_schriftgroesse', 6.2)

    rd, wr = PdfReader(src), PdfWriter()
    for pi, page in enumerate(rd.pages):
        W, H = float(page.mediabox.width), float(page.mediabox.height)
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(W, H))
        mine = {n: b for n, b in B.items() if b['p'] == pi}
        placed = [(b['cx'] - b['r'] - 2, H - b['cy'] - b['r'] - 2, 2 * b['r'] + 4, 2 * b['r'] + 4) for b in mine.values()]

        def free(rx, ry, rw, rh):
            return all(rx + rw < a or a + w_ < rx or ry + rh < b_ or b_ + h_ < ry for a, b_, w_, h_ in placed)
        for nr, b in mine.items():
            z = Z.get(nr, {'werkzeug': None, 'sicherheit': 'u'})
            tool, conf = z.get('werkzeug'), z.get('sicherheit', 'u')
            col = HexColor(COL.get(tool, offen))
            x, y, r = b['cx'], H - b['cy'], b['r'] or 7.5
            c.setFillColor(col, alpha=L.get('fuell_deckkraft', 0.28))
            c.setStrokeColor(col)
            c.setLineWidth(L.get('ring_breite', 2.4))
            c.setDash(*({'w': (3, 1.6), 'u': (1, 1.6)}.get(conf, ())))
            c.circle(x, y, r + 1.6, stroke=1, fill=1)
            c.setDash()
            label = 'offen' if tool is None else ('' if tool == ALLG else tool + (' ?' if conf == 'u' else ''))
            if label:
                c.setFont('Helvetica-Bold', fs)
                tw = c.stringWidth(label, 'Helvetica-Bold', fs) + 4
                hh = fs + 2.2
                cands = [(x + r + 3, y - hh / 2), (x - r - 3 - tw, y - hh / 2), (x - tw / 2, y + r + 3), (x - tw / 2, y - r - 3 - hh),
                         (x + r + 3, y + 6), (x + r + 3, y - 6 - hh), (x - r - 3 - tw, y + 6), (x - r - 3 - tw, y - 6 - hh)]
                lx, ly = next(((a, b_) for a, b_ in cands if 15 < a < W - 15 - tw and free(a, b_, tw, hh)), cands[0])
                placed.append((lx, ly, tw, hh))
                c.setFillColor(white)
                c.setStrokeColor(col)
                c.setLineWidth(0.8)
                c.roundRect(lx, ly, tw, hh, 1.5, stroke=1, fill=1)
                c.setFillColor(col)
                c.drawString(lx + 2, ly + 2.1 * fs / 6.2 * 0.95, label)
        c.save()
        buf.seek(0)
        page.merge_page(PdfReader(buf).pages[0])
        wr.add_page(page)

    if L.get('legende', True):
        W, H = 1191, 842
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=(W, H))
        c.setFont('Helvetica-Bold', 18)
        c.drawString(40, H - 50, titel or 'Prüfmerkmale nach Werkzeug')
        c.setFont('Helvetica', 8.5)
        c.drawString(40, H - 66, 'Farbe = Werkzeug, das das Maß fertig erzeugt. Ring durchgezogen = sicher, gestrichelt = wahrscheinlich, '
                     'gepunktet mit „?“ = unsicher. Rot „offen“ = noch nicht zugeordnet. Grau = allgemeine Angabe.')
        y = H - 106
        c.setFont('Helvetica-Bold', 9)
        c.drawString(40, H - 92, 'Werkzeuge')
        for t in used + [ALLG] + ([None] if any(v.get('werkzeug') is None for v in Z.values()) else []):
            cnt = sum(1 for v in Z.values() if v.get('werkzeug') == t)
            c.setFillColor(HexColor(COL[t]))
            c.circle(48, y + 3, 5, stroke=0, fill=1)
            c.setFillColor(black)
            c.setFont('Helvetica-Bold', 8)
            c.drawString(58, y, {ALLG: 'Allgemein', None: 'offen'}.get(t, t))
            c.setFont('Helvetica', 7.5)
            w = info.get(t, {})
            txt = (f'{w.get("art", "")} · {str(w.get("bez", ""))[:38]} · '
                   f'{"Frässpindel (Kanal 1)" if w.get("turret") == "Turret1" else "Revolver (Kanal 2)"} · {cnt} Merkmale') if w else f'{cnt} Merkmale'
            c.drawString(115, y, txt)
            y -= 13.5
        rows = sorted(Z.items(), key=lambda kv: int(kv[0]))
        per = (len(rows) + 2) // 3
        for ci, cx in enumerate((430, 680, 930)):
            cy = H - 92
            c.setFont('Helvetica-Bold', 7.5)
            c.setFillColor(black)
            for dx, hd in ((0, 'Nr'), (18, 'Merkmal'), (150, 'Werkzeug'), (200, 'AG')):
                c.drawString(cx + dx, cy, hd)
            yy = cy - 11
            for nr, v in rows[ci * per:(ci + 1) * per]:
                t = v.get('werkzeug')
                c.setFillColor(HexColor(COL.get(t, offen)))
                c.circle(cx + 5, yy + 2.6, 3.6, stroke=0, fill=1)
                c.setFillColor(white if t != ALLG else black)
                c.setFont('Helvetica-Bold', 5)
                c.drawCentredString(cx + 5, yy + 0.9, str(nr))
                c.setFillColor(black)
                c.setFont('Helvetica', 6.6)
                c.drawString(cx + 18, yy, str(v.get('merkmal', ''))[:30])
                c.setFont('Helvetica-Bold', 6.6)
                c.drawString(cx + 150, yy, {ALLG: '', None: 'offen'}.get(t, t) + {'s': '', 'w': ' (w)', 'u': ' ?'}.get(v.get('sicherheit', 'u'), ''))
                c.setFont('Helvetica', 6.6)
                c.drawString(cx + 200, yy, str(v.get('ag', ''))[:14])
                yy -= 9.6
        c.save()
        buf.seek(0)
        wr.add_page(PdfReader(buf).pages[0])
    with open(out, 'wb') as f:
        wr.write(f)
    return used
