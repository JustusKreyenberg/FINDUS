-- FINDUS: Prodat-Lagerbuchung, Teil 2 (nur lesend)
-- Jede Abfrage einzeln ausführen und exportieren.

-- 1) Quelltext der Prodat-Funktionen, die FINDUS später aufrufen könnte
SELECT n.nspname AS schema, p.proname AS funktion,
       pg_get_function_arguments(p.oid) AS parameter,
       pg_get_functiondef(p.oid) AS quelltext
FROM pg_proc p
JOIN pg_namespace n ON n.oid = p.pronamespace
WHERE (n.nspname, p.proname) IN (
        ('tlager', 'lag__ort_chnr__lagerortwechsel'),
        ('tlager', 'lagerlog__create'),
        ('tlager', 'lag__inv__lagartikelkonf__werkzeugschrank_import'),
        ('tlager', 'lagerlog__lo_aktion__translate'));

-- 2) Wie wird am Lagerort HU | WKZ heute gebucht? (letzte 12 Monate)
--    Aktion, ob Lieferschein/Wareneingang/Umbuchung, Ziel-Lagerort
SELECT ll.lo_aktion,
       tlager.lagerlog__lo_aktion__translate(ll.lo_aktion) AS bedeutung,
       (ll.lo_lifsch  IS NOT NULL) AS mit_lagerabgang,
       (ll.lo_wendat  IS NOT NULL) AS mit_wareneingang,
       (ll.lo_umbuchid IS NOT NULL) AS mit_umbuchung,
       CASE WHEN ll.lo_lgort_old = 'HU | WKZ' THEN ll.lo_lgort_new END AS nach_lagerort,
       CASE WHEN ll.lo_lgort_new = 'HU | WKZ' THEN ll.lo_lgort_old END AS von_lagerort,
       count(*) AS anzahl,
       min(ll.lo_datum)::date AS erste, max(ll.lo_datum)::date AS letzte
FROM lagerlog ll
WHERE ll.lo_datum >= now() - interval '12 months'
  AND 'HU | WKZ' IN (ll.lo_lgort_old, ll.lo_lgort_new)
GROUP BY 1, 2, 3, 4, 5, 6, 7
ORDER BY anzahl DESC
LIMIT 60;

-- 3) Gibt es Lagerplätze, deren Lagerort eine Kostenstelle ist
--    (Prodat erlaubt "Werkzeugumbuchungen auf Kostenstellen")?
SELECT l.lg_ort, k.ks_bz, count(*) AS plaetze, sum(l.lg_anztot) AS stueck
FROM lag l
JOIN ksv k ON k.ks_abt = l.lg_ort
GROUP BY l.lg_ort, k.ks_bz
ORDER BY plaetze DESC
LIMIT 50;

-- 4) Einstellungen, die das Buchungsverhalten von lag steuern
SELECT 'DelEmptyLagO' AS einstellung, TSystem.Settings__Get('DelEmptyLagO') AS wert
UNION ALL SELECT 'no_neg_lag',   TSystem.Settings__Get('no_neg_lag')
UNION ALL SELECT 'AutoDelAbkLO', TSystem.Settings__Get('AutoDelAbkLO')
UNION ALL SELECT 'NoEmptyLagO',  TSystem.Settings__Get('NoEmptyLagO');

-- 5) Einrichtung des Lagerorts HU | WKZ
SELECT * FROM lagerorte__get_setup('HU | WKZ');

-- 6) Spalten der Lagerabgangs-Tabelle lifsch (ohne Personenfelder)
SELECT c.ordinal_position, c.column_name, c.data_type, c.is_nullable AS leer_erlaubt, c.column_default AS vorgabe
FROM information_schema.columns c
WHERE c.table_name = 'lifsch'
  AND c.column_name !~* '(user|sign|who|_by$|minr|pers|mitarb)'
ORDER BY c.ordinal_position;
