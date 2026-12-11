# LUNA – Projektübergabe (Stand 04.12.2026)

Diese Seite ist als **Briefing für einen anderen Claude-Nutzer** gedacht: sie fasst
LUNA so zusammen, dass man ohne den bisherigen Chatverlauf weiterarbeiten kann.

## Was ist LUNA
**LUNA – Lösung für Ursprung, Nachweise und Ausfuhr.** Zoll-/Export-Werkzeug von
Kreyenberg (Schwester zur Werkzeugverwaltung **FINDUS**). Zweck: den wiederkehrenden
Export in die Schweiz automatisieren. Die drei Säulen im Namen:
- **Ursprung** – Warenursprung, Lieferantenerklärungen, Langzeitlieferantenerklärungen (LLE), EUR.1. *(spätere Ausbaustufe)*
- **Nachweise** – Proforma-Rechnungen.
- **Ausfuhr** – ATLAS-Ausfuhranmeldung (DEXPDF-XML für IAA-Plus).

## Aktueller Stand (funktioniert)
Eine Python-Engine erzeugt aus **einer** Sendungs-JSON beide Ausgaben:
1. **Proforma-Rechnung** als PDF im Kreyenberg-Layout (laufende Nummer PR<jj>-<nnnnn>).
2. **ATLAS-Ausfuhranmeldung** als DEXPDF-XML (AES 3.0).

Die Proforma listet jede Position einzeln; die XML aggregiert je Artikel zu
GoodsItems. Netto-Gewicht = Menge × Artikelgewicht (automatisch); manuell bleiben
Verpackungsmaße und Rohgewicht. Nachgebaut aus echten Belegen (Proforma PR26-00059,
Summe 53.738,00 € stimmt; XML-Schema aus realer Anmeldung vom 30.11.2026).

## Zwischenziel (neu, Stufe 0): eigene Datenbank statt Prodat
**Bewusst noch KEINE direkte Prodat-Anbindung.** Zuerst eine **eigenständige
LUNA-Datenbank** (PostgreSQL), die man neu anlegt und selbst pflegt:
- **Artikel** und **Kunden** als Stammdaten (`luna_schema.sql`).
- Ein **XML-Upload** liest alte Ausfuhr-XMLs ein und legt daraus schon mal die
  Stammdaten an (`xml_import.py`) – so ist der Grundstock ohne Prodat da.

Erst später (Stufe 2) wird die Pflege optional aus Prodat gespeist; die Tabellen
bleiben dieselben. Grund für die Entkopplung: schneller nutzbar, kein Prodat-Risiko,
und die offenen Prodat-Spalten (Gewicht/Zolltarif/Adresse) blockieren nichts mehr.

## Architektur & Roadmap
```
Stufe 0  (JETZT):  eigene LUNA-DB (Artikel, Kunden)  ← XML-Import aus Altdaten
Stufe 1           :  Sendung erfassen → JOIN Stammdaten → Proforma.pdf + Ausfuhr.xml
Stufe 2           :  optionaler Prodat-Sync der Stammdaten (lesend)
Stufe 3           :  Ursprung/LLE-Verwaltung + Präferenznachweise (EUR.1)
```
- Der PDF-/XML-erzeugende Teil ist ein **Python-Dienst**, kein Artefakt: eine
  Browser-Sandbox (Artefakt) kann weder eine DB abfragen noch PDFs exportieren.
- Läuft lokal und später auf dem geplanten Webserver (eigene PostgreSQL).

## Datenmodell (Stufe 0) – `claude/export/luna_schema.sql`
- **luna.kunde**: `kunden_nr` (PK, von der Proforma), Name, Adresse, `land_code`,
  `lieferanten_nr`, optionale Vorgaben (Incoterm, Zahlung). *Hinweis:* `kunden_nr`
  und `lieferanten_nr` stehen nicht in der XML – beim Import leer, manuell ergänzen.
- **luna.artikel**: `artikel_nr` (PK), Bezeichnung, Zeichnung, `zg_index`,
  `warennummer` (8-stellig, Prüf-Constraint), `ursprung`, `gewicht_stk_kg`,
  `material`, `xml_zusatz` (Klammertext für die XML), `dual_use`, `praef_ursprung`
  (für die LLE-Stufe reserviert).
- **luna.import_log**: Protokoll der XML-Importe.

## XML-Import – `claude/export/xml_import.py`
Liest eine/mehrere DEXPDF-XML und erzeugt `artikel.csv`, `kunden.csv` und
`luna_upsert.sql` (INSERT … ON CONFLICT DO UPDATE). Optional direkter DB-Upsert per
`--dsn`. **Getestet** an den zwei realen XMLs (Sept + Nov 2026).

Was er zieht: Artikel-Nr, Bezeichnung, Zeichnung, Warennummer (bevorzugt aus
`CommodityCode`), Ursprung, Material, medizinischer Zusatztext, Dual-Use-Flag;
Kunde aus `Consignee`. Der Original-Warentext wird in `notiz` mitgeführt.

**Grenzen / Befunde aus dem Testlauf:**
- `kunden_nr`/`lieferanten_nr` fehlen in der XML (nur auf der Proforma) → leer.
- Stückgewicht ist aus der XML nicht ableitbar (keine Stückzahl je GoodsItem) →
  `gewicht_stk_kg` bleibt leer, muss nachgepflegt werden.
- Zwei XML-Beschreibungsformate (Sept „ART (BEZ; Zeichnungsnummer: …)“ vs. Nov
  „ART; BEZ, Zeichnungsnummer… (Warentarifnummer …) kein DUAL-USE“) – beide werden
  erkannt.
- **Datenqualität:** die Nov-XML enthält einen Tippfehler in der Artikel-Nr
  (`499221010-1` statt `49221010-1`). Der Import meldet solche Dubletten über
  gleiche Zeichnungsnummer → vor dem Übernehmen in der CSV bereinigen.

## Dateien im Projekt (`claude/export/`)
- `proforma_xml_gen.py` – Engine (Proforma-PDF + DEXPDF-XML aus einer JSON).
- `beispiel_PR26-00059.json` – Beispiel-Sendung (reproduziert PR26-00059).
- `assets/kreyenberg_logo.png` – Logo (beim Deploy separat ablegen; Binärdatei).
- `luna_schema.sql` – Stufe-0-Datenbank (Artikel, Kunden).
- `xml_import.py` – Stammdaten-Import aus Ausfuhr-XMLs.
- `export-generator-konzept.md` – technisches Detailkonzept (JSON-Datenvertrag,
  XML-Sonderlogik, Prodat-Stufe-1-SQL-Entwurf). Hinweis: Der dort als „Stufe 1“
  skizzierte **direkte** Prodat-Weg ist durch Stufe 0 (eigene DB) als Zwischenschritt
  ersetzt; der Prodat-Sync kommt erst als Stufe 2.

## Nächste Schritte (für die Weiterarbeit)
1. `luna_schema.sql` in einer frischen PostgreSQL anlegen (`psql -d luna -f luna_schema.sql`).
2. Alte Ausfuhr-XMLs sammeln und mit `xml_import.py` einlesen; `artikel.csv`/`kunden.csv`
   sichten (Dubletten/Tippfehler bereinigen, Gewichte ergänzen, Kunden-Nr nachtragen),
   dann `luna_upsert.sql` einspielen.
3. Engine `proforma_xml_gen.py` auf die DB umstellen: Positionsliste der Sendung mit
   `luna.artikel`/`luna.kunde` joinen (Bezeichnung, Warennummer, Gewicht, Zusatz aus
   den Stammdaten; Menge/Preis/Bestell-Refs/Verpackung je Sendung).
4. Einfache Erfassungsmaske (Sendung = Kunde + Positionszeilen) – als Web-Formular
   oder CLI; die Maske liefert nur die JSON, die Engine macht Proforma + XML.
5. Nummernkreis festlegen (aus Prodat/FastReport oder eigener Zähler in LUNA).

## Rahmenbedingungen
- Rechner **int4006** (Windows, Benutzer jukr), Eingangsdaten in OneDrive unter
  `…\Claude\Luna`. Ordnerfreigabe gilt je Unterhaltung, Standard nur Lesen,
  Schreiben nur nach Absprache in `Ausgabe` (siehe `claude/ordner-zuordnung.md`).
- Keine neuen Tabellen in Prodat; LUNA bekommt eine **eigene** PostgreSQL
  (gleicher Rahmen wie die Plantafel).

## Offene Entscheidungen
- [ ] Nummernkreis Proforma: aus Prodat (empfohlen, garantiert eindeutig) oder eigener Zähler?
- [ ] Mehrere Lieferscheine je Proforma: wie gruppieren (Sammel-/Versandnummer)? (PR26-00059 bündelt LS26-06775…06783.)
- [ ] Stückgewichte: Quelle für `gewicht_stk_kg` (Prodat-Feld, Zeichnung, manuell)?
- [ ] Erfassungsmaske: Web oder CLI für den Start?
