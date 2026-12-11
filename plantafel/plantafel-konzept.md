# Plantafel – Konzept & Stand (26.11.2026)

## Ziel
Eigene Plantafel als Ersatz für die PRODAT-Plantafel: bessere Engpasssteuerung, Liefertermintreue, Hinterfragen der eingestellten Kapazitäten, mannlose Laufzeit je Auftrag (Nachtschicht nur mannlos). Kapazität automatisch aus der Anwesenheit der Bediener statt manuell über die Kopfkapazität.

## Stand
- Grafana-Dashboard `plantafel_dashboard.json` (Entwurf v4): Business-Text-Panel mit Simulation im afterRender-JS, dazu ein Vorgabezeit-Check-Panel. Läuft mit Echtdaten (26.11.2026).
- Maschinen Start: Kopfkostenstelle **EMCO** („Kapa-Überwachung HU Drehen“, Normkapa 334,08 h) mit 7194, 7193 (HT 65 Powermill, je 91 h), 7232 (HT 65 Powermill Big Bore, 91 h), 7072 (Twin 65 RG II, 40 h, Material bis Ø 65), 7158 (HT 65-1000 Duoturn, 91 h), 7159 (HT 65-1000 Duoturn, 72 h). 7193/7194 Portal links, 7232 Portal rechts.
- Schichtmodell: Früh Mo–Fr 06:00–14:30, Spät Mo–Do 14:00–23:45. Sonst mannlos (Nächte Mo–Do, Fr 14:30 – Mo 06:00, Feiertage SH). 30 min Überlappung = Schichtübergabe.
- Wochenende ist kein Regelbetrieb, nur **Sonderschicht zum Defizitabbau**. Berücksichtigt, wenn in `mitpln` eingetragen, oder als Szenario über die Variable „Sonderschicht Sa“ (alle Bediener Früh an den nächsten n Samstagen).
- Rahmen: keine neuen Tabellen/Views in Prodat. Läuft vorerst in Grafana, später eigene Web-App (Webserver noch nicht verfügbar).

## Logik (übernommen von PRODAT)
- Ampel: rot = Ende (inkl. Nachfolge-AG + Transport) nach Bedarfstermin; gelb = Puffer < 3 AT; grau = kein offener Bedarf (Lagerfertigung → Lückenfüller); unterstrichen = Termin verschoben (`ag_termv`).
- „Fett“ = bereit: Vorgänger-AG erledigt bzw. ohne Vorgänger: Material abgebucht.
- Transportmatrix (PRODAT-Standard): 15 min / 4 h intern, intern→extern 2 Tage, extern→intern 1 Tag, extern→extern 3 Tage. Zuordnung 15 min vs. 4 h noch unklar.
- In PRODAT bedeutet „i“ = Kommentar vorhanden, Zahl = Stunden des Auftrags in dieser KW bzw. im Verzug. „Verzug“ = nicht abgearbeitete Zeit in der Vergangenheit (Rückstand).

## Bedarfszuordnung über den Artikel (v4)
- Befund 26.11.2026: Teile hängen fast nie über `ab_parentabk` an Baugruppen (nur 116492 → 116490). Typisch ist Fertigung auf internen Auftrag ohne feste Verknüpfung, z. B. Artikel 49221010-1: 270 offene Kundenauftragspositionen, 40 offene ABKs à 500 Stk, keine Materialbedarfe anderer ABKs. Direkte Kundenaufträge (z. B. 116790/116791 Eppendorf, Status E) bleiben direkt verknüpft.
- Je Artikel:
  - **Bedarfe:** offene Kundenauftragspositionen (`ag_lkn` nicht `#`, ohne Rahmen `ag_astat = 'R'`, Termin `ag_ldatum` bzw. `ag_kdatum`, Menge `ag_stk − ag_stkl`) und Materialpositionen anderer ABKs (`ag_astat = 'I'`, Termin `ag_kdatum`).
  - **Deckung:** Lagerbestand (`SUM(lag.lg_anztot)`) zuerst, dann offene ABKs nach geplantem Start (`MIN(a2_at)` der offenen AG).
  - Kumulierte Mengen zeitlich zuordnen. Jede ABK übernimmt den frühesten Bedarf, den sie deckt (Termin + Kunde). Ohne Bedarf = Lagerfertigung.
- Angezeigt als „Bedarfstermin“ mit Quelle („über Artikel: Kundenauftrag PA1 (+2 weitere bis …)“).
- Noch nicht umgesetzt: echte Rekursion über Baugruppen-Stufen (Bedarfstermin einer Materialposition aus dem Termin der verbrauchenden ABK minus deren Rest-DLZ), Meldebestand als Sicherheitsbedarf, Zuordnungsreihenfolge nach simuliertem statt geplantem Ende.

## Personal
- Reihenfolge je MA und Tag:
  1. `mitpln`-Eintrag mit Abwesenheit (Urlaub, Krank, Karenz, „o. Sollz“, Schule …) → abwesend.
  2. `mitpln`-Eintrag mit expliziter Schicht (z. B. Sonderschicht) → diese Schicht.
  3. Wöchentliche Wechselschicht (`CFG.wechselschicht`): **1208 und 1699** wechseln wöchentlich Früh/Spät. Referenz: KW 48/2026 (ab 23.11.) hat **1699 Früh**, 1208 Spät (bestätigt 26.11.2026).
  4. Sonst Standardplan `llv.ll_standplan_mo…so` → Name aus `tplan`.
- **Vertretungsregel:** Fehlt der Spät-MA der Wechselschicht (Urlaub/Krank lt. `mitpln`), springt **1908** von Früh in die Spätschicht.
- **Freitag:** Wer in der Woche Spätschicht hat, ist freitags nicht da (planmäßig frei, zählt nicht als Abwesenheit).
- Rüsten bindet einen Bediener voll (mit Faktor), Bedienen anteilig (gemessenes Bedienverhältnis je Maschine, Ø 2,3). Bei Mangel bekommt der Auftrag mit dem frühesten Bedarfstermin zuerst einen Bediener; unbesetzte Maschinen laufen nur mannlos.
- Fähigkeiten (Stand 26.11.2026, Zuschlüsselung bisher über Personalzeit):
  - 1908: rüsten alle EMCOs (7159, 7158, 7194, 7193, 7232), bedienen EMCOs + 7072, Faktor 1,0. Springer Spätschicht.
  - 1208: rüsten + bedienen alle Maschinen inkl. 7072, Faktor 1,5. Wechselschicht.
  - 1591: rüsten + bedienen alle Maschinen inkl. 7072, Faktor 1,5.
  - 1699: reine Bedienung (EMCOs + 7072). Wechselschicht.
- Anzeige nur als Anzahl je Schicht, keine Namen. Auslastung je MA-Nr. nur per Schalter (`zeigeBedienerTabelle`), vorher mit dem Betriebsrat klären.

## Auswertung BDE (12 Monate, Stand 26.11.2026)
Spalte `bdea.ba_efftime_calc_by_stk = true` = Buchung nach Stückzeit (Mehrmaschinenbedienung, efftime = Menge × `ba_stk_time`). Echte Uhrzeit = `ba_end − ba_anf`.

| KS | Art | anwesend h | gebucht h | soll h | soll/gebucht | soll/anwesend | Maschinen parallel |
|---|---|---|---|---|---|---|---|
| 7072 | Stückzeit | 746 | 586 | 548 | 0,93 | 0,73 | 2,06 |
| 7072 | Uhrzeit | 592 | 592 | 457 | 0,77 | 0,77 | 1,76 |
| 7158 | Stückzeit | 832 | 884 | 861 | 0,97 | 1,03 | 2,27 |
| 7158 | Uhrzeit | 710 | 710 | 652 | 0,92 | 0,92 | 2,10 |
| 7159 | Stückzeit | 1047 | 1230 | 1203 | 0,98 | 1,15 | 2,56 |
| 7159 | Uhrzeit | 594 | 594 | 650 | 1,09 | 1,09 | 2,23 |
| 7193 | Stückzeit | 983 | 982 | 856 | 0,87 | 0,87 | 2,44 |
| 7193 | Uhrzeit | 261 | 261 | 228 | 0,87 | 0,87 | 2,35 |
| 7194 | Stückzeit | 1227 | 1289 | 1130 | 0,88 | 0,92 | 2,39 |
| 7194 | Uhrzeit | 484 | 484 | 434 | 0,90 | 0,90 | 2,21 |
| 7232 | Stückzeit | 792 | 848 | 805 | 0,95 | 1,02 | 2,60 |
| 7232 | Uhrzeit | 342 | 342 | 364 | 1,06 | 1,06 | 1,82 |

Erkenntnisse:
- Mehrmaschinenbedienung ist der Normalfall (Ø 1,8–2,6 Maschinen je Bediener), auch bei Uhrzeit-Buchungen. Übernommen als `CFG.bedienverhaeltnis` je Maschine.
- Leistungsgrad je Maschine (soll ÷ anwesend, beide Arten): 7072 0,75 · 7158 0,98 · 7159 1,13 · 7193 0,87 · 7194 0,91 · 7232 1,03. In der Plantafel aktiv, Werte > 1 auf 1,0 begrenzt (enthalten vermutlich mannlose Teile).
- Hinweis auf mannlose Produktion: Bei Stückzeit-Buchung ist gebucht > anwesend bei 7159 (+183 h), 7194 (+62 h), 7232 (+56 h), 7158 (+52 h).
- Die gebuchte Stückzeit (`ba_stk_time`) liegt 2–13 % über der Vorgabe.
- 7072 (Twin) ist mit 0,75 deutlich unter Vorgabe → Vorgabezeiten bzw. Stillstände prüfen.
- 7193 montags früh auffällig schlecht (0,76): Anlaufprobleme nach dem Wochenende? Prüfen.

## Erster Echtlauf (26.11.2026, 14 Tage, v3.4)
- 45 offene AG: 16 kritisch, 2 knapp, 2 im Plan, 25 grau (ohne Kundenbezug), 11 bereit.
- Mannlos genutzt 175 von 1026 h, Stillstand mannlos 851 h (Reichweite 8 h), Personalmangel 59 h.
- 7193, 7194, 7232: Vorrat > 6 Wochen (Engpass). 7072 fast durchgehend rot.
- Die 25 grauen sind (Stichprobe 116764/65/69/70) Fertigung für Kundenabrufe ohne feste Verknüpfung → mit v4 über den Artikel zugeordnet.

## Ausbauplan (Vorschlag 26.11.2026, Reihenfolge = Priorität)
1. **Baugruppen / Bedarfszuordnung**: Artikel-Zuordnung umgesetzt (v4). Offen: Rekursion über Stufen, Meldebestand, kritischer Pfad („Montage X hängt an Drehteil Y“).
2. **Materialverfügbarkeit nach Bedarfstermin**: freien Bestand nach echtem Bedarfstermin zuteilen; offene Bestellungen mit `ld_ltadatum` + Median-Verzug des Lieferanten (`wendat` vs. `ld_terml`); unbestellt mit Wiederbeschaffungszeit; frühester Materialtermin als Startbedingung.
3. **Unsicherheit statt fester Werte**: Reichweite mannlos und Ist/Soll-Faktor als Verteilungen (P20/P50/P80) je Maschine × Artikel(-familie); Monte-Carlo → Termin-Wahrscheinlichkeit je Auftrag. Beste Quelle: ValueFacturing.
4. **Vorschläge zur Liefertermintreue**: Optimierer probiert Maßnahmen durch und zeigt die besten mit Effekt und Aufwand (Reihenfolge am Engpass, Rüstfamilien, Verlagern, Los teilen, Sonderschicht, „Nachtfutter“ vor Nacht/Wochenende, Material beschleunigen, Termin neu bestätigen).
5. **Weitere Aggregationen**: Liegezeiten zwischen AG, Rüstfolge-Matrix, Termintreue-Historie je Kunde/Artikel, QAB-Nacharbeit als Puffer, Störungen je Maschine (`maschausf`).
- **Architektur:** Punkte 1–2 in Grafana. Ab 3–5 kleiner Python-Dienst auf dem künftigen Webserver mit eigener PostgreSQL (liest nachts nur lesend aus Prodat). Keine neuen Tabellen in Prodat. Basis für den NDA-konformen Lesezugriff.

## Modellierung (Bewertung)
- SARIMA nur als Plausibilitätscheck auf Wochenebene.
- Stattdessen Regressionsmodell für den Faktor Ist/Soll je AG (Erstfertigung `ab_erstfert`, Maschine, Artikelfamilie/Werkstoff, Losgröße, Rüstfolge, Rüster, Wochentag/Schicht) mit Streuung, direkt in der Simulation. Buchungsart über `ba_efftime_calc_by_stk` unterscheiden.
- Mannlose Zeit: Referenz Maschinenlaufzeiten (ValueFacturing).

## Bestätigt
- Materialpositionen einer ABK = `auftg` mit `ag_astat = 'I'`, `ag_parentabk` = ABK; `ag_stkl` = geliefert, `ag_done` = geschlossen (Test ABK 115298).
- Material wird auf die ABK gebucht. Kommissioniert wird es im Säge- bzw. Bereitstellungs-AG. Einen eigenen Logistikstatus gibt es nicht.
- `ab_parentabk`/`ab_mainabk` sind bei EMCO-Teilen praktisch nie gesetzt (Haupt-ABK = eigene ABK).
- Plantafel-Kommentare („i“) = `recnocomments` über `rc_dbrid = ab2.dbrid`, Kategorie „Plantafel“. Text steht in `rc_betreff` (Test ABK 110692).
- Urlaubsplantafel liegt in Prodat. `tplan` enthält Tagespläne; Anfang/Ende in `tplan` sind keine Schichtzeiten.
- `mitpln`-Spalten: mpl_id, mpl_formonth, mpl_date, mpl_minr, mpl_tpl_name, mpl_feiertag, mpl_min, mpl_saldo, mpl_buch, mpl_absaldo, mpl_vhz, mpl_freigabe, mpl_max.
- `bdea`-Spalten: ba_id, ba_minr, ba_anf, ba_end, ba_anf_rund, ba_end_rund, ba_ix, ba_op, ba_o2k_id, ba_stk, ba_stk_time, ba_auss, ba_asg_id, ba_ks (varchar), ba_aus_id, ba_in_rckmeld, ba_ende, ba_ruest, ba_pausenab, ba_efftime, ba_txt, ba_resttime, dbrid, insert_by, insert_date, modified_by, modified_date, ba_ksap, ba_efftime_calc_by_stk, ba_id_interrupt_last.

## Offen
- Bedeutung `ag_astat` (E, I, R, …) und ob `R` wirklich Rahmen ist; ob `ak_bes` „Bestellt“ statt Bestand ist (Prodat-Beschriftung „Bestellt“).
- Stehen künftige Urlaube/Schichten in `mitpln`? Test mit MA-Nr. ausstehend.
- TRecnoParam: welcher Parameter ist Werkzeuge bzw. Vorrichtung geprüft (Annahme param11/param9).
- Automation und Reichweite je Maschine (7159, 7158, 7072).
- Liefert ValueFacturing Maschinenlaufzeiten mit Zeitstempel?

## Zukunft
- **Frühester realistischer Start** aus der Historie (Material + Lieferanten-Termintreue, NC-Warteschlange KS 5001, Werkzeuge/Messmittel/Vorrichtung), z. B. „P80 ab Dienstag“.
- **NDA-konformer Lesezugriff für Claude**: lokaler Dienst mit fest freigegebenen Abfragen, Kunden pseudonymisiert, keine Freitexte, Ausgaben protokolliert.
