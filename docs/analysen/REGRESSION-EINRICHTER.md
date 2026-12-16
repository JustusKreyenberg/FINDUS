# Regressionstest Rolle Einrichter (15.12.2026)

Bereich 4 (UI und Workflow), berührt 3, 7 und 16. Stand `main` 6f05bc5.

**Aufbau:** lokaler FINDUS-Server (SQLite) mit den Testdaten des Prototyps (18 Aufträge an #7044, 22 Exemplare, 37 KPW). Angemeldet als reiner Einrichter (`einrichter`, keine weiteren Rollen). Oberfläche im Browser in Handygröße (412 px) durchgespielt: Startseite, Einbau, Auftrag, Werkzeugpass, Ausbau, Abrüsten, Zoller, Nachbuchen, Standzeiten, Vorrichtungen, Rüstkisten, Rüstfotos.

**Was funktioniert:** Startseite „Für dich · Einrichter“ mit 9 Kacheln. Einbau per Chip + Maschine, Platzvorschlag je Maschine und Revolver (7158 R1/R2), Rückfrage bei fehlendem Auftrag mit Journal-Eintrag als Ausnahme, Schwesterwerkzeug mit DUPLO/ERSATZ_FUER in der Übertragungszeile. Unbekannter Chip und Maschinen-QR per Handscanner. Umlagern in eine Maschine wird korrekt abgewiesen. Rüstfotos und Vorrichtungen öffnen ohne Fehler.

## Befunde

| Nr. | Schwere | Befund | Vorschlag |
|---|---|---|---|
| 1 | **behoben 15.12.2026** | **Meldungen des Servers gehen verloren.** Belegter Platz beim Einbau zeigt nur „Speichern fehlgeschlagen (Fehler)“ statt „Platz T1 ist schon belegt“. Gleich bei „Am Zoller einmessen“ und beim Bereitstellen am Auftrag. Ursache: `einbauDo`, `einmessen`, `book` laufen über `run` statt `runA`. | auf `runA` umstellen |
| 2 | **behoben 16.12.2026** | **Ausbau „Direkt auf andere Maschine“ umgeht die Einbau-Prüfung.** Test: KPW 12283 von #7044 auf #7158 T1 gebucht, obwohl T1 belegt ist. Jetzt stehen zwei Werkzeuge auf T1, und die Übertragungszeile ist trotzdem vorbereitet. Es gibt keine Revolverwahl (Duoturn) und keine Prüfung von Auftrag und Messung. Widerspricht `Regel_EinbauScan`. | Ausbau setzt nur „bereitgestellt für #…“ (`ziel`). Eingebaut wird per Scan an der Zielmaschine, oder der Ausbau ruft `/api/einbau` auf. |
| 3 | **behoben 16.12.2026** | **Ausbau wählt „Zerlegen“ vor**, wenn kein Folgebedarf besteht und es kein Standardwerkzeug ist. Ein Tipp auf „Ausbau buchen“ zerlegt dann das gemessene Werkzeug und archiviert die Montage. Das widerspricht dem Werkzeugraum-Konzept (wiederverwenden statt neu aufbauen). | Vorauswahl „Komplett einlagern“ (Rückgaberegal). Zerlegen nur bewusst wählbar. |
| 4 | Lücke | **Einbau eines Werkzeugs, das noch in einer anderen Maschine steckt** (Test: 10079 aus #7066 nach #7044). Die Rückfrage nennt nur das Schwesterwerkzeug, nicht dass es aus #7066 ausgebaut wird. Der Einsatz an #7066 wird ohne Reststandzeit und Verschleiß geschlossen. | Hinweis „steckt noch in #7066 – dort ausbauen?“ und Ausbauwerte abfragen |
| 5 | Text | Die Rückfrage zum Schwesterwerkzeug hat die Knöpfe „Nicht einbauen / Trotzdem einbauen“ und den Satz „Wird als Ausnahme im Journal festgehalten“. Das ist aber ein normaler Fall, das Journal schreibt keine Ausnahme. | Knopf „Als Schwesterwerkzeug einbauen“, ohne Ausnahme-Text |
| 6 | **behoben 16.12.2026** | **Import öffnet Einsätze und Übertragungen.** Exemplare, die beim Import an einer Maschine stehen, bekommen einen Einsatz und eine Zeile „vorbereitet“ (16 nach dem Testimport, teils T leer oder L 0, T = KPW aus Altdaten). Bei der Übernahme des Altbestands würde der spätere Übertragungsdienst diese Zeilen in die Steuerungen schreiben. | Import (`wer="import"`) ohne Übertragung, oder Status „Altbestand“ (Bereich 3/7) |
| 7 | Lücke | **Abrüsten / Werkzeugsuche:** Die Sammelbuchung aus der Maschine ins Lager fragt weder Reststandzeit noch Verschleiß oder Zustand ab (Lücke im Controlling). Bei Rot („Nutzung an derselben Maschine“) gibt es keine Rückfrage. Es fehlt ein Filter auf eine Maschine. | Maschinenwahl oben; Ausbauwerte je Werkzeug oder Rückgabe „ungeprüft“; Rückfrage bei Rot |
| 8 | Bedienung | **Werkzeugpass an der Maschine:** „Ausbauen“ steht ganz unten, am Handy muss man scrollen. Darüber steht der NFC-Link-Block, den der Einrichter nicht braucht. | Steckt das Werkzeug in einer Maschine: „Ausbauen“ als ersten Knopf unter dem Kopf, NFC-Link einklappen |
| 9 | Lücke | **Auftrag aus Sicht des Einrichters:** Es gibt keinen Sprung „Einbau an #7044“ und keine Platzübersicht (was im Magazin für diesen Auftrag nicht gebraucht wird und raus kann; `docs/ROLLEN.md` „Platzkonflikte lösen“). Die Kachel heißt „Werkzeuge auf Auftrag buchen“, für den Einrichter ist sie aber sein Arbeitsvorrat. | Knopf „Einbau an #…“ im Auftrag, Abschnitt „kann raus“, Kachelname je Rolle |
| 10 | Rechte (→ 16) | Der Einrichter sieht und darf: Messwert erfassen, Zerlegen (auch „Schneide verschrotten“), Zusammenbauen aus dem Auftrag, Rüstkisten-Nummern vergeben, Lagerorte anlegen. Laut Rechte-Entwurf ist das Werkzeugraum. Der Server prüft nur „darf schreiben“. | entscheiden: Spätschicht-Sonderfälle ja, Stammdaten nein? |
| 11 | Text | In „Rüstkisten und Lagerorte“ steht noch „In die Maschine wird weiter über den Auftrag gebucht“. Das ist seit dem Einbau-Scan veraltet. | Text auf „Einbau an der Maschine (Chip + Maschinen-QR)“ |
| 12 | bekannt | „Standzeiten anpassen“ zeigt nur den ersten Auftrag (117237, ohne Werkzeugliste), die Ansicht ist leer bis auf „Übernehmen“. | steht schon unter Bereich 16 „Offen“ |
| 13 | klein | Die Maschinenauswahl beim Einbau ist eine feste Liste plus die Maschinen aus den Aufträgen. Die Testmaschinen 7246–7248 fehlen, solange sie keinen Auftrag haben. Ein QR-Scan von #7247 funktioniert, das Auswahlfeld bleibt dann aber leer. | Maschinenliste aus `prodat_maschinen` |

**Als feste Tests (16.12.2026):** Befunde 1, 2, 3 und 6 laufen bei jeder Prüfung mit – `tests/test_regression_befunde.py` (Server, SQLite und PostgreSQL) und `tests/test_e2e_einrichter.py` (Oberfläche im Browser, 412 px). Befund 2: Der Browser darf über `/api/write` kein Werkzeug mehr auf eine Maschine buchen; „Direkt auf andere Maschine“ hält die Ausbauwerte fest und läuft dann durch `/api/einbau` (Platz, Auftrag, Revolver). Zusätzlich sichert die Datenbank „ein Platz je Maschine und Magazin“ (Migration 0008, `Regel_PlatzEindeutig`). Befund 3: Vorschlag ohne Folgebedarf ist „Komplett einlagern“. Befund 6: Import an Maschinen = Altbestand, Zeile mit Status `altbestand`, wird nie geschrieben (`Regel_Altbestand`); doppelte Plätze im Altbestand meldet DQ26.

**Fehlt noch ganz** (laut `docs/ROLLEN.md`, geplant):
- ~~Ersatz anfordern bei Bruch (Eilanforderung)~~ – umgesetzt 15.12.2026 (`ersatz.py`)
- Rüstbeginn und Rüstende
- „Hinweise vom letzten Rüsten“ direkt in der Einbau-Ansicht (heute nur im Auftrag unter „Rüsten: Fotos und Hinweise“)

**Datenstand Prototyp:** Altdaten haben T = KPW-Nummer (z. B. T10079 an #7044). Neue Einbauten vergeben T = Platz (1, 2, 3 …). Beides steht nebeneinander im Magazin. Das ist bei echter Übernahme mit Befund 6 zu klären.
