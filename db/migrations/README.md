# Datenbank-Migrationen

Jede Änderung am Schema der **eigenen** Datenbanken ist eine Datei hier. Prodat wird nie migriert, nur gelesen.

| Ordner | Datenbank | Verbindung (`.env`) |
|---|---|---|
| `findus/` | FINDUS (Schema `findus`) | `FINDUS_DB` |
| `luna/` | LUNA (Schema `luna`) | `LUNA_DSN` |

## Einspielen

```bash
python db/migrate.py findus --status   # anzeigen: ✓ eingespielt, · fehlt
python db/migrate.py findus            # fehlende einspielen
python db/migrate.py luna
```

`migrate.py` braucht nur Python und `psql`. Jede Datei läuft in einer eigenen Transaktion. Danach steht sie mit Prüfsumme in `findus.schema_version` bzw. `luna.schema_version`.

Die Dateien sind wiederholbar geschrieben (`IF NOT EXISTS`). Sie passen deshalb auch auf eine Datenbank, die schon mit `server.py --init` angelegt wurde. Das wurde am 12.12.2026 geprüft: Das Schema ist identisch.

## Regeln

- Dateiname: `NNNN_kurzbeschreibung.sql`, lückenlos ab `0001`, nur Kleinbuchstaben, Ziffern und `_`.
- Eine eingespielte Datei wird **nie mehr geändert**. Korrekturen kommen als neue Datei. `migrate.py` bricht ab, wenn sich die Prüfsumme einer eingespielten Datei geändert hat.
- Kein `BEGIN`/`COMMIT` in der Datei, die Transaktion setzt `migrate.py`.
- Erst auf der Testdatenbank einspielen, dann auf der echten.
- Legt `server.py` eine neue Tabelle an, gehört sie auch als Migration hierher. Der Test `tests/test_migrationen.py` prüft das.
- Die automatische Prüfung spielt bei jedem Push alle Migrationen zweimal in eine leere PostgreSQL ein.
- **Feldnamen** (Regel_Feldbenennung, 17.12.2026): Jede Tabelle, Sicht und Spalte steht mit Typ und Bedeutung im Verzeichnis `ontologie/quelle.py` (`FELDER`, `TABELLEN`, `SICHTEN`) und folgt den Regeln FN01–FN11 (deutsch, snake_case, Zeitpunkte `_am`, Ja/Nein `ist_`/`hat_`, Einheit als Endung, ein Begriff ein Name). Die Prüfung `db/feldnamen.py --dsn …` vergleicht nach dem Einspielen die echte Datenbank damit. Neue Spalte: erst ins Verzeichnis, dann in die Migration.
- **Nur ergänzen – außer Umbau-Migrationen.** Eine Migration, die umbenennt, löscht oder einen Typ ändert, trägt `_umbau_` im Namen (`tests/test_feldnamen.py` prüft das). Scheitert danach das Einspielen, spielt das automatische Aktualisieren auch die Sicherung von unmittelbar vor der Migration zurück (`db/sicherung_einspielen.py`). Alle Schritte prüfen selbst, ob sie schon gemacht sind; `server.py` stellt alte Datenbanken beim Start genauso um (`DB.UMBENENNUNG`).
- Außerdem **mit Daten** (`db/upgrade_pruefen.py`): Migrationen vom Stand `main`, Bestand aus einem Arbeitstag mit dem echten Server-Code, neue Migrationen darüber, jede Sicht `v_*` abfragen. Eine Migration, die an vorhandenen Daten scheitern kann (z. B. eindeutiger Index), muss das selbst abfangen – sonst bricht das automatische Aktualisieren auf dem Test-PC ab und spielt den alten Stand zurück.

## Stand

| Datei | Inhalt |
|---|---|
| `findus/0001_grundschema.sql` | Dokumente, Zähler, Benutzer, Sitzungen, Zoller-Rohdaten (wie `server.py --init`) |
| `findus/0002_zoller_empfaenger.sql` | Tabellen des eigenständigen Zoller-Empfängers (aus `findus/findus_zoller.sql`) |
| `findus/0003_zoller_empfaenger_entfernen.sql` | löscht die Tabellen aus 0002 wieder, nur wenn sie leer sind (Empfang nur noch über `server.py`, 13.12.2026) |
| `findus/0004_importlauf_datenqualitaet.sql` | Importläufe, Änderungsprotokoll, Befunde der Datenqualität; Sichten für Grafana (13.12.2026) |
| `findus/0005_einsatz_controlling.sql` | Controlling-Sichten über Einsätze, Rückmeldungen, Preise und Lagerbelege (`v_einsatz`, `v_einsatz_je_kpw`, `v_werkzeugkosten`, `v_werkzeugkosten_je_abk`); keine neuen Tabellen (14.12.2026) |
| `findus/0006_aufnahme_zyklen.sql` | Auf- und Abbauten je Aufnahme, Wartungsstand (`v_aufnahme_zyklen`, `v_aufnahme_zyklen_je_typ`); keine neuen Tabellen (15.12.2026) |
| `findus/0007_ersatzanforderung.sql` | Ersatzanforderungen für Grafana (`v_ersatzanforderung`, `v_ersatzanforderung_je_kpw`); keine neuen Tabellen (15.12.2026) |
| `findus/0009_umbau_feldnamen.sql` | **Umbau:** Spalten der Tabellen nach der Feldnamen-Konvention umbenannt (`geloescht` → `ist_geloescht`, `start` → `beginn_am`, `neu` → `anzahl_neu` …), alle Sichten mit einheitlichen Namen neu (`kpw` → `kpw_nr`, `maschine` → `maschine_nr`, `*_pct` → `*_prozent`, `*_avg` → `mittel_*`); `v_einsatz_je_kpw` ohne Altbestand (17.12.2026). Grafana-Abfragen auf die Sichten müssen die neuen Spaltennamen nehmen. |
| `findus/0010_aufnahme_inventar.sql` | Sicht `findus.v_aufnahme_inventar` für Grafana: Inventarnummer, Anschaffung, Ausmusterung mit Grund, Aufbauten, Wartungsstand – inklusive ausgemusterter Aufnahmen. Additiv, kein Umbau. |
| `findus/0011_ort_getrennt.sql` | Additiv: Dokumentfelder `maschine_nr` und `lagerort_id` in `exemplare` und `kisten` aus `ort` befüllt; `ort` bleibt stehen, der Server führt die Felder beim Schreiben nach. Rückfall: Felder entfernen. |
| `findus/0008_platz_eindeutig.sql` | Eindeutiger Index „ein Platz je Maschine und Magazin“ (wird bei doppelt belegten Plätzen nur gewarnt und zurückgestellt, DQ26); Sicht `v_uebertragung` (16.12.2026) |
| `luna/0001_grundschema.sql` | LUNA-Grundschema (aus `export/luna_schema.sql`) |
