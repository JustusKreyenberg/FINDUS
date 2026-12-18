# Entwicklungsstandards (Bereich 2)

Kurzfassung der Regeln, nach denen im Repo gearbeitet wird. Die Details stehen in den verlinkten Dateien; diese Seite sagt, **wo was gilt**. Stand 19.12.2026.

## Sprache und Benennung

- **Deutsch** für Kommentare, Doku, Oberfläche, Commit-Meldungen und Bezeichner (`zoller_auswerten`, `kopf_abgleich`). Fachbegriffe wie im Projekt: **KPW** (Komplettwerkzeug, nie „KW“), **HU** = Henstedt-Ulzburg, ABK, AG, KST.
- **Datenbankfelder** (Tabellen, Sichten, Spalten) folgen `FN01`–`FN11` in `ontologie/quelle.py`: snake_case, Wörter aus dem Wortschatz, Endungen nach Typ (`_am`, `_unix`, `_dauer`, `ist_`/`hat_`, Einheit wie `_mm`, `_min`, `_prozent`), ein Begriff ein Name. Neues Feld: erst ins Verzeichnis (`FELDER`, `TABELLEN`, `SICHTEN`), dann in die Migration. Die alten Dokumentfelder (z. B. `kw`, `wkz`) bleiben bis „Feldnamen Teil 2“ nach dem Pilot; neue Felder folgen schon der Konvention.
- **Dateinamen** im Repo: Kleinbuchstaben, Ziffern, `_` oder `-`; Dokumente in `docs/` in GROSSBUCHSTABEN wie die vorhandenen.
- **Branches:** Name nach Bereich (`findus/zoller-test`, `ui/…`, `repo/…`). `entwurf/…` wird nur geprüft und nicht von selbst übernommen. Nie direkt auf `main`.

## Abhängigkeiten

- Der **Server** (`findus/server/`) braucht nur die Python-Standardbibliothek und `psycopg`. Neue Pakete nur mit guter Begründung in `findus/server/requirements.txt` und mit Hinweis in `docs/SERVER-AUFBAU.md`, weil der Test-PC und später die Server-VM sie installieren müssen.
- Werkzeuge für Entwicklung und Prüfung stehen in `requirements-dev.txt`.
- Die Oberfläche ist **eine** Datei (`findus/server/static/index.html`) ohne Build-Schritt und ohne externe Bibliotheken oder Schriften aus dem Netz.

## Tests

- **Jede neue Funktion bekommt einen Test**, jeder Befund aus Regressionstest oder Betrieb wird ein Test (`Regel_BefundWirdTest`). Kein Fix ohne Test.
- Server-Logik: pytest, läuft zweimal (SQLite und PostgreSQL, `tests/conftest.py`).
- Abläufe der Oberfläche: Browser-Test mit Playwright (`tests/test_e2e_*.py`), Handygröße 412 px, bei PC-Ansichten 1280 px.
- Dateiformate: Beispieldatei mit Sollstand in `tests/beispiele/`. Beispieldateien sind anonymisiert (Datenschutz unten).
- Lokal alle Tests: `python -m pytest tests/`, siehe `README.md`.

## Datenbank

- Änderungen am Schema nur als Migration (`db/migrations/`), Regeln dort in der `README.md`: eingespielte Dateien nie ändern, nur ergänzen (Umbau nur als `_umbau_`-Migration), wiederholbar schreiben, an vorhandenen Daten nicht scheitern.
- Prodat in der Testphase nur lesend, keine neuen Tabellen oder Views in Prodat.

## Was zu jeder Änderung gehört

Reihenfolge wie in `findus/START.md` 1.1: Repo-Branch → Ontologie (`ontologie/quelle.py`, dann `python3 ontologie/build.py`) → Hilfe (`docs/hilfe/texte.json`, dann `python3 docs/hilfe/build.py`) → Schaubild (`docs/SCHAUBILD.md`, dann `python3 docs/schaubild/build.py`) → START.md (Abschnitt des Bereichs). Die automatische Prüfung bricht ab, wenn ein generiertes Ergebnis nicht aktuell ist.

## Datenschutz und Zugangsdaten

Es gelten die festen Regeln aus `findus/START.md` 1.3: keine Personennamen, MA-Nummern, Kundennamen, Artikelbezeichnungen, IP- oder MAC-Adressen in Repo, Testdaten und Chats (Ausnahmen dort); keine Zugangsdaten im Repo (`.env`, Vorlage `.env.example`). `findus/server/datenschutz.py` prüft das bei jedem Push.

## Binärdateien und Echtdaten

Nicht ins Repo gehören Exporte und Kundendaten (`*.xlsx`, `*.csv`, `*.arc`, `*.esprit`, `*.pdf`, siehe `.gitignore`), Signaturschlüssel und APK-Dateien. Zeilenenden legt `.gitattributes` fest (`.bat` CRLF, `.sh` LF). Schriften und Logos nur, wenn sie wirklich gebraucht werden und das Nutzungsrecht klar ist.
