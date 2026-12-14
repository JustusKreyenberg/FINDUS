-- FINDUS: Maschinendaten Werk 2 und Testmaschinen Norderstedt (7246, 7247, 7248) aus den Prodat-Kostenstellenparametern (nur lesen)
-- IP- und MAC-Adressen werden ausgeblendet (für Exporte/Chats). Der FINDUS-Server selbst
-- liest sie später ohne diese Maske direkt aus Prodat.
SELECT ks.ks_abt AS kst,
       ks.ks_bks AS bezeichnung,
       g.gruppe,
       e.key     AS parameter,
       CASE
         WHEN e.key ~* '(^|[._ ])(ip|mac)([._ ]|adr|adresse|address|$)'          THEN '(ausgeblendet)'
         WHEN e.value ~ '^\s*\d{1,3}(\.\d{1,3}){3}(\s*[:/]\s*\d+)?\s*$'          THEN '(ausgeblendet)'
         WHEN e.value ~* '^\s*[0-9a-f]{2}([:-][0-9a-f]{2}){5}\s*$'               THEN '(ausgeblendet)'
         ELSE e.value
       END AS wert
FROM ksv ks
CROSS JOIN LATERAL (VALUES
   ('spezifikationen',        (SELECT to_jsonb(v) FROM trecnoparam.pivot__by__ksv_spezifikationen__view v       WHERE v.tbl_dbrid = ks.dbrid)),
   ('netzwerk',               (SELECT to_jsonb(v) FROM trecnoparam.pivot__by__ksv_netzwerkeigenschaften__view v WHERE v.tbl_dbrid = ks.dbrid)),
   ('maschineneigenschaften', (SELECT to_jsonb(v) FROM trecnoparam.pivot__by__ksv_maschineneigenschaften__view v WHERE v.tbl_dbrid = ks.dbrid)),
   ('maschinenkonfiguration', (SELECT to_jsonb(v) FROM trecnoparam.pivot__by__ksv_maschinenkonfiguration__view v WHERE v.tbl_dbrid = ks.dbrid))
) AS g(gruppe, daten)
CROSS JOIN LATERAL jsonb_each_text(g.daten - 'tbl_dbrid') AS e
WHERE (ks.ks_bz ILIKE 'Werk 2%' OR ks.ks_abt::text IN ('7246', '7247', '7248'))   -- Testmaschinen Norderstedt
  AND ks.ks_sperr IS NOT TRUE
  AND ks.ks_abt::text NOT LIKE '5%'
  AND ks.ks_abt::text <> '60'
  AND e.value IS NOT NULL AND e.value NOT IN ('', 'false')
ORDER BY ks.ks_abt, g.gruppe, e.key;
