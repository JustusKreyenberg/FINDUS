-- Tabellen für den eigenständigen Zoller-Empfänger (findus/findus_zoller_empfaenger.py).
-- Übernommen aus findus/findus_zoller.sql (Stand 30.11.2026).

-- FINDUS: Empfang von Zoller-Messergebnissen (Ist-Daten)
-- Eigene Datenbank/Schema "findus" – NICHT in Prodat ausführen.
-- Wiederholbar (IF NOT EXISTS).

CREATE SCHEMA IF NOT EXISTS findus;

-- Physisches Exemplar = zusammengebautes Werkzeug mit Chip (aus dem FINDUS-Konzept)
CREATE TABLE IF NOT EXISTS findus.exemplar (
    uid             text PRIMARY KEY,               -- Neosid-Chip-UID, z. B. E0:04:01:5A:3C:21:7F:09
    kw_nr           text NOT NULL,                  -- Komplettwerkzeug (= Zoller ToolId)
    bezeichnung     text,
    zusammengebaut  timestamptz NOT NULL DEFAULT now(),
    zerlegt         timestamptz
);

-- Jede eingegangene Sendung vom Einstellgerät, roh und unverändert (Nachvollziehbarkeit)
CREATE TABLE IF NOT EXISTS findus.zoller_eingang (
    id              bigserial PRIMARY KEY,
    empfangen       timestamptz NOT NULL DEFAULT now(),
    geraet          text,                           -- settingDeviceId aus der URL
    datei           text,                           -- Ablage im Archiv-/Fehlerordner
    status          text NOT NULL,                  -- ok | teilweise | fehler
    meldung         text,
    roh_xml         text
);

-- Jede gemessene Schneide aus einer Sendung (auch ohne Chip-Zuordnung)
CREATE TABLE IF NOT EXISTS findus.zoller_messung (
    id                bigserial PRIMARY KEY,
    eingang_id        bigint NOT NULL REFERENCES findus.zoller_eingang(id),
    tool_id           text,                         -- Zoller ToolId (= KW)
    uid               text,                         -- aus LongComment, NULL = noch nicht zugeordnet
    schneide          int,                          -- Step/Position
    laenge_z          numeric,                      -- ZActual
    laenge_x          numeric,                      -- XActual
    radius            numeric,                      -- RadiusActual
    winkel1           numeric,                      -- Angle1Actual
    winkel2           numeric,                      -- Angle2Actual
    gemessen          boolean,                      -- MeasuredActual = 1
    messende          timestamptz,                  -- MeasureEndTime
    hinweis           text                          -- z. B. "Messzeit außerhalb Fenster"
);

-- Messhistorie am Exemplar (Werkzeugpass). Nie überschreiben, nur ergänzen.
CREATE TABLE IF NOT EXISTS findus.messwert (
    id              bigserial PRIMARY KEY,
    uid             text NOT NULL REFERENCES findus.exemplar(uid),
    ts              timestamptz NOT NULL DEFAULT now(),
    quelle          text NOT NULL,                  -- 'Zoller <Gerät>' | 'Steuerung #7158' | 'manuell'
    schneide        int NOT NULL DEFAULT 1,
    laenge_z        numeric, laenge_x numeric, radius numeric,
    winkel1         numeric, winkel2 numeric,
    verschleiss_z   numeric, verschleiss_x numeric,
    standzeit_min   numeric,
    zoller_messung_id bigint REFERENCES findus.zoller_messung(id),
    erfasst_von     text
);
CREATE INDEX IF NOT EXISTS messwert_uid_ts ON findus.messwert (uid, ts DESC);

-- Messungen, die noch keinem Exemplar zugeordnet sind (für eine Maske „Messung zuordnen“)
CREATE OR REPLACE VIEW findus.messung_offen AS
SELECT m.*, e.empfangen, e.geraet
FROM findus.zoller_messung m
JOIN findus.zoller_eingang e ON e.id = m.eingang_id
WHERE m.gemessen AND NOT EXISTS (SELECT 1 FROM findus.messwert w WHERE w.zoller_messung_id = m.id);

-- Aktueller Werkzeugpass je Exemplar und Schneide (für Grafana)
CREATE OR REPLACE VIEW findus.werkzeugpass AS
SELECT DISTINCT ON (w.uid, w.schneide)
       x.uid, x.kw_nr, x.bezeichnung, w.schneide, w.ts AS letzte_messung, w.quelle,
       w.laenge_z, w.laenge_x, w.radius, w.verschleiss_z, w.verschleiss_x
FROM findus.exemplar x
JOIN findus.messwert w ON w.uid = x.uid
WHERE x.zerlegt IS NULL
ORDER BY w.uid, w.schneide, w.ts DESC;
