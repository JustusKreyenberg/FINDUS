# LUNA – Lösung für Ursprung, Nachweise und Ausfuhr (Stand 30.11.2026)

Zoll-/Export-Werkzeug von Kreyenberg, Schwester zu **FINDUS** (Werkzeugverwaltung).
Der Name nennt zugleich die drei Säulen:

- **Ursprung** – (präferenzieller) Warenursprung, Lieferantenerklärungen, **Langzeitlieferantenerklärungen (LLE)**, EUR.1 / Ursprungserklärungen. *(Ausbaustufe, s. u.)*
- **Nachweise** – Proforma-Rechnungen und zugehörige Belege.
- **Ausfuhr** – ATLAS-Ausfuhranmeldung (DEXPDF / IAA-Plus).

## Ziel (Stufe 1, umgesetzt)
Aus einer Lieferschein-/Sendungsangabe automatisch erzeugen:
1. **Proforma-Rechnung** als PDF im Kreyenberg-Layout (laufende Nummer PR<jj>-<nnnnn>).
2. **ATLAS-Ausfuhranmeldung** als DEXPDF-XML (AES 3.0) für den IAA-Plus-Upload.

Beide stammen aus **einer** Positionsliste. Die Proforma listet jede Position
einzeln; die XML aggregiert je Artikel zu GoodsItems. „Easy Button": Lieferschein
angeben → Auftragsdaten + Artikelgewichte ziehen alles; manuell bleiben nur
Verpackungsmaße und Rohgewicht (bei Gestellung außerhalb zusätzlich die Zeiten).

## Architektur
`Prodat  --SQL(Lieferschein)-->  JSON  --proforma_xml_gen.py-->  Proforma.pdf + Ausfuhr.xml`

- **Engine:** `claude/export/proforma_xml_gen.py` (reportlab, reines Python). Läuft lokal und später auf dem geplanten Webserver. LUNA steht in den PDF-Metadaten (Creator); die kundenseitige Proforma bleibt ohne sichtbares Branding.
- **Beispiel:** `claude/export/beispiel_PR26-00059.json` reproduziert die echte Proforma PR26-00059 (Summe 53.738,00 stimmt).
- **Logo:** `claude/export/assets/kreyenberg_logo.png` (aus dem Proforma-PDF extrahiert, vektorbasiert) – beim Deploy separat ablegen, da Binärdateien nicht als Projekt-Doc speicherbar sind.
- **Grenze:** Ein Artefakt (Browser-Sandbox) kann **keine** DB abfragen und **keine PDF/Datei exportieren**. Deshalb ist der PDF-erzeugende Teil ein Python-Dienst, kein Artefakt.

## Aufruf
```
python3 proforma_xml_gen.py sendung.json --out-dir ausgabe \
        --counter pr_zaehler.json         # fortlaufende Nummer, falls nicht in JSON
```

## JSON-Datenvertrag (ein Lieferschein bzw. eine Ausfuhrsendung)
Konstanten (EORI, Zollstellen, Fußzeile, Bank) stehen fest im Skript. Je Sendung:
- `proforma`: `nummer` (leer = aus Zähler), `datum`, `lieferanten_nr`, `kunden_nr`
- `empfaenger`: `name`, `strasse`, `plz`, `ort`, `land`, `land_code`
- `lieferbedingungen`: `incoterm`, `incoterm_text`, `incoterm_ort`, `unlocode`, `zahlung`
- `export`: `declaration_type` (00000100 Standard / 00000200 Gestellung außerhalb), `kontakt{name,tel,mail}`, `gestellung_start`, `beladung_ende`
- `positionen[]` je Zeile:
  - Referenzen: `bestellung`(+`_datum`), `lieferschein`(+`_datum`), `auftrag`
  - Artikel: `artikel`, `bezeichnung`, `zeichnung`, `zg_index`, `warennummer` (8-stellig), `ursprung`
  - Werte: `menge`, `einheit`, `e_preis`
  - Gewicht: `gewicht_stk` (kg/Stk → Netto = Menge × Gewicht, automatisch)
  - Verpackung (manuell): `packmittel`, `anzahl_packstuecke`, `masse`, `rohmasse`
  - XML-Text: `zusatz` (z. B. „Medizinbauteil aus Titan …"), `dual_use_hinweis` (Default true → „Insofern kein DUAL-USE")

## Automatik / Sonderlogik
- Netto-Masse je Position = Menge × `gewicht_stk`; je GoodsItem summiert.
- `statisticalValue` je GoodsItem = Summe G-Preis (gerundet); `totalAmountInvoiced` = Gesamtsumme.
- Warennummer-Split: Stellen 1–6 → `harmonizedSystemSubHeadingCode`, 7–8 → `combinedNomenclatureCode` (90211090 → 902110 + 90).
- Bei `declaration_type` 00000200: `presentationStartDateAndTime`, `loadingEndDateAndTime`, `UNLocode` und detailliertes `LocationOfGoods` (Adresse + Kontakt, typeOfLocation D / Qualifier Z).
- Routing-Länder (DE, CH), Beförderungsmittel-Platzhalter (30/UNBEKANNT/QU), Zeitstempel, LRN automatisch.

## Neues gegenüber der September-XML
`exportDeclarationType` 00000200 statt 00000100; neu: `presentationStartDateAndTime`,
`loadingEndDateAndTime`, `UNLocode` (DEWLR), detailliertes `LocationOfGoods`;
Packmittel `DH`; Dual-Use-Hinweis im Warentext; Kontakt jetzt Robin Biewald.

## Fortlaufende Nummer – Varianten
- **A (empfohlen):** Nummer aus Prodat (die Proforma wird dort bereits per FastReport erzeugt, `.fr3`) → `proforma.nummer` in der JSON füllen.
- **B:** Zählerdatei `--counter pr_zaehler.json` (jahresbezogen, PR<jj>-<nnnnn>). Nur verlässlich, wenn das Skript an EINER Stelle läuft.
- **C:** manuell per `--nummer`.

## Ausbau: Ursprung & Langzeitlieferantenerklärungen (LLE)
Die „U"-Säule gehört langfristig vollständig in LUNA. Umfang:
- **Eingehende LLE** der Lieferanten erfassen/verwalten: je Artikel/Vormaterial den Präferenzursprung, ausstellenden Lieferanten und Geltungszeitraum (max. 24 Monate) hinterlegen, Ablauf überwachen und rechtzeitig nachfordern.
- **Ausgehende LLE** an Kunden ausstellen: aus den hinterlegten Vormaterial-Nachweisen den eigenen Präferenzursprung je Artikel ableiten und LLE-Dokumente/Serienbriefe mit Gültigkeitszeitraum erzeugen.
- **Verknüpfung mit der Ausfuhr:** Ob für eine Schweiz-Sendung ein Präferenznachweis (EUR.1 bzw. Ursprungserklärung auf der Rechnung) möglich ist, ergibt sich aus dem LLE-Bestand. LUNA liefert daraus die Entscheidung „Präferenz ja/nein" und den passenden Rechnungsvermerk.
- **Datenbasis:** Lieferanten-LLE und Artikel→Ursprung-Zuordnung als **eigene** Tabellen im künftigen LUNA-Dienst (eigene PostgreSQL) – kein Schreibzugriff auf Prodat (gleicher Rahmen wie Plantafel).
- **Offen:** Wo liegen heute die Lieferanten-LLE (Papier/PDF/ERP-Feld)? Pflegt Prodat einen Präferenzursprung je Artikel (Feld in `art`)? → klären.

## Offene Punkte (vor Produktivbetrieb Stufe 1)
- [ ] **Prodat-Spalten bestätigen** (fehlen im Handout, lt. `schema_referenz.md`): Artikelgewicht (Tabelle/Spalte, Einheit), Zolltarifnummer/Warennummer, Kundenadresse (welche `adk`-Variante, Spalten, Join `l_krz = ad_krz`).
- [ ] **Stufe-1-SQL** fertigstellen (Entwurf unten) und gegen echten Lieferschein testen.
- [ ] Nummern-Variante festlegen (A/B/C).
- [ ] Logo beim Deploy in `assets/` ablegen.
- [ ] Beispielgewichte in der Demo (0,152 / 0,038 kg) durch echte Artikelgewichte ersetzen.
- [ ] Mehrere Lieferscheine je Proforma: Eingabe als Liste bzw. Versand-/Sammelnummer klären (PR26-00059 bündelt LS26-06775…06783).

## Stufe-1-SQL (Entwurf, Platzhalter ⟨…⟩ = offene Spalten)
```sql
-- Lieferschein-Export für Proforma/DEXPDF · Parameter :lieferschein
SELECT json_build_object(
  'waehrung', max(ag.ag_waer),
  'empfaenger', json_build_object(
     'name', max(ad.⟨name⟩), 'strasse', max(ad.⟨str⟩),
     'plz', max(ad.⟨plz⟩), 'ort', max(ad.⟨ort⟩), 'land_code', 'CH'),
  'positionen', json_agg(json_build_object(
     'artikel',      l.l_aknr,
     'bezeichnung',  a.ak_bez,
     'zeichnung',    a.ak_znr,
     'menge',        l.l_abgg,
     'e_preis',      l.l_vkp,
     'gewicht_stk',  a.⟨ak_gewicht⟩,
     'warennummer',  a.⟨ak_zolltarif⟩,
     'ursprung',     coalesce(a.⟨ak_ursprung⟩, 'DE'),
     'lieferschein', l.l_nr, 'auftrag', ag.ag_nr)
     ORDER BY l.l_belp_id)
) AS export
FROM lifsch l
LEFT JOIN auftg ag ON ag.ag_id = l.l_ag_id
LEFT JOIN art   a  ON a.ak_nr  = l.l_aknr
LEFT JOIN ⟨adk_variante⟩ ad ON ad.ad_krz = l.l_krz
WHERE l.l_nr = :lieferschein
GROUP BY l.l_nr;
```
