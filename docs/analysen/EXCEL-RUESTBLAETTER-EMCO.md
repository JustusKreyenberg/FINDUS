# Excel-Rüstblätter EMCO – Auswertung und Vorschlag für den Import

Stand 18.12.2026. Bereich 8 (Initialdaten Drehen), Bezüge zu 4 (Rüstfotos/Hinweise), 11 (Rüstblatt-Pipeline), 16 (Soll-Standzeit).

**Grundlage:** 165 Excel-Rüstblätter, vom Anwender per `werkzeuge/excel_sammeln.py` anonymisiert (`RB_00001` … `RB_00165`, Ordner „Excel-EMCO-Findus“). Ausgewertet wurden **141** (RB_00142–00165 kamen wegen eines Verbindungsabbruchs nicht an; die Auswertung ändert sich dadurch voraussichtlich nicht). Keine Duplikate, keine Lesefehler. 131 Dateien waren `.xls`, 34 `.xlsx`; 105 wurden 2026 zuletzt geändert, der Rest 2019–2025.

**Leseskript:** `werkzeuge/ruestblatt_excel_lesen.py` liest Originale oder anonymisierte Dateien und schreibt `ruestblaetter.json`, `werkzeuge.csv` und `bericht.txt`. Teilename, Kunde, Autor und Namenskürzel übernimmt es nie.

## 1. Befund Datenschutz (behoben)

Die Schwärzliste allein reicht nicht: In den anonymisierten Dateien standen noch der **Teilename** (= Artikelbezeichnung), **Autor-Kürzel** und die **Namensspalte** der Änderungstabellen. Seit 18.12.2026 leert `excel_sammeln.py` diese Felder selbst (Wert neben „Teilename:“, „Teil:“, „Kunde:“, „Erstellt von:“; bei „Autor/Datum:“ bleibt nur das Datum; Spalten „Name“, „Kunde“ unter Tabellenköpfen). Test `tests/test_excel_sammeln.py::test_schutzfelder_teil_kunde_autor_name`.
**Zu tun (Anwender):** Ordner „Excel-EMCO-Findus“ löschen und das Sammeln mit dem neuen Skript wiederholen.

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

## 3. Vorschlag Datenmodell in FINDUS

Neue Sammlung **`ruestplaene`** (nur Server schreibt, Import über `importe.py` wie die anderen Quellen, `--quelle excel_ruestblatt`), ein Dokument je **Artikel + Zeichnungsindex + Maschine**:

```
ruestplan
  artikel, zeichnung_nr, zeichnung_index, programm (NC-Nummer), kst, laufzeit, rohteil, werkstoff
  spannung[]      kanal (CH1/CH2), seite (HSP/GSP), spanndruck, backen, backenposition, distanzstuecke, reduzierbuchsen
  portal          palette, rohteil{backen, distanzstuecke, bemerkung}, fertigteil{…}
  werkzeuge[]     kanal, ort (revolver|magazin), seite, platz, esprit_id (= Benennung),
                  halter_text, schneide_text, operation, ausspannlaenge, angetrieben, drehzahl_max, richtung,
                  standzeit_soll (Stk), bemerkung, kpw (Zuordnung, anfangs leer)
  pruefmittel[], zeiss_messprogramm (ja/nein)
  aenderungen[]   datum, kst, grund, beschreibung, korrektur, ergebnis   (ohne Name)
  _herkunft       quelle excel_ruestblatt, datei (RB-Nr. bzw. Originalpfad im Haus), stand
```

**Wofür es gebraucht wird:**
1. **Initialdaten Drehen:** Halter + Schneide je Zeile sind die Vorlage für KPW Drehen. Freitext ist uneinheitlich (720 Halter-, 950 Schneidentexte, 1445 Paare). Zuordnung zu Komponenten über das Inventar (`Inventar_HU.xlsx`, Spalte „WinTool Syntax“) wie in `werkzeuge/komponenten.py` der Rüstblatt-Pipeline; was nicht passt, als Vorschlag zur Prüfung.
2. **Soll-Standzeit** (`Regel_SollStandzeitRuestblatt`): `standzeit_soll` füllt `auftraege.wkz[].standzeit`, Vergleich mit `v_einsatz_je_kpw`.
3. **Rüsten (Bereich 4):** Spannung, Portal und Änderungen erscheinen als Hinweise in „Rüsten: Fotos und Hinweise“ desselben Artikels + Maschine.
4. **Werkzeugliste/Platz:** Platz + Esprit-ID ergänzen die Werkzeugliste aus dem NC-Programm (`ncprogramm.py`); Revolver/Magazin passt zu `MAGAZINE` (Duoturn 7158/7159 zwei Revolver).
5. **Prüfmittel:** Grundlage für die Idee Prüfplan/Prüfmittel (1.5).

## 4. Offene Fragen an den Anwender

1. Welche Maschine ist gemeint, wenn nur „DuoTurn“ (7158 oder 7159?) oder „HT65 Powermill“ (7193?) eingetragen ist? 31 Dateien ohne eindeutige KST.
2. Bezug eines Rüstplans: Artikel + Zeichnungsindex + Maschine – oder reicht Artikel + Maschine (Index fehlt in ~40 % der Köpfe)?
3. Sind die Esprit-IDs (Benennung) über alle Teile einheitlich, d. h. ist `HSP_W` immer dasselbe Werkzeug? Dann könnte die ID direkt auf eine KPW zeigen.
4. Standzeit ohne Einheit = Stück? (321 mal „Stk“-artig, nie Minuten gefunden)
5. Die Excel-Pflege: Sollen die Blätter nach dem Import weiter gepflegt werden (dann regelmäßiger Abgleich) oder einmalig übernommen und danach in FINDUS gepflegt?
6. Blatt „Zoller“ ist überall leer – kann es in der Vorlage entfallen?
