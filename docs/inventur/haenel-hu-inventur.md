# Inventur Hänel HU (Stand 09.12.2026)

## Hänel-Export (.amd)
Semikolon-CSV, UTF-8, 15 Felder: 1 Artikelnr · 2 Bezeichnung (max. 40 Zeichen, abgeschnitten) · 3 aktiv (1/0) · 4 Tableau (0 = kein Platz) · 5/6 Fach (Annahme: Reihe/Platz, je 1–8) · 7 Bestand · 9 Platz-Index (2 = zweiter Platz desselben Artikels) · 10 Fachtyp (101, 102, 808 = Großteil-Tableau 1–3) · 15 Info.

## Abgleich-Regeln
- Prodat: `lag.lg_ort = 'HU | WKZ'`, `SUM(lg_anztot)` je Artikel. Export liegt im Findus-Ordner (Prodatbestand_Hänel_<Datum>.xlsx).
- WinTool: `Parts.UID` = Prodat-Artikelnr.; `Parts.MID` = Herstellernr. + Lieferantenkürzel (`_HOF`, `_GÜH`). Nur OwnerNr 0 (eigene Komponenten).
- Nummern normalisiert vergleichen (Leerzeichen, Punkte, Kommas, „Ø“→„D“ ignorieren), aber nur, wenn der Prodat-Artikel nicht schon exakt zugeordnet ist.

## Ergebnis 09.12.2026
1.344 Hänel-Artikel, 1.320 Plätze auf 26 Tableaus; Prodat HU | WKZ 1.326 Artikel. 1.168 Plätze gleich, 27 mit Bestandsdifferenz, 124 Plätze nicht in Prodat, 126 Prodat-Artikel (367 Stk.) ohne Hänel-Stammsatz.
Auffällig: doppelte Stammsätze (194040 20 / 19404020; 122340 1,8 / 1223401,8), Schreibweise „19551 160 D16,0 SCHL.“ (Hänel) vs. „Ø16,0“ (Prodat), Verdacht KobraCut 19551 = GARANT 203035, Artikel 6272259 an zwei Plätzen, 231 Mischfächer (72 davon 5510/5511 je Ø).
Zählliste: Claude-Sheet „Inventur Hänel HU – Zählliste“.
