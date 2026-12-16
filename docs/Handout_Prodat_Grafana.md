# Handout: Prodat-Datenbank (PostgreSQL) & Grafana – Stand 26.11.2026

> Übergabe aus dem Projekt „Grafana – QS Heute“. Enthält alle bekannten Prodat-Tabellen, Felder, JOIN-Pfade, Fachlogik und die Grafana-Umgebung, damit in einem neuen Projekt direkt Abfragen und Dashboards gebaut werden können.
> Kennzeichnung: **bestätigt** = in Praxis/Test verifiziert · **Annahme** = noch zu prüfen.

---

## 1. Grafana-Umgebung

| Punkt | Wert |
|---|---|
| Grafana-URL | `http://<Grafana-Server>:3000` (Adresse steht nur im Haus) |
| Version | Grafana 11.4 (schemaVersion 40) |
| Haupt-Datasource | Typ `grafana-postgresql-datasource`, **UID `aea9klmchyl1cf`** (lesend) |
| Weitere Datasource | UID `KREYENBERG` (in einem Panel „Durchschnittsalter“ genutzt) |
| Plugins | `marcusolsson-dynamictext-panel` (Business Text, v6.2.0), `volkovlabs-echarts-panel` (Business Charts, v7.2.2), `marcusolsson-calendar-panel` (v4.2.0) |
| Zeitzone / Woche | `browser`, `weekStart: monday` |

### Bestehende Dashboards (UIDs)
| Dashboard | UID |
|---|---|
| Dashboard – Abteilungen – Druckversion | `cfbih3mmkv3lsb` |
| Termintreue (Detail) | `bfdh6anfwzhmoa` |
| QAB (Detail) | `afd2y08gs7u2ob` |
| Ausschuss (Detail, var-Kostenstelle) | `cfczg3ecbhukge` |
| Personalliste | `afcsb1vbx1c00e` |
| Produktivität (Detail) | `cfcrzko118nwgf` |
| Rohmaterial (var-Rohmaterial) | `afd00lsnkzzswe` |
| Meldebestand je Lagerort | `affojtwd8vd34c` |
| Terminverzug Werk 2 – Prognose | `terminverzug-werk2` |

### Konventionen in Abfragen
- Code-Modus, `format: table`, `rawQuery: true`.
- Zeitfilter: `to_timestamp($__from / 1000)` … `to_timestamp($__to / 1000)`.
- Mehrfachauswahl: `ks_bz IN (${Abteilung:singlequote})`.
- „Alle oder eine Abteilung“: `cardinality(ARRAY[${Abteilung:singlequote}]) <> 1 OR x = ANY(ARRAY[${Abteilung:singlequote}])`.
- Textbox-Variable sicher: `${abk:sqlstring}`; Drilldown-Links: `/d/${__dashboard.uid}?orgId=1&var-abk=${__data.fields.ABK}`, Links mit `&from=${__from}&to=${__to}&var-Abteilung=${Abteilung:raw}`.
- Kalenderwoche: `TO_CHAR(datum, 'IYYYIW')::int` (passt zu `wb_week`).
- Rahmen: **keine neuen Tabellen/Views anlegen**; vorhandene Felder bzw. neue Makrofelder (TRecnoParam) dürfen genutzt werden. Quittierungen erfolgen im ERP, nicht in Grafana.

### Standard-Variablen
```sql
-- Abteilung (query, single)
SELECT ll_abteilung FROM llv
LEFT JOIN ksv ON ll_abteilung = ks_bz
WHERE ll_abteilung NOT IN ('#Funktionen','Abrechnung','#Abwesend')
  AND ll_abteilung IS NOT NULL
  AND ll_abteilung IN (SELECT DISTINCT ll_abteilung FROM llv WHERE ll_endd IS NULL)
  AND ks_abt IS NOT NULL AND ks_notstemp IS FALSE
GROUP BY ll_abteilung ORDER BY ll_abteilung;

-- Kostenstelle (query, multi, include All)
SELECT ks_abt FROM ksv WHERE ks_bz IN (${Abteilung:singlequote}) AND ks_sperr IS FALSE;

-- aktueller_monat (hidden, für Kalender-Panel)
SELECT TO_CHAR(CURRENT_DATE, 'YYYY-MM-DD');
```

### Alerting → Microsoft Teams (Muster)
- Alert-Query im Format Table: **Textspalten = Labels, eine Zahlenspalte = Wert**.
- Expression Threshold (z. B. `IS ABOVE 0`), Auswertung 5 min–1 h, Pending 0, **No data → Normal**, Error → Error.
- Contact Point Typ *Microsoft Teams* über Teams-Workflow „Post to a channel when a webhook request is received“ (alte O365-Connectoren sind abgeschaltet).
- Notification Policy: Group by fachlichem Schlüssel (`abk`, `ag`, `stufe` …), Repeat 4 h–720 h, ggf. „Disable resolved message“.
- Achtung: Ändert sich ein Label-Wert, gibt es Resolved + neuen Alarm.

---

## 2. Kerntabellen (Prodat)

### abk – Arbeitsbegleitkarte / Fertigungsauftrag
| Spalte | Bedeutung |
|---|---|
| ab_ix (PK) | ABK-Nummer |
| ab_ap_nr | Fertigungsartikel → art.ak_nr |
| ab_st_uf1 / ab_st_uf1_soll | Menge / Soll-Menge |
| ab_parentabk, ab_mainabk | übergeordnete / Haupt-ABK → abk.ab_ix |
| ab_ld_id | → ldsdok.ld_id (interne Bestellung) |
| ab_askix | → opl.op_ix (Arbeitsplan / ASK) |
| ab_op_stat | → oplstat.os_stat |
| ab_stat | Status, z. B. **'QNA' = Nacharbeit** |
| ab_done | erledigt |
| ab_erstfert, ab_print, ab_dolager, ab_doeinkauf, ab_plan_ag_id, insert_date | weitere |

### ab2 – Arbeitsgänge (AG) der ABK
| Spalte | Bedeutung |
|---|---|
| a2_id (PK), a2_ab_ix → abk, a2_n | AG-Nr. |
| a2_ks | Kostenstelle → ksv.ks_abt |
| a2_at / a2_et | Plan-Start / Plan-Ende (bleiben stehen, außer bei harter Umplanung) |
| a2_ende | AG beendet |
| a2_tr_sek, a2_tr | Rüstzeit (Sek. / Min.) |
| a2_th_sek, a2_tn_sek | Stückzeit Haupt/Neben (Sek.) |
| a2_ta | Gesamtzeit Soll |
| a2_aknr | Arbeitspaket bei Fremdvergabe (`AW.0001`, `AW.EXTERN` …) |
| a2_dlz | Plan-Durchlaufzeit Auswärts (Tage) |
| a2_adkrz | Auswärtsbearbeiter (**Feldname Annahme**) |
| a2_txt, a2_txt_intern, a2_ncnr, a2_vfjobid, a2_prio, a2_o2_id, dbrid | weitere |

Soll-Zeiten: Rüst = `a2_tr_sek/3600`, Fertigen = `ab_st_uf1 * (a2_th_sek + a2_tn_sek)/3600`.

### ab2_wkstplan – Plantafel / Fertigungsauftragsvorbereitung
`a2w_a2_id` → ab2, **`a2w_oks` = Plan-Kostenstelle**, `a2w_planweek`, `a2w_ende`, `a2w_ncdone`, `a2w_ncby`, `a2w_underline(by)`, `a2w_changed`, `a2w_looked`.
Standortfilter immer über Plan-KS: `COALESCE(a2w_oks, ab2.a2_ks)`.

### ab2ba – Auftragsbegleitende Artikel/Normen je AG (bestätigt)
`a2ba_id`, `a2ba_ak_nr` → art, **`a2ba_a2_id` → ab2 (Ziel-AG)**, `a2ba_ab_ix` = **Herkunfts-ABK** (nicht Ziel!), `a2ba_txt`, `a2ba_noz_id` (Norm, Annahme). Ziel-ABK = `ab2ba.a2ba_a2_id → ab2.a2_ab_ix`. Nicht im Auditlog.

### bdea – BDE-Rückmeldungen (Stempelungen)
| Spalte | Bedeutung |
|---|---|
| ba_id (PK), ba_ix → abk, ba_op = AG-Nr. (a2_n) |
| ba_ks → ksv, ba_minr → llv.ll_minr |
| ba_stk / ba_auss | Gutmenge / Ausschuss |
| ba_ruest | Rüststempelung (bool) |
| ba_efftime | effektive Zeit (Std.) |
| ba_anf, ba_anf_rund, ba_end_rund | Start/Ende (gerundet) |
| ba_ende | AG fertig gemeldet |
| ba_aus_id → bdeausgruende, ba_asg_id → bdea_ausschussgruende (asg_descr), ba_o2k_id → op2kat |

JOIN zu AG: `bdea.ba_ix = ab2.a2_ab_ix AND bdea.ba_op = ab2.a2_n`.

### opl / op2 – Arbeitsplan (ASK / Fertigungsvariante)
`opl.op_ix` (PK), `op_n` = Artikel, `op_standard` (Standardvariante). `op2.o2_ix` → opl, `o2_n` AG, `o2_ks`, `o2_th_sek`, `o2_tr_sek`. JOIN: `abk.ab_askix = op2.o2_ix AND bdea.ba_op = op2.o2_n`.

### auftg – Aufträge (Verkauf + interne LA/PA)
Wichtig: `ag_id` (PK), `ag_nr`, `ag_pos`, `ag_astat` (z. B. 'E','R'), `ag_lkn` Kunde → adk (**'#' = intern**), `ag_aknr` → art, `ag_stk`, `ag_stk_uf1`, `ag_stkl` (geliefert, Annahme), `ag_bdat`, `ag_datum`, **`ag_ldatum` = Termin bestätigt**, **`ag_kdatum` = Wunschtermin**, `ag_fert`, `ag_mat`, `ag_termv`, `ag_ks`, `ag_an_nr` → anl, `ag_q_nr` → qab, `ag_post6` / `ag_parentabk` / `ag_mainabk` (= ABK bei internen Aufträgen), `ag_done`, `ag_storno`, `ag_netto`, `ag_vkp`, `ag_waer`, `ag_bstat` → auftgbs.
Volle Spaltenliste siehe `schema_referenz.md`.

### ldsdok – Einkauf / Bestellungen
Wichtig: `ld_id` (PK), `ld_code` (**E** Einzelbestellung, **R** Rahmen – meist ausschließen, **I** interne Bestellung), `ld_auftg`, `ld_pos`, **`ld_kn` = Lieferant (Kurzname)**, `ld_krzf` = Rechnungsadresse (bei AW-Bestellungen `#`), `ld_krzl` = Lieferadresse (`'#HU'` = Standort HU), `ld_aknr`, `ld_stk`, `ld_stkl` (geliefert, Annahme), `ld_term`, `ld_terml` Liefertermin, `ld_datum` Bestelldatum, `ld_ltadatum` vom Lieferanten gemeldeter Termin, `ld_ep` EK-Preis, `ld_ag_id` → auftg, `ld_abk`, `ld_lagzu_txt` Einlagerungshinweis, `ld_done`, `ld_storno`, `ld_q_nr` → qab.
⚠️ In älteren Notizen wurde `ld_krzf` als Lieferant angenommen – korrekt ist **`ld_kn`**.

### lifsch – Lieferschein / Lagerabgang
`l_nr` (PK), `l_krz` Kunde, `l_aknr`, `l_ag_id` → auftg, `l_ab_ix` → abk, `l_ld_id` → ldsdok, `l_ldat` Lieferdatum, `l_lgort` Lagerort, `l_lgchnr` Charge, `l_abgg` Abgangsmenge, `l_vkp`, `l_qab` → qab, `l_w_wen` → wendat, `l_ks_abt` → ksv, `l_belp_id` → belegpos.

### wendat – Wareneingang
`w_wen` (PK), `w_lds_id` → ldsdok.ld_id, `w_zug_dat` (timestamp), `w_zugang`, `w_ab_ix`, `w_aknr`, `w_l_krz`, `w_lgort`, `w_q_nr`, `w_l_nr`.

### art – Artikelstamm
`ak_nr` (PK), `ak_bez`, `ak_ac` Artikelklasse → artcod.ac_n, `ak_mat` Werkstoff, `ak_dim`, `ak_znr`, `ak_idx`, `ak_kunde` (Kundenname), `ak_bes` Bestand, `ak_verfueg`, `ak_lag`, `ak_res`, `ak_min`/`ak_melde`/`ak_soll` (artikelweit!), `ak_los`, `ak_ks`, `ak_hersteller`, `ak_stat`, `ak_wgr_kurzname_einkauf/verkauf`. Volle Liste in `schema_referenz.md`.
**artcod**: `ac_n` (Klasse), `ac_b` (Bezeichnung/Materialgruppe).

Artikelklassen (Auszug): VO1001 Vorrichtungen · VP1001 Verpackung · WKZ1001 Werkzeuge · WKZ1005 Spanntechnik · WKZ1010 Handwerkzeuge · WKZSCHL Nachschleifen · KT1001/KT1002 Kaufteile · RM1000–RM9000 Rohmaterial (`ak_ac LIKE 'RM%'`) · ART1001 Standard · PM9999 Prüfmittel · DLINT (interne Dienstleistung, meist ausschließen). Sonderwerkzeuge teils VO1001 mit „werkzeug“ in ak_bez.

### Lager
- **lag**: `lg_id`, `lg_aknr`, `lg_ort` Lagerort (z. B. `HU | WKZ`), `lg_anztot` Menge – mehrere Zeilen je Artikel/Ort → immer `SUM(lg_anztot)`.
- **lagartikelkonf**: `lgoa_aknr`, `lgoa_lgo_name`, `lgoa_min`, `lgoa_melde`, `lgoa_soll` – für Lagerort-Auswertungen statt art.ak_melde.
- **lagerlog**: `lo_id`, `lo_datum`, `lo_aknr_new`, `lo_lgort_new/old`, `lo_lg_bestand` (Bestand nach Buchung), `lo_lifsch` → lifsch.
- **lagsernr**: `lgs_lg_id` → lag.
- Standort: Lagerorte mit Präfix „HU“ = Henstedt-Ulzburg (Werk 2), sonst Norderstedt.

### qab – Qualitätsabweichung / Prüfauftrag
`q_nr` (PK), `q_ab_ix` → abk, `q_ak_nr` → art, `q_l_nr` → lifsch, `q_w_wen` → wendat, `q_dat` Datum, **`q_kost_nt` Kosten als Text mit Komma** → `CAST(REPLACE(q_kost_nt, ',', '.') AS NUMERIC)`, `q_reklamnotok` (Filter `IS FALSE`), `q_abt_id` → qababteilung (`qabt_bez`), `q_ent_id` → qabentscheid (`qent_bez`), `q_feh_id` → qabfehler, `q_kla_id` → qabklasse, Personen `q_besvon/q_bewvon/q_fehvon/q_korrvon/q_pruefvon/q_rueckvon/q_stellvon/q_vorbvon/q_wirkvon` → llv.ll_minr.
Satelliten: qabmassnahmen (`qmas_qnr`), qabteam (`qteam_qnr`, `qteam_minr`), wareneingangskontrolle (`wek_q_nr`, `wek_pruefer`).

### Personal / Zeit
- **llv** (Mitarbeiter): `ll_minr` (PK), `ll_ad_krz` → adk, `ll_abteilung` (= ks_bz-Schreibweise), `ll_ks`, `ll_einstd` Eintritt, `ll_endd` Austritt, `ll_auftrzeit` (produktiver MA), `ll_standplan_mo…we` → tplan.
- **personal**: `pers_id`, `pers_krz` → adk/llv.ll_ad_krz, `pers_hpw` Std./Woche (VZÄ = SUM/40).
- **adk**: `ad_krz` (PK, zentrale Adress-/Kürzeltabelle), `ad_gebu` Geburtsdatum. Varianten adk1, adk2, adk_adresses, adkap, adkzust, adkspco.
- **mitpln**: `mpl_minr` → llv, `mpl_date`, `mpl_saldo` (Anwesenheit Std.), `mpl_tpl_name` → tplan.
- **bdep / bdepab**: Personal-BDE (`bd_minr`, `bdab_minr`).
- **mitarbskills**, **skillmitarbzu** (`smz_minr`, `smz_ak_nr`, `smz_bewert_id` → skillbew), **mitarbrollen** / **rollenprofil**.

### Kostenstellen & Kapazität
- **ksv**: `ks_abt` (PK, KS-Nr.), `ks_bz` Abteilung/Bereich, `ks_bks` Bezeichnung, `ks_nk` Normkapazität, `ks_plan`, `ks_ausw` (Auswärts), `ks_sperr`, `ks_notstemp`, `ks_top_ksabt` (Kopf-KS), `ks_allg1` (z. B. 'Kopfkostenstelle'), `ks_buchcode` ('Kapa-Überwachung'), `ks_sort`, `ks_kinematic_group`.
  Werk 2 = `ks_bz ILIKE 'Werk 2%'`. KS **60** = Fremdvergabe, **5001** = Programmierung.
- **ksvba**: `ksb_ks_abt` → ksv, `ksb_ks_shorthand`.
- Funktion **`scheduling.resource_timeline__kapa_belast__get(_shorthand => ksb_ks_shorthand)`** → `wb_week`, `belast`, `kapa` (verplante Stunden / Kapazität je Woche).
- Häufig ausgeschlossene KS: `7277, 5017, 7531, 5032, 5004, 5039, 5036` (Kapa) bzw. `7531, 5032, 5016` (Normkapa).

### Belege
- **belkopf** (`be_bnr` PK), **belzeil** (`bz_be_bnr`), **belegdokument / eingrechdokument** (`beld_id`, eingrechdokument INHERITS belegdokument), **belegpos** (`belp_id`, `belp_dokument_id`, `belp_ag_id`, `belp_ld_id`, `belp_l_nr`, `belp_w_wen`, `belp_aknr`, `belp_kostenstelle`).

### Sonstige
- **anl** (Anlagen/Projekte): `an_nr` (PK), `an_kund`, `an_stat`, `an_typ`, `an_ak_nr`.
- **maschausf** (Maschinenausfall): `ma_id`, `ma_ks`, `ma_anf`, `ma_end`, `ma_ausftext`, `ma_ba_id` → bdea, `ma_minr`.
- **recnocomments** (Kommentare/Wiedervorlage): `rc_dbrid`, `rc_user` ('GRAFANA', 'HU', 'NORDERSTEDT', Abteilungsname), `rc_betreff`, `rc_text`, `rc_wvod`.
- **tlog.auditlog** (Änderungsprotokoll): `l_time`, `l_operation` ('I','U'), `l_ident_json` (z. B. `->>'a2_ab_ix'`, `->>'a2_n'`), `l_json_old`, `l_json_new`.
- **anfart**: Anfragepositionen beim Lieferanten (`aart_ak_nr`, `aart_ab_ix`, `aart_a2_id`, `aart_menge`, `aart_termin`, `aart_ldid`).
- **TRecnoParam-Makrofelder** (Häkchen Fertigungsauftragsvorbereitung): Views `trecnoparam.pivot__by__ab2_fav_allgemein__view` / `…_neuteil__view`, Join `tbl_dbrid = ab2.dbrid`, Werte `'true'/'false'`, Zugriff `to_jsonb(fa) ->> 'ab2_fav_paramX'`.
  param9 = Vorrichtung geprüft, param10 = Verpackung geprüft, param11 = Werkzeuge geprüft (Reihenfolge per Test bestätigen); param1–7 belegt (vermutl. Prüfplan/Werkzeuge/Rüstplan), param8 leer.

### Lookup-Tabellen (PK)
adressen_keys (ak_krz) · anlstat (ans_stat) · anltyp (ant_typ) · artmgc (m_id) · auftgbs (as_bstat) · bewa (wa_einh, Währung) · belegtyp (belt_typ) · ktovz (kto_name) · kundanfrage (kanf_nr) · ldsdokbs (ls_bstat) · oplstat (os_stat) · qababteilung · qabentscheid · qabfehler · qabklasse · qsnorm (qs_ident) · rahmenlieferant (rhl_nr) · skillbew · steutxt (steu_z) · tplan (tpl_name) · versart (v_id) · zahlart (za_id) · bdeausgruende (aus_id) · op2kat (o2k_id).

---

## 3. Wichtige JOIN-Pfade

```sql
-- ABK → AG → Plan-KS → Abteilung
abk a
JOIN ab2 a2            ON a2.a2_ab_ix = a.ab_ix
LEFT JOIN ab2_wkstplan w ON w.a2w_a2_id = a2.a2_id
LEFT JOIN ksv ks       ON ks.ks_abt::text = COALESCE(w.a2w_oks::text, a2.a2_ks::text)

-- BDE → AG → ABK
bdea b
LEFT JOIN ab2 a2 ON a2.a2_ab_ix = b.ba_ix AND a2.a2_n = b.ba_op
LEFT JOIN abk a  ON a.ab_ix = b.ba_ix
LEFT JOIN ksv    ON ksv.ks_abt = b.ba_ks

-- ABK → Verkaufsauftrag (bestätigt, über internen Einkauf)
abk a
JOIN ldsdok ld ON ld.ld_id = a.ab_ld_id        -- ld_code 'I'
JOIN auftg v   ON v.ag_id  = ld.ld_ag_id       -- v.ag_lkn NOT LIKE '#%'

-- Interner Auftrag (LA/PA) → ABK
auftg ag JOIN abk a ON a.ab_ix = ag.ag_post6

-- Fremdvergabe-Bestellung zum AG (KS 60)
-- ld_auftg = 'AW.I' || interne_best.ld_auftg || '.' || ld_pos || '.' || a2_n
--        bzw. 'AW-NA.' || ab_ix || '.' || a2_n ;  ld_aknr LIKE 'AW.%', ld_code 'E'
ldsdok b JOIN wendat w ON w.w_lds_id = b.ld_id  -- Wareneingang

-- Auftragsbegleitende Artikel → Ziel-ABK
ab2ba x JOIN ab2 ON ab2.a2_id = x.a2ba_a2_id JOIN abk ON abk.ab_ix = ab2.a2_ab_ix

-- Mitarbeiter / Anwesenheit / Personal
mitpln m LEFT JOIN llv ON llv.ll_minr = m.mpl_minr
personal p LEFT JOIN llv ON p.pers_krz = llv.ll_ad_krz LEFT JOIN adk ON p.pers_krz = adk.ad_krz

-- QAB mit Lookups
qab LEFT JOIN qabfehler ON q_feh_id = qfeh_id
    LEFT JOIN qabentscheid ON q_ent_id = qent_id
    LEFT JOIN qababteilung ON q_abt_id = qabt_id
    LEFT JOIN art ON q_ak_nr = ak_nr

-- Auftrag → Arbeitsplan (verkaufte Zeit)
auftg LEFT JOIN opl ON ag_aknr = op_n AND op_standard
      LEFT JOIN op2 ON op_ix = o2_ix

-- Kapazität je KS und Woche
ksvba JOIN ksv ON ksb_ks_abt = ks_abt
LEFT JOIN LATERAL scheduling.resource_timeline__kapa_belast__get(_shorthand => ksb_ks_shorthand) ON true

-- Lager
art a LEFT JOIN lag l ON l.lg_aknr = a.ak_nr
lagartikelkonf k ON k.lgoa_aknr = a.ak_nr AND k.lgoa_lgo_name = l.lg_ort
```

---

## 4. Bewährte Kennzahl-Logiken

| Kennzahl | Logik |
|---|---|
| Normkapazität | `SUM(ks_nk)` mit `ks_ausw IS FALSE`, `ks_notstemp IS FALSE`, `ks_top_ksabt IS NULL`, `ks_sperr IS FALSE OR ks_buchcode='Kapa-Überwachung'` |
| Auslastung / Wochen verplant | `SUM(belast)` aus Kapa-Funktion, `/ SUM(kapa) * 6` über 6 Wochen |
| Termintreue | Plan `a2_at/a2_et` vs. früheste/späteste BDE-Stempelung (`ba_anf_rund`, `ba_end_rund`, `ba_ende`) bei `a2_ende` |
| Umplanungen | `tlog.auditlog` mit Änderung `a2_ks`, Wechsel der `ks_kinematic_group` |
| Ausschussquote | `SUM(ba_auss)/SUM(ba_stk)` je `ba_ks` |
| Rüstanteil | `SUM(ba_efftime WHERE ba_ruest) / SUM(ba_efftime WHERE NOT ba_ruest)` |
| VZÄ | `SUM(pers_hpw)/40` für `ll_auftrzeit IS TRUE`, aktiv im Zeitraum |
| Produktivität | `(SUM(ba_stk*a2_th_sek/3600) + Soll-Rüstzeit je AG) / SUM(mpl_saldo)`; `mpl_saldo > 0`, `ll_auftrzeit`; KS 5021 Saldo × 0,8 |
| Nacharbeit (unproduktiv) | BDE auf ABKs mit `ab_stat = 'QNA'` |
| Qualitätskosten | `SUM(CAST(REPLACE(q_kost_nt, ',', '.') AS NUMERIC))`, `q_reklamnotok IS FALSE` |
| Materialmix | AGs nächste 6 Wochen, `ak_ac LIKE 'RM%'`, gruppiert nach `ak_mat` bzw. `artcod.ac_b` |
| Trendlinie | `regr_slope/regr_intercept(wert, EXTRACT(EPOCH FROM monat))` nur über volle Monate |
| Werktage SH | Kalender-CTE mit Gaußscher Osterformel, Feiertage SH inkl. Reformationstag (siehe Dashboard „Terminverzug Werk 2“) |

---

## 5. Laufende Themen & offene Punkte (Stand 26.11.2026)
- **Alarme (Test):** Auftragsbegleitende Artikel (Werk 2, ab2ba + Makro-Häkchen), Programmier-AG KS 5001 beendet → Feinmechanik Fräserei, Terminverzug Werk 2 (Prognose v7 inkl. Fremdvergabe-Lieferhistorie), Werkzeugbestand je Lagerort.
- Zu bestätigen: Feldname Auswärtsbearbeiter (`a2_adkrz`?), `ag_stkl`/`ld_stkl` = gelieferte Menge, `ag_done`/`ag_storno`/`ld_storno` boolean, `ak_bes` = freier Bestand, Zuordnung param9/10/11.
- Werkzeugverbrauch je KS/ABK erst möglich, wenn Abgänge auf `lifsch.l_ks_abt` / `l_ab_ix` gebucht werden.
- `lgoa_min` (Mindestbestand je Lagerort) ist noch überall 0.

---

## 6. Empfohlener Projekt-Prompt für das neue Projekt
> „Lies zu Beginn immer die Datei *Handout_Prodat_Grafana.md*. Datenbank ist PostgreSQL (Prodat ERP), Grafana 11.4 mit Datasource-UID `aea9klmchyl1cf`. Baue zuerst die einzelnen SQL-Abfragen, prüfe Annahmen gegen das Handout und überführe sie dann in ein importierbares Grafana-Dashboard-JSON. Keine neuen Tabellen/Views anlegen.“
