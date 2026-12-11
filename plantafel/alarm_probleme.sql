-- Plantafel v2: offene AG je Maschine inkl. Restzeiten, Termin, Nachfolger,
-- Transportzeiten (Prodat-Standard), Material- und Bereitschaftsstatus, Kommentare.
-- Eine Zeile je Maschine ohne offene AG (abk = NULL), damit sie trotzdem erscheint.
-- ANNAHMEN (gegen DB prüfen):
--   a2_ende / ab_done / ag_done / ag_storno boolean
--   Materialpositionen einer ABK = auftg mit ag_astat = 'I' und ag_parentabk = ABK
--   ag_stkl = gelieferte/abgebuchte Menge, Lagerbestand = SUM(lag.lg_anztot) (ak_bes ist „Bestellt“)
--   Kommentare: recnocomments.rc_dbrid = ab2.dbrid (bestätigt), Text in rc_betreff + rc_text
--   TRecnoParam: param9 = Vorrichtung, param11 = Werkzeuge geprüft
-- Abhängigkeiten (damit Grafana das Panel bei jeder Auswahl neu lädt):
-- ${Reichweite} ${Ansicht} ${Horizont} ${Sonderschicht}
WITH offene_ag AS (
  SELECT a2.a2_id,
         a2.a2_ab_ix                                           AS ab_ix,
         a2.a2_n,
         a2.dbrid,
         a2.a2_txt_intern,
         COALESCE(w.a2w_oks::text, a2.a2_ks::text)             AS ks,
         COALESCE(a2.a2_tr_sek, 0)                             AS tr_sek,
         COALESCE(a2.a2_th_sek, 0) + COALESCE(a2.a2_tn_sek, 0) AS stk_sek,
         COALESCE(a2.a2_dlz, 0)                                AS dlz,
         a2.a2_at,
         a2.a2_prio,
         w.a2w_ncdone,
         a.ab_st_uf1,
         a.ab_ap_nr,
         a.ab_ld_id,
         a.ab_mainabk
  FROM ab2 a2
  JOIN abk a               ON a.ab_ix = a2.a2_ab_ix
  LEFT JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
  WHERE a.ab_done  IS NOT TRUE
    AND a2.a2_ende IS NOT TRUE
),
-- Kette der offenen AG je ABK mit Transportzeit zum jeweils nächsten AG
-- (Prodat-Standard: gleiche KS 15 min, intern→intern 4 h,
--  intern→extern 2 Tage, extern→intern 1 Tag, extern→extern 3 Tage)
kette AS (
  SELECT x.*,
         CASE WHEN x.next_ks IS NULL THEN 0
              WHEN NOT x.ext AND NOT x.next_ext THEN CASE WHEN x.ks = x.next_ks THEN 0.25 ELSE 4 END
              ELSE 0 END                                       AS tr_h,
         CASE WHEN x.next_ks IS NULL THEN 0
              WHEN NOT x.ext AND x.next_ext THEN 2
              WHEN x.ext AND NOT x.next_ext THEN 1
              WHEN x.ext AND x.next_ext     THEN 3
              ELSE 0 END                                       AS tr_tage
  FROM (
    SELECT o.*, e.ext,
           LEAD(o.ks)  OVER w AS next_ks,
           LEAD(e.ext) OVER w AS next_ext
    FROM offene_ag o
    LEFT JOIN ksv k ON k.ks_abt::text = o.ks
    CROSS JOIN LATERAL (SELECT (o.ks = '60' OR COALESCE(k.ks_ausw, false)) AS ext) e
    WINDOW w AS (PARTITION BY o.ab_ix ORDER BY o.a2_n)
  ) x
),
auswahl AS (
  SELECT * FROM kette WHERE ks IN (${Maschine:singlequote})
),
stempel AS (
  SELECT b.ba_ix, b.ba_op,
         SUM(COALESCE(b.ba_stk, 0))  AS gut,
         bool_or(NOT b.ba_ruest)     AS fert_begonnen
  FROM bdea b
  JOIN auswahl o ON o.ab_ix = b.ba_ix AND o.a2_n = b.ba_op
  GROUP BY b.ba_ix, b.ba_op
),
nachfolger AS (
  SELECT c.a2_id,
         COUNT(*) FILTER (WHERE k.a2_n > c.a2_n)                               AS nf_anz,
         SUM(CASE WHEN k.a2_n > c.a2_n AND NOT k.ext
                  THEN (k.tr_sek + k.ab_st_uf1 * k.stk_sek) / 3600.0 ELSE 0 END) AS nf_h,
         SUM(k.tr_h)                                                           AS nf_tr_h,
         SUM(CASE WHEN k.a2_n > c.a2_n AND k.ext THEN k.dlz ELSE 0 END)
           + SUM(k.tr_tage)                                                    AS nf_tage
  FROM auswahl c
  JOIN kette k ON k.ab_ix = c.ab_ix AND k.a2_n >= c.a2_n
  GROUP BY c.a2_id
),
vorgaenger AS (
  SELECT c.a2_id,
         string_agg('AG ' || v.a2_n::text || ' (' || v.ks || ')', ', ' ORDER BY v.a2_n) AS vorg,
         SUM(CASE WHEN NOT v.ext THEN (v.tr_sek + v.ab_st_uf1 * v.stk_sek) / 3600.0 ELSE 0 END) AS vorg_h,
         SUM(v.tr_h)                                                         AS vorg_tr_h,
         SUM(CASE WHEN v.ext THEN v.dlz ELSE 0 END) + SUM(v.tr_tage)         AS vorg_tage
  FROM auswahl c
  JOIN kette v ON v.ab_ix = c.ab_ix AND v.a2_n < c.a2_n
  GROUP BY c.a2_id
),
material AS (
  SELECT m.ag_parentabk::text                                              AS ab_ix,
         COUNT(*)                                                          AS mat_offen,
         bool_and(COALESCE(lb.menge, 0) >= m.ag_stk - COALESCE(m.ag_stkl, 0)) AS mat_lagernd,
         string_agg(m.ag_aknr::text || ': offen ' || round((m.ag_stk - COALESCE(m.ag_stkl, 0))::numeric, 2)::text
                    || ', Lager ' || round(COALESCE(lb.menge, 0)::numeric, 2)::text, ' | ') AS mat_txt
  FROM auftg m
  LEFT JOIN (SELECT lg_aknr, SUM(lg_anztot) AS menge FROM lag GROUP BY lg_aknr) lb ON lb.lg_aknr = m.ag_aknr
  WHERE m.ag_astat = 'I'
    AND m.ag_parentabk::text IN (SELECT ab_ix::text FROM auswahl)
    AND m.ag_done   IS NOT TRUE
    AND m.ag_storno IS NOT TRUE
  GROUP BY m.ag_parentabk::text
),
-- Personal: Tagesplan je MA und Tag für 6 Wochen.
-- Eintrag in mitpln (Urlaub, Krank, Schichttausch) hat Vorrang, sonst Standardplan je Wochentag.
-- MA-Liste hier und im afterRender-Code (CFG.personal) gleich halten.
personal_js AS (
  SELECT json_agg(json_build_object(
           'minr',   l.ll_minr,
           'datum',  to_char(d, 'YYYY-MM-DD'),
           'plan',   COALESCE(mp.mpl_tpl_name,
                       CASE EXTRACT(ISODOW FROM d)::int
                         WHEN 1 THEN l.ll_standplan_mo WHEN 2 THEN l.ll_standplan_di
                         WHEN 3 THEN l.ll_standplan_mi WHEN 4 THEN l.ll_standplan_do
                         WHEN 5 THEN l.ll_standplan_fr WHEN 6 THEN l.ll_standplan_sa
                         ELSE l.ll_standplan_so END),
           'quelle', CASE WHEN mp.mpl_minr IS NULL THEN 'standard' ELSE 'mitpln' END)
         ORDER BY l.ll_minr, d) AS js
  FROM llv l
  CROSS JOIN generate_series(current_date, current_date + (${Horizont:raw} * 7), interval '1 day') d
  LEFT JOIN LATERAL (
    SELECT m.mpl_minr, m.mpl_tpl_name FROM mitpln m
    WHERE m.mpl_minr = l.ll_minr AND m.mpl_date = d::date
    ORDER BY m.mpl_id DESC LIMIT 1
  ) mp ON true
  WHERE l.ll_minr IN (1908, 1208, 1591, 1699, 1004)
    AND (l.ll_endd IS NULL OR l.ll_endd >= current_date)
),
-- ---------------------------------------------------------------------
-- Bedarfszuordnung über den Artikel (Pegging):
-- Je Artikel werden offene Bedarfe (Kundenauftragspositionen, Materialpositionen
-- anderer ABKs) nach Termin kumuliert, ebenso die Deckung (Lagerbestand zuerst,
-- dann offene ABKs nach geplantem Start). Jede ABK bekommt den frühesten Bedarf,
-- den sie (teilweise) deckt = ihren echten Bedarfstermin.
-- ANNAHMEN: ag_astat 'R' = Rahmen (ausgeschlossen); offene Menge = ag_stk − ag_stkl;
--           Bestand = SUM(lag.lg_anztot).
-- ---------------------------------------------------------------------
artikel AS (
  SELECT DISTINCT ab_ap_nr AS aknr FROM auswahl
),
bestand AS (
  SELECT l.lg_aknr AS aknr, SUM(l.lg_anztot) AS menge
  FROM lag l WHERE l.lg_aknr IN (SELECT aknr FROM artikel)
  GROUP BY l.lg_aknr
),
bedarf AS (
  SELECT d.ag_aknr AS aknr, d.ag_id,
         COALESCE(d.ag_ldatum, d.ag_kdatum)::date             AS termin,
         GREATEST(d.ag_stk - COALESCE(d.ag_stkl, 0), 0)       AS menge,
         d.ag_lkn                                             AS kunde,
         'Kundenauftrag ' || COALESCE(d.ag_nr::text, d.ag_id::text) AS quelle
  FROM auftg d
  WHERE d.ag_aknr IN (SELECT aknr FROM artikel)
    AND d.ag_lkn NOT LIKE '#%'
    AND COALESCE(d.ag_astat, '') <> 'R'
    AND d.ag_done IS NOT TRUE AND d.ag_storno IS NOT TRUE
  UNION ALL
  SELECT m.ag_aknr, m.ag_id,
         m.ag_kdatum::date,
         GREATEST(m.ag_stk - COALESCE(m.ag_stkl, 0), 0),
         'Baugruppe',
         'Material für ABK ' || m.ag_parentabk::text
  FROM auftg m
  WHERE m.ag_aknr IN (SELECT aknr FROM artikel)
    AND m.ag_astat = 'I'
    AND m.ag_done IS NOT TRUE AND m.ag_storno IS NOT TRUE
),
bedarf_kum AS (
  SELECT b.*,
         SUM(b.menge) OVER w - b.menge AS von,
         SUM(b.menge) OVER w           AS bis,
         COUNT(*)     OVER (PARTITION BY b.aknr) AS anz_bedarfe
  FROM bedarf b
  WHERE b.menge > 0 AND b.termin IS NOT NULL
  WINDOW w AS (PARTITION BY b.aknr ORDER BY b.termin, b.ag_id)
),
deckung AS (
  SELECT a.ab_ix, a.ab_ap_nr AS aknr, COALESCE(a.ab_st_uf1, 0) AS menge,
         (SELECT MIN(x.a2_at) FROM ab2 x WHERE x.a2_ab_ix = a.ab_ix AND x.a2_ende IS NOT TRUE) AS sort_start
  FROM abk a
  WHERE a.ab_ap_nr IN (SELECT aknr FROM artikel)
    AND a.ab_done IS NOT TRUE
),
deckung_kum AS (
  SELECT d.*,
         COALESCE(bs.menge, 0) + SUM(d.menge) OVER w - d.menge AS von,
         COALESCE(bs.menge, 0) + SUM(d.menge) OVER w           AS bis
  FROM deckung d
  LEFT JOIN bestand bs ON bs.aknr = d.aknr
  WINDOW w AS (PARTITION BY d.aknr ORDER BY d.sort_start NULLS LAST, d.ab_ix)
),
peg AS (
  SELECT dk.ab_ix,
         MIN(bk.termin)                                         AS bedarf_termin,
         (array_agg(bk.kunde  ORDER BY bk.termin, bk.ag_id))[1] AS bedarf_kunde,
         (array_agg(bk.quelle ORDER BY bk.termin, bk.ag_id))[1] AS bedarf_quelle,
         COUNT(*)                                               AS bedarf_anz,
         MAX(bk.termin)                                         AS bedarf_bis
  FROM deckung_kum dk
  JOIN bedarf_kum bk ON bk.aknr = dk.aknr AND bk.bis > dk.von AND bk.von < dk.bis
  GROUP BY dk.ab_ix
),
-- ---------------------------------------------------------------------
-- Materialzuteilung (ATP): alle offenen Materialpositionen der betroffenen
-- Artikel nach Bedarfsdatum; Zugänge = Lager (heute) + offene Bestellungen
-- (bestätigter Termin + Median-Verzug des Lieferanten). Jede Position bekommt
-- den Zugang, der ihren kumulierten Bedarf deckt; sonst „fehlt“ mit
-- Wiederbeschaffungszeit (Median Bestelldatum → Wareneingang, sonst 15 Tage).
-- ANNAHMEN: ld_stkl = gelieferte Menge; ld_done/ld_storno boolean.
-- ---------------------------------------------------------------------
mat_pos AS (
  SELECT m.ag_id, m.ag_parentabk::text AS ab_ix, m.ag_aknr AS aknr,
         GREATEST(m.ag_stk - COALESCE(m.ag_stkl, 0), 0) AS menge,
         m.ag_kdatum::date AS bedarf
  FROM auftg m
  WHERE m.ag_astat = 'I' AND m.ag_done IS NOT TRUE AND m.ag_storno IS NOT TRUE
    AND m.ag_aknr IN (SELECT m2.ag_aknr FROM auftg m2
                      WHERE m2.ag_astat = 'I' AND m2.ag_done IS NOT TRUE AND m2.ag_storno IS NOT TRUE
                        AND m2.ag_parentabk::text IN (SELECT ab_ix::text FROM auswahl))
),
mat_pos_kum AS (
  SELECT p.*, SUM(p.menge) OVER (PARTITION BY p.aknr ORDER BY p.bedarf NULLS LAST, p.ag_id) AS bis
  FROM mat_pos p WHERE p.menge > 0
),
lief_verzug AS (
  SELECT l.ld_kn,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY (w.w_zug_dat::date - l.ld_terml::date)) AS verzug_tage
  FROM ldsdok l JOIN wendat w ON w.w_lds_id = l.ld_id
  WHERE l.ld_code = 'E' AND l.ld_terml IS NOT NULL AND w.w_zug_dat >= now() - interval '12 months'
  GROUP BY l.ld_kn
),
art_wbz AS (
  SELECT l.ld_aknr AS aknr,
         percentile_cont(0.5) WITHIN GROUP (ORDER BY (w.w_zug_dat::date - l.ld_datum::date)) AS wbz
  FROM ldsdok l JOIN wendat w ON w.w_lds_id = l.ld_id
  WHERE l.ld_code = 'E' AND l.ld_aknr IN (SELECT aknr FROM mat_pos)
    AND w.w_zug_dat >= now() - interval '24 months'
  GROUP BY l.ld_aknr
),
zugang AS (
  SELECT x.aknr, current_date AS datum, x.menge, 'Lager' AS typ, 0 AS sortierung, 'Lager'::text AS info
  FROM (SELECT lg_aknr AS aknr, SUM(lg_anztot) AS menge FROM lag
        WHERE lg_aknr IN (SELECT aknr FROM mat_pos) GROUP BY lg_aknr) x
  WHERE x.menge > 0
  UNION ALL
  SELECT l.ld_aknr,
         GREATEST(current_date, COALESCE(l.ld_ltadatum, l.ld_terml)::date + COALESCE(round(v.verzug_tage)::int, 0)),
         GREATEST(l.ld_stk - COALESCE(l.ld_stkl, 0), 0),
         'Bestellung', 1,
         l.ld_kn::text || ' bestätigt ' || COALESCE(to_char(COALESCE(l.ld_ltadatum, l.ld_terml), 'DD.MM.'), '?')
           || CASE WHEN v.verzug_tage > 0 THEN ' + Ø ' || round(v.verzug_tage::numeric)::text || ' T Verzug' ELSE '' END
  FROM ldsdok l
  LEFT JOIN lief_verzug v ON v.ld_kn = l.ld_kn
  WHERE l.ld_aknr IN (SELECT aknr FROM mat_pos) AND l.ld_code = 'E'
    AND l.ld_done IS NOT TRUE AND l.ld_storno IS NOT TRUE
),
zugang_kum AS (
  SELECT z.*, SUM(z.menge) OVER (PARTITION BY z.aknr ORDER BY z.datum, z.sortierung) AS bis
  FROM zugang z WHERE z.menge > 0
),
mat_deckung AS (
  SELECT p.ag_id, p.ab_ix, p.aknr, p.menge, p.bedarf, p.bis AS bedarf_kum,
         zz.datum AS verfuegbar, COALESCE(zz.typ, 'fehlt') AS typ, zz.info, aw.wbz
  FROM mat_pos_kum p
  LEFT JOIN LATERAL (SELECT z.datum, z.typ, z.info FROM zugang_kum z
                     WHERE z.aknr = p.aknr AND z.bis >= p.bis ORDER BY z.bis LIMIT 1) zz ON true
  LEFT JOIN art_wbz aw ON aw.aknr = p.aknr
),
mat_abk AS (
  SELECT d.ab_ix,
         MAX(COALESCE(d.verfuegbar, current_date + COALESCE(round(d.wbz)::int, 15)))  AS mat_termin,
         CASE WHEN bool_or(d.typ = 'fehlt') THEN 'fehlt'
              WHEN bool_or(d.typ = 'Bestellung') THEN 'bestellt' ELSE 'lagernd' END AS mat_lage,
         string_agg(d.aknr::text || ' ' || round(d.menge::numeric, 2)::text || ': ' ||
           CASE d.typ WHEN 'Lager' THEN 'aus Lager'
                      WHEN 'Bestellung' THEN d.info || ' → ' || to_char(d.verfuegbar, 'DD.MM.')
                      ELSE 'nicht gedeckt, WBZ ~' || COALESCE(round(d.wbz::numeric)::text, '15') || ' T' END, ' | ') AS mat_detail
  FROM mat_deckung d
  WHERE d.ab_ix IN (SELECT ab_ix::text FROM auswahl)
  GROUP BY d.ab_ix
),
kommentar AS (
  SELECT rc.rc_dbrid,
         string_agg(concat_ws(': ', NULLIF(rc.rc_betreff, ''), NULLIF(rc.rc_text, '')), ' | ') AS txt
  FROM recnocomments rc
  WHERE rc.rc_dbrid IN (SELECT dbrid FROM auswahl)
  GROUP BY rc.rc_dbrid
),
basis AS (SELECT
  ks.ks_abt::text                                              AS ks,
  ks.ks_bks                                                    AS ks_name,
  o.ab_ix                                                      AS abk,
  o.a2_n                                                       AS ag,
  o.ab_ap_nr                                                   AS artikel,
  ar.ak_bez                                                    AS bezeichnung,
  GREATEST(o.ab_st_uf1 - COALESCE(s.gut, 0), 0)                AS rest_stk,
  CASE WHEN s.fert_begonnen THEN 0 ELSE o.tr_sek / 3600.0 END  AS ruest_h,
  GREATEST(o.ab_st_uf1 - COALESCE(s.gut, 0), 0) * o.stk_sek / 3600.0 AS fert_h,
  (s.ba_ix IS NOT NULL)                                        AS begonnen,
  to_char(o.a2_at, 'YYYY-MM-DD HH24:MI')                       AS plan_start,
  to_char(COALESCE(v.ag_ldatum, pg.bedarf_termin, ld.ld_terml), 'YYYY-MM-DD') AS liefertermin,
  (v.ag_id IS NOT NULL OR pg.ab_ix IS NOT NULL)                AS kundenbezug,
  CASE WHEN v.ag_id IS NOT NULL THEN 'direkt: Kundenauftrag'
       WHEN pg.ab_ix IS NOT NULL THEN 'über Artikel: ' || pg.bedarf_quelle::text
            || CASE WHEN pg.bedarf_anz > 1 THEN ' (+' || (pg.bedarf_anz - 1)::text || ' weitere bis ' || to_char(pg.bedarf_bis, 'DD.MM.YY') || ')' ELSE '' END
       ELSE 'kein offener Bedarf (Lagerfertigung)' END        AS bedarf_info,
  (v.ag_termv IS NOT NULL)                                     AS termin_verschoben,
  COALESCE(v.ag_lkn, pg.bedarf_kunde)                          AS kunde,
  COALESCE(nf.nf_anz, 0)                                       AS nf_anz,
  COALESCE(nf.nf_h, 0)                                         AS nf_h,
  COALESCE(nf.nf_tr_h, 0)                                      AS nf_tr_h,
  COALESCE(nf.nf_tage, 0)                                      AS nf_tage,
  vg.vorg                                                      AS vorgaenger_offen,
  COALESCE(vg.vorg_h, 0)                                       AS vorg_h,
  COALESCE(vg.vorg_tr_h, 0)                                    AS vorg_tr_h,
  COALESCE(vg.vorg_tage, 0)                                    AS vorg_tage,
  to_char(ma.mat_termin, 'YYYY-MM-DD')                         AS mat_termin,
  ma.mat_lage,
  ma.mat_detail,
  EXISTS (SELECT 1 FROM ab2 p WHERE p.a2_ab_ix = o.ab_ix AND p.a2_n < o.a2_n) AS hat_vorgaenger,
  COALESCE(mt.mat_offen, 0)                                    AS mat_offen,
  mt.mat_lagernd,
  mt.mat_txt,
  o.a2w_ncdone                                                 AS nc_fertig,
  to_jsonb(fa) ->> 'ab2_fav_param11'                           AS wkz_geprueft,
  to_jsonb(fa) ->> 'ab2_fav_param9'                            AS vorr_geprueft,
  concat_ws(' | ', NULLIF(o.a2_txt_intern, ''), km.txt)        AS kommentar,
  NULL::json AS personal
FROM ksv ks
LEFT JOIN auswahl o      ON o.ks = ks.ks_abt::text
LEFT JOIN stempel s      ON s.ba_ix = o.ab_ix AND s.ba_op = o.a2_n
LEFT JOIN nachfolger nf  ON nf.a2_id = o.a2_id
LEFT JOIN vorgaenger vg  ON vg.a2_id = o.a2_id
LEFT JOIN material mt    ON mt.ab_ix = o.ab_ix::text
LEFT JOIN mat_abk ma     ON ma.ab_ix = o.ab_ix::text
LEFT JOIN kommentar km   ON km.rc_dbrid = o.dbrid
LEFT JOIN trecnoparam.pivot__by__ab2_fav_allgemein__view fa ON fa.tbl_dbrid = o.dbrid
LEFT JOIN art ar         ON ar.ak_nr = o.ab_ap_nr
LEFT JOIN abk m          ON m.ab_ix = o.ab_mainabk
LEFT JOIN ldsdok ld      ON ld.ld_id = COALESCE(o.ab_ld_id, m.ab_ld_id)
LEFT JOIN auftg v        ON v.ag_id = ld.ld_ag_id AND v.ag_lkn NOT LIKE '#%'
LEFT JOIN peg pg         ON pg.ab_ix = o.ab_ix
WHERE ks.ks_abt::text IN (${Maschine:singlequote})
),
probleme AS (
  SELECT DISTINCT b.ks, b.abk, b.ag, b.artikel, p.prio, p.problem, p.detail
  FROM basis b
  CROSS JOIN LATERAL (VALUES
    (1, CASE WHEN b.kundenbezug AND b.liefertermin::date < current_date THEN 'Bedarfstermin überschritten' END,
        'Termin ' || b.liefertermin || ' · ' || COALESCE(b.bedarf_info, '')),
    (1, CASE WHEN b.mat_lage = 'fehlt' THEN 'Material fehlt (nicht gedeckt)' END, b.mat_detail),
    (2, CASE WHEN b.mat_lage = 'bestellt' AND b.liefertermin IS NOT NULL
              AND b.mat_termin::date > b.liefertermin::date - 3 THEN 'Material kommt zu spät für Bedarfstermin' END,
        b.mat_detail || ' · Bedarf ' || b.liefertermin),
    (2, CASE WHEN NOT b.begonnen AND b.plan_start IS NOT NULL AND b.plan_start::timestamp < now()
              AND (b.vorgaenger_offen IS NOT NULL OR b.mat_lage IN ('fehlt', 'bestellt'))
             THEN 'Planstart überschritten, AG nicht startbar' END,
        concat_ws(' · ', 'Planstart ' || b.plan_start, 'Vorgänger offen: ' || b.vorgaenger_offen, 'Material: ' || b.mat_lage)),
    (3, CASE WHEN NOT b.begonnen AND b.nc_fertig IS NOT TRUE AND b.plan_start IS NOT NULL
              AND b.plan_start::timestamp < now() + interval '2 days' THEN 'NC-Programm fehlt, Start < 2 Tage' END,
        'Planstart ' || b.plan_start)
  ) AS p(prio, problem, detail)
  WHERE b.abk IS NOT NULL AND p.problem IS NOT NULL
)
-- Alarm-Format: Textspalten = Labels, eine Zahlenspalte = Wert (siehe Handout)
SELECT ks, abk::text AS abk, ag::text AS ag, problem, 1 AS wert
FROM probleme;
