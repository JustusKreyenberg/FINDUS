"""Bauteilbibliothek aus den Inventarlisten (Werk 2 Henstedt-Ulzburg) und Zuordnung zu Esprit-Halternamen.

Eingelesen werden:
  Inventar_HU.xlsx                    Klemmhalter, Bohrstangen, Adapter (Spalte "WinTool Syntax" = Esprit-Name)
  Inventar_Grundhalter_Starr_HU.xlsx  starre BMT55-Grundhalter
  Inventar_AWZ_HU.xlsx                angetriebene Werkzeughalter (AWZ)
Aufruf als Skript: python3 -I komponenten.py <ordner mit xlsx> komponenten.json
"""
import glob, json, os, re, sys
from collections import Counter, defaultdict


def _s(v):
    return '' if v is None else str(v).strip()


def load(folder):
    import openpyxl
    lib = {'klemmhalter': [], 'starr': [], 'awz': []}
    for f in glob.glob(os.path.join(folder, '*.xlsx')):
        ws = openpyxl.load_workbook(f, data_only=True).active
        rows = list(ws.iter_rows(values_only=True))
        head = [_s(x) for x in rows[0]]
        if 'WinTool Syntax' in head:
            for r in rows[1:]:
                if not _s(r[1]) and not _s(r[2]):
                    continue
                lib['klemmhalter'].append({'ident': _s(r[0]), 'syntax': _s(r[1]), 'bez': _s(r[2]), 'kategorie': _s(r[5]),
                                           'ausf': _s(r[6]), 'schaft': _s(r[7]), 'ik': _s(r[8]), 'laenge': _s(r[9]),
                                           'zustand': _s(r[10]), 'bestand': _s(r[13]), 'hersteller': _s(r[14]),
                                           'artikel': _s(r[15]), 'anm': _s(r[16])})
        elif 'Übersetzung' in head:
            for r in rows[1:]:
                if not _s(r[1]):
                    continue
                lib['awz'].append({'hersteller': _s(r[1]), 'serie': _s(r[2]), 'artikel': _s(r[3]), 'ausrichtung': _s(r[5]),
                                   'n_max': _s(r[6]), 'aufnahme': _s(r[7]), 'schnittstelle': _s(r[8]), 'uebers': _s(r[9]),
                                   'kuehlung': _s(r[10]), 'ort': _s(r[12]), 'status': _s(r[14])})
        elif 'Maschinenaufnahme' in head:
            for r in rows[1:]:
                if not _s(r[1]):
                    continue
                lib['starr'].append({'hersteller': _s(r[1]), 'artikel': _s(r[2]), 'aufnahme': _s(r[4]), 'schnittstelle': _s(r[5]),
                                     'info': _s(r[6]), 'ort': _s(r[7]), 'status': _s(r[9])})
    return lib


def _norm(s):
    return re.sub(r'[^A-Z0-9]', '', s.upper())


def _group(items, key):
    """gleiche Artikel zusammenfassen: Anzahl, Orte, Status"""
    g = defaultdict(list)
    for it in items:
        g[key(it)].append(it)
    out = []
    for k, lst in g.items():
        first = dict(lst[0])
        first['anzahl'] = len(lst)
        first['orte'] = sorted({x.get('ort') for x in lst if x.get('ort')})
        first['status_liste'] = dict(Counter(x.get('status', 'OK') for x in lst))
        out.append(first)
    return out


# Esprit-Name -> Suchregel in den starren/angetriebenen Listen (Bibliotheksnamen, die keine Artikelnummer tragen)
ALIAS_STARR = {
    'Doppelhalter_Sauter': lambda x: x['hersteller'].lower().startswith('sauter') and 'doppelt' in x['info'].lower(),
    'Bohrhalter': lambda x: x['info'].lower() == 'bohrhalter',
    'Bohrhalter Rück': lambda x: 'rückversetzt' in x['info'].lower(),
}


def match(name, lib):
    """liefert (treffer, kandidaten, art) für einen Esprit-Halternamen"""
    n = _norm(name)
    # angetriebene Halter über Artikelnummer
    m = re.match(r'(\d{9}-\d{2})', name)
    if m:
        c = [x for x in lib['awz'] if x['artikel'].startswith(m.group(1))]
        return _group(c, lambda x: x['artikel']), 'awz'
    if name in ALIAS_STARR:
        c = [x for x in lib['starr'] if ALIAS_STARR[name](x)]
        return _group(c, lambda x: (x['hersteller'], x['artikel'])), 'starr'
    kh = lib['klemmhalter']
    # 1. exakter Treffer WinTool-Syntax
    c = [x for x in kh if _norm(x['syntax']) == n]
    # 2. Bezeichnung (z. B. A16M_SVOCL_11 -> A16MSVOCL11, LH224.2525.1 -> LH224.2525.01)
    if not c:
        c = [x for x in kh if _norm(x['bez']) == n or _norm(x['artikel']) == n]
    if not c:
        m = re.match(r'LH224\.(\d{4})\.(\d)$', name)
        if m:
            c = [x for x in kh if x['bez'].replace(' ', '').startswith(f'LH224.{m.group(1)}.0{m.group(2)}')]
    # 3. ECC_D12_R -> ECC-D12-...-R-...
    if not c:
        m = re.match(r'ECC_D(\d+)_([LR])', name)
        if m:
            c = [x for x in kh if x['syntax'].startswith(f'ECC-D{m.group(1)}-') and f'-{m.group(2)}-' in x['syntax']]
    # 4. Reduzierbuchse REDBU__D16 -> REDBU-D16-D32/D40
    if not c:
        m = re.match(r'REDBU_+D(\d+)', name)
        if m:
            c = [x for x in kh if x['syntax'].startswith(f'REDBU-D{m.group(1)}-')]
    # 5. ER25 VORBAU -> WTO ER-25QF Spannzangenadapter ER25
    if not c and name.upper().startswith('ER25 VORBAU'):
        c = [x for x in kh if x['syntax'].startswith('ER-25QF-ER25')]
    return _group(c, lambda x: (x['syntax'], x['artikel'], x['laenge'])), 'klemmhalter'


def describe(hit, art):
    if art == 'klemmhalter':
        bez = hit['bez'] if _norm(hit['bez']) != _norm(hit['artikel']) else ''
        t = f"{hit['hersteller'].title()} {bez or hit['artikel']}" + (f" (Art.-Nr. {hit['artikel']})" if bez and hit['artikel'] else '')
        extra = [f"Ident {hit['ident']}" if hit['ident'] else '', f"L {hit['laenge']}" if hit['laenge'] else '',
                 hit['zustand'].lower() if hit['zustand'] == 'GEKÜRZT' else '', f"Bestand {hit['bestand']}" if hit['bestand'] else '']
        return t, ', '.join(e for e in extra if e), hit.get('anm', '')
    if art == 'awz':
        t = f"{hit['hersteller']} {hit['artikel']}"
        extra = [hit['ausrichtung'].lower(), f"n max {hit['n_max']}", hit['schnittstelle'], f"i {hit['uebers']}", hit['kuehlung'],
                 f"{hit['anzahl']} Stück"]
        return t, ', '.join(e for e in extra if e), ('zuletzt an ' + ', '.join(hit['orte'])) if hit['orte'] else ''
    t = f"{hit['hersteller']} {hit['artikel']}"
    extra = [hit['info'], hit['schnittstelle'], f"{hit['anzahl']} Stück"]
    st = {k: v for k, v in hit['status_liste'].items() if k != 'OK'}
    return t, ', '.join(e for e in extra if e), ', '.join(f'{v}× {k}' for k, v in st.items())


if __name__ == '__main__':
    lib = load(sys.argv[1])
    json.dump(lib, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print({k: len(v) for k, v in lib.items()})
