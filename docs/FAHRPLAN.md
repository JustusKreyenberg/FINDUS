# Fahrplan bis zur Ablösung von WinTool und VF

Stand: 17.12.2026. Die Termine sind ein Vorschlag und noch nicht mit dem Anwender abgestimmt.
Arbeitsansicht: Claude-Sheet „FINDUS Lückenanalyse WinTool und Fahrplan“ (https://claude.ai/artifact/KBnMuuaDRjZ5TwdKH8Hzmz, Blätter „Lücken“ und „Fahrplan“). Quelle der Wahrheit ist diese Datei; das Sheet wird daraus und aus dem Arbeitsstand gepflegt.

**Meilenstein:** 29.01.2027 – Pilot auf den DMG-Fräsmaschinen, Weg Zoller → FINDUS → Maschine (Ziel laut `findus/START.md` 1.2: Ende Januar 2027).
**Kritischer Pfad:** IT (Prodat-Lesezugang, Netzzugang für LSV2 und Zoller, Server-VM, AD). Ohne Zusage der IT bis 23.12.2026 wird der Pilottermin knapp.

## Abweichung vom Zeitplan
Als Abweichung gilt:
- ein Schritt mit „Ziel bis“ in der Vergangenheit, der nicht „Erledigt“ ist,
- ein Schritt, der in den nächsten 3 Tagen fällig ist und noch „Offen“ steht,
- ein Schritt, dessen Voraussetzung (Spalte „Hängt ab von“) noch nicht erledigt ist, obwohl er schon „Läuft“.

## Schritte

| Ziel bis | Phase | Schritt | Bereich | Hängt ab von | Ergebnis |
|---|---|---|---|---|---|
| 23.12.2026 | 1 Voraussetzungen | Ersten echten Importlauf (WinTool, Aufträge) mit `--probe` starten, Befundzahlen ansehen, rauschende Regeln nachschärfen | 3 / 10 | Eingangsordner auf dem Test-PC | Befundzahlen je Regel liegen vor |
| 23.12.2026 | 1 Voraussetzungen | IT beauftragen: Prodat-Benutzer `findus_lesen`, Netzzugang des Test-PCs zum Zoller und zu einer iTNC 530 für LSV2 | 3 / 7 | IT | Zusage der IT mit Termin |
| 23.12.2026 | 1 Voraussetzungen | VF-Soll-Datei zu KPW 10165 erzeugen lassen, sofort aus `SollDaten` kopieren. Adapter-Feldname, Z-Soll und Toleranzen vergleichen | 6 | Programmierer | Vergleich dokumentiert, Abweichungen im Code behoben |
| 30.12.2026 | 1 Voraussetzungen | Google-Entwicklerregistrierung der App (kostenloses Konto mit begrenzter Verteilung) klären und durchführen | 5 | – | App `de.findus.scan` registriert, Frist 01.03.2027 gesichert |
| 30.12.2026 | 1 Voraussetzungen | Entscheidungen einholen: Pilot-Maschinenliste, Hermle im Pilot, Steuerung für 7093 / 7158 / 7159 / 7221, KPW-Nummernkreis, Postprozessor nach VF | 7 / 8 / 10 | Anwender | Entscheidungen stehen in START.md und Ontologie |
| 08.01.2027 | 2 Kette bauen | Werkzeugtabelle-Modul für TOOL.T (530) und TOOL.CSV (640) bauen, zeilengleich gegen die drei Beispieltabellen testen | 7 | Beispieltabellen aus „VF Drop“ | Tests grün |
| 08.01.2027 | 2 Kette bauen | Skript für Maschinen-IPs (nur lokal, in der FINDUS-DB) | 7 | Prodat-Lesezugang | IPs in der DB, nirgends im Repo oder Chat |
| 15.01.2027 | 2 Kette bauen | LSV2-Test an einer iTNC 530: erst nur lesen, dann Testzeile in TOOL.T schreiben | 7 | Netzzugang durch die IT | TOOL.T gelesen, Testzeile geschrieben und wieder entfernt |
| 15.01.2027 | 2 Kette bauen | Übertragungsdienst: Zeilen „vorbereitet“ schreiben und auf „geschrieben“ setzen, „altbestand“ nie anfassen | 7 | Werkzeugtabelle-Modul, LSV2-Test | Einbau-Scan führt bis in die Steuerung |
| 15.01.2027 | 2 Kette bauen | Zoller: Pilot-Maschine „FINDUS“ mit Ausgabe in Freigabeordner, zweiter Test mit echtem Exemplar inklusive Messvorgabe aus WinTool | 6 | Netz Test-PC zum Zoller | Messung kommt ohne Handarbeit zurück in FINDUS |
| 22.01.2027 | 3 Pilot vorbereiten | Server auf Pilotbetrieb stellen: Takte zurück auf 15 min bzw. täglich 03:00, `.env`-Zeilen entfernen, Sicherungsziel, HTTPS, Anmeldung über AD | 3 | IT (Server-VM, AD) | Server läuft ohne Testeinstellungen |
| 22.01.2027 | 3 Pilot vorbereiten | Testhandys: neue App mit Kamera und QR, Foto und QR am Gerät testen, Geräteauswahl und Update-Weg mit der IT klären | 5 | Google-Registrierung | Handys installieren und aktualisieren ohne USB |
| 22.01.2027 | 3 Pilot vorbereiten | Regressionstests auf weitere Rollen ausdehnen (Werkzeugraum, Bediener, Zoller) | 2 / 4 | – | Je Rolle ein Browser-Test grün |
| 29.01.2027 | 3 Pilot vorbereiten | **Pilot:** Weg Zoller → FINDUS → Maschine auf den DMG-Fräsmaschinen | alle | alle Schritte oben | Ein KPW läuft von Chip über Montage, Zoller und Buchung bis auf die Maschine |
| 12.02.2027 | 4 WinTool ablösen | Pilot auswerten, Befunde als Tests festschreiben. NC-Mappe lesend anbinden und Parallelbetrieb mit DQ23 prüfen | 10 / 2 | Pilot | Abweichungsliste Werkzeugliste FINDUS gegen WinTool |
| 26.02.2027 | 4 WinTool ablösen | Programmierer-Oberfläche (NC-Programme ablegen, Werkzeugkatalog) und KPW-Neuanlage in FINDUS | 4 / 8 | Entscheidung Speicherort NC-Datei | Programmierer arbeitet ohne WinTool-Oberfläche |
| 26.02.2027 | 4 WinTool ablösen | Neue Quelle für Werkzeugdaten klären (hyperMILL-Export), Klassenzuordnung und Feldbedeutungen in `wintool_import.py` übernehmen | 8 | Entscheidung CAM-Übergabe | Import ohne WinTool möglich |
| 31.03.2027 | 4 WinTool ablösen | Ist-Standzeit aus der Steuerung, Soll-Standzeit aus dem Rüstblatt, Zykluszählung entscheiden | 7 / 11 / 10 | LSV2-Test, Rüstblatt-Anbindung | Standzeitvergleich im Einsatz ohne Handschätzung |
| 31.03.2027 | 4 WinTool ablösen | Drehen: Excel-Rüstblätter auswerten und Initialdaten importieren | 8 | `excel_sammeln.py` im Haus | Drehwerkzeuge in FINDUS |
| 31.03.2027 | 4 WinTool ablösen | Entscheidung zu VF-Altdaten, Abschalttermin für VF und WinTool planen | 10 | Ergebnis des Parallelbetriebs | Termin steht |

Die Lücken, aus denen der Fahrplan folgt (26 Punkte, Funktionen und Daten), stehen im Sheet auf dem Blatt „Lücken“.
