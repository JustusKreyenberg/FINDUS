-- FINDUS: Prodat-Lagerbuchung, Teil 4 (nur lesend)
-- Bitte als Excel exportieren (der Quelltext ist im Grid abgeschnitten).

-- 1) Quelltext der wichtigen lifsch-/Hänel-Trigger
SELECT p.proname AS funktion, pg_get_functiondef(p.oid) AS quelltext
FROM pg_proc p
WHERE p.proname IN ('lifsch__a_i', 'lifsch__b_i', 'lifsch__b_iu', 'lifsch__b_iu__l_ks_abt',
                    'lifsch__a_d', 'haenel_aktion__b_iu');

-- 2) Ist die Prodat-Hänel-Anbindung in Betrieb?
SELECT 'haenel' AS tabelle, count(*) AS zeilen, max(modified_date) AS zuletzt FROM haenel
UNION ALL
SELECT 'haenel_aktion', count(*), max(modified_date) FROM haenel_aktion;

-- 3) Woher kommen die Abgänge ohne Bezug? Abgänge HU | WKZ je Stunde (Stapel = Import)
SELECT date_trunc('hour', l.l_ldat) AS stunde,
       count(*) AS abgaenge,
       count(DISTINCT date_trunc('second', l.l_ldat)) AS verschiedene_sekunden,
       bool_or(coalesce(l.l_azutx, '') <> '') AS mit_text
FROM lifsch l
WHERE l.l_lgort = 'HU | WKZ'
  AND l.l_ldat >= now() - interval '3 months'
GROUP BY 1
ORDER BY abgaenge DESC
LIMIT 30;

-- 4) Beispiele der Texte (zeigt, wer/was mit Text bucht)
SELECT l.l_azutx AS text, count(*) AS anzahl
FROM lifsch l
WHERE l.l_lgort = 'HU | WKZ'
  AND coalesce(l.l_azutx, '') <> ''
  AND l.l_ldat >= now() - interval '12 months'
GROUP BY 1
ORDER BY anzahl DESC
LIMIT 30;

-- 5) Inventar in Prodat (Vorbild für Aufnahmen): Spalten
SELECT c.table_schema, c.table_name, c.ordinal_position, c.column_name, c.data_type, c.column_default AS vorgabe
FROM information_schema.columns c
WHERE c.table_name IN ('artinventar', 'artinventarausgabe', 'import_kb_haenel_pruefung')
  AND c.column_name !~* '(user|sign|who|_by$|minr|pers|mitarb|name)'
ORDER BY c.table_name, c.ordinal_position;

-- 6) Beispielzeilen Inventar und Inventarausgabe (ohne Personenfelder)
SELECT 'artinventar' AS tabelle,
       (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(a)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb|name)') AS zeile
FROM (SELECT * FROM artinventar LIMIT 10) a
UNION ALL
SELECT 'artinventarausgabe',
       (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(a)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb|name)')
FROM (SELECT * FROM artinventarausgabe LIMIT 10) a;

-- 7) Trigger auf den Inventartabellen
SELECT t.tgrelid::regclass AS tabelle, t.tgname AS trigger, p.proname AS funktion
FROM pg_trigger t
JOIN pg_class c ON c.oid = t.tgrelid
JOIN pg_proc p ON p.oid = t.tgfoid
WHERE NOT t.tgisinternal
  AND c.relname IN ('artinventar', 'artinventarausgabe')
ORDER BY tabelle, trigger;

-- 8) Was ist import.import_kb_haenel_pruefung? (5 Beispielzeilen, ohne Personenfelder)
SELECT (SELECT jsonb_object_agg(k, v) FROM jsonb_each(to_jsonb(i)) AS e(k, v)
        WHERE k !~* '(user|sign|who|_by$|minr|pers|mitarb|name)') AS zeile
FROM import.import_kb_haenel_pruefung i
LIMIT 5;
