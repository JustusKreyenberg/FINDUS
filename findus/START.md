# CNCnow / FINDUS – Einstieg für neue Threads (Stand 18.12.2026, 14)

**Jeder Thread liest Abschnitt 1 ganz.** Danach nur den Abschnitt des Bereichs, um den es im Thread geht (Übersicht in 1.6). Details stehen in den verlinkten Dateien.

---

## 1. Für jeden Thread

### 1.1 Arbeitsweise
**Quelle der Wahrheit ist das GitHub-Repo `JustusKreyenberg/FINDUS`.** Führend ist das Claude-Projekt „FINDUS“ im Firmenkonto; es liest das Repo über die Synchronisierung, Repo-Dateien werden nicht als Projektdateien kopiert. Das alte Projekt „CNCnow“ im persönlichen Konto wird nur noch gelesen (Umzug 16.12.2026).

Am Ende jedes Threads, in dieser Reihenfolge:
1. **Repo:** Änderungen auf einem neuen Branch committen (Name nach Bereich, z. B. `findus/zoller-test`, siehe 1.6) und pushen. Nie direkt auf `main`. Ist die automatische Prüfung grün, übernimmt GitHub den Branch selbst nach `main` und löscht ihn. Ist sie rot, Fehler beheben und erneut pushen. Soll der Anwender vorher draufschauen: Branch `entwurf/…` nennen, dann wird nur geprüft.
2. **Ontologie:** nur in `ontologie/quelle.py` ändern, danach `python3 ontologie/build.py`.
   **Oberfläche:** Wurde das Artifact **„FINDUS Prototyp“** (https://claude.ai/artifact/TYhK9Q2dyqmrmwW2ucHAf9) geändert, dieselbe Datei als `findus/server/static/index.html` einchecken (und umgekehrt: Änderungen an `index.html` im Repo als Artifact veröffentlichen). **Hilfe:** Neue oder geänderte Ansicht → Text in `docs/hilfe/texte.json`, dann `python3 docs/hilfe/build.py` (die Prüfung bricht sonst ab). **Datenbank:** neue Tabellen nur als Migration in `db/migrations/` (siehe README dort).
3. **Schaubild:** Hat sich eine Funktion der App, ein Ablauf oder ein Status (fertig / Prototyp / wartet / geplant) geändert, `docs/SCHAUBILD.md` anpassen (Stand-Datum und Zeile unter „Änderungen“). Danach `python3 docs/schaubild/build.py` ausführen und das Artifact **„FINDUS Schaubild“** (https://claude.ai/artifact/FjubNw5yi7jpPLz7vDFmnV) mit `docs/schaubild/index.html` neu veröffentlichen, dieselbe Adresse.
4. **Diese Datei:** nur den Abschnitt des eigenen Bereichs aktualisieren (Stand, Offen), dazu die Roadmap. Betrifft eine Änderung einen anderen Bereich, dort nur eine Zeile unter „Offen“ ergänzen.

Hat ein Thread keinen Zugriff auf das Repo: geänderte Dateien vollständig ausgeben und im nächsten Thread mit Repo-Zugriff einchecken. Claude arbeitet in der Cloud und braucht keinen Zugriff vom Firmen-PC. Der Anwender hat das Repo lokal in GitHub Desktop (`C:\dev\FINDUS`) und holt den Stand mit „Fetch origin“ / „Pull origin“.

### 1.2 Worum es geht
**CNCnow** ist das Gesamtprojekt: Fertigung in Werk 2 Henstedt-Ulzburg digital unterstützen, langfristig mit einem Endgerät je Mitarbeiter, über das alle Betriebsdaten erfasst und Informationen bereitgestellt werden. **HU = Henstedt-Ulzburg, nicht Ungarn.**

**FINDUS** ist das größte Teilprojekt, die Werkzeugverwaltung.
- FINDUS **ersetzt ValueFacturing (VF) und WinTool**.
- **Ziel:** Ende Januar 2027 läuft der Weg Zoller → FINDUS → Maschine im Pilot auf den DMG-Fräsmaschinen.
- **Langfristig** wird Prodat abgelöst; die FINDUS-Datenbank wird führend.

Kette: Chip (Neosid, ISO 15693, fest an der Aufnahme) → Komplettwerkzeug montieren → am Zoller einmessen → auf die Maschine buchen → Ausbau (andere Maschine / einlagern / zerlegen).

Weitere Teilprojekte im selben Repo: Rüstblatt-Pipeline, Plantafel (Grafana), Portallader, LUNA (Export/Zoll).

### 1.3 Feste Regeln (immer einhalten)
- **Benennung:** Komplettwerkzeug = **KPW**, nie „KW“.
- **Datenschutz:**
  - keine Personennamen und keine MA-Nummern in Ontologie und Testdaten
  - Personenfelder nicht übernehmen: Who, MSign, GSign, USign, WindowsUser, WinToolUser, Signed, UserIDInserted/Modified, Personennamen in lifsch.l_azutx
  - Es gibt keinen Betriebsrat; die Begründung ist DSGVO/BDSG.
  - Ausnahme (Entscheidung Anwender 16.12.2026): Wer ein NC-Programm gemacht hat, wird gespeichert – aus Prodat `a2w_ncby` und aus dem NC-Programmkopf (AUTOR/ERSTELLDATUM). Zweck: Der Einrichter muss wissen, wen er bei Änderungswünschen anspricht. Nur in der FINDUS-Datenbank im Haus, keine Auswertung über Personen, nicht in Testdaten (dort erfundene Kürzel).
  - Ausnahme (Entscheidung Anwender 18.12.2026): Wer eine Inventurzählung durchführt und eine Bestandsdifferenz freigibt, wird gespeichert (`gezaehlt_von`, `freigegeben_von`), damit die Inventur wirtschaftsprüfungstauglich ist. Nur in der FINDUS-Datenbank im Haus, sichtbar für Lager/Einkauf, Controller, Admin und den Prüfexport, keine Auswertung über Personen, nicht in Testdaten, Repo und Claude-Chats. Konzept `docs/inventur/permanente-inventur.md`.
- **Keine IP- oder MAC-Adressen** von Maschinen in Chats oder Projektdateien. FINDUS liest sie selbst auf dem eigenen Server aus Prodat.
- **Kein Kundenname und keine Artikelbezeichnung an Claude** (Chats, Projektdateien, Repo, Dateien, die Claude liest). In der FINDUS-Datenbank im Haus sind sie erlaubt (Klarstellung Anwender 13.12.2026). **Ausnahme Rüstblätter (18.12.2026):** Teilename und Mitarbeiterkürzel in den Excel-Rüstblättern sind interne Daten und dürfen an Claude; der Kunde wird weiterhin immer geleert (`excel_sammeln.py`, `--streng` für mehr).
- **Keine Zugangsdaten im Repo** (`.env`, Vorlage `.env.example`).
- **Prodat:**
  - **Testphase:** nur lesend.
  - **Später** schreibt FINDUS direkt in die Prodat-DB (Entscheidung 11.12.2026).
  - Keine neuen Tabellen oder Views in Prodat.
- **Ordner auf dem Rechner** (`docs/ordner-zuordnung.md`):
  - Zugriff je Unterhaltung nur auf den passenden Unterordner: `…\Desktop\Claude\Findus` bzw. `…\Desktop\Claude\Luna`
  - Standard ist nur Lesen; Schreiben nur auf ausdrücklichen Wunsch und nur in einen Unterordner `Ausgabe`
  - nie löschen
- **IT-Rahmen:** PowerShell-Skripte und USB zum Handy sind gesperrt.

### 1.4 Wo liegt was
| Thema | Datei |
|---|---|
| Repo, Arbeitsweise, Prüfung | `README.md`, `.github/workflows/pruefen.yml` |
| Server, Start, Importe, Zoller, LSV2, Lagerbelege | `findus/server/README.md`, `server.py` |
| Neuen Server aufbauen, Sicherung, Wiederherstellung | `docs/SERVER-AUFBAU.md`, `db/migrations/` + `db/migrate.py`; Windows: `docs/WINDOWS-TESTSERVER.md` |
| Prodat-Lager, Hänel, Inventar (Befund) | `findus/server/prodat_lager_befund.md` |
| Inventur Hänel | `docs/inventur/haenel-hu-inventur.md` |
| Permanente Inventur (Konzept) | `docs/inventur/permanente-inventur.md` |
| Android-App | `findus/android/`, `findus/android/README.md` |
| Prototyp-Oberfläche | Artifact „FINDUS Prototyp“ (https://claude.ai/artifact/TYhK9Q2dyqmrmwW2ucHAf9) = `findus/server/static/index.html` |
| NC-Programm ablegen, Werkzeugliste, interner Index je Maschine (Programmierer) | `docs/NC-PROGRAMM-ABLAGE.md`, `findus/server/ncprogramm.py` |
| Rüstblatt-Pipeline, Dateiformate Esprit | `werkzeuge/`, `docs/ruestblatt-anleitung.md`, `docs/esprit-dateiformat-notizen.md`, `merkmale/` |
| Plantafel, Alarmierung | `plantafel/`, `docs/Handout_Prodat_Grafana.md` |
| Portallader | `portal/`, `portal/portal-konzept.md` |
| LUNA | `export/`, `export/LUNA-UEBERGABE.md`, `db/migrations/luna/` |
| Begriffe, Regeln, offene Punkte | `ontologie/ONTOLOGIE.md` (Quelle `quelle.py`) |
| Schaubild | `docs/SCHAUBILD.md` → Artifact „FINDUS Schaubild“ (https://claude.ai/artifact/FjubNw5yi7jpPLz7vDFmnV) |
| **Hilfe** für Anwender (Knopf „?“ in der App, druckbar) | Quelle `docs/hilfe/texte.json` → `index.html` + `docs/HILFE.md` |
| Fahrplan bis zur Ablösung WinTool/VF, Abweichung vom Zeitplan | `docs/FAHRPLAN.md` (Arbeitsansicht: Claude-Sheet „FINDUS Lückenanalyse WinTool und Fahrplan“, https://claude.ai/artifact/KBnMuuaDRjZ5TwdKH8Hzmz) |
| Roadmap / Featureliste | Claude-Sheet „FINDUS Roadmap – Featureliste“ (https://claude.ai/artifact/LSLxSsFViXoZRDTN6BdbXQ; Blätter Übersicht, Features, Maschinen) |
| Rollen und Rechte (Brainstorming) | `docs/ROLLEN.md` |
| Datenbank: Feldnamen, Verzeichnis aller Spalten und Felder | `ontologie/quelle.py` (`FELDER` …), `ONTOLOGIE.md` „Datenbank: Feldnamen“, Prüfung `db/feldnamen.py` |
| Datenmodell (ER): Entitäten und Verweise | `ontologie/quelle.py` (`ENTITAETEN`, `BEZIEHUNGEN`), Bild `ontologie/ER-MODELL.md`, Schaubild Teil 4, Regel DQ27 |
| Werkzeugraum: Bereitstellung, Rüstkisten, Lagerorte, Etiketten | `docs/WERKZEUGRAUM-BEREITSTELLUNG.md`, `findus/server/etiketten.py` |
| Rüstfotos, Hinweise, Vorrichtungen, QR-Codes | `docs/RUESTFOTOS.md`, `findus/server/fotos.py` |
| Zeiss-Taster (Idee) | `findus/zeiss-taster.md` |

### 1.5 Ideen (nur festhalten, nicht ungefragt bauen)
- 3D-Viewer und Zeichnungen: **parallele Entwicklung** beim Anwender (Stand folgt, 15.12.2026). STEP-Modelle liegen im **DMS von Prodat** und müssen nicht erzeugt werden (`Quelle_STEPDMS`).
- **STEP-Import der bestückten Revolverstation (Anwender 18.12.2026):** Der Programmierer exportiert Halter und Werkzeug zusammengebaut aus Esprit als STEP. Stufen: Drag and drop im Rüstplan auf die Station → Eingangsordner → Schnittstelle zu Esprit. Ersetzt dort die schematische Zeichnung mit Typmaßen; Modell gehört zur Fassung des Rüstplans. Arbeitsliste für den Programmierer liegt als Claude-Dokument beim Anwender. Offen: Kann Esprit EDGE das exportieren? Erst nach einer echten Testdatei bauen.
- **Pick by Light an den Schubladenschränken (Anwender 18.12.2026, geplant Februar 2027 mit der Lager-Einbindung, Bereich 9):**
  - Auftrag gebucht → Pickliste für Schneiden und Aufnahmen, jede Position wird einzeln bestätigt, ggf. auch für Ersatzwerkzeuge (Beipack).
  - Zwei RGB-LED-Streifen je Schrank: seitlich senkrecht = Höhe der Schublade (Z), oben an der Kante waagerecht = Fachlage in der Breite (X). Nur die Tiefe im Fach (Y) sucht man selbst.
  - Vorschlag Claude: erst Pickliste ohne Licht, dann ein Testschrank (ESP32 mit WLED, Ansteuerung per HTTP). Licht erst bei „Picken starten“, Farbe je Pickvorgang, Y zeigt die App. Lagerorte gleich als Schrank → Schublade → Fach mit Spalte (X) und Reihe (Y) erfassen; je Schublade der LED-Bereich seitlich, je Fach der LED-Bereich oben.
  - Offen: Was liegt in den Schränken, was im Hänel? Netz für die Controller mit der IT klären.
- Prüfplan/Prüfmittel
- Ticketsystem
- Bildschirm spiegeln
- BDE/PZE-Gerät je Mitarbeiter
- Mehrmaschinenbedienung (DB-Rechnung)
- Arbeitsvorrat je Person
- Standzeitwarnung an den Bediener
- Zeiss-Messprogramme und Messtasterverwaltung

### 1.6 Bereiche (je Bereich ein eigener Thread)
| Abschn. | Bereich | Branch-Präfix | Ordner am PC |
|---|---|---|---|
| 2 | GitHub und Entwicklungsstandards | `repo/` | – |
| 3 | Server-Struktur und Betrieb | `server/` | Findus |
| 4 | UI und Workflow | `ui/` | Findus |
| 5 | Android-App und NFC-Hardware | `app/` | Findus |
| 6 | Zoller | `findus/zoller-…` | Findus |
| 7 | Maschinenanbindung OPC UA / LSV2 | `maschine/` | Findus |
| 8 | Werkzeugdatenbank / Esprit / hyperMILL | `wzdb/` | Findus |
| 9 | Lager / Hänel / Inventar | `lager/` | Findus |
| 10 | Prodat-Anbindung und Ablösung VF/WinTool | `prodat/` | Findus |
| 11 | Rüstblatt / NC-Analyse / Merkmale | `ruestblatt/` | Findus |
| 12 | Plantafel / Grafana / Alarmierung | `plantafel/` | – |
| 13 | Portal / Automatisierung | `portal/` | – |
| 14 | LUNA (Ursprung, Nachweise, Ausfuhr) | `luna/` | Luna |
| 15 | Ontologie / Dokumentation / Schaubild | `doku/` | – |
| 16 | Rollen und Rechte | `rollen/` | – |

**Abgrenzung bei Überschneidungen:**
- WinTool-*Datenmodell* (KPW, Stückliste, Messvorgabe) → 8; *Importlauf und Ablösung* → 10.
- Abläufe Einbau/Ausbau *fachlich* → 4; *Übertragung zur Maschine* → 7.
- Datenbankschema/Migrationen → 3; *was* in die Tabellen gehört → jeweiliger Fachbereich.
- Wer etwas darf und welche Sicht eine Rolle bekommt → 16; wie die Anmeldung technisch läuft (AD) → 3.
- Neue Ideen aus einem Bereich → nur in 1.5 eintragen.

**Startsatz** (gilt für alle Bereiche): „Wir arbeiten am Bereich **‹Name›** (Abschnitt ‹Nr.›). ‹Anliegen›“

---

## 2. GitHub und Entwicklungsstandards
- **Umfang:** Repo-Aufbau, Branch-Regeln, automatische Prüfung (`pruefen.yml`), Tests (`tests/`), Code-Stil, Abhängigkeiten, Umgang mit Binärdateien.
- **Stand:**
  - Ein Repo für alles (Entscheidung 11.12.2026, „Weg 1“).
  - Branch → Prüfung → bei Grün automatischer PR, Squash nach `main`, Branch gelöscht. `entwurf/…` wird nur geprüft (Entscheidung 12.12.2026).
  - Die Prüfung umfasst: Python übersetzbar, JSON gültig, Ontologie und Schaubild neu gebaut, keine Passwörter in Verbindungszeichenfolgen, pytest (u. a. Server-Kern: Anmeldung, Rollen, Schreiben, Konflikte, Lagerbelege), Migrationen auf leerer PostgreSQL, Hilfe vollständig, Android-Debug-APK.
  - **Entwicklungsstandards (19.12.2026):** `docs/ENTWICKLUNGSSTANDARDS.md` fasst zusammen, wie neue Funktionen gebaut und geprüft werden (Migration, Feldnamen, Hilfe, Ontologie, Tests, Entwurfsbranch).
- **Ausgebaut (16.12.2026):**
    - Alle Tests laufen zweimal, mit SQLite und mit PostgreSQL (`FINDUS_TEST_PG`, `tests/conftest.py`). Dazu der Selbsttest gegen PostgreSQL.
    - Migrationen mit Daten: `db/upgrade_pruefen.py` spielt den Stand von `main` ein, legt einen Arbeitstag als Bestand an, migriert darüber und fragt jede Sicht `v_*` ab.
    - Datenschutz: `findus/server/datenschutz.py` (IP/MAC, Personenfelder, Zugangsdaten). Dabei vier echte IP-Adressen aus der Doku entfernt.
    - Befunde als Tests: `tests/test_regression_befunde.py`. Oberfläche im Browser (Playwright, Einrichter, 412 px): `tests/test_e2e_einrichter.py`. Zufallseingaben (hypothesis): `tests/test_zufallseingaben.py`. Beispieldateien mit Sollstand: `tests/beispiele/`.
    - Nachtlauf im Haus (`nachtlauf.py`, siehe Bereich 3).
    - Regel: Jeder Befund wird ein Test (`Regel_BefundWirdTest`).
    - Erster Fund der PostgreSQL-Tests: Unter PostgreSQL schloss ein Ausbau keinen Einsatz, zählte keinen Abbau und legte keine Freigabezeile an (jsonb kam als dasselbe dict). Behoben in `DB.lade`.
  - **ER-Modell (17.12.2026, `Regel_Verweise`):** Logisches Datenmodell in der Ontologie – 27 Entitäten mit Schlüssel, 4 Prodat-Dinge, 57 Verweise mit Art (1:n …), Pflicht und Bedeutung. `ontologie/build.py` erzeugt daraus `ontologie/ER-MODELL.md` (Übersicht + ein Diagramm je Bereich), Teil 4 im Schaubild, Tabellen `ontologie.entitaet`/`ontologie.beziehung` und `findus/server/datenmodell.json` für den Server. Die automatische Prüfung verlangt: jedes Feld auf `_id`/`_nr`/`uid` hat einen Verweis oder ist ausdrücklich Fremdschlüssel (`EXTERNE_SCHLUESSEL`). Neue Regel **DQ27 Verweis ins Leere** prüft die als prüfbar markierten Verweise in den echten Daten (auch im Nachtlauf), Felder heute noch mit alten Namen über die Zuordnung in `DOKUMENTFELDER`.
  - **Feldnamen einheitlich (17.12.2026, `Regel_Feldbenennung`):**
    - Konvention FN01–FN11: deutsch, snake_case, Wörter aus dem Wortschatz, Endungen nach Typ (`_am`, `_unix`, `_dauer`, `ist_`/`hat_`, Einheit wie `_mm`, `_min`, `_prozent`), ein Begriff ein Name.
    - Verzeichnis in der Ontologie (`ontologie/quelle.py`: `FELDER`, `TABELLEN`, `SICHTEN`, `DOKUMENTFELDER`), lesbar in `ONTOLOGIE.md` Abschnitt „Datenbank: Feldnamen“ und als Tabellen `ontologie.feld*`.
    - Entscheidung Anwender: Tabellen und Sichten jetzt umgebaut (Migration `0009_umbau_feldnamen.sql`, `server.py` stellt alte Datenbanken beim Start um). Dokumentfelder nach dem Pilot; bis dahin nur neue Felder nach der Konvention.
    - Prüfung: `db/feldnamen.py --dsn …` nach den Migrationen (alle Tabellen/Sichten, Typen), `tests/test_feldnamen.py` (Verzeichnis schlüssig, SQLite und PostgreSQL, Umstellung alter Datenbanken), Dokumentfelder aller Tests am Ende des Laufs (`tests/conftest.py`).
    - Umbau-Migrationen (`_umbau_` im Namen) dürfen umbenennen; bei Fehler spielt das Aktualisieren die Sicherung von vorher zurück (`db/sicherung_einspielen.py`, `Regel_UmbauMigration`).
- **Offen:**
  - Fehlende Dateien einchecken: Lato-Schriften (optional), `export/assets/kreyenberg_logo.png`, `portal/PARAMETER_MAIN_V2.SPF`.
  - Abschnitt „Noch nicht im Repo“ in `README.md` ist veraltet (Server-Paket ist seit 12.12. drin) → bereinigen.
  - ~~Projekt-Kopie unter `claude/…` ablösen, sobald das Projekt direkt aus GitHub liest.~~ **Erledigt 16.12.2026:** Das Projekt „FINDUS“ im Firmenkonto liest das Repo über die Synchronisierung; keine Kopie mehr.
  - Entwicklungsstandards schriftlich festhalten (Benennung, Kommentarsprache, Tests je neuer Funktion). Teil „Tests“ steht: `Regel_BefundWirdTest`, README „Arbeitsweise“.
  - Beispieldateien: je Format ein bis zwei anonymisierte echte Dateien nach `tests/beispiele/` legen (Heidenhain .H, Siemens .MPF, Zoller Hyperion/Venturion, die drei Werkzeugtabellen aus „VF Drop“). Anleitung in `tests/beispiele/README.md`.
  - Browser-Test auf weitere Rollen ausdehnen (Werkzeugraum, Bediener, Zoller) – je Regressionstest einer Rolle.
  - ER-Modell: Feld `ort` bei Exemplaren ist mehrdeutig (Lagerort-ID oder Maschinennummer) – vor Feldnamen Teil 2 trennen, dann DQ27 auch dafür.
  - Feldnamen Teil 2 (nach dem Pilot): Dokumentfelder umbenennen nach `DOKUMENTFELDER` (Umbau-Migration für die Daten, `server.py`, `index.html`, App, API-Felder von `/api/datenqualitaet`). Zeitpunkte in Tabellen als timestamptz statt ISO-Text?
  - `prodat_lager_struktur_4.sql` gibt die Texte aus `l_azutx` aus (Personennamen). Als Ausnahme in `datenschutz.py` eingetragen, weil es eine Analyse im Haus ist; das Ergebnis darf nicht an Claude. Datei löschen, wenn nicht mehr gebraucht?

## 3. Server-Struktur und Betrieb
- **Umfang:** Python-Server, Datenbank (SQLite Test / PostgreSQL produktiv), Migrationen, Dienst, HTTPS, Anmeldung, Sicherung, Server-VM im Werk.
- **Stand:**
  - `server.py`: nur Standardbibliothek + psycopg. **Gegen PostgreSQL geprüft (14.12.2026):** `selbsttest.py` 11 von 11 auf dem Windows-Testserver (PostgreSQL, Python 3.14).
  - Server-Paket im Repo (12.12.2026): `static/index.html`, `requirements.txt`, `.bat`-Dateien (lesen `.env`), `findus.service` (Zugangsdaten in `/etc/findus/findus.env`), `Caddyfile`, `sicherung.sh`. Anleitung `docs/SERVER-AUFBAU.md`.
  - Testbetrieb auf dem Surface im Heim-WLAN/Hotspot (`starten.bat`).
  - **Datenqualität (13.12.2026, Teil 1):** `datenqualitaet.py` + Migration `0004`.
    - Importe mit `--quelle` laufen als Abgleich: Herkunft `_herkunft`, Feldhoheit (FINDUS führt KPW.standard, Auftrag.phase/wkz/wl).
    - Fehlende Datensätze werden als entfallen markiert, nicht gelöscht. Schutz bei > 20 % entfallen, `--probe`.
    - Protokoll in `importlauf` / `importaenderung`.
    - Regelkatalog DQ01–DQ19 → Tabelle `befund`. Läuft nach jedem Import, stündlich und mit `--pruefen`. API `/api/datenqualitaet`, Grafana-Sichten `v_befund_offen`, `v_befund_je_regel`, `v_importlauf`, `v_import_stand`.
    - Migration an PostgreSQL geprüft, Server-Code nur mit SQLite.
  - **Selbst aktualisieren (13.12.2026):** `aktualisieren.sh` + `findus-update.timer` holen alle 15 min den Stand von `main` (Spiegel `/opt/findus-repo` mit Deploy-Key, nur lesen), sichern vor Migrationen, kopieren, migrieren, starten neu und spielen bei Fehler den alten Stand wieder ein. Anleitung `docs/SERVER-AUFBAU.md` Schritt 11, Tests `tests/test_aktualisieren.py`. Folge: Migrationen dürfen nur ergänzen.
  - **Windows-Testserver (14.12.2026):** neuer PC (Admin-Rechte, Internet) als Dauer-Testserver bis zur Server-VM. Anleitung `docs/WINDOWS-TESTSERVER.md`.
    - Repo-Klon `C:\FINDUS` mit Deploy-Key; Starter in `findus/server/windows/`, Logik `windows_betrieb.py`, nur Python und `.bat`, keine PowerShell.
    - Eigene PostgreSQL mit `findus` + `findus_test`. Dienst, Sicherung (02:30) und Aktualisieren (15 min) laufen über die Aufgabenplanung als SYSTEM, mit Wächter, Rückfall und Sperre.
    - Rechte auf `C:\FINDUS` und `.env` eingeschränkt.
    - `selbsttest.py` (11 Prüfungen) prüft den Server gegen PostgreSQL. `server.py` verbindet sich nach einem Abbruch neu.
    - Prodat-Lesezugang: `prodat_lesezugang.sql` für die IT, Prüfung mit `windows\prodat_test.bat`.
    - **Importe über Eingangsordner (14.12.2026):** `importe.py`, Aufgabe „FINDUS\Import“ alle 15 min. Exporte aus WinTool (Excel/Power Query) und Prodat (Grafana-CSV) nach `C:\FINDUS-Daten\eingang\wintool` / `…\auftraege`; danach `archiv\` bzw. `fehler\`. Neue Aufgaben legt das Aktualisieren selbst an (`aufgaben_sicherstellen`). Verbrauch weiter per `verbrauch_laden.bat`.
- **Wartet:** Server-VM im Werk, HTTPS, Anmeldung über AD; IT: Prodat-Benutzer `findus_lesen` + pg_hba/Firewall für den Test-PC.
- **Offen:**
  - Windows-Testserver: Python, Git, PostgreSQL, Klon und Selbsttest erledigt (14.12.2026). Zwei Fehler behoben und auf dem PC von Hand repariert: Rechte auf `C:\FINDUS` entzogen; psycopg nur im Benutzerprofil (jetzt `windows_betrieb.py pakete` + Prüfung vor dem Einrichten). **Dienst läuft (bestätigt 14.12.2026).** Als Nächstes: Daten importieren (zuerst `--probe`), Handys anbinden
  - **TEMPORÄR (Testphase, 14.12.2026):** Test-PC aktualisiert sich **jede Minute** von GitHub (`dienst-einrichten --takt 1`) und importiert **jede Minute** (`FINDUS_IMPORT_TAKT=1`, `FINDUS_IMPORT_RUHE=20` in der `.env`). **Vor dem Pilot zurückstellen:** `--takt 15` bzw. live täglich 03:00, `.env`-Zeilen entfernen (Standard 15 min / 60 s).
  - Rüstfotos (14.12.2026): Foto-Ordner `C:\FINDUS-Daten\fotos` (`FINDUS_FOTO_DIR`) wird mit der Sicherung nach `FINDUS_SICHERUNG\fotos` kopiert; Plattenplatz beobachten (ca. 0,3 MB je Foto)
  - Import von Exemplaren an einer Maschine öffnet Einsätze und legt Übertragungszeilen „vorbereitet“ an – vor der Altbestands-Übernahme abschalten oder als „Altbestand“ kennzeichnen (Regressionstest Einrichter, Befund 6)
  - Sicherungsziel (UNC-Pfad auf anderem Rechner) für den Test-PC; HTTPS (Caddy) auf Windows, sobald Handys den PC erreichen
  - Selbst aktualisieren auf der Server-VM einrichten (Deploy-Key auf GitHub, Schritt 11). Zeitfenster entschieden (14.12.2026): Test alle 15 min, **bei Go-live Timer auf täglich 03:00** (`Persistent=false`) umstellen
  - App-Update automatisch: neue APK aus GitHub Actions ebenfalls vom Server holen lassen (braucht ein Token mit Leserecht auf Actions)
  - Rollen/Rechte (DB-Benutzer, später Gruppe SYS.Lager-Haenel für Prodat-Schreibzugriff)
  - Datenqualität Teil 2: Prodat-Aufträge direkt per SQL aus dem Server (stündlicher Importlauf statt CSV)
  - Datenqualität Teil 3: Grafana-Dashboard „Datenqualität“ auf den Sichten; Befunde in der App je Rolle (→ Bereich 4)
  - Erster echter Lauf: `wintool_laden.bat` u. a. einmal mit `--probe`, danach `server.py --pruefen` und die Befundzahlen ansehen; Regeln mit zu viel Rauschen nachschärfen
  - **Nachtlauf (16.12.2026, aus Bereich 2):** Aufgabe „FINDUS\Nachtlauf“ legt das Aktualisieren selbst an (03:40). Auf dem Test-PC noch die Sperrliste anlegen und `FINDUS_SPERRLISTE`, `FINDUS_NACHT_URL` in der `.env` setzen (`docs/WINDOWS-TESTSERVER.md`). Migration 0008 (ein Platz je Maschine und Magazin) stellt den Index zurück, falls der Test-PC schon doppelt belegte Plätze hat – dann DQ26 ansehen. Befund 6 (Import öffnet Übertragungen) ist damit erledigt: Import an Maschinen = Altbestand (`Regel_Altbestand`).
  - **Aus Bereich 2 (17.12.2026):** Migration `0009_umbau_feldnamen.sql` benennt Spalten um und legt alle Sichten neu an (neue Spaltennamen, z. B. `kpw_nr`, `maschine_nr`, `beginn_am`). Grafana-Abfragen auf die Sichten anpassen. Erste Umbau-Migration: scheitert das Einspielen, spielt das Aktualisieren die Sicherung von vorher zurück – auf dem Test-PC muss dafür `pg_restore` neben `psql` liegen.

## 4. UI und Workflow
- **Umfang:** Web-Oberfläche (Artifact „FINDUS Prototyp“ = `static/index.html`), Abläufe aus Sicht des Bedieners: Montieren, Einmessen, Buchen, Ausbau, Einlagern, Zerlegen.
- **Stand (fertig bzw. Prototyp):**
  - Aufträge aus Prodat (Werk 2, Filter Bereich/KST), auf Auftrag buchen (offene AG, 6 Wochen)
  - KPW-Ansicht mit Stückliste, Messvorgabe, Kennzeichen Standardwerkzeug
  - Verbrauchswerkzeuge mit Nachbuchen
  - Ausbau-Ablauf (andere Maschine / einlagern / zerlegen)
  - **Kopfleiste schmaler + Home-Knopf (13.12.2026):** Seitenkopf ~44 px statt ~80 px (Titel 17 px, Untertitel einzeilig), Haus-Symbol neben „?“ springt zur Startseite (ab der zweiten Ansicht). Native Leiste der Android-App ebenfalls flacher (Knöpfe 28 dp).
  - **Werkzeugraum-Bereitstellung (13.12.2026):** Konzept `docs/WERKZEUGRAUM-BEREITSTELLUNG.md`. Als Prototyp umgesetzt: Lagerorte als Baum (Bereich → Regal → Fach), Rüstkisten mit Nummerngenerator (`RK-00001`), Umlagern per Scan (Chip → Kiste/Ort, Kiste → Ort/Maschine, Inhalt wandert mit), Kiste an Auftrag/AG binden/freigeben, Kennungen (QR, später RFID), Etiketten-PDF mit QR (`etiketten.py`, Avery L4776 Kisten / L4773 Fächer). Ansicht „Rüstkisten und Lagerorte“, nur mit dem eigenen Server.
  - **Startseite je Rolle, smarte Suche, Bestand aufnehmen (14.12.2026):**
    - Startseite: Kacheln der eigenen Rollen unter „Für dich“, Rest unter „Weitere Funktionen“ (`RK` in `index.html`). Admins und die Claude-Vorschau: „Startseite ansehen als“. Suchfeld auf der Startseite. `Regel_StartseiteJeRolle`.
    - **Werkzeug finden** (früher „Komplettwerkzeuge“) und **Werkzeug erkennen** beim Zusammenbauen: Typ-Knöpfe, Ø (± 0,3), Länge, R, Z, Aufnahme, Schneiden-/Herstellernummer, Tippfehler; nur KPW zur Aufnahme des Chips; KPW aus offenen Aufträgen zuerst; Skizze zum Bestätigen. Dieselbe Logik in „Abrüsten / Suche“. `Regel_WerkzeugErkennen`.
    - **Bestand aufnehmen** (Ersterfassung): Lagerort je Runde, Scan → erkennen → aufbauen → zurück, Liste „gebraucht, noch ohne Exemplar“.
    - Neue Ansichten **NC-Programme** (ablegen, Prüfbericht, Werkzeugliste, Index je Maschine, „läuft an Maschine“) und **Datenqualität** (Befunde je Regel, eigene Rolle oben, Importläufe, „Jetzt prüfen“). Beide nur mit dem eigenen Server.
  - **Rüsten: Fotos und Hinweise (14.12.2026):** Konzept `docs/RUESTFOTOS.md`. Im Auftrag „Rüsten: Fotos und Hinweise“: Fotos mit der Handykamera, feste Tag-Liste (erster Entwurf), Hinweise mit oder ohne Foto. Bezug **Artikel + AG** (Aufspannung ergibt sich aus dem AG) und Maschine; gleiche Maschine zuerst, ein Hauptfoto je Artikel + AG, nie löschen, nur „veraltet“. Pflegen darf vorerst jeder Einrichter (`fotos.PFLEGE_ROLLEN`). Kein Personenbezug, Metadaten werden entfernt. **Vorrichtungen** mit eigener Artikelnummer: anlegen, QR `FINDUS:VR:…`, Etiketten, umlagern, Verwendung ergibt sich aus den Fotos. Server `fotos.py`, Tests `tests/test_fotos.py`.
  - **Einbau per Scan an der Maschine (15.12.2026):** „Für Maschine bereitstellen“ am Auftrag setzt nur `ziel` (Maschine, T, ABK/AG), Ort und Einsatz bleiben. Neue Ansicht „Einbau an der Maschine“ (Kachel für Einrichter, Bediener, Werkzeugraum): Maschinen-QR + Chip → `/api/einbau` prüft vorgesehene Maschine, Auftrag, Messung, T-Nummer; Hinweise mit „Trotzdem einbauen“ als Ausnahme im Journal. Erst dann Ort = Maschine, Einsatz, Auftragsphase, und eine Zeile in `uebertragungen` (Status vorbereitet). Im Werkzeugpass reicht nach dem Chip der Maschinen-QR. `Regel_EinbauScan`, Tests `tests/test_einbau.py`.
  - **Platz und Schwesterwerkzeug (15.12.2026, 2):** T = Platz, vergibt der Einrichter beim Einbau (auch an Bestücker-/Robotermaschinen), FINDUS schlägt den nächsten freien vor (`/api/platz`), belegter Platz sperrt; Name = KPW. Gleiche KPW schon an der Maschine → Rückfrage „Schwesterwerkzeug?“ (Ersatz bei Standzeitende/Bruchkontrolle), dann `duplo`/`ersatz_fuer` am Exemplar und in der Zeile. EMCO Twin/Duoturn: Revolverwahl (`magazin` 1/2), Platz und Schwester je Revolver; Zwei-Revolver-Maschinen in `index.html` `MAGAZINE`: 7072 (Twin), 7158 und 7159 (Duoturn). Zusammenbauen wählt keine Aufnahme mehr vor (Scan oder bewusste Wahl). `Regel_Schwesterwerkzeug`, `Regel_MagazinTwin`.
  - **Werkzeugraum-Flow (15.12.2026, 3):** Bereitstellen mit Rüstkiste (Kisten-QR oder Auswahl; freie Kiste wird an den Auftrag gebunden, Werkzeuge per `/api/bewegen` hinein). Fehlendes Werkzeug im Auftrag antippen → Zusammenbauen für diesen Auftrag: `ziel` gesetzt, Lagerort = Kiste des Auftrags, sonst Vorbereitungsregal 1. Auftragszeilen mit Exemplar öffnen den Werkzeugpass, „nicht gemessen“/„bauen“ markiert. `Regel_WerkzeugraumFlow`.
  - **Regressionstest Punkte 6–9 (15.12.2026, 5):** Zoller-Liste nach Dringlichkeit (bereitgestellt + ungemessen zuerst, dann Auftragstermin); NC-Stand führend aus der FINDUS-Ablage (Entscheidung Anwender: nur so gibt es sicher eine Werkzeugliste), Prodat-Haken nur Zusatz, NC-Zeile im Auftrag öffnet Prüfbericht; Auftragsstand gezählt (eingebaut/bereitgestellt/im Lager/zu bauen, nicht gemessen) mit Balken; Messauftrag zurückziehen (`/api/zoller/zurueckziehen`) und Hinweis bei > 1 Tag. Punkt 9 „Hinweis bleibt stehen“ ließ sich nicht nachstellen (Server löscht den Auftrag bei der Messung). `Regel_NCFuehrendFINDUS`, `Regel_AuftragsstandZaehlen`, `Regel_ZollerNachBedarf`.
  - **Kleinkram (19.12.2026, Branch `entwurf/nacht-2026-12-19`):** „Standzeiten anpassen“ gilt für den gewählten Auftrag (Auswahl bei mehr als einem; vorher immer der erste, Befund Bereich 16). Maschinen-QR-Etiketten (`FINDUS:MA:<Nr>`, Avery L4776, Knopf in „Rüstkisten und Lagerorte“, Maschinen aus Aufträgen und Exemplaren). Bereitstellen: schon bereitgestellte Werkzeuge wandern nachträglich in eine später gewählte Kiste (Browser-Test `tests/test_e2e_kiste_nachtraeglich.py`). Ansicht „Inventar Aufnahmen“ (→ Bereich 9).
  - **Offen:** Gespeicherte Auftragsphase (`phase`) und gezählter Stand laufen nebeneinander; Listenaufteilung „Zu rüsten / Auf Maschine“ nutzt noch die Phase.
  - **Rüstplan mit Revolver (18.12.2026):** Kachel „Rüstpläne“ (Einrichter, Programmierer) und im Auftrag „Rüstplan: Revolver, Spannung, Standzeiten“. Revolver im Maßstab mit Haltern, Platten und Ausspannlängen; Nummer antippen → Station von der Seite, Magazinplatz antippen → Skizze. Maße aus Rüstblatt-Text und KPW-Maßen, Fehlendes steht als „Angenommen“ da, Halterkörper = Typmaße (`Regel_RevolverDarstellung`). **Offen:** Erkennung an den echten Plänen prüfen, echte Haltermaße (WTO/Sauter). Dazu Spannung je Kanal/Spindel, Magazin, Portal, Prüfmittel, Änderungen, Fassungen; Hinweise bei anderem Zeichnungsindex, anderer/unbekannter Maschine, neuerem NC-Index. „Drucken“, „Ab jetzt führt FINDUS“ (Einrichter, Programmierer, Meister). Konzept `docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md`, Tests `tests/test_ruestplan.py`.
  - **Ersatzanforderung (15.12.2026, 7):** `ersatz.py`, Sammlung `anforderungen` (nur Server), `EA-00001`. Einrichter/Bediener: Kachel „Ersatz anfordern“ bzw. Knopf im Werkzeugpass; Pflicht Grund (Liste aus dem Werkzeugraum-Konzept) und „Maschine steht“, optional Standmenge/Notiz; je Maschine + KPW nur eine aktive. Werkzeugraum/Meister: Kachel „Ersatzanforderungen“ nach Priorität (steht → Bedarfszeit → Eingang), Detail mit Vorschlag (freies Exemplar, gemessene zuerst), Übernehmen, Bereitstellen (Scan, setzt `ziel`), Neu bauen (→ Zusammenbauen für den Auftrag), Storno mit Grund. Einbau per Scan erledigt sie; Platzvorschlag = Platz des defekten Werkzeugs. Push: Banner mit Vibration/Ton beim Werkzeugraum, Hinweis auf der Startseite, Webhook `FINDUS_PUSH_URL`. Grafana `v_ersatzanforderung`, `v_ersatzanforderung_je_kpw` (Migration 0007). `Regel_Ersatzanforderung`, `Regel_PushErsatz`, Tests `tests/test_ersatz.py`.
  - **Regressionstest Einrichter (15.12.2026, 6):** 13 Befunde in `docs/analysen/REGRESSION-EINRICHTER.md`. Befund 1 (Server-Meldungen gingen verloren) am 15.12.2026 behoben. Weiter offen: Ausbau „direkt auf andere Maschine“ umgeht die Einbau-Prüfung (belegter Platz, kein Revolver); Ausbau wählt „Zerlegen“ vor; Import legt Übertragungszeilen für Altbestand an (→ 3/7). Rechte des Einrichters (Messwert, Zerlegen, Kisten/Orte anlegen) → 16.
  - **PC-/Browser-Ansicht (17.12.2026, Prototyp):** Dieselbe `index.html`, kein zweites Layout. Ab 1024 px Breite: Seitenleiste links mit den Funktionen der eigenen Rollen (Quelle `navT()`/`ICO`, wie die Startseitenkacheln; aktiver Eintrag markiert, Klick setzt den Stapel auf Start → Ansicht), breiter Inhalt, Hilfe als Fenster in der Mitte, Fotos 6 Spalten. Zwei Spalten (`.pc2`) in NC-Programme (ablegen | suchen), Zoller (Warten | zuletzt gemessen), Datenqualität (Regeln | Importläufe) und KPW (Pass + Stückliste | Exemplare + Bedarf). Unter 1024 px unverändert Handy. Lesezeichen für feste Arbeitsplätze: `/#ansicht-zoller` (Zoller-PC), `/#ansicht-nc` usw. Zoller-PC ohne NFC: Werkzeug aus der Liste „Warten auf Messung“ wählen → Werkzeugpass → „Am Zoller einmessen“; ein USB-Leser mit Tastatur-Emulation wird schon erkannt (16 Hex-Zeichen + Enter). `Regel_PCAnsicht`, Browser-Test `tests/test_e2e_desktop.py` (1280 px, Rolle Programmierer).
  - **Arbeitskontext Auftrag (18.12.2026, Befund Anwender am Test-PC):** Wer aus dem Auftrag heraus ein fehlendes Werkzeug zusammenbaut, bleibt im Kontext dieses Auftrags (`AUFK` in `index.html`, bis Startseite/Menü). Neuer Chip (Scan oder „Neuen Chip initialisieren“): KPW und passende Aufnahme vorgewählt; nach dem Bau zeigen Werkzeugpass und Chip-Scan-Seite „Weiter: KPW … bauen“ (nächstes fehlendes Werkzeug des Auftrags), am Ende „Zurück zum Auftrag“. Das Werkzeug wird für den Auftrag bereitgestellt, solange das KPW in dessen Liste steht. Zoller-Liste: Knopf „Einmessen“ je Zeile. `Regel_AuftragsKontext`, Browser-Test `tests/test_e2e_auftragskontext.py`.
- **Regeln:** Einbau = Chip scannen + QR-Code der Maschine; Ausbau = nur Chip. Chip ↔ Aufnahme fest (`Regel_ChipAufnahme`). QR-Codes tragen den Typ: `FINDUS:RK:…`, `FINDUS:ORT:…`, `FINDUS:MA:…`, `FINDUS:VR:…` (`Regel_QRTypen`). Neu einmessen nur nach Bruch/Schneidenwechsel (`Regel_NeuEinmessen`).
- **Offen:**
  - **PC-Tabellen (19.12.2026):** Ab 1024 px Breite zeigen Aufträge, Ersatzanforderungen, NC-Programme und „Werkzeug finden“ echte Tabellen (`pcTab` in `index.html`: Sortierung per Klick auf den Spaltenkopf, Zeile öffnet die Ansicht per Maus oder Enter, `aria-sort`); am Handy bleiben die Karten. Test `tests/test_e2e_pctabellen.py`. **Offen (17.12.2026):** Spaltenauswahl/-breiten merken, Detail neben Liste (Master-Detail), weitere Listen (Exemplare, Aufnahmen, Journal), Tastaturbedienung über Enter hinaus. Am echten Zoller-PC (Bildschirmgröße, Browser, Station einstellen, Lesezeichen) und am Programmierer-PC ausprobieren; USB-NFC-Leser für den Zoller-PC nur beschaffen, falls die Auswahl aus der Liste im Betrieb zu langsam ist. Weitere Ansichten (Auftrag, Werkzeugpass, Werkzeugraum) bei Bedarf auf `.pc2` umstellen.
  - Programmierer: Ansicht NC-Programme und Werkzeug finden stehen (14.12.2026); offen Magazinbelegung je Maschine und Abgleich mit dem Vorschlag in `docs/NC-PROGRAMM-ABLAGE.md` Abschnitt 8.
  - Ersatzanforderung: Foto zur Anforderung; Standmenge aus BDE; Gründe-Liste und Priorität im Betrieb prüfen; Webhook-Ziel (Teams-Kanal Werkzeugraum?) festlegen
  - **Arbeitsliste T−1 und Lagercheck T−7 (19.12.2026, Prototyp):** Ansicht „Arbeitsliste und Lagercheck“ (Werkzeugraum, Meister): berechnet aus Aufträgen, Exemplaren und Messungen, je Werkzeug Quelle (an der Maschine, bereitgestellt, reservieren, einmessen, umsetzen, zu bauen), Bedarf mit Lücke, Beipack bei Soll-Standzeit kürzer als Auftragsdauer. Arbeitstage Mo–Fr (Feiertage/Betriebsferien unbekannt), Bestand ohne offene Bestellungen. `Regel_ArbeitslisteLagercheck`, Test `tests/test_e2e_wrplan.py`.
  - **Ort getrennt, erster Schritt (19.12.2026):** Der Server führt bei Exemplaren und Rüstkisten neben `ort` die Felder `maschine_nr` (nur an einer Maschine) und `lagerort_id` (Lagerort oder Rüstkiste, leer bei zerlegt) nach (`server.ort_trennen`); Migration 0011 befüllt den Bestand, `ort` bleibt unverändert. `Regel_OrtGetrennt`, Test `tests/test_ort_getrennt.py`. **Offen:** Leser (Oberfläche `isM(e.ort)`, Sichten, Prüfungen, Konzept-Dokumente) auf die neuen Felder umstellen, DQ27 für lagerort_id (Ziel orte oder kisten), danach `ort` entfernen (Umbau-Migration).
  - Werkzeugraum, nächste Bausteine: Reservierung speichern (Exemplare und Bestand; bisher nur berechnet), Komponenten- und Schneidenbedarf im Lagercheck, Lagereinheit Schneide mit harter Rückgabeprüfung, Bestandsübersicht, KPW-Kennzeichen „Schneide maßhaltig wechselbar“
  - Kollision: Messpflicht wie bei Bruch? (Anwender entscheidet später)
  - Probedruck der Etiketten auf Normalpapier gegen die echten Bögen prüfen
  - Liste der Standardwerkzeuge
  - Rüstfotos: am Handy im Werk testen (Kamera, Größe, WLAN); Tag-Liste nach den ersten Wochen prüfen; Pflegerechte evtl. einschränken (→ 16); Vorrichtungen aus Prodat importieren (→ 10); Zeichnungsindex als Bezug, sobald im Auftragsexport
  - Rollen-Kacheln (`RK`) mit den Rollen abstimmen; Suche an echten WinTool-Daten prüfen (Synonyme `SYN` für Klassen/Kürzel aus WinTool ergänzen, Toleranz Ø ± 0,3 ok?)
  - Bestand aufnehmen: Erfassung ohne Chip (Standardwerkzeuge ohne Aufnahme-Chip)? Fotos der KPW zum Erkennen (Rüstfotos-Ablage könnte das tragen)
  - **Aus Bereich 2 (16.12.2026):** Regressionstest Einrichter Befunde 2 und 3 erledigt und als Browser-Test festgeschrieben (`tests/test_e2e_einrichter.py`): „Direkt auf andere Maschine“ läuft durch `/api/einbau`, Vorschlag ohne Folgebedarf ist „Komplett einlagern“. Neue Abläufe bitte gleich dort als Test ergänzen.

## 5. Android-App und NFC-Hardware
- **Umfang:** App (`findus/android/`), NFC-Chips (Neosid NeoTAG, ISO 15693), Geräteauswahl, QR-Codes der Maschinen, App-Build.
- **Stand:** NFC-Scan und Kaltstart über den Chip funktionieren. **Kamera und QR-Scan (14.12.2026):** Rüstfotos über die Kamera (Foto nur im Cache der App), QR-Codes (Kiste, Fach, Maschine, Vorrichtung) mit ZXing ohne Internet und Google-Dienste; neue Berechtigung Kamera. Erste Bibliotheken: ZXing, `androidx.core`. Quellcode im Repo (12.12.2026). GitHub baut bei jeder Änderung die Release-APK (Actions → Artifacts → `findus-app`, Version 0.3.<Laufnummer+100>); Android Studio nur noch zum Entwickeln nötig.
  - **App-Update (13.12.2026):** Die App fragt beim Start den Server (`/app/version.json`) und bietet eine neuere Version an; Android fragt vor der Installation. Server-Seite: `findus-app.zip` aus GitHub unverändert in `findus/server/app/` legen (`--app-ordner` / `FINDUS_APP_DIR`). Angeboten wird nur eine fest signierte App mit passender Prüfsumme. Anleitung `findus/android/README.md`.
  - **Hintergrund-Meldung Ersatz (19.12.2026, nur gebaut, nicht am Gerät getestet):** `MeldeDienst.kt` (Vordergrunddienst, ohne Google-Dienste) fragt alle 20 s `GET /api/ersatz/offen` (nur Werkzeugraum/Admin) ab und meldet jede neue Anforderung einmal als Benachrichtigung („MASCHINE STEHT“ hervorgehoben); ist die App vorne, zeigt die Seite das Banner. Einschalten: ⚙ → Haken „Meldung bei neuer Ersatzanforderung …“ (Android 13+ fragt nach der Benachrichtigungs-Erlaubnis). Nach einem Neustart des Handys die App einmal öffnen. **Offen:** am Handy prüfen (Akku, Hersteller-Energiesparmodus, Meldung antippen), ob 20 s passen, Start nach Neustart ohne App-Öffnen.
- **Rahmen:** USB zum Handy ist gesperrt → APK über GitHub laden.
  - **Fester Signierschlüssel eingerichtet (13.12.2026):** Secrets gesetzt, App 0.3.124 signiert installiert, Update über den Server erfolgreich getestet. Schlüssel im Passwort-Manager des Anwenders.
  - Play Protect warnt beim Installieren („unbekannte App“, App darf Apps installieren) → „Weitere Details“ → „Trotzdem installieren“. Play Protect nicht abschalten.
- **Offen – Frist:** Google-Entwicklerprüfung: ab Januar 2027 weltweit, volle Durchsetzung voraussichtlich 01.03.2027 (fällt in den Pilot). Nicht registrierte Apps lassen sich auf zertifizierten Geräten nicht mehr normal installieren. Plan des Anwenders (13.12.2026): **zuerst** kostenloses Konto mit begrenzter Verteilung (Android Developer Console, bis 50 Geräte), App `de.findus.scan` mit dem festen Schlüssel registrieren; **langfristig** Firmenkonto (25 $, D-U-N-S-Nummer) oder Verteilung über die Geräteverwaltung der IT (verwaltete Geräte brauchen keine Registrierung). Registrierungsschritte vor Ende Dezember nach Googles Anleitung klären.
- **Offen:** Chip-Adresse für den Betrieb in Claude zeigt noch auf das alte Prototyp-Artifact im persönlichen Konto (`NFCURL` in `findus/server/static/index.html`, Vorgabe in `findus/android/app/build.gradle.kts`); beim eigenen Server unkritisch, für den neuen Prototyp entscheiden (Umzug 16.12.2026, Bereich 15). Push der Ersatzanforderung aufs Handy auch bei geschlossener App (Hintergrund-Abfrage oder Push-Dienst; Oberfläche ruft schon `window.FindusApp.melden(titel, text)` auf, die App muss es noch umsetzen). Geräteauswahl für den Pilot; Geräteverwaltung (MDM) für Updates ohne Tippen mit der IT klären; Etiketten/QR je Maschine (Inhalt `FINDUS:MA:<Nr>`, Etiketten-PDF dafür noch ergänzen); neue App (Kamera/QR) auf die Testhandys bringen und Foto + QR am Gerät testen.

## 6. Zoller
- **Stand (13.12.2026):**
  - **Echtes Format eingebaut** (VF-Schnittstelle, geprüft an Dateien des Hyperion 500, KST 7229, und des Venturion 450, KST 7202).
  - **Ein Empfänger:** nur `server.py`, Ordner (`--zoller-ein`, alle 5 s) und REST-Pfad `…/toolMeasurementResult` wie bei VF. Der eigenständige Empfänger ist entfernt, Migration `0003` löscht seine (leeren) Tabellen. Pilot über den Ordnerweg.
  - **Mehrere Zoller:** `--zoller-ein` / `--zoller-aus KST=Ordner` je Gerät, oder `FINDUS_ZOLLER_EIN` / `FINDUS_ZOLLER_AUS` in der `.env`. Tests in `tests/test_zoller.py`.
  - Ist-Daten `EinstellSystemIstDaten`: Laenge1 = Z, **Quer = X als Radius**, Radius, Winkel1/2; mehrere KPW je Datei.
  - Soll-Daten `Data/SettingSheet`.
  - WinTool X1 ist der Ø, FINDUS rechnet um. CES = WinTool-Fokus.
  - FINDUS-Messauftrag: eigener Nummernkreis 9xxxxxxx; Chip-UID in LongComment/TFK1.
  - **Einmessen per Scan (umgesetzt 13.12.2026):** Der Messauftrag entsteht nicht mehr beim Zusammenbau. Chip scannen → Werkzeugpass schlägt bei „nicht gemessen“ „Am Zoller einmessen“ vor (ein Tipp, kein QR-Code). Station je Gerät (Auswahl „Dieses Gerät steht am“, im Browser gemerkt; bei nur einem Zoller entfällt sie). Je Exemplar höchstens ein offener Auftrag: erneuter Scan am selben Zoller nutzt ihn, am anderen Zoller wird er ersetzt. Die Messung schließt den Auftrag ab. Bereits gemessene Werkzeuge: „Am Zoller nachmessen“. Server: `/api/zoller`, `/api/zoller/einmessen`; Tests in `tests/test_zoller.py`.
  - **Test am Hyperion 500 (17.12.2026), Rundweg ohne VF:** FINDUS-Einrichteblatt `90000001_10165.xml` von Hand nach `SollDaten` gelegt, am Zoller im DNC-Betrieb über die ERB-Nr. geladen, gemessen, über Testmaschine M-2010 ausgegeben; die Ist-Daten hat `server.zoller_auswerten` richtig zugeordnet. Ergebnisse:
    - Am Gerät gibt es **kein `SollDatenTest`**, nur `SollDaten` (Pilot holt ab), `IstDatenProduktiv`, `IstDatenTest` (seit 2021 ungenutzt), `Etikettdateien`. `--zoller-aus` zeigt daher auf `SollDaten`.
    - **Rückweg hängt an der Pilot-Maschine** (Postprozessor + Kommunikation): „ValueFacturing“ → `IstDatenProduktiv`; M-2010 jetzt mit Postprozessor „ValueFacturing XML“ und „Lokale Festplatte“ zum Testen ohne VF (`Zoller_Pilot_Maschine`).
    - **TFK1 (Chip-UID) und TFK3 kommen zurück.** `LongComment` kommt als `Auftrag GUID` zurück → FINDUS schreibt dort jetzt die Messauftragsnummer. `HostName` ist bei Testmaschinen leer → Zoller aus dem Messauftrag.
    - **Schneidenform (`CES` = WinTool-Fokus) ist Pflicht**, sonst startet das Messprogramm nicht → kein Messauftrag ohne Fokus (`Regel_ZollerSchneidenform`, Notlösung `FINDUS_ZOLLER_SCHNEIDENFORM`). Z-Soll kam mangels Messvorgabe nicht mit.
    - **Pilot legt einen unbekannten Werkzeugdatensatz selbst an** (10165, „ohne Gruppenzugehörigkeit“) → die Frage nach der Pflege der Zoller-Datensätze nach VF ist damit weitgehend beantwortet.
    - **Adapter** musste von Hand gewählt werden. Liste Hyperion: 1 HSK63, 2 BBT30, 10 HSK63, 11 BMT55, 12 BBT30, 13 BMT55 85 mm, 14 BMT55 100 mm, 20 VDI-D25, 60 VDI-30. FINDUS wählt ihn jetzt aus der Aufnahme des KPW (`zoller_adapter`, `FINDUS_ZOLLER_ADAPTER`) und schreibt `<AdapterId>` – Feldname noch unbestätigt.
    - Beispiel `tests/beispiele/zoller/findus_rundweg_m2010.xml`, Tests in `tests/test_zoller.py`.
    - **Nachtrag 18.12.2026 – Datei von „Lokale Festplatte“ gefunden** (lokal auf dem Zoller-PC, `XMLReinhausenFormatter_N.xml`): Pilot schreibt dort **sein eigenes Format** `Data/SettingSheet` mit dem kompletten Einrichteblatt (Adapter mit Kalibrierung, Maschine, Stufe mit Soll/Ist, Messzeiten, Toleranz-Ergebnis), nicht `EinstellSystemIstDaten`. Der Postprozessor „ValueFacturing XML“ heißt intern `XMLReinhausenFormatter`. `server.zoller_auswerten` liest jetzt beide Formate (`_pilot_nach_ist`), Beispiel `tests/beispiele/zoller/pilot_lokale_festplatte_m2010.xml`. Am Tool führt Pilot den Adapter als `<UsedAdapterId>` (und `<UsedAdapterName>`); FINDUS schreibt deshalb `<UsedAdapterId>` und `<AdapterId>`, bis der Test zeigt, welches Feld Pilot beim Einlesen nimmt (Testdateien 90000002 nur `AdapterId`, 90000003 beide).
    - **Nachtrag 18.12.2026 (2) – VF-Soll-Datei und VF-Skripte geklärt** (VF-Auftrag für 10153 Gewindebohrer und 10165 Fräser am Hyperion gemessen, VF-Skripte `JScripts/SettingProgram/Common/Zoller*.js` und Vorlage `Templates/…/Zoller/Pilot` gelesen):
      - **Adapter** gehört als `<Adapter><AdapterId>` **ins Tool** (Pilot wählt ihn dann vor). VF: HSK-A/HSK-T 063 → 1, BBT30 → 2. Die Spalte „Adapter“ der DNC-Liste ist die Blattebene und bleibt bei VF leer. `AdapterId`/`UsedAdapterId` direkt am Tool wirkten nicht.
      - **Schneidenform** = WinTool-Fokus **ohne führende Null** („05“ → Pilot zeigt „SF 05“ und bricht mit Objektverweis-Fehler ab; „5“ läuft). VF reicht den Fokus 1:1 durch, eine Zuordnungstabelle ist nicht nötig (Ausnahmen nur für Sondermessprogramme und das Venturion). Pilot kennt die Formen 0–246 ohne 184, 193, 194, 200, 213, 236, 239–242 – FINDUS prüft vorher (`zoller_form`).
      - **Messmodus muss mit:** ohne `<MsrMode>` scheiterte der Gewindebohrer mit „Fehler im Schneidenablauf“. VF: Bohrwerkzeuge (Klassen 01xxxx, Gewindebohrer 0301xx) mit Form 5/38/39 → `Measure2dMoveCross`, Drehen → MoveCross, sonst `Measure2dCris360` (`zoller_messmodus`). Dazu je Stufe `Focus FocusNo`, Messfenster 3,6 × 3,6, `SearchRunZ True`, `SearchRunX False`, `DoRotation True`, `MsrProgram` ProgDefault. X = Radius, **X 0 ist gültig** (Bohrer mit Form 5).
      - **Prüfschritt:** Vor die Messung setzt VF bei Bohrern/Gewindebohrern einen Prüfschritt (`IsCheckStep True`, beim 10153 Form 57, Cris 360°, Z 147,1 = 2,9 unter der Spitze, X 4 ±0,1, kein Etikett). Pilot schreibt dessen Z = Soll zurück; FINDUS überspringt Prüfschritte beim Einlesen (wie VF in den Ist-Daten). Den Prüfschritt selbst schickt FINDUS noch nicht (Herleitung von Form 57 und 2,9 mm steht in einem fehlenden VF-Skript).
      - Ist-Daten: Pilot schreibt leere TFK als „Leer“; `MachineName`/`HostName` „Zoller-Hyp-1“ = 7229, „Zoller-Vent-1“ = 7202. Beispiel (anonymisiert) `tests/beispiele/zoller/pilot_vf_auftrag_pruefschritt.xml`.
    - **Nachtrag 18.12.2026 (3) – Hinweg ohne VF bestätigt, Prüfschritt nachgebaut:** 90000008 (nach VF-Vorlage, ohne Prüfschritt) lief am Hyperion ohne Handeingriff: Adapter 1 vorgewählt, Form 5, „Messen b-z“ (= MoveCross), Z 150,524 (VF kurz zuvor 150,526); die Ausgabe liest FINDUS. Den Ø misst die Messstufe nicht (X bleibt 0), das macht bei VF nur der Prüfschritt. Dessen Regeln stehen in `JScripts/Global/Common/CheckStep*.js` und sind jetzt in `zoller_pruefschritt` nachgebaut (Bohrer: Form 34, MoveCenter, Z − Spitzenlänge; Gewindebohrer: Form 57, Cris 360°, Z − Anschnitt − 1), ebenso die VF-Standardtoleranzen ohne WinTool-Min/Max (`zoller_toleranz_standard`) und die Zuordnung WinTool-Klasse → VF-Werkzeuggruppe (`ZOLLER_WGK`). Neu aus WinTool: Spitzenwinkel (`CArc`) und Gewindeanschnitt (Komponente `ZNose`) – wirken nach dem nächsten WinTool-Import.
- **Offen:**
  - **Test-PC ohne Zoller (18.12.2026):** In der `.env` fehlte `FINDUS_ZOLLER_AUS` (Austauschordner `SollDaten` des Zollers, bei mehreren mit `;` getrennt); deshalb gab es keinen Messauftrag. Die Oberfläche zeigt das jetzt (Werkzeugpass, Zoller-Ansicht, Meldung beim Tippen). Eintragen, Dienst neu starten, dann Einmessen am Hyperion testen (Schneidenform/Fokus muss in der Messvorgabe stehen).
  - **Zoller-PC (17.12.2026, → 4):** Die Oberfläche läuft jetzt auch am PC im Browser (Lesezeichen `/#ansicht-zoller`); Werkzeug wird aus der Liste gewählt, ein NFC-Leser ist nicht nötig. Am echten Zoller-PC testen.
  - ~~VF-Soll-Datei mit KPW 10165~~ erledigt 18.12.2026 (siehe Nachtrag 2). Offen daraus: Prüfschritt am Gerät testen (Gewindebohrer und Bohrer, nach dem WinTool-Import); Anschnitt 10153 = 1,9 und 11105 = 4,5 in WinTool (`ZNose`) bestätigen; Sonderfälle Messmodus (Torus 5012, Planfräser 5003 `Focus360Interval`, Messprogramme 12/17/19/87).
  - Adapter: Unterschied 1/10 (HSK63) und 2/12 (BBT30), wann 11/13/14 (BMT55)? Liste des Venturion 7202.
  - **Ausgabe ohne VF vorbereiten (Anwender 18.12.2026):** Falls mit der Kündigung von VF der Postprozessor „ValueFacturing XML“ (`XMLReinhausenFormatter`) am Zoller wegfällt, muss FINDUS eine Standard-XML-Ausgabe von Pilot lesen. Dazu an M-2009 einen Standard-XML-Postprozessor aus der Liste wählen, einmal ausgeben und die Datei auswerten. Das Pilot-eigene Format `Data/SettingSheet` liest FINDUS schon.
  - Pilot überschreibt die Dateien in der lokalen Ausgabe bei jeder Ausgabe (`XMLReinhausenFormatter_1/_2.xml`, beide gleich). FINDUS liest eine überschriebene Datei neu (Name + Änderungszeit) und bucht dieselbe Messung nur einmal (seit 18.12.2026). Für den Pilot die Ausgabe in einen Freigabeordner legen, den FINDUS sofort liest.
  - ~~Zielordner von „Lokale Festplatte“ finden~~ gefunden 18.12.2026 (lokal auf dem Zoller-PC, Pilot-Format). Für den Pilot eine Pilot-Maschine „FINDUS“ mit Ausgabe in einen Freigabeordner anlegen, den `--zoller-ein` liest.
  - Zweiter Test mit echtem Exemplar (Chip auf der Aufnahme), sobald der Test-PC Netz zum Zoller hat; Messvorgabe aus WinTool (Z-Soll, Fokus) mitschicken.
  - Parallelbetrieb: `IstDatenProduktiv\Archive` lesend mit `--zoller-ab`
  - Etiketten (VF-Crystal-Report)
  - Bleiben die Zoller-Werkzeugdatensätze (Messschritte, AdapterId) nach VF-Abschaltung erhalten, wer pflegt neue?
  - WinTool-Fokus (Focus1 21/05/04) und AWV1 am Zoller bestätigen
  - ~~Öffnet Pilot ein neu eingetroffenes Einrichteblatt selbst?~~ Nein: Der Bediener gibt im DNC-Betrieb die ERB-Nr. ein (17.12.2026). Offen: ERB-Nr. per Scanner (QR im Werkzeugpass?).
  - Einmessen per Scan am Zoller ausprobieren (Tablet/Handy an jedem Zoller, Station einstellen); „Am Zoller einmessen“ geht nur mit dem eigenen Server, nicht in der Claude-Vorschau.

## 7. Maschinenanbindung OPC UA / LSV2
- **Stand:**
  - **iTNC 530 (7035, 7044, 7137): kein OPC UA → LSV2** (Port 19000, ohne Lizenz). `findus/server/lsv2_test.py` liest TOOL.T und TOOL_P.TCH, nur lesend.
  - OPC UA nur für TNC 640/620/TNC7; Siemens 840D sl (7193, 7194, 7232 …) später.
  - **T-Nummer = KPW-Nummer** (WinTool-Daten: nahezu 100 % bei Fräsprogrammen). Genauer laut VF (15.12.2026): **Werkzeugname = KPW-ID** (`TOOL CALL "12345"`, `T="12345"`); VF schreibt T = Platz, NAME = KPW. Befund `docs/analysen/VF-DROP-BEFUND.md`.
  - **Übertragung:** FINDUS schreibt, die Maschine holt nicht. Seit 15.12.2026 legt der Einbau-Scan die Zeile an (`uebertragungen`, T = Platz, Name = KPW, Magazin, L, R, DL/DR, bei Schwesterwerkzeug DUPLO/ERSATZ_FUER; Ausbau: Freigabe), Status „vorbereitet“. Offen: ein Dienst, der vorbereitete Zeilen per LSV2/OPC UA schreibt und auf „geschrieben“ setzt.
- **Wartet:** IT-PC mit Netzzugang zur Maschine für den LSV2-Test.
- **Offen:**
  - ~~Bestätigung T-Nummer = KPW-Nummer mit einem Heidenhain-.H-Programm~~ **Erledigt 16.12.2026:** Werkzeugname = KPW-Nummer in echten Programmen der 7044 (iTNC 530) und einer Hermle (TNC 640) (Bereich 10). Offen: Gehört die Hermle (TOOL.CSV) mit in den Pilot?
  - Verhalten des Bestückers/Roboters (ergibt sich aus dem LSV2-Test)
  - Steuerung fehlt in Prodat für 7087, 7093, 7173, 7207, 7223, 7158, 7159, 7221 – laut VF: 7087 = 840D sl, 7173/7207/7223 = TNC 640; offen nur 7093, 7158, 7159, 7221
  - **Werkzeugtabelle je Steuerung nachbauen (15.12.2026):** Regeln und Felder aus VF (TOOL.T 530, TOOL.CSV 640, `WZ_Daten.MPF` 840D) stehen in `docs/analysen/VF-DROP-BEFUND.md` Abschnitt 3; gegen die drei Beispieltabellen aus „VF Drop“ testen. Wie liest die TNC 640 `TOOL.CSV` aus `tooltab` ein?
  - **TOOL.CSV 640 an KST 7271 (18.12.2026, Entwurf):** Befund und Feldzuordnung in `docs/analysen/WERKZEUGTABELLE-640-7271.md`. VF schreibt nur die Nettoliste (Programm minus Werkzeuge, die es aus der Tabelle der Maschine liest); LBREAK/RBREAK = 0 und DIRECT. = „-“ weichen vom Befund ab. Offen: Vorlage 7271 prüfen, Einlesen/Auslesen an der 640, weitere Programme vergleichen, dann Modul bauen.
  - **Maschinen-IPs per Skript (Anwender 15.12.2026):** Die IP-Adressen aller Maschinen werden gebraucht. Ein Skript auf dem FINDUS-Server liest sie selbst aus (Prodat-Kostenstellenparameter wie `prodat_maschinen.sql`, nur ohne Maske; ersatzweise VF-Konfiguration) und legt sie nur in der FINDUS-DB bzw. lokal außerhalb des Repos ab. Nie in Repo, Projektdateien oder Chat (Regel 1.3).
  - **Ist-Standzeit aus der Steuerung (Controlling, 14.12.2026):** echte Schnittminuten bzw. Reststandzeit und Verschleiß aus der Werkzeugtabelle lesen (LSV2 iTNC 530, OPC UA, später Siemens) und beim Ausbau in den Einsatz schreiben. Bis dahin ist die Reststandzeit beim Ausbau eine Schätzung von Hand (Bereich 16).
  - **Aus Bereich 2 (16.12.2026):** Der künftige Übertragungsdienst schreibt nur Zeilen mit Status „vorbereitet“, nie „altbestand“ (aus Importen, `Regel_Altbestand`). Übersicht für Grafana: `findus.v_uebertragung` (Migration 0008).

## 8. Werkzeugdatenbank / Esprit / hyperMILL
- **Umfang:** Datenmodell der Werkzeuge (Komponente, KPW, Stückliste, Exemplar, Messvorgabe), KPW-Nummernkreis, Fremd-IDs in hyperMILL/Esprit/WinTool, Werkzeugbedarf aus NC-Programmen.
- **Stand:**
  - WinTool-Import inkl. Messvorgabe (bis 3 Messpunkte je KPW); in FINDUS gesetzte Kennzeichen bleiben beim Neuimport erhalten.
  - Ontologie: `Regel_KPWNummernkreis` (FINDUS führend, Fremd-IDs je System, Vorschlag), `Sys_hyperMILL` (Werkzeuglisten zunächst von Hand in WinTool, später extrahiert FINDUS die TOOL CALL-Sätze selbst), SolidCAM läuft aus.
  - Esprit-Dateiformate entschlüsselt (siehe Abschnitt 11).
- **Offen:**
  - Werkzeugliste je NC-Programm kommt jetzt aus `ncprogramm.py` (Bereich 10); Werkzeugdaten für hyperMILL/Esprit nach WinTool weiter offen.
  - KPW-Nummernkreis (ab 14082?)
  - Bedeutung WinTool `Locked`
  - **Initialdaten Drehen:** Für das Fräsen ist WinTool die Datenbasis, für das Drehen gibt es nur Excel-Rüstblätter in einer verschachtelten Ordnerstruktur (teils mit Kundendaten), zu unstrukturiert für ein festes Zellschema. Weg (13.12.2026): `werkzeuge/excel_sammeln.py` zieht alle Excel-Dateien im Haus anonymisiert heraus (neutrale Namen RB_00001…, nur Zellwerte, Schwärzliste für Kundennamen, Duplikate einmal, `index.csv`; Zuordnung zum Originalpfad bleibt im Haus). Claude wertet danach nur den Zielordner aus und schlägt das Schema für den Import vor.
    - **Ausgewertet (18.12.2026):** 141 von 165 anonymisierten EMCO-Blättern, Befund und Schema-Vorschlag in `docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md`. Zwei Vorlagen (Hyperturn 7193/7194/7232, Duoturn 7158/7159), 2115 Werkzeugzeilen; Benennung = Esprit-ID, Ausspannlänge, Soll-Standzeit (Stk), Spannung je Spindel, Portal, Prüfmittel, Änderungen. Leseskript `werkzeuge/ruestblatt_excel_lesen.py` (JSON/CSV, im Haus). Vorschlag: Sammlung `ruestplaene` je Artikel + Index + Maschine.
    - **Datenschutz (Entscheidung Anwender 18.12.2026):** `excel_sammeln.py` leert immer den Kunden; Teilename, Kürzel und Namen bleiben (interne Daten), `--streng` leert auch sie.
    - **Rüstpläne in FINDUS (18.12.2026):** Sammlung `ruestplaene` (`findus/server/ruestplan.py`), Schlüssel Artikel + Zeichnungsindex + Maschine + NC-Programm, interner Index je Fassung + NC-Index an der Maschine (`Regel_RuestplanBezug`). Import: Leseskript mit `--ziel <FINDUS_DATEN>\eingang\ruestblaetter`, Importlauf übernimmt. Stufenplan weg von Excel (`Regel_RuestplanStufen`): 1 Excel führt (jetzt), 2 FINDUS führt je Plan, 3 nur digital. Befund: Esprit-Name ist keine Werkzeug-ID (`Befund_EspritNameKeineID`).
    - **Nummernkreis Drehen (Anwender 18.12.2026):** NC-Nummern auch beim Drehen = 2 Buchstaben kinematische Gruppe + 5 Ziffern wie beim Fräsen (`Regel_NCNummerDrehen`); Rüstplan weist auf alte Nummern hin. Hyperturn = AU, Gruppe für Duoturn 7158/7159 und Twin 7072 offen. Esprit-Namen: Anwender will echte Werkzeug-IDs statt Rollennamen, klärt das mit der Programmierung.
    - Offen: Maschine in 26 Plänen unbekannt (künftig festhalten); KPW-Vorschläge Drehen aus Halter + Schneide über das Inventar (`komponenten.py`); 24 Blätter (RB_00142–00165) noch nicht ausgewertet.
  - Neue Quelle für Werkzeugdaten nach WinTool-Ablösung (hyperMILL-Export? Esprit?)
  - Werkzeugbedarf brutto/netto je NC-Programm
  - Aus VF (15.12.2026): Zuordnung WinTool-Klasse → Werkzeugklasse/Fertigungsverfahren und Bedeutung der WinTool-Spalten (FOCUS, ABSOLUTE, PROG …) in Ontologie und `wintool_import.py` übernehmen (`docs/analysen/VF-DROP-BEFUND.md` Abschnitte 4–5)

## 9. Lager / Hänel / Inventar
- **Grundsatz:**
  - Nur **schneidende Verbrauchswerkzeuge** bekommen Lagerbuchungen; der Bestand ist die Grundlage für die Beschaffung.
  - **Aufnahmen und andere nicht schneidende Teile = Inventar** (Vorbild Prodat `artinventar` / `artinventarausgabe`).
- **Prodat ist heute Master, Hänel Slave.** Ein Lagerabgang in `lifsch` mindert `lag`, schreibt `lagerlog` und schickt selbst `haenel_aktion` → .job an den Lift.
  - **Daher schreibt FINDUS solange keine eigene .job-Datei**, sondern später nur den Lagerabgang in Prodat.
  - Der DB-Benutzer braucht dafür die Gruppe SYS.Lager-Haenel.
- Hänel-Artikelnummer = **`art.ak_nrhl`** (harmonisiert).
- .job-Format: 1. Zeile Kennung in Anführungszeichen; je Position `"Nr";"+/-";Menge`.
- FINDUS-Lagerbelege (`FINDUS-00001`): bisher nur **vorbereitet** (Hänel-Auftrag und Prodat-Lagerabgang mit KST/ABK/Belegnr.).
- Verbrauchswerkzeuge (1.201) mit Nachbuchen im Prototyp.
- **Spannzyklen je Aufnahme (15.12.2026):** Der Server zählt Auf- und Abbauten an jeder Aufnahme mit Chip (Lebensdauer, Wartungsintervalle; bei Schrumpffuttern = Erwärmungszyklen), Altbestand aus `montagen` nachgezählt. Wartungsintervall in Aufbauten, „Wartung erfasst“ setzt den Zähler zurück, Hinweise „Wartung bald/fällig“. Ansicht „Aufnahme“ (aus dem Werkzeugpass), Grafana-Sichten `v_aufnahme_zyklen`, `v_aufnahme_zyklen_je_typ` (Migration 0006). Tests `tests/test_aufnahme_zyklen.py`.
- **Inventar der Aufnahmen (19.12.2026):** `aufnahme_inventar` im Server (`/api/aufnahme/inventar`; Werkzeugraum, Lager/Einkauf, Admin): Inventarnummer (eindeutig, Groß-/Kleinschreibung egal), Anschaffungsdatum, Ausmustern mit Grund (nur wenn kein Werkzeug aufgebaut ist; Aufnahme wird `aktiv = false`, Zähler und Wartungen bleiben), rückgängig per „Wieder in Betrieb“; jede Änderung im Journal (Typ „Inventar“). Ansicht „Inventar Aufnahmen“ (Filter, Suche) und Abschnitt „Inventar“ in der Aufnahme-Ansicht, ausgemusterte Aufnahmen lassen sich nicht mehr aufbauen. Grafana-Sicht `findus.v_aufnahme_inventar` (Migration 0010). `Regel_AufnahmeInventar`; Tests `tests/test_aufnahme_inventar.py`, `tests/test_e2e_inventar.py`.
- **Offen:**
  - `prodat_haenel_nummern.sql` ausführen → `Haenel_Artikelnummern.xlsx` → Inventur über ak_nrhl neu abgleichen
  - Inventar der Aufnahmen mit Prodat `artinventar`/`artinventarausgabe` abgleichen (Inventarnummern und Anschaffungsdaten übernehmen; Prodat nur lesend). Das Inventar in FINDUS selbst steht (siehe Stand).
  - **Spannzyklen (15.12.2026):** Wartungsintervalle je Art der Aufnahme festlegen (z. B. Schrumpffutter: nach wie vielen Aufbauten Rundlauf/Spannkraft prüfen?). „Wartung fällig“ ist nur ein Hinweis (Entscheidung 19.12.2026). Klären, ob Rundlauf/Spannkraft als Messwerte der Wartung erfasst werden sollen.
  - Offene Bestellungen für die Bestandsübersicht des Werkzeugraums (Bereich 4): aus welcher Prodat-Tabelle?
  - **Permanente Inventur (Konzept 18.12.2026):** `docs/inventur/permanente-inventur.md`, Verbrauchsware, Aufnahmen/KPW und Inventar in einem Zählablauf, Name des Zählers wird gespeichert (Ausnahme in 1.3). Offen: Abstimmung mit Buchhaltung/Wirtschaftsprüfer, Rechtsgrundlage und Aufbewahrung, Toleranzen und Freigabegrenzen; Umsetzung in Stufen (Zählung am Handy → Bereich 4, Tabellen → Bereich 3, Korrekturbuchung in Prodat → Bereich 10).

## 10. Prodat-Anbindung und Ablösung VF/WinTool
- **Umfang:** alle Importe und Abgleiche mit Prodat, VF und WinTool; Parallelbetrieb; Übernahme der Altdaten; späteres Schreiben in Prodat; langfristige Ablösung von Prodat.
- **Stand:**
  - Aufträge aus Prodat (`prodat_auftraege.sql` → CSV → `auftraege_import.py`), Maschinenliste (`prodat_maschinen.sql`), Verbrauchswerkzeuge (`verbrauch_import.py`), WinTool (`wintool_import.py`).
  - Prodat in der Testphase nur lesend; später schreibt FINDUS direkt (Entscheidung 11.12.2026).
  - Parallellauf-Analyse: `docs/analysen/105733_parallellauf.md`.
  - Seit 13.12.2026 laufen alle `*_laden.bat` mit `--quelle` (Abgleich mit Änderungsprotokoll, siehe Bereich 3). AG, die im neuen Prodat-Export fehlen, sind „entfallen“ (Befund DQ03, falls in FINDUS nicht fertig).
  - **Testmaschinen Norderstedt (14.12.2026):** KST 7246, 7247, 7248 zusätzlich zu Werk 2 in `prodat_auftraege.sql` und `prodat_maschinen.sql` (ausdrückliche Liste in der `WHERE`-Bedingung). In FINDUS über Bereich/KST filterbar.
  - **NC-Programm ablegen (14.12.2026, ersetzt VF-Auslesen und WinTool-Werkzeugliste):** `ncprogramm.py` liest die Werkzeugaufrufe (Heidenhain `TOOL CALL`, Siemens/DIN `T=`), bildet die Werkzeugliste und einen Prüfbericht. Jede neue Fassung bekommt einen **internen Index** (Prüfsumme); zurück von Maschine X steigt er nur für X, Maschine Y bleibt sichtbar alt (DQ22). Regeln DQ20–DQ23, DQ02 zählt die FINDUS-Liste mit. API `/api/ncprogramm…`, Kommandozeile `ablegen/ordner/uebertragen/zeigen/lesen`. Ohne WinTool-Liste liefert `/api/werkzeugliste` die FINDUS-Liste. Die NC-Datei speichert FINDUS nicht (Speicherort bewusst offen). Konzept: `docs/NC-PROGRAMM-ABLAGE.md`, Tests `tests/test_ncprogramm.py`.
  - **Programmkopf (15.12.2026, 8):** `ncprogramm.kopf()` liest beim Ablegen Artikel, Zeichnung + Index, Maschine, Spannung, Postprozessor, Datum (nie den Autor); `kopf_abgleich()` gegen offene Aufträge derselben NC-Nummer (Artikel/Index = Fehler, Maschine = Warnung) im Prüfbericht und als **DQ24**. Anzeige im Auftrag (Block „Programm“) und im Prüfbericht. `auftraege_import.py` übernimmt eine Spalte `zeichnungsindex`, sobald der Export sie liefert. Ziel Anwender: Kopf kann entfallen, wenn FINDUS die Angaben dem Einrichter selbst zeigt. `Regel_Programmkopf`, `docs/NC-PROGRAMM-ABLAGE.md` 6a.
- **Offen:**
  - **Echte Heidenhain-Programme geprüft (16.12.2026):** je ein Programm der DMU 50 eVo (7044, iTNC 530) und einer Hermle C250 (Gruppe AB, TNC 640). Werkzeugname = KPW-Nummer in beiden (`TOOL CALL "10107"`), Werkzeuglisten vollständig. Kopf im Klammerformat `; (FELD)(Wert)` + `; Welche Maschine: …` wird jetzt gelesen (mehrere Kostenstellen, Datum 28-NOV-2024, „-“ = leer, Kürzel des Programmierers); `TOOL CALL 0` zählt nicht mehr als Werkzeug. Tests mit anonymisierten Köpfen in `tests/test_ncprogramm.py`.
  - **Kinematische Gruppe (16.12.2026, Anwender):** Die zwei Buchstaben der NC-Nummer = kinematische Gruppe; gleiche Gruppe = Programme 1:1 übertragbar. `prodat_auftraege.sql` liefert `kin_gruppe` (`ksv.ks_kinematic_group`), `auftraege_import.py` übernimmt sie. Andere Gruppe als das Programm = **Warnung DQ25** (Prüfbericht, gelb im Auftrag), weil Maschinen manchmal ähnlich genug sind; bekannt ähnliche Gruppen (`GRUPPEN_AEHNLICH` in `ncprogramm.py` und `index.html`, bisher MillTap AR / DMP AE: Unterschied nur eine Option in der Automation) nur Hinweis, kein Befund. Die KST im Programmkopf wird nur noch ohne Gruppe am Auftrag verglichen. `Regel_KinematischeGruppe`.
  - **Programmiert von (16.12.2026):** `prodat_auftraege.sql` liefert `a2w_ncby` als `nc_von`; der Auftrag zeigt „Programmiert von … – bei Änderungswünschen ansprechen“ (Sperre in 1.3 aufgehoben).
  - **`;VFSTART;` / `;VFENDE;`** = Trigger an VF für Zyklusbeginn/-ende (Stückzählung in VF), für FINDUS ohne Bedeutung (`VFZyklusTrigger`, `docs/analysen/VF-DROP-BEFUND.md` 8a).
  - Zeichnungsindex in `prodat_auftraege.sql` aufnehmen (welche Prodat-Spalte?); in den Fräsprogrammen ist das Feld oft leer oder „-“.
  - Weitere ähnliche Gruppen in `GRUPPEN_AEHNLICH` eintragen, sobald bekannt.
  - **Aus Bereich 6 (17.12.2026):** Der Aufträge-Export enthält Kundennamen in einzelnen Artikelnummern und in KST-Bezeichnungen (in Klammern). In der FINDUS-DB erlaubt, aber für Exporte an Claude die KST-Bezeichnung kürzen bzw. nur die KST-Nummer ausgeben.
  - Ersten Export mit `kin_gruppe` prüfen: Enthält `ks_kinematic_group` wirklich die zwei Buchstaben der NC-Nummer (AB, AC …) für alle Maschinen? Danach DQ25-Befunde ansehen.
  - Zykluszählung nach VF-Abschaltung: Wird die Stückzahl je Zyklus weiter gebraucht (Stück je Werkzeugeinsatz)? Dann aus der Steuerung lesen (→ 7) oder bei den Prodat-Rückmeldungen bleiben (→ 16).
  - Unterprogramme wie `TNC:\WORK\BEST.H` (Bestücker) und `TWISTER.H`: rufen sie eigene Werkzeuge auf? Sonst fehlen sie in der Werkzeugliste.
  - Werkzeugliste als Kommentar im Kopf (SL/AL min., Aufnahme, Standzeit) ist unzuverlässig (Platzhalter `Holder_…`, `WNTmin`, widersprüchliche AL) → nicht als Prüfquelle nutzen, Werte aus WinTool/FINDUS-Messvorgabe.
  - NC-Programme: Wo landen sie nach dem Postprozessor (WinTool-NC-Mappe oder Netzordner)? **Laut VF (15.12.2026):** WinTool-NC-Mappe, Dateiart „10 NC-Code“ (Original) / „11 Opt Code“ (zurückgesichert); Programmgruppe (AA, AF …) = Maschine, Tabelle in `docs/analysen/VF-DROP-BEFUND.md`. 7088: Gruppe AE oder AR? VF-Sicherungen (SQL Server 2016, komprimiert) nur bei Bedarf an Altdaten wiederherstellen. Dann `ncprogramm.py ordner` regelmäßig darüber laufen lassen (nur lesend) und mit DQ23 den Parallellauf zu WinTool prüfen. Erster Test: `ncprogramm.py lesen` mit einigen echten .H-Programmen.
  - hyperMILL-Postprozessor: Werkzeugtabelle als Begleitdatei möglich? Wie kommen die hyperMILL-Listen heute nach WinTool (von Hand oder über VF)?
  - Oberfläche für den Programmierer (Vorschlag in `docs/NC-PROGRAMM-ABLAGE.md` Abschnitt 8) abstimmen und bauen (→ Bereich 4).
  - Bis dahin: WinTool- und Aufträge-Export in den Eingangsordner des Test-PCs (`importe.py`, alle 15 min). WinTool bleibt Übergangsquelle, bis FINDUS die Oberflächen für die Programmierer selbst hat (Ziel Anwender 14.12.2026).
  - lesender Abgleich Prodat → FINDUS (statt CSV direkt per SQL) – als Importlauf `prodat_auftraege`, Teil 2 der Datenqualität. Voraussetzung: Prodat-Benutzer `findus_lesen` (`findus/server/prodat_lesezugang.sql`, 14.12.2026 vorbereitet)
  - Feldhoheit Bestand Verbrauchswerkzeuge: Quelle (heute, Neuimport setzt zurück) oder FINDUS-Nachbuchen?
  - Plan für Übernahme der VF-Daten und Abschalttermin VF/WinTool
  - Welche Prodat-Tabellen FINDUS später beschreibt (Lagerabgang, Rückmeldungen …)
  - Controlling (14.12.2026, Bereich 16): `prodat_rueckmeldungen.sql` und `prodat_preise.sql` erstmals ausführen und in den Eingangsordner legen; prüfen, ob `ld_ep` der Preis je Mengeneinheit ist (Preiseinheit, Rabatt). Später beide direkt per SQL über `findus_lesen` (dann `bdea`, `ldsdok`, `lifsch` im Lesezugang ergänzen).

## 11. Rüstblatt / NC-Analyse / Merkmale
- **Umfang:** Pipeline für die EMCO-Dreh-Fräszentren: .arc + .esprit (+ .prnx, Zeichnung) → Werkzeugraum, Rüstblatt, Korrekturliste, Zeichnung mit Merkmalen nach Werkzeug.
- **Stand (24.11.2026):** Pipeline läuft (`werkzeuge/pipeline.py`), Beispiel ZN102421 Index C (Maschine 7193). Automatische Merkmalszuordnung bewusst vorsichtig (ZN103458_c: 24 von 133 Blasen sicher). Layout über `werkzeuge/layout.json`, noch nicht final.
- **Offen:** Rüstplan Stufe 2/3 (Bearbeiten in FINDUS, Druck als Tabelle, Scan am Revolver) – Daten liegen seit 18.12.2026 in `ruestplaene` (Bereich 8/4). Hauptfotos und Hinweise aus „Rüsten: Fotos und Hinweise“ (Bereich 4) ins Rüstblatt übernehmen. Fragen an den Anwender in `docs/ruestblatt-anleitung.md` (Halter, Doppelhalter, HSK63-Inventar, radial/axial an der HT65); Feedback zum Layout; Anbindung an FINDUS (Rüstblatt aus KPW-Daten).
  - **Soll-Standzeit (Vorgabe Anwender 14.12.2026):** wird iterativ bestimmt, steht im Rüstblatt und wird dort wieder eingetragen – beim Drehen schon heute, beim Fräsen soll es genauso werden. FINDUS liest sie aus dem Rüstblatt, vergleicht mit den Ist-Werten der Einsätze (`v_einsatz_je_kpw`) und schreibt den neuen Wert zurück (`Regel_SollStandzeitRuestblatt`). Bis dahin liegt sie in `auftraege.wkz[].standzeit`.

## 12. Plantafel / Grafana / Alarmierung
- **Umfang:** eigene Plantafel als Ersatz der Prodat-Plantafel (Grafana, später eigene Web-App), Materialzuteilung, Push-Alarme (Teams).
- **Grafana-Dashboards für FINDUS (19.12.2026):** `findus/grafana/` – Datenqualität, Controlling Werkzeuge, Betrieb aus den Sichten `findus.v_*`, erzeugt von `erzeugen.py` (je Thema ein Dashboard, Datenquelle als Variable `ds`, Maschinenfilter), jede Abfrage wird in `pruefen.py` und in `db/upgrade_pruefen.py` gegen PostgreSQL ausgeführt. Import: `findus/grafana/README.md`. Noch nicht geprüft: Aussehen in der echten Grafana-Instanz (Datenquelle zuordnen).
- **Stand (26.11.2026):** Dashboard `plantafel_dashboard.json` (Entwurf v4) läuft mit Echtdaten für die Kopfkostenstelle EMCO; Testdashboard 7044; Problemregeln in `alarm_probleme.sql`.
- **Offen:** siehe `plantafel/plantafel-konzept.md` → „Offen“ (Bedeutung `ag_astat`, Urlaube in `mitpln`, Rekursion über Baugruppen, Laufzeiten aus VF).
- **Hinweis Datenschutz:** In den Plantafel-Dokumenten auf MA-Nummern prüfen und ggf. entfernen (Regel 1.3).

## 13. Portal / Automatisierung
- **Umfang:** Portallader an den EMCO-Maschinen (Sinumerik, Kanal 4), Esprit-Kundenmakros, Handshake über RG-Parameter.
- **Stand (27.11.2026):** Vorschlag Rev. 0.1, **nicht an der Maschine getestet**. Programme unter `portal/`.
- **Offen:** Sind RG[30]–RG[35] an allen Portalmaschinen frei? Esprit-Makro-Vorlage; `PARAMETER_MAIN_V2.SPF` fehlt im Repo; Test an der Maschine.

## 14. LUNA (Ursprung, Nachweise, Ausfuhr)
- **Umfang:** Export in die Schweiz: Proforma-PDF + ATLAS-Ausfuhranmeldung (DEXPDF-XML), später Ursprung/LLE.
- **Stand (04.12.2026):** Engine `export/proforma_xml_gen.py` funktioniert (PR26-00059 nachgebaut). Stufe 0: eigene LUNA-DB (`db/migrations/luna/`), XML-Import der Altdaten getestet.
- **Offen:** Stufe 1 (Sendung erfassen → Proforma + XML aus Stammdaten); Logo im Repo; Stückgewichte nachpflegen.
- **Ordner am PC:** nur `Luna`.

## 15. Ontologie / Dokumentation / Schaubild
- **Umfang:** `ontologie/quelle.py` → ONTOLOGIE.md, `cncnow.ttl`, `ontologie_pg.sql`, `cncnow.json`; Schaubild; diese Datei; Roadmap.
- **Stand:** Die Prüfung auf GitHub bricht ab, wenn Ontologie, Schaubild oder Hilfe nicht neu gebaut wurden oder eine Ansicht der App keinen Hilfetext hat.
- **Hilfe (13.12.2026):** Knopf „?“ in allen 24 Ansichten; Texte je Ansicht: Wozu, So geht’s, Chip scannen, Tipp. Server-Kern mit 21 Tests abgesichert (`tests/test_server.py`).
- **Umzug ins Firmenkonto (16.12.2026):** Projekt „FINDUS“ im Firmenkonto ist führend. Neu veröffentlicht: „FINDUS Prototyp“ (https://claude.ai/artifact/TYhK9Q2dyqmrmwW2ucHAf9), „FINDUS Schaubild“ (https://claude.ai/artifact/FjubNw5yi7jpPLz7vDFmnV), Sheet „FINDUS Roadmap – Featureliste“ (https://claude.ai/artifact/LSLxSsFViXoZRDTN6BdbXQ, aus der .xlsx übernommen). Die alten Adressen im persönlichen Konto werden nicht mehr fortgeschrieben.
- **Offen:** Im neuen Artifact „FINDUS Prototyp“ ist die Datenablage (`db`) noch nicht freigeschaltet, in Claude läuft er daher ohne gespeicherte Daten (Freigabe durch den Anwender). Ontologie-Begriffe für alle Bereiche 11–14 vervollständigen; Vorschläge (Status „Vorschlag“) mit dem Anwender bestätigen. Kurzanleitungen zum Aushängen, Videos, Störungsliste (FAQ), Schulungsplan Pilot; Datenschutz-Unterlagen (Verzeichnis der Verarbeitungstätigkeiten).

## 16. Rollen und Rechte
- **Umfang:** Was jede Rolle im Ablauf leistet, welche Sicht und welches Gerät sie bekommt, wer was darf. Rollen: **Werkzeugraum, Programmierer, Einrichter, Bediener, Controller, Lager/Einkauf, QS/Messraum, Meister/Fertigungsleitung, Instandhaltung, Admin/IT** (alle aufgenommen 13.12.2026).
- **Stand (13.12.2026):** Brainstorming in `docs/ROLLEN.md` mit Aufgaben, Anforderungen an FINDUS, erstem Rechte-Entwurf. Ontologie: `Rolle_Werkzeugraum`, `Rolle_Programmierer`, `Rolle_Einrichter`, `Rolle_Bediener`, neu `Rolle_Controller`, `Rolle_LagerEinkauf`, `Rolle_QS`, `Rolle_Meister`, `Rolle_Instandhaltung`, `Rolle_Admin` (Vorschlag).
- **In der App (13.12.2026):** Benutzerverwaltung für Admins (Kachel „Benutzer und Rollen“): anlegen, mehrere Rollen je Person, sperren, Passwort zurücksetzen; „Mein Konto“ mit eigenem Passwort. Server kennt die 11 Rollen (`ROLLEN` in `server.py`: admin, werkzeugraum, programmierer, einrichter, bediener, meister, lager, qs, instandhaltung, controller, lesen); Rechte bisher grob: Controlling und Nur lesen buchen nicht, alle anderen dürfen buchen. Alte Rolle `maschine` = Einrichter + Bediener. Tests in `tests/test_server.py`.
- **Regel:** Auswertungen über Personen nur aggregiert (DSGVO/BDSG), keine Leistungskontrolle Einzelner.
- **Controlling (14.12.2026):**
  - **Einsätze umgesetzt:** Der Server öffnet beim Einbau auf eine Maschine einen Einsatz (Maschine, T, ABK/AG, Beginn, Reststandzeit, Soll-Standzeit aus dem Auftrag) und schließt ihn, sobald das Exemplar die Maschine verlässt (Reststandzeit, Verschleiß DL/DR, Zustand, Ziel). Ohne Personenbezug, nur der Server schreibt sie. Werkzeugpass zeigt die letzten 10. Tests `tests/test_einsaetze.py`.
  - **Stückzahl und Preise aus Prodat** (Entscheidung Anwender): `prodat_rueckmeldungen.sql` (bdea, ohne Personenfelder) und `prodat_preise.sql` (letzter Einkaufspreis) → Eingangsordner `rueckmeldungen` / `preise` → `kennzahlen_import.py`, Quellen `prodat_rueckmeldungen` / `prodat_preise` (nicht vollständig, Älteres bleibt).
  - **Grafana-Sichten (Migration 0005):** `v_einsatz` (Dauer, Standzeitverbrauch, Stück, Ausschuss), `v_einsatz_je_kpw`, `v_werkzeugkosten`, `v_werkzeugkosten_je_abk` (Kosten je Teil). An PostgreSQL 16 geprüft.
  - **Offen:** erster Lauf mit echten Rückmeldungen/Preisen; Grafana-Dashboard „Controlling Werkzeuge“ auf den Sichten; Ist-Standzeit aus der Steuerung (→ Bereich 7); Soll-Standzeit aus dem Rüstblatt (→ Bereich 11); Ansicht „Standzeiten anpassen“ bearbeitet nur den ersten Auftrag der Liste.
- **Offen:**
  - Rüstfotos pflegen (Tags, Hauptfoto, veraltet): heute jeder Einrichter + Admin – evtl. einschränken (Anwender 14.12.2026)
  - Einrichter darf heute Messwert erfassen, zerlegen (auch Schneide verschrotten), Rüstkisten-Nummern vergeben und Lagerorte anlegen – einschränken? (Regressionstest 15.12.2026, Befund 10)
  - Feinere Rechte je Funktion (z. B. KPW anlegen nur Programmierer, Ausnahmen-Freigabe Stufe 1/2). Startseite je Rolle umgesetzt 14.12.2026 (Bereich 4), Zuordnung Kacheln ↔ Rollen noch abstimmen.
  - Wer übernimmt die Meister-Rolle je Schicht?
  - Welche Werkzeug-Ausnahme braucht Stufe 2 (Programmierer)? Wer vertritt, wenn beide nicht in der Schicht sind?
  - Programmierer: eigene Startseite und Ansichten (Programm ablegen, Programme mit Index je Maschine, Werkzeugkatalog) – Vorschlag `docs/NC-PROGRAMM-ABLAGE.md` Abschnitt 8. Rechte heute: ablegen Programmierer/Admin, zurücksichern auch Einrichter.
- **Entschieden (13.12.2026):** Controller = Controlling. KPW legt nur der Programmierer an (Kollisionskontrolle nur im CAM). Eine App für alle Rollen mit Bereichen je Rolle. Werkzeug-Ausnahmen: Stufe 1 Werkzeugraum, Stufe 2 Programmierer.

---

## Änderungen
- 19.12.2026 (6): PC-Ansicht – sortierbare Tabellen für Aufträge, Ersatzanforderungen, NC-Programme und Werkzeuge (Bereich 4).
- 19.12.2026 (5): Ort getrennt (maschine_nr, lagerort_id) rückwärtskompatibel eingeführt, Migration 0011 (Bereich 4).
- 19.12.2026 (4): Ansicht „Arbeitsliste und Lagercheck“ (T−1/T−7, Beipack) als Berechnung; Browser-Test je Rolle (Bereich 4).
- 19.12.2026 (3): Android – Hintergrund-Meldung für neue Ersatzanforderungen (Vordergrunddienst, Abfrage `/api/ersatz/offen`), noch nicht am Gerät geprüft (Bereich 5).
- 19.12.2026 (2): Inventar der Aufnahmen (Inventar-Nr., Anschaffung, Ausmustern, Ansicht, Migration 0010 mit Grafana-Sicht); „Wartung fällig“ nur Hinweis (Bereich 9).
- 19.12.2026: Standzeiten für gewählten Auftrag, Maschinen-QR-Etiketten, nachträgliche Kistenbuchung (Bereich 4); drei Grafana-Dashboards (Bereich 12); Entwicklungsstandards (Bereich 2); Werkzeugtabellen-Generator (TOOL.T, TOOL.CSV, WZ_Daten.MPF) braucht Beispieltabellen und Spaltenlisten aus VF, vorher nicht baubar (Bereich 7).
- 18.12.2026 (14): Konzept permanente Inventur (alle Zählobjekte, Zählername gespeichert als Ausnahme in 1.3, Freigabe von Differenzen, Prüfexport) (Bereich 9).
- 18.12.2026 (13): Idee Pick by Light an den Schubladenschränken, zwei LED-Streifen für Höhe und Breite, geplant Februar 2027 (1.5).
- 18.12.2026 (12): Idee STEP-Import der bestückten Revolverstation aus Esprit (1.5).
- 18.12.2026 (11): Rüstplan – Revolver im Maßstab, Seitenansicht der Station, Skizze für Magazinplätze (Bereich 4).
- 18.12.2026 (10): TOOL.CSV der TNC 640 an KST 7271 gegen Programm und VF-Regeln gelesen: Nettoliste, Feldzuordnung, Abweichungen als Entwurf (Bereich 7).
- 18.12.2026 (4): Zoller – Prüfschritt wie VF (Bohrer und Gewindebohrer), VF-Standardtoleranzen, WinTool-Klasse → VF-Werkzeuggruppe; WinTool-Import übernimmt Spitzenwinkel und Gewindeanschnitt. Test 90000008 ohne VF am Hyperion erfolgreich (Bereich 6, Nachtrag 3).
- 18.12.2026 (10): Rüstpläne aus Excel in FINDUS (Zeichnungsindex + interner Index + NC-Index), Ansicht mit Revolver-SVG, Stufenplan weg von Excel; Teilename/Kürzel bleiben in Rüstblättern (1.3) (Bereiche 8, 4, 11).
- 18.12.2026 (9): Excel-Rüstblätter EMCO ausgewertet (Schema-Vorschlag, Leseskript) (Bereich 8).
- 18.12.2026 (3): Zoller – Messauftrag wie VF: Adapter als `<Adapter><AdapterId>` im Tool, Schneidenform ohne führende Null und gegen die Pilot-Liste geprüft, Messmodus (MoveCross für Bohrwerkzeuge mit Spitze, sonst Cris 360°) und alle Stufenfelder der VF-Vorlage; beim Einlesen werden Prüfschritte übersprungen, TFK „Leer“ = leer, Zoller-Hyp-1 = 7229 (Bereich 6, Nachtrag 2).
- 18.12.2026: Oberfläche – Arbeitskontext Auftrag beim Zusammenbauen (neuer Chip mit vorgewähltem KPW, „Weiter: nächstes Werkzeug“), „Am Zoller einmessen“ erklärt fehlenden Zoller (FINDUS_ZOLLER_AUS) und steht in der Zoller-Liste (Bereich 4, Zeile in 6).
- 18.12.2026 (2): Zoller – dieselbe Messung wird nur einmal gebucht (Pilot schreibt je Ausgabe zwei gleiche Dateien und überschreibt sie); Test 90000003 im Pilot-Format zugeordnet; offen: Standard-XML-Ausgabe für die Zeit nach VF (Bereich 6).
- 18.12.2026: Zoller – Ausgabe über „Lokale Festplatte“ ist das Pilot-eigene Format Data/SettingSheet; FINDUS liest es jetzt mit, Adapter zusätzlich als `UsedAdapterId` im Messauftrag (Bereich 6).
- 17.12.2026 (ER-Modell): Logisches Datenmodell (Entitäten, Verweise) in der Ontologie, Diagramme in `ontologie/ER-MODELL.md` und im Schaubild, Prüfung jedes Verweisfelds in der CI, Regel DQ27 „Verweis ins Leere“ (Bereich 2).
- 17.12.2026 (Feldnamen): Einheitliche Feldnamen – Konvention und Verzeichnis in der Ontologie, Tabellen und Sichten umgebaut (Migration 0009), Prüfung in der automatischen Prüfung, Umbau-Migration mit Rückfall auf die Sicherung (Bereich 2, Zeile in 3).
- 17.12.2026: Lückenanalyse WinTool/VF gegen FINDUS und Fahrplan bis zur Ablösung (`docs/FAHRPLAN.md`, Sheet mit Blättern „Lücken“ und „Fahrplan“); Pilot-Meilenstein 29.01.2027, Termine sind Vorschlag (Bereich 15).
- 17.12.2026 (2): PC-/Browser-Ansicht der Oberfläche – Seitenleiste, breites Layout, zwei Spalten für NC-Programme, Zoller, Datenqualität und KPW, Lesezeichen `/#ansicht-…` für feste Arbeitsplätze (Bereich 4, Hinweis für Zoller in Bereich 6).
- 17.12.2026: Zoller-Test am Hyperion 500 ohne VF – FINDUS-Einrichteblatt geladen, gemessen, Ist-Daten zugeordnet. TFK1 bestätigt, GUID = LongComment (FINDUS schreibt dort jetzt die Messauftragsnummer), Schneidenform Pflicht, Adapter aus der Aufnahme, kein `SollDatenTest`, Rückweg über die Pilot-Maschine (Bereich 6, Zeile in 10).
- 16.12.2026 (3): Automatische Prüfung ausgebaut – Tests mit SQLite und PostgreSQL, Selbsttest, Migrationen mit Daten, Datenschutz-Prüfung, Befunde als Tests, Browser-Test Einrichter, Zufallseingaben, Beispieldateien; Nachtlauf im Haus. Behoben: Ausbau unter PostgreSQL schloss keinen Einsatz; Befunde 2, 3, 6 (Bereich 2, Zeilen in 3, 4, 7).
- 16.12.2026 (2): Programmkopf im Klammerformat der Heidenhain-Fräsprogramme mit Programmierer-Kürzel (Entscheidung Anwender, Ausnahme in 1.3), Maschine über die kinematische Gruppe aus Prodat (DQ25), VF-Zyklustrigger erklärt; DQ25 nur Warnung, ähnliche Gruppen (MillTap/DMP) ohne Befund; `a2w_ncby` als „Programmiert von“ übernommen, Sperre in 1.3 aufgehoben (Bereich 10, Zeile in 1.3). Davor: Programmkopf im Klammerformat der Heidenhain-Fräsprogramme (DMU, Hermle) wird gelesen, mehrere Kostenstellen im Kopf, `TOOL CALL 0` zählt nicht; Werkzeugname = KPW an echten Programmen bestätigt (Bereich 10, Zeile in 7).
- 16.12.2026: Umzug ins Firmenkonto – Projekt „FINDUS“ führend, Artifacts „FINDUS Prototyp“ und „FINDUS Schaubild“ sowie Sheet „FINDUS Roadmap – Featureliste“ neu veröffentlicht (Adressen in 1.1/1.4); Projekt-Kopie unter `claude/…` entfällt (1.1 Punkt 5 gestrichen, Bereich 2 erledigt); Zeile in Bereich 5 (Bereich 15).
- 15.12.2026 (8): Programmkopf beim Ablegen gelesen und gegen den Auftrag geprüft (DQ24), Anzeige für den Einrichter; STEP aus dem Prodat-DMS und parallele Entwicklung Zeichnung/3D festgehalten (Bereiche 10, 1.5).
- 15.12.2026 (7): Ersatzanforderung bei Bruch/Verschleiß mit Arbeitsliste Werkzeugraum nach Priorität, Banner und Webhook, Migration 0007; Server-Meldungen bei Einbau/Einmessen/Bereitstellen werden wieder angezeigt (Bereich 4, Zeile in 5).
- 15.12.2026 (6): Regressionstest Rolle Einrichter, Befunde in `docs/analysen/REGRESSION-EINRICHTER.md` (Bereich 4, Zeilen in 3/7/16).
- 15.12.2026 (5): Regressionstest 6–9: Zoller-Liste nach Bedarf, NC-Stand aus der FINDUS-Ablage, Auftragsstand gezählt, Messauftrag zurückziehen (Bereiche 4 und 6).
- 15.12.2026 (4): Revolverwahl auch an den Duoturn 7158/7159 (Zwei-Revolver-Maschinen wie die Twin 7072).
- 15.12.2026: Spannzyklen je Aufnahme – Auf-/Abbauten zählt der Server, Wartungsintervall und Wartung erfassen, Ansicht „Aufnahme“, Migration 0006 (Bereich 9).
- 15.12.2026 (3): Werkzeugraum-Flow: Bereitstellen mit Rüstkiste, Zusammenbauen aus dem Auftrag, Auftragszeilen öffnen den Werkzeugpass (Bereich 4).
- 15.12.2026 (2): Einbau mit Platz (T) vom Einrichter, Rückfrage Schwesterwerkzeug, Revolverwahl EMCO Twin; Zusammenbauen ohne vorgewählte Aufnahme (Bereich 4, 7).
- 15.12.2026: Bereitstellen statt „Auf Maschine“; Einbau, Einsatz und Zeile für die Werkzeugtabelle erst beim Scan an der Maschine (Bereiche 4 und 7).
- 15.12.2026: Ordner „VF Drop“ (VF-Konfiguration, Skripte, Vorlagen) ausgewertet → `docs/analysen/VF-DROP-BEFUND.md`; Zeilen in Bereichen 7, 8, 10. Maschinen-IPs später per Skript auf dem Server (Bereich 7).
- 14.12.2026: Rüsten: Fotos und Hinweise je Artikel + AG mit Tags, Vorrichtungen mit QR/Etikett/Platz, Kamera und QR-Scan in der Android-App, Sicherung der Fotos (Bereiche 4, 5, 3; Zeilen in 11 und 16).
- 14.12.2026: Oberfläche – Startseite je Rolle, Werkzeug finden/erkennen ohne KPW-Nummer, „Bestand aufnehmen“, Ansichten NC-Programme und Datenqualität (Bereich 4, Zeile in 16).
- 14.12.2026: Testmaschinen Norderstedt (KST 7246, 7247, 7248) in die Prodat-Abfragen für Aufträge und Maschinen aufgenommen (Bereich 10).
- 14.12.2026: Test-PC vorübergehend auf 1-Minuten-Takt für Aktualisieren und Import (vor dem Pilot zurückstellen, Bereich 3).
- 14.12.2026: NC-Programm ablegen – Werkzeugliste aus dem Programm, Prüfbericht, interner Index je Maschine, DQ20–DQ23, Konzept `docs/NC-PROGRAMM-ABLAGE.md` (Bereich 10, Zeilen in 8 und 16).
- 14.12.2026: Controlling – Einsätze (Server öffnet/schließt beim Ein-/Ausbau), Stückzahlen und Preise aus Prodat, Migration 0005 mit Grafana-Sichten; offen: Ist-Standzeit aus der Steuerung (Bereich 7), Soll-Standzeit aus dem Rüstblatt (Bereich 11) (Bereiche 16, 10).
- 14.12.2026: Importe über Eingangsordner auf dem Test-PC (`importe.py`, Aufgabe „FINDUS\Import“, Archiv/Fehler), neue Aufgaben legt das Aktualisieren selbst an (Bereiche 3 und 10).
- 14.12.2026: Windows-Testserver aufgebaut, Selbsttest gegen PostgreSQL 11/11; Rechte-Fehler in `windows_betrieb.py` behoben (nie `/inheritance:r` mit `/T`).
- 14.12.2026: Update-Zeitfenster entschieden – Test alle 15 min, live täglich 03:00.
- 14.12.2026: Windows-Testserver (Anleitung, `windows_betrieb.py`, Starter, Selbsttest gegen PostgreSQL, Neuverbinden), Prodat-Lesezugang für die IT (Bereiche 3 und 10).
- 13.12.2026: Server aktualisiert sich selbst von GitHub (`aktualisieren.sh`, Timer, Rückfall bei Fehler).
- 13.12.2026: App-Update über den Server mit festem Schlüssel in Betrieb; Frist Google-Entwicklerprüfung (Januar/März 2027) als offener Punkt in Bereich 5.
- 13.12.2026: Benutzerverwaltung für Admins und „Mein Konto“; 11 Fachrollen im Server, mehrere Rollen je Person (Bereich 16).
- 13.12.2026: Kopfleiste schmaler, Home-Knopf in der Oberfläche, native App-Leiste flacher (Bereiche 4 und 5).
- 13.12.2026: Datenqualität Teil 1 – Importabgleich mit Herkunft/Feldhoheit/entfallen, Regelkatalog DQ01–DQ19, Migration 0004, Grafana-Sichten (Bereiche 3 und 10).
- 13.12.2026: Werkzeugraum-Bereitstellung – Konzept, Lagerorte, Rüstkisten, Nummerngenerator, Umlagern per Scan, Etiketten-PDF (Bereich 4).
- 13.12.2026: `werkzeuge/excel_sammeln.py` (Excel-Rüstblätter anonymisiert herausziehen); Regel Kundenname klargestellt (gilt für Claude, nicht für die FINDUS-DB).
- 13.12.2026: Rollen-Entscheidungen (Controlling, KPW nur Programmierer, eine App, Eskalation Werkzeugraum → Programmierer); Initialdaten Drehen als offener Punkt in Bereich 8.
- 13.12.2026: Zoller – ein Empfänger (server.py), mehrere Zoller, Vorschlag Scan-gesteuertes Einmessen.
- 13.12.2026: Zoller – Einmessen per Scan umgesetzt (Messauftrag erst am Zoller, Station je Gerät, ein offener Auftrag je Exemplar).
- 13.12.2026: Neu gegliedert nach Bereichen (Abschnitt 1 = für jeden Thread, 2–15 = Bereiche).
- 13.12.2026: Alle zehn Rollen aufgenommen, Zweck der Meister-Rolle beschrieben.
- 13.12.2026: Bereich 16 Rollen ergänzt, Brainstorming in `docs/ROLLEN.md`.
- 12.12.2026: Server-Paket und Android-App im Repo.
