-- FINDUS: Preise der Werkzeugartikel aus Prodat (nur lesen, schreibt nichts in Prodat)
-- Ausführen wie prodat_auftraege.sql, CSV in <Daten>\eingang\preise\ legen.
--
-- Preis = Einkaufspreis (ld_ep) der letzten Einzelbestellung (ld_code 'E', nicht storniert) je Artikel,
-- nur für Artikel mit Bestand am Werkzeuglager 'HU | WKZ' oder einem Lagerabgang dort in den letzten 2 Jahren.
-- Annahme (beim ersten Lauf prüfen): ld_ep ist der Preis je Mengeneinheit des Artikels, ohne Preiseinheit/Rabatt.
-- Lieferant (ld_kn) wird mitgeliefert, damit Controlling Hersteller/Lieferanten vergleichen kann; keine Personen.

WITH werkzeugartikel AS (
    SELECT lg_aknr AS ak_nr FROM lag WHERE lg_ort = 'HU | WKZ'
    UNION
    SELECT l_aknr FROM lifsch WHERE l_lgort = 'HU | WKZ' AND l_ldat >= CURRENT_DATE - 730
)
SELECT DISTINCT ON (b.ld_aknr)
    b.ld_aknr                                       AS art,
    b.ld_ep                                         AS preis,
    b.ld_datum                                      AS datum,
    b.ld_kn                                         AS lieferant,
    b.ld_id                                         AS bestellung
FROM ldsdok b
JOIN werkzeugartikel w ON w.ak_nr = b.ld_aknr
WHERE b.ld_code = 'E'
  AND b.ld_storno IS NOT TRUE
  AND b.ld_ep IS NOT NULL
  AND b.ld_ep > 0
ORDER BY b.ld_aknr, b.ld_datum DESC, b.ld_id DESC;
