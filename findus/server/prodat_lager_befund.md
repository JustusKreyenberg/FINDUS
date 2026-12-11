# Prodat-Lagerbuchung – Befund (11.12.2026)

Quelle: Abfragen `prodat_lager_struktur.sql` (Spalten, Trigger, Funktionen, Beispielzeilen), Ergebnisse im Findus-Ordner „Prodat lager struktur“.

## Kernpunkte
- **lagerlog wird nie direkt beschrieben.** Trigger auf `lag` schreiben das Protokoll selbst über `TLager.lagerlog__create`:
  - INSERT in lag → Aktion `++`
  - UPDATE von lg_anztot → `==+` bzw. `==-` (alter und neuer Bestand)
  - DELETE → `--`
  - `lagerlog__b_i` / `__b_iu` füllen Preise (ak_hest, ak_vkpbas), Gesamtbestand und Platzbestand nach.
- **Eine Bestandsänderung ist damit technisch nur ein UPDATE auf `lag`** (Schlüssel: lg_aknr, lg_ort, lg_chnr, lg_dim1–3). Der Haken: Kostenstelle und ABK werden dabei nicht mitgegeben, und auch die FINDUS-Buchungs-ID landet nicht im Protokoll.
- **Prodat-Logik in den lag-Triggern**, die FINDUS berücksichtigen muss:
  - Läuft eine Inventur auf dem Platz, bricht die Buchung mit einer Exception ab.
  - Ist `no_neg_lag` = -1, wird ein negativer Bestand auf 0 gesetzt.
  - Bei Bestand ≤ 0 wird der Platz gelöscht, abhängig von Einstellungen und Standardlagerort. Ein späterer Zugang braucht dann ein INSERT statt eines UPDATE.
  - Lagerortzwang laut Artikelstamm (`ak_slort`).
  - Bedarfsrechnung und Bestandsabgleich laufen automatisch.
- **Offizielle Prodat-Funktion für Umbuchungen:** `tlager.lag__ort_chnr__lagerortwechsel(aknr, oort, ochnr, nort, nchnr, menge, …, _umbuchid, _bemerk)`. Sie hat eine eigene Umbuch-ID und einen Bemerkungstext; darin könnte die FINDUS-ID stehen.
- **Lagerort = Kostenstelle ist erlaubt.** `lag__b_iu` lässt ausdrücklich „Werkzeugumbuchungen auf Kostenstellen“ zu (lg_ort = ksv.ks_abt). Eine Entnahme an die Maschine ließe sich daher als Umbuchung von „HU | WKZ“ auf die KST abbilden.
- **Lagerabgang mit Bezug** läuft in Prodat über `lifsch` (lagerlog.lo_lifsch, Auftrag und Position werden nachgezogen).
- **Prodat hat einen Werkzeugschrank-Import:** `tlager.lag__inv__lagartikelkonf__werkzeugschrank_import` (Terminal, Schrank, Fach, Sektion, Bestand, Meldebestand …). Möglicherweise ist das der heutige Hänel-Weg.
- Beispielzeilen HU | WKZ:
  - Zugänge `+` mit Wareneingang (lo_wendat, teils FBE-Bestellnummer)
  - Korrekturen `==-` ohne Bezug
  - Umbuchungen `++` mit lo_umbuchid

## Teil 2 (11.12.2026)
- **Heute wird an HU | WKZ über Lagerabgänge (`lifsch`) entnommen:** 2.493 Abgänge `-` in 12 Monaten. Dazu kommen 897 Zugänge `+` mit Wareneingang, 154 Inventurzugänge `++`, rund 300 interne Bewegungen `==+`/`==-` und 1.134 `==I` am 16.12.2025 (vermutlich Inventur; Code ist in Prodat nicht übersetzt).
- `lifsch` hat die Spalten **`l_ks_abt` (Kostenstelle)**, `l_ab_ix` (ABK), `l_ag_id` (Auftragsposition) und **`l_azutx` (Text)**. Der Text landet als lo_txt im Lagerprotokoll; dort kann die FINDUS-Buchungsnummer stehen. Pflichtfelder: l_krz, l_krzl, l_krzf, l_aknr, l_abg_mec (Mengeneinheit), l_abgg (Menge).
- **Prodat hat eine eingebaute Hänel-Anbindung:** Tabellen `haenel` (Lagerorte des Lifts, hl_lg_ort) und `haenel_aktion` (Aufträge an den Lift: ha_aktion +/-, ha_aknr = art.ak_nrhl, ha_stk, ha_lgort). Die Umbuchfunktion schreibt bei Ab- oder Zugang an einem Hänel-Lagerort automatisch eine haenel_aktion.
- **Umbuchung auf Kostenstellen wird nicht genutzt** (0 Plätze).
- **Einstellungen** DelEmptyLagO, no_neg_lag, AutoDelAbkLO, NoEmptyLagO = -1 (aktiv):
  - leere Plätze werden gelöscht
  - es gibt keine negativen Bestände
  - der Lagerort darf nicht leer sein
- **Lagerort HU | WKZ:** verfügbar und werthaltig; kein Pflichtlagerort, nicht gesperrt.

## Grundsatz (Entscheidung 11.12.2026)
- **Nur schneidende Verbrauchswerkzeuge** bekommen echte Lagerbuchungen. Der Bestand ist die Grundlage für die Beschaffung.
- **Aufnahmen und andere nicht schneidende Komponenten** ohne direkten Verschleiß werden als **Inventar** geführt, wie die Prüfmittel in Prodat. Es gibt keine Bestandsbuchung, sondern Einzelstücke mit Standort.

## Folgerung für FINDUS
- Entnahme schneidend = Lagerabgang `lifsch` mit Lagerort HU | WKZ, Kostenstelle der Maschine, ABK (wenn bekannt) und Text „FINDUS <Buchungs-ID>“. In der Testphase nur als vorbereiteter Satz in FINDUS.
- Rückgabe oder Nachschliff: noch offen. Möglich wären ein Lagerzugang oder eine Umbuchung auf einen Nachschliff-Lagerort.

## Teil 3 (11.12.2026)
- `lifsch` hat 12 Trigger, darunter lifsch__a_i, __b_i, __b_iu, __b_iu__l_ks_abt, __a_u__lagchange, Konsignationslager und Kommissionsrestmenge. Der Quelltext steht noch aus (Teil 4).
- **Abgänge HU | WKZ in 12 Monaten (alle mit Kürzel `#` = intern):**
  - 2.142 ohne Kostenstelle, ABK und Text
  - 285 nur mit Text
  - 62 mit Kostenstelle
  - 4 mit Kostenstelle und Text
  - Fast nichts ist also einer Maschine oder einem Auftrag zugeordnet. FINDUS würde das ändern.
- **Die Prodat-Hänel-Anbindung ist vermutlich nicht in Betrieb:** haenel_aktion ist leer. Es gibt aber eine Tabelle import.import_kb_haenel_pruefung mit rund 6.800 Zeilen.
- **Inventar in Prodat:** artinventar (ca. 5.400) und artinventarausgabe (ca. 6.400). Das ist das Vorbild für Aufnahmen und nicht schneidende Komponenten. Die Tabellen ksv_werkzeuge und werkzeug_link sind leer.

## Hänel-Anbindung über .job-Dateien (11.12.2026)
- `haenel_aktion` ist nur eine Warteschlange. Prodat legt einen Auftrag an, schreibt ihn als **.job-Datei** in einen Ordner (haenel.hl_outpath, Dateiname haenel.hl_outfile = 'job') und löscht ihn danach wieder. Die Hänel-Software holt die Datei ab und bucht selbst.
- In der Tabelle haenel gibt es zusätzlich **hm_inpath** (Eingangsordner, vermutlich Rückmeldungen von Hänel an Prodat) und hl_art_export/hl_art_outpath/hl_art_outfile ('csv') für einen Artikelexport an Hänel.
- **Hänel-Artikelnummer = Prodat-Feld `art.ak_nrhl`.** Sie ist eigenständig und nicht zwingend gleich ak_nr. Für den Abgleich Hänel ↔ Prodat ist das das richtige Schlüsselfeld; die Inventur vom 09.12. lief noch über die Artikelnummer.
- **Beispieldatei (Auslagerliste.job):**
  - tabulatorgetrennter Text mit Kopfzeile
  - Spalten: ak_nrhl, Artikelbezeichnung, Lagerort, Lagernd, Datum Lagerzugang
  - Windows-Zeichensatz (cp1252)
  - Mengen im Format „2,“, Datum TT.MM.JJ
  - 183 Positionen, alle HU | WKZ
- Für FINDUS: Wenn FINDUS später führend ist, kann es Hänel direkt per .job-Datei ansteuern, genauso wie Prodat. Hänel bleibt Slave. In der Testphase wird keine Datei geschrieben.

## Teil 4 (11.12.2026)
- **`lifsch__a_i` (nach INSERT in lifsch):** mindert lag.lg_anztot, schreibt lagerlog '-' und schickt bei einem Hänel-Lagerort automatisch `haenel_aktion` ('-', art.ak_nrhl, Menge, l_nr) an den Lift. Nicht lagergeführte Artikel und Konsignation sind ausgenommen.
  → **Prodat ist heute schon Master, Hänel Slave:** Ein Lagerabgang in Prodat löst die Auslagerung am Lift aus.
  → **Für FINDUS heißt das:** Sobald FINDUS Lagerabgänge in Prodat schreibt, schickt Prodat den Hänel-Auftrag selbst. FINDUS darf dann **keine eigene .job-Datei** schreiben, sonst bucht Hänel doppelt. Eigene .job-Dateien (`--haenel-aus`) gibt es erst nach der Ablösung von Prodat.
- `haenel_aktion__b_iu`: Der schreibende Datenbankbenutzer muss in der Gruppe **SYS.Lager-Haenel** sein. Das gilt auch für den späteren FINDUS-Benutzer.
- `lifsch__b_iu__l_ks_abt`: Prodat-Einstellung **KS.Pflicht.Lagab.frei** erzwingt eine Kostenstelle bei freien Lagerabgängen. Sie ist heute aus.
- `lifsch__b_i` holt Preise (ak_hest, ak_vkpbas) selbst; mit l_ag_id werden Vorgaben aus dem Auftrag gezogen.
- **Die Abgänge ohne Bezug kommen einzeln** (pro Stunde höchstens 14, jede mit eigener Sekunde, auch nachts). Es ist also kein Stapelimport, sondern eine Einzelbuchung in Prodat.
- **Text (l_azutx):** Heute steht dort meist der Name der Person, die entnommen hat. Personendaten werden nicht nach FINDUS übernommen; FINDUS schreibt dort seine Belegnummer.
- **Inventar (Vorbild für Aufnahmen):**
  - `artinventar`: Einzelstück je Artikel mit Inventarnummer (ainv_nr), Seriennummer, Ort (ainv_ort), Kategorie und Typ, Prüfzyklus, letzte und nächste Prüfung, Freigabe, Verweis auf ABK und Werkzeug (ainv_werkzeug_wz_id).
  - `artinventarausgabe`: Ausgabe an Ort, Person oder Auftrag mit Ausgabedatum, geplanter und tatsächlicher Rückgabe, ABK.
  - Das passt für Aufnahmen: Ausgabe = Einbau an der Maschine, Rückgabe = Ausbau. Später passt es auch für Messtaster (Prüfzyklus = Kalibrierung).
- `import.import_kb_haenel_pruefung`: Hänel-Bestandsexport (Lift, Tablar, Längen- und Tiefenfach, Menge, Mindestmenge, Datum), vermutlich für Bestandsprüfungen.
