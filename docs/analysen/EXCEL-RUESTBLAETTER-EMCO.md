# Excel-Rüstblätter EMCO – Auswertung und Vorschlag für den Import

Stand 18.12.2026 (2). Bereich 8 (Initialdaten Drehen), Bezüge zu 4 (Rüstfotos/Hinweise), 11 (Rüstblatt-Pipeline), 16 (Soll-Standzeit).

**Grundlage:** 165 Excel-Rüstblätter, vom Anwender per `werkzeuge/excel_sammeln.py` anonymisiert (`RB_00001` … `RB_00165`, Ordner „Excel-EMCO-Findus“). Ausgewertet wurden **141** (RB_00142–00165 kamen wegen eines Verbindungsabbruchs nicht an; die Auswertung ändert sich dadurch voraussichtlich nicht). Keine Duplikate, keine Lesefehler. 131 Dateien waren `.xls`, 34 `.xlsx`; 105 wurden 2026 zuletzt geändert, der Rest 2019–2025.

**Leseskript:** `werkzeuge/ruestblatt_excel_lesen.py` liest Originale oder anonymisierte Dateien und schreibt `ruestblaetter.json`, `werkzeuge.csv` und `bericht.txt`. Den Kunden übernimmt es nie; mit `--ziel <FINDUS_DATEN>\eingang\ruestblaetter` schreibt es direkt in den Eingang von FINDUS.

## 1. Datenschutz (Entscheidung Anwender 18.12.2026)

Teilename, Ersteller-Kürzel und die Namensspalte der Änderungen sind **interne Daten und bleiben drin**. Nur der **Kunde** wird immer geleert (Wert neben „Kunde:“, Spalte „Kunde“), auch wenn er nicht in der Schwärzliste steht. `excel_sammeln.py --streng` leert bei Bedarf zusätzlich Teilename, Autor und Namen (z. B. für eine Weitergabe nach außen). Tests: `tests/test_excel_sammeln.py`.

## 2. Aufbau der Blätter

Zwei feste Vorlagen (fast alle Dateien) und eine alte:

| Vorlage | Dateien | Maschinen | Blätter |
|---|---|---|---|
| **Hyperturn** | 74 | 7193, 7194, 7232 („HT65 Powermill“) | Hauptspindel, Gegenspindel (Revolver CHAN2), Magazin 1 + Portal, Magazin 2, Magazin 3 (Frässpindel CHAN1), Sonstiges, Zoller, aktuelle Änderung(en) |
| **Duoturn** | 63 | 7158, 7159 | CH2 – Hauptspindel, CH2 – Gegenspindel, CH1 – Hauptspindel, CH1 – Gegenspindel (zwei Revolver), Zoller, aktuelle Änderung |
| alt | 3 | andere Drehmaschinen (bis 2021) | ein Blatt, Spalte „Futter, Zange“ statt Benennung |

**Kopf (Zeilen 1–4 je Blatt):** Artikelnummer, Zeichnungsnr./Index, PGM (Programmnummer), Maschine/Laufzeit (z. B. „#7158 / 7:00 min“), Rohteil, Spanndruck, Spannbacken, Backenposition, Distanzstücke, Reduzierbuchsen; rechts daneben die Änderungshistorie (Name, Datum, Beschreibung). Spannangaben stehen **je Spindel** (HSP/GSP) und je Kanal.

**Werkzeugtabelle (ab Zeile 5 bzw. 3):**

| Spalte | Inhalt | gefüllt |
|---|---|---|
| A „WKZ PL.“ | Platz: Revolver HSP 1–12, GSP 13–24; Magazin 1 = 1–10, Magazin 2 = 11–17 | – |
| B Benennung | **Esprit-Werkzeug-ID** (`HSP_W`, `GSP_INNEN`, `ABSTECHER`, `S_12` …), 710 verschiedene | 97 % |
| D Bezeichnung | Halter frei geschrieben (`MWLNR2525M-08W`, `WTO AGW 12000 1/min axial`, `PG15x120` …) | 90 % |
| G Werkzeuge | Schneide/Wendeplatte/Bohrer frei geschrieben | 90 % |
| J Operation | Arbeitsschritt (`aussen schruppen`, `Bohren axial`) | ~75 % |
| M Sonstiges | meist **Ausspannlänge** („AL 28mm“, „Ausspannlänge = 21mm“) | ~50 % |
| P Bemerkung | Hinweise (D-Nummern, Kühlung, Spannzange …) | ~30 % |
| R Standzeit | **Soll-Standzeit in Stück** (1–5000, Median 250) | 402 von 2115 |

**Portal-Block** (unter Magazin 1 bzw. CH1, 131 Dateien): Palette, Rohteil- und Fertigteil-Spannung (Backen, Distanzstücke, Bemerkung).
**Sonstiges** (Hyperturn): Mess- und Prüfmittel (Lehrdorne, Innenfeinmessgeräte …), „Zeiss Messprogramm vorhanden?“, Parameter Stangenlader, Reklamationen.
**Zoller:** in **allen** Dateien leer → nicht übernehmen.
**Änderungen** (66 Dateien, 259 Einträge): Datum, Kostenstelle, Grund (Oberfläche/Maß/Laufzeit), Beschreibung, Korrektur, Ergebnis, QAB.

Zahlen aus dem Leseskript: 2115 Werkzeugzeilen (968 Duoturn-Revolver, 536 Hyperturn-Revolver, 588 Hyperturn-Magazin), 256 angetriebene Werkzeuge (AGW mit Drehzahl und axial/radial), Ausspannlänge in 815 Zeilen erkannt, KST in 110 Dateien eindeutig.

## 3. Umgesetzt: Sammlung `ruestplaene` (18.12.2026)

**Bezug:** Artikel + Zeichnungsindex + Maschine + NC-Programm (Schlüssel `artikel|index|maschine|nc`, „-“ bzw. „?“ wenn unbekannt). Die NC-Nummer gehört dazu, weil ein Artikel an derselben Maschine oft mehrere Aufspannungen mit eigenem Programm hat (`…_SP1_SP2` / `…_SP3_SP4`, `_1SP` / `_2SP`).

**Zwei Indizes** (Anwender: „Zeichnungsindex und internen Index unbedingt berücksichtigen“):
- **interner Index des Rüstplans** (`aktueller_index`, `staende[]`): jede inhaltlich neue Fassung bekommt Index + 1, gleicher Inhalt keinen neuen. Bei mehreren Excel-Dateien zum selben Plan wird nach Dateidatum sortiert, die neueste wird aktuell.
- **interner Index des NC-Programms** an der Maschine (`staende[].nc_index`, aus `ncprogramme`): Läuft an der Maschine inzwischen ein anderer NC-Index, zeigt der Rüstplan einen Hinweis „Rüstplan prüfen“.

**Weg weg von Excel** (Anwender 18.12.2026):

| Stufe | Wer führt | Was passiert |
|---|---|---|
| 1 – jetzt | Excel | Excel weiter pflegen; `ruestblatt_excel_lesen.py` → Eingang `ruestblaetter` → neue Fassung in FINDUS |
| 2 | FINDUS (je Plan „Ab jetzt führt FINDUS“) | Excel-Importe für diesen Plan werden ignoriert; Pflege in FINDUS, Ausdruck als Tabelle („Drucken“) |
| 3 | FINDUS | nur digital in der Rüstumgebung: Revolver als Bild, Plätze anklicken, später per Scan (Chip am Halter → Platz) |

**Oberfläche:** Kachel „Rüstpläne“ (Einrichter, Programmierer), im Auftrag „Rüstplan: Revolver, Spannung, Standzeiten“. Revolver im Maßstab (siehe „Darstellung“), Platz antippen → Seitenansicht der Station, Halter, Schneide, Operation, Ausspannlänge, Soll-Standzeit. Dazu Spannung je Kanal/Spindel, Magazin als Tabelle, Portal, Prüfmittel, Änderungen, Fassungen. Hinweise bei anderem Zeichnungsindex als im Auftrag, anderer Maschine, unbekannter Maschine und neuerem NC-Index.

**Darstellung (18.12.2026):** Vorderansicht in Spindelrichtung, gewählte Station als Seitenansicht (Hauptspindel links, Gegenspindel rechts), Magazin als KPW-Skizze. `rpTeil()` in `index.html` liest aus dem Freitext:
- Art des Werkzeugs, Schaft, Plattenform, -größe und Eckenradius (ISO-Bezeichnung bzw. WinTool-Syntax), Stechbreite, Ø.
- Ausspannlänge aus dem Rüstblatt, ersatzweise „AL“ im Halternamen, ersatzweise aus dem KPW.
- Ø und Schneidenlänge aus den KPW-Maßen, wenn die KPW-Nummer im Rüstblatt steht oder die Herstellernummer der Schneide zu einem Verbrauchswerkzeug mit KPW passt.

Die Ansicht nennt unter „Gelesen“, was erkannt wurde, und unter „Angenommen“, was fehlt. Revolverscheibe, Halterkörper und ER-Mutter sind Typmaße (BMT55, Anlagefläche 64 × 64), keine Maße der echten Halter. Nicht für Kollisionsprüfung geeignet. Test `tests/test_e2e_ruestplan.py` (nachgebaute Daten).

**Ablauf heute:** `py ruestblatt_excel_lesen.py --quelle <Ordner mit den Excel-Blättern> --ziel C:\FINDUS-Daten\eingang\ruestblaetter` → der Importlauf (alle 15 min) übernimmt `ruestblaetter.json` und legt sie ins Archiv.

**Esprit-Namen sind keine Werkzeug-IDs.** Antwort Anwender: „im besten Fall ja“. Befund: `HSP_W` kommt 98-mal vor, mit 65 verschiedenen Kombinationen aus Halter und Schneide; von 168 Namen, die mindestens dreimal vorkommen, sind nur 9 eindeutig. Der Name beschreibt die Rolle (W-Halter Hauptspindel), nicht das Werkzeug. KPW für das Drehen deshalb aus Halter + Schneide ableiten (über das Inventar), der Esprit-Name bleibt Zusatzangabe (`esprit_name`).

**Wofür die Daten weiter gebraucht werden:**
1. Initialdaten Drehen: Halter + Schneide → KPW-Vorschläge über das Inventar (`Inventar_HU.xlsx`, „WinTool Syntax“, `werkzeuge/komponenten.py`).
2. Soll-Standzeit (`Regel_SollStandzeitRuestblatt`): `soll_standzeit_stueck` → `auftraege.wkz[].standzeit`, Vergleich mit `v_einsatz_je_kpw`.
3. Prüfmittel → Idee Prüfplan/Prüfmittel (1.5).

## 4. Offene Punkte

1. **Maschine unbekannt** in 26 Plänen (im Excel nur „DuoTurn“, „HT65 Powermill“ …): lässt sich heute nicht klären (Anwender) → künftig beim Rüsten festhalten (Stufe 2: Maschine Pflichtfeld).
2. Zeichnungsindex fehlt in 55 Plänen; Zeichnungsindex im Prodat-Export der Aufträge (Bereich 10) nötig, damit Auftrag und Rüstplan sicher zusammenpassen.
3. Stufe 2: Rüstplan in FINDUS bearbeiten (Platz belegen/ändern, Spannung, Standzeit) und Druckvorlage als Tabelle wie das Excel.
4. Stufe 3: Scan am Revolver (Chip → Platz) gegen den Rüstplan prüfen; Verbindung zum Einbau per Scan (Bereich 4/7).
5. Blatt „Zoller“ in der Excel-Vorlage ist überall leer – kann entfallen.
6. 24 der 165 Blätter (RB_00142–00165) noch nicht ausgewertet (Verbindungsabbruch).
7. **Esprit-Namen als echte IDs** (Anwender 18.12.2026): Auch beim Drehen sollen eindeutige Werkzeug-IDs entstehen statt Rollennamen wie `HSP_W` – klärt der Anwender mit der Programmierung.
9. **Echte Halterkörper:** WTO-/Sauter-Maße aus Katalog oder STEP statt Typmaß; Erkennung des Freitexts an den echten 154 Plänen prüfen („Werkzeugart nicht erkannt“, falsch gelesene Ø).
8. **Nummernkreis Drehen** (Anwender 18.12.2026): NC-Nummern wie beim Fräsen, 2 Buchstaben kinematische Gruppe + 5 Ziffern. Hyperturn = AU (laut VF), Duoturn 7158/7159 und Twin 7072 noch festlegen. Der Rüstplan zeigt bei alten Nummern einen Hinweis.
