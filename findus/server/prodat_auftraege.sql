-- FINDUS: offene Arbeitsgänge aus Prodat für den Import (nur lesen, schreibt nichts in Prodat)
-- Ausführen in Grafana (Tabelle → Inspect → Data → Download CSV), pgAdmin oder DBeaver,
-- Ergebnis als CSV speichern und auf dem FINDUS-Rechner mit auftraege_laden.bat einlesen.
--
-- Bewusst NICHT enthalten: Artikelbezeichnung, Kunde.
-- Enthalten seit 16.12.2026 (Entscheidung Anwender): a2w_ncby = wer programmiert hat, damit der Einrichter weiß,
-- wen er bei Änderungswünschen anspricht. Nur in der FINDUS-Datenbank im Haus, keine Auswertung über Personen.
--
-- Alle Kostenstellen in Werk 2 (ksv.ks_bz beginnt mit 'Werk 2') und zusätzlich einzelne Testmaschinen anderer Werke
-- (Liste unten, seit 14.12.2026: Norderstedt 7246, 7247, 7248); ohne Fremdvergabe (KS 60, ks_ausw)
-- ohne gesperrte KS und ohne Kostenstellen 5xxx (Programmierung u. a.). Gefiltert wird in FINDUS (Bereich / Kostenstelle, später je Rolle).

SELECT
    a.ab_ix                                         AS abk,
    a2.a2_n                                         AS ag,
    a.ab_ap_nr                                      AS artikelnr,
    a.ab_st_uf1                                     AS menge,
    COALESCE(w.a2w_oks::text, a2.a2_ks::text)       AS kst,
    ks.ks_bks                                       AS kst_bez,
    ks.ks_bz                                        AS bereich,
    NULLIF(trim(ks.ks_kinematic_group::text), '')   AS kin_gruppe,   -- = Programmgruppe der NC-Nummer (AB …), 16.12.2026
    a2.a2_at                                        AS plan_start,
    a2.a2_et                                        AS plan_ende,
    NULLIF(trim(a2.a2_ncnr), '')                    AS nc,
    COALESCE(w.a2w_ncdone, false)                   AS nc_fertig,
    NULLIF(trim(w.a2w_ncby::text), '')              AS nc_von,
    a2.a2_prio                                      AS prio
FROM abk a
JOIN ab2 a2              ON a2.a2_ab_ix = a.ab_ix
LEFT JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
JOIN ksv ks              ON ks.ks_abt::text = COALESCE(w.a2w_oks::text, a2.a2_ks::text)
WHERE a.ab_done  IS NOT TRUE
  AND a2.a2_ende IS NOT TRUE
  AND (ks.ks_bz ILIKE 'Werk 2%'
       OR ks.ks_abt::text IN ('7246', '7247', '7248'))     -- Testmaschinen Norderstedt
  AND ks.ks_ausw  IS NOT TRUE
  AND ks.ks_abt::text <> '60'
  AND COALESCE(w.a2w_oks::text, a2.a2_ks::text) NOT LIKE '5%'        -- 5xxx (u. a. Programmierung 5001) ausgenommen
  AND ks.ks_sperr IS NOT TRUE
  AND (a2.a2_at IS NULL OR a2.a2_at < CURRENT_DATE + 42)              -- nächste 6 Wochen
ORDER BY a2.a2_at NULLS LAST, a.ab_ix, a2.a2_n;
