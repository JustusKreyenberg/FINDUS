-- Importläufe, Änderungsprotokoll je Lauf und Befunde der Datenqualitätsprüfung.
-- Entspricht DB.init() in findus/server/server.py (dort auch für SQLite). Logik: findus/server/datenqualitaet.py.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

-- Ein Lauf je Import (WinTool, Prodat-Aufträge, Verbrauchswerkzeuge …), auch Probeläufe
CREATE TABLE IF NOT EXISTS findus.importlauf(
    nr           bigserial PRIMARY KEY,
    quelle       text NOT NULL,                  -- wintool | prodat_auftraege | verbrauch | datei
    datei        text,                           -- nur Dateiname, kein Pfad
    start        text NOT NULL,                  -- ISO-Zeit (UTC)
    ende         text,
    status       text NOT NULL,                  -- laeuft | ok | probe | abgebrochen
    neu          integer NOT NULL DEFAULT 0,
    geaendert    integer NOT NULL DEFAULT 0,
    unveraendert integer NOT NULL DEFAULT 0,
    entfallen    integer NOT NULL DEFAULT 0,
    wieder_da    integer NOT NULL DEFAULT 0,
    abgelehnt    integer NOT NULL DEFAULT 0,
    meldung      text
);

-- Was ein Lauf geändert hat (bzw. im Probelauf ändern würde)
CREATE TABLE IF NOT EXISTS findus.importaenderung(
    lauf     bigint NOT NULL,
    sammlung text NOT NULL,
    id       text NOT NULL,
    art      text NOT NULL,                      -- neu | geaendert | entfallen | wieder_da | abgelehnt
    felder   jsonb,                              -- [{"feld": "...", "alt": ..., "neu": ...}] bzw. Grund der Ablehnung
    PRIMARY KEY (lauf, sammlung, id)
);
CREATE INDEX IF NOT EXISTS importaenderung_dok ON findus.importaenderung(sammlung, id);

-- Ergebnis der Regelprüfung: ein Befund je Regel und Datensatz. Erledigte bleiben zur Nachverfolgung stehen.
CREATE TABLE IF NOT EXISTS findus.befund(
    regel     text NOT NULL,                     -- DQ01 …
    sammlung  text NOT NULL,
    id        text NOT NULL,
    schwere   text NOT NULL,                     -- fehler | warnung | hinweis
    text      text NOT NULL,
    erstmals  text NOT NULL,
    zuletzt   text NOT NULL,
    erledigt  text,                              -- gesetzt, sobald die Prüfung den Befund nicht mehr findet
    PRIMARY KEY (regel, sammlung, id)
);
CREATE INDEX IF NOT EXISTS befund_offen ON findus.befund(regel) WHERE erledigt IS NULL;

-- Sichten für Grafana (nur lesend)
CREATE OR REPLACE VIEW findus.v_befund_offen AS
SELECT regel, sammlung, id, schwere, text,
       erstmals::timestamptz AS erstmals, zuletzt::timestamptz AS zuletzt,
       now() - erstmals::timestamptz AS offen_seit
FROM findus.befund
WHERE erledigt IS NULL;

CREATE OR REPLACE VIEW findus.v_befund_je_regel AS
SELECT regel, schwere, count(*) AS offen, min(erstmals::timestamptz) AS aeltester
FROM findus.befund
WHERE erledigt IS NULL
GROUP BY regel, schwere;

CREATE OR REPLACE VIEW findus.v_importlauf AS
SELECT nr, quelle, datei, start::timestamptz AS start, ende::timestamptz AS ende, status,
       neu, geaendert, unveraendert, entfallen, wieder_da, abgelehnt, meldung
FROM findus.importlauf;

-- Letzter erfolgreicher Lauf je Quelle (Alter der Daten)
CREATE OR REPLACE VIEW findus.v_import_stand AS
SELECT quelle, max(ende::timestamptz) AS letzter_lauf, now() - max(ende::timestamptz) AS alter
FROM findus.importlauf
WHERE status = 'ok'
GROUP BY quelle;
