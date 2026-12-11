# Datenbank-Migrationen

Jede Änderung am Schema der **eigenen** Datenbanken (FINDUS, LUNA) ist eine Datei hier. Prodat wird nie migriert, nur gelesen.

## Regeln

- Dateiname: `NNNN_kurzbeschreibung.sql`, fortlaufend, z. B. `0001_findus_grundschema.sql`, `0002_findus_zoller_messwerte.sql`.
- Eine eingespielte Datei wird **nie mehr geändert**. Korrekturen kommen als neue Datei.
- Jede Datei läuft in einer Transaktion (`BEGIN; … COMMIT;`) und trägt sich am Ende in `schema_version` ein:
  ```sql
  INSERT INTO schema_version (nr, name) VALUES (1, '0001_findus_grundschema');
  ```
- Erst auf der Testdatenbank einspielen, dann auf der echten.

## Geplant

1. `0001_schema_version.sql` – Tabelle `schema_version (nr int primary key, name text, eingespielt timestamptz default now())`
2. `0002_findus_grundschema.sql` – aus `server.py` (`DB.init`) herausgelöst
3. `0003_findus_zoller.sql` – aus `findus/findus_zoller.sql`
4. `0004_luna_schema.sql` – aus `export/luna_schema.sql`

Als Werkzeug kommt später ein kleines Skript `db/migrate.py` dazu (liest `schema_version` und spielt fehlende Dateien ein) oder ein fertiges Tool wie Sqitch oder Alembic.
