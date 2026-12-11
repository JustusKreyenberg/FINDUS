"""Rüstblatt-Pipeline: Esprit-Daten (+ Zeichnung) → Werkzeugraum, Rüstblatt, markierte Zeichnung, 3D-Modell.

python3 -I pipeline.py --arc X.arc --esprit X.esprit [--prnx X.prnx] [--inventar ordner/]
                       [--zeichnung zeichnung_mit_blasen.pdf] [--zuordnung geprueft.json]
                       [--layout layout.json] [--stand "24.11.2026"] -o ausgabe/

Ausgabe (Präfix = Artikelnummer):
  <A>_Werkzeugraum.html/.pdf    Zusammenbau je Werkzeug/Station
  <A>_Ruestblatt.html/.pdf      Einrichter: Spannung, Revolver, Magazin, Schnittdaten, Ablauf, Prüfpunkte
  <A>_Esprit-Modell.x_b         eingebettetes Parasolid-Modell aus der .esprit
  <A>_daten.json                alle extrahierten Daten
  <Z>_zuordnung.json            Blase → Werkzeug (automatisch + geprüft); bearbeiten und mit --zuordnung erneut einspielen
  <Z>_Merkmale_nach_Werkzeug.pdf  Zeichnung farbig nach Werkzeug + Legende
  <A>_Korrekturliste.html/.pdf    je Werkzeug/D: welche Korrektur in welche Richtung, was sich mitverschiebt
"""
import argparse, json, os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ruestblatt_extract as rx
import gen
import komponenten
import zuordnung
import markieren
import korrektur
from nc_analyse import analyse as nc_analyse

CHROME = next((c for c in ('google-chrome', 'chromium', 'chromium-browser') if shutil.which(c)), None)


def pdf(html_path, pdf_path):
    if not CHROME:
        print('  kein Chrome gefunden – PDF übersprungen')
        return None
    subprocess.run([CHROME, '--headless=new', '--no-sandbox', '--disable-gpu', '--no-pdf-header-footer',
                    f'--print-to-pdf={pdf_path}', 'file://' + os.path.abspath(html_path)],
                   capture_output=True, timeout=180)
    return pdf_path if os.path.exists(pdf_path) else None


def safe(s):
    return re.sub(r'[^\w.-]+', '_', str(s)).strip('_') or 'teil'


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--arc', required=True)
    ap.add_argument('--esprit', required=True)
    ap.add_argument('--prnx')
    ap.add_argument('--inventar', help='Ordner mit Inventar_*.xlsx')
    ap.add_argument('--zeichnung', help='Zeichnungs-PDF mit Prüfblasen')
    ap.add_argument('--zuordnung', help='geprüfte Zuordnung (JSON), überschreibt die automatische')
    ap.add_argument('--layout', default=os.path.join(HERE, 'layout.json'))
    ap.add_argument('--stand', default='')
    ap.add_argument('-o', '--out', default='ausgabe')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    L = json.load(open(a.layout, encoding='utf-8')) if a.layout and os.path.exists(a.layout) else {}
    gen.set_layout(L)

    print('1 Daten aus ARC/Esprit lesen')
    d = {'arc': rx.parse_arc(a.arc), 'arc_pfad': a.arc, 'stand': a.stand,
         'esprit_datei': os.path.basename(a.esprit) if a.esprit else '.esprit'}
    if a.esprit:
        d['esprit'] = rx.parse_esprit(a.esprit)
    if a.prnx:
        d['prnx'] = rx.parse_prnx(a.prnx)
    art = safe(d['arc'].get('kopf', {}).get('ARTIKELNUMMER') or os.path.splitext(os.path.basename(a.arc))[0])
    P = lambda name: os.path.join(a.out, f'{art}_{name}')
    json.dump(d, open(P('daten.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=list)

    if a.inventar:
        print('2 Inventar abgleichen')
        gen.LIB = komponenten.load(a.inventar)

    print('3 Unterlagen erzeugen')
    k, ags, tools, arc = gen.build(d)
    lines = open(a.arc, encoding='latin-1').read().splitlines()
    nc_analyse(lines, ags, lims=arc['parameter'].get('G26_S1', {}).get('wert', 3000))
    src = {'stand': a.stand, 'esprit': d['esprit_datei']}
    out = []
    for name, html in (('Werkzeugraum', gen.werkzeugraum(k, tools, src)), ('Ruestblatt', gen.ruestblatt(k, ags, tools, arc, src))):
        h = P(name + '.html')
        open(h, 'w', encoding='utf-8').write(html)
        out += [h, pdf(h, P(name + '.pdf'))]

    if a.esprit:
        print('4 3D-Modell aus Esprit')
        out.append(rx.esprit_modell(a.esprit, P('Esprit-Modell.x_b')))

    if a.zeichnung:
        print('5 Zeichnung zuordnen und markieren')
        zname = safe(os.path.splitext(os.path.basename(a.zeichnung))[0])
        vorh = json.load(open(a.zuordnung, encoding='utf-8')) if a.zuordnung else None
        B, Z = zuordnung.zuordnen(a.zeichnung, ags, vorhanden=vorh)
        if not B:
            print('  keine Prüfblasen gefunden – Zeichnung braucht Blasen (Inventor-Stempel)')
        else:
            zj = os.path.join(a.out, f'{zname}_zuordnung.json')
            json.dump(Z, open(zj, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            zp = os.path.join(a.out, f'{zname}_Merkmale_nach_Werkzeug.pdf')
            markieren.markieren(a.zeichnung, B, Z, tools, zp, L.get('zeichnung', {}),
                                titel=f'{zname} · Prüfmerkmale nach Werkzeug · Programm {art}')
            n_off = sum(1 for v in Z.values() if v.get('werkzeug') is None)
            print(f'  {len(B)} Blasen, {len(B) - n_off} zugeordnet, {n_off} offen')
            out += [zj, zp]
            print('6 Korrekturliste')
            K = L.get('korrektur', {})
            regs = korrektur.korrekturen(Z, ags, tools, lines, K)
            kh = P('Korrekturliste.html')
            open(kh, 'w', encoding='utf-8').write(korrektur.html(k, regs, src, K, gen.schriftfeld, gen.page,
                                                                 gen.lay('allgemein', 'maschine', '')))
            out += [kh, pdf(kh, P('Korrekturliste.pdf'))]

    print('fertig:')
    for f in out:
        if f:
            print('  ' + f)


if __name__ == '__main__':
    main()
