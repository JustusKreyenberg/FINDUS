-- FINDUS: BDE-Rückmeldungen (Stückzahlen) aus Prodat für die Einsätze der Werkzeuge (nur lesen, schreibt nichts in Prodat)
-- Ausführen wie prodat_auftraege.sql (Grafana → Inspect → Data → Download CSV, pgAdmin oder DBeaver),
-- CSV in <Daten>\eingang\rueckmeldungen\ legen – FINDUS liest sie beim nächsten Importlauf ein.
--
-- Wozu: Stückzahl je Einsatz = Gutmenge der Rückmeldungen auf dieselbe ABK/AG (sonst dieselbe Kostenstelle),
-- die während des Einsatzes enden (Sicht findus.v_einsatz in Migration 0005).
--
-- Bewusst NICHT enthalten: ba_minr, insert_by, modified_by, ba_txt (Personenbezug, DSGVO/BDSG).
-- Zeitfenster: letzte 90 Tage. Ältere Rückmeldungen bleiben in FINDUS stehen (Quelle ist nicht vollständig).

SELECT
    b.ba_id                                         AS id,
    b.ba_ix                                         AS abk,
    b.ba_op                                         AS ag,
    b.ba_ks::text                                   AS kst,
    b.ba_anf                                        AS anf,
    b.ba_end                                        AS ende,
    COALESCE(b.ba_stk, 0)                           AS stk,
    COALESCE(b.ba_auss, 0)                          AS auss,
    COALESCE(b.ba_ruest, false)                     AS ruest,
    COALESCE(b.ba_ende, false)                      AS ag_fertig,
    b.ba_efftime                                    AS efftime_h
FROM bdea b
JOIN ksv ks ON ks.ks_abt::text = b.ba_ks::text
WHERE ks.ks_bz ILIKE 'Werk 2%'
  AND ks.ks_ausw IS NOT TRUE
  AND b.ba_end IS NOT NULL
  AND b.ba_end >= CURRENT_DATE - 90
ORDER BY b.ba_end;
