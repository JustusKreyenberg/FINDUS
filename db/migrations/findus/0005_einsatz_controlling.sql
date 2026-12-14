-- Einsätze der Werkzeugexemplare und Controlling-Sichten für Grafana (nur lesend, keine neuen Tabellen).
-- Die Daten liegen als Dokumente in findus.dokument:
--   einsaetze       ein Einsatz je Aufenthalt eines Exemplars auf einer Maschine (öffnet/schließt server.py)
--   rueckmeldungen  BDE-Rückmeldungen aus Prodat (prodat_rueckmeldungen.sql), ohne Personenfelder
--   preise          letzter Einkaufspreis je Werkzeugartikel aus Prodat (prodat_preise.sql)
--   lagerbelege     Entnahmen von Verbrauchswerkzeugen (FINDUS-00001 …)
-- Auswertungen nur über Werkzeuge, Aufträge und Kostenstellen – nie je Person (DSGVO/BDSG).
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

CREATE INDEX IF NOT EXISTS dokument_sammlung ON findus.dokument(sammlung) WHERE NOT geloescht;

-- Rückmeldungen (Prodat-Zeiten sind Ortszeit ohne Zone)
CREATE OR REPLACE VIEW findus.v_rueckmeldung AS
SELECT d.id,
       d.daten->>'abk'                                              AS abk,
       d.daten->>'ag'                                               AS ag,
       d.daten->>'kst'                                              AS kst,
       ((d.daten->>'anf')::timestamp AT TIME ZONE 'Europe/Berlin')  AS anf,
       ((d.daten->>'ende')::timestamp AT TIME ZONE 'Europe/Berlin') AS ende,
       COALESCE((d.daten->>'stk')::numeric, 0)                      AS stk,
       COALESCE((d.daten->>'auss')::numeric, 0)                     AS auss,
       COALESCE((d.daten->>'ruest')::boolean, false)                AS ruest
FROM findus.dokument d
WHERE d.sammlung = 'rueckmeldungen' AND NOT d.geloescht;

-- Einsätze mit Dauer, Standzeitverbrauch und Stückzahl.
-- Stück = Gutmenge der Rückmeldungen, die während des Einsatzes enden: auf dieselbe ABK/AG,
-- oder – wenn der Einsatz keinen Auftragsbezug hat – auf dieselbe Kostenstelle (= Maschine).
CREATE OR REPLACE VIEW findus.v_einsatz AS
WITH e AS (
    SELECT d.id,
           d.daten->>'uid'                                  AS uid,
           d.daten->>'kw'                                   AS kpw,
           d.daten->>'m'                                    AS maschine,
           d.daten->>'t'                                    AS t,
           d.daten->>'abk'                                  AS abk,
           d.daten->>'ag'                                   AS ag,
           (d.daten->>'von')::timestamptz                   AS von,
           NULLIF(d.daten->>'bis', '')::timestamptz         AS bis,
           (d.daten->>'st_von')::numeric                    AS standzeit_von_pct,
           (d.daten->>'st_bis')::numeric                    AS standzeit_bis_pct,
           (d.daten->>'standzeit_soll_min')::numeric        AS standzeit_soll_min,
           (d.daten->>'vz')::numeric                        AS verschleiss_l,
           (d.daten->>'vx')::numeric                        AS verschleiss_r,
           d.daten->>'zustand'                              AS zustand,
           d.daten->>'ziel'                                 AS ziel
    FROM findus.dokument d
    WHERE d.sammlung = 'einsaetze' AND NOT d.geloescht
)
SELECT e.*,
       e.bis IS NULL                                                        AS offen,
       round(extract(epoch FROM COALESCE(e.bis, now()) - e.von) / 60)       AS dauer_min,
       e.standzeit_von_pct - e.standzeit_bis_pct                            AS standzeit_verbrauch_pct,
       COALESCE(r.stk, 0)                                                   AS stueck,
       COALESCE(r.auss, 0)                                                  AS ausschuss,
       COALESCE(r.n, 0)                                                     AS rueckmeldungen
FROM e
LEFT JOIN LATERAL (
    SELECT sum(r.stk) AS stk, sum(r.auss) AS auss, count(*) AS n
    FROM findus.v_rueckmeldung r
    WHERE NOT r.ruest
      AND r.ende >= e.von AND r.ende < COALESCE(e.bis, now())
      AND CASE WHEN e.abk IS NOT NULL THEN r.abk = e.abk AND (e.ag IS NULL OR r.ag = e.ag)
               ELSE r.kst = e.maschine END
) r ON true;

-- Je KPW: wie lange und wie viele Teile hält ein Werkzeug (nur abgeschlossene Einsätze)
CREATE OR REPLACE VIEW findus.v_einsatz_je_kpw AS
SELECT kpw,
       count(*)                                         AS einsaetze,
       round(avg(dauer_min))                            AS dauer_min_avg,
       round(avg(NULLIF(stueck, 0)), 1)                 AS stueck_avg,
       round(avg(standzeit_verbrauch_pct), 1)           AS standzeit_verbrauch_pct_avg,
       round(avg(standzeit_soll_min))                   AS standzeit_soll_min_avg,
       count(*) FILTER (WHERE zustand IN ('verschlissen', 'beschaedigt')) AS verschlissen_oder_beschaedigt,
       max(bis)                                         AS letzter_einsatz
FROM findus.v_einsatz
WHERE NOT offen
GROUP BY kpw;

-- Preise der Werkzeugartikel
CREATE OR REPLACE VIEW findus.v_preis AS
SELECT d.id                                AS art,
       (d.daten->>'preis')::numeric        AS preis,
       NULLIF(d.daten->>'datum', '')::date AS datum,
       d.daten->>'lieferant'               AS lieferant
FROM findus.dokument d
WHERE d.sammlung = 'preise' AND NOT d.geloescht;

-- Werkzeugkosten aus den Entnahmen (Lagerbelege) × letzter Preis.
-- Testphase: Belege sind nur „vorbereitet“, Prodat führt den echten Lagerabgang. preis IS NULL = Preis fehlt.
CREATE OR REPLACE VIEW findus.v_werkzeugkosten AS
SELECT b.daten->>'kennung'                                   AS beleg,
       (b.daten->>'ts')::timestamptz                         AS zeit,
       NULLIF(b.daten->>'kst', '')                           AS kst,
       NULLIF(b.daten->>'abk', '')                           AS abk,
       b.daten->>'status'                                    AS status,
       COALESCE(p->>'prodat', p->>'art')                     AS art,
       (p->>'menge')::numeric                                AS menge,
       pr.preis,
       (p->>'menge')::numeric * pr.preis                     AS kosten
FROM findus.dokument b
CROSS JOIN LATERAL jsonb_array_elements(COALESCE(b.daten->'pos', '[]'::jsonb)) p
LEFT JOIN findus.v_preis pr ON pr.art = COALESCE(p->>'prodat', p->>'art')
WHERE b.sammlung = 'lagerbelege' AND NOT b.geloescht
  AND COALESCE(b.daten->>'richtung', '-') = '-';

-- Werkzeugkosten je Auftrag und Teil (Stück aus den Prodat-Rückmeldungen der ABK)
CREATE OR REPLACE VIEW findus.v_werkzeugkosten_je_abk AS
SELECT k.abk,
       sum(k.kosten)                                         AS werkzeugkosten,
       count(*) FILTER (WHERE k.preis IS NULL)               AS positionen_ohne_preis,
       s.stueck,
       round(sum(k.kosten) / NULLIF(s.stueck, 0), 4)         AS werkzeugkosten_je_teil
FROM findus.v_werkzeugkosten k
LEFT JOIN (SELECT abk, sum(stk) AS stueck FROM findus.v_rueckmeldung WHERE NOT ruest GROUP BY abk) s
       ON s.abk = k.abk
WHERE k.abk IS NOT NULL
GROUP BY k.abk, s.stueck;
