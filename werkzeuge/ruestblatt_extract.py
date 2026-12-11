#!/usr/bin/env python3
"""Rüstblatt-Daten aus EMCO-ARC-Datei, ESPRIT-EDGE-Dokument (.esprit) und optional
Esprit-Werkzeugreport (.prnx) auslesen und als JSON ausgeben.

Aufruf:  python3 -I ruestblatt_extract.py --arc X.arc [--esprit X.esprit] [--prnx X.prnx] -o daten.json
Benötigt: Python 3 (nur Standardbibliothek) und das Programm `gzip` (für LZW/.Z-Streams).
"""
import argparse, gzip, json, re, struct, subprocess, sys, xml.etree.ElementTree as ET

# ---------------------------------------------------------------- ARC
HEAD_KEYS = ['MASCHINE', 'POSTPROZESSOR', 'ARTIKELNUMMER', 'TEILENAME', 'KUNDENNUMMER',
             'ZEICHNUNGSNUMMER', 'ZEICHNUNGSINDEX', 'AUTOR/ERSTELLDATUM', 'SPANNUNG']

def parse_arc(path):
    lines = open(path, encoding='latin-1').read().splitlines()
    res = {'programme': [], 'kopf': {}, 'werkzeugliste_arc': [], 'parameter': {},
           'workpiece': None, 'arbeitsgaenge': []}
    prog = None; cur = None; last_tool = {}
    for i, l in enumerate(lines, 1):
        if l.startswith('%_N_'):
            prog = l[4:]; res['programme'].append(prog); continue
        m = re.match(r'(?:N\d+ )?; ([A-Z/]+):\s+(.*)', l)
        if m and m.group(1) in HEAD_KEYS and prog and prog.endswith('MPF'):
            res['kopf'].setdefault(m.group(1), m.group(2).strip())
        m = re.match(r'; T="([^"]+)" (.*)', l)
        if m and prog == 'TOOLLIST_SPF':
            res['werkzeugliste_arc'].append({'id': m.group(1), 'bezeichnung': m.group(2).strip()})
        if prog == 'PARAMETER_SPF':
            m = re.match(r'N\d+ (R\d+|H\d)=([-\d.]+) ?;? ?(.*)', l)
            if m: res['parameter'][m.group(1)] = {'wert': float(m.group(2)), 'text': m.group(3).strip()}
            m = re.match(r'N\d+ G26 (S\d)=(\d+)', l)
            if m: res['parameter']['G26_' + m.group(1)] = {'wert': int(m.group(2)), 'text': 'Drehzahlbegrenzung'}
        m = re.search(r'WORKPIECE\(([^)]*)\)', l)
        if m and not res['workpiece']: res['workpiece'] = m.group(1)
        m = re.match(r'GROUP_BEGIN\(0,"(\d{3}): ([^"]*)",(\d)', l)
        if m and prog and prog.endswith('MAIN_MPF'):
            cur = {'ag': m.group(1), 'name': m.group(2), 'programm': prog, 'zeile': i,
                   'werkzeug': None, 'werkzeugwechsel': False, 'spindel': None,
                   'schnittdaten': [], 'vorschuebe': set(), 'nullpunkt': set(), 'waitm': [],
                   'hochdruck': False, 'm0': False}
            res['arbeitsgaenge'].append(cur); continue
        if l.startswith('GROUP_END'):
            if cur and cur['werkzeug'] is None and cur['schnittdaten']:
                cur['werkzeug'] = last_tool.get(prog)
            cur = None; continue
        if not cur: continue
        t = re.search(r'\bT="([^"]+)"', l)
        if t and cur['werkzeug'] is None:
            cur['werkzeug'] = t.group(1); last_tool[prog] = t.group(1)
        if re.search(r'\bM0?6\b', l): cur['werkzeugwechsel'] = True
        s = re.search(r'\b(G9[4-7])\b.*?\bS(\d+)\b\s*M0?([345])', l)
        if s: cur['schnittdaten'].append({'modus': s.group(1), 'S': int(s.group(2)), 'M': 'M' + s.group(3)})
        ms = re.search(r'SETMS\((\d)\)', l)
        if ms: cur['spindel'] = int(ms.group(1))
        for f in re.findall(r'\bF(\d+\.\d+|\d{3,})\b', l): cur['vorschuebe'].add(float(f))
        for g in re.findall(r'\bG5[4-9]\b', l): cur['nullpunkt'].add(g)
        if 'MSG(' in l and 'msg' not in cur: cur['msg'] = True
        w = re.search(r'WAITM\((\d+)', l)
        if w and not l.startswith('/'):
            cur['waitm'].append(int(w.group(1)))
            cur.setdefault('waitm_nach' if cur.get('msg') else 'waitm_vor', []).append(int(w.group(1)))
        if 'R57' in l: cur['hochdruck'] = True
        if re.search(r'\bM0\b', l): cur['m0'] = True
    for a in res['arbeitsgaenge']:
        a['vorschuebe'] = sorted(a['vorschuebe']); a['nullpunkt'] = sorted(a['nullpunkt'])
    return res

# ---------------------------------------------------------------- PRNX (DevExpress)
PRNX_COLS = [(0, 'revolver'), (149, 'station'), (213, 'bild'), (303, 'id'), (561, 'art'), (917, 'nr'),
             (997, 'durchmesser'), (1297, 'radius'), (1597, 'laengenkomp'), (1747, 'schneidenlaenge'),
             (2047, 'werkzeuglaenge'), (2347, 'ausfuehrung'), (2531, 'kommentar')]

def parse_prnx(path):
    root = ET.fromstring(gzip.open(path).read().decode('utf-8-sig'))
    rows = []
    for row in root.iter():
        if row.get('BrickType') != 'Row': continue
        r = {}
        for it in row.find('Bricks'):
            x = float(it.get('Rect').split(',')[0])
            col = [c for p, c in PRNX_COLS if x >= p - 1][-1]
            if it.get('BrickType') == 'Label': r[col] = it.get('Text', '')
        if r.get('revolver', '').startswith('Turret'): rows.append(r)
    return rows

# ---------------------------------------------------------------- ESPRIT
def esprit_sections(path):
    d = open(path, 'rb').read()
    idx = [m.start() for m in re.finditer(rb'\x1f\x9d\x90', d)] + [len(d)]
    out = []
    for a, b in zip(idx, idx[1:]):
        p = subprocess.run(['gzip', '-dc'], input=d[a:b], capture_output=True)
        out.append(p.stdout)
    return out

def esprit_modell(path, ziel):
    """Eingebettetes Parasolid-Modell (.x_b, Binary Transmit) aus der .esprit-Datei schreiben. Gibt Pfad oder None zurück."""
    for s in esprit_sections(path):
        i = s.find(b'**ABCDEFGHIJKLMNOPQRSTUVWXYZ')
        if i >= 0:
            open(ziel, 'wb').write(s[i:])
            return ziel
    return None


def utf16_strings(blob):
    res = []
    for m in re.finditer(rb'\xff\xfe\xff(.)', blob, re.S):
        n = m.group(1)[0]
        if not n: continue
        try: res.append(blob[m.end():m.end() + 2 * n].decode('utf-16-le'))
        except UnicodeDecodeError: pass
    return res

def parse_esprit(path):
    secs = esprit_sections(path)
    tech_txt = next((s for s in secs if b'B\x00E\x00G\x00I\x00N\x00_\x00O\x00P\x00E\x00R' in s[:4000]
                     or b'BEGIN_OPERATION' in s[:4000]), b'')
    txt = tech_txt.replace(b'\x00', b'').decode('latin-1')
    tools = {}
    for blk in re.split(r'BEGIN_OPERATION;', txt)[1:]:
        tid = blk.split(';')[1].strip()
        p = {}
        for m in re.finditer(r'^\s*(\w+); (\d+); ([^;]*);', blk, re.M):
            p.setdefault(m.group(1), m.group(3).strip())
        for m in re.finditer(r'BEGIN_STRING; (\d+);;\s*\r?\n\s*:(.*?)\r?\n', blk):
            p['STR_' + m.group(1)] = m.group(2).strip()
        tools[tid] = p
    # Baugruppen: Abschnitt mit Halterketten (enthält alle Werkzeug-IDs als UTF-16-Strings)
    best, chains = 0, {}
    for s in secs:
        st = utf16_strings(s)
        ids = [x for x in st if x in tools]
        # Baugruppen-Abschnitt: jede Werkzeug-ID genau einmal, dazwischen Halternamen
        if ids and len(ids) == len(set(ids)) and len(set(ids)) > best and len(st) > len(ids):
            best, cand = len(set(ids)), st
    if best:
        cur = []
        for x in cand:
            if x in tools: chains[x] = cur; cur = []
            else: cur.append(x)
    gdml = sorted({m.decode('utf-16-le') for s in secs
                   for m in re.findall(rb'(?:[\x20-\x7e]\x00){1,150}\.\x00g\x00d\x00m\x00l\x00', s)})
    def f(p, k):
        try: return round(float(p[k]), 3)
        except (KeyError, ValueError): return None
    out = {}
    for tid, p in tools.items():
        out[tid] = {'kommentar': p.get('STR_7', ''), 'kette': chains.get(tid, []),
                    'durchmesser': f(p, 'ToolDiameter'), 'schneidenlaenge': f(p, 'CuttingLength'),
                    'werkzeuglaenge': f(p, 'ToolLength'), 'gesamtlaenge': f(p, 'OverallLength'),
                    'eckenradius': f(p, 'ToolNoseRadius'), 'versatz_x': f(p, 'ToolOffsetX'),
                    'versatz_y': f(p, 'ToolOffsetY'), 'versatz_z': f(p, 'ToolOffsetZ'),
                    'kuehlung': p.get('NewCoolant'), 'ausfuehrung': p.get('HolderHand'),
                    'schneiden': f(p, 'NumberOfFlutes')}
    return {'werkzeuge': out, 'gdml_pfade': gdml}

# ---------------------------------------------------------------- main
if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--arc', required=True); ap.add_argument('--esprit'); ap.add_argument('--prnx')
    ap.add_argument('-o', default='-')
    a = ap.parse_args()
    data = {'arc': parse_arc(a.arc), 'arc_pfad': a.arc}
    if a.esprit: data['esprit'] = parse_esprit(a.esprit)
    if a.prnx: data['prnx'] = parse_prnx(a.prnx)
    s = json.dumps(data, indent=1, ensure_ascii=False, default=list)
    (sys.stdout.write(s) if a.o == '-' else open(a.o, 'w', encoding='utf-8').write(s))
