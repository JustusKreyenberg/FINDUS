-- FINDUS: harmonisierte Hänel-Artikelnummer (art.ak_nrhl) für alle Artikel am Lagerort HU | WKZ (nur lesend)
-- Ergebnis als Excel/CSV mit dem Namen "Haenel_Artikelnummern.xlsx" (oder .csv) in den Findus-Ordner legen,
-- dann verbrauch_import.py erneut laufen lassen.
SELECT a.ak_nr, a.ak_nrhl
FROM art a
WHERE coalesce(a.ak_nrhl, '') <> ''
  AND EXISTS (SELECT 1 FROM lag l WHERE l.lg_aknr = a.ak_nr AND l.lg_ort = 'HU | WKZ')
ORDER BY a.ak_nr;
