-- Ort getrennt: Maschinennummer und Lagerort/Rüstkiste (additiv, `ort` bleibt unverändert stehen).
-- Neue Dokumentfelder (Sammlungen exemplare und kisten):
--   maschine_nr  nur wenn der Ort eine Maschinennummer ist (3 bis 6 Ziffern, wie server.ist_maschine)
--   lagerort_id  sonst der Lagerort oder die Rüstkiste; leer bei "zerlegt" und ohne Ort
-- Rückfall: die beiden Felder aus den Dokumenten entfernen; kein Leser verlässt sich schon darauf.
-- Der Server führt die Felder bei jedem Schreiben selbst nach (server.ort_trennen).

UPDATE findus.dokument
   SET daten = daten || jsonb_build_object('maschine_nr', daten->>'ort')
 WHERE sammlung IN ('exemplare', 'kisten')
   AND NOT ist_geloescht
   AND daten->>'ort' ~ '^[0-9]{3,6}$';

UPDATE findus.dokument
   SET daten = daten || jsonb_build_object('lagerort_id', daten->>'ort')
 WHERE sammlung IN ('exemplare', 'kisten')
   AND NOT ist_geloescht
   AND COALESCE(daten->>'ort', '') <> ''
   AND daten->>'ort' <> 'zerlegt'
   AND daten->>'ort' !~ '^[0-9]{3,6}$';
