-- Spannzyklen je Aufnahme (Auf- und Abbauten) für Lebensdauer und Wartungsintervalle, z. B. Schrumpffutter.
-- Die Zähler führt server.py in findus.dokument (sammlung 'aufnahmen', Feld zyklen); keine neuen Tabellen.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

CREATE OR REPLACE VIEW findus.v_aufnahme_zyklen AS
SELECT d.id                                                        AS uid,
       d.daten->>'bez'                                             AS aufnahme,
       d.daten->>'typ'                                             AS typ,
       NULLIF(d.daten->>'inv', '')                                 AS inventar_nr,
       COALESCE((d.daten->'zyklen'->>'aufbau')::int, 0)            AS aufbauten,
       COALESCE((d.daten->'zyklen'->>'abbau')::int, 0)             AS abbauten,
       COALESCE((d.daten->'zyklen'->>'aufbau')::int, 0)
         + COALESCE((d.daten->'zyklen'->>'abbau')::int, 0)         AS waermezyklen_bei_schrumpf,
       COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0)      AS seit_wartung,
       NULLIF(d.daten->>'wartung_alle', '')::int                   AS wartung_alle,
       CASE WHEN NULLIF(d.daten->>'wartung_alle', '')::int > 0 THEN
            CASE WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= (d.daten->>'wartung_alle')::int THEN 'fällig'
                 WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= 0.9 * (d.daten->>'wartung_alle')::int THEN 'bald'
                 ELSE 'ok' END
       END                                                         AS wartung,
       NULLIF(d.daten->'zyklen'->>'letzter_aufbau', '')::timestamptz AS letzter_aufbau,
       NULLIF(d.daten->'zyklen'->>'letzte_wartung', '')::timestamptz AS letzte_wartung,
       COALESCE((d.daten->'zyklen'->>'nachgezaehlt')::boolean, false) AS nachgezaehlt
FROM findus.dokument d
WHERE d.sammlung = 'aufnahmen' AND NOT d.geloescht
  AND COALESCE(d.daten->>'aktiv', 'true') <> 'false';

-- Je Art der Aufnahme: Verteilung der Zyklen (wie schnell verschleißen welche Futter)
CREATE OR REPLACE VIEW findus.v_aufnahme_zyklen_je_typ AS
SELECT aufnahme, typ,
       count(*)                                  AS anzahl,
       sum(aufbauten)                            AS aufbauten_summe,
       round(avg(aufbauten), 1)                  AS aufbauten_avg,
       max(aufbauten)                            AS aufbauten_max,
       count(*) FILTER (WHERE wartung = 'fällig') AS wartung_faellig
FROM findus.v_aufnahme_zyklen
GROUP BY aufnahme, typ;
