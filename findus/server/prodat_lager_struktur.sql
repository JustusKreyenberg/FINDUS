-- FINDUS: Struktur der Prodat-Lagerbuchung erkunden (nur lesend)
-- Ziel: herausfinden, welche Felder eine Entnahme in lag / lagerlog füllt
-- und ob Prodat beim Buchen Trigger oder Funktionen ausführt.
-- Personenfelder (User, Sign, Who, …_by, Mitarbeiter) werden ausgeblendet.
-- Jede Abfrage einzeln ausführen und das Ergebnis als CSV/Excel exportieren.

-- 1) Spalten von lag und lagerlog
SELECT c.table_schema, c.table_name, c.ordinal_position, c.column_name,
       c.data_type, c.character_maximum_length AS laenge,
       c.is_nullable AS leer_erlaubt, c.column_default AS vorgabe
FROM information_schema.columns c
WHERE c.table_name IN ('lag', 'lagerlog')
  AND c.column_name !~* '(user|sign|who|_by$|minr|pers|mitarb)'
ORDER BY c.table_name, c.ordinal_position;

-- 2) Trigger auf lag und lagerlog (entscheidend: bucht ein INSERT in lagerlog
--    den Bestand in lag automatisch mit?)
SELECT n.nspname AS schema, t.tgrelid::regclass AS tabelle, t.tgname AS trigger,
       CASE WHEN t.tgtype & 2 = 2 THEN 'BEFORE' ELSE 'AFTER' END AS zeitpunkt,
       concat_ws(',', CASE WHEN t.tgtype & 4  = 4  THEN 'INSERT' END,
                      CASE WHEN t.tgtype & 8  = 8  THEN 'DELETE' END,
                      CASE WHEN t.tgtype & 16 = 16 THEN 'UPDATE' END) AS ereignis,
       p.proname AS funktion, t.tgenabled AS aktiv
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_namespace n ON n.oid = c.relnamespace
JOIN pg_proc p ON p.oid = t.tgfoid
WHERE NOT t.tgisinternal
  AND c.relname IN ('lag', 'lagerlog')
ORDER BY tabelle, trigger;

-- 3) Quelltext der Triggerfunktionen aus 2) (zeigt, was Prodat beim Buchen tut)
SELECT DISTINCT p.proname AS funktion, pg_get_functiondef(p.oid) AS quelltext
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_proc p ON p.oid = t.tgfoid
WHERE NOT t.tgisinternal
  AND c.relname IN ('lag', 'lagerlog');

-- 4) Schlüssel und Fremdschlüssel
SELECT con.conrelid::regclass AS tabelle, con.conname AS name,
       CASE con.contype WHEN 'p' THEN 'Primärschlüssel' WHEN 'f' THEN 'Fremdschlüssel'
                        WHEN 'u' THEN 'eindeutig' WHEN 'c' THEN 'Prüfung' END AS art,
       pg_get_constraintdef(con.oid) AS definition
FROM pg_constraint con
JOIN pg_class c ON c.oid = con.conrelid
WHERE c.relname IN ('lag', 'lagerlog')
ORDER BY tabelle, art;

-- 5) Prodat-Funktionen rund ums Buchen (nur Namen und Parameter)
SELECT n.nspname AS schema, p.proname AS funktion,
       pg_get_function_arguments(p.oid) AS parameter
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE n.nspname NOT IN ('pg_catalog', 'information_schema')
  AND p.proname ~* '(lager|lag_|buch|entnahm|umlag|bestand)'
ORDER BY schema, funktion;

-- 6) Beispielzeilen Bestand am Lagerort HU | WKZ (ohne Personenfelder)
SELECT (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(l)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb)') AS zeile
FROM lag l
WHERE l.lg_ort = 'HU | WKZ'
LIMIT 5;

-- 7) Beispielzeilen Lagerprotokoll zum Lagerort HU | WKZ (ohne Personenfelder)
--    Bitte möglichst Zeilen mit Entnahme, Zugang und Umlagerung dabei.
SELECT (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(ll)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb)') AS zeile
FROM lagerlog ll
WHERE to_jsonb(ll)::text LIKE '%HU | WKZ%'
LIMIT 30;
