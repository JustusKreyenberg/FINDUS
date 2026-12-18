# CNCnow / FINDUS

Ein Repository für alle Bausteine des Projekts **CNCnow** (Kreyenberg, Werk 2 Henstedt-Ulzburg).
Der Name „FINDUS“ steht für das größte Teilprojekt, die Werkzeugverwaltung. Das Repo enthält aber bewusst alles (Entscheidung 11.12.2026, „Weg 1“).

| Ordner | Inhalt |
|---|---|
| `findus/` | FINDUS – Werkzeugpass, Exemplare mit RFID-Chip, Zoller-Anbindung, Hänel, Prodat-Importe. Server unter `findus/server/` (siehe dortige README), Android-App unter `findus/android/` |
| `werkzeuge/` | Rüstblatt-Pipeline für die EMCO-Dreh-Fräszentren: ARC + .esprit → Werkzeugraum, Rüstblatt, Korrekturliste, markierte Zeichnung |
| `merkmale/` | geprüfte Zuordnungen Prüfblase → Werkzeug je Zeichnung (`<Zeichnung>.zuordnung.json`) |
| `export/` | LUNA – Ursprung, Nachweise, Ausfuhr (Proforma-XML/PDF, DEXPDF-Import, Schema) |
| `plantafel/` | Plantafel in Grafana: SQL, Dashboards, Alarmierung |
| `portal/` | Portallader-NC-Programme (Sinumerik, Kanal 4) und Esprit-Makros |
| `ontologie/` | Begriffe und Beziehungen des ganzen Projekts. **Nur `quelle.py` bearbeiten**, dann `python3 build.py` |
| `docs/` | **`docs/ENTWICKLUNGSSTANDARDS.md`** = Benennung, Abhängigkeiten, Tests, Datenbank, Binärdateien. **`docs/SERVER-AUFBAU.md`** = neuen Server aufbauen, Sicherung, Wiederherstellung. Anleitungen, Dateiformate, Prodat-/Grafana-Handout, Analysen, Inventur. **`docs/SCHAUBILD.md`** = Schaubild der App-Funktionen und Abläufe (Seite: `docs/schaubild/`). **`docs/HILFE.md`** = Hilfe für Anwender (Quelle `docs/hilfe/texte.json`, erscheint in der App unter „?“) |
| `db/` | Migrationen für die eigenen Datenbanken (FINDUS, LUNA) und `migrate.py` zum Einspielen – siehe `db/migrations/README.md` |
| `tests/` | automatische Tests (pytest) |

## Grundregeln

1. **Keine Zugangsdaten im Repo.** Passwörter, DSNs mit Passwort und Webhook-URLs gehören in eine `.env`-Datei (Vorlage: `.env.example`), die nicht eingecheckt wird.
2. **Prodat wird nur gelesen**, bis die Testphase abgeschlossen ist (siehe Ontologie `Regel_BestandMaster`). Keine Tabellen oder Views in Prodat anlegen.
3. **Keine personenbezogenen Daten** in Code, Beispielen oder Auswertungen (Namen, MA-Nummern, Kürzel). Es gibt keinen Betriebsrat. Bei Beschäftigtendaten gilt trotzdem die DSGVO bzw. das BDSG.
4. Änderungen laufen über **Branches und Pull Requests**. `main` bleibt lauffähig.
5. Die Datenbank wird nur über **Migrationen** in `db/migrations/` geändert, nicht von Hand.

## Arbeitsweise (Branch → Prüfung → automatisch nach main)

1. Jede Änderung kommt auf einen eigenen Branch, z. B. `findus/zoller-test` oder `fix/plantafel-ampel`. Nie direkt auf `main`.
2. Branch pushen. Die Prüfung (`.github/workflows/pruefen.yml`) läuft automatisch:
   - Python-Dateien lassen sich übersetzen.
   - JSON-Dateien sind gültig.
   - Die Ontologie und das Schaubild sind neu gebaut.
   - Es stehen keine Passwörter in Verbindungszeichenfolgen.
   - **ER-Modell** (`db/feldnamen.py`, `tests/test_er_modell.py`, Regel_Verweise): Jedes Feld, das auf etwas verweist (`_id`, `_nr`, `uid`), hat im Datenmodell `ontologie/quelle.py` (`BEZIEHUNGEN`) ein Ziel oder ist ausdrücklich ein Prodat-Schlüssel. `findus/server/datenmodell.json` und `ontologie/ER-MODELL.md` werden daraus erzeugt und müssen aktuell sein.
   - **Feldnamen** (`db/feldnamen.py`, Regel_Feldbenennung): Jede Tabelle, Sicht und Spalte der Datenbank steht im Verzeichnis `ontologie/quelle.py` und folgt der einheitlichen Syntax (deutsch, snake_case, Endungen nach Typ, ein Begriff ein Name). Felder, die während der Tests in Dokumente geschrieben werden, müssen ebenfalls dort stehen.
   - **Datenschutz** (`findus/server/datenschutz.py`): keine IP- oder MAC-Adressen, keine Personenfelder aus Prodat/WinTool in Abfragen und Code, keine `.env` oder Schlüssel.
   - Die Tests laufen durch – **zweimal: mit SQLite und mit PostgreSQL** (`FINDUS_TEST_PG`, siehe `tests/conftest.py`). Dazu gehören:
     - die Befunde der Regressionstests als feste Tests (`tests/test_regression_befunde.py`),
     - die Oberfläche im Browser, Rolle Einrichter in Handygröße (`tests/test_e2e_einrichter.py`, Playwright),
     - Tests mit Zufallseingaben für NC-Leser, Zoller, Chip-UIDs, Platzvorschlag, Hänel-Auftrag (`tests/test_zufallseingaben.py`, hypothesis),
     - Beispieldateien gegen ihren Sollstand (`tests/beispiele/`, `tests/test_beispieldateien.py`).
   - Der **Selbsttest** läuft gegen PostgreSQL, wie auf dem Test-PC.
   - Jede Ansicht der App hat einen Hilfetext, und die Hilfe ist neu gebaut.
   - Die Datenbank-Migrationen laufen auf einer leeren PostgreSQL, zweimal.
   - **Migrationen mit Daten** (`db/upgrade_pruefen.py`): Stand von `main` einspielen, einen Arbeitstag mit dem echten Server-Code als Bestand anlegen, die neuen Migrationen darüber spielen und jede Grafana-Sicht `v_*` abfragen – so wie das automatische Aktualisieren auf dem Test-PC.
   - Die Android-App lässt sich bauen; die APK liegt danach unter „Artifacts“ zum Herunterladen.

   Was nur mit echten Daten geht, prüft nachts der **Nachtlauf** auf dem Test-PC (`findus/server/nachtlauf.py`, siehe `docs/WINDOWS-TESTSERVER.md`).

   **Regel:** Jeder Befund aus einem Regressionstest oder dem Betrieb wird ein Test (`Regel_BefundWirdTest`). Kein Fix ohne Test.
3. **Ist die Prüfung grün, legt GitHub selbst einen Pull Request an, übernimmt ihn nach `main` (Squash) und löscht den Branch.** Ist sie rot, bleibt alles liegen, bis der Fehler behoben ist.
4. Soll eine Änderung erst angesehen werden, heißt der Branch `entwurf/…`. Dann wird nur geprüft, nicht übernommen. Zusammenführen dann von Hand auf GitHub.

Einmalige Einstellung im Repo (sonst darf die Prüfung keinen Pull Request anlegen):
Settings → Actions → General → Workflow permissions → „Read and write permissions“ und „Allow GitHub Actions to create and approve pull requests“.

Lokal dieselben Tests ausführen: `pip install -r requirements-dev.txt`, einmal `python -m playwright install chromium`, dann `python -m pytest tests/`. Gegen eine Wegwerf-PostgreSQL: `FINDUS_TEST_PG=postgresql://findus:PASSWORT@localhost/findus_pytest python -m pytest tests/` (das Schema `findus` dort wird bei jedem Test gelöscht).

## Schnellstart FINDUS-Server (Test mit SQLite)

```bash
cp .env.example .env          # Werte eintragen
python3 findus/server/server.py --init
python3 findus/server/server.py --port 8080
```

## Ontologie neu bauen

```bash
cd ontologie && python3 build.py
# → ONTOLOGIE.md, cncnow.ttl, ontologie_pg.sql, cncnow.json
```

## Noch nicht im Repo

Diese Dateien liegen nur auf dem Rechner des Anwenders und müssen bei Bedarf von der Festplatte ergänzt werden:

- `export/assets/kreyenberg_logo.png` (LUNA, Proforma-PDF)
- `portal/PARAMETER_MAIN_V2.SPF` (Portallader)
- Lato-Schriften (optional)

Das Server-Paket, die Web-Oberfläche und die `.bat`-Dateien sind seit dem 12.12.2026 im Repo (`findus/server/`).

## Herkunft

Alle Dateien stammen aus dem Claude-Projekt „CNCnow“ (Stand 11.12.2026). Die Dokumente nennen noch die alten Pfade `claude/<ordner>/…`. Gemeint ist jeweils derselbe Ordner hier ohne `claude/`.
