-- Inventar der Aufnahmen (Bereich 9, 19.12.2026): Inventarnummer, Anschaffung, Ausmusterung.
-- Neue Sicht, keine neue Tabelle. Anders als v_aufnahme_zyklen enthält sie auch ausgemusterte Aufnahmen (Nachweis).
-- Dokumentfelder: aufnahmen.inv (Inventarnummer), angeschafft_am, ausgemustert_am, ausmusterung_grund, aktiv (false = ausgemustert).
CREATE OR REPLACE VIEW findus.v_aufnahme_inventar AS
SELECT d.id                                                         AS uid,
       d.daten->>'bez'                                              AS bezeichnung,
       d.daten->>'typ'                                              AS typ,
       NULLIF(d.daten->>'inv', '')                                  AS inventar_nr,
       NULLIF(d.daten->>'angeschafft_am', '')::date                 AS angeschafft_am,
       NULLIF(d.daten->>'ausgemustert_am', '')::date                AS ausgemustert_am,
       NULLIF(d.daten->>'ausmusterung_grund', '')                   AS ausmusterung_grund,
       COALESCE(d.daten->>'aktiv', 'true') = 'false'                AS ist_ausgemustert,
       NULLIF(d.daten->>'initialisiert', '')::timestamptz           AS initialisiert_am,
       COALESCE((d.daten->'zyklen'->>'aufbau')::int, 0)             AS anzahl_aufbauten,
       COALESCE((d.daten->'zyklen'->>'abbau')::int, 0)              AS anzahl_abbauten,
       COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0)       AS anzahl_aufbauten_seit_wartung,
       NULLIF(d.daten->>'wartung_alle', '')::int                    AS wartung_alle_aufbauten,
       CASE WHEN NULLIF(d.daten->>'wartung_alle', '')::int > 0 THEN
            CASE WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= (d.daten->>'wartung_alle')::int THEN 'fällig'
                 WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= 0.9 * (d.daten->>'wartung_alle')::int THEN 'bald'
                 ELSE 'ok' END
       END                                                          AS wartung_status,
       NULLIF(d.daten->'zyklen'->>'letzte_wartung', '')::timestamptz AS letzte_wartung_am
FROM findus.dokument d
WHERE d.sammlung = 'aufnahmen' AND NOT d.ist_geloescht;
