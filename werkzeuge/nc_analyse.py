"""Auswertung der NC-Bewegungen je Arbeitsgang (Sinumerik, EMCO-Postprozessor).

Liefert je Arbeitsgang: Schnittweg, Eilgangweg, Z-/X-Bereich der Schnittbewegungen, Bohrzyklen
(Anzahl Positionen, Tiefe) und eine geschätzte Hauptzeit. Näherungen:
- Bahnlänge aus G1/G2/G3 (Kreise über I/J/K bzw. CR, Helix mit Z-Anteil), C-Achs-Bewegungen werden ignoriert
- G95/G96: Drehzahl aus S bzw. aus Vc und aktuellem Durchmesser, begrenzt durch LIMS/G26
- Bohrzyklen CYCLE81/82/83: je Position (RFP - DP + SDIS) mit Vorschub
- Eilgang mit 30 m/min, keine Beschleunigung, Werkzeugwechsel separat
"""
import math, re

RAPID = 30000.0  # mm/min
WORD = re.compile(r'\b([XYZIJKF])(=?)(-?\d+\.?\d*|ACP\(-?[\d.]+\)|ACN\(-?[\d.]+\))')


def _num(s):
    m = re.search(r'-?\d+\.?\d*', s)
    return float(m.group(0)) if m else None


def analyse(lines, ags, lims=3000):
    """lines: alle Zeilen der ARC-Datei (1-basiert über Index+1); ags: Arbeitsgänge mit 'zeile'"""
    starts = [a['zeile'] for a in ags]
    ends = []
    for a in ags:
        i = a['zeile']
        while i < len(lines) and not lines[i - 1].startswith('GROUP_END'):
            i += 1
        ends.append(i)
    for a, s, e in zip(ags, starts, ends):
        a['nc'] = _group(lines[s - 1:e], lims)
    return ags


def _group(gl, lims):
    pos = {'X': 0.0, 'Y': 0.0, 'Z': 0.0}
    known = set()
    motion, plane, feedmode, diamon = 0, 17, 94, False
    F, S, vc = None, None, None
    cut = rap = tmin = 0.0
    zr, xr = [], []
    drill = {'n': 0, 'tiefe': None, 'zyklus': None}
    fdist = {}
    turned = False
    mcall = None
    for raw in gl:
        l = raw.split(';')[0]
        if not l.strip() or l.startswith(('GROUP', 'IF', 'ENDIF')):
            continue
        if 'DIAMON' in l:
            diamon = True
        if 'DIAMOF' in l:
            diamon = False
        for g in [] if re.search(r'\bG0?4\b', l) else re.findall(r'\bG(\d+)\b', l):
            g = int(g)
            if g in (0, 1, 2, 3):
                motion = g
            elif g in (17, 18, 19):
                plane = g
            elif g in (94, 95):
                feedmode = g
            elif g == 96:
                feedmode = 95
        m = re.search(r'\bG96\b.*?\bS(\d+)', l)
        if m:
            vc, S = float(m.group(1)), None
        else:
            m = re.search(r'\bG9[457]\b.*?\bS(\d+)', l)
            if m:
                S, vc = float(m.group(1)), None
        m = re.search(r'LIMS=(\d+)', l)
        if m:
            lims = float(m.group(1))
        m = re.match(r'\s*(?:N\d+\s+)?(?:MCALL\s+)?(CYCLE8[123])\(([^)]*)\)', l)
        if m:
            p = [_num(x) if x.strip() else None for x in m.group(2).split(',')]
            rfp, sdis, dp, dpr = (p + [None] * 5)[1:5]
            depth = (rfp - dp) if (rfp is not None and dp is not None) else (dpr or 0)
            drill['zyklus'], drill['tiefe'] = m.group(1), round(abs(depth), 2)
            mcall = (abs(depth) + (sdis or 1), m.group(1))
            if 'MCALL' not in l:
                ref = [0]
                _drill(drill, mcall, F, ref, feedmode, S)
                tmin += ref[0]
                mcall = None
            continue
        if re.match(r'\s*(?:N\d+\s+)?MCALL\s*$', l):
            mcall = None
            continue
        if re.search(r'\bG0?4\b', l):
            m = re.search(r'\bF(\d+\.?\d*)', l)
            tmin += (float(m.group(1)) / 60) if m else 0
            continue
        words = WORD.findall(l)
        fw = [w for w in words if w[0] == 'F']
        if fw:
            F = float(fw[-1][2])
        new = dict(pos)
        ijk = {}
        moved = False
        for k, _, v in words:
            if k in 'XYZ' and not v.startswith('AC'):
                val = float(v)
                if k == 'X' and diamon:
                    val /= 2
                new[k] = val
                moved = True
            elif k in 'IJK':
                ijk[k] = float(v)
        cr = re.search(r'CR=(-?\d+\.?\d*)', l)
        if not moved or 'G53' in l or 'SUPA' in l:
            if 'G53' in l or 'SUPA' in l:
                known = set()
            continue
        if motion == 0 or not known >= {'X', 'Z'}:
            d = math.dist([pos[c] for c in 'XYZ'], [new[c] for c in 'XYZ']) if known >= {'X', 'Z'} else 0
            rap += d
            tmin += d / RAPID
            if mcall:
                r = [0]
                _drill(drill, mcall, F, r, feedmode, S)
                tmin += r[0]
        else:
            if motion == 1:
                d = math.dist([pos[c] for c in 'XYZ'], [new[c] for c in 'XYZ'])
            else:
                d = _arc(pos, new, ijk, cr.group(1) if cr else None, plane, motion)
            cut += d
            if F:
                fdist[F] = fdist.get(F, 0) + d
            if F:
                if feedmode == 94:
                    tmin += d / F
                else:
                    n = S
                    if vc:
                        dia = max(2 * abs(new['X']), 1.0)
                        n = min(vc * 1000 / (math.pi * dia), lims)
                    if n:
                        tmin += d / (F * n)
            zr.append(new['Z'])
            turned = turned or diamon
            xr.append(new['X'] * (2 if diamon else 1))
        known |= {w[0] for w in words if w[0] in 'XYZ'}
        pos = new
    return {'schnittweg': round(cut, 1), 'eilweg': round(rap, 1), 'zeit_s': round(tmin * 60, 1),
            'z': (round(min(zr), 2), round(max(zr), 2)) if zr else None,
            'x': (round(min(xr), 2), round(max(xr), 2)) if xr else None,
            'bohren': drill if drill['n'] else None, 'f_haupt': max(fdist, key=fdist.get) if fdist else None, 'f_verteilung': {str(k): round(v, 1) for k, v in fdist.items()}, 'diamon': turned}


def _drill(drill, mcall, F, out, feedmode=94, n=None):
    drill['n'] += 1
    if F:
        vf = F if feedmode == 94 else (F * n if n else None)
        if vf:
            out[0] = mcall[0] / vf + mcall[0] / RAPID


def _arc(p, q, ijk, cr, plane, motion=3):
    a, b, c = {17: ('X', 'Y', 'Z'), 18: ('Z', 'X', 'Y'), 19: ('Y', 'Z', 'X')}[plane]
    ka, kb = {17: ('I', 'J'), 18: ('K', 'I'), 19: ('J', 'K')}[plane]
    chord = math.dist((p[a], p[b]), (q[a], q[b]))
    lin = abs(q[c] - p[c])
    if cr is not None:
        r = abs(float(cr))
        ang = 2 * math.asin(min(1.0, chord / (2 * r))) if r else 0
        if float(cr) < 0:
            ang = 2 * math.pi - ang
    elif ka in ijk or kb in ijk:
        ca, cb = p[a] + ijk.get(ka, 0), p[b] + ijk.get(kb, 0)
        r = math.dist((p[a], p[b]), (ca, cb))
        a1 = math.atan2(p[b] - cb, p[a] - ca)
        a2 = math.atan2(q[b] - cb, q[a] - ca)
        ang = (a2 - a1) % (2 * math.pi) if motion == 3 else (a1 - a2) % (2 * math.pi)
        if chord < 1e-6:
            ang = 2 * math.pi
    else:
        return math.hypot(chord, lin)
    return math.hypot(r * ang, lin)
