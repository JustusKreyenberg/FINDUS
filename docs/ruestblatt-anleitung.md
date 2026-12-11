# Rüstblatt-Erstellung – Anleitung und Arbeitsstand

Stand: 24.11.2026. Erstes Beispiel: ZN102421 Index C, Planetenträger i20, Maschine 7193.

> **Layout ist noch nicht final.** Alles Gestalterische steht in `claude/werkzeuge/layout.json` und kann dort geändert werden, ohne die Skripte anzufassen.

## So läuft ein neuer Auftrag (für Claude)

Der Anwender lädt hoch: **.arc** + **.esprit** (Pflicht), optional **.prnx** (Esprit-Werkzeugreport), die **Zeichnung mit Prüfblasen** (Inventor-Stempel-PDF) und bei Änderungen die Inventarlisten.

1. Alle Dateien aus `claude/werkzeuge/` in einen Ordner holen (z. B. `/home/claude/gen/`). Inventar-xlsx in einen eigenen Ordner (z. B. `inv/`).
2. Pipeline starten:
   ```
   python3 -I gen/pipeline.py --arc X.arc --esprit X.esprit [--prnx X.prnx] --inventar inv/ \
       [--zeichnung Z.pdf] [--zuordnung claude/merkmale/<Zeichnung>.zuordnung.json] --stand TT.MM.JJJJ -o ausgabe/
   ```
3. Ausgabe:
   - `<Artikel>_Werkzeugraum.html/.pdf`: Zusammenbau je Werkzeug/Station
   - `<Artikel>_Ruestblatt.html/.pdf`: Einrichterunterlage
   - `<Artikel>_Esprit-Modell.x_b`: Parasolid-Modell aus der .esprit
   - `<Artikel>_daten.json`
   - mit Zeichnung zusätzlich:
     - `<Zeichnung>_zuordnung.json`
     - `<Zeichnung>_Merkmale_nach_Werkzeug.pdf`: Zeichnung farbig + Legendenseite
     - `<Artikel>_Korrekturliste.html/.pdf`: je Korrekturregister (Werkzeug + D) die Merkmale, Achse, Korrekturformel und welche anderen Merkmale sich mitverschieben
4. **Zeichnung prüfen (wichtig):** Die automatische Zuordnung (`zuordnung.py`) ist bewusst vorsichtig.
   - Sie ordnet nur sicher erkennbare Merkmale zu. Bei ZN103458_c waren das 24 von 133 Blasen, ohne Fehler.
   - Rote Blasen „offen“ bearbeitet Claude:
     - Zeichnung (Seitenbild + Text an der Blase) mit den Arbeitsgängen abgleichen. Hilfen: AG-Namen, Durchmesser im Namen, `nc`-Bereiche X/Z aus `daten.json`/nc_analyse.
     - Je Blase `werkzeug`, `ag` und `sicherheit` (s = sicher, w = wahrscheinlich, u = unsicher) in die zuordnung.json eintragen. Allgemeine Angaben = `"ALLG"`.
   - Dann die Pipeline mit `--zuordnung` erneut laufen lassen.
   - Die geprüfte JSON unter `claude/merkmale/<Zeichnung>.zuordnung.json` im Projekt speichern. Sie gilt wieder, wenn dieselbe Zeichnung kommt.
5. Kontrolle: Rüstblatt 4 Seiten, Werkzeugraum ohne Überlaufseiten. Je Seite mit `pdftotext` prüfen, ob jede Seite „Blatt n/N“ trägt. Bei Überlauf in layout.json `station_max_hoehe_druck_mm` bzw. `zeichnung_max_hoehe_druck_mm` verkleinern.
6. Dem Anwender die PDFs (und auf Wunsch HTML/.x_b) senden, offene Fragen nennen.

Eine Zeichnung **ohne** Prüfblasen wird nicht markiert, die Pipeline meldet das.

## Korrekturliste (korrektur.py)

Grundlage: Zuordnung Blase → Werkzeug/AG plus NC-Auswertung je AG. Aus dem NC liest das Skript:
- D-Nummer
- G41/G42 (Fräserradiuskorrektur)
- B-Winkel (CYCLE800 bzw. B90 = radiale Werkzeugachse)
- Drehen/Bohren
- Spindelseite (G54/G55)

**Regeln.** Ziel ist immer die Toleranzmitte. Vorzeichen-Annahme: positiver Verschleiß = Schneide bleibt weiter vom Material weg.

| Merkmal | Korrektur |
|---|---|
| Ø gedreht (außen und innen) | ΔX = Soll − Ist (Durchmesserwert; Radiuswert, wenn in layout.json umgestellt) |
| Ø/Breite gefräst mit G41/G42, innen | ΔR = (Ist − Soll)/2 |
| Ø/Breite gefräst mit G41/G42, außen | ΔR = (Soll − Ist)/2 |
| Ø/Breite gefräst ohne G41/G42 | nicht korrigierbar, z. B. die Fenster 13870 über die C-Achse |
| Bohrer-/Reibahlen-Ø | nicht korrigierbar, Werkzeug prüfen |
| Tiefe ab Stirn (Drehen) | ΔZ = Ist − Soll |
| Länge/Dicke bis zur gedrehten Fläche | ΔZ = Soll − Ist |
| Unklare Längen | Richtung je nach Fläche, wird so ausgewiesen |
| Frästiefe (L) | ΔL = Ist − Soll |
| Restdicke (L) | ΔL = Soll − Ist |
| Fase mit Fasenfräser | ΔL = Ist − Soll |
| Form/Lage, Rauheit, Winkel, Radien aus Schneidengeometrie | nicht über Verschleiß, mit Hinweis |

**„Beeinflusst“** listet die Merkmale mit gleichem Register und gleicher Achse. Beispiel HSP_V D1: X verschiebt alle Durchmesser Ø114, Ø90,005, Ø89,9, Ø87,8, Ø96. Getrennte D-Nummern sind getrennt korrigierbar. Beispiel HSK_INNEN: D1 → Ø86 G7, D2 → Ø33 f9, D3 → Ø30 N7.

**ISO-286-Grenzmaße** sind als Auszug bis 120 mm hinterlegt (G, H, JS, K7, N7, f, g, h; IT6–9).

**Offen:**
- Vorzeichen je Revolverseite an der Maschine einmal bestätigen.
- Klären, ob der X-Verschleiß an der 7193 als Durchmesser- oder als Radiuswert eingegeben wird.

## layout.json (vom Anwender änderbar)

- **allgemein:** Schrift, Farben (Papier, Tusche, Grau, Linien, Aluminium, Sollmaß-Orange, Bildschirm-Unterlage), Maschinentext im Schriftfeld.
- **ruestblatt:**
  - `seiten`: Reihenfolge der Blätter aus `kopf_spannung`, `werkzeuge`, `arbeitsgaenge`, `ablauf_pruefpunkte`. Weglassen = Blatt entfällt. Die Blattnummern werden automatisch angepasst.
  - Werkzeugwechselzeit für die Taktzeitschätzung.
- **werkzeugraum:** Karten je Blatt, maximale Zeichnungshöhe im Druck (HSK-Karten bzw. Revolverstationen).
- **zeichnung:**
  - Farbpalette der Werkzeuge, Farbe für „allgemein“ und „offen“
  - Ringbreite, Deckkraft, Etikettgröße
  - Legendenseite ein/aus
- **korrektur:** X-Verschleiß als Durchmesser ja/nein, Zeilen je Blatt.

Größere Umbauten (neue Blätter, andere Tabellen) passieren in `gen.py`: Funktionen `werkzeugraum()`, `ruestblatt()`, `arbeitsgaenge_seite()`, CSS in `CSS`/`EXTRA`.

## Skripte (`claude/werkzeuge/`)

| Datei | Aufgabe |
|---|---|
| pipeline.py | Gesamtablauf, Aufruf siehe oben |
| ruestblatt_extract.py | ARC, .esprit (Werkzeugtechnologie, Halterketten, Parasolid), .prnx lesen |
| komponenten.py | Inventar-xlsx laden und Esprit-Halter zuordnen |
| holders.py, draw.py | Halterketten deuten, SVG-Zusammenbauzeichnungen |
| nc_analyse.py | Schnittweg, Zeiten, Bohrzyklen, X/Z-Bereiche je AG |
| gen.py | HTML Werkzeugraum + Rüstblatt (liest layout.json über `set_layout`) |
| zuordnung.py | Prüfblasen finden, Text an der Blase lesen, Werkzeug vorschlagen |
| korrektur.py | Korrekturliste je Werkzeug/D mit Richtung und Mitbeeinflussung |
| markieren.py | Zeichnung einfärben, Legende anhängen |
| layout.json | Gestaltung |

Benötigt: Python 3 mit pdfplumber, pypdf, reportlab, openpyxl; `gzip`; google-chrome (headless) für PDF.

**Regeln der automatischen Zuordnung** (zuordnung.vorschlag):
- Ø-Maß steht im AG-Namen → sicher.
- Ø liegt im X-Bereich eines Schlicht-Drehgangs (AU/IN + SL/NSL, unter DIAMON gedreht) → wahrscheinlich.
- Längenmaß als „D…“ im AG-Namen → wahrscheinlich.
- Notizen/Schriftfeld (unten rechts) → ALLG.
- Alles andere bleibt offen.

## Zielbild: zwei getrennte Unterlagen (Entscheidung des Anwenders)

1. **Werkzeugraum – Zusammenbau und Einstellmaße.** Deckblatt mit Übersicht, danach eine Karte je Fräswerkzeug (HSK-A63) bzw. je Revolverstation (BMT55). Jede Karte hat:
   - eine schematische Zusammenbauzeichnung
   - eine Stückliste (mit Inventar)
   - Soll/Ist-Felder
   - Prüfpunkte
2. **Rüstblatt Maschine (Einrichter).** Vier A4-Blätter:
   - Spannung + Ablauf in Kürze
   - Revolverplan + Magazinliste
   - Arbeitsgänge mit Schnittdaten, Weg, Zeit und Taktzeitschätzung
   - Synchronplan (WAITM) + Prüfpunkte + Freigabe
3. **Zeichnung „Merkmale nach Werkzeug“:** jede Prüfblase in der Farbe des Werkzeugs, das das Maß fertig erzeugt.

**Ohne WinTool:** keine Datenbankanbindung. Die Daten kommen aus .arc, .esprit und den Inventarlisten (Excel), fehlende Typmaße aus Norm und Katalog.

**Beispiele ZN102421:**
- Rüstblatt als Artifact: https://claude.ai/artifact/Cr9YatGY8y69wd7eiBaecA
- Werkzeugraum nur als PDF/HTML. Das Veröffentlichen als Artifact wurde abgelehnt.
- Das erste Doc-Rüstblatt (https://claude.ai/artifact/JeqKegoiBDcta9x6G73LQU) ist überholt.
- Zeichnung ZN103458_c (Ersatz für ZN102421): geprüfte Zuordnung in `claude/merkmale/ZN103458_c.zuordnung.json`.

## Inventarlisten (Werk 2 Henstedt-Ulzburg, vom Anwender am 23.11.2026)

- **Inventar_HU.xlsx:** Klemmhalter, Bohrstangen, Adapter. Die Spalte „WinTool Syntax“ entspricht genau den Haltern in Esprit (z. B. `A25-AL80-L-W08-IK`).
  - Weitere Spalten: Ident-Nr., Bezeichnung, Hersteller, Artikelnr., Werkzeuglänge, Zustand (gekürzt), Bestand.
  - Namensschema: A/I = außen/innen, 25 = Schaft, **AL = Ausladung**, L/R/N, Plattentyp, GL = Gesamtlänge nach Kürzen, IK = innere Kühlung.
- **Inventar_Grundhalter_Starr_HU.xlsx:** starre BMT55-Grundhalter (WTO, Sauter, MT, EWS, Arno, Horn).
- **Inventar_AWZ_HU.xlsx:** angetriebene Halter (WTO 4201…/4205…-55, Benz, EWS, Sauter). Mit Ausrichtung, Drehzahl, Schnittstelle, Übersetzung und Kühlung. Spalte „Kostenstelle“ = Maschine, an der das Teil zuletzt war (#7158, #7159, #7194, #7232).
- **Spannzangenbestand_Werk_2_BZI65.xlsx:** Werkstück-Spannzangen SK65BZI/SK45BZI/SKZ100BZ (rund, 6-kant, 4-kant). Noch nicht ins Rüstblatt eingebaut.
- **Hauptsächlich WTO-Halter** (Aussage des Anwenders). In der Inventarliste stehen nur Bauteile für den BMT55-Revolver, keine HSK-Futter der Frässpindel.

**Zuordnung Esprit → Inventar** (komponenten.match):
- Klemmhalter über die WinTool-Syntax, dann über Bezeichnung/Artikel.
- Sonderregeln: `ECC_D12_R` → Ceratizit EcoCut ECC-D12-…-R; `REDBU__D16` → REDBU-D16-D25/D32/D40; `ER25 VORBAU` → WTO ER-25QF Spannzangenadapter 320025016; `LH224.2525.1` → Horn LH224.2525.01.
- Alias: `Doppelhalter_Sauter` → Sauter 145 864-49; `Bohrhalter` → alle „Bohrhalter“ (mehrdeutig); `Bohrhalter Rück` → MT DWO2344000.
- Angetriebene Halter über die Artikelnummer (`420525027-55`).
- Mehrdeutige Treffer werden auf der Karte als „Im Bestand mehrdeutig“ angezeigt.

## Gestaltung (Arbeitsstand, Werte in layout.json)

- **Stil:** A4-Zeichnungsblatt mit Schriftfeld. Papierweiß, Tusche-Schwarz, Aluminiumgrau für Halter, schraffiertes Dunkelgrau für Schneiden. **Signal-Orange (#e8590c) nur für Sollmaße.** Schrift: Geist.
- **Zeichnungen:** schematisch, Hauptmaße maßstäblich.
  - Frässpindel: HSK-Kegel, Bund, Futterkontur, Werkzeug; Bezugsebene „HSK-Planfläche“.
  - Revolver: Bezugspunkt = Mitte BMT55-Schnittstelle, Z waagerecht (links HSP, rechts GSP), X senkrecht.
- **Synchronplan:** Abschnitt n beginnt am WAITM n. Ein Arbeitsgang gehört zum Abschnitt max(aktueller Abschnitt, WAITM vor seiner MSG-Zeile).
- **Taktzeit:** Summe je WAITM-Abschnitt des längeren Kanals; Werkzeugwechsel Kanal 1 mit festem Zuschlag. ZN102421 ≈ 23:55 min (Schätzung).

## Ausspannlänge = Einstellmaß − A

Die HSK-Halternamen tragen die Auskraglänge A (`SCHR-D16X75IK` → Ø16, A = 75; `PG10X120` → A = 120). Damit gilt: Ausspannung = L (Esprit) − A. Das stimmt mit dem „AL“ im Werkzeugnamen fast immer überein, „AL“ = Ausladung ist durch die Inventarliste bestätigt. Abweichungen werden zum Prüfpunkt: 13924 (55 statt 64), 13237 (50 statt 46), 10523 (35 statt 65).

## Typmaße aus Norm/Katalog

- **HSK-A63:** Bund Ø63, Kegel ca. 32 lang, Schrumpfkontur 4,5° (DIN 69882-8). Nasen-Ø: 6/8 → 21, 10/12 → 24, 14/16 → 27, 18/20 → 33.
- **BMT55 allgemein:** Anlagefläche 64 × 64. Ein typischer angetriebener radialer ER25-Halter (Hoffmann 319934) hat L1 = L2 = 64, x = 60, x1 = 96, h = 84, b = 132,4. Nur als Anhalt verwenden, WTO-eigene Maße wurden nicht gefunden.
- **Horn LH224.2525.xx:** Schaft 25×25, Länge 150. Bei uns gekürzt auf 121 (Inventar).
- **Unbekannt:** PG10/PG15-Mutter-Ø, Weldon-Aufnahme (A = 65 angenommen), Sauter-Doppelhalter-Maße.

## Maschinenwissen EMCO Hyperturn 65 Powermill (Maschine 7193)

- **Kanäle:** Kanal 1 = Frässpindel (Spindel 3, Magazin). Kanal 2 = unterer Revolver. SETMS(1) HSP, (2) GSP, (4) angetriebene Werkzeuge.
- **Revolver:** BMT55 mit 12 Stationen. Esprit-Station > 12 = zweiter Platz derselben Station.
- **Namenskonvention:** „CH1“/„CH2“ in AG-Namen = Spindelseite HSP/GSP.
- **Ablauf:** HSP und GSP arbeiten parallel. Danach M0-Entnahme aus der GSP und Übergabe HSP → GSP.
- **PARAMETER.SPF:** G54 = R62+R63+R64+R74, G55 = R60−R65−R66−R67. H1/H2 Spanndruck. R57 Hochdruck, R58 Wasser, R59 Spülung.
- **NC-Analyse:** `G4 F…` = Verweilzeit in s. Bohrzyklen CYCLE81/82 unter MCALL. G95 beim Bohren: f × n. DIAMON nur zählen, wenn darunter wirklich gedreht wird (`turned`).

## Plausibilitätsprüfungen (automatisch in gen.py)

- **Einstellmaß = 0:** Werkzeug nicht vermessen (11744).
- **Ausspannung (L − A) ≠ AL im Namen.**
- **Schrumpffutter-Ø passt nicht zum Werkzeug-Ø.**
- **Futter-Nummer (#…) ≠ Werkzeug-ID.**
- **Bauteil im Inventar mehrdeutig oder nicht vorhanden.**
- **Fest hinterlegt:** ECO_D12 AG 140 (Vc 1131); Einheit Spanndruck.

## Offene Fragen an den Anwender

- **WTO 420525027-55** (F_6_GSP, S_5_GSP) ist im Inventar als RADIAL geführt. In Esprit arbeiten diese Werkzeuge aber auf der GSP-Stirnfläche. Wie ist „radial/axial“ an der HT65 zu verstehen?
- **ECO_D12:** welcher Bohrhalter (Ø32 Sauter oder Ø40 WTO/MT) und welche Reduzierbuchse?
- **BO_D8, „ER25 Aufnahme“ im rückversetzten Bohrhalter:** welches Bauteil ist das? Es steht nicht im Inventar.
- **Doppelhalter:** wird der Sauter 145 864-49 verwendet oder der WTO 48-87099-HP (Hochdruck)?
- **A25-AL80-R-W08-IK:** gibt es zweimal mit derselben Ident 3288 (L 135 bzw. L 120 „Standard für WinTool“). Welcher ist gemeint?
- Gibt es eine Inventarliste der HSK63-Futter für die Frässpindel?
- Feedback zum Layout; Einheit H1/H2; Werkstoff.
- Zeichnung ZN103458_c: die mit „?“ markierten Blasen bestätigen.
- Korrektur-Vorzeichen und X-Verschleiß Durchmesser/Radius an der 7193 bestätigen.
