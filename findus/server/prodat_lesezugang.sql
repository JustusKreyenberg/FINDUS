-- FINDUS: lesender Zugang zu Prodat – für die IT (Prodat-Administrator).
-- Legt KEINE Tabellen oder Views in Prodat an, nur einen Datenbankbenutzer mit Leserechten auf einzelne Tabellen.
-- Als Superuser bzw. Eigentümer der Prodat-Datenbank ausführen. Platzhalter in ⟨…⟩ ersetzen.
--
-- Warum eine ausdrückliche Tabellenliste statt pg_read_all_data:
--   Prodat enthält Personal- und Kundendaten. FINDUS bekommt nur, was es braucht (DSGVO/BDSG, Datensparsamkeit).
--   Weitere Tabellen kommen bei Bedarf einzeln dazu (FINDUS meldet sie mit "prodat_test.bat").
-- Testphase: nur lesend (Ontologie Regel_BestandMaster). Schreibrechte (Lagerabgang lifsch, Gruppe
--   SYS.Lager-Haenel) kommen später in einem eigenen Schritt und nicht über diesen Benutzer.

-- 1. Benutzer (Passwort im Passwort-Manager ablegen, dem FINDUS-PC über PRODAT_DSN in der .env geben)
CREATE ROLE findus_lesen LOGIN PASSWORD '⟨NEUES-PASSWORT⟩' CONNECTION LIMIT 5;
ALTER ROLE findus_lesen SET default_transaction_read_only = on;   -- zweite Sicherung: schreiben ist abgeschaltet
ALTER ROLE findus_lesen SET statement_timeout = '60s';              -- eine verunglückte Abfrage bremst Prodat nicht aus

-- 2. Verbinden und Schema lesen
GRANT CONNECT ON DATABASE ⟨prodat-datenbank⟩ TO findus_lesen;
GRANT USAGE ON SCHEMA public TO findus_lesen;

-- 3. Tabellen, die FINDUS heute liest
GRANT SELECT ON
    abk,            -- Fertigungsaufträge (ABK)            prodat_auftraege.sql
    ab2,            -- Arbeitsgänge                        prodat_auftraege.sql
    ab2_wkstplan,   -- Arbeitsgang-Planung, NC fertig      prodat_auftraege.sql
    ksv,            -- Kostenstellen / Maschinen           prodat_auftraege.sql, prodat_maschinen.sql
    art,            -- Artikel, Hänel-Nr. ak_nrhl          prodat_haenel_nummern.sql
    lag             -- Lagerbestand                        prodat_haenel_nummern.sql
TO findus_lesen;

-- 4. Maschinendaten (prodat_maschinen.sql): Steuerung, Konfiguration. Die Netzwerk-Sicht enthält IP-Adressen;
--    FINDUS liest sie nur auf dem eigenen Server (nie an Claude oder in Projektdateien).
GRANT USAGE ON SCHEMA trecnoparam TO findus_lesen;
GRANT SELECT ON
    trecnoparam.pivot__by__ksv_maschineneigenschaften__view,
    trecnoparam.pivot__by__ksv_maschinenkonfiguration__view,
    trecnoparam.pivot__by__ksv_netzwerkeigenschaften__view,
    trecnoparam.pivot__by__ksv_spezifikationen__view
TO findus_lesen;

-- 5. pg_hba.conf auf dem Prodat-Server: nur dieser PC, nur dieser Benutzer, nur diese Datenbank
--      host  ⟨prodat-datenbank⟩  findus_lesen  ⟨IP-des-FINDUS-PCs⟩/32  scram-sha-256
--    danach:  SELECT pg_reload_conf();
--    Firewall: Port 5432 vom FINDUS-PC zum Prodat-Server freigeben.
--
-- 6. Auf dem FINDUS-PC in findus\server\.env eintragen und prüfen:
--      PRODAT_DSN=postgresql://findus_lesen:PASSWORT@⟨prodat-server⟩/⟨prodat-datenbank⟩
--      windows\prodat_test.bat   → alle Tabellen "lesen ok", "nur lesend: on", Anzahl offener Arbeitsgänge
--
-- Zurücknehmen:  REVOKE ALL ON ALL TABLES IN SCHEMA public, trecnoparam FROM findus_lesen;  DROP ROLE findus_lesen;
