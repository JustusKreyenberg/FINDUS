-- FINDUS-Grundschema (PostgreSQL), entspricht DB.init() in findus/server/server.py.
-- Wiederholbar: passt auch auf eine Datenbank, die schon mit "server.py --init" angelegt wurde.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

CREATE SCHEMA IF NOT EXISTS findus;

-- Alle FINDUS-Daten als Dokumente je Sammlung (kpw, exemplare, auftraege, …)
CREATE TABLE IF NOT EXISTS findus.dokument(
    sammlung  text NOT NULL,
    id        text NOT NULL,
    daten     jsonb NOT NULL,
    version   integer NOT NULL DEFAULT 1,
    nr        bigint NOT NULL,                 -- fortlaufende Änderungsnummer für den Abgleich der Geräte
    geloescht boolean NOT NULL DEFAULT false,
    geaendert text NOT NULL,
    PRIMARY KEY (sammlung, id)
);
CREATE INDEX IF NOT EXISTS dokument_nr ON findus.dokument(nr);

-- Zähler (Änderungsnummer, Belegnummern, Zoller-SettingSheetId 9xxxxxxx)
CREATE TABLE IF NOT EXISTS findus.zaehler(
    name text PRIMARY KEY,
    wert bigint NOT NULL
);
INSERT INTO findus.zaehler(name, wert) VALUES ('nr', 0) ON CONFLICT (name) DO NOTHING;

-- Anmeldung (Passwort nur als Hash)
CREATE TABLE IF NOT EXISTS findus.benutzer(
    kuerzel text PRIMARY KEY,
    name    text NOT NULL,
    rolle   text NOT NULL,                     -- admin | werkzeugraum | maschine | lesen
    pw      text NOT NULL,
    aktiv   boolean NOT NULL DEFAULT true
);
CREATE TABLE IF NOT EXISTS findus.sitzung(
    token   text PRIMARY KEY,
    kuerzel text NOT NULL,
    bis     double precision NOT NULL
);

-- Zoller: jede eingegangene Ist-Daten-Datei roh (Nachvollziehbarkeit)
CREATE TABLE IF NOT EXISTS findus.zoller_roh(
    nr       bigserial PRIMARY KEY,
    eingang  text NOT NULL,
    inhalt   text NOT NULL,
    ergebnis text
);
-- Zoller: bereits gelesene Dateien aus dem Ordner (--zoller-ein)
CREATE TABLE IF NOT EXISTS findus.zoller_datei(
    name     text PRIMARY KEY,
    mtime    double precision NOT NULL,
    ergebnis text
);
