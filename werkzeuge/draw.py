"""SVG-Zeichnungen für Werkzeugzusammenbauten (schematisch, Maßkette aus Esprit)."""
import math

INK = '#15171a'
GREY = '#8a9099'
HOLD = '#e4e6e9'
HOLD2 = '#d2d5da'
TOOL = '#b9bec5'
CUT = '#5b6169'
SOLL = '#e8590c'


def fmt(v, n=2):
    return f'{v:.{n}f}'.replace('.', ',')


def _poly(pts, fill, stroke=INK, sw=0.35, extra=''):
    p = ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts)
    return f'<polygon points="{p}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" stroke-linejoin="round" {extra}/>'


def _sym(pts):
    """obere Hälfte (x, r) -> geschlossene Kontur, symmetrisch zur Achse y=0"""
    top = [(x, -r) for x, r in pts]
    bot = [(x, r) for x, r in reversed(pts)]
    return top + bot


def _dim_h(x1, x2, y, label, color=INK, ext_from=None, size=4.0, bold=False, above=True):
    """horizontale Maßlinie mit Pfeilen; ext_from = (y1, y2) Hilfslinien-Startpunkte"""
    s = []
    if ext_from:
        for x, y0 in ((x1, ext_from[0]), (x2, ext_from[1])):
            s.append(f'<line x1="{x}" y1="{y0}" x2="{x}" y2="{y + (1.5 if y > y0 else -1.5)}" stroke="{GREY}" stroke-width="0.2"/>')
    s.append(f'<line x1="{x1}" y1="{y}" x2="{x2}" y2="{y}" stroke="{color}" stroke-width="0.3" '
             f'marker-start="url(#a{"o" if color == SOLL else "k"})" marker-end="url(#a{"o" if color == SOLL else "k"})"/>')
    ty = y - 1.4 if above else y + size + 0.2
    w = 'font-weight="600"' if bold else ''
    s.append(f'<text x="{(x1 + x2) / 2}" y="{ty}" text-anchor="middle" font-size="{size}" fill="{color}" {w}>{label}</text>')
    return ''.join(s)


def _dim_v(x, y1, y2, label, color=INK, size=4.0, bold=False, side='right'):
    s = [f'<line x1="{x}" y1="{y1}" x2="{x}" y2="{y2}" stroke="{color}" stroke-width="0.3" '
         f'marker-start="url(#a{"o" if color == SOLL else "k"})" marker-end="url(#a{"o" if color == SOLL else "k"})"/>']
    w = 'font-weight="600"' if bold else ''
    tx = x + 1.6 if side == 'right' else x - 1.6
    anc = 'start' if side == 'right' else 'end'
    s.append(f'<text x="{tx}" y="{(y1 + y2) / 2 + size * 0.35}" text-anchor="{anc}" font-size="{size}" fill="{color}" {w}>{label}</text>')
    return ''.join(s)


DEFS = (f'<defs><marker id="ak" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse" markerUnits="userSpaceOnUse">'
        f'<path d="M0,1.5 L10,5 L0,8.5 z" fill="{INK}"/></marker>'
        f'<marker id="ao" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="5" markerHeight="5" orient="auto-start-reverse" markerUnits="userSpaceOnUse">'
        f'<path d="M0,1.5 L10,5 L0,8.5 z" fill="{SOLL}"/></marker>'
        f'<pattern id="hatch" width="2.2" height="2.2" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="2.2" height="2.2" fill="{CUT}"/><line x1="0" y1="0" x2="0" y2="2.2" stroke="#8d939b" stroke-width="0.7"/></pattern></defs>')


# ------------------------------------------------------------------ Frässpindel HSK-A63
def draw_hsk(tool, holder):
    """tool: dict mit L, D, sd (Schaft), cl (Schneidenlänge), art, x_off; holder: aus holders.parse_hsk"""
    L, D, cl, art = tool['L'], tool['D'], tool['cl'], tool['art']
    A = holder['A']
    sd = holder.get('d') or tool.get('sd') or D
    x0, x1 = -42, 232
    y0, y1 = -50, 60
    s = [f'<svg viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" xmlns="http://www.w3.org/2000/svg" font-family="Geist, Inter, Arial, sans-serif">', DEFS]
    # Achse
    s.append(f'<line x1="{x0 + 2}" y1="0" x2="{x1 - 4}" y2="0" stroke="{GREY}" stroke-width="0.25" stroke-dasharray="6 1.5 1 1.5"/>')
    # HSK-Kegel und Bund
    s.append(_poly(_sym([(-32, 18.5), (0, 24)]), HOLD2))
    s.append(_poly(_sym([(0, 31.5), (26, 31.5)]), HOLD))
    for sign in (-1, 1):
        s.append(f'<polyline points="8,{sign * 31.5} 11,{sign * 27} 15,{sign * 27} 18,{sign * 31.5}" fill="{HOLD2}" stroke="{INK}" stroke-width="0.3"/>')
    typ = holder['typ']
    if typ == 'schrumpf':
        rn = SHR(sd) / 2
        rb = min(23.0, rn + (A - 30) * math.tan(math.radians(4.5)) + 3)
        s.append(_poly(_sym([(26, 25), (30, 25), (30, rb), (A - 2, rn), (A, rn - 1.2)]), HOLD))
        hid = min(A - 30, 3.5 * sd + 6)
    elif typ == 'spannzange':
        nut = {'PG10': 28, 'PG15': 36}.get(holder.get('pg'), 30)
        rb = min(25.0, nut / 2 + 4)
        s.append(_poly(_sym([(26, 25), (34, 25), (34, rb), (A - 22, rb)]), HOLD))
        s.append(_poly(_sym([(A - 22, nut / 2), (A - 3, nut / 2), (A, nut / 2 - 3)]), HOLD2))
        s.append(f'<line x1="{A - 12}" y1="{-nut / 2}" x2="{A - 12}" y2="{nut / 2}" stroke="{GREY}" stroke-width="0.2"/>')
        hid = min(A - 30, 30)
    elif typ == 'weldon':
        s.append(_poly(_sym([(26, 25), (34, 25), (34, 20), (A, 20)]), HOLD))
        s.append(_poly([(A - 30, -20), (A - 30, -26), (A - 20, -26), (A - 20, -20)], HOLD2))
        hid = 40
    else:
        s.append(_poly(_sym([(26, 22), (A, 15)]), HOLD))
        hid = 20
    # Werkzeug
    xo = tool.get('x_off') or 0
    if typ == 'weldon':   # Bohrstange mit Platte, Schneide um x_off versetzt
        bar = sd / 2
        s.append(f'<rect x="{A - hid}" y="{-bar}" width="{hid}" height="{2 * bar}" fill="none" stroke="{INK}" stroke-width="0.25" stroke-dasharray="1.5 1"/>')
        s.append(_poly(_sym([(A, bar), (L - 8, bar)]), TOOL))
        tipy = -xo
        s.append(_poly([(L - 9, -bar), (L - 1.5, tipy - 2.5), (L, tipy), (L - 4, tipy + 2.8), (L - 9, -bar + 4)], 'url(#hatch)', sw=0.3))
        tipx, tipy_ = L, tipy
    else:
        r = sd / 2
        rc = D / 2
        cut0 = max(A + 3, L - cl) if cl else L - 0.6 * D
        s.append(f'<rect x="{A - hid}" y="{-r}" width="{hid}" height="{2 * r}" fill="none" stroke="{INK}" stroke-width="0.25" stroke-dasharray="1.5 1"/>')
        neck = cut0
        if rc < r - 0.3:     # Hals verjüngt auf Schneiden-Ø
            neck = max(A + 2, cut0 - 4)
            s.append(_poly(_sym([(A, r), (neck, r), (cut0, rc)]), TOOL))
        elif rc > r + 0.3:   # Schneide größer als Schaft
            s.append(_poly(_sym([(A, r), (cut0 - 2, r), (cut0, rc)]), TOOL))
        else:
            s.append(_poly(_sym([(A, r), (cut0, r)]), TOOL))
        if art == 'Bohren':
            tip = rc / math.tan(math.radians(65))
            pts = [(cut0, rc), (L - tip, rc), (L, 0.01)]
        elif art == 'Fasenfräser':
            tip = rc * 0.95
            pts = [(cut0, rc), (L - tip, rc), (L, 0.35)]
        elif art == 'Kugelfräser':
            pts = [(cut0, rc)] + [(L - rc + rc * math.sin(math.radians(a)), rc * math.cos(math.radians(a))) for a in range(0, 91, 10)]
        else:
            pts = [(cut0, rc), (L - 0.4, rc), (L, rc - 0.4)]
            pts = pts + [(L, 0.01)]
        s.append(_poly(_sym(pts), 'url(#hatch)', sw=0.3))
        tipx, tipy_ = L, 0
        # Durchmesser
        s.append(_dim_v(L + 7, -rc, rc, f'Ø{fmt(D, 1 if D % 1 else 0)}', size=4.8))
        s.append(f'<line x1="{L}" y1="{-rc}" x2="{L + 8.5}" y2="{-rc}" stroke="{GREY}" stroke-width="0.2"/>'
                 f'<line x1="{L}" y1="{rc}" x2="{L + 8.5}" y2="{rc}" stroke="{GREY}" stroke-width="0.2"/>')
    # Bezugsebene
    s.append(f'<line x1="0" y1="{y0 + 4}" x2="0" y2="{y1 - 2}" stroke="{SOLL}" stroke-width="0.3" stroke-dasharray="3 1.5"/>')
    s.append(f'<text x="-1.5" y="{y0 + 7}" text-anchor="end" font-size="4.2" fill="{SOLL}">HSK-Planfläche</text>')
    # Schneidenpunkt
    s.append(f'<circle cx="{tipx}" cy="{tipy_}" r="1.1" fill="none" stroke="{SOLL}" stroke-width="0.4"/>')
    # Maße
    s.append(_dim_h(0, L, 52, tool.get('L_label') or f'L = {fmt(L)}', color=SOLL, ext_from=(31.5, 6), size=5.6, bold=True))
    s.append(_dim_h(0, A, 41, f'A {fmt(A, 0)}', color=INK, size=4.6))
    al = L - A
    s.append(_dim_h(A, L, -40, f'Ausspannung {fmt(al, 1 if al % 1 else 0)}', color=INK, ext_from=(-26, -6), size=4.8))
    if xo:
        s.append(_dim_v(L + 13, 0, -xo, f'X {fmt(xo)}', color=SOLL, size=4.8, bold=True))
    s.append('</svg>')
    return ''.join(s)


def SHR(d):
    from holders import SHRINK_NOSE
    return SHRINK_NOSE.get(int(round(d)), d + 10)


# ------------------------------------------------------------------ Revolver BMT55
def draw_bmt_station(items):
    """items: Liste von dicts (eine Revolverstation, ggf. zwei Plätze):
       id, X, Z (vorzeichenbehaftet, Z<0 = Richtung HSP), modus ('radial' Drehwerkzeug / 'axial'),
       kette (Liste Klartext), D, art, L (Werkzeuglänge Esprit), seite"""
    zs = [abs(i['Z']) for i in items]
    zmax = max(zs + [60]) + 30
    xmax = max(i['X'] for i in items) + 22
    x0, x1 = -zmax, zmax
    y0, y1 = -xmax, 28
    s = [f'<svg viewBox="{x0} {y0} {x1 - x0} {y1 - y0}" xmlns="http://www.w3.org/2000/svg" font-family="Geist, Inter, Arial, sans-serif">', DEFS]
    # Revolverscheibe (Planfläche) und BMT-Schnittstelle
    s.append(f'<rect x="{x0 + 4}" y="0" width="{x1 - x0 - 8}" height="9" fill="{HOLD2}" stroke="{INK}" stroke-width="0.3"/>')
    s.append(f'<text x="{x0 + 6}" y="6.3" font-size="4.4" fill="{INK}">Revolver (BMT55-Planfläche)</text>')
    s.append(f'<line x1="0" y1="18" x2="0" y2="{y0 + 3}" stroke="{GREY}" stroke-width="0.25" stroke-dasharray="6 1.5 1 1.5"/>')
    radial = [i for i in items if i['modus'] == 'radial']
    axial = [i for i in items if i['modus'] == 'axial']
    if radial:
        top = 52
        wid = max(abs(i['Z']) for i in radial) + 12
        s.append(_poly([(-wid, 0), (wid, 0), (wid, -top), (-wid, -top)], HOLD))
        s.append(_poly([(-27.5, 0), (27.5, 0), (27.5, -10), (-27.5, -10)], HOLD2))
        for it in radial:
            Z, X = it['Z'], it['X']
            sg = 1 if Z < 0 else -1      # Schaft liegt zur Mitte hin
            z_out, z_in = Z + sg * 1.5, Z + sg * 26.5
            zl, zr = min(z_out, z_in), max(z_out, z_in)
            s.append(_poly([(zl, -top + 18), (zr, -top + 18), (zr, -X + 13), (zl, -X + 13)], TOOL))
            if it['art'] == 'Stechplatte':
                s.append(_poly([(Z + sg * 1.2, -X + 13), (Z + sg * 4.2, -X + 13), (Z + sg * 4.2, -X + 1), (Z + sg * 2.2, -X), (Z, -X + 1)], 'url(#hatch)', sw=0.3))
            else:
                s.append(_poly([(Z + sg * 3, -X + 14), (Z + sg * 14, -X + 9), (Z + sg * 7, -X + 3), (Z, -X)], 'url(#hatch)', sw=0.3))
            s.append(f'<circle cx="{Z}" cy="{-X}" r="1.1" fill="none" stroke="{SOLL}" stroke-width="0.4"/>')
            s.append(f'<text x="{Z}" y="{-X - 4}" text-anchor="middle" font-size="5.2" font-weight="600" fill="{INK}">{it["id"]}</text>')
    for it in axial:
        Z, X = it['Z'], it['X']
        sg = 1 if Z > 0 else -1
        bh = X + 16
        s.append(_poly([(0, 0), (sg * 48, 0), (sg * 48, -bh), (0, -bh)], HOLD))
        if it['art'] in ('Schaftfräser', 'Fasenfräser'):      # angetrieben ER25-Vorbau
            s.append(_poly([(sg * 48, -X - 17), (sg * 70, -X - 17), (sg * 70, X * -1 + 17), (sg * 48, -X + 17)], HOLD2))
            s.append(_poly([(sg * 70, -X - 21), (sg * 90, -X - 21), (sg * 94, -X - 15), (sg * 94, -X + 15), (sg * 90, -X + 21), (sg * 70, -X + 21)], HOLD))
            front = 94
        else:                                               # Bohrstangenhalter + Hülse
            s.append(_poly([(sg * 48, -X - 13), (sg * 62, -X - 13), (sg * 62, -X + 13), (sg * 48, -X + 13)], HOLD2))
            front = 62
        r = (it.get('sd') or it['D']) / 2
        rc = it['D'] / 2
        tipz = Z
        s.append(_poly([(sg * front, -X - r), (tipz - sg * (rc * 1.2 + 6), -X - r), (tipz - sg * (rc * 1.2 + 6), -X + r), (sg * front, -X + r)], TOOL))
        if it['art'] == 'Fasenfräser':
            s.append(_poly([(tipz - sg * (rc * 1.2 + 6), -X - rc), (tipz - sg * rc, -X - rc), (tipz, -X - 0.3), (tipz, -X + 0.3), (tipz - sg * rc, -X + rc), (tipz - sg * (rc * 1.2 + 6), -X + rc)], 'url(#hatch)', sw=0.3))
        elif it['art'] == 'Bohren':
            t = rc / math.tan(math.radians(65))
            s.append(_poly([(tipz - sg * (rc * 1.2 + 6), -X - rc), (tipz - sg * t, -X - rc), (tipz, -X), (tipz - sg * t, -X + rc), (tipz - sg * (rc * 1.2 + 6), -X + rc)], 'url(#hatch)', sw=0.3))
        else:
            s.append(_poly([(tipz - sg * (rc * 1.2 + 6), -X - rc), (tipz, -X - rc), (tipz, -X + rc), (tipz - sg * (rc * 1.2 + 6), -X + rc)], 'url(#hatch)', sw=0.3))
        s.append(f'<line x1="{-zmax + 6}" y1="{-X}" x2="{zmax - 6}" y2="{-X}" stroke="{GREY}" stroke-width="0.2" stroke-dasharray="6 1.5 1 1.5"/>')
        s.append(f'<circle cx="{tipz}" cy="{-X}" r="1.1" fill="none" stroke="{SOLL}" stroke-width="0.4"/>')
        s.append(f'<text x="{sg * 24}" y="{-bh - 3}" text-anchor="middle" font-size="5.2" font-weight="600" fill="{INK}">{it["id"]}</text>')
    # Maße
    for k, it in enumerate(sorted(items, key=lambda i: i['Z'])):
        Z, X = it['Z'], it['X']
        s.append(_dim_h(0, Z, 17 + 0 * k, f'Z {fmt(abs(Z))}', color=SOLL, size=4.0, bold=True, above=False) if False else
                 _dim_h(min(0, Z), max(0, Z), 15.5, f'Z {fmt(abs(Z))}', color=SOLL, size=5.2, bold=True))
        xd = Z + (7 if Z > 0 else -7)
        s.append(f'<line x1="{Z}" y1="{-X}" x2="{xd + (1.5 if Z > 0 else -1.5)}" y2="{-X}" stroke="{GREY}" stroke-width="0.2"/>')
        s.append(_dim_v(xd, 0, -X, f'X {fmt(X)}', color=SOLL, size=5.2, bold=True, side='right' if Z > 0 else 'left'))
        s.append(f'<line x1="{Z}" y1="{-X}" x2="{Z}" y2="13.5" stroke="{GREY}" stroke-width="0.2"/>')
    s.append(f'<circle cx="0" cy="0" r="1.6" fill="none" stroke="{SOLL}" stroke-width="0.4"/>'
             f'<line x1="-3" y1="0" x2="3" y2="0" stroke="{SOLL}" stroke-width="0.3"/><line x1="0" y1="-3" x2="0" y2="3" stroke="{SOLL}" stroke-width="0.3"/>')
    s.append(f'<text x="{x0 + 6}" y="{y1 - 3}" font-size="4.4" fill="{GREY}">← HSP</text>'
             f'<text x="{x1 - 6}" y="{y1 - 3}" text-anchor="end" font-size="4.4" fill="{GREY}">GSP →</text>')
    s.append('</svg>')
    return ''.join(s)
