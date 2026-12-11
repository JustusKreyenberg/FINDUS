"""Korrekturliste: welches Korrekturregister (Werkzeug + Schneide D) in welche Richtung verändert werden muss,
um ein Prüfmerkmal einzufangen, und welche anderen Merkmale dieselbe Korrektur mitverschiebt.

korrekturen(zuordnung, ags, tools, arc_lines, K) -> Liste Register mit Zeilen
html(k, register, src, K) -> HTML-Seiten (Stil aus gen.py)

Vorzeichen-Annahme (Sinumerik): Verschleiß wird zur Geometrie addiert. Positiver Wert = Werkzeug gilt als
länger/dicker = Schneide bleibt weiter vom Material weg. Einstellbar in layout.json, Abschnitt "korrektur".
"""
import re
from html import escape as E

FORM = re.compile(r'Rundlauf|Planlauf|Koaxial|Parallel|Position|Ebenheit|Rechtwink|Lage\b|Symmetr|Zylinderform|Rundheit|Neigung', re.I)
RAUH = re.compile(r'\bR[za]\b|Rzmax|Rz\s?\d|Ra\s?\d', re.I)
TIEFE = re.compile(r'tief|Grund|Einstich|Absatz', re.I)
DICKE = re.compile(r'Dicke|Gesamtl|Länge|Höhe|Bund', re.I)
BREITE = re.compile(r'Fenster|Breite|Nut|Schlitz|Steg', re.I)
SONST = re.compile(r'^ca\.|Kennzeichn|entgrat|Gravur|Lehr|Sichtfl|Oberfläche|Eloxal|Spiralriefen', re.I)

# ISO 286 (Auszug) – Bereiche bis 120 mm: obere Grenze des Nennmaßbereichs
RANGES = [3, 6, 10, 18, 30, 50, 80, 120]
IT = {6: [6, 8, 9, 11, 13, 16, 19, 22], 7: [10, 12, 15, 18, 21, 25, 30, 35],
      8: [14, 18, 22, 27, 33, 39, 46, 54], 9: [25, 30, 36, 43, 52, 62, 74, 87]}
DEV = {  # Grundabmaß in µm: Bohrung = EI bzw. ES, Welle = es
    'G': ('EI', [2, 4, 5, 6, 7, 9, 10, 12]), 'H': ('EI', [0] * 8),
    'f': ('es', [-6, -10, -13, -16, -20, -25, -30, -36]), 'g': ('es', [-2, -4, -5, -6, -7, -9, -10, -12]),
    'h': ('es', [0] * 8)}
K7 = [0, 3, 5, 6, 6, 7, 9, 10]       # ES für K7
N7 = [-4, -4, -4, -5, -7, -8, -9, -10]  # ES für N7


def iso(d, fit):
    m = re.fullmatch(r'([A-Za-z]{1,2})(\d{1,2})', fit or '')
    if not m or d > 120:
        return None
    l, g = m.group(1), int(m.group(2))
    i = next(j for j, r in enumerate(RANGES) if d <= r)
    if g not in IT:
        return None
    t = IT[g][i]
    if l.upper() == 'JS':
        h = t // 2 if t % 2 == 0 else (t - 1) // 2
        return -h / 1000, h / 1000
    if l == 'K' and g == 7:
        return (K7[i] - t) / 1000, K7[i] / 1000
    if l == 'N' and g == 7:
        return (N7[i] - t) / 1000, N7[i] / 1000
    if l in DEV:
        kind, v = DEV[l]
        e = v[i]
        return ((e) / 1000, (e + t) / 1000) if kind == 'EI' else ((e - t) / 1000, e / 1000)
    return None


def zahl(s):
    return float(s.replace(',', '.').replace('−', '-'))


def merkmal(text):
    """Merkmalstext deuten: art, Nennmaß, Grenzabmaße, Passung"""
    t = text.replace('−', '-')
    if SONST.search(t) or not re.search(r'\d', t):
        return {'art': 'sonst'}
    if FORM.search(t):
        return {'art': 'form'}
    if RAUH.search(t):
        return {'art': 'rauheit'}
    if '°' in t:
        return {'art': 'winkel'}
    m = re.search(r'(Ø|R)?\s?\(?(\d+(?:,\d+)?)\)?\s*(?:(±)\s?(\d+(?:,\d+)?)|([+-]\s?\d+(?:,\d+)?)(?:\s*/?\s*([+-]\s?\d+(?:,\d+)?))?|([A-Za-z]{1,2}\d{1,2})\b)?', t)
    if not m:
        return {'art': 'sonst'}
    pre, nenn = m.group(1), zahl(m.group(2))
    lo = hi = None
    fit = m.group(7)
    if m.group(3):
        lo, hi = -zahl(m.group(4)), zahl(m.group(4))
    elif m.group(5):
        a = zahl(m.group(5).replace(' ', ''))
        b = zahl(m.group(6).replace(' ', '')) if m.group(6) else 0.0
        lo, hi = min(a, b), max(a, b)
    elif fit:
        r = iso(nenn, fit)
        if r:
            lo, hi = r
    art = {'Ø': 'durchmesser', 'R': 'radius'}.get(pre, 'laenge')
    if art == 'laenge' and re.search(r'Fase', t, re.I):
        art = 'fase'
    return {'art': art, 'nenn': nenn, 'lo': lo, 'hi': hi, 'fit': fit, 'ref': t.startswith('(') or '(' + m.group(2) + ')' in t}


def ag_nummern(s):
    out = set()
    for a, b in re.findall(r'(\d{3})(?:\s*[–-]\s*(\d{3}))?', str(s)):
        out |= set(range(int(a), int(b or a) + 1))
    return out


def op_info(lines, ags):
    """je AG: D-Nummer, Fräserradiuskorrektur, Werkzeugachse, Verfahren, Spindelseite"""
    res = {}
    for a in ags:
        i = a['zeile']
        j = i
        while j < len(lines) and not lines[j - 1].startswith('GROUP_END'):
            j += 1
        blk = [re.sub(r'"[^"]*"|;.*', '', l) for l in lines[i - 1:j]]
        Ds = [int(x) for l in blk for x in re.findall(r'(?<![A-Z_])D(\d+)\b', l)]
        D = next((d for d in reversed(Ds) if d), None)
        txt = '\n'.join(blk)
        comp = bool(re.search(r'\bG4[12]\b', txt))
        b = re.search(r'CYCLE800\(([^)]*)\)', txt)
        bwin = None
        if b:
            p = b.group(1).split(',')
            try:
                bwin = float(p[8])
            except (IndexError, ValueError):
                pass
        bm = re.findall(r'\bB(-?\d+(?:\.\d+)?)\b', txt)
        if bm:
            bwin = float(bm[-1])
        dreh = bool(re.search(r'SETMS\([12]\)', txt)) and bool(re.search(r'\bG9[56]\b', txt)) and 'DIAMON' in txt
        bohr = bool(re.search(r'CYCLE8[1-3]', txt))
        res[int(a['ag'])] = {'D': D, 'comp': comp, 'b': bwin, 'dreh': dreh, 'bohr': bohr,
                             'seite': 'GSP' if ('G55' in txt or 'SETMS(2)' in txt) else 'HSP', 'name': a['name'],
                             'wz': a['werkzeug']}
    return res


def regel(m, t, ops, K):
    """Korrekturgröße, Formel, Hinweis für ein Merkmal"""
    art = m['art']
    dreh = any(o['dreh'] for o in ops)
    bohr = t['art'] in ('Bohren', 'Reibahle') or any(o['bohr'] for o in ops)
    comp = any(o['comp'] for o in ops)
    radial = any(o['b'] is not None and abs(o['b']) > 45 for o in ops) and not dreh
    seite = ops[0]['seite'] if ops else 'HSP'
    names = ' '.join(o['name'] for o in ops)
    xd = K.get('x_verschleiss_als_durchmesser', True)
    if art in ('sonst',):
        return None, 'keine Verschleißkorrektur', 'Sicht-/Funktionsprüfung'
    if art == 'form':
        return None, 'nicht über Verschleiß', 'Spannung, Rundlauf Werkzeug/Spindel, Ausrichtung B-Achse, Wärmegang prüfen'
    if art == 'rauheit':
        return None, 'nicht über Verschleiß', 'Schneide wechseln, Vc/f, Eckenradius, Kühlung prüfen'
    if art == 'winkel':
        return None, 'nicht über Verschleiß', 'Winkel kommt aus Programm/Werkzeuggeometrie'
    if art == 'radius':
        if comp and not dreh:
            return 'R', 'nicht direkt', 'Radius aus Fräsergeometrie bzw. Programm; R-Verschleiß verschiebt nur die Lage der Flanken'
        return None, 'nicht über Verschleiß', 'Radius = Schneidenradius bzw. Programmkontur'
    if art == 'durchmesser':
        innen = None
        if m.get('fit'):
            innen = m['fit'][0].isupper()
        elif re.search(r'\bIN\b|BO\b|BOHR|REIB', names) or bohr:
            innen = True
        elif re.search(r'\bAU\b', names):
            innen = False
        if t['art'] in ('Bohren', 'Reibahle') or (bohr and not dreh):
            return None, 'nicht über Verschleiß', 'Ø = Werkzeug-Ø: Bohrer/Reibahle prüfen bzw. tauschen'
        if dreh:
            f = 'Soll − Ist' if xd else '(Soll − Ist) / 2'
            return 'X', f'ΔX = {f}', ('Ø zu groß → X negativ, Ø zu klein → X positiv' + ('' if xd else ' (Radiuswert)'))
        if comp:
            if innen is False:
                return 'R', 'ΔR = (Soll − Ist) / 2', 'Ø zu groß → R negativ, Ø zu klein → R positiv'
            return 'R', 'ΔR = (Ist − Soll) / 2', 'Bohrung zu klein → R negativ, zu groß → R positiv'
        return None, 'nicht über Verschleiß', 'Bahn ohne G41/G42: Radius-Verschleiß wirkt nicht. Korrektur nur in Esprit (Aufmaß/WZ-Ø) oder Werkzeug tauschen'
    if art == 'fase':
        if dreh:
            return 'Z', 'ΔZ ≈ Ist − Soll', 'Fase zu klein → Z negativ (Fasen-Drehen nur näherungsweise)'
        return 'L', 'ΔL = Ist − Soll', 'Fase zu klein → L negativ (Fasenfräser 90°: Fasenbreite ändert sich etwa um ΔL)'
    # Längen
    if BREITE.search(m.get('text', '')) and not dreh:
        if comp:
            return 'R', 'ΔR = (Ist − Soll) / 2', 'zu schmal → R negativ, zu breit → R positiv (beide Flanken)'
        return None, 'nicht über Verschleiß', 'Bahn ohne G41/G42: Radius-Verschleiß wirkt nicht. Breite nur in Esprit (Aufmaß/WZ-Ø) korrigierbar'
    tiefe = bool(TIEFE.search(m.get('text', '')))
    dicke = bool(DICKE.search(m.get('text', '')))
    if dreh:
        side = 'GSP' if seite == 'GSP' else 'HSP'
        if tiefe:
            return 'Z', 'ΔZ = Ist − Soll', f'Tiefe ab Stirnseite ({side}): zu flach → Z negativ'
        if dicke:
            return 'Z', 'ΔZ = Soll − Ist', f'Länge/Dicke bis zur gedrehten Fläche ({side}): zu kurz → Z positiv'
        return 'Z', 'ΔZ = ± (Soll − Ist)', 'Richtung hängt davon ab, ob die Fläche das Maß verlängert oder verkürzt (siehe Zeichnung): positiver Z-Wert = Fläche bleibt weiter vom Futter weg'
    if bohr:
        return 'L', 'ΔL = Ist − Soll', 'Bohrtiefe zu flach → L negativ'
    if BREITE.search(m.get('text', '')) and not comp:
        return None, 'nicht über Verschleiß', 'Bahn ohne G41/G42 (Fenster über C-Achse): Breite aus Werkzeug-Ø und Programm, nur in Esprit korrigierbar'
    achse = 'radial (B90)' if radial else 'axial'
    if tiefe:
        return 'L', 'ΔL = Ist − Soll', f'Werkzeugachse {achse}: zu flach → L negativ'
    if dicke:
        return 'L', 'ΔL = Soll − Ist', f'Werkzeugachse {achse}: Restdicke zu dünn → L positiv'
    if comp:
        return 'R/L', 'je nach Fläche', f'Flanke (G41/G42) über R, Boden über L (Achse {achse}); positiver Wert = weniger Material weg'
    return 'L', 'ΔL = ± (Soll − Ist)', f'Werkzeugachse {achse}: positiver L-Wert = Werkzeug bleibt weiter weg (weniger tief)'


def korrekturen(Z, ags, tools, lines, K):
    ops = op_info(lines, ags)
    T = {t['id']: t for t in tools}
    rows = []
    for nr, v in sorted(Z.items(), key=lambda kv: int(kv[0])):
        wz = v.get('werkzeug')
        if wz in (None, 'ALLG') or wz not in T:
            continue
        nums = ag_nummern(v.get('ag', ''))
        o = [ops[n] for n in sorted(nums) if n in ops and ops[n]['wz'] == wz] or [x for x in ops.values() if x['wz'] == wz]
        m = merkmal(v.get('merkmal', ''))
        m['text'] = v.get('merkmal', '')
        achse, formel, hinweis = regel(m, T[wz], o, K)
        Ds = sorted({x['D'] for x in o if x['D']})
        rows.append({'nr': nr, 'merkmal': v.get('merkmal', ''), 'm': m, 'wz': wz, 'D': Ds, 'ags': sorted(n for n in nums if n in ops and ops[n]['wz'] == wz) or sorted(nums),
                     'achse': achse, 'formel': formel, 'hinweis': hinweis, 'sich': v.get('sicherheit', 'u'),
                     'comp': any(x['comp'] for x in o), 'turret': T[wz]['turret']})
    # Register = Werkzeug + D; beeinflusste Merkmale = gleiche Register + gleiche Achse
    reg = {}
    for r in rows:
        key = (r['wz'], tuple(r['D']))
        reg.setdefault(key, []).append(r)
    for r in rows:
        same = [x['nr'] for x in reg[(r['wz'], tuple(r['D']))] if x is not r and x['achse'] and r['achse'] and set(x['achse'].split('/')) & set(r['achse'].split('/'))]
        r['mit'] = same
    order = [t['id'] for t in tools]
    out = []
    for (wz, D), rr in sorted(reg.items(), key=lambda kv: (order.index(kv[0][0]) if kv[0][0] in order else 99, kv[0][1])):
        alle = sorted(n for n, x in ops.items() if x['wz'] == wz and (not D or x['D'] in D))
        nocomp = sorted(n for n in alle if not ops[n]['comp'] and not ops[n]['dreh'] and not ops[n]['bohr'])
        out.append({'wz': wz, 'D': list(D), 'turret': T[wz]['turret'], 'art': T[wz]['art'], 'rows': rr, 'alle_ags': alle,
                    'ohne_comp': nocomp if any(r['achse'] and 'R' in r['achse'] for r in rr) else [],
                    'andere_D': sorted({x['D'] for x in ops.values() if x['wz'] == wz and x['D'] and x['D'] not in D})})
    return out


def _f(x, n=3):
    return ('' if x is None else f'{x:+.{n}f}'.replace('.', ','))


def _grenz(m):
    if m.get('lo') is None or m.get('nenn') is None:
        return ''
    lo, hi = m['nenn'] + m['lo'], m['nenn'] + m['hi']
    mid = (lo + hi) / 2
    return f'{lo:.3f} … {hi:.3f}<br><small class="muted">Mitte {mid:.3f}</small>'.replace('.', ',')


def _rng(nums):
    if not nums:
        return '–'
    out, s, p = [], nums[0], nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == p + 1:
            p = n
            continue
        out.append(f'{s:03d}' if s == p else f'{s:03d}–{p:03d}')
        if n is not None:
            s = p = n
    return ', '.join(out)


def html(k, regs, src, K, schriftfeld, page, maschine=''):
    xd = K.get('x_verschleiss_als_durchmesser', True)
    intro = f'''<div class="sheet"><div class="head"><div><p class="muted" style="margin:0 0 4px">Korrekturliste · Maße einfangen über Verschleißkorrektur</p>
<h1>{E(k.get("ARTIKELNUMMER", ""))} · Korrekturen je Werkzeug</h1></div><div class="doc">{E(maschine)}<br>Stand {E(src.get("stand", ""))}</div></div>
<div class="note"><b>So lesen:</b> Je Korrekturregister (Werkzeug + Schneide D) stehen die Merkmale, die es erzeugt. <b>Achse</b> = welcher Verschleißwert:
X (Drehen, {"Durchmesserwert" if xd else "Radiuswert"}), Z (Drehen), R (Fräserradius, nur wirksam mit G41/G42), L (Werkzeuglänge entlang der Werkzeugachse).
<b>Formel</b> liefert den Wert, um den der Verschleiß <i>zusätzlich</i> geändert wird; Ziel ist die Toleranzmitte.
<b>Beeinflusst</b> = andere Merkmale, die sich mit derselben Korrektur verschieben.</div>
<div class="warn"><b>Vorzeichen-Annahme:</b> Positiver Verschleiß = Werkzeug gilt als länger/dicker, die Schneide bleibt weiter vom Material weg
(Ø außen und innen größer, Planflächen bleiben stehen, Fräsbahnen weiter von der Kontur). Bitte einmal je Revolverseite mit einer kleinen Korrektur bestätigen
und Abweichungen in layout.json → „korrektur“ eintragen.</div>'''
    pages, body = [], []
    for g in regs:
        fix = [r for r in g['rows'] if r['achse']]
        rest = [r for r in g['rows'] if not r['achse']]
        g['_n'] = 1.5 * len(fix) + (len(rest) + 3) // 4 + 2
        rows = ''.join(
            f'<tr><td class="n"><b>{E(r["nr"])}</b></td><td>{E(r["merkmal"])}{" <small class=muted>(Hilfsmaß)</small>" if r["m"].get("ref") else ""}</td>'
            f'<td class="n">{_grenz(r["m"])}</td><td><b>{E(r["achse"] or "–")}</b></td><td>{E(r["formel"])}<br><small class="muted">{E(r["hinweis"])}</small></td>'
            f'<td>{", ".join(E(x) for x in r["mit"]) or "–"}</td><td>{_rng(r["ags"])}{" ?" if r["sich"] == "u" else ""}</td></tr>' for r in fix)
        tab = (f'<div class="scroll"><table class="ag"><thead><tr><th class="n">Nr</th><th>Merkmal</th><th class="n">Grenzmaße</th><th>Achse</th><th>Korrektur</th><th>Beeinflusst</th><th>AG</th></tr></thead>'
               f'<tbody>{rows}</tbody></table></div>') if fix else ''
        if rest:
            grp = {}
            for r in rest:
                grp.setdefault(r['hinweis'], []).append(r)
            tab += ''.join(f'<p style="margin:4px 0 0"><b>Ohne Verschleißkorrektur:</b> {"; ".join(E(r["nr"] + " " + r["merkmal"]) for r in rr)} <small class="muted">→ {E(h)}</small></p>'
                           for h, rr in grp.items())
        notes = []
        if g['andere_D']:
            notes.append(f'Das Werkzeug arbeitet in anderen AG mit D{", D".join(map(str, g["andere_D"]))}. Diese Maße bleiben von dieser Korrektur unberührt.')
        if g['ohne_comp']:
            notes.append(f'AG {_rng(g["ohne_comp"])} fahren ohne G41/G42: eine R-Korrektur wirkt dort nicht.')
        notes.append(f'Dieselbe Korrektur wirkt in allen AG mit diesem Register: {_rng(g["alle_ags"])}.')
        body.append(f'''<section class="card"><div class="ch"><span class="id">{E(g["wz"])}{" · D" + ", D".join(map(str, g["D"])) if g["D"] else ""}</span>
<span>{E(g["art"])} · {"Frässpindel (Kanal 1)" if g["turret"] == "Turret1" else "Revolver (Kanal 2)"}</span></div><div class="cb">
{tab}{"".join(f'<p class="muted" style="margin:4px 0 0">{E(n)}</p>' for n in notes)}</div></section>''')
    # auf Blätter verteilen: grob nach Zeilenzahl
    cur, cnt = [], 0
    lim = K.get('zeilen_je_blatt', 34)
    first = True
    for g, b in zip(regs, body):
        n = g['_n'] + 2
        if cur and cnt + n > (lim - 8 if first else lim):
            pages.append(cur)
            cur, cnt, first = [], 0, False
        cur.append(b)
        cnt += n
    if cur:
        pages.append(cur)
    total = len(pages)
    html_ = ''
    for i, p in enumerate(pages):
        head = intro if i == 0 else '<div class="sheet">'
        html_ += head + ''.join(p) + schriftfeld(k, 'Korrekturliste', i + 1, total) + '</div>'
    return page(f'Korrekturliste {k.get("ARTIKELNUMMER", "")}', html_)
