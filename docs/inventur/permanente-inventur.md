# Permanente Inventur – Konzept (Stand 18.12.2026)

**Status:** Konzept, nicht umgesetzt. Bereich 9 (Lager / Hänel / Inventar), Zählung am Handy gehört zu Bereich 4.
**Auftrag (Anwender 18.12.2026):** Alles betrachten (Verbrauchswerkzeuge, Aufnahmen/KPW, Inventar). Das Verfahren soll wirtschaftsprüfungstauglich sein. Umsetzung noch nicht final.

## 1. Ziel
Die Stichtagsinventur wird durch laufendes Zählen ersetzt. Jedes Zählobjekt wird mindestens einmal im Geschäftsjahr körperlich gezählt, jede Zählung ist nachweisbar, Differenzen werden geprüft und freigegeben. Nebeneffekt: Bestandsgenauigkeit steigt, weil Fächer mit Auffälligkeiten öfter gezählt werden.

## 2. Rahmen für die Prüfbarkeit (Annahme, mit Buchhaltung und Wirtschaftsprüfer zu bestätigen)
Keine Rechtsberatung. Gängige Voraussetzungen einer permanenten Inventur (§ 241 HGB, GoBD, Einkommensteuer-Richtlinien R 5.3):
- Bestandsfortschreibung mit Beleg für jeden Zu- und Abgang (Prodat `lag`/`lagerlog`, später FINDUS-Belege).
- Mindestens einmal im Jahr körperliche Aufnahme jedes Bestands.
- Aufzeichnung von **Tag, Ergebnis und durchführender Person** je Zählung.
- Differenzen werden dokumentiert, begründet und erst nach Freigabe gebucht.
- Aufzeichnungen sind unveränderbar (nur Storno/Gegenbuchung, kein Überschreiben).
- Aufbewahrung nach den Fristen für Inventare und Belege.

## 3. Entscheidung: Name des Zählers wird gespeichert
**Entscheidung Anwender 18.12.2026:** Für die Prüfbarkeit wird gespeichert, wer gezählt hat. Das ist eine Ausnahme zu START.md 1.3 (wie die Entscheidung zum NC-Programmierer vom 16.12.2026).

Rahmen der Ausnahme:
- **Zweck:** Nachweis der Zählung gegenüber Wirtschaftsprüfer und Finanzamt. Kein anderer Zweck.
- **Wo:** nur in der FINDUS-Datenbank im Haus. Quelle ist das FINDUS-Benutzerkonto, nicht Prodat und nicht WinTool.
- **Wer sieht es:** Rollen Lager/Einkauf, Controller, Admin und der Prüfexport. Nicht in der Oberfläche der Bediener und Einrichter.
- **Keine Auswertung über Personen:** keine Zählleistung, keine Fehlerquote oder Rangliste je Person. Alle Kennzahlen und Grafana-Sichten laufen ohne das Feld (Regel Leistungskontrolle, ROLLEN.md).
- **Nicht in Repo, Testdaten und Claude-Chats:** Testdaten verwenden erfundene Kürzel.
- **Technik:** Feld `gezaehlt_von`, ebenso `freigegeben_von`. `findus/server/datenschutz.py` und die Feldprüfung brauchen dafür eine ausdrückliche Ausnahme für genau diese Felder. Die Sichten `v_*` für Grafana enthalten sie nicht.
- **Rechtsgrundlage und Frist (zu klären):** vermutlich rechtliche Verpflichtung (Art. 6 Abs. 1 lit. c DSGVO) bzw. § 26 BDSG; Aufbewahrungsdauer mit der Buchhaltung festlegen; Eintrag im Verzeichnis der Verarbeitungstätigkeiten (Bereich 15).

## 4. Zählobjekte
| Art | Objekt | Soll aus | Zählen |
|---|---|---|---|
| Verbrauchsware | Fach/Platz (Hänel-Tablar, Schrankfach) | Prodat `lag` (Lagerort HU \| WKZ), Hänel-Nr. `art.ak_nrhl` | Menge je Artikel im Fach |
| Aufnahmen, KPW | Exemplar mit Chip, Ort | FINDUS (Ort, Rüstkiste, Maschine) | Chip-Scan der Runde, kein Mengenfeld |
| Inventar, Prüfmittel | Einzelstück (Prodat `artinventar`) | FINDUS-Inventar bzw. Prodat | Vorhanden ja/nein, Ort, Prüftermin |

Bei Schränken mit mehreren Schubladen wird das Fach als Schrank → Schublade → Fach erfasst (passt zu Pick by Light, START.md 1.5).

## 5. Tagesliste (Auswahl der zu zählenden Objekte)
FINDUS schlägt täglich eine kleine Liste vor, nach Priorität:
1. Anlass: Fach wurde beim Entnehmen leer, Entnahme größer als der Bestand, Bestand unplausibel.
2. Differenz bei der letzten Zählung (Nachzählung nach Frist).
3. Mischfach, doppelter Stammsatz, Artikel an zwei Plätzen (Befunde aus der Datenqualität).
4. Hoher Wert oder viele Bewegungen (ABC-Prinzip, A-Teile öfter).
5. Am längsten nicht gezählt.

Pflicht: Jedes Objekt wird mindestens einmal je Geschäftsjahr gezählt. Die Abdeckung ist jederzeit sichtbar (Grafana). Die Tagesliste wird so groß gewählt, dass die Jahresabdeckung erreicht wird; eine Notfallauswahl füllt am Jahresende Lücken.

## 6. Ablauf einer Zählung
1. Zähler scannt den Fach-QR (`FINDUS:ORT:…`) bzw. startet die Chip-Runde.
2. **Blindzählung:** Der Sollbestand wird nicht angezeigt. Zähler gibt Menge ein.
3. Weicht Ist vom Soll ab (Toleranz je Artikelklasse, offen), verlangt FINDUS eine **Nachzählung durch eine zweite Person**.
4. Bestätigt die Nachzählung die Abweichung, entsteht eine **Differenz** mit Menge, Wert (aus dem letzten Einkaufspreis) und Befund in der Datenqualität.
5. **Freigabe der Differenz** durch Lager/Einkauf oder Meister (Vier-Augen-Prinzip), mit Begründung aus einer festen Liste (Schwund, Falschbuchung, Bruch, Fund …).
6. Korrekturbuchung: in der Testphase nur als vorbereiteter Satz in FINDUS (Prodat lesend). Später als Buchung in Prodat; FINDUS-Belegnummer im Text (`l_azutx`).
7. Die Zählung selbst wird nie geändert oder gelöscht, nur storniert (neue Zeile mit Verweis).

## 7. Datenmodell (Entwurf, Feldnamen nach FN01–FN11)
Tabelle `zaehlauftrag`: `zaehlauftrag_id`, `objekt_art` (fach / exemplar / inventar), `objekt_id`, `grund` (anlass / rollierend / differenz / jahresende), `erstellt_am`, `faellig_am`, `status`.
Tabelle `zaehlung`: `zaehlung_id`, `zaehlauftrag_id`, `gezaehlt_am`, `gezaehlt_von`, `soll_menge`, `ist_menge`, `ist_orte` (bei Chip-Runden), `ist_nachzaehlung` (ja/nein), `differenz_menge`, `differenz_wert_eur`, `storniert_von_zaehlung_id`.
Tabelle `zaehldifferenz`: `zaehldifferenz_id`, `zaehlung_id`, `grund`, `freigegeben_am`, `freigegeben_von`, `buchung_beleg` (FINDUS-Beleg bzw. später Prodat-Bezug), `status`.
Migration nur ergänzend (`db/migrations/`), ER-Verweise in `ontologie/quelle.py` (`ENTITAETEN`, `BEZIEHUNGEN`), neue Regel in der Datenqualität (z. B. „Objekt länger als 12 Monate nicht gezählt“, „Differenz nicht freigegeben“).

## 8. Prodat und Hänel
- Prodat bleibt in der Testphase lesend, keine neuen Tabellen oder Views dort.
- Prodat ist Master, Hänel Slave. FINDUS schreibt keine eigene .job-Datei, solange Prodat führt.
- Läuft in Prodat eine Inventur auf einem Platz, bricht jede Lagerbuchung dort mit einer Exception ab. FINDUS-Zählungen setzen deshalb keine Prodat-Inventursperre und beeinflussen den Betrieb nicht; erst die Korrekturbuchung greift in Prodat ein.
- Soll-Bestand für Verbrauchsware kommt aus `lag` (`SUM(lg_anztot)` je Artikel und Ort), Schlüssel für den Abgleich mit Hänel ist `art.ak_nrhl`.
- Prodat-Einstellungen beachten: leere Plätze werden gelöscht (`DelEmptyLagO`), keine negativen Bestände (`no_neg_lag`). Ein später gefundener Bestand braucht daher einen Zugang (INSERT), keine einfache Bestandsänderung.

## 9. Rollen
- **Zählen:** Werkzeugraum, Lager/Einkauf (Nachzählung immer eine andere Person als die erste Zählung).
- **Differenz freigeben:** Lager/Einkauf oder Meister, nicht dieselbe Person wie der Zähler.
- **Einsicht Zählprotokoll mit Namen:** Controller, Admin, Prüfexport.
- Rechte feiner im Bereich 16 festlegen.

## 10. Prüfexport und Kennzahlen
- **Zählprotokoll** je Zeitraum: Objekt, Datum, Ist, Soll, Differenz, Zähler, ggf. Nachzähler, Freigabe (nur Prüfexport und Rollen aus Abschnitt 9).
- **Kennzahlen ohne Personenbezug:** Zählabdeckung im Geschäftsjahr, Bestandsgenauigkeit je Tableau und Artikelklasse, wiederkehrende Differenzen je Fach, offene Differenzen.
- Jahresabschluss: Liste „nicht gezählt“ muss leer sein oder begründet werden.

## 11. Stufen
0. **Sofort ohne Code:** Zählliste (Claude-Sheet „Inventur Hänel HU – Zählliste“) in Portionen abarbeiten, Zähler und Datum handschriftlich/Sheet festhalten. Hänel-Neuabgleich über `ak_nrhl` (offen in Bereich 9).
1. Zählung am Handy, Tabellen, Tagesliste, Differenzfreigabe, Befunde, Prüfexport (Bereiche 4, 9, 3).
2. Auslöser aus Entnahmen (leeres Fach) und Pick by Light (Februar 2027); Korrekturbuchung in Prodat nach dem Schreibzugang (Bereich 10).

## 12. Offen
- Abstimmung des Verfahrens mit Buchhaltung und Wirtschaftsprüfer (Annahmen in Abschnitt 2 bestätigen, Aufbewahrungsfristen).
- Rechtsgrundlage und Verzeichnis der Verarbeitungstätigkeiten für das Namensfeld.
- Toleranzen je Artikelklasse und Wertgrenze für die Freigabe (Meister oder zusätzlich Controller).
- Gilt die Pflicht „einmal im Jahr“ je Fach oder je Artikel? (Mischfächer, Artikel an mehreren Plätzen.)
- Aufnahmen: Zählen aller Chips je Ort in einer Runde oder je Maschine/Magazin; Umgang mit Exemplaren an Maschinen (Soll = laut Einsatz).
- Zählung ohne Chip (Standardwerkzeuge ohne Aufnahme-Chip) → siehe Bereich 4 „Bestand aufnehmen“.
- Schlüssel Zählung ↔ Konto: Gast- oder Schichtkonten sind für die Nachweisbarkeit nicht zulässig (persönliche Anmeldung, Bereich 3/16).
