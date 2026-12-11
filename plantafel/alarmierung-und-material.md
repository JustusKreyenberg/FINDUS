# Plantafel: Material, Startbedingungen und Push-Alarme (Stand 26.11.2026, v5)

## Ziel
Management by Exception: Nicht suchen, sondern gepusht werden (Teams), wenn etwas nicht läuft oder Probleme verursacht.

## Materialzuteilung (ATP) – in `plantafel_daten.sql`
- **Bedarfe:** alle offenen Materialpositionen (`auftg`, `ag_astat = 'I'`) der betroffenen Artikel – auch anderer ABKs – sortiert nach Bedarfsdatum `ag_kdatum`, kumuliert.
- **Zugänge:** Lagerbestand `SUM(lag.lg_anztot)` ab heute, dann offene Bestellungen `ldsdok` (`ld_code = 'E'`, offen `ld_stk − ld_stkl`) zum Termin `COALESCE(ld_ltadatum, ld_terml)` + Median-Verzug des Lieferanten (`ld_kn`, `wendat.w_zug_dat − ld_terml`, 12 Monate).
- **Zuteilung:** Jede Position bekommt den Zugang, der ihren kumulierten Bedarf deckt. Nicht gedeckt → „fehlt“, Termin = heute + Wiederbeschaffungszeit (Median `ld_datum → w_zug_dat` je Artikel, 24 Monate, sonst 15 Tage).
- Je ABK: `mat_lage` (lagernd / bestellt / fehlt), `mat_termin`, `mat_detail`.
- Status M: grün abgebucht/Vorgänger erledigt · blau lagernd + zugeteilt · gelb bestellt · rot fehlt · grau Vorgänger offen.
- ANNAHMEN: `ld_stkl` = gelieferte Menge, `ld_done`/`ld_storno` boolean, `ak_bes` ist „Bestellt“ (nicht verwendet).

## Frühester Start in der Simulation
- Offene Vorgänger: heute + (Rest-Stunden der Vorgänger + Transport) ÷ 7,5 h + Fremdvergabe-/Transporttage, in Arbeitstagen.
- Material bestellt/fehlt: Materialtermin 06:00.
- Ist der nächste AG noch nicht startbar, zieht die Maschine den nächsten startbaren vor („vorgezogen“). Gibt es keinen → violetter Strich „wartet auf Material/Vorgänger“.
- Abschaltbar: `CFG.materialStart`.

## Testmaschine 7044
- Einzelmaschine, mehr kleine Aufträge. Rüsten nur Frühschicht durch **1004** (`CFG.festeSchicht`). Spätschicht nur Mitbetreuung (bedienen, nicht rüsten), als Pseudo-Bediener `Spät-Mitbetreuung 7044` mit halber Kapazität (`CFG.mitbetreuung`, cap 0,5).
- Dashboard `plantafel_test_7044.json` (uid `plantafel-test-7044`): Problemliste, Plantafel, Rohdaten je AG, Materialzuteilung je Position, Zugänge, Vorgabezeit-Check.
- Hinweis EMCO: 7232, 7159, 7158 fertigen dauerhaft Artikel 49221010-1 (Bedarfszuordnung über den Artikel relevant).

## Problemregeln (serverseitig, alarmfähig) – `alarm_probleme.sql`
| Prio | Problem | Regel |
|---|---|---|
| 1 | Bedarfstermin überschritten | Kundenbezug und Bedarfstermin < heute |
| 1 | Material fehlt (nicht gedeckt) | `mat_lage = 'fehlt'` |
| 2 | Material kommt zu spät für Bedarfstermin | bestellt und Materialtermin > Bedarfstermin − 3 Tage |
| 2 | Planstart überschritten, AG nicht startbar | Prodat-Planstart < jetzt, nicht begonnen, Vorgänger offen oder Material bestellt/fehlt |
| 3 | NC-Programm fehlt, Start < 2 Tage | `a2w_ncdone` nicht gesetzt, Planstart < jetzt + 2 Tage |

Simulationsbasierte Probleme (Personalmangel, mannloser Stillstand, simuliertes Ende nach Termin) laufen nur im Browser und sind deshalb noch nicht alarmfähig → später Python-Dienst auf dem Webserver, der die Simulation nachts/stündlich rechnet und pusht.

## Alarm einrichten (Muster aus Handout)
1. Alert rule → Datasource `aea9klmchyl1cf`, Code-Modus, Format Table, Abfrage `alarm_probleme.sql` (Variablen ersetzen: `${Maschine:singlequote}` → z. B. `'7044'`, `${Horizont:raw}` → `8`, Kommentarzeile mit übrigen Variablen löschen).
2. Labels = Textspalten (ks, abk, ag, problem), Wert = `wert`. Expression Threshold IS ABOVE 0. Auswertung 15 min, Pending 0, No data → Normal.
3. Contact Point Microsoft Teams (bestehender Workflow-Webhook). Notification Policy Group by `ks, abk, ag, problem`, Repeat 24 h.
