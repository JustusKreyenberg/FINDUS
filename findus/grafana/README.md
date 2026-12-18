# Grafana-Dashboards für FINDUS

Drei Dashboards auf den Sichten `findus.v_*` der FINDUS-Datenbank (PostgreSQL). Sie ergänzen die Plantafel (`plantafel/`, liest Prodat).

| Datei | Dashboard | Zeigt |
|---|---|---|
| `findus_datenqualitaet.json` | FINDUS – Datenqualität | offene Befunde je Regel (Fehler/Warnungen), Alter der Daten je Quelle, Verlauf, Importläufe, einzelne Befunde |
| `findus_controlling.json` | FINDUS – Controlling Werkzeuge | Einsätze, Standzeit und Verschleiß je KPW, Werkzeugkosten je Woche/Auftrag/Teil, offene Einsätze |
| `findus_betrieb.json` | FINDUS – Betrieb | Ersatzanforderungen (Stillstand, Wartezeit), Wartung der Aufnahmen (Spannzyklen), Zeilen für die Werkzeugtabellen der Steuerungen |

## Einrichten

1. In Grafana eine PostgreSQL-Datenquelle auf die FINDUS-Datenbank anlegen (Benutzer nur mit Leserecht auf das Schema `findus`, z. B. `GRANT USAGE ON SCHEMA findus` und `GRANT SELECT ON ALL TABLES IN SCHEMA findus`).
2. Dashboards → Neu → Importieren → JSON-Datei hochladen. Beim Import steht keine feste Datenquelle drin: oben im Dashboard die Variable **Datenquelle** auf die FINDUS-Datenbank stellen.
3. Im Controlling-Dashboard filtert die Variable **Maschine** die Einsätze (Standard: alle).

## Pflege

Die JSON-Dateien werden **erzeugt**, nicht von Hand bearbeitet: `findus/grafana/erzeugen.py` ist die Quelle.

```bash
python3 findus/grafana/erzeugen.py            # JSON neu schreiben
python3 findus/grafana/erzeugen.py --pruefen  # nur vergleichen
python3 findus/grafana/pruefen.py --dsn postgresql://…   # jede Abfrage gegen eine PostgreSQL ausführen
```

Die automatische Prüfung stellt sicher, dass

- die JSON-Dateien zum Generator passen (`tests/test_grafana_dashboards.py`),
- jede Abfrage gegen eine frisch migrierte PostgreSQL läuft (ebenda, mit `FINDUS_TEST_PG`) und mit dem Bestand eines Arbeitstags (`db/upgrade_pruefen.py`, Schritt 6; bestimmte Tabellen dürfen dort nicht leer sein).

Ändert eine Migration eine Sicht, schlägt diese Prüfung an. Dann die Abfrage im Generator anpassen und neu erzeugen. Abfragen gehen nur auf Sichten, nie direkt auf `findus.dokument`.

## Hinweise

- Die Dashboards enthalten keine Auswertung über Personen (Regel in `findus/START.md` 1.3); die Sichten haben keine Personenfelder.
- Werkzeugkosten: In der Testphase sind die Lagerbelege nur „vorbereitet“, Prodat führt den echten Lagerabgang. Preise fehlen, bis `prodat_preise.sql` einmal ausgeführt und importiert wurde (Panel „Positionen ohne Preis“).
- Die Spaltennamen der Sichten folgen der Konvention FN01–FN11 (Migration 0009). Alte Grafana-Abfragen mit den Namen vor dem 17.12.2026 (`kpw`, `maschine`, `*_pct`, `*_avg`) müssen angepasst werden.
