-- FINDUS: Prodat-Lagerbuchung, Teil 3 (nur lesend)
-- Lagerabgang (lifsch), Hänel-Anbindung in Prodat, Inventar/Prüfmittel.
-- Personenfelder werden ausgeblendet. Jede Abfrage einzeln ausführen und exportieren.

-- 1) Trigger auf lifsch, haenel, haenel_aktion
SELECT t.tgrelid::regclass AS tabelle, t.tgname AS trigger,
       CASE WHEN t.tgtype & 2 = 2 THEN 'BEFORE' ELSE 'AFTER' END AS zeitpunkt,
       concat_ws(',', CASE WHEN t.tgtype & 4  = 4  THEN 'INSERT' END,
                      CASE WHEN t.tgtype & 8  = 8  THEN 'DELETE' END,
                      CASE WHEN t.tgtype & 16 = 16 THEN 'UPDATE' END) AS ereignis,
       p.proname AS funktion
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_proc p ON p.oid = t.tgfoid
WHERE NOT t.tgisinternal
  AND c.relname IN ('lifsch', 'haenel', 'haenel_aktion')
ORDER BY tabelle, trigger;

-- 2) Quelltext dieser Triggerfunktionen (zeigt, ob ein INSERT in lifsch den Bestand in lag mindert)
SELECT DISTINCT p.proname AS funktion, pg_get_functiondef(p.oid) AS quelltext
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_proc p ON p.oid = t.tgfoid
WHERE NOT t.tgisinternal
  AND c.relname IN ('lifsch', 'haenel', 'haenel_aktion');

-- 3) Beispiel-Lagerabgänge vom Lagerort HU | WKZ (letzte 30, ohne Personenfelder)
SELECT (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(l)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb)') AS zeile
FROM lifsch l
WHERE l.l_lgort = 'HU | WKZ'
ORDER BY l.l_nr DESC
LIMIT 30;

-- 4) Lagerabgänge HU | WKZ der letzten 12 Monate: womit verbunden?
SELECT l.l_krz AS kuerzel,
       (l.l_ks_abt IS NOT NULL) AS mit_kostenstelle,
       (l.l_ab_ix  IS NOT NULL) AS mit_abk,
       (l.l_ag_id  IS NOT NULL) AS mit_auftragsposition,
       (coalesce(l.l_azutx, '') <> '') AS mit_text,
       count(*) AS anzahl, sum(l.l_abgg) AS stueck
FROM lifsch l
WHERE l.l_lgort = 'HU | WKZ'
  AND l.l_ldat >= now() - interval '12 months'
GROUP BY 1, 2, 3, 4, 5
ORDER BY anzahl DESC;

-- 5) Hänel-Tabellen in Prodat: Spalten
SELECT c.table_name, c.ordinal_position, c.column_name, c.data_type, c.column_default AS vorgabe
FROM information_schema.columns c
WHERE c.table_name IN ('haenel', 'haenel_aktion')
  AND c.column_name !~* '(user|sign|who|_by$|minr|pers|mitarb)'
ORDER BY c.table_name, c.ordinal_position;

-- 6) Hänel-Konfiguration und letzte Aktionen
SELECT * FROM haenel;

SELECT (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(h)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb)') AS zeile
FROM haenel_aktion h
ORDER BY h.dbrid::bigint DESC
LIMIT 30;

-- 7) Wo liegen Prüfmittel/Inventar in Prodat? Tabellen mit passenden Namen und Zeilenzahl
SELECT n.nspname AS schema, c.relname AS tabelle, c.reltuples::bigint AS zeilen_ca
FROM pg_class c
JOIN pg_namespace n ON n.oid = c.relnamespace
WHERE c.relkind = 'r'
  AND n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND c.relname ~* '(werkzeug|pruef|prüf|inventar|betriebsm|pm_|wkz)'
ORDER BY zeilen_ca DESC;
