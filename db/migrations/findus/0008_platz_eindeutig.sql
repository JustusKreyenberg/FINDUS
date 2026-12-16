-- Ein Platz (T) je Maschine und Magazin ist höchstens einmal belegt (Regel_PlatzEindeutig, Regressionstest Einrichter Befund 2).
-- server.py prüft das schon beim Schreiben und meldet es verständlich; dieser Index ist die letzte Sicherung in der Datenbank,
-- auch für spätere Schreibwege (Übertragungsdienst, Skripte). Ausgenommen: abgebaute Werkzeuge, Werkzeuge ohne Platz
-- und Altbestand aus dem Import (daten.altbestand = true), weil Altdaten T = KPW-Nummer tragen können.
-- Liegen schon doppelt belegte Plätze in der Datenbank, wird der Index NICHT angelegt (nur Warnung, damit das automatische
-- Aktualisieren nicht abbricht). Die Datenqualität meldet sie als DQ26; server.py legt den Index beim nächsten Start an,
-- sobald sie bereinigt sind.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

DO $$
BEGIN
  IF EXISTS (
      SELECT 1
      FROM findus.dokument
      WHERE sammlung = 'exemplare' AND NOT geloescht AND (daten->>'ort') ~ '^[0-9]{3,6}$'
        AND COALESCE(daten->>'aktiv', 'true') <> 'false' AND COALESCE(daten->>'t', '') <> ''
        AND COALESCE(daten->>'altbestand', 'false') <> 'true'
      GROUP BY daten->>'ort', COALESCE(daten->>'magazin', '1'), daten->>'t'
      HAVING count(*) > 1) THEN
    RAISE WARNING 'Index exemplar_platz_eindeutig nicht angelegt: doppelt belegte Plätze vorhanden (Datenqualität DQ26)';
  ELSE
    CREATE UNIQUE INDEX IF NOT EXISTS exemplar_platz_eindeutig ON findus.dokument
      ((daten->>'ort'), (COALESCE(daten->>'magazin', '1')), (daten->>'t'))
      WHERE sammlung = 'exemplare' AND NOT geloescht AND (daten->>'ort') ~ '^[0-9]{3,6}$'
        AND COALESCE(daten->>'aktiv', 'true') <> 'false' AND COALESCE(daten->>'t', '') <> ''
        AND COALESCE(daten->>'altbestand', 'false') <> 'true';
  END IF;
END $$;

-- Übertragungszeilen je Status für Grafana: "vorbereitet" schreibt später der Übertragungsdienst in die Steuerung,
-- "altbestand" stammt aus dem Import und wird nie geschrieben (Befund 6).
CREATE OR REPLACE VIEW findus.v_uebertragung AS
SELECT d.id                                AS nr,
       NULLIF(d.daten->>'ts', '')::timestamptz AS zeit,
       d.daten->>'m'                       AS maschine,
       d.daten->>'kw'                      AS kpw,
       d.daten->>'art'                     AS art,
       d.daten->>'status'                  AS status,
       d.daten->'zeile'->>'T'              AS platz,
       d.daten->'zeile'->>'MAGAZIN'        AS magazin
FROM findus.dokument d
WHERE d.sammlung = 'uebertragungen' AND NOT d.geloescht;
