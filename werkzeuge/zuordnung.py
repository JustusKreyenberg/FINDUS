"""Automatische Vorzuordnung Prüfmerkmal (Blase) -> Werkzeug.

Schritt 1: Blasen lesen (Nummer, Lage), Leader verfolgen, Text am Leader-Ende lesen (auch gedrehten Text).
Schritt 2: Merkmal deuten (Ø, R, Winkel, Rauheit, Form-/Lagetoleranz, Notiz).
Schritt 3: Werkzeug vorschlagen:
   - Ø im Arbeitsgangnamen (z. B. "IN D86G7", "REIBEN D6.2K7")       -> sicher
   - Ø liegt im X-Bereich eines Schlicht-Drehgangs (NC-Auswertung)  -> wahrscheinlich
   - Notizen / Schriftfeld / allgemeine Rauheiten                    -> ALLG
   - sonst                                                           -> offen ("?"), von Hand bzw. von Claude prüfen
Ergebnis: JSON {nr: {merkmal, text, werkzeug, ag, sicherheit, quelle}}. Eine vorhandene Zuordnungsdatei
(manuell geprüft) hat Vorrang und wird nur ergänzt.
"""
import json, math, re
import pdfplumber

ALLG = 'ALLG'


def _blue(o):
    c = o.get('stroking_color')
    return bool(c) and tuple(c) != (0.0, 0.0, 0.0)


def blasen(pdffile):
    pdf = pdfplumber.open(pdffile)
    B = {}
    for pi, p in enumerate(pdf.pages):
        ws = [w for w in p.extract_words(extra_attrs=['fontname']) if w['fontname'] == 'Helvetica' and w['text'].isdigit()]
        circles = [c for c in p.curves if _blue(c)]
        for w in ws:
            cx, cy = (w['x0'] + w['x1']) / 2, (w['top'] + w['bottom']) / 2
            best = None
            for c in circles:
                if c['x0'] - 1 <= cx <= c['x1'] + 1 and c['top'] - 1 <= cy <= c['bottom'] + 1:
                    r = (c['x1'] - c['x0']) / 2
                    if best is None or r < best[0]:
                        best = (r, (c['x0'] + c['x1']) / 2, (c['top'] + c['bottom']) / 2)
            B[w['text']] = {'p': pi, 'cx': round(best[1] if best else cx, 2), 'cy': round(best[2] if best else cy, 2),
                            'r': round(best[0], 2) if best else 7.5, 'W': float(p.width), 'H': float(p.height)}
    return B


def _lines(chars):
    """Zeichen zu Textzeilen gruppieren, beliebige Drehung (über die Textmatrix)"""
    groups = {}
    for c in chars:
        a, b = c['matrix'][0], c['matrix'][1]
        n = math.hypot(a, b) or 1
        d = (round(a / n, 2), round(b / n, 2))
        ox, oy = c['matrix'][4], c['matrix'][5]
        perp = -ox * d[1] + oy * d[0]
        along = ox * d[0] + oy * d[1]
        groups.setdefault(d, []).append((perp, along, c))
    rows = []
    for d, lst in groups.items():
        lst.sort(key=lambda t: t[0])
        cur, lastp = [], None
        for pp, al, c in lst:
            if lastp is not None and pp - lastp > 1.2:
                rows.append(cur)
                cur = []
            cur.append((al, c))
            lastp = pp
        rows.append(cur)
    out = []
    for lst in rows:
        lst.sort(key=lambda t: t[0])
        cur, last = [], None
        for al, c in lst:  # noqa
            if last is not None and al - last > 1.8 * max(c['width'], c['height'], 4.5):
                out.append(cur)
                cur = []
            cur.append(c)
            last = al
        out.append(cur)
    return [(''.join(c['text'] for c in g), g) for g in out if g]


def texte(pdffile, B):
    pdf = pdfplumber.open(pdffile)
    res = {}
    for pi, p in enumerate(pdf.pages):
        L = [l for l in p.lines if _blue(l)]
        lines = _lines([c for c in p.chars if c['fontname'] != 'Helvetica'])
        for nr, b in B.items():
            if b['p'] != pi:
                continue
            best = None
            for l in L:
                p1, p2 = l['pts'][0], l['pts'][-1]
                d1, d2 = math.dist(p1, (b['cx'], b['cy'])), math.dist(p2, (b['cx'], b['cy']))
                near, far = (p1, p2) if d1 < d2 else (p2, p1)
                if min(d1, d2) < b['r'] + 9 and (best is None or min(d1, d2) < best[0]):
                    best = (min(d1, d2), far)
            tgt = best[1] if best else (b['cx'], b['cy'])
            cand = []
            for txt, g in lines:
                dist = min(math.dist(((c['x0'] + c['x1']) / 2, (c['top'] + c['bottom']) / 2), tgt) for c in g)
                if dist < 30:
                    cand.append((dist, txt.strip()))
            cand.sort()
            res[nr] = {'ziel': [round(tgt[0], 1), round(tgt[1], 1)], 'texte': [t for _, t in cand[:4] if t]}
    return res


NUM = r'(\d+(?:,\d+)?)'


def deuten(t):
    alle = re.sub(r'(\d)\s*,\s*(\d)', r'\1,\2', ' '.join(t))
    first = next((x for x in t if re.search(r'\d|Rz|[A-Za-z]{4,}', x)), '')
    s = re.sub(r'(\d)\s*,\s*(\d)', r'\1,\2', first) if first else alle
    if re.search(r'[A-F]-[A-F]|CZ', alle) and not re.search(r'(?<![A-Za-z])(?:n|Ø)\s*\d+(?:,\d+)?\s*[A-Za-z]{1,2}\d', s):
        return 'toleranz', None, alle
    if re.search(r'Material|DIN|Toleranz|Eloxal', alle):
        return 'notiz', None, s
    if re.search(r'Rz', s) and not re.search(r'(?<![A-Za-z])n\s*\d', s):
        return 'rauheit', None, s
    for g in t[:2]:
        g2 = re.sub(r'(\d)\s*,\s*(\d)', r'\1,\2', g)
        if re.search(r'einhalten|mm|[A-F]-[A-F]', g2):
            continue
        m = re.search(r'(?<![A-Za-z])(?:n|Ø)\s*' + NUM, g2)
        if m:
            return 'durchmesser', float(m.group(1).replace(',', '.')), g2
    m = re.search(r'R\s*' + NUM, s)
    if m:
        return 'radius', float(m.group(1).replace(',', '.')), s
    m = re.search(NUM + r'\s*°', s)
    if m:
        return 'winkel', float(m.group(1).replace(',', '.')), s
    m = re.search(NUM, s)
    if m:
        return 'mass', float(m.group(1).replace(',', '.')), s
    return 'sonst', None, s


FINISH = re.compile(r'\b(SL|NSL|IN|REIBEN|BOHREN|BO)\b')


def vorschlag(art, wert, ags, note_area, fertiglaenge=None):
    if art == 'notiz' or (note_area and art in ('rauheit', 'sonst', 'mass')):
        return ALLG, '', 's', 'Notiz/Schriftfeld'
    if art == 'durchmesser' and wert:
        keys = {f'D{wert:g}'.replace('.', '.'), f'D{wert:g}'}
        hits = [a for a in ags if a['werkzeug'] and any(re.search(rf'\b{re.escape(k)}(?![\d.])', a['name'].replace(' ', ' ')) for k in keys)]
        if hits:
            fin = [a for a in hits if FINISH.search(a['name'])] or hits
            a = fin[-1]
            return a['werkzeug'], a['ag'], 's', f'Ø im AG-Namen „{a["name"]}“'
        turn = [a for a in ags if a.get('nc') and a['nc'].get('x') and a['nc'].get('diamon') and a['werkzeug']
                and re.search(r'\b(AU|IN)\b', a['name']) and re.search(r'\bSL\b|NSL|\bIN\b', a['name'])
                and not re.search(r'\bPL\b', a['name'])
                and a['nc']['x'][0] - 0.05 <= wert <= a['nc']['x'][1] + 0.05]
        if turn:
            a = turn[-1]
            return a['werkzeug'], a['ag'], 'w', f'Ø im X-Bereich von AG {a["ag"]}'
    if art == 'mass' and wert:
        hits = [a for a in ags if a['werkzeug'] and re.search(rf'\bD{re.escape(f"{wert:g}")}(?![\d.])', a['name'])]
        if hits:
            fin = [a for a in hits if FINISH.search(a['name'])] or hits
            a = fin[-1]
            return a['werkzeug'], a['ag'], 'w', f'Maß {wert:g} als D{wert:g} im AG-Namen „{a["name"]}“'
        if fertiglaenge and abs(wert - fertiglaenge) < 0.01:
            pl = [a for a in ags if a['werkzeug'] and re.search(r'\bPL\b.*\bSL\b.*GSP', a['name'])]
            if pl:
                return pl[-1]['werkzeug'], pl[-1]['ag'], 'w', 'Fertigteillänge, Planschlichten GSP'
    return None, '', 'u', 'nicht automatisch zuordenbar'


def zuordnen(pdffile, ags, vorhanden=None, fertiglaenge=None):
    B = blasen(pdffile)
    T = texte(pdffile, B)
    out = {}
    for nr in sorted(B, key=int):
        b = B[nr]
        art, wert, s = deuten(T[nr]['texte'])
        note_area = b['cy'] > 0.84 * b['H'] and b['cx'] > 0.38 * b['W']
        wz, ag, sich, quelle = vorschlag(art, wert, ags, note_area, fertiglaenge)
        out[nr] = {'merkmal': s[:60], 'art': art, 'werkzeug': wz, 'ag': ag, 'sicherheit': sich, 'quelle': quelle}
    if vorhanden:
        for nr, v in vorhanden.items():
            if nr in out:
                out[nr].update(v)
                out[nr]['quelle'] = v.get('quelle', 'manuell geprüft')
    return B, out
