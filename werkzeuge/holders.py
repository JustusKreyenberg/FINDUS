"""Halter-Modelle: aus Esprit-Halternamen werden Typ und Hauptmaße abgeleitet.

Die Konturen sind schematisch nach Norm-/Katalogtypmaßen (HSK-A63 nach DIN 69893-1,
Schrumpffutter-Kontur 4,5° nach DIN 69882-8). Die Maßkette (Einstellmaß) stammt immer aus Esprit.
"""
import re

# Außendurchmesser Schrumpffutter-Nase nach Spann-Ø (Typmaße kurze Ausführung, DIN 69882-8 / Kataloge)
SHRINK_NOSE = {3: 15, 4: 15, 5: 15, 6: 21, 8: 21, 10: 24, 12: 24, 14: 27, 16: 27, 18: 33, 20: 33}
# Spannzangen-Mutter-Ø (Schätzung, Typ PG nicht eindeutig zugeordnet)
COLLET_NUT = {'PG10': 28, 'PG15': 36, 'ER25': 42, 'ER32': 50}


def parse_hsk(chain):
    """Kette der Frässpindel (HSK63) -> dict mit Typ, Spann-Ø, Auskraglänge A, Texte."""
    first = chain[0] if chain else ''
    rest = chain[1:]
    m = re.match(r'(?:SCHR-D|Schrumpf D)0?(\d+)[xX](\d+)', first)
    if m:
        d, a = int(m.group(1)), int(m.group(2))
        return {'typ': 'schrumpf', 'd': d, 'A': a, 'name': first,
                'text': f'Schrumpffutter HSK-A63, Spann-Ø {d}, A = {a}',
                'quelle': 'Ø und A aus Haltername, Kontur nach DIN 69882-8 (schematisch)'}
    m = re.match(r'PG(\d+)[xX](\d+)', first)
    if m:
        pg, a = 'PG' + m.group(1), int(m.group(2))
        coll = None
        if rest:
            c = re.match(r'PG\d+-(\d+)', rest[0])
            coll = int(c.group(1)) if c else None
        return {'typ': 'spannzange', 'pg': pg, 'A': a, 'name': first, 'zange': rest[0] if rest else None,
                'd': coll, 'text': f'Spannzangenfutter {pg} HSK-A63, A = {a}' + (f', Spannzange {rest[0]}' if rest else ''),
                'quelle': 'A aus Haltername, Mutter-Ø geschätzt (schematisch)'}
    m = re.match(r'WELDON_D(\d+)', first)
    if m:
        return {'typ': 'weldon', 'd': int(m.group(1)), 'A': 65, 'name': first, 'stange': rest[0] if rest else None,
                'text': f'Weldon-Aufnahme HSK-A63, Ø {m.group(1)}' + (f' + Bohrstange {rest[0].replace("_", "-")}' if rest else ''),
                'quelle': 'A der Weldon-Aufnahme unbekannt (65 angenommen, schematisch)'}
    return {'typ': 'unbekannt', 'A': 60, 'name': first, 'text': ' → '.join(chain), 'quelle': 'unbekannter Haltertyp'}


def describe_bmt(chain):
    """Kette am BMT55-Revolver -> Klartext je Glied."""
    names = {
        'Doppelhalter_Sauter': 'Sauter-Doppelhalter BMT55 (Schnellwechsel)',
        '420525027-55 BLANKO': 'Angetriebener Halter BMT55, 420525027-55',
        'ER25 VORBAU': 'QuickFlex-Adapter ER25 (Vorbau)',
        'ER25 Aufnahme': 'Spannzangenaufnahme ER25',
        'Bohrhalter': 'Bohrstangenhalter BMT55',
        'Bohrhalter Rück': 'Bohrstangenhalter BMT55, rückseitig',
        'REDBU__D16': 'Reduzierbuchse Ø16',
        'ECC_D12_R': 'Exzenterhülse Ø12, rechts',
        'LH224.2525.1': 'Stechhalter Horn LH224.2525 (Schaft 25×25, Größe 1)',
    }
    out = []
    for c in chain:
        m = re.match(r'A(\d+)-AL(\d+)-([LR])-(\w\d+)(-IK)?', c)
        if m:
            out.append(f'Klemmhalter {c} (Schaft {m.group(1)}, Ausspannung {m.group(2)}, '
                       f'{"links" if m.group(3) == "L" else "rechts"}, Platte {m.group(4)}'
                       f'{", innere Kühlung" if m.group(5) else ""})')
        else:
            out.append(names.get(c, c))
    return out
