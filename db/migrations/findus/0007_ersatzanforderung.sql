-- Ersatzanforderungen (Bruch, vorzeitiger Verschleiß) für Werkzeugraum und Controlling.
-- Die Anforderungen führt server.py / ersatz.py in findus.dokument (sammlung 'anforderungen'); keine neuen Tabellen.
-- Ohne Personenbezug (DSGVO/BDSG): nur KPW, Maschine, Auftrag, Grund und Zeiten.
-- Eigene Datenbank "findus" – NICHT in Prodat ausführen.

CREATE OR REPLACE VIEW findus.v_ersatzanforderung AS
SELECT d.id                                                          AS nr,
       d.daten->>'status'                                            AS status,
       d.daten->>'kw'                                                AS kpw,
       d.daten->>'m'                                                 AS maschine,
       NULLIF(d.daten->>'t', '')                                     AS platz,
       NULLIF(d.daten->>'abk', '')                                   AS abk,
       NULLIF(d.daten->>'ag', '')                                    AS ag,
       d.daten->>'grund'                                             AS grund,
       COALESCE((d.daten->>'steht')::boolean, false)                 AS maschine_steht,
       NULLIF(d.daten->>'standmenge', '')::int                       AS standmenge,
       d.daten->'loesung'->>'art'                                    AS loesung,
       NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz    AS angefordert,
       NULLIF(d.daten->'zeiten'->>'uebernommen', '')::timestamptz    AS uebernommen,
       NULLIF(d.daten->'zeiten'->>'bereit', '')::timestamptz         AS bereit,
       NULLIF(d.daten->'zeiten'->>'erledigt', '')::timestamptz       AS erledigt,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'uebernommen', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS min_bis_uebernommen,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'bereit', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS min_bis_bereit,
       round(extract(epoch FROM (NULLIF(d.daten->'zeiten'->>'erledigt', '')::timestamptz
                                 - NULLIF(d.daten->'zeiten'->>'angefordert', '')::timestamptz)) / 60.0, 1) AS min_bis_eingebaut
FROM findus.dokument d
WHERE d.sammlung = 'anforderungen' AND NOT d.geloescht;

-- Je KPW und Grund: wie oft und wie schnell (Grundlage für Standzeit, Beipack und Werkzeugwahl)
CREATE OR REPLACE VIEW findus.v_ersatzanforderung_je_kpw AS
SELECT kpw, grund,
       count(*)                                         AS anzahl,
       count(*) FILTER (WHERE maschine_steht)           AS davon_maschine_stand,
       round(avg(standmenge), 0)                        AS standmenge_avg,
       round(avg(min_bis_eingebaut), 1)                 AS min_bis_eingebaut_avg,
       max(angefordert)                                 AS zuletzt
FROM findus.v_ersatzanforderung
WHERE status <> 'storniert'
GROUP BY kpw, grund;
