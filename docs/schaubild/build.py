"""Baut aus docs/SCHAUBILD.md die Seite docs/schaubild/index.html (für das Artifact „FINDUS Schaubild“).

Aufruf im Repo-Hauptordner:  python3 docs/schaubild/build.py
Nur Standardbibliothek. Die Mermaid-Blöcke werden unverändert übernommen und im Browser gezeichnet.
"""
import html
import json
import os
import re

HIER = os.path.dirname(os.path.abspath(__file__))
QUELLE = os.path.join(HIER, '..', 'SCHAUBILD.md')
ZIEL = os.path.join(HIER, 'index.html')
MERMAID = ['https://cdnjs.cloudflare.com/ajax/libs/mermaid/11.4.1/mermaid.min.js',
           'https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.min.js']


def inline(t):
    t = html.escape(t)
    t = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', t)
    t = re.sub(r'`(.+?)`', r'<code>\1</code>', t)
    return t


ER_MODELL = os.path.join(HIER, '..', '..', 'ontologie', 'ER-MODELL.md')


def datenmodell():
    """Abschnitt „4. Datenmodell“ aus ontologie/ER-MODELL.md (erzeugt von ontologie/build.py): je Bereich ein ER-Diagramm."""
    if not os.path.exists(ER_MODELL):
        return None
    er = open(ER_MODELL, encoding='utf-8').read()
    teile = re.findall(r'^## (.+?)\n\n```mermaid\n(.*?)```', er, re.M | re.S)
    rumpf = ("Welche Daten FINDUS führt und wie sie aufeinander verweisen (logisches ER-Modell, erzeugt aus der Ontologie). "
             "Feldnamen in der Zielform nach der Konvention. Kästen `prodat_…` sind Dinge in Prodat; leere Kästen gehören zu "
             "einem anderen Bereich. Alle Verweise mit Bedeutung: `ontologie/ER-MODELL.md`.\n")
    for ueber, d in teile:
        if ueber != 'Übersicht':
            rumpf += f"\n**{ueber}**\n\n```mermaid\n{d}```\n"
    return "4. Datenmodell (ER)\n" + rumpf


def lesen():
    text = open(QUELLE, encoding='utf-8').read()
    titel = re.search(r'^# (.+)$', text, re.M).group(1).strip()
    stand = (re.search(r'^Stand:\s*(.+)$', text, re.M) or [None, ''])[1].strip()
    kopf, *teile = re.split(r'^## ', text, flags=re.M)
    dm = datenmodell()
    if dm:
        pos = next((i for i, t in enumerate(teile) if t.startswith('Änderungen')), len(teile))
        teile.insert(pos, dm)
    return titel, stand, kopf, teile


def absatz(block):
    """Markdown-Absätze, Listen und einfache Tabellen → HTML"""
    out, liste, tab = [], [], []

    def flush():
        if liste:
            out.append('<ul>' + ''.join(f'<li>{inline(x)}</li>' for x in liste) + '</ul>')
            liste.clear()
        if tab:
            zeilen = [[c.strip() for c in z.strip('|').split('|')] for z in tab if not re.match(r'^\|[-| ]+\|$', z)]
            kopf, *rest = zeilen
            out.append('<div class="scroll"><table><thead><tr>' + ''.join(f'<th>{inline(c)}</th>' for c in kopf) +
                       '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{inline(c)}</td>' for c in z) + '</tr>' for z in rest) +
                       '</tbody></table></div>')
            tab.clear()
    for z in block.splitlines():
        s = z.strip()
        if s.startswith('- '):
            liste.append(s[2:])
        elif s.startswith('|'):
            tab.append(s)
        else:
            flush()
            if s and not s.startswith('# ') and not s.startswith('Stand:'):
                out.append(f'<p>{inline(s)}</p>')
    flush()
    return ''.join(out)


def bauen():
    titel, stand, kopf, teile = lesen()
    abschnitte, nav = [], []
    for i, t in enumerate(teile, 1):
        ueber, _, rumpf = t.partition('\n')
        anker = f'teil-{i}'
        nav.append(f'<a href="#{anker}">{inline(ueber.strip())}</a>')
        stuecke = re.split(r'```mermaid\n(.*?)```', rumpf, flags=re.S)
        inhalt = ''
        for j, s in enumerate(stuecke):
            if j % 2:
                inhalt += f'<figure><pre class="mermaid">{html.escape(s)}</pre></figure>'
            else:
                inhalt += absatz(s)
        abschnitte.append(f'<section id="{anker}"><h2>{inline(ueber.strip())}</h2>{inhalt}</section>')
    return f'''<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>FINDUS Schaubild</title>
<meta name="claude:search" content="Schaubild der Werkzeugverwaltung FINDUS: Lebenslauf eines Werkzeugs vom Chip bis zum Zerlegen, die Funktionen der App und die Datenflüsse zu ERP, Einstellgerät, Ausgabesystem und Maschinen. Farbige Kästen zeigen, was fertig, im Prototyp, wartend oder geplant ist. Flussdiagramm, Systemübersicht.">
<!-- erzeugt von docs/schaubild/build.py aus docs/SCHAUBILD.md – nicht von Hand ändern -->
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Hanken+Grotesk:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#ffffff,#1a1a19);--ink:light-dark(#141414,#ecece8);--mute:light-dark(#5b5b57,#a9a9a3);--plane:light-dark(#d8d8d4,#2b2b29);--hi:#ffe600}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Hanken Grotesk",system-ui,sans-serif;overflow-x:clip}}
pre,.scroll{{overflow-x:auto}}code{{overflow-wrap:anywhere;font-size:.92em}}html{{scroll-padding-top:72px}}
main{{max-width:1240px;margin:0 auto;padding:0 clamp(16px,4vw,48px) 64px}}
@media (prefers-reduced-motion:reduce){{*,*::before,*::after{{animation:none!important;transition:none!important}}}}
</style></head><body>
<style>
header{{background:var(--plane);padding:28px clamp(16px,4vw,48px) 22px}}
header div{{max-width:1240px;margin:0 auto;display:flex;flex-wrap:wrap;gap:8px 24px;align-items:baseline;justify-content:space-between}}
h1{{font-weight:500;font-size:clamp(28px,4vw,44px);line-height:1.05;margin:0}}
.stand{{color:var(--mute)}} .stand b{{background:var(--hi);color:#141414;padding:1px 6px;font-weight:600}}
nav{{display:flex;flex-wrap:wrap;gap:6px 20px;max-width:1240px;margin:14px auto 0}}
nav a{{color:var(--ink);font-weight:500}}
.leg{{display:flex;flex-wrap:wrap;gap:8px 18px;margin:22px 0 0;font-size:14px}}
.leg span{{display:inline-flex;align-items:center;gap:8px}}
.leg i{{width:22px;height:14px;border:1.5px solid;display:inline-block}}
</style>
<header><div><h1>{inline(titel)}</h1><span class="stand">Stand <b>{html.escape(stand)}</b></span></div>
<nav>{"".join(nav)}</nav></header>
<main>
<div class="leg"><span><i style="background:#d3f0dc;border-color:#2f8a4c"></i>fertig im Prototyp</span><span><i style="background:#dbe8fb;border-color:#3567b5"></i>Prototyp, noch nicht erprobt</span><span><i style="background:#fde5cc;border-color:#c56a12"></i>wartet auf IT oder Test</span><span><i style="background:#f1f2f4;border-color:#8a9099;border-style:dashed"></i>geplant</span></div>
<style>
section{{margin-top:40px}}
h2{{font-weight:500;font-size:26px;line-height:1.15;margin:0 0 10px;padding-top:14px;border-top:2px solid var(--ink)}}
p,ul{{max-width:70ch}}
figure{{margin:16px 0 0;background:#fff;color:#141414;padding:16px;border:1px solid var(--plane);overflow-x:auto}}
figure svg{{max-width:100%;height:auto}}
p.hinweis{{margin:0 0 10px;color:#7a3c00}}
pre.mermaid{{margin:0;font:13px/1.4 ui-monospace,monospace;white-space:pre}}
table{{border-collapse:collapse;width:100%;font-size:15px}}th,td{{text-align:left;padding:6px 10px;border-bottom:1px solid var(--plane)}}
</style>
{"".join(abschnitte)}
</main>
<script>{{
  const quellen = {json.dumps(MERMAID)};
  const hinweis = () => document.querySelectorAll('figure').forEach(f => f.insertAdjacentHTML('afterbegin',
    '<p class="hinweis">Die Zeichnung konnte nicht geladen werden (Diagramm-Bibliothek nicht erreichbar). Unten steht der Text des Diagramms.</p>'));
  const start = () => {{
    try {{
      mermaid.initialize({{startOnLoad:false, theme:'neutral', securityLevel:'strict',
        flowchart:{{htmlLabels:true, curve:'basis'}}, fontFamily:'Hanken Grotesk, system-ui, sans-serif'}});
      mermaid.run({{querySelector:'pre.mermaid'}}).catch(hinweis);
    }} catch (e) {{ hinweis(); }}
  }};
  const lade = i => {{
    if (i >= quellen.length) return hinweis();
    const s = document.createElement('script');
    s.src = quellen[i]; s.onload = start; s.onerror = () => lade(i + 1);
    document.body.appendChild(s);
  }};
  lade(0);
}}</script>
</body></html>
'''


if __name__ == '__main__':
    neu = bauen()
    alt = open(ZIEL, encoding='utf-8').read() if os.path.exists(ZIEL) else ''
    if neu != alt:
        open(ZIEL, 'w', encoding='utf-8').write(neu)
        print('docs/schaubild/index.html neu gebaut')
    else:
        print('docs/schaubild/index.html ist aktuell')
