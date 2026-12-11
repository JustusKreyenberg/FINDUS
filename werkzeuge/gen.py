#!/usr/bin/env python3
"""Erzeugt aus den Rüstblatt-Daten (JSON von ruestblatt_extract.py) zwei druckbare HTML-Dateien:
   1. Werkzeugraum: Zusammenbau und Einstellmaße je Werkzeug
   2. Rüstblatt Maschine: Spannung, Revolver, Magazin, Ablauf, Prüfpunkte
Aufruf: python3 -I gen.py daten.json ausgabeordner
"""
import html, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from holders import parse_hsk, describe_bmt
from nc_analyse import analyse as nc_analyse
from komponenten import match as kmatch, describe as kdescribe
from draw import draw_hsk, draw_bmt_station, fmt, SOLL, INK, GREY, HOLD, HOLD2

E = html.escape
LIB = None


def num(s):
    if s in (None, ''):
        return None
    m = re.search(r'[-\d]+(?:[.,]\d+)?', str(s))
    return float(m.group(0).replace(',', '.')) if m else None


# ---------------------------------------------------------------- Daten zusammenführen
def build(d):
    arc, esp = d['arc'], d['esprit']['werkzeuge']
    prnx = {r['id']: r for r in d.get('prnx', [])}
    k = arc['kopf']
    ags = arc['arbeitsgaenge']
    # Werkzeug -> AG-Liste, Hochdruck
    last = {}
    for a in ags:
        if a['werkzeug']:
            last[a['programm']] = a['werkzeug']
        elif (a['schnittdaten'] or a['vorschuebe']) and not re.search(r'PARKEN|UEBERGABE|LOESEN|ENTNEHMEN', a['name']):
            a['werkzeug'] = last.get(a['programm'])
    use, hd = {}, set()
    for a in ags:
        if a['werkzeug'] and (a['schnittdaten'] or a['vorschuebe']):
            use.setdefault(a['werkzeug'], []).append(a)
            if a['hochdruck']:
                hd.add(a['werkzeug'])
    tools = []
    order = [t['id'] for t in arc['werkzeugliste_arc']]
    for i, tid in enumerate(order):
        e, p = esp.get(tid, {}), prnx.get(tid, {})
        st = int(p.get('station') or 0)
        turret = p.get('revolver', 'Turret1' if i < 16 else 'Turret2')
        D = e.get('durchmesser') or num(p.get('durchmesser'))
        name_al = re.search(r'AL ?= ?(\d+)|AL(\d+)', (e.get('kommentar', '') + ' ' + p.get('kommentar', '')))
        t = {'id': tid, 'turret': turret, 'station': st, 'art': p.get('art', ''),
             'bez': p.get('kommentar') or e.get('kommentar', ''), 'kette': e.get('kette', []),
             'D': D, 'R': e.get('eckenradius'), 'cl': e.get('schneidenlaenge') or num(p.get('schneidenlaenge')),
             'wl': e.get('werkzeuglaenge'), 'vx': e.get('versatz_x') or 0, 'vz': e.get('versatz_z') or 0,
             'ausf': p.get('ausfuehrung', ''), 'hd': tid in hd, 'z': e.get('schneiden'),
             'al_name': float(next(g for g in name_al.groups() if g)) if name_al else None,
             'ags': use.get(tid, [])}
        tools.append(t)
    return k, ags, tools, arc


def nice(s):
    w = s.split()
    return ' '.join([w[0].capitalize() if w and w[0].isupper() else (w[0] if w else '')] + [x.lower() if x.isupper() and x.isalpha() else x for x in w[1:]])


def ag_range(ags):
    if not ags:
        return '–'
    nums = [int(a['ag']) for a in ags]
    out, start, prev = [], nums[0], nums[0]
    for n in nums[1:] + [None]:
        if n is not None and n == prev + 1:
            prev = n
            continue
        out.append(f'{start:03d}' if start == prev else f'{start:03d}–{prev:03d}')
        if n is not None:
            start = prev = n
    return ', '.join(out)


def checks_hsk(t, h):
    msgs = []
    L = abs(t['vz'])
    if L < 1:
        msgs.append('Einstellmaß in Esprit = 0: Werkzeug ist nicht vermessen. Ausspannung laut Name verwenden und in Esprit nachtragen.')
    else:
        al = L - h['A']
        if t['al_name'] and abs(al - t['al_name']) > 0.6:
            msgs.append(f'Ausspannung aus Maßkette {fmt(al, 1)} ≠ AL {fmt(t["al_name"], 0)} im Werkzeugnamen.')
    if h.get('d') and t['D'] and h['typ'] == 'schrumpf' and t['D'] > h['d'] + 0.5 and t['art'] in ('Schaftfräser',):
        msgs.append(f'Werkzeug Ø{fmt(t["D"], 0)} im Schrumpffutter Ø{h["d"]}: Schaft-Ø prüfen.')
    if h.get('d') and t['D'] and h['typ'] == 'schrumpf' and h['d'] - t['D'] > 1.5:
        msgs.append(f'Schrumpffutter Ø{h["d"]} für Werkzeug Ø{fmt(t["D"], 1)}: Schaft-Ø prüfen.')
    m = re.search(r'#(\d+)', h['name'])
    if m and m.group(1) != t['id']:
        msgs.append(f'Futter ist für Werkzeug #{m.group(1)} angelegt, nicht für {t["id"]}.')
    return msgs


# ---------------------------------------------------------------- gemeinsames CSS
CSS = """
/* VOICE work: technische Fertigungsunterlage, ruhig und präzise
   IDEA ein DIN-A4-Zeichnungsblatt mit Schriftfeld, wie es im Werkzeugraum und an der Maschine liegt
   PICTURE Zusammenbauzeichnungen mit Maßkette, Revolverplan, Spannsituation
   COLOUR Papierweiß, Tusche-Schwarz, Aluminiumgrau, ein Signal-Orange nur für Sollmaße
   TYPE Geist 600 für Titel und Werte, Geist 400 für Text
   LAYOUT A4-Blätter untereinander auf grauer Unterlage; am Telefon einspaltig, Zeichnungen volle Breite */
:root{color-scheme:light dark;--desk:light-dark(#cfd2d6,#1d1f22);--paper:#fff;--ink:#15171a;--grey:#6c727b;--line:#c9cdd2;--alu:#eceef0;--soll:#e8590c}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--desk);color:var(--ink);font:14px/1.45 Geist,Inter,Arial,sans-serif;overflow-x:clip}
.sheet{background:var(--paper);color:var(--ink);width:min(210mm,100% - 32px);margin:24px auto;padding:12mm 12mm 10mm;box-shadow:0 1px 0 rgba(0,0,0,.08)}
.sheet+.sheet{margin-top:16px}
h1{font-size:30px;line-height:1.05;letter-spacing:-.02em;margin:0;font-weight:600;text-wrap:balance}
h2{font-size:18px;margin:18px 0 8px;font-weight:600;letter-spacing:-.01em}
h3{font-size:15px;margin:0;font-weight:600}
.muted{color:var(--grey)}
.soll{color:var(--soll);font-weight:600;font-variant-numeric:tabular-nums}
table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid var(--line);padding:4px 6px;text-align:left;vertical-align:top}
th{font-weight:600;font-size:12px;color:var(--grey);border-bottom:1.5px solid var(--ink)}
td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
.scroll{overflow-x:auto}
.tb{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));border:1.5px solid var(--ink);margin-top:10px}
.tb div{padding:4px 7px;border-right:1px solid var(--line);border-bottom:1px solid var(--line)}
.tb div:nth-child(4n){border-right:0}
.tb b{display:block;font-size:11px;color:var(--grey);font-weight:500}
.tb span{font-weight:600;overflow-wrap:anywhere}
.head{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;border-bottom:2px solid var(--ink);padding-bottom:8px}
.head .doc{font-size:13px;color:var(--grey);text-align:right}
.note{border:1px solid var(--line);background:var(--alu);padding:8px 10px;margin-top:8px}
.warn{border:1.5px solid var(--soll);padding:6px 9px;margin-top:6px}
.warn b{color:var(--soll)}
.fill{display:inline-block;min-width:14mm;border-bottom:1px solid var(--ink);height:1.2em}
figure{margin:6px 0 0}
figure svg{width:100%;height:auto;display:block;max-height:82mm}
figcaption{font-size:11.5px;color:var(--grey);margin-top:2px}
.foot{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap;border-top:1px solid var(--ink);margin-top:12px;padding-top:5px;font-size:11px;color:var(--grey)}
@media(max-width:600px){.sheet{padding:16px}.tb{grid-template-columns:repeat(2,minmax(0,1fr))}.tb div:nth-child(4n){border-right:1px solid var(--line)}.tb div:nth-child(2n){border-right:0}h1{font-size:24px}table{font-size:12.5px}th,td{padding:4px 3px}}
@media print{body{background:#fff;font-size:10.5px}h1{font-size:22px}h2{font-size:13.5px;margin:9px 0 4px}h3{font-size:12px}th,td{padding:2px 4px}th{font-size:9.5px}figure svg{max-height:54mm}figcaption{font-size:9px}.tb div{padding:2px 6px}.tb b{font-size:9px}.warn{padding:3px 7px;margin-top:3px}.note{padding:5px 8px}.foot{font-size:9px;margin-top:8px}.fill{height:1.1em}.sheet{margin:0;width:auto;box-shadow:none;padding:0;break-after:page}@page{size:A4;margin:11mm}}
"""


LAYOUT = {}


def lay(sec, key, default):
    return LAYOUT.get(sec, {}).get(key, default)


def set_layout(L):
    """layout.json übernehmen: Farben, Schrift, Zeichnungsgrößen, Seitenfolge."""
    global LAYOUT, CSS, EXTRA, SOLL, INK, GREY
    import draw
    LAYOUT = L or {}
    a = LAYOUT.get('allgemein', {})
    m = {'--desk:light-dark(#cfd2d6,#1d1f22)': f"--desk:light-dark({a.get('farbe_unterlage_hell', '#cfd2d6')},{a.get('farbe_unterlage_dunkel', '#1d1f22')})",
         '--paper:#fff': f"--paper:{a.get('farbe_papier', '#fff')}", '--ink:#15171a': f"--ink:{a.get('farbe_tusche', '#15171a')}",
         '--grey:#6c727b': f"--grey:{a.get('farbe_grau', '#6c727b')}", '--line:#c9cdd2': f"--line:{a.get('farbe_linie', '#c9cdd2')}",
         '--alu:#eceef0': f"--alu:{a.get('farbe_alu', '#eceef0')}", '--soll:#e8590c': f"--soll:{a.get('farbe_soll', '#e8590c')}"}
    for k, v in m.items():
        CSS = CSS.replace(k, v)
    w = LAYOUT.get('werkzeugraum', {})
    CSS = CSS.replace('figure svg{max-height:54mm}', f"figure svg{{max-height:{w.get('zeichnung_max_hoehe_druck_mm', 54)}mm}}")
    EXTRA = EXTRA.replace('.bmt svg{max-height:44mm}', f".bmt svg{{max-height:{w.get('station_max_hoehe_druck_mm', 44)}mm}}")
    SOLL = draw.SOLL = a.get('farbe_soll', SOLL)
    INK = draw.INK = a.get('farbe_tusche', INK)
    GREY = draw.GREY = a.get('farbe_grau', GREY)


def page(title, body):
    font = lay('allgemein', 'schrift', 'Geist')
    css = (CSS + EXTRA).replace('Geist,', f'{font},') if font != 'Geist' else CSS + EXTRA
    return ('<!DOCTYPE html><html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>{E(title)}</title><link rel="preconnect" href="https://fonts.googleapis.com">'
            f'<link href="https://fonts.googleapis.com/css2?family={font.replace(" ", "+")}:wght@400;500;600&display=swap" rel="stylesheet">'
            f'<style>{css}</style></head><body>{body}</body></html>')


EXTRA = """
.card{border:1.5px solid var(--ink);margin-top:10px;break-inside:avoid}
.card+.card{margin-top:12px}
@media print{.card .ch{padding:3px 8px}.card .ch .id{font-size:16px}.card .cb{padding:2px 8px 5px}.big{font-size:15px}.cols{gap:10px;margin-top:3px}.rev svg{max-height:68mm}.bmt svg{max-height:44mm}}
.card .ch{display:flex;justify-content:space-between;align-items:baseline;gap:12px;flex-wrap:wrap;padding:6px 9px;border-bottom:1px solid var(--ink);background:var(--alu)}
.card .ch .id{font-size:22px;font-weight:600;letter-spacing:-.01em}
.card .cb{padding:4px 9px 8px}
.cols{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:14px;margin-top:6px}
@media(max-width:600px){.cols{grid-template-columns:minmax(0,1fr)}}
.big{font-size:20px}
.seg td{vertical-align:top}
.seg td:first-child{white-space:nowrap;font-weight:600}
.ag td{font-size:12.5px}
@media print{.ag td{font-size:9.5px;padding:1.5px 3px}}
.chip{display:inline-block;white-space:nowrap;margin:1px 10px 1px 0;font-variant-numeric:tabular-nums}
.lane small{color:var(--grey)}
"""


def schriftfeld(k, doc, sheet_no, total):
    return (f'<div class="foot"><span>{E(k.get("ARTIKELNUMMER", ""))} Index {E(k.get("ZEICHNUNGSINDEX", ""))} · {E(k.get("TEILENAME", ""))} · {E(lay("allgemein", "maschine", "Maschine 7193"))}</span>'
            f'<span>{doc} · Blatt {sheet_no}/{total}</span></div>')


# ---------------------------------------------------------------- 1. Werkzeugraum
def werkzeugraum(k, tools, src):
    cards = []
    t1 = [t for t in tools if t['turret'] == 'Turret1']
    for pos, t in enumerate(t1, 1):
        h = parse_hsk(t['kette'])
        L = abs(t['vz'])
        Ldraw = L if L > 1 else h['A'] + (t['al_name'] or t['wl'] or 20)
        art = t['art'] or 'Schaftfräser'
        D = t['D'] or (5 if 'D5' in t['bez'] else 6)
        svg = draw_hsk({'L_label': None if L > 1 else f'L ≈ {fmt(Ldraw, 0)} (aus AL im Namen, in Esprit fehlt)', 'L': Ldraw, 'D': D, 'cl': t['cl'], 'art': art, 'x_off': t['vx'] if h['typ'] == 'weldon' else 0}, h)
        parts = [('1', 'Aufnahme', h['text'])]
        if h['typ'] == 'weldon' and h.get('stange'):
            stg = h['stange'].replace('_', '-')
            if LIB:
                hits, art = kmatch(h['stange'], LIB)
                if len(hits) == 1:
                    a, b, n = kdescribe(hits[0], art)
                    stg = f'{a} · {b}'
            parts = [('1', 'Aufnahme', f'Weldon-Aufnahme HSK-A63, Ø{h["d"]}'), ('2', 'Bohrstange', stg)]
        parts.append((str(len(parts) + 1), 'Werkzeug', f'{t["id"]} · {art} · {t["bez"]}'))
        al = L - h['A'] if L > 1 else None
        soll = [('Einstellmaß L', f'<span class="soll big">{fmt(L)}</span>' if L > 1 else '<span class="soll">fehlt</span>', '±0,02')]
        if h['typ'] == 'weldon' and t['vx']:
            soll.append(('Schneide X (radial)', f'<span class="soll">{fmt(t["vx"])}</span>', ''))
        soll.append(('Ausspannung (L − A)', fmt(al, 1) if al is not None else '–', f'Name: AL {fmt(t["al_name"], 0)}' if t['al_name'] else ''))
        soll.append(('Durchmesser', f'Ø{fmt(D, 1 if D % 1 else 0)}' if art != 'Schneidplatte' else f'R{fmt(t["R"] or 0, 1)}', ''))
        warn = ''.join(f'<div class="warn"><b>Prüfen:</b> {E(m)}</div>' for m in checks_hsk(t, h))
        cards.append(f'''<section class="card"><div class="ch"><span class="id">{E(t["id"])}</span>
<span>{E(art)} · Frässpindel HSK-A63 · Einsatz {pos} von {len(t1)}{" · <b>Hochdruck</b>" if t["hd"] else ""}</span></div>
<div class="cb"><figure>{svg}<figcaption>Schematisch, Hauptmaße maßstäblich. {E(h["quelle"])}. Maßkette L aus Esprit.</figcaption></figure>
<div class="cols"><div><h3>Stückliste</h3><table><thead><tr><th>Pos</th><th>Teil</th><th>Bezeichnung</th></tr></thead><tbody>
{"".join(f"<tr><td>{p}</td><td>{E(a)}</td><td>{E(b)}</td></tr>" for p, a, b in parts)}</tbody></table>
<p class="muted" style="margin:6px 0 0">Arbeitsgänge {ag_range(t["ags"])}</p></div>
<div><h3>Einstellwerte</h3><table><thead><tr><th>Maß</th><th class="n">Soll</th><th class="n">Ist</th></tr></thead><tbody>
{"".join(f'<tr><td>{a}<br><small class="muted">{c}</small></td><td class="n">{b}</td><td class="n"><span class="fill"></span></td></tr>' for a, b, c in soll)}
</tbody></table><table style="margin-top:6px"><tr><td>Eingestellt</td><td style="width:45%"><span class="fill" style="width:100%"></span></td><td>Datum</td><td style="width:25%"><span class="fill" style="width:100%"></span></td></tr></table></div></div>{warn}</div></section>''')
    # Turret 2: je Revolverstation eine Karte
    t2 = [t for t in tools if t['turret'] == 'Turret2']
    stations = {}
    for t in t2:
        st = t['station'] - 12 if t['station'] > 12 else t['station']
        stations.setdefault(st, []).append(t)
    for st in sorted(stations):
        its = stations[st]
        items = []
        for t in its:
            radial = t['art'] in ('Schneidplatte', 'Stechplatte') and t['id'] != 'ECO_D12'
            D = t['D'] or 6
            if t['id'] == 'ECO_D12':
                D = 12
            items.append({'id': t['id'], 'X': abs(t['vx']), 'Z': t['vz'], 'modus': 'radial' if radial else 'axial',
                          'D': D, 'sd': 6 if t['id'] in ('F_6_GSP',) else None, 'art': 'Bohren' if t['id'] == 'ECO_D12' else t['art']})
        svg = draw_bmt_station(items)
        rows = []
        for t in its:
            for j, (raw, c) in enumerate(zip(t['kette'], describe_bmt(t['kette']))):
                inv = ''
                if LIB:
                    hits, art = kmatch(raw, LIB)
                    if len(hits) == 1:
                        a, b, n = kdescribe(hits[0], art)
                        inv = f'<br><b>{E(a)}</b> <small class="muted">{E(b)}{" · " + E(n) if n else ""}</small>'
                    elif hits:
                        inv = '<br><small><b class="soll">Im Bestand mehrdeutig:</b> ' + '; '.join(E(kdescribe(h, art)[0]) + ' (' + E(kdescribe(h, art)[1]) + ')' for h in hits) + '</small>'
                    else:
                        inv = '<br><small class="muted">nicht in der Inventarliste</small>'
                rows.append(f'<tr><td>{E(t["id"]) if j == 0 else ""}</td><td>{E(c)}{inv}</td></tr>')
            rows.append(f'<tr><td></td><td>Schneide: {E(t["bez"])}</td></tr>')
        soll = ''.join(f'<tr><td>{E(t["id"])}<br><small class="muted">{"HSP-Seite" if t["vz"] < 0 else "GSP-Seite"}{", Platz " + str(t["station"]) + " in Esprit" if t["station"] > 12 else ""}</small></td>'
                       f'<td class="n"><span class="soll">{fmt(abs(t["vx"]))}</span></td><td class="n"><span class="soll">{fmt(abs(t["vz"]))}</span></td>'
                       f'<td class="n">{("R" + fmt(t["R"], 1)) if t["R"] else ("Ø" + fmt(12 if t["id"] == "ECO_D12" else (t["D"] or 0), 0))}</td><td class="n"><span class="fill" style="min-width:12mm"></span></td></tr>' for t in its)
        cards.append(f'''<section class="card"><div class="ch"><span class="id">Station {st}</span>
<span>Unterer Revolver BMT55 · {" + ".join(E(t["id"]) for t in its)}</span></div>
<div class="cb"><figure class="bmt">{svg}<figcaption>Schematisch. Bezugspunkt = Mitte der BMT55-Schnittstelle. X und Z aus Esprit (WZG-Versatz).</figcaption></figure>
<div class="cols"><div><h3>Stückliste</h3><table><thead><tr><th>WZ</th><th>Teil</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<div><h3>Einstellwerte</h3><table><thead><tr><th>WZ</th><th class="n">X</th><th class="n">Z</th><th class="n">R/Ø</th><th class="n">Ist</th></tr></thead><tbody>{soll}</tbody></table>
<table style="margin-top:6px"><tr><td>Eingestellt</td><td style="width:45%"><span class="fill" style="width:100%"></span></td><td>Datum</td><td style="width:25%"><span class="fill" style="width:100%"></span></td></tr></table></div></div></div></section>''')
    # Blätter: 2 Karten je Blatt
    per = lay('werkzeugraum', 'karten_je_blatt', 2)
    sheets = [cards[i:i + per] for i in range(0, len(cards), per)]
    total = len(sheets) + 1
    cover = f'''<div class="sheet"><div class="head"><div><p class="muted" style="margin:0 0 4px">Werkzeugraum · Zusammenbau und Einstellmaße</p>
<h1>{E(k.get("ARTIKELNUMMER", ""))} {E(nice(k.get("TEILENAME", "")))}</h1></div>
<div class="doc">Maschine 7193<br>EMCO Hyperturn 65 Powermill<br>Stand {E(src["stand"])}</div></div>
<div class="tb"><div><b>Artikel / Index</b><span>{E(k.get("ARTIKELNUMMER", ""))} / {E(k.get("ZEICHNUNGSINDEX", ""))}</span></div>
<div><b>Werkzeuge</b><span>{len(t1)} Frässpindel · {len(t2)} Revolver</span></div>
<div><b>Programmierer</b><span>{E(k.get("AUTOR/ERSTELLDATUM", ""))}</span></div><div><b>Quelle</b><span>{E(src["esprit"])}</span></div></div>
<h2>Übersicht</h2><div class="scroll"><table><thead><tr><th>#</th><th>WZ-ID</th><th>Aufnahme</th><th class="n">Ø</th><th class="n">Soll L / X</th><th class="n">Z</th><th>Prüfen</th></tr></thead><tbody>
{"".join(_ov_row(i, t) for i, t in enumerate(tools, 1))}</tbody></table></div>
<div class="note">Sollmaße in <span class="soll">Orange</span> stammen aus Esprit (WZG-Versatz). Frässpindel: L = HSK-Planfläche bis Werkzeugspitze. Revolver: X/Z ab Mitte BMT55-Schnittstelle. Konturen sind schematisch.</div>
{schriftfeld(k, "Werkzeugraum", 1, total)}</div>'''
    body = cover + ''.join(f'<div class="sheet">{"".join(s)}{schriftfeld(k, "Werkzeugraum", i + 2, total)}</div>' for i, s in enumerate(sheets))
    return page(f'Werkzeugraum {k.get("ARTIKELNUMMER", "")}', body)


def _ov_row(i, t):
    if t['turret'] == 'Turret1':
        h = parse_hsk(t['kette'])
        chk = checks_hsk(t, h)
        return (f'<tr><td class="n">{i}</td><td><b>{E(t["id"])}</b></td><td>{E(h["text"])}</td><td class="n">{fmt(t["D"] or 0, 1 if (t["D"] or 0) % 1 else 0) if t["D"] else "–"}</td>'
                f'<td class="n"><span class="soll">{fmt(abs(t["vz"])) if abs(t["vz"]) > 1 else "fehlt"}</span></td><td class="n">–</td><td>{"ja" if chk else ""}</td></tr>')
    st = t['station'] - 12 if t['station'] > 12 else t['station']
    return (f'<tr><td class="n">{i}</td><td><b>{E(t["id"])}</b></td><td>Station {st}: {E(" → ".join(t["kette"]))}</td><td class="n">{("R" + fmt(t["R"], 1)) if t["R"] else ("Ø" + fmt(t["D"] or 0, 0))}</td>'
            f'<td class="n"><span class="soll">X {fmt(abs(t["vx"]))}</span></td><td class="n"><span class="soll">{fmt(abs(t["vz"]))}</span></td><td></td></tr>')


# ---------------------------------------------------------------- 2. Rüstblatt Maschine
def svg_spannung(P):
    from draw import DEFS, _dim_h, _poly
    g = lambda k: P[k]['wert']
    fl, bl, al, r74 = g('R62'), g('R63'), g('R64'), g('R74')
    fl2, bl2, al2 = g('R65'), g('R66'), g('R67')
    rd, lf = g('R68'), g('R61')
    raw = 47.0
    s = ['<svg viewBox="-6 -112 520 222" xmlns="http://www.w3.org/2000/svg" font-family="Geist, Inter, Arial, sans-serif">', DEFS]
    jr = rd / 2 + 18
    s.append(f'<rect x="0" y="-76" width="{fl}" height="152" fill="{HOLD2}" stroke="{INK}" stroke-width="0.5"/>')
    s.append(f'<text x="{fl / 2}" y="4" text-anchor="middle" font-size="9" fill="{INK}">HSP-Futter</text>')
    for sg in (-1, 1):
        s.append(_poly([(fl, sg * rd / 2), (fl + bl, sg * rd / 2), (fl + bl, sg * jr), (fl, sg * jr)], HOLD, sw=0.5))
    front = fl + bl + al
    s.append(f'<rect x="{front - raw}" y="{-rd / 2}" width="{raw}" height="{rd}" fill="#fff" stroke="{INK}" stroke-width="0.6"/>')
    s.append(f'<text x="{front - raw / 2}" y="-2" text-anchor="middle" font-size="8.5" fill="{INK}">Rohteil</text><text x="{front - raw / 2}" y="9" text-anchor="middle" font-size="8.5" fill="{INK}">Ø{fmt(rd, 0)}</text>')
    s.append(f'<line x1="{front + r74}" y1="-104" x2="{front + r74}" y2="80" stroke="{SOLL}" stroke-width="0.6" stroke-dasharray="4 2"/>')
    s.append(f'<text x="{front + r74 + 3}" y="76" font-size="9" font-weight="600" fill="{SOLL}">G54</text>')
    s.append(_dim_h(0, fl, 96, f'Futter {fmt(fl, 1)}', size=8.5, ext_from=(76, 76)))
    s.append(_dim_h(fl, fl + bl, 96, f'Backen {fmt(bl, 1)}', size=8.5, ext_from=(jr, jr)))
    s.append(_dim_h(fl + bl, front, -96, f'Ausspannung {fmt(al, 0)}', color=SOLL, size=8.5, bold=True, ext_from=(-jr, -rd / 2)))
    # GSP, verkürzt
    off, sc = 508, 2.6
    jb = off - fl2 / sc
    fd = 112
    s.append(f'<rect x="{jb}" y="-76" width="{fl2 / sc}" height="152" fill="{HOLD2}" stroke="{INK}" stroke-width="0.5"/>')
    s.append(f'<text x="{off - fl2 / sc / 2}" y="4" text-anchor="middle" font-size="9" fill="{INK}">GSP</text>')
    jf = jb - bl2 / sc
    for sg in (-1, 1):
        s.append(_poly([(jb, sg * fd / 2), (jf, sg * fd / 2), (jf, sg * (fd / 2 + 16)), (jb, sg * (fd / 2 + 16))], HOLD, sw=0.5))
    pf = jf - al2
    s.append(f'<rect x="{pf}" y="{-fd / 2}" width="{lf}" height="{fd}" fill="#fff" stroke="{INK}" stroke-width="0.6"/>')
    s.append(f'<text x="{pf + 8}" y="-2" font-size="8.5" fill="{INK}">Fertigteil</text><text x="{pf + 8}" y="9" font-size="8.5" fill="{INK}">{fmt(lf, 1)} lang</text>')
    s.append(f'<line x1="{pf}" y1="-104" x2="{pf}" y2="80" stroke="{SOLL}" stroke-width="0.6" stroke-dasharray="4 2"/>')
    s.append(f'<text x="{pf - 3}" y="76" text-anchor="end" font-size="9" font-weight="600" fill="{SOLL}">G55</text>')
    s.append(_dim_h(pf, jf, -86, f'{fmt(al2, 2)}', color=SOLL, size=8.5, bold=True, ext_from=(-fd / 2, -(fd / 2 + 16))))
    s.append(f'<text x="{off}" y="96" text-anchor="end" font-size="7.5" fill="{GREY}">Futter und Backen verkürzt</text>')
    s.append('</svg>')
    return ''.join(s)


def svg_revolver(t2):
    st = {}
    for t in t2:
        n = t['station'] - 12 if t['station'] > 12 else t['station']
        st.setdefault(n, []).append(t)
    s = ['<svg viewBox="-158 -112 316 224" xmlns="http://www.w3.org/2000/svg" font-family="Geist, Inter, Arial, sans-serif">']
    s.append(f'<circle r="62" fill="{HOLD}" stroke="{INK}" stroke-width="0.6"/><circle r="40" fill="#fff" stroke="{GREY}" stroke-width="0.3"/>')
    s.append(f'<text y="2" text-anchor="middle" font-size="7.5" fill="{INK}">BMT55</text><text y="11" text-anchor="middle" font-size="6" fill="{GREY}">12 Stationen</text>')
    for n in range(1, 13):
        a = math.radians(-90 + (n - 1) * 30)
        cx, cy = 62 * math.cos(a), 62 * math.sin(a)
        tx, ty = 51 * math.cos(a), 51 * math.sin(a)
        occ = n in st
        fill = INK if occ else '#fff'
        s.append(f'<g transform="translate({cx:.1f},{cy:.1f}) rotate({(n - 1) * 30})"><rect x="-9" y="-12" width="18" height="14" fill="{HOLD2 if occ else "#fff"}" stroke="{INK if occ else GREY}" stroke-width="0.5" stroke-dasharray="{"" if occ else "2 1.5"}"/></g>')
        s.append(f'<text x="{tx:.1f}" y="{ty + 2.5:.1f}" text-anchor="middle" font-size="8.5" font-weight="600" fill="{INK if occ else GREY}">{n}</text>')
        lx, ly = 92 * math.cos(a), 92 * math.sin(a)
        anc = 'middle' if abs(math.cos(a)) < 0.3 else ('start' if math.cos(a) > 0 else 'end')
        if occ:
            lines = [t['id'] + (' (GSP)' if t['vz'] > 0 else '') for t in st[n]]
        else:
            lines = ['frei']
        for j, ln in enumerate(lines):
            col = INK if occ else GREY
            s.append(f'<text x="{lx:.1f}" y="{ly + j * 10.5 - (len(lines) - 1) * 5.2 + 2.5:.1f}" text-anchor="{anc}" font-size="9" fill="{col}" font-weight="{600 if occ else 400}">{E(ln)}</text>')
        s.append(f'<line x1="{74 * math.cos(a):.1f}" y1="{74 * math.sin(a):.1f}" x2="{83 * math.cos(a):.1f}" y2="{83 * math.sin(a):.1f}" stroke="{GREY}" stroke-width="0.3"/>')
    s.append('</svg>')
    return ''.join(s)


def segments(ags):
    out = {}
    for prog in ('1_MAIN_MPF', '2_MAIN_MPF'):
        seg = 0
        for a in [x for x in ags if x['programm'] == prog]:
            start = max([seg] + (a.get('waitm_vor') or []))
            a['_seg'] = start
            seg = max([start] + (a.get('waitm_nach') or []))
            out.setdefault(start, {}).setdefault(prog, []).append(a)
    return out


def _mmss(s):
    s = int(round(s))
    return f'{s // 60}:{s % 60:02d}'


def arbeitsgaenge_seite(k, ags, tools, seg):
    tmap = {t['id']: t for t in tools}
    TW = lay('ruestblatt', 'werkzeugwechselzeit_s', 8)  # s je Werkzeugwechsel Magazin (Annahme)
    def blocks(prog):
        out = []
        for a in [x for x in ags if x['programm'] == prog and x.get('nc') and not re.search(r'PARKEN|UEBERGABE|LOESEN|ENTNEHMEN', x['name'])]:
            key = a['werkzeug']
            if out and out[-1]['wz'] == key and key:
                out[-1]['ags'].append(a)
            else:
                out.append({'wz': key, 'ags': [a]})
        return out
    def row(b):
        al = b['ags']
        t = tmap.get(b['wz'])
        nc = [a['nc'] for a in al]
        zeit = sum(n['zeit_s'] for n in nc)
        weg = sum(n['schnittweg'] for n in nc)
        sd = next((s for a in al for s in a['schnittdaten']), None)
        fl = {}
        for a in al:
            for fv, ln in a['nc'].get('f_verteilung', {}).items():
                fl[float(fv)] = fl.get(float(fv), 0) + ln
        tot_l = sum(fl.values()) or 1
        f = next((v for v in sorted(fl) if fl[v] / tot_l >= 0.2), None) if fl else next((v for a in al for v in a['vorschuebe']), None)
        n = vc = fz = ''
        fstr = ''
        if sd:
            if sd['modus'] == 'G96':
                vc = f"{sd['S']}"
                xs = [a['nc']['x'] for a in al if a['nc']['x']]
                n = 'Vc konst.'
            else:
                n = f"{sd['S']}"
                if t and t['D'] and t['turret'] == 'Turret1' or (t and t['art'] in ('Schaftfräser', 'Fasenfräser', 'Bohren', 'Reibahle', 'Kugelfräser') and t['D']):
                    vc = f"{math.pi * t['D'] * sd['S'] / 1000:.0f}"
        if f is not None:
            if f < 5:
                fstr = f'f {fmt(f, 2)}'
            else:
                fstr = f'vf {fmt(f, 0)}'
                if t and t.get('z') and sd and sd['modus'] != 'G96' and sd['S']:
                    fz = fmt(f / (sd['S'] * t['z']), 3)
        zs = [a['nc']['z'] for a in al if a['nc']['z']]
        zr = f"{fmt(min(z[0] for z in zs), 1)} … {fmt(max(z[1] for z in zs), 1)}" if zs else ''
        dr = [a['nc']['bohren'] for a in al if a['nc']['bohren']]
        if dr:
            zr = f"{sum(d['n'] for d in dr)}× Tiefe {fmt(dr[0]['tiefe'], 1)}"
        names = al[0]['name'] if len(al) == 1 else f"{al[0]['name']} … {al[-1]['name']} ({len(al)} AG)"
        hd = ' HD' if any(a['hochdruck'] for a in al) else ''
        return (f'<tr><td class="n">{ag_range(al)}</td><td><b>{E(b["wz"] or "–")}</b></td><td>{E(names)}</td>'
                f'<td class="n">{n}</td><td class="n">{vc}</td><td class="n">{fstr}</td><td class="n">{fz}</td><td class="n">{zr}</td>'
                f'<td class="n">{fmt(weg / 1000, 2) if weg else ""}</td><td class="n">{_mmss(zeit) if zeit >= 1 else ""}</td><td>{hd}</td></tr>'), zeit
    html_parts, tot = [], {}
    for prog, title in (('1_MAIN_MPF', 'Kanal 1 · Frässpindel'), ('2_MAIN_MPF', 'Kanal 2 · unterer Revolver')):
        rows, s = [], 0
        for b in blocks(prog):
            if not b['wz']:
                continue
            r, z = row(b)
            rows.append(r)
            s += z
        tot[prog] = s
        html_parts.append(f'<h2>{title}</h2><div class="scroll"><table class="ag"><thead><tr><th class="n">AG</th><th>WZ</th><th>Bearbeitung</th><th class="n">n</th><th class="n">Vc</th><th class="n">f / vf</th><th class="n">fz</th><th class="n">Z-Bereich / Bohrungen</th><th class="n">Weg m</th><th class="n">Zeit</th><th></th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')
    # Taktzeit über Synchronabschnitte
    wechsel = sum(1 for a in ags if a['programm'] == '1_MAIN_MPF' and a['werkzeugwechsel'])
    takt = 0
    for n_, d in seg.items():
        t1 = sum(a['nc']['zeit_s'] for a in d.get('1_MAIN_MPF', []) if a.get('nc'))
        t1 += TW * sum(1 for a in d.get('1_MAIN_MPF', []) if a['werkzeugwechsel'])
        t2 = sum(a['nc']['zeit_s'] for a in d.get('2_MAIN_MPF', []) if a.get('nc'))
        takt += max(t1, t2)
    summary = (f'<div class="tb"><div><b>Hauptzeit Kanal 1</b><span>{_mmss(tot["1_MAIN_MPF"])} min</span></div>'
               f'<div><b>Hauptzeit Kanal 2</b><span>{_mmss(tot["2_MAIN_MPF"])} min</span></div>'
               f'<div><b>Werkzeugwechsel Kanal 1</b><span>{wechsel} × ca. {TW} s</span></div>'
               f'<div><b>Taktzeit geschätzt</b><span class="soll">≈ {_mmss(takt)} min</span></div></div>')
    note = ('<p class="muted" style="margin:6px 0 0">Schätzung aus den NC-Bahnen: Schnittweg / Vorschub, Eilgang 30 m/min, ohne Beschleunigung, '
            'C-Achs- und Schwenkbewegungen, Übergabe und Entnahme. n in 1/min, Vc in m/min, f in mm/U, vf in mm/min, fz in mm. '
            'Vc beim Fräsen aus Werkzeug-Ø und n berechnet. HD = Hochdruck.</p>')
    return (f'<div class="sheet"><div class="head"><h1>Arbeitsgänge und Schnittdaten</h1><div class="doc">aus 1_MAIN / 2_MAIN</div></div>{summary}{note}'
            f'{"".join(html_parts)}{schriftfeld(k, "Rüstblatt", 3, 4)}</div>')


def ruestblatt(k, ags, tools, arc, src):
    P = arc['parameter']
    g = lambda key: P[key]['wert']
    t1 = [t for t in tools if t['turret'] == 'Turret1']
    t2 = [t for t in tools if t['turret'] == 'Turret2']
    g54 = g('R62') + g('R63') + g('R64') + g('R74')
    g55 = g('R60') - g('R65') - g('R66') - g('R67')
    tb = f'''<div class="tb"><div><b>Artikel / Index</b><span>{E(k["ARTIKELNUMMER"])} / {E(k["ZEICHNUNGSINDEX"])}</span></div>
<div><b>Kunde</b><span>{E(k["KUNDENNUMMER"])}</span></div><div><b>Spannung</b><span>{E(nice(k["SPANNUNG"]))}</span></div>
<div><b>Programmierer</b><span>{E(k["AUTOR/ERSTELLDATUM"])}</span></div>
<div><b>Programm</b><span>1_{E(k["ARTIKELNUMMER"])}_{E(k["ZEICHNUNGSINDEX"])}_7193.JOB</span></div><div><b>Kanäle</b><span>1_MAIN · 2_MAIN</span></div>
<div><b>Postprozessor</b><span>{E(k["POSTPROZESSOR"].split("_V")[-1])}</span></div><div><b>Stand</b><span>{E(src["stand"])}</span></div></div>'''
    spann = f'''<div class="scroll"><table><thead><tr><th></th><th class="n">HSP</th><th class="n">GSP</th></tr></thead><tbody>
<tr><td>Spanndruck</td><td class="n soll">{fmt(g("H1"), 0)}</td><td class="n soll">{fmt(g("H2"), 0)}</td></tr>
<tr><td>Futterlänge</td><td class="n">{fmt(g("R62"), 1)}</td><td class="n">{fmt(g("R65"), 1)}</td></tr>
<tr><td>Backenlänge</td><td class="n">{fmt(g("R63"), 2)}</td><td class="n">{fmt(g("R66"), 2)}</td></tr>
<tr><td>Ausspannlänge</td><td class="n soll">{fmt(g("R64"), 2)}</td><td class="n soll">{fmt(g("R67"), 2)}</td></tr>
<tr><td>Nullpunkt</td><td class="n">G54 = {fmt(g54)}</td><td class="n">G55 = {fmt(g55)}</td></tr>
<tr><td>Drehzahlgrenze</td><td class="n">{P["G26_S1"]["wert"]} 1/min</td><td class="n">{P["G26_S2"]["wert"]} 1/min</td></tr></tbody></table></div>'''
    p1 = f'''<div class="sheet"><div class="head"><div><p class="muted" style="margin:0 0 4px">Rüstblatt Maschine 7193 · EMCO Hyperturn 65 Powermill</p>
<h1>{E(k["ARTIKELNUMMER"])} {E(nice(k["TEILENAME"]))}</h1></div><div class="doc">Rohteil Ø{fmt(g("R68"), 0)} × 47<br>Fertigteil {fmt(g("R61"), 1)} lang</div></div>{tb}
<h2>Spannsituation</h2><figure>{svg_spannung(P)}<figcaption>Links HSP mit Rohteil, rechts GSP mit Fertigteil. Maße aus PARAMETER.SPF (R62–R67, R74).</figcaption></figure>
<div class="cols"><div>{spann}</div><div><h3>Ablauf in Kürze</h3><p style="margin:4px 0">Beide Spindeln arbeiten parallel: In der HSP entsteht Seite 1 des neuen Teils, in der GSP Seite 2 des vorherigen. Danach hält die Maschine mit <b>M0</b>: Teil aus der GSP nehmen, NC-Start, Übergabe HSP → GSP.</p>
<p class="muted" style="margin:4px 0">Erstes Teil: GSP ist leer, GSP-Arbeitsgänge laufen leer.</p>
<p style="margin:4px 0">Kühlung: Wasser M8 (R58), Hochdruck M7 (R57), Spülung M71 (R59).</p></div></div>
{schriftfeld(k, "Rüstblatt", 1, 4)}</div>'''
    # Blatt 2: Revolver + Magazin
    rows2 = ''.join(f'<tr><td class="n">{(t["station"] - 12 if t["station"] > 12 else t["station"])}</td><td><b>{E(t["id"])}</b></td><td>{E(t["art"])}</td><td>{E(t["bez"])}</td>'
                    f'<td>{"GSP" if t["vz"] > 0 else "HSP"}</td><td class="n soll">{fmt(abs(t["vx"]))}</td><td class="n soll">{fmt(abs(t["vz"]))}</td><td>{ag_range(t["ags"])}</td><td>{"HD" if t["hd"] else ""}</td></tr>'
                    for t in sorted(t2, key=lambda t: (t["station"] - 12 if t["station"] > 12 else t["station"], t["vz"])))
    rows1 = ''.join(f'<tr><td class="n">{i}</td><td><span class="fill" style="min-width:9mm"></span></td><td><b>{E(t["id"])}</b></td><td>{E(t["art"])}</td>'
                    f'<td class="n">{("Ø" + fmt(t["D"], 1 if t["D"] % 1 else 0)) if t["D"] and t["art"] != "Schneidplatte" else ("R" + fmt(t["R"] or 0, 1))}</td>'
                    f'<td class="n soll">{fmt(abs(t["vz"])) if abs(t["vz"]) > 1 else "fehlt"}</td><td>{ag_range(t["ags"])}</td><td>{"HD" if t["hd"] else ""}</td></tr>'
                    for i, t in enumerate(t1, 1))
    p2 = f'''<div class="sheet"><div class="head"><h1>Werkzeuge</h1><div class="doc">Sollmaße in Orange aus Esprit</div></div>
<figure class="rev" style="max-width:120mm;margin:6px auto 0">{svg_revolver(t2)}<figcaption>Unterer Revolver, Blick von vorn. Freie Plätze gestrichelt.</figcaption></figure>
<h2>Unterer Revolver (Kanal 2)</h2><div class="scroll"><table><thead><tr><th class="n">Pl.</th><th>WZ</th><th>Art</th><th>Schneide</th><th>Seite</th><th class="n">X</th><th class="n">Z</th><th>AG</th><th></th></tr></thead><tbody>{rows2}</tbody></table></div>
<h2>Magazin Frässpindel (Kanal 1)</h2><p class="muted" style="margin:0 0 4px">Reihenfolge = Einsatzreihenfolge. Magazinplatz frei wählbar, bitte eintragen. L = HSK-Planfläche bis Spitze.</p>
<div class="scroll"><table><thead><tr><th class="n">#</th><th>Platz</th><th>WZ</th><th>Art</th><th class="n">Ø/R</th><th class="n">L</th><th>AG</th><th></th></tr></thead><tbody>{rows1}</tbody></table></div>
<p class="muted" style="margin:6px 0 0">HD = Hochdruck-Innenkühlung erforderlich.</p>{schriftfeld(k, "Rüstblatt", 2, 4)}</div>'''
    # Blatt 3: Synchronplan, Prüfpunkte
    seg = segments(ags)
    names = {1: 'Start, Portal', 2: 'Verschleißzähler', 3: 'Spülung ein', 4: '', 5: '', 6: '', 7: '', 8: '', 9: '', 10: '', 11: 'Übergabe'}

    def lane(lst):
        work = [x for x in lst if x['werkzeug']]
        misc = [x for x in lst if not x['werkzeug']]
        if not lst:
            return '<span class="muted">wartet</span>'
        blocks = []
        for x in work:
            if blocks and blocks[-1][0] == x['werkzeug']:
                blocks[-1][1].append(x)
            else:
                blocks.append([x['werkzeug'], [x]])
        out = [f'<span class="chip"><b>{E(key)}</b> {ag_range(al)}{" <b class=soll>M0</b>" if any(y["m0"] for y in al) else ""}</span>' for key, al in blocks]
        out += [f'<span class="chip muted">{E(nice(x["name"]))}{" <b class=soll>M0 Entnahme</b>" if x["m0"] else ""}</span>' for x in misc]
        return ' '.join(out)
    segrows = ''.join(f'<tr><td>ab WAITM {n}</td><td>{lane(seg[n].get("1_MAIN_MPF", []))}</td><td>{lane(seg[n].get("2_MAIN_MPF", []))}</td></tr>' for n in sorted(seg))
    checks = []
    for t in t1:
        checks += [f'{t["id"]}: {m}' for m in checks_hsk(t, parse_hsk(t["kette"]))]
    checks.append('ECO_D12, AG 140: Vc 1131 m/min beim Innenschlichten ungewöhnlich hoch.')
    checks.append('Spanndruck H1/H2: Einheit steht nicht im Programm, mit Maschineneinstellung abgleichen.')
    p3 = f'''<div class="sheet"><div class="head"><h1>Ablauf und Prüfpunkte</h1><div class="doc">Synchronisation über WAITM</div></div>
<h2>Synchronplan</h2><p class="muted" style="margin:0 0 4px">Jede Zeile beginnt an einem gemeinsamen Wartepunkt beider Kanäle. Was in einer Zeile steht, läuft gleichzeitig.</p>
<div class="scroll"><table class="seg"><thead><tr><th>Abschnitt</th><th>Kanal 1 · Frässpindel</th><th>Kanal 2 · Revolver</th></tr></thead><tbody>{segrows}</tbody></table></div>
<h2>Prüfpunkte vor dem Einfahren</h2>{"".join(f'<div class="warn"><b>Prüfen:</b> {E(c)}</div>' for c in checks)}
<h2>Freigabe</h2><div class="tb"><div><b>Eingerichtet</b><span class="fill" style="min-width:30mm"></span></div><div><b>Datum</b><span class="fill"></span></div><div><b>Erstteil geprüft</b><span class="fill" style="min-width:30mm"></span></div><div><b>Datum</b><span class="fill"></span></div></div>
{schriftfeld(k, "Rüstblatt", 4, 4)}</div>'''
    p4 = arbeitsgaenge_seite(k, ags, tools, seg)
    seiten = {'kopf_spannung': p1, 'werkzeuge': p2, 'arbeitsgaenge': p4, 'ablauf_pruefpunkte': p3}
    order = lay('ruestblatt', 'seiten', list(seiten))
    parts = [seiten[x] for x in order if x in seiten]
    parts = [re.sub(r'Blatt \d+/\d+', f'Blatt {i + 1}/{len(parts)}', p) for i, p in enumerate(parts)]
    return page(f'Rüstblatt {k["ARTIKELNUMMER"]}', ''.join(parts))


if __name__ == '__main__':
    d = json.load(open(sys.argv[1], encoding='utf-8'))
    outdir = sys.argv[2]
    os.makedirs(outdir, exist_ok=True)
    LIB = json.load(open(sys.argv[3], encoding='utf-8')) if len(sys.argv) > 3 else None
    k, ags, tools, arc = build(d)
    if d.get('arc_pfad') and os.path.exists(d['arc_pfad']):
        lines = open(d['arc_pfad'], encoding='latin-1').read().splitlines()
        nc_analyse(lines, ags, lims=arc['parameter'].get('G26_S1', {}).get('wert', 3000))
    src = {'stand': d.get('stand', ''), 'esprit': d.get('esprit_datei', '.esprit')}
    open(os.path.join(outdir, 'werkzeugraum.html'), 'w', encoding='utf-8').write(werkzeugraum(k, tools, src))
    open(os.path.join(outdir, 'ruestblatt.html'), 'w', encoding='utf-8').write(ruestblatt(k, ags, tools, arc, src))
    print('ok')
