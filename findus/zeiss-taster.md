# Zeiss-Messtaster in FINDUS – Befund und Modell (Idee, Stand 11.12.2026)

Status: **Idee / später.** Es ist nichts umgesetzt. Grundlage sind die Dateien im Findus-Ordner `Zeiss/`.

## Was die Dateien zeigen
- **Tasterelemente.xlsx** ist ein Export aus dem Zeiss-Taster-Konfigurator für ein Tastersystem. Es enthält 8 Bilder und einen Elementbaum:
  - Wechselteller (VAST XXT TL3, Gewinde M3 XXT)
  - Verlängerung (50 mm, Kohlefaser)
  - Würfel (Titan)
  - 5 Taststifte, je mit Form (gerade oder Zylinder), Ø Kugel, Länge, Messlänge, Schaft, Material, Gewicht, **Best.-Nr.** (z. B. 626103-…), **Tastername** und **Tasternummer**
  - Schraube
- **probe_mapping.csv** hat 99 Zeilen für 43 Tastersysteme. Sie ordnet alte Systemnamen (z. B. „D0,8 x 25“) einer **neuen Nummer QT42000 …** zu und alte Tasternamen (A0_B0 …) neuen Namen mit Richtung: `1_-Z`, `2_+Y`, `3_+X`, `4_-Y`, `5_-X`, `6_-Z`. CAA-Varianten haben eigene Nummern (QT42002CAA).

## Abbildung in FINDUS (analog Komplettwerkzeug)
| FINDUS heute | Zeiss |
|---|---|
| Komponente (Artikel, Hersteller-Nr.) | Tasterelement (Wechselteller, Verlängerung, Würfel/Stern, Taststift, Schraube) mit Zeiss-Best.-Nr. |
| Komplettwerkzeug (KPW-Nr.) | **Tastersystem QT42xxx** (Stückliste der Elemente, Bild) |
| Messpunkte je KPW | **Antastelemente** je System: Nummer, Name (Richtung), Ø Kugel, Länge |
| Exemplar mit Chip, Ort, Messhistorie | Tastersystem-Exemplar mit Ort, Status, **Kalibrierhistorie** je Antastelement (Ø effektiv, Formabweichung, Datum) |
| Werkzeugliste je NC-Programm | **benötigte Tastersysteme je Messprogramm** |

Prodat-Vorbild für Einzelstücke mit Prüfzyklus: `artinventar` (Prüfzyklus, letzte und nächste Prüfung, Freigabe) und `artinventarausgabe` (Ausgabe und Rückgabe).

## Offen
- Zeiss-Software (Calypso?): Ablage der Messprogramme; Export der Kalibrierergebnisse je Antastelement (Datei/Format)
- Sind die QT42xxx-Nummern als Stammnummern festgelegt?
- Liste der Messmaschinen (KST)

> **Stand 18.12.2026:** Die Verwaltung ist als Prototyp umgesetzt, siehe `docs/MESSTASTER.md` und START.md Bereich 17.
