-- =====================================================================
-- Schatten-Plantafel – Stufe 1 (nur lesend)  ·  Entwurf 26.11.2026
-- Basis: Handout_Prodat_Grafana.md · Datasource-UID aea9klmchyl1cf
-- Rahmen: keine neuen Tabellen/Views – alles als Grafana-Abfragen.
-- Markierung "ANNAHME" = vor Produktivnutzung gegen die DB prüfen.
-- =====================================================================


-- ---------------------------------------------------------------------
-- 1a  ENGPASS-MATRIX: Belastung / Kapazität je KS und KW (6 Wochen)
--     Panel: Table + Transformation "Grouping to matrix"
--            (Zeile = KS, Spalte = KW, Wert = Auslastung %)
--     Schwellen: <85 grün · 85–100 gelb · >100 rot
-- ---------------------------------------------------------------------
SELECT
  ks.ks_abt::text                                   AS "KS",
  ks.ks_bks                                         AS "Bezeichnung",
  k.wb_week                                         AS "KW",
  round(k.belast::numeric, 1)                       AS "Belastung h",
  round(k.kapa::numeric, 1)                         AS "Kapazität h",
  round(100 * k.belast / NULLIF(k.kapa, 0))::int    AS "Auslastung %"
FROM ksvba kb
JOIN ksv ks ON ks.ks_abt = kb.ksb_ks_abt
LEFT JOIN LATERAL scheduling.resource_timeline__kapa_belast__get(
          _shorthand => kb.ksb_ks_shorthand) k ON true
WHERE ks.ks_bz IN (${Abteilung:singlequote})
  AND ks.ks_abt::text NOT IN ('7277','5017','7531','5032','5004','5039','5036')
  AND ks.ks_sperr IS FALSE
  AND ks.ks_ausw  IS FALSE
  AND k.wb_week BETWEEN TO_CHAR(CURRENT_DATE,      'IYYYIW')::int
                    AND TO_CHAR(CURRENT_DATE + 41, 'IYYYIW')::int
ORDER BY 1, 3;


-- ---------------------------------------------------------------------
-- 1b  ENGPASS-RANKING: welche KS ist über 6 Wochen der Engpass?
--     Panel: Bar gauge (horizontal), sortiert absteigend
-- ---------------------------------------------------------------------
SELECT
  ks.ks_abt::text || ' ' || ks.ks_bks               AS "KS",
  round(100 * SUM(k.belast) / NULLIF(SUM(k.kapa), 0))::int AS "Auslastung 6 Wo %",
  round(SUM(k.belast) - SUM(k.kapa), 1)             AS "Über-/Unterdeckung h",
  COUNT(*) FILTER (WHERE k.belast > k.kapa)         AS "Wochen überlastet"
FROM ksvba kb
JOIN ksv ks ON ks.ks_abt = kb.ksb_ks_abt
LEFT JOIN LATERAL scheduling.resource_timeline__kapa_belast__get(
          _shorthand => kb.ksb_ks_shorthand) k ON true
WHERE ks.ks_bz IN (${Abteilung:singlequote})
  AND ks.ks_abt::text NOT IN ('7277','5017','7531','5032','5004','5039','5036')
  AND ks.ks_sperr IS FALSE
  AND ks.ks_ausw  IS FALSE
  AND k.wb_week BETWEEN TO_CHAR(CURRENT_DATE,      'IYYYIW')::int
                    AND TO_CHAR(CURRENT_DATE + 41, 'IYYYIW')::int
GROUP BY ks.ks_abt, ks.ks_bks
ORDER BY 2 DESC NULLS LAST;


-- ---------------------------------------------------------------------
-- 2   TERMIN-AMPEL (Puffer-Verbrauch je offener ABK)
--     Eigene Vorwärtsschätzung, weil a2_at/a2_et bei Verschiebungen
--     stehen bleiben:
--       Rest-DLZ = Rest-Sollstunden / h pro Tag
--                + offene AG × Übergangszeit
--                + Plan-DLZ Fremdvergabe (KS 60)
--       Puffer-Verbrauch = Rest-DLZ / Werktage bis Liefertermin
--     Ampel: >100 % rot · 66–100 % gelb · <66 % grün
--     Panel: Table, Spalte "Ampel" mit Value mappings + Cell color
--     Hinweis: Werktage ohne Feiertage – Feiertags-CTE aus
--              "Terminverzug Werk 2" kann hier eingesetzt werden.
--     ANNAHME: a2_ende / ab_done sind boolean.
-- ---------------------------------------------------------------------
WITH params AS (
  SELECT 7.5::numeric AS h_pro_tag,        -- verfügbare Fertigungs-h je AG und Tag
         1.0::numeric AS uebergang_tage    -- Liege-/Transportzeit je AG
),
offen AS (
  SELECT
    a.ab_ix,
    a.ab_ap_nr,
    a.ab_st_uf1,
    COUNT(*)                                            AS offene_ag,
    MIN(a2.a2_n)                                        AS naechster_ag,
    SUM(CASE WHEN COALESCE(w.a2w_oks::text, a2.a2_ks::text) = '60' THEN 0
             ELSE (COALESCE(a2.a2_tr_sek,0)
                   + a.ab_st_uf1 * (COALESCE(a2.a2_th_sek,0) + COALESCE(a2.a2_tn_sek,0))
                  ) / 3600.0 END)                       AS rest_h,
    SUM(CASE WHEN COALESCE(w.a2w_oks::text, a2.a2_ks::text) = '60'
             THEN COALESCE(a2.a2_dlz, 0) ELSE 0 END)    AS fremd_tage
  FROM abk a
  JOIN ab2 a2              ON a2.a2_ab_ix = a.ab_ix
  LEFT JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
  WHERE a.ab_done  IS NOT TRUE
    AND a2.a2_ende IS NOT TRUE
  GROUP BY a.ab_ix, a.ab_ap_nr, a.ab_st_uf1
),
termin AS (
  SELECT o.*,
         v.ag_nr,
         v.ag_lkn                                        AS kunde,
         COALESCE(v.ag_ldatum, ld.ld_terml)::date        AS liefertermin
  FROM offen o
  JOIN abk a        ON a.ab_ix  = o.ab_ix
  LEFT JOIN ldsdok ld ON ld.ld_id = a.ab_ld_id
  LEFT JOIN auftg  v  ON v.ag_id  = ld.ld_ag_id AND v.ag_lkn NOT LIKE '#%'
),
calc AS (
  SELECT t.*,
         (SELECT COUNT(*) FROM generate_series(CURRENT_DATE + 1, t.liefertermin, interval '1 day') d
           WHERE EXTRACT(ISODOW FROM d) < 6)             AS werktage,
         t.rest_h / p.h_pro_tag + t.offene_ag * p.uebergang_tage + t.fremd_tage AS rest_dlz
  FROM termin t CROSS JOIN params p
  WHERE t.liefertermin IS NOT NULL
)
SELECT
  CASE WHEN liefertermin < CURRENT_DATE            THEN 'überfällig'
       WHEN rest_dlz / NULLIF(werktage,0) > 1      THEN 'rot'
       WHEN werktage = 0                           THEN 'rot'
       WHEN rest_dlz / NULLIF(werktage,0) > 0.66   THEN 'gelb'
       ELSE 'grün' END                              AS "Ampel",
  round(100 * rest_dlz / NULLIF(werktage,0))::int   AS "Puffer-Verbrauch %",
  ab_ix                                             AS "ABK",
  ab_ap_nr                                          AS "Artikel",
  kunde                                             AS "Kunde",
  liefertermin                                      AS "Liefertermin",
  werktage                                          AS "Werktage bis Termin",
  round(rest_dlz, 1)                                AS "Rest-DLZ Tage",
  round(rest_h, 1)                                  AS "Rest-Soll h",
  offene_ag                                         AS "offene AG",
  naechster_ag                                      AS "nächster AG"
FROM calc
ORDER BY (liefertermin < CURRENT_DATE) DESC,
         rest_dlz / NULLIF(werktage,0) DESC NULLS FIRST;


-- ---------------------------------------------------------------------
-- 3   KAPAZITÄTS-CHECK: tatsächlich gestempelte Stunden je KS und KW,
--     getrennt Rüsten / Fertigen / davon in der Nacht
--     → zeigt, ob die eingestellte Kapazität zur Realität passt
--       und wie viele Nachtstunden heute schon laufen.
--     Nachtfenster per Parameter (Standard 22:00–06:00).
--     ANNAHME: ba_anf_rund / ba_end_rund sind timestamps;
--              ks_nk-Einheit (h/Tag oder h/Woche) prüfen.
--     Panel: Time series / Bar chart gestapelt, Zeitfilter Dashboard
-- ---------------------------------------------------------------------
WITH params AS (
  SELECT interval '22 hours' AS nacht_von,   -- ab 22:00
         interval '8 hours'  AS nacht_dauer  -- bis 06:00
),
stempel AS (
  SELECT b.ba_ks, b.ba_ruest, b.ba_efftime, b.ba_anf_rund, b.ba_end_rund
  FROM bdea b
  WHERE b.ba_anf_rund >= to_timestamp($__from / 1000)
    AND b.ba_anf_rund <  to_timestamp($__to   / 1000)
    AND b.ba_end_rund IS NOT NULL
)
SELECT
  date_trunc('week', s.ba_anf_rund)                         AS "time",
  ks.ks_abt::text || ' ' || ks.ks_bks                       AS "KS",
  round(SUM(s.ba_efftime) FILTER (WHERE s.ba_ruest)::numeric, 1)      AS "Rüsten h",
  round(SUM(s.ba_efftime) FILTER (WHERE NOT s.ba_ruest)::numeric, 1)  AS "Fertigen h",
  round(SUM(n.nacht_h)::numeric, 1)                         AS "davon Nacht h (Zeitfenster)",
  MAX(ks.ks_nk)                                             AS "Normkapazität (Einheit prüfen)"
FROM stempel s
JOIN ksv ks ON ks.ks_abt = s.ba_ks
CROSS JOIN params p
LEFT JOIN LATERAL (
  SELECT SUM(EXTRACT(EPOCH FROM GREATEST(interval '0',
           LEAST(s.ba_end_rund, d + p.nacht_von + p.nacht_dauer)
         - GREATEST(s.ba_anf_rund, d + p.nacht_von)))) / 3600.0 AS nacht_h
  FROM generate_series(date_trunc('day', s.ba_anf_rund) - interval '1 day',
                       date_trunc('day', s.ba_end_rund), interval '1 day') d
) n ON true
WHERE ks.ks_bz IN (${Abteilung:singlequote})
GROUP BY 1, 2
ORDER BY 1, 2;


-- ---------------------------------------------------------------------
-- 4   VORGABEZEIT-CHECK: Soll vs. Ist je Artikel und AG
--     (abgeschlossene AG im Zeitraum) → welche Vorgabezeiten sind
--     systematisch falsch und verfälschen die Kapazitätsplanung?
--     Soll-Fertigen auf gemeldete Menge (Gut + Ausschuss) bezogen.
--     Panel: Table, sortiert nach Abweichung h; Faktor >1,2 rot, <0,8 blau
-- ---------------------------------------------------------------------
WITH ist AS (
  SELECT b.ba_ix, b.ba_op,
         SUM(b.ba_efftime) FILTER (WHERE b.ba_ruest)      AS ist_ruest_h,
         SUM(b.ba_efftime) FILTER (WHERE NOT b.ba_ruest)  AS ist_fert_h,
         SUM(COALESCE(b.ba_stk,0) + COALESCE(b.ba_auss,0)) AS stk,
         MAX(b.ba_end_rund)                               AS letzte_meldung
  FROM bdea b
  GROUP BY b.ba_ix, b.ba_op
),
ag AS (
  SELECT
    a.ab_ap_nr                                           AS artikel,
    a2.a2_n                                              AS ag,
    COALESCE(w.a2w_oks::text, a2.a2_ks::text)            AS ks,
    COALESCE(a2.a2_tr_sek,0) / 3600.0                    AS soll_ruest_h,
    i.stk * (COALESCE(a2.a2_th_sek,0) + COALESCE(a2.a2_tn_sek,0)) / 3600.0 AS soll_fert_h,
    COALESCE(i.ist_ruest_h,0)                            AS ist_ruest_h,
    COALESCE(i.ist_fert_h,0)                             AS ist_fert_h
  FROM ab2 a2
  JOIN abk a ON a.ab_ix = a2.a2_ab_ix
  JOIN ist i ON i.ba_ix = a2.a2_ab_ix AND i.ba_op = a2.a2_n
  LEFT JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
  WHERE a2.a2_ende IS TRUE
    AND i.letzte_meldung >= to_timestamp($__from / 1000)
    AND i.letzte_meldung <  to_timestamp($__to   / 1000)
)
SELECT
  artikel                                                AS "Artikel",
  ag                                                     AS "AG",
  ks                                                     AS "KS",
  COUNT(*)                                               AS "Anzahl ABK",
  round(SUM(soll_ruest_h)::numeric, 1)                   AS "Soll Rüst h",
  round(SUM(ist_ruest_h)::numeric, 1)                    AS "Ist Rüst h",
  round(SUM(soll_fert_h)::numeric, 1)                    AS "Soll Fert h",
  round(SUM(ist_fert_h)::numeric, 1)                     AS "Ist Fert h",
  round((SUM(ist_ruest_h + ist_fert_h)
       / NULLIF(SUM(soll_ruest_h + soll_fert_h), 0))::numeric, 2) AS "Faktor Ist/Soll",
  round(SUM(ist_ruest_h + ist_fert_h - soll_ruest_h - soll_fert_h)::numeric, 1) AS "Abweichung h"
FROM ag
GROUP BY artikel, ag, ks
HAVING SUM(soll_ruest_h + soll_fert_h) > 0
ORDER BY ABS(SUM(ist_ruest_h + ist_fert_h - soll_ruest_h - soll_fert_h)) DESC
LIMIT 100;


-- ---------------------------------------------------------------------
-- 5   ENTWURF NACHTPOTENZIAL (Stufe 2 – mannlose Laufzeit)
--     Solange keine Pflegefelder existieren: Näherung über eine
--     Maschinenliste direkt im SQL (keine neue Tabelle nötig):
--       mannlos/Stk = Hauptzeit a2_th_sek × Faktor der Maschine
--       (Stangenlader: Nebenzeit läuft teils auch mannlos → Faktor > 1
--        möglich, max. Zykluszeit)
--     Später ersetzen durch TRecnoParam-Makrofelder am Arbeitsplan:
--       "mannlos_sek_stk" und "reichweite_h" (ANNAHME: Makrofelder
--       auch für op2 verfügbar – mit Prodat klären).
--     ANNAHME: a2w_planweek im Format IYYYIW.
-- ---------------------------------------------------------------------
WITH maschinen(ks, automation, faktor_mannlos, reichweite_h, naechte_wo, nacht_h) AS (
  VALUES
    ('XXXX', 'Stangenlader', 1.0, 6.0, 5, 8.0),   -- Platzhalter: KS-Nr. der emco eintragen
    ('YYYY', 'keine',        0.0, 0.0, 0, 0.0)
),
plan AS (
  SELECT
    COALESCE(w.a2w_oks::text, a2.a2_ks::text) AS ks,
    w.a2w_planweek                            AS kw,
    a.ab_ix,
    a.ab_st_uf1 * COALESCE(a2.a2_th_sek,0) / 3600.0 AS hauptzeit_h
  FROM ab2 a2
  JOIN abk a ON a.ab_ix = a2.a2_ab_ix
  JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
  WHERE a2.a2_ende IS NOT TRUE
    AND w.a2w_planweek BETWEEN TO_CHAR(CURRENT_DATE,      'IYYYIW')::int
                           AND TO_CHAR(CURRENT_DATE + 20, 'IYYYIW')::int
)
SELECT
  m.ks                                                       AS "KS",
  p.kw                                                       AS "KW",
  m.automation                                               AS "Automation",
  round(SUM(LEAST(p.hauptzeit_h * m.faktor_mannlos, m.reichweite_h))::numeric, 1)
                                                             AS "mannlos verplanbar h",
  m.naechte_wo * m.nacht_h                                   AS "Nachtpotenzial h",
  round((m.naechte_wo * m.nacht_h
       - LEAST(m.naechte_wo * m.nacht_h,
               SUM(LEAST(p.hauptzeit_h * m.faktor_mannlos, m.reichweite_h))))::numeric, 1)
                                                             AS "ungenutzte Nacht h"
FROM maschinen m
LEFT JOIN plan p ON p.ks = m.ks
GROUP BY m.ks, p.kw, m.automation, m.naechte_wo, m.nacht_h
ORDER BY 1, 2;
