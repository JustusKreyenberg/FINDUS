-- UMBAU: Feldnamen nach der Konvention (Regel_Feldbenennung, Verzeichnis in ontologie/quelle.py), 17.12.2026.
-- Benennt Spalten der Tabellen um und legt alle Grafana-Sichten mit einheitlichen Namen neu an.
--
-- Diese Migration ERGÄNZT NICHT NUR, sie benennt um. Deshalb steht „umbau“ im Dateinamen: Scheitert das Einspielen
-- danach (Server antwortet nicht), spielt das automatische Aktualisieren nicht nur den alten Programmstand, sondern
-- auch die Sicherung von unmittelbar vor der Migration zurück (aktualisieren.sh / windows_betrieb.py, db/sicherung_einspielen.py).
-- Alle Schritte prüfen, ob sie schon gemacht sind: server.py stellt alte Datenbanken beim Start genauso um
-- (DB.UMBENENNUNG), die Migration findet dann nichts mehr zu tun.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

-- 1. Sichten weg (sie hängen an den alten Spaltennamen und bekommen selbst neue Spalten)
DROP VIEW IF EXISTS findus.v_werkzeugkosten_je_abk, findus.v_werkzeugkosten, findus.v_preis,
                    findus.v_einsatz_je_kpw, findus.v_einsatz, findus.v_rueckmeldung,
                    findus.v_aufnahme_zyklen_je_typ, findus.v_aufnahme_zyklen,
                    findus.v_ersatzanforderung_je_kpw, findus.v_ersatzanforderung, findus.v_uebertragung,
                    findus.v_befund_offen, findus.v_befund_je_regel, findus.v_importlauf, findus.v_import_stand CASCADE;

-- 2. Spalten umbenennen (nur wo die alte Spalte noch da ist)
DO $$
DECLARE
  u text[];
  umbenennen text[][] := ARRAY[
    ['dokument', 'geloescht', 'ist_geloescht'],
    ['dokument', 'geaendert', 'geaendert_am'],
    ['benutzer', 'pw', 'passwort_hash'],
    ['benutzer', 'aktiv', 'ist_aktiv'],
    ['sitzung', 'kuerzel', 'benutzer_kuerzel'],
    ['sitzung', 'bis', 'gueltig_bis_unix'],
    ['zoller_roh', 'eingang', 'eingegangen_am'],
    ['zoller_datei', 'name', 'datei'],
    ['zoller_datei', 'mtime', 'geaendert_unix'],
    ['importlauf', 'start', 'beginn_am'],
    ['importlauf', 'ende', 'ende_am'],
    ['importlauf', 'neu', 'anzahl_neu'],
    ['importlauf', 'geaendert', 'anzahl_geaendert'],
    ['importlauf', 'unveraendert', 'anzahl_unveraendert'],
    ['importlauf', 'entfallen', 'anzahl_entfallen'],
    ['importlauf', 'wieder_da', 'anzahl_wieder_da'],
    ['importlauf', 'abgelehnt', 'anzahl_abgelehnt'],
    ['importaenderung', 'lauf', 'importlauf_nr'],
    ['importaenderung', 'id', 'dokument_id'],
    ['importaenderung', 'art', 'aenderungsart'],
    ['befund', 'id', 'dokument_id'],
    ['befund', 'erstmals', 'erstmals_am'],
    ['befund', 'zuletzt', 'zuletzt_am'],
    ['befund', 'erledigt', 'erledigt_am'],
    ['schema_version', 'eingespielt', 'eingespielt_am']];
BEGIN
  FOREACH u SLICE 1 IN ARRAY umbenennen LOOP
    IF EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'findus' AND table_name = u[1] AND column_name = u[2])
       AND NOT EXISTS (SELECT 1 FROM information_schema.columns WHERE table_schema = 'findus' AND table_name = u[1] AND column_name = u[3]) THEN
      EXECUTE format('ALTER TABLE findus.%I RENAME COLUMN %I TO %I', u[1], u[2], u[3]);
    END IF;
  END LOOP;
END $$;

-- 3. Sichten neu. Namen: Zeitpunkte *_am (timestamptz), Dauer *_dauer (interval), Ja/Nein ist_*/hat_*, Zählungen anzahl_*,
--    Mittelwerte mittel_*, Einheit als Endung (_min, _mm, _prozent, _eur, _stueck). Kennung des Gegenstands: <gegenstand>_id/_nr.

-- Datenqualität (vorher 0004)
CREATE VIEW findus.v_befund_offen AS
SELECT regel, sammlung, dokument_id, schwere, text,
       erstmals_am::timestamptz AS erstmals_am, zuletzt_am::timestamptz AS zuletzt_am,
       now() - erstmals_am::timestamptz AS offen_dauer
FROM findus.befund
WHERE erledigt_am IS NULL;

CREATE VIEW findus.v_befund_je_regel AS
SELECT regel, schwere, count(*) AS anzahl_offen, min(erstmals_am::timestamptz) AS aeltester_befund_am
FROM findus.befund
WHERE erledigt_am IS NULL
GROUP BY regel, schwere;

CREATE VIEW findus.v_importlauf AS
SELECT nr AS importlauf_nr, quelle, datei, beginn_am::timestamptz AS beginn_am, ende_am::timestamptz AS ende_am, status,
       anzahl_neu, anzahl_geaendert, anzahl_unveraendert, anzahl_entfallen, anzahl_wieder_da, anzahl_abgelehnt, meldung
FROM findus.importlauf;

-- Letzter erfolgreicher Lauf je Quelle (Alter der Daten)
CREATE VIEW findus.v_import_stand AS
SELECT quelle, max(ende_am::timestamptz) AS letzter_lauf_am, now() - max(ende_am::timestamptz) AS alter_dauer
FROM findus.importlauf
WHERE status = 'ok'
GROUP BY quelle;

-- Controlling (vorher 0005)
CREATE VIEW findus.v_rueckmeldung AS
SELECT d.id                                                         AS rueckmeldung_id,
       d.daten->>'abk'                                              AS abk,
       d.daten->>'ag'                                               AS ag,
       d.daten->>'kst'                                              AS kst,
       ((d.daten->>'anf')::timestamp AT TIME ZONE 'Europe/Berlin')  AS beginn_am,
       ((d.daten->>'ende')::timestamp AT TIME ZONE 'Europe/Berlin') AS ende_am,
       COALESCE((d.daten->>'stk')::numeric, 0)                      AS stueck,
       COALESCE((d.daten->>'auss')::numeric, 0)                     AS ausschuss_stueck,
       COALESCE((d.daten->>'ruest')::boolean, false)                AS ist_ruesten
FROM findus.dokument d
WHERE d.sammlung = 'rueckmeldungen' AND NOT d.ist_geloescht;

-- Einsätze mit Dauer, Standzeitverbrauch und Stückzahl.
-- Stück = Gutmenge der Rückmeldungen, die während des Einsatzes enden: auf dieselbe ABK/AG,
-- oder – wenn der Einsatz keinen Auftragsbezug hat – auf dieselbe Kostenstelle (= Maschine).
CREATE VIEW findus.v_einsatz AS
WITH e AS (
    SELECT d.id                                             AS einsatz_id,
           d.daten->>'uid'                                  AS uid,
           d.daten->>'kw'                                   AS kpw_nr,
           d.daten->>'m'                                    AS maschine_nr,
           d.daten->>'t'                                    AS platz,
           d.daten->>'abk'                                  AS abk,
           d.daten->>'ag'                                   AS ag,
           (d.daten->>'von')::timestamptz                   AS beginn_am,
           NULLIF(d.daten->>'bis', '')::timestamptz         AS ende_am,
           (d.daten->>'st_von')::numeric                    AS reststandzeit_beginn_prozent,
           (d.daten->>'st_bis')::numeric                    AS reststandzeit_ende_prozent,
           (d.daten->>'standzeit_soll_min')::numeric        AS standzeit_soll_min,
           (d.daten->>'vz')::numeric                        AS verschleiss_laenge_mm,
           (d.daten->>'vx')::numeric                        AS verschleiss_radius_mm,
           d.daten->>'zustand'                              AS zustand,
           d.daten->>'ziel'                                 AS ziel,
           COALESCE((d.daten->>'altbestand')::boolean, false) AS ist_altbestand
    FROM findus.dokument d
    WHERE d.sammlung = 'einsaetze' AND NOT d.ist_geloescht
)
SELECT e.*,
       e.ende_am IS NULL                                                    AS ist_offen,
       round(extract(epoch FROM COALESCE(e.ende_am, now()) - e.beginn_am) / 60) AS dauer_min,
       e.reststandzeit_beginn_prozent - e.reststandzeit_ende_prozent       AS standzeit_verbrauch_prozent,
       COALESCE(r.stueck, 0)                                                AS stueck,
       COALESCE(r.ausschuss, 0)                                             AS ausschuss_stueck,
       COALESCE(r.n, 0)                                                     AS anzahl_rueckmeldungen
FROM e
LEFT JOIN LATERAL (
    SELECT sum(r.stueck) AS stueck, sum(r.ausschuss_stueck) AS ausschuss, count(*) AS n
    FROM findus.v_rueckmeldung r
    WHERE NOT r.ist_ruesten
      AND r.ende_am >= e.beginn_am AND r.ende_am < COALESCE(e.ende_am, now())
      AND CASE WHEN e.abk IS NOT NULL THEN r.abk = e.abk AND (e.ag IS NULL OR r.ag = e.ag)
               ELSE r.kst = e.maschine_nr END
) r ON true;

-- Je KPW: wie lange und wie viele Teile hält ein Werkzeug (nur abgeschlossene Einsätze, ohne Altbestand aus dem Import)
CREATE VIEW findus.v_einsatz_je_kpw AS
SELECT kpw_nr,
       count(*)                                         AS anzahl_einsaetze,
       round(avg(dauer_min))                            AS mittel_dauer_min,
       round(avg(NULLIF(stueck, 0)), 1)                 AS mittel_stueck,
       round(avg(standzeit_verbrauch_prozent), 1)       AS mittel_standzeit_verbrauch_prozent,
       round(avg(standzeit_soll_min))                   AS mittel_standzeit_soll_min,
       count(*) FILTER (WHERE zustand IN ('verschlissen', 'beschaedigt')) AS anzahl_verschlissen_oder_beschaedigt,
       max(ende_am)                                     AS letzter_einsatz_am
FROM findus.v_einsatz
WHERE NOT ist_offen AND NOT ist_altbestand
GROUP BY kpw_nr;

-- Preise der Werkzeugartikel
CREATE VIEW findus.v_preis AS
SELECT d.id                                AS artikel_nr,
       (d.daten->>'preis')::numeric        AS preis_eur,
       NULLIF(d.daten->>'datum', '')::date AS preis_am,
       d.daten->>'lieferant'               AS lieferant
FROM findus.dokument d
WHERE d.sammlung = 'preise' AND NOT d.ist_geloescht;

-- Werkzeugkosten aus den Entnahmen (Lagerbelege) × letzter Preis.
-- Testphase: Belege sind nur „vorbereitet“, Prodat führt den echten Lagerabgang. preis_eur IS NULL = Preis fehlt.
CREATE VIEW findus.v_werkzeugkosten AS
SELECT b.daten->>'kennung'                                   AS beleg_nr,
       (b.daten->>'ts')::timestamptz                         AS gebucht_am,
       NULLIF(b.daten->>'kst', '')                           AS kst,
       NULLIF(b.daten->>'abk', '')                           AS abk,
       b.daten->>'status'                                    AS status,
       COALESCE(p->>'prodat', p->>'art')                     AS artikel_nr,
       (p->>'menge')::numeric                                AS menge,
       pr.preis_eur,
       (p->>'menge')::numeric * pr.preis_eur                 AS kosten_eur
FROM findus.dokument b
CROSS JOIN LATERAL jsonb_array_elements(COALESCE(b.daten->'pos', '[]'::jsonb)) p
LEFT JOIN findus.v_preis pr ON pr.artikel_nr = COALESCE(p->>'prodat', p->>'art')
WHERE b.sammlung = 'lagerbelege' AND NOT b.ist_geloescht
  AND COALESCE(b.daten->>'richtung', '-') = '-';

-- Werkzeugkosten je Auftrag und Teil (Stück aus den Prodat-Rückmeldungen der ABK)
CREATE VIEW findus.v_werkzeugkosten_je_abk AS
SELECT k.abk,
       sum(k.kosten_eur)                                     AS werkzeugkosten_eur,
       count(*) FILTER (WHERE k.preis_eur IS NULL)           AS anzahl_positionen_ohne_preis,
       s.stueck,
       round(sum(k.kosten_eur) / NULLIF(s.stueck, 0), 4)     AS werkzeugkosten_je_stueck_eur
FROM findus.v_werkzeugkosten k
LEFT JOIN (SELECT abk, sum(stueck) AS stueck FROM findus.v_rueckmeldung WHERE NOT ist_ruesten GROUP BY abk) s
       ON s.abk = k.abk
WHERE k.abk IS NOT NULL
GROUP BY k.abk, s.stueck;

-- Spannzyklen je Aufnahme (vorher 0006)
CREATE VIEW findus.v_aufnahme_zyklen AS
SELECT d.id                                                        AS uid,
       d.daten->>'bez'                                             AS bezeichnung,
       d.daten->>'typ'                                             AS typ,
       NULLIF(d.daten->>'inv', '')                                 AS inventar_nr,
       COALESCE((d.daten->'zyklen'->>'aufbau')::int, 0)            AS anzahl_aufbauten,
       COALESCE((d.daten->'zyklen'->>'abbau')::int, 0)             AS anzahl_abbauten,
       COALESCE((d.daten->'zyklen'->>'aufbau')::int, 0)
         + COALESCE((d.daten->'zyklen'->>'abbau')::int, 0)         AS anzahl_waermezyklen,
       COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0)      AS anzahl_aufbauten_seit_wartung,
       NULLIF(d.daten->>'wartung_alle', '')::int                   AS wartung_alle_aufbauten,
       CASE WHEN NULLIF(d.daten->>'wartung_alle', '')::int > 0 THEN
            CASE WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= (d.daten->>'wartung_alle')::int THEN 'fällig'
                 WHEN COALESCE((d.daten->'zyklen'->>'seit_wartung')::int, 0) >= 0.9 * (d.daten->>'wartung_alle')::int THEN 'bald'
                 ELSE 'ok' END
       END                                                         AS wartung_status,
       NULLIF(d.daten->'zyklen'->>'letzter_aufbau', '')::timestamptz AS letzter_aufbau_am,
       NULLIF(d.daten->'zyklen'->>'letzte_wartung', '')::timestamptz AS letzte_wartung_am,
       COALESCE((d.daten->'zyklen'->>'nachgezaehlt')::boolean, false) AS ist_nachgezaehlt
FROM findus.dokument d
WHERE d.sammlung = 'aufnahmen' AND NOT d.ist_geloescht
  AND COALESCE(d.daten->>'aktiv', 'true') <> 'false';

-- Je Art der Aufnahme: Verteilung der Zyklen (wie schnell verschleißen welche Futter)
CREATE VIEW findus.v_aufnahme_zyklen_je_typ AS
SELECT bezeichnung, typ,
       count(*)                                         AS anzahl_aufnahmen,
       sum(anzahl_aufbauten)                            AS summe_aufbauten,
       round(avg(anzahl_aufbauten), 1)                  AS mittel_aufbauten,
       max(anzahl_aufbauten)                            AS hoechste_aufbauten,
       count(*) FILTER (WHERE wartung_status = 'fällig') AS anzahl_wartung_faellig
FROM findus.v_aufnahme_zyklen
GROUP BY bezeichnung, typ;

-- Ersatzanforderungen (vorher 0007)
CREATE VIEW findus.v_ersatzanforderung AS
SELECT d.id                                                          AS anforderung_nr,
       d.daten->>'status'                                            AS status,
       d.daten->>'kw'                                                AS kpw_nr,
       d.daten->>'m'                                                 AS maschine_nr,
       NULLIF(d.daten->>'t', '')                                     AS platz,
       NULLIF(d.daten->>'abk', '')                                   AS abk,
       NULLIF(d.daten->>'ag', '')                                    AS ag,
       d.daten->>'grund'                                             AS grund,
       COALESCE((d.daten->>'steht')::boolean, false)                 AS ist_stillstand,
       NULLIF(d.daten->>'standmenge', '')::int                       AS standmenge_stueck,
       d.daten->'loesung'->>'art'                                    AS loesungsart,
       NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz    AS angefordert_am,
       NULLIF(d.daten->'zeiten'->>'uebernommen', '')::timestamptz    AS uebernommen_am,
       NULLIF(d.daten->'zeiten'->>'bereit', '')::timestamptz         AS bereit_am,
       NULLIF(d.daten->'zeiten'->>'erledigt', '')::timestamptz       AS erledigt_am,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'uebernommen', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS dauer_bis_uebernommen_min,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'bereit', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS dauer_bis_bereit_min,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'erledigt', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS dauer_bis_eingebaut_min
FROM findus.dokument d
WHERE d.sammlung = 'anforderungen' AND NOT d.ist_geloescht;

-- Je KPW und Grund: wie oft und wie schnell (Grundlage für Standzeit, Beipack und Werkzeugwahl)
CREATE VIEW findus.v_ersatzanforderung_je_kpw AS
SELECT kpw_nr, grund,
       count(*)                                         AS anzahl_anforderungen,
       count(*) FILTER (WHERE ist_stillstand)           AS anzahl_mit_stillstand,
       round(avg(standmenge_stueck), 0)                 AS mittel_standmenge_stueck,
       round(avg(dauer_bis_eingebaut_min), 1)           AS mittel_dauer_bis_eingebaut_min,
       max(angefordert_am)                              AS zuletzt_am
FROM findus.v_ersatzanforderung
WHERE status <> 'storniert'
GROUP BY kpw_nr, grund;

-- Zeilen für die Werkzeugtabelle der Steuerung (vorher 0008): "vorbereitet" schreibt später der Übertragungsdienst,
-- "altbestand" stammt aus dem Import und wird nie geschrieben.
CREATE VIEW findus.v_uebertragung AS
SELECT d.id                                    AS uebertragung_id,
       NULLIF(d.daten->>'ts', '')::timestamptz AS angelegt_am,
       d.daten->>'m'                           AS maschine_nr,
       d.daten->>'kw'                          AS kpw_nr,
       d.daten->>'art'                         AS vorgang,
       d.daten->>'status'                      AS status,
       d.daten->'zeile'->>'T'                  AS platz,
       d.daten->'zeile'->>'MAGAZIN'            AS magazin
FROM findus.dokument d
WHERE d.sammlung = 'uebertragungen' AND NOT d.ist_geloescht;
