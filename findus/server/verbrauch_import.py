"""Verbrauchswerkzeuge (schneidende Komponenten) für FINDUS aus Hänel-Zählliste, Prodat-Bestand und WinTool.

    python verbrauch_import.py <Findus-Ordner> verbrauch.json
    python server.py --import verbrauch.json --ergaenzen

Erwartet im Findus-Ordner:
    Inventur/Inventur Hänel HU – Zählliste.xlsx   (Blätter „Zählliste“ und „Nur in Prodat“)
    Inventur/Prodatbestand_Hänel_*.xlsx            (Artikel, Bezeichnung, Bestand – HU | WKZ)
    WinTool/Parts.csv, ToolParts.csv, Masks.csv     (Export-Makro)
    optional: Haenel_Artikelnummern*.xlsx oder .csv  (Spalten ak_nr, ak_nrhl – aus prodat_haenel_nummern.sql)
              → Feld hl (Hänel-Nummer für die .job-Aufträge) und prodat (Prodat-Artikelnr. für den Lagerabgang)
Braucht das Paket openpyxl (pip install openpyxl).

Schneidend = WinTool-Komponente mit Cutter=1 (über Parts.UID = Prodat-Artikelnr.);
Artikel ohne WinTool-Satz werden über die Bezeichnung erkannt (Feld „erkannt“: WinTool / Text).
Bestand = Hänel-Bestand (Summe aller Plätze), ohne Hänel-Platz der Prodat-Bestand.
"""
import collections
import csv
import glob
import json
import os
import re
import sys

import openpyxl

TYP_MK = {'Bohr-, Senk- und Reibwerkzeuge': 'Bohren/Senken/Reiben', 'Fräser mit Schaft': 'Fräser',
          'Bohrer und Furcher für Gewinde': 'Gewinde', 'Schneidplatten': 'Wendeplatte',
          'Fräser mit Bohrung': 'Fräser', 'Schneidkörper zum Stechen und Gewinden': 'Stechen/Gewinde-Platte'}
NEIN = re.compile(r'backen|halter|bohrstange|spray|spannvorricht|ersatzteil|ersatz-zubeh|schraube|torx|tasteinsatz|'
                  r'handschuh|schlüssel|unterstützplatte|spannzange|futter|spannpratze|klemme\b|bürste|batterie|sensor|'
                  r'kühlmittel|pflaster|reiniger|schraubendreher|sonderwerkzeug|pump|manifold|\block\b|disc', re.I)
STARK = re.compile(r'stechplatte|schneidplatte|wendeschneid|wend\w*platte|schneideinsatz|^[A-Z]{4}\s?\d{2}[0-9T]\d{2,4}', re.I)
REGELN = [  # (Typ, Muster) – erste passende gewinnt
    ('Stechen/Gewinde-Platte', r'stech|einstech|gewindeplatte|innengewindeeins|HM-Klinge|\b\d{2}[IE]R[ML]\b|HM-Aufsatz|'
                               r'\bTNUT|\bN\d{3}\.\d|\b[RLS]A?\d{3}\.\d{4}|\bDGN|^\d{2}IR\b'),
    ('Gewinde', r'gewinde|helicoil|-SL-|GEWFR|-DG-|\bM\d+(,\d+)?-|furcher|CMTS|CEMT'),
    ('Wendeplatte', r'wend\w*platte|wendeschneid|wechselplatte|WSP-|bohrkopf|schneidplatte|schneideinsatz|'
                    r'^[A-Z]{4}\s?\d{2}[0-9T]\d{2,4}|HFPL|\bXCET|\bXDMT|\bXCNT'),
    ('Bohren/Senken/Reiben', r'bohrer|^BO-|reib|senker|zentrier|ratiobohr|\bDC\d{3}|wechselkopf'),
    ('Fräser', r'fräs|fraes|^FR-|SRFR|kobracut|ecocut|torus|kreissäge|radiuskopier|\bMM EC|frässtift|entgrat|'
               r'\bfase\b|lollipop|^KUGEL-|picco|rändel|\bMILL\b|burr'),
]


def norm(s):
    return re.sub(r'[\s.,]', '', str(s or '').upper().replace('Ø', 'D'))


def zahl(t):
    try:
        return float(str(t).replace(',', '.'))
    except (TypeError, ValueError):
        return None


def typ_aus_text(t):
    if NEIN.search(t) and not STARK.search(t):
        return None
    for ty, m in REGELN:
        if re.search(m, t, re.I):
            return ty
    return None


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    B, ziel = sys.argv[1], sys.argv[2]
    lies = lambda n: list(csv.DictReader(open(os.path.join(B, 'WinTool', n + '.csv'), encoding='cp1252', newline='')))
    MK = {m['Nr']: m['Text'] for m in lies('Masks')}
    parts = {r['ID']: r for r in lies('Parts') if r['OwnerNr'] == '0'}
    uid = collections.defaultdict(list)
    for r in parts.values():
        if r['UID'].strip():
            uid[norm(r['UID'])].append(r)
    inkpw = collections.defaultdict(set)
    for r in lies('ToolParts'):
        inkpw[r['PartID']].add(r['ToolNr'])

    zl_datei = glob.glob(os.path.join(B, 'Inventur', 'Inventur H*nel HU*Z*hlliste.xlsx'))[0]
    wb = openpyxl.load_workbook(zl_datei, read_only=True, data_only=True)

    def zeilen(ws):
        r = list(wb[ws].iter_rows(values_only=True))
        kopf = r[0]
        return [dict(zip(kopf, list(x) + [None] * (len(kopf) - len(x)))) for x in r[1:] if x and any(x)]

    prodat = {}
    pd_datei = sorted(glob.glob(os.path.join(B, 'Inventur', 'Prodatbestand_H*nel_*.xlsx')))[-1]
    pw = openpyxl.load_workbook(pd_datei, read_only=True, data_only=True)
    for x in list(pw.worksheets[0].iter_rows(values_only=True))[1:]:
        if x and x[0]:
            prodat[str(x[0]).strip()] = (str(x[1] or '').strip(), zahl(x[2]) or 0)

    art = {}
    def eintrag(a):
        return art.setdefault(a, {'bez': '', 'hb': '', 'kurz': '', 'plaetze': [], 'bestand': 0, 'bestand_prodat': None})
    for r in zeilen('Zählliste'):
        a = str(r['Artikelnr.']).strip()
        e = eintrag(a)
        e['bez'] = e['bez'] or r.get('Bezeichnung Prodat') or r.get('Bezeichnung (Hänel)') or ''
        e['hb'] = r.get('Bezeichnung (Hänel)') or e['hb']
        e['kurz'] = r.get('Kurzname WinTool') or e['kurz']
        if r['Tableau']:
            e['plaetze'].append(f"T{r['Tableau']} F{r['Fach']}")
        e['bestand'] += zahl(r.get('Bestand Hänel')) or 0
    for r in zeilen('Nur in Prodat'):
        e = eintrag(str(r['Artikelnr.']).strip())
        e['bez'] = e['bez'] or r.get('Bezeichnung Prodat') or ''
        e['kurz'] = r.get('Kurzname WinTool') or e['kurz']
    for a, e in art.items():
        if a in prodat:
            e['bestand_prodat'] = prodat[a][1]
            e['bez'] = e['bez'] or prodat[a][0]

    # Harmonisierte Hänel-Artikelnummer (art.ak_nrhl) – optional
    zu_hl, zu_nr, stat = {}, {}, collections.Counter()
    for f in glob.glob(os.path.join(B, '**', 'Haenel_Artikelnummern*.*'), recursive=True):
        if f.lower().endswith('.xlsx'):
            r = list(openpyxl.load_workbook(f, read_only=True, data_only=True).worksheets[0].iter_rows(values_only=True))
            kopf = [str(x or '').strip().lower() for x in r[0]]
            reihen = [dict(zip(kopf, x)) for x in r[1:]]
        elif f.lower().endswith('.csv'):
            roh = open(f, 'rb').read()
            txt = roh.decode('utf-8-sig') if roh[:3] == b'\xef\xbb\xbf' else roh.decode('cp1252')
            dia = csv.Sniffer().sniff(txt.splitlines()[0], ';,\t')
            reihen = [{k.strip().lower(): v for k, v in x.items()} for x in csv.DictReader(txt.splitlines(), dialect=dia)]
        else:
            continue
        for x in reihen:
            nr, hl = str(x.get('ak_nr') or '').strip(), str(x.get('ak_nrhl') or '').strip()
            if nr and hl:
                zu_hl[nr] = hl
                zu_nr[hl] = nr
        stat['Hänel-Nummern aus ' + os.path.basename(f)] = len(reihen)

    out = {}
    for a, e in art.items():
        wt = uid.get(norm(a)) or []
        p = next((x for x in wt if x['Cutter'] == '1'), None)
        text = ' '.join(filter(None, [str(e['bez']), str(e['hb']), str(e['kurz']), a]))
        if p:
            ty, quelle = TYP_MK.get(MK.get(p['MaskNr'], ''), 'Sonstige'), 'WinTool'
        elif wt:
            stat['nicht übernommen: WinTool-Komponente ohne Schneide'] += 1
            continue
        else:
            ty, quelle = typ_aus_text(text), 'Text'
            if not ty:
                stat['nicht übernommen: kein Schneidwerkzeug'] += 1
                continue
        d = {'art': a, 'bez': str(e['bez']).strip(), 'typ': ty,
             'lagerort': ', '.join('Hänel ' + x for x in e['plaetze']) or 'ohne Hänel-Platz',
             'bestand': e['bestand'] if e['plaetze'] else (e['bestand_prodat'] or 0),
             'bestand_prodat': e['bestand_prodat'], 'standort': 'HU', 'erkannt': quelle}
        if re.search(r'schl(\.|eifen)', text, re.I):
            d['nachschliff'] = True
        if e['kurz']:
            d['kurz'] = str(e['kurz'])
        if p:
            d.update({'komp': p.get('UNr') or p['ID'], 'hersteller_nr': p.get('MID', ''),
                      'dmc': zahl(p.get('DMC')), 'len': zahl(p.get('Length')),
                      'kpw': sorted(inkpw.get(p['ID'], ()))})
            d['kurz'] = d.get('kurz') or p.get('KeyWord') or ''
        if not d.get('dmc'):
            m = re.search(r'[ØD]\s?(\d+(?:[.,]\d+)?)', text)
            if m:
                d['dmc'] = zahl(m.group(1))
        if zu_hl or zu_nr:
            d['prodat'] = zu_nr.get(a, a)          # Zählliste nutzt die Hänel-Nummer
            d['hl'] = zu_hl.get(d['prodat'], a)
            if d['prodat'] != d['hl']:
                stat['Hänel-Nr. ≠ Prodat-Nr.'] += 1
        out[a] = d
        stat[f'{ty} (erkannt über {quelle})'] += 1
    json.dump({'verbrauch': out}, open(ziel, 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(out), 'Verbrauchswerkzeuge ->', ziel)
    for k, v in sorted(stat.items()):
        print(f'  {v:5d}  {k}')


if __name__ == '__main__':
    main()
