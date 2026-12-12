-- LUNA-Grundschema (eigene Datenbank "luna"). Übernommen aus export/luna_schema.sql (Stand 04.12.2026).

-- ============================================================================
-- LUNA – Stammdaten-Datenbank (Stufe 0)
-- Eigenständige PostgreSQL-DB, UNABHÄNGIG von Prodat.
-- Hält Artikel- und Kundenstammdaten für die Proforma-/Ausfuhr-Erzeugung.
-- Später (Stufe 1+) kann Prodat die Pflege ablösen; die Tabellen bleiben.
-- Aufsetzen:  psql -d luna -f luna_schema.sql
-- ============================================================================

CREATE SCHEMA IF NOT EXISTS luna;

-- ----------------------------------------------------------------------------
-- Kunden (Waren-/Rechnungsempfänger)
-- kunden_nr/lieferanten_nr stehen auf der Proforma, NICHT in der Ausfuhr-XML
-- → beim XML-Import bleiben sie leer und werden manuell ergänzt.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS luna.kunde (
    kunden_nr        text PRIMARY KEY,          -- z. B. 31584 (von der Proforma)
    name             text NOT NULL,
    strasse          text,
    plz              text,
    ort              text,
    land             text,                      -- Klartext (SCHWEIZ)
    land_code        char(2),                   -- ISO (CH)
    lieferanten_nr   text,                      -- unsere Nr. beim Kunden
    eori             text,
    incoterm         text,                      -- Vorgabe je Kunde (optional)
    incoterm_ort     text,
    zahlung          text,                      -- Zahlungsbedingung (optional)
    notiz            text,
    quelle           text,                      -- Herkunft des Datensatzes
    geaendert_am     timestamptz NOT NULL DEFAULT now()
);

-- Hilfs-Eindeutigkeit für den XML-Import (ohne Kunden-Nr): Name + Land
CREATE UNIQUE INDEX IF NOT EXISTS kunde_name_land_uix
    ON luna.kunde (lower(name), land_code);

-- ----------------------------------------------------------------------------
-- Artikel
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS luna.artikel (
    artikel_nr       text PRIMARY KEY,          -- z. B. 49221010-1
    bezeichnung      text NOT NULL,
    zeichnung        text,                      -- Zg-Nr
    zg_index         text,
    warennummer      char(8),                   -- 8-stellige KN (90211090)
    ursprung         char(2) DEFAULT 'DE',      -- nichtpräferenzieller Ursprung
    gewicht_stk_kg   numeric(12,4),             -- Netto kg/Stk (für XML netMass); ggf. nachpflegen
    einheit          text DEFAULT 'Stk',
    material         text,                      -- z. B. Titan
    xml_zusatz       text,                      -- Klammertext der descriptionOfGoods
    dual_use         boolean DEFAULT false,     -- false → "Insofern kein DUAL-USE"
    praef_ursprung   char(2),                   -- präferenzieller Ursprung (LLE-Ausbau)
    notiz            text,                      -- u. a. Original-Warentext aus der XML
    quelle           text,
    geaendert_am     timestamptz NOT NULL DEFAULT now()
);

-- Warennummer-Plausibilität (8 Ziffern), leer erlaubt
ALTER TABLE luna.artikel
    DROP CONSTRAINT IF EXISTS artikel_wn_chk;
ALTER TABLE luna.artikel
    ADD CONSTRAINT artikel_wn_chk
    CHECK (warennummer IS NULL OR warennummer ~ '^[0-9]{8}$');

-- ----------------------------------------------------------------------------
-- Import-Protokoll
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS luna.import_log (
    id               bigserial PRIMARY KEY,
    datei            text,
    eingelesen_am    timestamptz NOT NULL DEFAULT now(),
    kunden_neu       int DEFAULT 0,
    kunden_akt       int DEFAULT 0,
    artikel_neu      int DEFAULT 0,
    artikel_akt      int DEFAULT 0,
    hinweise         text
);

-- auto-geaendert_am bei UPDATE
CREATE OR REPLACE FUNCTION luna.touch() RETURNS trigger AS $$
BEGIN NEW.geaendert_am := now(); RETURN NEW; END; $$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS kunde_touch ON luna.kunde;
CREATE TRIGGER kunde_touch BEFORE UPDATE ON luna.kunde
    FOR EACH ROW EXECUTE FUNCTION luna.touch();
DROP TRIGGER IF EXISTS artikel_touch ON luna.artikel;
CREATE TRIGGER artikel_touch BEFORE UPDATE ON luna.artikel
    FOR EACH ROW EXECUTE FUNCTION luna.touch();
