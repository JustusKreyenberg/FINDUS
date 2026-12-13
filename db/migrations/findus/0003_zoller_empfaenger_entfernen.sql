-- Eigenständigen Zoller-Empfänger zurückbauen (Entscheidung 13.12.2026).
-- Die Zoller-Ist-Daten nimmt nur noch server.py an (Ordner --zoller-ein und REST …/toolMeasurementResult);
-- Messwerte stehen am Exemplar in findus.dokument (Sammlung exemplare), Rohdaten in findus.zoller_roh.
-- Die Tabellen aus 0002 werden nur gelöscht, wenn sie leer sind. Sonst bricht die Migration ab und nichts ändert sich.

DO $$
DECLARE
    n bigint := 0;
BEGIN
    IF to_regclass('findus.zoller_eingang') IS NOT NULL THEN
        SELECT (SELECT count(*) FROM findus.zoller_eingang)
             + (SELECT count(*) FROM findus.zoller_messung)
             + (SELECT count(*) FROM findus.messwert)
             + (SELECT count(*) FROM findus.exemplar)
          INTO n;
    END IF;
    IF n > 0 THEN
        RAISE EXCEPTION 'Tabellen des alten Zoller-Empfängers enthalten % Zeilen. Erst sichern bzw. übernehmen, dann erneut einspielen.', n;
    END IF;
END
$$;

DROP VIEW IF EXISTS findus.werkzeugpass;
DROP VIEW IF EXISTS findus.messung_offen;
DROP TABLE IF EXISTS findus.messwert;
DROP TABLE IF EXISTS findus.zoller_messung;
DROP TABLE IF EXISTS findus.zoller_eingang;
DROP TABLE IF EXISTS findus.exemplar;
