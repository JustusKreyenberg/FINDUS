# Werkzeugtabelle TNC 640 – Befund an KST 7271 (Entwurf, Stand 18.12.2026)

Quelle: eine von VF erzeugte `TOOL.CSV` (Programm der Gruppe BC, KST 7271, DMF 300-11, TNC 640, Norderstedt) und das zugehörige NC-Programm. Beides nur gelesen; aus dem Programmkopf wurde nichts übernommen (Kunde, Teilname, Zeichnung bleiben draußen, Regel 1.3).

Betrifft Bereich 7 (Übertragung zur Maschine), Bezug zu Bereich 8 (Bedarf brutto/netto) und `VF-DROP-BEFUND.md` Abschnitt 3.

## 1. Dateiform
- Kopfzeile, Trennzeichen Komma, Zeilenende CRLF, **keine Zeilenschaltung am Dateiende**.
- 64 Spalten je Zeile; belegt sind 18: `T, NAME, L, R, R2, ANGLE, CUT., DIRECT., DOC, LAST_USE, LCUTS, LIFTOFF, PITCH, PLC, PTYP, T-ANGLE, TYP, DM_TLOAD`. Der Rest bleibt leer oder 0/-1.
- Zahlen mit Vorzeichen als `+127.129` (L, R, R2, ANGLE, T-ANGLE), `LCUTS` ohne Vorzeichen.
- `DOC` auf 31 Zeichen mit Leerzeichen aufgefüllt (640-Grenze).
- Sortierung nach `NAME` aufsteigend.

## 2. Feldzuordnung (VF-Regel → Spalte → FINDUS-Quelle)
| Spalte | Beobachtung an 7271 | Regel (VF-Befund 3) | FINDUS-Quelle |
|---|---|---|---|
| T | Platz, nicht lückenlos (112, 123, 124 …) | Schreiber vergibt den Platz | Platz beim Einbau (Bereich 4), `uebertragungen` |
| NAME | KPW-ID, 5 Ziffern | Werkzeugname = KPW | KPW-Nummer |
| L | Zoller-Länge | Zoller `Laenge1` | Messung am Zoller |
| R | Zoller-Quer als Radius, bei Bohrern WinTool-Ø/2 | RQuerVollRadius / Ausnahmen | Messung, sonst Ø/2 aus der Messvorgabe |
| R2 | = R bei Kugel/Lollipop (TYP 14), sonst 0 | Torus/Kugel | KPW-Klasse + Eckenradius |
| CUT. | Zähnezahl | WinTool `TEETH` | KPW |
| DIRECT. | überall „-“ | SENSE 3 → „+“ | KPW-Drehrichtung (**prüfen**) |
| ANGLE | 6° Schrupp/Kugel, 0 Bohrer und Gewindebohrer | Eintauchwinkel | KPW-Klasse |
| T-ANGLE | 140° bei Bohrern | Spitzenwinkel | KPW `CARC` |
| PITCH | 0,8 / 0,7 bei Gewindebohrern | Steigung | KPW `P` |
| LCUTS | Schneidenlänge | `CLENGTH` | KPW |
| TYP | 1 Bohrer, 2 Gewindebohrer, 10 Fräser, 14 Kugel/Lollipop | Nummer je Klasse | KPW-Klasse (Tabelle in VF-DROP-BEFUND 4) |
| PLC | überall 2 | Bit 1 Innenkühlung | KPW-Kühlung |
| LIFTOFF | überall „Y“ | „N“ nur Rückwärtssenker/Taster | KPW-Klasse |
| LAST_USE | fester Platzhalter | – | muss FINDUS nicht schreiben, aber Wert für zeilengleiche Ausgabe festlegen |
| LBREAK / RBREAK | überall 0 | Bohren 0,1/0; Fräsen 0,1/0,5 | **weicht ab** – je KST-Vorlage (`Templates/MachineSpecificData/7271`) prüfen |

## 3. Nettoliste
- Das Programm ruft 17 verschiedene KPW auf (`TOOL DEF` im Vorlademuster, danach `TOOL CALL "…"`; dazu Wiederaufrufe ohne Namen nur mit Drehzahl, `TOOL CALL S…`). Die CSV enthält **12**, die Namen sind eine Teilmenge der Programm-KPW.
- Die fehlenden fünf stehen schon an der Maschine. **VF liest bei jedem Lauf die Werkzeugtabelle der Maschine** (Anwender 18.12.2026) und schreibt nur, was dort fehlt: Programmliste minus vorhandene.
- Die vorhandenen Werkzeuge behalten ihren Platz; deshalb die Lücken bei T.

## 4. Folgen für FINDUS
- Nettoliste = Programmliste (`ncprogramm.py`) minus KPW, die an der Maschine stehen.
- **Quelle für „steht an der Maschine“:** (a) FINDUS-Exemplare mit Ort = Maschine und offenem Einsatz, (b) die Tabelle der Steuerung selbst lesen wie VF. (b) ist die Wahrheit, (a) stimmt erst, wenn der Bestand an der Maschine vollständig in FINDUS steht (Altbestand, `Regel_Altbestand`). Vorschlag: beim Schreiben (b) lesen und mit (a) abgleichen; Abweichung als Datenqualitätsbefund. Weg zum Lesen der 640: LSV2 oder OPC UA (Bereich 7).
- Randfall: KPW steht an der Maschine, ist aber am Standzeitende oder gebrochen. VF erkennt das aus der Tabelle allein nicht; FINDUS kennt Reststandzeit und Ersatzanforderung (Schwesterwerkzeug, `Regel_Schwesterwerkzeug`).

## 5. Offen
1. Gibt es für 7271 eine eigene VF-Vorlage (`Templates/MachineSpecificData/7271`)? Erklärt LBREAK/RBREAK = 0 und DIRECT. = „-“.
2. Wie liest die TNC 640 die `TOOL.CSV` aus `tooltab` ein (Import-Funktion), und wie liest man die Tabelle der Maschine aus?
3. Bedeutung des Anhangs `__002` im Dateinamen (Fassung, Index oder Schreibvorgang)?
4. Weitere Programme/Maschinen (7143, 7191, 7192, 7246–7249, 7276) vergleichen, bevor das Modul gebaut wird; Beispiel mit anonymisiertem Kopf nach `tests/beispiele/` legen.
