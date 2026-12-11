"""Erster Test: die Ontologie lässt sich bauen und alle Verweise zeigen auf vorhandene Einträge.

Aufruf im Repo-Hauptordner:  python3 -m pytest tests/
"""
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, '..', 'ontologie'))

import quelle  # noqa: E402


def test_ids_eindeutig():
    ids = [k['id'] for k in quelle.K] + [p['id'] for p in quelle.P_] + [i['id'] for i in quelle.I_]
    doppelt = {x for x in ids if ids.count(x) > 1}
    assert not doppelt, f'doppelte IDs: {sorted(doppelt)}'


def test_verweise_aufloesbar():
    bekannt = {k['id'] for k in quelle.K} | {i['id'] for i in quelle.I_}
    offen = []
    for i in quelle.I_:
        assert i['klasse'] in {k['id'] for k in quelle.K}, f"{i['id']}: Klasse {i['klasse']} fehlt"
        for name, wert in i['props']:
            if isinstance(wert, tuple) and wert[0] == 'ref' and wert[1] not in bekannt:
                offen.append(f"{i['id']}.{name} → {wert[1]}")
    assert not offen, 'Verweise ohne Ziel: ' + ', '.join(offen)


def test_oberklassen_vorhanden():
    klassen = {k['id'] for k in quelle.K}
    fehlt = [k['id'] for k in quelle.K if k['ober'] and k['ober'] not in klassen]
    assert not fehlt, f'Oberklasse fehlt bei: {fehlt}'
