# CNCnow-Ontologie v0.2 – Übersicht

Stand: 27.11.2026. **Erzeugt aus `claude/ontologie/quelle.py` – Änderungen dort machen, dann `python3 build.py`.**

## Wozu und wie benutzen

Gemeinsames Vokabular für alle Projekte rund um Werk 2 (Henstedt-Ulzburg): Rüstblatt-Pipeline, Portal-Beladung, Plantafel, Prodat/Grafana-Auswertungen, FINDUS-Werkzeugverwaltung.
- **Andere Projekte (Claude):** diese Datei zu Beginn lesen. Begriffe so verwenden wie hier definiert; bei neuen Begriffen hier ergänzen.
- **Werkzeuge:** `cncnow.ttl` (OWL/SKOS, Turtle) lässt sich in Protégé, GraphDB oder Python/rdflib laden. `cncnow.json` für Skripte.
- **PostgreSQL:** `ontologie_pg.sql` legt das Schema `ontologie` an – **nur in einer eigenen Datenbank** (z. B. der künftigen Plantafel-DB), **nicht in Prodat** (dort keine neuen Tabellen/Views).
- **Status:** bestätigt · dokumentiert · Annahme · Vorschlag · offen. Nur „bestätigt“ ist an der Maschine/im Test verifiziert.
- **Personen:** keine Namen und keine einzelnen MA-Nummern in der Ontologie, nur Rollen und Fähigkeiten (Betriebsrat).

Umfang: 149 Begriffe (Klassen), 121 Beziehungen/Merkmale, 332 konkrete Einträge (Maschinen, Parameter, Regeln …).

## Kernzusammenhang

```mermaid
flowchart LR
  ABK[Fertigungsauftrag ABK] -->|fertigtArtikel| ART[Artikel]
  ABK -->|hatArbeitsgang| PAG[Prodat-AG]
  PAG -->|geplantAuf| KS[Kostenstelle = Maschine]
  ZN[Zeichnung] -->|beschreibtArtikel| ART
  ZN -->|hatMerkmal| MK[Prüfmerkmal]
  NAG[NC-Arbeitsgang] -->|nutztWerkzeug| WZ[Werkzeug]
  NAG -->|laeuftInKanal| KA[NC-Kanal]
  MK -->|entstehtIn| NAG
  MK -->|korrigierbarUeber| KR[Korrekturregister]
  WZ -->|hatRegister| KR
  BG[Werkzeugbaugruppe] -->|traegtWerkzeug| WZ
  BG -->|bestehtAus| WK[Werkzeugkomponente]
  WK -->|entsprichtInventar| INV[Inventarposition]
  ST[Revolverstation / Magazin] -->|bestuecktMit| BG
  KS -->|hatKanal| KA
  ARC[ARC-Archiv] -->|enthaeltProgramm| NC[NC-Programm]
  NC -->|schreibt/liest| RG[RG-Parameter]
  RB[Rüstblatt] -->|erzeugtAus| ARC
  EX[Werkzeugexemplar + Chip] -->|istExemplarVon| KW[Komplettwerkzeug KW]
  KW -.->|ist eine| BG
  EX -->|hatMesswert| MW[Messwert]
  EX -->|hatEinsatz| EI[Einsatz]
  EI -->|einsatzAn| KS
  EI -->|einsatzFuer| ABK
```

## Begriffsfallen (häufige Verwechslungen)

| Begriff | Unterscheidung |
|---|---|
| **Arbeitsgang** | Prodat-AG (ab2.a2_n, Kostenstelle, Soll-Zeit) ≠ NC-Arbeitsgang (GROUP_BEGIN „NNN: Name“ in Esprit/ARC). Eine Prodat-AG „Drehen 7193“ enthält viele NC-Arbeitsgänge. |
| **Werkzeug** | Esprit/NC-Werkzeug (T="ID", Einstellmaß) ≠ Inventarposition (physisches Teil, Ident-Nr.) ≠ Prodat-Artikel der Klasse WKZ… |
| **Kanal / Kostenstelle** | „Kanal 2“ ist ein NC-Kanal der Steuerung, keine Kostenstelle. Maschinen-Nr. = KS-Nr. |
| **R-Parameter / RG** | R57 (kanallokal, Hochdruck) ≠ RG[57] (global, RT zentrieren). Gleiche Nummer, andere Bedeutung! |
| **A / AL / L** | A = Auskraglänge des Futters (Name), AL = Ausladung im WinTool-Namen, L = Einstellmaß aus Esprit. Ausspannung = L − A ≈ AL. |
| **Station > 12** | Esprit-Station 13–24 = zweiter Platz derselben BMT55-Station (Doppelhalter), keine eigene Station. |
| **radial / axial** | Inventar führt WTO 420525027-55 als RADIAL, Esprit nutzt es auf der GSP-Stirn. Bedeutung an der HT65 offen. |
| **Spindel 3** | Frässpindel heißt Spindel 3; SETMS(4) sind die angetriebenen Werkzeuge. |
| **Komplettwerkzeug / Exemplar** | KPW 10423 ist ein TYP (Stückliste, Sollmaße). Das Exemplar mit Chip E0:04:… ist EIN gebautes Stück mit eigenen Messwerten. Zwei gleiche KPW in einer Maschine = zwei Exemplare. |
| **Exemplar / Inventarposition** | Inventarposition = einzelne Komponente im Bestand (Halter, Futter). Exemplar = zusammengebautes Werkzeug aus mehreren Komponenten. |
| **KPW / KW** | Komplettwerkzeug wird mit KPW abgekürzt, nie mit KW – KW bedeutet immer Kalenderwoche. |
| **HU** | HU heißt Henstedt-Ulzburg (Werk 2), nicht Ungarn. |
| **Chip / Exemplar** | Die Chip-UID identifiziert die AUFNAHME dauerhaft, nicht das Komplettwerkzeug. Das Exemplar ist die jeweils aktuelle Montage auf dieser Aufnahme; nach dem Zerlegen trägt derselbe Chip später ein anderes (passendes) KPW. |
| **WinTool 'Machines'** | In WinTool heißen die Werkzeugträger/Schnittstellen 'Machines' (01 HSK-A-063: 3.661 Werkzeuge, 03 BBT30: 332, 14 BMT 55: 40, 02 HSK-T-063: 4). Die echten Maschinen stehen in NCMachines (Kürzel wie AJ, AB). |
| **NC-Mappe: Kunde/Artikel** | WinTool.NCFolders.Descript2/Descript3 enthalten Artikelbezeichnung und Kundenname – werden nicht nach FINDUS übernommen. |
| **Verbrauchswerkzeug / Komplettwerkzeug** | Verbrauchswerkzeug = Lagerartikel (Bohrer, Platte) mit Bestand im Hänel. Komplettwerkzeug = montierter Typ aus Aufnahme + Schneide. Eine Schneide ist Komponente vieler KPW. |

## Modul `kern` – Produkt, Auftrag, Ressource, Person – die gemeinsamen Grundbegriffe

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Ressource** (`Ressource`) | – | Alles, was zur Fertigung Kapazität bereitstellt (Maschine, Kostenstelle, Mitarbeiter, Werkzeug). |  | dokumentiert |
| **Kostenstelle** (`Kostenstelle`) <br>*auch: KS* | Ressource | Organisations- und Kapazitätseinheit in Prodat. Bei den Maschinen ist die KS-Nummer gleich der Maschinennummer. | ksv (ks_abt) | dokumentiert |
| **Kopfkostenstelle** (`Kopfkostenstelle`) | Kostenstelle | Übergeordnete Kostenstelle, die Maschinen zur Kapazitätsüberwachung bündelt (z. B. EMCO). | ksv.ks_top_ksabt / ks_allg1 = 'Kopfkostenstelle' | dokumentiert |
| **Maschine** (`Maschine`) <br>*auch: Anlage* | Kostenstelle | Werkzeugmaschine; zugleich Prodat-Kostenstelle mit gleicher Nummer. |  | dokumentiert |
| **Mitarbeiter** (`Mitarbeiter`) | Ressource | Person mit Personalnummer (MA-Nr.). In der Ontologie nur als Rolle/Fähigkeit, ohne Namen und ohne einzelne MA-Nummern (Datenschutz; Kreyenberg hat keinen Betriebsrat). | llv (ll_minr) | dokumentiert |
| **Rolle** (`Rolle`) | – | Fachliche Rolle einer Person im Fertigungsablauf. |  | dokumentiert |
| **Produkt** (`Produkt`) | – | Oberbegriff für Artikel und physische Teile. |  | dokumentiert |
| **Artikel** (`Artikel`) <br>*auch: Artikelnummer, Teil* | Produkt | Stammdatensatz eines Teils/Materials in Prodat (Artikelnummer). | art (ak_nr) | dokumentiert |
| **Werkstoff** (`Werkstoff`) | – | Material des Artikels. | art.ak_mat | dokumentiert |
| **Zeichnung** (`Zeichnung`) | – | Technische Zeichnung mit Zeichnungsnummer und Index, ggf. mit Prüfblasen (Inventor-Stempel-PDF). | art.ak_znr / ak_idx | dokumentiert |
| **Prüfmerkmal** (`Merkmal`) <br>*auch: Prüfblase, Blase, Maß* | – | Einzelnes Maß/Merkmal der Zeichnung, gekennzeichnet durch eine nummerierte Prüfblase. |  | dokumentiert |
| **Werkstück** (`Werkstueck`) | Produkt | Physisches Teil in einem Bearbeitungszustand. |  | dokumentiert |
| **Rohteil (RT)** (`Rohteil`) <br>*auch: RT* | Werkstück | Unbearbeitetes Werkstück (z. B. Abschnitt von der Palette, WORKPIECE im ARC). |  | dokumentiert |
| **Fertigteil (FT)** (`Fertigteil`) <br>*auch: FT* | Werkstück | Fertig bearbeitetes Werkstück nach der GSP. |  | dokumentiert |
| **Reststück** (`Reststueck`) | Werkstück | Rest in der HSP (Portalauftrag 3). |  | dokumentiert |
| **Auftrag** (`Auftrag`) | – | Oberbegriff für Kunden-, interne und Fertigungsaufträge. |  | dokumentiert |
| **Fertigungsauftrag (ABK)** (`Fertigungsauftrag`) <br>*auch: ABK, Arbeitsbegleitkarte* | Auftrag | Arbeitsbegleitkarte: Auftrag, einen Artikel in einer Menge zu fertigen. | abk (ab_ix) | dokumentiert |
| **Arbeitsgang (Prodat)** (`PlanArbeitsgang`) <br>*auch: AG, Prodat-AG* | – | Arbeitsgang eines Fertigungsauftrags im ERP (AG-Nr. a2_n) mit Kostenstelle, Soll-Zeiten und Planterminen. NICHT der NC-Arbeitsgang. ⚠ nicht verwechseln mit NC-Arbeitsgang (Esprit-Operation). | ab2 (a2_id, a2_n) | dokumentiert |
| **Arbeitsplan (ASK)** (`Arbeitsplan`) | – | Fertigungsvariante eines Artikels mit Soll-AGs. | opl / op2 | dokumentiert |
| **Kundenauftragsposition** (`Kundenauftrag`) | Auftrag | Verkaufsauftragsposition (ag_lkn nicht '#'). | auftg | dokumentiert |
| **Materialposition** (`Materialposition`) | Auftrag | Materialbedarf einer ABK (ag_astat = 'I', ag_parentabk = ABK). | auftg (ag_astat='I') | bestätigt |
| **Bestellung** (`Bestellung`) | Auftrag | Einkaufsbestellung (ld_code E), interne Bestellung (I) oder Rahmen (R). | ldsdok | dokumentiert |
| **Wareneingang** (`Wareneingang`) | – | Zugang zu einer Bestellung. | wendat | dokumentiert |
| **Lagerbestand** (`Lagerbestand`) | – | Menge je Artikel und Lagerort, immer SUM(lg_anztot). | lag | dokumentiert |
| **Qualitätsabweichung (QAB)** (`Qualitaetsabweichung`) | – | Prüfauftrag / Abweichung mit Kosten und Entscheid. | qab | dokumentiert |
| **BDE-Rückmeldung** (`BDERueckmeldung`) <br>*auch: Stempelung* | – | Stempelung von Rüst- oder Fertigungszeit und Menge auf einen AG. | bdea | dokumentiert |
| **Standort (Werk)** (`Standort`) | – | Werk bzw. Fertigungsstandort, dem Kostenstellen, Maschinen und Bestände zugeordnet sind. |  | dokumentiert |

## Modul `maschine` – EMCO-Dreh-Fräszentren, Kanäle, Spindeln, Revolver, Portal, Steuerungsvariablen

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Dreh-Fräszentrum EMCO** (`DrehFraeszentrum`) | Maschine | EMCO Hyperturn/Twin mit Haupt- und Gegenspindel, Revolver und ggf. Frässpindel. |  | dokumentiert |
| **Maschinenkomponente** (`Maschinenkomponente`) | – | Baugruppe einer Maschine. |  | dokumentiert |
| **NC-Kanal** (`Kanal`) | – | Sinumerik-Kanal mit eigenem Programm. HT65: K1 Frässpindel, K2 unterer Revolver, K4 Portal. ⚠ nicht verwechseln mit Kostenstelle. |  | dokumentiert |
| **Spindel** (`Spindel`) | Maschinenkomponente | Rotierende Werkstück- oder Werkzeugspindel, gewählt mit SETMS(n). |  | dokumentiert |
| **Werkstückspindel** (`Werkstueckspindel`) | Spindel | Spindel, die das Werkstück spannt (HSP, GSP). |  | dokumentiert |
| **Werkzeugspindel** (`Werkzeugspindel`) | Spindel | Spindel, die ein Werkzeug antreibt (Frässpindel, angetriebene Werkzeuge). |  | dokumentiert |
| **Revolver** (`Revolver`) | Maschinenkomponente | Werkzeugrevolver mit Stationen (HT65: BMT55, 12 Stationen). |  | dokumentiert |
| **Revolverstation** (`RevolverStation`) | Maschinenkomponente | Platz im Revolver. Esprit-Station > 12 = zweiter Platz derselben Station (Doppelhalter). |  | dokumentiert |
| **Werkzeugmagazin** (`Werkzeugmagazin`) | Maschinenkomponente | Magazin der Frässpindel (HSK-A63). |  | dokumentiert |
| **Portallader** (`Portallader`) <br>*auch: Portal* | Maschinenkomponente | Beladeportal, gesteuert über Kanal 4 (PORTAL_DIENST). |  | dokumentiert |
| **Greifer** (`Greifer`) | Maschinenkomponente | Portalgreifer: RTG (Rohteilgreifer) und FTG (Fertigteilgreifer). |  | dokumentiert |
| **Ablageort** (`Ablageort`) | – | Ziel für entladene Teile: Palette, Stauband, Prüfteil. |  | dokumentiert |
| **Betriebsart (Customer Mask)** (`Betriebsart`) | – | Zyklusvariante: erstes Teil, Produktion, letztes Teil – gesteuert über _HSP/_GSP. |  | dokumentiert |
| **Steuerungsvariable** (`Steuerungsvariable`) | – | Variable der Sinumerik (R-Parameter, globale RG-Parameter, GUD). |  | dokumentiert |
| **R-Parameter** (`RParameter`) | Steuerungsvariable | Kanallokaler R-Parameter, z. B. R57 Hochdruck, R60 Z-Übergabe. ⚠ nicht verwechseln mit Globaler R-Parameter RG[n]. |  | dokumentiert |
| **Globaler R-Parameter RG[n]** (`RGParameter`) | Steuerungsvariable | Kanalübergreifender Parameter; Schnittstelle zwischen K1/K2 und Portal-Kanal K4. ⚠ nicht verwechseln mit R-Parameter. |  | dokumentiert |
| **GUD-Variable** (`GUDVariable`) | Steuerungsvariable | Globale Anwenderdaten, z. B. _HSP/_GSP aus der Customer Mask. |  | dokumentiert |
| **Nullpunktverschiebung** (`Nullpunkt`) | – | G54 (HSP) / G55 (GSP), berechnet in PARAMETER.SPF. |  | dokumentiert |
| **Portalauftrag** (`PortalAuftrag`) | – | Code in RG[30], den K1/K2 an das Portal schicken. |  | Vorschlag |
| **Handshake** (`Handshake`) | – | Vier-Phasen-Quittung RG[30]/RG[31] zwischen Maschine und Portal. |  | Vorschlag |

## Modul `werkzeug` – Werkzeuge, Halterketten, Schnittstellen, Inventar, Einstellmaße, Korrektur

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Werkzeug (CAM/NC)** (`Werkzeug`) <br>*auch: WZ, T-Nummer* | Ressource | Schneidwerkzeug mit Werkzeug-ID wie in Esprit und im NC (T="<ID>"), inkl. Einstellmaß. ⚠ nicht verwechseln mit Inventarposition, Werkzeug als Prodat-Artikel. |  | dokumentiert |
| **Werkzeug als Prodat-Artikel** (`WerkzeugArtikel`) | Artikel | Werkzeug als Lager-/Einkaufsartikel (Artikelklasse WKZ1001 …). ⚠ nicht verwechseln mit Werkzeug (CAM/NC). | art (ak_ac LIKE 'WKZ%') | dokumentiert |
| **Drehwerkzeug** (`Drehwerkzeug`) | Werkzeug (CAM/NC) | Werkzeug für Außen-/Innendrehen, Stechen, Gewinde. |  | dokumentiert |
| **Fräser** (`Fraeser`) | Werkzeug (CAM/NC) | Rotierendes Fräswerkzeug (Frässpindel oder angetrieben). |  | dokumentiert |
| **Bohrwerkzeug** (`Bohrwerkzeug`) | Werkzeug (CAM/NC) | Bohrer, Reibahle, Senker. Durchmesser nicht über Verschleiß korrigierbar. |  | dokumentiert |
| **Werkzeugkomponente** (`Werkzeugkomponente`) <br>*auch: Halter, Bauteil* | – | Einzelteil einer Halterkette. |  | dokumentiert |
| **Grundhalter BMT55 (starr)** (`Grundhalter`) | Werkzeugkomponente | Starrer Revolverhalter (WTO, Sauter, MT, EWS, Arno, Horn). |  | dokumentiert |
| **Angetriebener Halter** (`AngetriebenerHalter`) <br>*auch: AWZ* | Werkzeugkomponente | Angetriebenes Werkzeug (AWZ) radial/axial, z. B. WTO 420525027-55. |  | dokumentiert |
| **Klemmhalter** (`Klemmhalter`) | Werkzeugkomponente | Halter für Wendeschneidplatten; Name = WinTool-Syntax, z. B. A25-AL80-L-W08-IK. |  | dokumentiert |
| **Bohrstange** (`Bohrstange`) | Werkzeugkomponente | Innendrehhalter (I…-AL…). |  | dokumentiert |
| **Adapter/Reduzierbuchse** (`Adapter`) | Werkzeugkomponente | Zwischenstück, z. B. REDBU-D16, ER25-Vorbau. |  | dokumentiert |
| **Werkzeugfutter** (`Werkzeugfutter`) | Werkzeugkomponente | Spannt das Werkzeug: Schrumpffutter, Spannzangenfutter, Weldon. |  | dokumentiert |
| **Schrumpffutter** (`Schrumpffutter`) | Werkzeugfutter | HSK-A63-Schrumpffutter; Name trägt Ø und Auskraglänge A (SCHR-D16X75IK). |  | dokumentiert |
| **Spannzangenfutter** (`Spannzangenfutter`) | Werkzeugfutter | ER-/PG-Spannzangenfutter (PG10X120 → A = 120). |  | dokumentiert |
| **Wendeschneidplatte** (`Schneidplatte`) | Werkzeugkomponente | Wechselbare Schneide. |  | dokumentiert |
| **Werkzeugbaugruppe (Halterkette)** (`Werkzeugbaugruppe`) <br>*auch: Zusammenbau, Halterkette* | – | Grundhalter → Zwischenstücke → Werkzeug, wie in der .esprit gespeichert. |  | dokumentiert |
| **Werkzeugschnittstelle** (`Werkzeugschnittstelle`) | – | Mechanische Schnittstelle Maschine–Halter (BMT55, HSK-A63). |  | dokumentiert |
| **Inventarliste** (`Inventarliste`) | – | Excel-Bestandsliste Werk 2 (Inventar_HU, Grundhalter, AWZ, Spannzangen). |  | dokumentiert |
| **Inventarposition** (`Inventarposition`) | – | Physisch vorhandenes Bauteil mit Ident-Nr., Hersteller, Artikelnr., Zustand, Bestand. ⚠ nicht verwechseln mit Werkzeug (CAM/NC). |  | dokumentiert |
| **Werkstückspannmittel** (`Werkstueckspannmittel`) | – | Spannt das Werkstück: Spannzange SK65BZI/SK45BZI/SKZ100BZ, Backen. |  | dokumentiert |
| **Korrekturregister** (`Korrekturregister`) <br>*auch: D-Nummer, Schneide* | – | Werkzeug + D-Nummer; getrennte D = getrennt korrigierbar. |  | dokumentiert |
| **Korrekturregel** (`Korrekturregel`) | – | Formel Merkmalsart → Verschleißkorrektur (ΔX, ΔZ, ΔR, ΔL), Ziel Toleranzmitte. |  | dokumentiert |
| **Plausibilitätsprüfung** (`Plausibilitaetspruefung`) | – | Automatischer Prüfpunkt in gen.py (z. B. Einstellmaß = 0). |  | dokumentiert |

## Modul `nc_cam` – Esprit, ARC-Archiv, NC-Programme, NC-Arbeitsgänge, Synchronisation

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Datei** (`Datei`) | – | Datei als Informationsträger. |  | dokumentiert |
| **Esprit-Dokument (.esprit)** (`EspritDokument`) | Datei | Binärer ESPRIT-EDGE-Container: Werkzeugtechnologie, Halterketten, Parasolid-Modell, Features. |  | dokumentiert |
| **ARC-Archiv (.arc)** (`ARCArchiv`) | Datei | Sinumerik-Archiv aus dem EMCO-Postprozessor (latin-1, Abschnitte %_N_…). |  | dokumentiert |
| **NC-Programm** (`NCProgramm`) | Datei | NC-Programm einer Maschine: Sinumerik (.MPF/.SPF), Heidenhain Klartext (.H) oder DIN/ISO (.I). In FINDUS je NC-Programmnummer (Sammlung ncprogramme) mit Programmständen (interner Index), Werkzeugliste und Prüfbericht; die Datei selbst speichert FINDUS (noch) nicht. |  | dokumentiert |
| **Hauptprogramm (.MPF)** (`Hauptprogramm`) | NC-Programm | z. B. 1_MAIN_MPF (K1), 2_MAIN_MPF (K2), PORTAL_DIENST.MPF (K4). |  | dokumentiert |
| **Unterprogramm (.SPF)** (`Unterprogramm`) | NC-Programm | z. B. PARAMETER_SPF, TOOLLIST_SPF, PORTAL_AUFTRAG.SPF. |  | dokumentiert |
| **Werkzeugliste** (`Werkzeugliste`) | Datei | TOOLLIST_SPF im ARC bzw. .prnx-Report aus Esprit. |  | dokumentiert |
| **Esprit-Werkzeugreport (.prnx)** (`PRNXReport`) | Werkzeugliste | DevExpress-Druckvorschau, gzip-XML. |  | dokumentiert |
| **Halter-/Adaptermodul (.gdml)** (`GDMLModul`) | Datei | XML mit Montagepunkten HA_x/TA_x und Facettengeometrie. |  | dokumentiert |
| **Parasolid-Modell (.x_b)** (`ParasolidModell`) | Datei | Aus der .esprit extrahiertes 3D-Modell. |  | dokumentiert |
| **Postprozessor** (`Postprozessor`) | – | Erzeugt das ARC aus Esprit; Name steht im Programmkopf. |  | dokumentiert |
| **Esprit-Kundenmakro** (`Kundenmakro`) | – | Makro, das Portalaufrufe und RG-Steuerung ins NC schreibt (PARKEN, ENTLADEN, BELADEN, ZYKLUSENDE). |  | Vorschlag |
| **NC-Arbeitsgang (Esprit-Operation)** (`NCArbeitsgang`) <br>*auch: Operation, AG (im Rüstblatt)* | – | Block GROUP_BEGIN(0,"NNN: Name") … GROUP_END mit aktivem Werkzeug. NICHT der Prodat-AG. ⚠ nicht verwechseln mit Arbeitsgang (Prodat). |  | dokumentiert |
| **Bearbeitungszyklus** (`Zyklus`) | – | Sinumerik-Zyklus, z. B. CYCLE81/82 (Bohren, MCALL), CYCLE800 (Schwenken). |  | dokumentiert |
| **Synchronmarke WAITM** (`Synchronmarke`) | – | WAITM(n,1,2): Wartemarke zwischen K1 und K2; erzeugt Esprit. Nie mit K4. |  | bestätigt |
| **Synchronabschnitt** (`Synchronabschnitt`) | – | Bereich zwischen zwei WAITM; Taktzeit = Summe des längeren Kanals je Abschnitt. |  | dokumentiert |
| **Schnittdaten** (`Schnittdaten`) | – | vc/n, f, Vorschubart G94/G95/G96, LIMS. |  | dokumentiert |
| **NC-Programmnummer** (`NCProgrammnummer`) | – | Wird im Prodat-Modul „NC-Programmnummer“ fortlaufend je VF-Kostenstellengruppe vergeben (z. B. AB0001, AB0002) und in ASK und ABK geschrieben; die WinTool-NC-Mappe heißt genauso. |  | dokumentiert |
| **NC-Lebenslauf** (`NCLebenslauf`) | Dokument | Änderungsprotokoll eines NC-Programms; Änderungen an der Maschine werden mit Namenskürzel eingetragen. |  | dokumentiert |
| **Spindelbelegung** (`Spindelbelegung`) | – | Welche Werkstückspindel (HSP/GSP) ein NC-Arbeitsgang nutzt und wie: drehend (G96/G95, SETMS) oder positioniert (SPOS/C-Achse, TRANSMIT). |  | dokumentiert |
| **VF-Zyklustrigger (;VFSTART; / ;VFENDE;)** (`VFZyklusTrigger`) | – | Kommentarmarken im NC-Programm („BITTE NICHT LOESCHEN“). Beim Abarbeiten wird ein Trigger an VF gemeldet, damit VF Beginn und Ende eines Zyklus kennt und die Stückzahl explizit zählt. Für die Werkzeugliste ohne Bedeutung; mit der Ablösung von VF braucht es einen Nachfolger, falls die Zykluszählung weiter gebraucht wird. |  | bestätigt |
| **Programmstand (interner Index)** (`Programmstand`) | – | Inhaltlich eigene Fassung eines NC-Programms, erkannt an der Prüfsumme (SHA-256 über den Text, Zeilenenden und Leerzeichen am Zeilenende egal). Bekommt einen fortlaufenden internen Index 1, 2, 3 … je NC-Nummer, mit Quelle (Programmierer oder Maschine X), Basis-Index, Werkzeugliste und Prüfbericht. Nicht verwechseln mit dem Zeichnungs-/ABK-Index. ⚠ nicht verwechseln mit NC-Programmnummer. |  | Vorschlag |

## Modul `dokumente` – Rüstblatt, Werkzeugraum, Korrekturliste, Merkmalszeichnung, Skripte

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Dokument** (`Dokument`) | – | Erzeugte Unterlage (HTML/PDF/JSON). |  | dokumentiert |
| **Rüstblatt (Einrichter)** (`Ruestblatt`) <br>*auch: Einrichterunterlage* | Dokument | 4 A4-Blätter: Spannung+Ablauf, Revolverplan+Magazin, Arbeitsgänge+Taktzeit, Synchronplan+Prüfpunkte+Freigabe. |  | dokumentiert |
| **Werkzeugraum-Unterlage** (`Werkzeugraumunterlage`) | Dokument | Deckblatt + je Werkzeug (HSK-A63) bzw. Revolverstation (BMT55) eine Karte. |  | dokumentiert |
| **Werkzeugkarte** (`Werkzeugkarte`) | Dokument | Zusammenbauzeichnung, Stückliste mit Inventar, Soll/Ist-Felder, Prüfpunkte. |  | dokumentiert |
| **Korrekturliste** (`Korrekturliste`) | Dokument | Je Korrekturregister: Merkmale, Achse, Formel, mitbeeinflusste Merkmale. |  | dokumentiert |
| **Zeichnung „Merkmale nach Werkzeug“** (`Merkmalszeichnung`) | Dokument | Zeichnung, jede Prüfblase in der Farbe des fertigenden Werkzeugs + Legende. |  | dokumentiert |
| **Merkmal-Zuordnung (zuordnung.json)** (`MerkmalZuordnung`) | Dokument | Blase → Werkzeug, AG, Sicherheit; geprüft gespeichert unter claude/merkmale/. |  | dokumentiert |
| **Zuordnungssicherheit** (`Zuordnungssicherheit`) | – | s = sicher, w = wahrscheinlich, u = unsicher, offen. |  | dokumentiert |
| **Layoutkonfiguration (layout.json)** (`Layoutkonfiguration`) | Dokument | Gestaltung, vom Anwender änderbar. |  | dokumentiert |
| **Skript** (`Skript`) | Datei | Python-Baustein der Rüstblatt-Pipeline. |  | dokumentiert |
| **Parallellaufanalyse** (`Parallellaufanalyse`) | Dokument | Zeiten je Synchronabschnitt und Kanal, Wartezeiten, Umsortierungsvorschlag nach Spindelbelegung. |  | dokumentiert |

## Modul `planung` – Prodat-ERP, Plantafel, Bedarf/Deckung, Schichten, Personal, Grafana-Alarme

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Plantafel** (`Plantafel`) | – | Kapazitäts- und Reihenfolgeplanung je Maschine; eigene Version in Grafana ersetzt PRODAT-Plantafel. |  | dokumentiert |
| **Bedarf** (`Bedarf`) | – | Kundenbedarf oder Materialbedarf anderer ABKs mit Termin und Menge. |  | dokumentiert |
| **Deckung** (`Deckung`) | – | Lagerbestand bzw. offene ABK/Bestellung, die kumuliert einen Bedarf deckt. |  | dokumentiert |
| **Ampelstatus** (`Ampelstatus`) | – | Terminstatus eines AG in der Plantafel. |  | dokumentiert |
| **Materiallage** (`Materiallage`) | – | lagernd / bestellt / fehlt je ABK. |  | dokumentiert |
| **Schicht** (`Schicht`) | – | Zeitfenster mit/ohne Personal. |  | dokumentiert |
| **Fähigkeit** (`Faehigkeit`) | – | Rüsten oder Bedienen bestimmter Maschinen mit Faktor. |  | dokumentiert |
| **Transportzeit** (`Transportzeit`) | – | Zuschlag zwischen AGs (intern/extern). |  | dokumentiert |
| **Problemregel** (`Problemregel`) | – | Serverseitige Regel, die ein Problem als Alarm meldet (alarm_probleme.sql). |  | dokumentiert |
| **Grafana-Dashboard** (`GrafanaDashboard`) | Dokument | Dashboard in Grafana 11.4. |  | dokumentiert |
| **Grafana-Datenquelle** (`Datenquelle`) | – | Datasource, z. B. PostgreSQL Prodat lesend. |  | dokumentiert |
| **Benachrichtigungskanal** (`Benachrichtigungskanal`) | – | Contact Point, z. B. Microsoft Teams Workflow-Webhook. |  | dokumentiert |
| **VF-AG-Status** (`VFAGStatus`) | – | Status eines Arbeitsgangs zwischen Prodat und ValueFacturing (per SOAP), z. B. „Programm wird erstellt“, „Neu“. |  | dokumentiert |

## Modul `findus` – FINDUS: Werkzeugpass, Exemplare mit Chip, Messwerte, Einsatz, Systemlandschaft und Schnittstellen

| Begriff (ID) | Oberbegriff | Definition | Prodat | Status |
|---|---|---|---|---|
| **Komplettwerkzeug (KPW)** (`Komplettwerkzeug`) <br>*auch: KPW, KPW-Nummer, Komplettwerkzeugnummer* | Werkzeugbaugruppe (Halterkette) | Typ eines zusammengebauten Werkzeugs mit eindeutiger KPW-ID (laut Prozessdoku Fräserei 6-stellig; WinTool-Handout nannte 5-stellig – prüfen): Stückliste aus Komponenten plus Sollgeometrie. Beschreibt WAS gebaut wird, nicht das einzelne Stück. ⚠ nicht verwechseln mit Werkzeugexemplar (physische ID). |  | Vorschlag |
| **Werkzeugexemplar (physische ID)** (`Werkzeugexemplar`) <br>*auch: Exemplar, phys. ID, physisches Werkzeug* | – | Ein real zusammengebautes Komplettwerkzeug, eindeutig über die Chip-UID. Trägt Messwerte und Einsatzhistorie vom Zusammenbau bis zum Zerlegen. ⚠ nicht verwechseln mit Komplettwerkzeug (KPW), Inventarposition. |  | Vorschlag |
| **RFID-Chip (Neosid NeoTAG)** (`RFIDChip`) <br>*auch: Chip, Datenträger, Tag* | – | HF-Datenträger 13,56 MHz, ISO/IEC 15693, NFC Forum Type 5 am Halter. FINDUS nutzt nur die feste UID als Identität; Messdaten liegen führend in der Datenbank. |  | Vorschlag |
| **Messwert** (`Messwert`) | – | Messung eines Exemplars (Länge Z/X, Radius, Verschleiß, Standzeit) mit Zeitpunkt und Quelle (Zoller, Steuerung, manuell). Wird nie überschrieben, nur ergänzt. |  | Vorschlag |
| **Einsatz** (`Einsatz`) | – | Aufenthalt eines Werkzeugexemplars auf einer Maschine von–bis, mit T-Nummer, ABK/AG, Reststandzeit vorher/nachher, Verschleiß und Zustand beim Ausbau sowie der geplanten Standzeit (min) aus dem Auftrag. Der Server öffnet ihn, sobald das Exemplar auf eine Maschine kommt, und schließt ihn, sobald es sie verlässt. Ohne Personenbezug. Ersetzt die WinTool-/VF-Sicht 'Werkzeug in Maschine'. |  | bestätigt |
| **Werkzeugpass** (`Werkzeugpass`) | Dokument | Sicht auf ein Exemplar: aktuelle Messwerte, aktueller Ort, Messhistorie. Ziel: jederzeit wissen, welche Messwerte ein zusammengebautes Werkzeug hat – auch außerhalb der Maschine. |  | Vorschlag |
| **Lagerort (Werkzeugraum)** (`Lagerort`) | – | Ort außerhalb der Maschine als Baum Bereich → Regal → Fach (Code z. B. A-03-02 = Regal A, Ebene 3, Platz 2). Gebucht wird auf jeden Knoten, fein (Fach mit QR) dort, wo gesucht wird, grob (Regal) für Vorbereitungs- und Rückgaberegal. FINDUS-Sammlung orte; Code nur Großbuchstaben, Ziffern und -, nicht nur Ziffern (= Maschine), nicht RK-…. |  | bestätigt |
| **Buchung (Journal)** (`Buchung`) | – | Protokollierter Vorgang: Zusammenbau, Messung, Auftrag, Rückgabe, Umlagerung, Zerlegen, Nachbuchen. Mit Zeitpunkt und Person (nur ID). |  | Vorschlag |
| **IT-System** (`ITSystem`) | – | Software/Plattform in der Werkzeug- und Fertigungsdatenkette. |  | dokumentiert |
| **Datenschnittstelle** (`Datenschnittstelle`) | – | Technischer Zugang zu einer Steuerung oder einem System (OPC UA, CMI, Netzlaufwerk, ODBC). |  | dokumentiert |
| **Werkzeugbedarf (Brutto/Netto)** (`Werkzeugbedarf`) | – | Brutto = alle Werkzeug-IDs aus den TOOL CALL-Sätzen des NC-Programms; Netto = Brutto minus Inhalt des Werkzeugmagazins der Kostenstelle. Netto wird ausgelagert, montiert, vermessen, bereitgestellt. |  | dokumentiert |
| **Fremd-ID eines Komplettwerkzeugs** (`FremdID`) | – | Kennung desselben Komplettwerkzeugs in einem anderen System (hyperMILL, Esprit, WinTool). Zuordnung KPW-ID ↔ Fremd-ID je System, eindeutig pro System. |  | Vorschlag |
| **Verbrauchswerkzeug (schneidende Komponente)** (`Verbrauchswerkzeug`) | Werkzeug als Prodat-Artikel | Schneidende Komponente, die verbraucht und nachgebucht wird: Bohrer, Senker, Reibahle, Fräser, Gewindewerkzeug, Wende-, Stech- und Gewindeplatte. Lager-Artikel mit Bestand, ohne Chip. ⚠ nicht verwechseln mit Komplettwerkzeug (KPW), Werkzeugexemplar (physische ID). |  | dokumentiert |
| **Werkzeugausgabesystem (Hänel)** (`AusgabeSystem`) | – | Lagerautomat mit Tableaus und Fächern; führt den physischen Bestand der Verbrauchswerkzeuge in HU. |  | dokumentiert |
| **Importlauf** (`Importlauf`) | – | Ein Lauf eines Imports aus einer Quelle (WinTool, Prodat-Aufträge, Verbrauchswerkzeuge) mit Zählern neu / geändert / unverändert / entfallen / wieder da / abgelehnt und Änderungsprotokoll je Datensatz. Tabelle findus.importlauf, Änderungen in findus.importaenderung. |  | dokumentiert |
| **Importquelle** (`Importquelle`) | – | System, aus dem FINDUS Stammdaten übernimmt. Jede Quelle führt eine feste Menge von Sammlungen; ein Datensatz gehört genau einer Quelle. |  | dokumentiert |
| **Datenqualitätsregel** (`Datenqualitaetsregel`) | Plausibilitätsprüfung | Regel des Regelkatalogs (DQ01 …) mit Schwere (Fehler, Warnung, Hinweis) und zuständiger Rolle. Läuft über die ganze FINDUS-Datenbank nach jedem Import, stündlich im Server und auf Abruf. |  | dokumentiert |
| **Befund (Datenqualität)** (`Befund`) | – | Ergebnis einer Datenqualitätsregel für einen Datensatz, mit erstmals / zuletzt / erledigt. Tabelle findus.befund; Grafana-Sichten v_befund_offen, v_befund_je_regel. |  | dokumentiert |
| **Rüstkiste (Ladungsträger)** (`Ruestkiste`) <br>*auch: Kiste, RK, Ladungsträger* | – | Kiste, in der die Werkzeuge eines Auftrags bereitgestellt werden. Eindeutige Nummer RK-00001 … aus dem FINDUS-Nummerngenerator, QR-Etikett. Wird zufällig gewählt und ist nicht maschinengebunden; während der Nutzung an genau einen Auftrag/AG gebunden, ein Auftrag kann mehrere Kisten haben. Steht auf einem Lagerort oder an einer Maschine; wird sie umgelagert, wandert ihr Inhalt mit. ⚠ nicht verwechseln mit Lagerort (Werkzeugraum). |  | bestätigt |
| **Kennung (QR / RFID)** (`Kennung`) | – | Lesbares Kennzeichen eines Objekts, getrennt von seiner Nummer: QR-Text (FINDUS:RK:00017, FINDUS:ORT:A-03-02, FINDUS:MA:7044) oder später RFID-UID. Ein Objekt kann mehrere Kennungen haben; eine Kennung gehört genau einem Objekt. Der Typ im QR-Text sagt der App, was gescannt wurde. ⚠ nicht verwechseln mit RFID-Chip (Neosid NeoTAG). |  | Vorschlag |
| **Nummernkreis** (`Nummernkreis`) | – | Fortlaufende Nummernvergabe im FINDUS-Server (Präfix, Stellen, Zähler): Rüstkisten RK-00001, KPW-Nummern (Start erst nach Festlegung), Messaufträge 9xxxxxxx, Lagerbelege FINDUS-00001. |  | Vorschlag |
| **Reservierung** (`Reservierung`) | – | Ein vorhandenes, gemessenes Werkzeugexemplar ist für Auftrag/AG vorgesehen. Grundlage dafür, nicht jedes Mal neu zu montieren und einzumessen. |  | Vorschlag |
| **Beipack** (`Beipack`) | – | Ersatzschneiden bzw. -komponenten, die nach prognostiziertem Verbrauch in die Rüstkiste gelegt werden. Lagerabgang auf KST/ABK, an die Kiste gebunden; Rückgabe mit Bezug auf Auftrag und Kiste. |  | Vorschlag |
| **Schneide (Lagereinheit)** (`Schneide`) <br>*auch: Schneidecke* | – | Zähleinheit für Wendeschneidplatten neben Stück: Bestand in Schneiden = neue Platten × Schneiden je Platte + freie Schneiden angebrauchter Platten. Schneidenzahl aus der ISO-1832-Bezeichnung vorgeschlagen (Grundform: C/D/V/K 2, T/W 3, S 4 Ecken je Seite; N…G/M beidseitig) und je Artikel bestätigt. |  | bestätigt |
| **Rüstfoto** (`Ruestfoto`) <br>*auch: Foto, Spannfoto* | – | Foto einer Rüstsituation (Aufspannung, Vorrichtung, Nullpunkt …), aufgenommen mit dem Handy beim Rüsten. Hängt an Artikel + Arbeitsgang (die Aufspannung ergibt sich aus dem AG), optional an der Maschine der Aufnahme und an einer Vorrichtung. Steht beim nächsten Auftrag mit demselben Artikel und AG unter „Rüsten“. Nummer F-000001 …; nie gelöscht, nur veraltet; ein Hauptfoto je Artikel + AG. FINDUS-Sammlung fotos, Bild als Datei im Foto-Ordner. ⚠ nicht verwechseln mit Rüstblatt (Einrichter). |  | bestätigt |
| **Rüsthinweis** (`RuestHinweis`) <br>*auch: Hinweis vom letzten Rüsten, Notiz* | – | Kurzer Text zu Artikel + AG oder Vorrichtung, mit oder ohne Foto (z. B. „Spanndruck 30 bar“). Gleiche Ablage wie das Rüstfoto, nur ohne Bilddatei. |  | bestätigt |
| **Foto-Tag** (`FotoTag`) | – | Feste Schlagwortliste für Rüstfotos (erster Entwurf): Aufspannung, Vorrichtung, Spannmittel/Backen, Nullpunkt/Bezug, Anschlag/Ausrichtung, Werkzeugsituation, Achtung/Kollision, Messen/Prüfen, Fertigteil. Mehrere je Foto; dienen als Filter in der Rüstansicht. |  | Vorschlag |
| **Vorrichtung** (`Vorrichtung`) <br>*auch: Spannvorrichtung, VR* | – | Spannvorrichtung mit eigener Prodat-Artikelnummer, von FINDUS mitverfolgt wie eine Rüstkiste: steht auf einem Lagerort oder an einer Maschine, QR-Etikett FINDUS:VR:<Artikelnummer>, weitere Kennungen (RFID) möglich. Für welche Artikel/AG sie benutzt wird, ergibt sich aus den Rüstfotos. FINDUS-Sammlung vorrichtungen. ⚠ nicht verwechseln mit Rüstkiste (Ladungsträger). |  | bestätigt |
| **Werkzeugtabellenzeile (Übertragung)** (`Werkzeugtabellenzeile`) | – | Zeile für die Werkzeugtabelle einer Steuerung, die FINDUS beim Ein- oder Ausbau anlegt: Name = KPW, T, Länge, Radius, Verschleiß DL/DR bzw. Freigabe beim Ausbau. Status vorbereitet → geschrieben (sobald LSV2/OPC UA angebunden sind). Sammlung uebertragungen, schreibt nur der Server. |  | Vorschlag |
| **Ersatzanforderung (Eilanforderung)** (`Ersatzanforderung`) | – | Anforderung eines Ersatz-KPW für eine Maschine bei Bruch oder vorzeitigem Verschleiß (ersatz.py, Sammlung anforderungen, Nummer EA-00001, schreibt nur der Server). Felder: KPW, Maschine, Platz, Revolver, ABK/AG, Grund, Maschine steht, Standmenge, Notiz, Status (offen, in Arbeit, bereitgestellt, erledigt, storniert) mit Zeiten, Lösung (Exemplar oder neu bauen), Verlauf. Ohne Personenbezug. Grafana v_ersatzanforderung, v_ersatzanforderung_je_kpw (Migration 0007). |  | dokumentiert |
| **Rüstplan** (`Ruestplan`) <br>*auch: Rüstblatt (Excel), Einrichteblatt* | – | Was beim Rüsten eines Artikels an einer Maschine gilt: Spannung je Kanal/Spindel, Werkzeuge je Platz (Revolver mit 12 Stationen, innen 1–12, außen 13–24; Magazin der Frässpindel), Ausspannlänge, Soll-Standzeit, Portal, Prüfmittel, Änderungen. Schlüssel Artikel + Zeichnungsindex + Maschine + NC-Programm. Fassungen mit internem Index; jede Fassung merkt sich den internen Index des NC-Programms an der Maschine. Sammlung ruestplaene (ruestplan.py). ⚠ nicht verwechseln mit Rüstblatt (Einrichter). |  | bestätigt |
| **Tastersystem (Messtaster-Rezept)** (`Tastersystem`) <br>*auch: Taster-Konfiguration, Sterntaster (wenn mit Würfel)* | – | Aufbau eines Zeiss-Messtasters aus Tasterelementen: Wechselteller, Verlängerungen, Würfel mit Taststiften je Richtung (Sterntaster) oder ein einzelner Taststift. Hat Antastelemente mit Nummer und Richtungsname (1_-Z, 2_+Y, 3_+X, 4_-Y, 5_-X). Gleiche Elemente in gleicher Richtung ergeben dasselbe System. Sammlung taster_systeme (messtaster.py), angelegt über den Konfigurator. ⚠ nicht verwechseln mit Komplettwerkzeug (KPW). |  | Vorschlag |
| **Messtaster (Exemplar)** (`Messtaster`) <br>*auch: Taster-Exemplar* | – | Ein vorhandener Taster eines Tastersystems, ohne RFID über seine Nummer (TE-00001) geführt: Ort (Lagerort oder Messmaschine), Status (frei, im Einsatz, gesperrt, ausgemustert), Kalibrierhistorie je Antastelement, Wechselhistorie. Sammlung taster_exemplare. |  | Vorschlag |

## Beziehungen

| ID | Bedeutung | von | nach | Prodat |
|---|---|---|---|---|
| `fertigtArtikel` | fertigt Artikel – ABK → Fertigungsartikel. | Fertigungsauftrag (ABK) | Artikel | abk.ab_ap_nr |
| `hatArbeitsgang` | hat Arbeitsgang – ABK → AG. | Fertigungsauftrag (ABK) | Arbeitsgang (Prodat) | ab2.a2_ab_ix |
| `geplantAuf` | geplant auf – Plan-KS des AG: COALESCE(a2w_oks, a2_ks). | Arbeitsgang (Prodat) | Kostenstelle | ab2_wkstplan.a2w_oks / ab2.a2_ks |
| `hatVorgaenger` | hat Vorgänger – Vorheriger AG derselben ABK. | Arbeitsgang (Prodat) | Arbeitsgang (Prodat) |  |
| `deckt` | deckt – Zuordnung Deckung → frühester gedeckter Bedarf. | Deckung | Bedarf |  |
| `bedarfFuer` | Bedarf für – Artikel des Bedarfs. | Bedarf | Artikel |  |
| `rueckgemeldetAuf` | rückgemeldet auf – bdea.ba_ix = a2_ab_ix AND ba_op = a2_n. | BDE-Rückmeldung | Arbeitsgang (Prodat) | bdea.ba_ix, ba_op |
| `gehoertZuKopfkostenstelle` | gehört zu Kopfkostenstelle – Bündelung zur Kapa-Überwachung. | Maschine | Kopfkostenstelle | ksv.ks_top_ksabt |
| `beschreibtArtikel` | beschreibt Artikel – Zeichnung gehört zum Artikel. | Zeichnung | Artikel |  |
| `ersetzt` | ersetzt – Neue Zeichnung ersetzt ältere (z. B. ZN103458_c ersetzt ZN102421). | Zeichnung | Zeichnung |  |
| `hatMerkmal` | hat Merkmal – Prüfblase auf der Zeichnung. | Zeichnung | Prüfmerkmal |  |
| `fertigbearbeitetVon` | fertig bearbeitet von – Werkzeug, das das Maß fertig erzeugt (Farbe in der Merkmalszeichnung). | Prüfmerkmal | Werkzeug (CAM/NC) |  |
| `entstehtIn` | entsteht in – NC-Arbeitsgang, der das Merkmal fertigt. | Prüfmerkmal | NC-Arbeitsgang (Esprit-Operation) |  |
| `korrigierbarUeber` | korrigierbar über – Register, über das das Maß korrigiert wird. | Prüfmerkmal | Korrekturregister |  |
| `beeinflusst` | beeinflusst (mitverschoben) – Merkmale mit gleichem Register und gleicher Achse verschieben sich mit. | Prüfmerkmal | Prüfmerkmal |  |
| `zuordnungSicherheit` | Zuordnungssicherheit – s/w/u/offen. | Prüfmerkmal | Zuordnungssicherheit |  |
| `hatKanal` | hat Kanal – NC-Kanäle der Maschine. | Maschine | NC-Kanal |  |
| `hatKomponente` | hat Komponente – Spindeln, Revolver, Magazin, Portal. | Maschine | Maschinenkomponente |  |
| `steuert` | steuert – Kanal → gesteuerte Komponente. | NC-Kanal | Maschinenkomponente |  |
| `hatStation` | hat Station – Stationen des Revolvers. | Revolver | Revolverstation |  |
| `hatSchnittstelle` | hat Schnittstelle – Revolver/Magazin/Halter → BMT55 bzw. HSK-A63. | beliebig | Werkzeugschnittstelle |  |
| `bestuecktMit` | bestückt mit – Station oder Magazinplatz → Baugruppe. | beliebig | Werkzeugbaugruppe (Halterkette) |  |
| `bestehtAus` | besteht aus – Reihenfolge Grundhalter → Zwischenstücke. | Werkzeugbaugruppe (Halterkette) | Werkzeugkomponente |  |
| `traegtWerkzeug` | trägt Werkzeug – Schneidwerkzeug am Ende der Kette. | Werkzeugbaugruppe (Halterkette) | Werkzeug (CAM/NC) |  |
| `entsprichtInventar` | entspricht Inventarposition – Zuordnung Esprit-Halter → Bestand (komponenten.match). Mehrdeutig möglich. | Werkzeugkomponente | Inventarposition |  |
| `stehtIn` | steht in – Quelle der Position. | Inventarposition | Inventarliste |  |
| `zuletztAn` | zuletzt an – Spalte „Kostenstelle“ in Inventar_AWZ. | Inventarposition | Maschine |  |
| `hatRegister` | hat Korrekturregister – D-Nummern des Werkzeugs. | Werkzeug (CAM/NC) | Korrekturregister |  |
| `nutztWerkzeug` | nutzt Werkzeug – Aktives Werkzeug (erstes T im Block; Folge-AG erben). | NC-Arbeitsgang (Esprit-Operation) | Werkzeug (CAM/NC) |  |
| `laeuftInKanal` | läuft in Kanal – K1 oder K2. | NC-Arbeitsgang (Esprit-Operation) | NC-Kanal |  |
| `bearbeitetAn` | bearbeitet an – HSP oder GSP (G54/G55, CH1/CH2 im Namen). | NC-Arbeitsgang (Esprit-Operation) | Werkstückspindel |  |
| `liegtInAbschnitt` | liegt in Abschnitt – max(aktueller Abschnitt, WAITM vor der MSG-Zeile). | NC-Arbeitsgang (Esprit-Operation) | Synchronabschnitt |  |
| `nutztZyklus` | nutzt Zyklus – Verwendete Zyklen. | NC-Arbeitsgang (Esprit-Operation) | Bearbeitungszyklus |  |
| `hatSchnittdaten` | hat Schnittdaten | NC-Arbeitsgang (Esprit-Operation) | Schnittdaten |  |
| `enthaeltProgramm` | enthält Programm – Abschnitte %_N_…. | ARC-Archiv (.arc) | NC-Programm |  |
| `erzeugtAus` | erzeugt aus – Herkunft eines Artefakts (ARC aus Esprit, Rüstblatt aus ARC …). | beliebig | beliebig |  |
| `erzeugtVon` | erzeugt von – Skript, das das Dokument/die Datei erzeugt. | beliebig | Skript |  |
| `ruftAuf` | ruft auf – Unterprogrammaufruf. | NC-Programm | NC-Programm |  |
| `schreibt` | schreibt Variable – Programm/Kanal/Makro schreibt Variable. | beliebig | Steuerungsvariable |  |
| `liest` | liest Variable – Programm/Kanal liest Variable. | beliebig | Steuerungsvariable |  |
| `laeuftIn` | läuft in Kanal – Programm → Kanal. | NC-Programm | NC-Kanal |  |
| `hatFaehigkeit` | hat Fähigkeit | Rolle | Fähigkeit |  |
| `faehigkeitFuer` | Fähigkeit für | Fähigkeit | Maschine |  |
| `liestAus` | liest aus | Grafana-Dashboard | Grafana-Datenquelle |  |
| `meldetUeber` | meldet über | Problemregel | Benachrichtigungskanal |  |
| `definiertIn` | definiert in – Projektdokument mit der ausführlichen Beschreibung. | beliebig | Dokument |  |
| `istExemplarVon` | ist Exemplar von – Exemplar → KPW-Typ. | Werkzeugexemplar (physische ID) | Komplettwerkzeug (KPW) |  |
| `hatChip` | hat Chip – Identität des Exemplars. | Werkzeugexemplar (physische ID) | RFID-Chip (Neosid NeoTAG) |  |
| `hatMesswert` | hat Messwert – Alle Messungen, chronologisch. | Werkzeugexemplar (physische ID) | Messwert |  |
| `hatEinsatz` | hat Einsatz – Aufenthalte; genau einer ohne Ende = aktueller Ort. | Werkzeugexemplar (physische ID) | Einsatz |  |
| `einsatzAn` | Einsatz an – Maschine oder Lagerort. | Einsatz | beliebig |  |
| `einsatzFuer` | Einsatz für – ABK, für die das Exemplar bereitgestellt/eingesetzt wurde. | Einsatz | Fertigungsauftrag (ABK) |  |
| `gemessenMit` | gemessen mit – Quelle: Zoller, Steuerung (über OPC UA) oder manuell. | Messwert | IT-System |  |
| `ersetztDurch` | wird ersetzt durch – Geplante Ablösung. | IT-System | IT-System |  |
| `angebundenUeber` | angebunden über – System/Maschine → Schnittstelle. | beliebig | Datenschnittstelle |  |
| `hatNCProgramm` | hat NC-Programm – Die NC-Programmnummer steht in Prodat am Arbeitsgang der ABK. | Arbeitsgang (Prodat) | NC-Programm | ab2.a2_ncnr |
| `hatFremdID` | hat Fremd-ID – Abgleich der KPW-ID mit den IDs in hyperMILL und Esprit. | Komplettwerkzeug (KPW) | Fremd-ID eines Komplettwerkzeugs |  |
| `amStandort` | am Standort – Zuordnung einer Kostenstelle/Maschine zu einem Werk. | Kostenstelle | Standort (Werk) |  |
| `festVerbundenMit` | fest verbunden mit – Beim Initialisieren wird der Chip einmal fest mit einer physischen Aufnahme (Spindelseite, z. B. PG10X80, SCHR-D8X80-IK) verbunden. Die Verbindung bleibt über alle Aufbauten bestehen. | RFID-Chip (Neosid NeoTAG) | Inventarposition |  |
| `aufgebautAuf` | aufgebaut auf – Das Exemplar ist die aktuelle Montage eines Komplettwerkzeugs auf einer Aufnahme mit Chip. Pro Aufnahme höchstens ein Exemplar gleichzeitig. | Werkzeugexemplar (physische ID) | Inventarposition |  |
| `belegt` | belegt Spindel – Spindel und Art der Nutzung. | NC-Arbeitsgang (Esprit-Operation) | Spindelbelegung |  |
| `liegtIn` | liegt in – Platz im Hänel: Tableau + Fach (z. B. T7 F7/7); ein Artikel kann mehrere Plätze haben. | Verbrauchswerkzeug (schneidende Komponente) | Werkzeugausgabesystem (Hänel) |  |
| `verbautIn` | verbaut in – Komplettwerkzeuge, deren WinTool-Stückliste die Komponente enthält. | Verbrauchswerkzeug (schneidende Komponente) | Komplettwerkzeug (KPW) |  |
| `zustaendig` | zuständig – Rolle, die einen Befund dieser Regel behebt. | Datenqualitätsregel | Rolle |  |
| `liegtInKiste` | liegt in Rüstkiste – Exemplar.ort = Kistennummer; der tatsächliche Ort ergibt sich über die Kiste. | Werkzeugexemplar (physische ID) | Rüstkiste (Ladungsträger) |  |
| `stehtAuf` | steht auf – Kiste auf einem Lagerort oder an einer Maschine (Kiste.ort). | Rüstkiste (Ladungsträger) | Lagerort (Werkzeugraum) |  |
| `gehoertZuAuftrag` | gehört zu Auftrag – Bindung während der Bereitstellung (ABK + AG); n Kisten je Auftrag. | Rüstkiste (Ladungsträger) | Fertigungsauftrag (ABK) |  |
| `liegtUnter` | liegt unter – Ortsbaum Bereich → Regal → Fach. | Lagerort (Werkzeugraum) | Lagerort (Werkzeugraum) |  |
| `hatKennung` | hat Kennung – QR-Text, später RFID-UID; auch für Lagerorte. | Rüstkiste (Ladungsträger) | Kennung (QR / RFID) |  |
| `hatProgrammstand` | hat Programmstand – Alle Fassungen eines NC-Programms; die höchste ist die neueste. | NC-Programm | Programmstand (interner Index) |  |
| `laeuftAn` | läuft an – Welcher Index an welcher Maschine (Kostenstelle) gefahren wird (ncprogramme.maschinen). Gesetzt beim Zurücksichern von der Maschine und beim Übertragen. | Programmstand (interner Index) | Maschine |  |
| `fotoZuArbeitsgang` | Foto zu Artikel + AG – fotos.artikel + fotos.ag; Bezug für das nächste Rüsten. | Rüstfoto | Artikel |  |
| `fotoZuVorrichtung` | Foto zu Vorrichtung – fotos.vorrichtung (optional). | Rüstfoto | Vorrichtung |  |
| `fotoAnMaschine` | aufgenommen an – fotos.m; Fotos derselben Maschine werden zuerst gezeigt. | Rüstfoto | Maschine |  |
| `vorrichtungStehtAuf` | steht auf – Vorrichtung.ort = Lagerort oder Maschine; Umlagern per Scan wie bei der Rüstkiste. | Vorrichtung | Lagerort (Werkzeugraum) |  |
| `vorrichtungFuer` | verwendet für – Vorrichtung.verwendung [{artikel, ag}], vom Server beim Ablegen eines Fotos mit Vorrichtung ergänzt. | Vorrichtung | Artikel |  |

## Merkmale (Datenfelder)

| ID | Bedeutung | für | Typ |
|---|---|---|---|
| `nummer` | Nummer – Fachliche Nummer (Maschinen-, KS-, Artikel-, AG-, RG-Nummer …). | beliebig | xsd:string |
| `maschinentyp` | Maschinentyp | Maschine | xsd:string |
| `normkapazitaet_h` | Normkapazität [h/Woche] | Kostenstelle | xsd:decimal |
| `leistungsgrad` | Leistungsgrad (soll/anwesend) – BDE 12 Monate, Stand 26.11.2026; > 1 in der Plantafel auf 1,0 begrenzt. | Maschine | xsd:decimal |
| `bedienverhaeltnis` | Bedienverhältnis (Maschinen je Bediener) – Gemessen, Ø 2,3. | Maschine | xsd:decimal |
| `portal` | Portal – links/rechts/keins. | Maschine | xsd:string |
| `materialMaxDurchmesser_mm` | Material max. Ø [mm] | Maschine | xsd:decimal |
| `werkzeugId` | Werkzeug-ID – ID in Esprit/NC, z. B. HSP_V, ECO_D12. | Werkzeug (CAM/NC) | xsd:string |
| `einstellmass_mm` | Einstellmaß L [mm] – ToolOffsetX/Y/Z aus Esprit. 0 = nicht vermessen. | Werkzeug (CAM/NC) | xsd:decimal |
| `auskraglaenge_A_mm` | Auskraglänge A des Futters [mm] – Aus dem Halternamen (SCHR-D16X75IK → 75). | Werkzeugfutter | xsd:decimal |
| `ausspannlaenge_mm` | Ausspannlänge [mm] – = Einstellmaß L − A; soll AL im Namen entsprechen. | Werkzeug (CAM/NC) | xsd:decimal |
| `ausladung_AL_mm` | Ausladung AL [mm] – „AL“ im WinTool-Namen = Ausladung (bestätigt durch Inventarliste). | Werkzeugkomponente | xsd:decimal |
| `durchmesser_mm` | Durchmesser [mm] | beliebig | xsd:decimal |
| `schneidenradius_mm` | Schneidenradius [mm] – ToolNoseRadius. | Werkzeug (CAM/NC) | xsd:decimal |
| `dNummer` | D-Nummer | Korrekturregister | xsd:integer |
| `achse` | Korrekturachse – X, Z, R oder L. | beliebig | xsd:string |
| `formel` | Formel | beliebig | xsd:string |
| `identNr` | Ident-Nr. | Inventarposition | xsd:string |
| `wintoolSyntax` | WinTool-Syntax – Entspricht genau dem Halternamen in Esprit. | Werkzeugkomponente | xsd:string |
| `sollmass` | Sollmaß | Prüfmerkmal | xsd:string |
| `toleranz` | Toleranz – ISO-286-Kurzzeichen oder Abmaße. | Prüfmerkmal | xsd:string |
| `blasenNr` | Blasen-Nr. | Prüfmerkmal | xsd:integer |
| `bedeutung` | Bedeutung – Bedeutung eines Codes/Parameters. | beliebig | xsd:string |
| `wert` | Wert/Code | beliebig | xsd:string |
| `prioritaet` | Priorität – 1 = höchste. | Problemregel | xsd:integer |
| `regel` | Regel – Fachliche Regel in Worten/SQL-Kurzform. | beliebig | xsd:string |
| `zeitraum` | Zeitraum | Schicht | xsd:string |
| `uid` | UID – Grafana-UID. | beliebig | xsd:string |
| `dateiname` | Dateiname/Pfad | beliebig | xsd:string |
| `fuehrendFuer` | führend für – Welche Daten das System führend hält. | IT-System | xsd:string |
| `chipUid` | Chip-UID – ISO-15693-UID, 8 Byte hex, beginnt mit E0. | RFID-Chip (Neosid NeoTAG) | xsd:string |
| `standzeit_prozent` | Reststandzeit [%] | Werkzeugexemplar (physische ID) | xsd:decimal |
| `verschleiss_mm` | Verschleißkorrektur [mm] – Aus der Steuerung zurückgelesen. | Messwert | xsd:decimal |
| `zeitpunkt` | Zeitpunkt – ISO-8601. | beliebig | xsd:string |
| `zollerFeld` | Zoller-XML-Feld – Feld im Zoller-Werkzeugdatensatz. | beliebig | xsd:string |
| `werkzeugwechselzeit_s` | Werkzeugwechselzeit [s] – Dauer eines Werkzeugwechsels; Grundlage der Taktzeitschätzung. | beliebig | xsd:decimal |
| `standardwerkzeug` | ist Standardwerkzeug – Bleibt dauerhaft montiert: nach dem Einsatz komplett einlagern, nicht zerlegen. | Komplettwerkzeug (KPW) | xsd:boolean |
| `liefertSammlung` | liefert Sammlung – FINDUS-Sammlung, die eine Quelle führt. | Importquelle | None |
| `schwere` | Schwere – fehler \| warnung \| hinweis | Datenqualitätsregel | xsd:string |
| `standzeit_soll_min` | Soll-Standzeit [min] – Geplante Standzeit des KPW im Arbeitsgang; heute aus der Werkzeugliste des Auftrags, Ziel: aus dem Rüstblatt (iterativ, siehe Regel_SollStandzeitRuestblatt). | Einsatz | xsd:decimal |
| `stueck_je_einsatz` | Stück je Einsatz – Gutmenge der Prodat-Rückmeldungen (bdea.ba_stk) auf dieselbe ABK/AG – ohne Auftragsbezug auf dieselbe Kostenstelle –, die während des Einsatzes enden. Sicht findus.v_einsatz. | Einsatz | xsd:decimal |
| `preis_eur` | Preis [EUR] – Einkaufspreis der letzten Einzelbestellung (ldsdok.ld_ep, ld_code 'E') aus Prodat. | Verbrauchswerkzeug (schneidende Komponente) | xsd:decimal |
| `aufbauten` | Aufbauten (Spannzyklen) – Wie oft auf dieser Aufnahme ein Komplettwerkzeug aufgebaut wurde (Exemplar wird aktiv). Zählt der Server (aufnahmen.zyklen.aufbau). | Inventarposition | xsd:integer |
| `abbauten` | Abbauten – Wie oft ein Komplettwerkzeug von dieser Aufnahme abgebaut wurde (zerlegt oder gelöscht). Bei Schrumpffuttern ist jeder Auf- und Abbau ein Erwärmungszyklus. | Inventarposition | xsd:integer |
| `wartung_alle` | Wartungsintervall [Aufbauten] – Nach wie vielen Aufbauten seit der letzten Wartung die Aufnahme geprüft werden soll (Rundlauf, Spannkraft). Ab 90 % 'bald', ab 100 % 'fällig'. | Inventarposition | xsd:integer |

## Konkrete Einträge

### Kostenstelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `KS_60` | KS 60 Fremdvergabe | nummer: 60 | dokumentiert |
| `KS_5001` | KS 5001 NC-Programmierung | nummer: 5001 | dokumentiert |

### Kopfkostenstelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `KS_EMCO` | EMCO (Kapa-Überwachung HU Drehen) | normkapazitaet_h: 334.08; amStandort: Henstedt-Ulzburg (HU, Werk 2) | dokumentiert |

### Maschine

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `M7044` | Maschine 7044 – DMU 50 eVolution mit Bestücker (Werk 2 Fräsen) | nummer: 7044; maschinentyp: DMU 50 eVolution, Fräsmaschine, Baujahr 2008, Steuerung Heidenhain iTNC 530; amStandort: Henstedt-Ulzburg (HU, Werk 2) — Einzelmaschine, Rüsten nur Frühschicht, Spät nur Mitbetreuung. | dokumentiert |
| `M7246` | Maschine 7246 (Testmaschine Norderstedt) | nummer: 7246 — Seit 14.12.2026 zusätzlich zu Werk 2 in prodat_auftraege.sql und prodat_maschinen.sql (Fokus des Anwenders für Tests). | dokumentiert |
| `M7247` | Maschine 7247 (Testmaschine Norderstedt) | nummer: 7247 — Seit 14.12.2026 zusätzlich zu Werk 2 in prodat_auftraege.sql und prodat_maschinen.sql (Fokus des Anwenders für Tests). | dokumentiert |
| `M7248` | Maschine 7248 (Testmaschine Norderstedt) | nummer: 7248 — Seit 14.12.2026 zusätzlich zu Werk 2 in prodat_auftraege.sql und prodat_maschinen.sql (Fokus des Anwenders für Tests). | dokumentiert |

### Rolle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Rolle_Einrichter` | Einrichter/Rüster | bedeutung: rüstet und bedient; Rüsten bindet voll (mit Faktor) | dokumentiert |
| `Rolle_Bediener` | Bediener | bedeutung: bedient anteilig (Bedienverhältnis) | dokumentiert |
| `Rolle_Programmierer` | NC-Programmierer (KS 5001) | bedeutung: erstellt Esprit/ARC | dokumentiert |
| `Rolle_Werkzeugraum` | Werkzeugraum/Voreinstellung | bedeutung: baut Halterketten, misst Einstellmaße | dokumentiert |
| `Rolle_Controller` | Controller (Controlling) | bedeutung: wertet Werkzeugkosten je Auftrag/Artikel/KST, Standzeiten, Bestandswerte, Rüst- und Laufzeiten aus; nur lesend und nur aggregiert, keine Auswertung je Person (DSGVO/BDSG). Brainstorming aller Rollen: docs/ROLLEN.md — Anwender 13.12.2026: Rolle aufnehmen; gemeint ist das Controlling (nicht die Qualitätskontrolle). | Vorschlag |
| `Rolle_LagerEinkauf` | Lager / Einkauf | bedeutung: Bestellvorschläge aus Meldebestand und Werkzeugbedarf, Lieferanten, Preise, Wiederbeschaffungszeit — Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md. | Vorschlag |
| `Rolle_QS` | Qualitätssicherung / Messraum | bedeutung: Prüfmittel und Kalibrierung, Messtaster, Zeiss-Messprogramme, Freigabe Erstteil — Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md. | Vorschlag |
| `Rolle_Meister` | Meister / Fertigungsleitung | bedeutung: entscheidet bei Konflikten: Prioritäten, Personaleinsatz, organisatorische Ausnahmen; Empfänger der Alarme; eine Person je Schicht. Werkzeug-Ausnahmen gibt er nicht frei (Regel_AusnahmeEskalation) — Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md. | Vorschlag |
| `Rolle_Instandhaltung` | Instandhaltung | bedeutung: Störmeldungen und Wartung der Maschinen — Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md. | Vorschlag |
| `Rolle_Admin` | Administrator / IT | bedeutung: Benutzer, AD-Gruppen, Rollenrechte, Geräte, Sicherung — Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md. | Vorschlag |

### Artikel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Art_ZN102421` | ZN102421 Planetenträger i20 | nummer: ZN102421 — Erstes Rüstblatt-Beispiel, Maschine 7193, Taktzeit ≈ 23:55 min (Schätzung). | dokumentiert |
| `Art_49221010_1` | 49221010-1 | nummer: 49221010-1 — Dauerläufer auf 7232/7159/7158; Bedarf über Artikel zugeordnet. | dokumentiert |
| `Art_105733` | 105733 Deckel EK43 Steigung 0,75 | nummer: 105733 — Maschine 7193, Kunde Hemro; Parallellauf-Analyse claude/analysen/105733_parallellauf.md: Taktzeit Schätzung 484 s → ≈ 400 s durch Umsortieren. | dokumentiert |

### Zeichnung

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Z_ZN102421_C` | ZN102421 Index C | beschreibtArtikel: ZN102421 Planetenträger i20 | dokumentiert |
| `Z_ZN103458_c` | ZN103458_c | ersetzt: ZN102421 Index C; beschreibtArtikel: ZN102421 Planetenträger i20 — 133 Blasen, 24 automatisch sicher zugeordnet; geprüfte Zuordnung claude/merkmale/ZN103458_c.zuordnung.json | dokumentiert |

### Dreh-Fräszentrum EMCO

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `M7193` | Maschine 7193 | nummer: 7193; maschinentyp: EMCO Hyperturn 65 Powermill; normkapazitaet_h: 91; leistungsgrad: 0.87; bedienverhaeltnis: 2.44; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); portal: links; hatKanal: Kanal 1 (Frässpindel, Magazin); hatKanal: Kanal 2 (unterer Revolver); hatKanal: Kanal 4 (Portal); hatKomponente: Hauptspindel (HSP); hatKomponente: Gegenspindel (GSP); hatKomponente: Frässpindel (Spindel 3); hatKomponente: Unterer Revolver BMT55, 12 Stationen; hatKomponente: Werkzeugmagazin Frässpindel; hatKomponente: Portallader; amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |
| `M7194` | Maschine 7194 | nummer: 7194; maschinentyp: EMCO Hyperturn 65 Powermill; normkapazitaet_h: 91; leistungsgrad: 0.91; bedienverhaeltnis: 2.39; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); portal: links; amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |
| `M7232` | Maschine 7232 | nummer: 7232; maschinentyp: EMCO Hyperturn 65 Powermill Big Bore; normkapazitaet_h: 91; leistungsgrad: 1.03; bedienverhaeltnis: 2.60; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); portal: rechts; amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |
| `M7158` | Maschine 7158 | nummer: 7158; maschinentyp: EMCO Hyperturn 65-1000 Duoturn; normkapazitaet_h: 91; leistungsgrad: 0.98; bedienverhaeltnis: 2.27; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |
| `M7159` | Maschine 7159 | nummer: 7159; maschinentyp: EMCO Hyperturn 65-1000 Duoturn; normkapazitaet_h: 72; leistungsgrad: 1.13; bedienverhaeltnis: 2.56; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |
| `M7072` | Maschine 7072 | nummer: 7072; maschinentyp: EMCO Twin 65 RG II; normkapazitaet_h: 40; leistungsgrad: 0.75; bedienverhaeltnis: 2.06; gehoertZuKopfkostenstelle: EMCO (Kapa-Überwachung HU Drehen); materialMaxDurchmesser_mm: 65; amStandort: Henstedt-Ulzburg (HU, Werk 2) — Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026. | dokumentiert |

### NC-Kanal

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HT65_K1` | Kanal 1 (Frässpindel, Magazin) | nummer: 1; steuert: Frässpindel (Spindel 3); steuert: Werkzeugmagazin Frässpindel — Referenz Maschine 7193. | dokumentiert |
| `HT65_K2` | Kanal 2 (unterer Revolver) | nummer: 2; steuert: Unterer Revolver BMT55, 12 Stationen | dokumentiert |
| `HT65_K4` | Kanal 4 (Portal) | nummer: 4; steuert: Portallader — Universell, keine WAITM mit K4, nur RG-Parameter. | Vorschlag |

### Werkstückspindel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HSP` | Hauptspindel (HSP) | bedeutung: SETMS(1), Nullpunkt G54, CH1 im AG-Namen | dokumentiert |
| `GSP` | Gegenspindel (GSP) | bedeutung: SETMS(2), Nullpunkt G55, CH2 im AG-Namen | dokumentiert |

### Werkzeugspindel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `AngetriebeneWZ` | Antrieb angetriebene Werkzeuge | bedeutung: SETMS(4) | dokumentiert |
| `Fraesspindel` | Frässpindel (Spindel 3) | hatSchnittstelle: HSK-A63 | dokumentiert |

### Revolver

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HT65_Revolver` | Unterer Revolver BMT55, 12 Stationen | hatSchnittstelle: BMT55; werkzeugwechselzeit_s: 10 | dokumentiert |

### Werkzeugmagazin

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HT65_Magazin` | Werkzeugmagazin Frässpindel | hatSchnittstelle: HSK-A63; werkzeugwechselzeit_s: 30 — Wechsel Frässpindel ca. 30 s, Revolver ca. 10 s (Angabe Anwender 04.12.2026). Bei 105733 sind 510 s von 766 s in K1 Wechselzeit. | dokumentiert |

### Portallader

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HT65_Portal` | Portallader |  | dokumentiert |

### Greifer

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `RTG` | Rohteilgreifer (RTG) |  | dokumentiert |
| `FTG` | Fertigteilgreifer (FTG) |  | dokumentiert |

### Ablageort

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Ablage0` | Ablage 0: nach PARAMETER_MAIN | wert: 0 | dokumentiert |
| `Ablage1` | Ablage 1: Palette | wert: 1 | dokumentiert |
| `Ablage2` | Ablage 2: Stauband | wert: 2 | dokumentiert |
| `Ablage3` | Ablage 3: Prüfteil | wert: 3 | dokumentiert |

### Betriebsart (Customer Mask)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `BA_ErstesTeil` | Erstes Teil (nur HSP) | bedeutung: _HSP=1, _GSP=2 (nur Übergabe) | Annahme |
| `BA_Produktion` | Produktion (beide Seiten) | bedeutung: _HSP=1, _GSP=1 | Annahme |
| `BA_LetztesTeil` | Letztes Teil (nur GSP) | bedeutung: _HSP=0, _GSP=1 | Annahme |

### R-Parameter

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `R57` | R57 | nummer: 57; bedeutung: Hochdruck-Kühlung | dokumentiert |
| `R58` | R58 | nummer: 58; bedeutung: Wasser | dokumentiert |
| `R59` | R59 | nummer: 59; bedeutung: Spülung | dokumentiert |
| `R60` | R60 | nummer: 60; bedeutung: Z-Lage GSP / Übergabe (Z3=R60 beim Parken) | dokumentiert |
| `R74` | R74 | nummer: 74; bedeutung: Nullpunktanteil, in PARAMETER (Esprit) gesetzt (−0,35) | dokumentiert |

### Globaler R-Parameter RG[n]

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `RG30` | RG[30] – schreibt K1/K2 | nummer: 30; bedeutung: Portalauftrag (1 FT aus GSP, 2 RT in HSP, 3 Reststück aus HSP, 9 Grundstellung) — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG31` | RG[31] – schreibt K4 | nummer: 31; bedeutung: Quittung = erledigter Auftrag — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG32` | RG[32] – schreibt K4 | nummer: 32; bedeutung: Portalstatus: 0 bereit, n = arbeitet an Auftrag n — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG33` | RG[33] – schreibt PARAMETER_MAIN | nummer: 33; bedeutung: Portalbetrieb: 1 Portal, 0 Hand (PORTAL_AUFTRAG macht M0) — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG34` | RG[34] – schreibt K4 | nummer: 34; bedeutung: Losende: kein Rohteil mehr → Zyklusende M30 — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG35` | RG[35] – schreibt Esprit-Makro | nummer: 35; bedeutung: Ablagewunsch FT: 0 nach PARAMETER_MAIN, 1 Palette, 2 Stauband, 3 Prüfteil — Frei an allen Portalmaschinen? noch nicht verifiziert. | Vorschlag |
| `RG1` | RG[1] | nummer: 1; bedeutung: Teilezähler (ENTLADEN) | dokumentiert |
| `RG2` | RG[2] | nummer: 2; bedeutung: Ablageplatz (+10 je Teil, offen) | dokumentiert |
| `RG5` | RG[5] | nummer: 5; bedeutung: FT auf Stauband | dokumentiert |
| `RG6` | RG[6] | nummer: 6; bedeutung: Stauband leeren | dokumentiert |
| `RG7` | RG[7] | nummer: 7; bedeutung: Stangenende | dokumentiert |
| `RG9` | RG[9] | nummer: 9; bedeutung: Greiferzustand: 0 leer, 1 RT, 2 FT, 3 beide, 4 Reststück | dokumentiert |
| `RG40` | RG[40] | nummer: 40; bedeutung: Stapelhöhe | dokumentiert |
| `RG57` | RG[57] | nummer: 57; bedeutung: RT zentrieren | dokumentiert |
| `RG58` | RG[58] | nummer: 58; bedeutung: Maschinennummer | dokumentiert |
| `RG59` | RG[59] | nummer: 59; bedeutung: FT auskippen | dokumentiert |
| `RG60` | RG[60] | nummer: 60; bedeutung: Reihenfolge RTG auf / HSP zu beim Beladen | dokumentiert |
| `RG80` | RG[80] | nummer: 80; bedeutung: Stückzahl-Stopp Standzeit (9999 = aus) | dokumentiert |
| `RG42_50` | RG[42]–RG[50] | bedeutung: Palette Q1 Teil 1–9 | dokumentiert |
| `RG21_25` | RG[21/22/24/25] | bedeutung: alter Handshake, entfällt | Vorschlag |

### GUD-Variable

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `GUD_HSP` | _HSP | bedeutung: Customer Mask: HSP-Bearbeitung aktiv | bestätigt |
| `GUD_GSP` | _GSP | bedeutung: Customer Mask: GSP-Bearbeitung aktiv | bestätigt |

### Nullpunktverschiebung

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `G54` | G54 (HSP) | formel: R62+R63+R64+R74 | dokumentiert |
| `G55` | G55 (GSP) | formel: R60−R65−R66−R67 | dokumentiert |

### Portalauftrag

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `PA1` | Portalauftrag 1 | wert: 1; bedeutung: Fertigteil aus GSP entladen; schreibt: RG[30] – schreibt K1/K2 | Vorschlag |
| `PA2` | Portalauftrag 2 | wert: 2; bedeutung: Rohteil in HSP beladen; schreibt: RG[30] – schreibt K1/K2 | Vorschlag |
| `PA3` | Portalauftrag 3 | wert: 3; bedeutung: Reststück aus HSP; schreibt: RG[30] – schreibt K1/K2 | Vorschlag |
| `PA9` | Portalauftrag 9 | wert: 9; bedeutung: Grundstellung; schreibt: RG[30] – schreibt K1/K2 | Vorschlag |

### Handshake

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `HS_Portal` | Handshake Maschine–Portal | regel: 1) Maschine RG30=Auftrag 2) Portal RG31=Auftrag (draußen, Klappe zu) 3) Maschine RG30=0 4) Portal RG31=0; neuer Auftrag erst bei RG31=0; Timeout ~5 min → Meldung + M0 | Vorschlag |

### Werkzeugschnittstelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `BMT55` | BMT55 | bedeutung: Revolverschnittstelle, Anlagefläche 64 × 64; Bezugspunkt Mitte Schnittstelle | dokumentiert |
| `HSK_A63` | HSK-A63 | bedeutung: Bund Ø63, Kegel ca. 32 lang; Bezugsebene HSK-Planfläche | dokumentiert |
| `BBT30` | BBT30 | bedeutung: Steilkegel-Schnittstelle (332 Komplettwerkzeuge in WinTool) | bestätigt |
| `HSK_T63` | HSK-T-063 | bedeutung: HSK für Dreh-Fräsen (4 Komplettwerkzeuge in WinTool) | bestätigt |

### Inventarliste

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Inv_HU` | Inventar_HU.xlsx | dateiname: Inventar_HU.xlsx; bedeutung: Klemmhalter, Bohrstangen, Adapter | dokumentiert |
| `Inv_Grundhalter` | Inventar_Grundhalter_Starr_HU.xlsx | dateiname: Inventar_Grundhalter_Starr_HU.xlsx; bedeutung: starre BMT55-Grundhalter | dokumentiert |
| `Inv_AWZ` | Inventar_AWZ_HU.xlsx | dateiname: Inventar_AWZ_HU.xlsx; bedeutung: angetriebene Halter; Spalte Kostenstelle = Maschine zuletzt | dokumentiert |
| `Inv_Spannzangen` | Spannzangenbestand_Werk_2_BZI65.xlsx | dateiname: Spannzangenbestand_Werk_2_BZI65.xlsx; bedeutung: Werkstück-Spannzangen; noch nicht im Rüstblatt | dokumentiert |
| `Bestand_Drehen_HU` | Werkzeugbestand EMCO-Drehbereich HU (Findus.xlsm, Blatt „Werkzeuge“) | bedeutung: Artikelnummer, Bezeichnung, Gesamtbestand, Menge je Maschine 7158/7159/7232/7193/7194/7066/7072, im Werkzeugraum, Standardlagerplatz; Standort Henstedt-Ulzburg — Betrifft nur den EMCO-Drehbereich, nicht den DMG-Pilot (Fräserei). Relevant, wenn FINDUS auf die EMCOs ausgeweitet wird. | dokumentiert |
| `Maschinenpark_W2` | Steuerungen Werk 2 (Prodat, 10.12.2026) | bedeutung: Heidenhain iTNC 530: 7035 DMC 635 V (2009), 7044 DMU 50 eVo (2008), 7137 DMU 60 eVo (iTNC 530 HSCI, 2014) → kein Heidenhain OPC UA, Weg LSV2/DNC. Siemens 840D(sl): 7033 DMC 60 H (840D, 2008), 7166/7167 MillTap 700 (2018), 7193/7194/7232 EMCO (840D sl), 7072 TWIN 65 (840D, seriell). Steuerung in Prodat leer: 7087 DMP 70 (2023), 7093 DMU 70 eVo (2007), 7173 DMU 60 eVo, 7207/7223 DMU 40 eVo, 7158/7159 EMCO, 7221 Chiron. Einstellgeräte: 7229 Zoller Hyperion 500, 7202 Zoller Venturion 450. — Tabelle 'Maschinen' in der FINDUS-Roadmap. | dokumentiert |

### Korrekturregel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `KR_DmGedreht` | Ø gedreht (außen/innen) | achse: X; formel: ΔX = Soll − Ist (Durchmesserwert) — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_FraesInnen` | Ø/Breite gefräst mit G41/G42, innen | achse: R; formel: ΔR = (Ist − Soll)/2 — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_FraesAussen` | Ø/Breite gefräst mit G41/G42, außen | achse: R; formel: ΔR = (Soll − Ist)/2 — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_FraesOhneG41` | Ø/Breite gefräst ohne G41/G42 | achse: -; formel: nicht korrigierbar — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_Bohrer` | Bohrer-/Reibahlen-Ø | achse: -; formel: nicht korrigierbar, Werkzeug prüfen — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_TiefeStirn` | Tiefe ab Stirn (Drehen) | achse: Z; formel: ΔZ = Ist − Soll — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_LaengeDreh` | Länge/Dicke bis gedrehte Fläche | achse: Z; formel: ΔZ = Soll − Ist — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_Fraestiefe` | Frästiefe | achse: L; formel: ΔL = Ist − Soll — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_Restdicke` | Restdicke | achse: L; formel: ΔL = Soll − Ist — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_Fase` | Fase mit Fasenfräser | achse: L; formel: ΔL = Ist − Soll — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |
| `KR_FormLage` | Form/Lage, Rauheit, Winkel, Radien | achse: -; formel: nicht über Verschleiß — Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen. | dokumentiert |

### Plausibilitätsprüfung

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `PP_Einstellmass0` | Einstellmaß = 0 → Werkzeug nicht vermessen | regel: Einstellmaß = 0 → Werkzeug nicht vermessen; erzeugtVon: gen.py | dokumentiert |
| `PP_Ausspannung` | Ausspannung (L − A) ≠ AL im Namen | regel: Ausspannung (L − A) ≠ AL im Namen; erzeugtVon: gen.py | dokumentiert |
| `PP_Schrumpf` | Schrumpffutter-Ø passt nicht zum Werkzeug-Ø | regel: Schrumpffutter-Ø passt nicht zum Werkzeug-Ø; erzeugtVon: gen.py | dokumentiert |
| `PP_FutterNr` | Futter-Nummer (#…) ≠ Werkzeug-ID | regel: Futter-Nummer (#…) ≠ Werkzeug-ID; erzeugtVon: gen.py | dokumentiert |
| `PP_Inventar` | Bauteil im Inventar mehrdeutig oder nicht vorhanden | regel: Bauteil im Inventar mehrdeutig oder nicht vorhanden; erzeugtVon: gen.py | dokumentiert |
| `Regel_ToolCallName` | Heidenhain: Werkzeuge per Name aufrufen | regel: TOOL CALL mit KPW-ID (Name), nicht mit Platznummer | dokumentiert |
| `Regel_KPWNummernkreis` | FINDUS vergibt die KPW-ID | regel: FINDUS ist führend für den Nummernkreis der Komplettwerkzeuge; hyperMILL und Esprit führen ihre Technologie- und Geometriedaten selbst und werden über Fremd-IDs abgeglichen. Beim Ablegen eines Programms werden unbekannte Werkzeug-IDs gemeldet. | Vorschlag |
| `Regel_ChipAufnahme` | Chip ↔ Aufnahme fest, Aufbau nur passend | regel: 1) Initialisieren: Chip-UID einmal einer Aufnahme (Komponentennummer + optional Inventar-Nr.) zuordnen. 2) Aufbauen: nur Komplettwerkzeuge, deren Stückliste genau diese Aufnahme enthält; Aufnahme muss frei sein. 3) Zerlegen: Montage samt Messhistorie wird archiviert, Chip bleibt an der Aufnahme, Aufnahme ist wieder frei. — Umgesetzt im FINDUS-Prototyp (Sammlungen aufnahmen, exemplare, montagen). | Vorschlag |
| `Regel_Spindelkonflikt` | K1 und K2 nur auf verschiedenen Werkstückspindeln gleichzeitig | regel: Zwei Kanäle dürfen parallel arbeiten, wenn sie verschiedene Werkstückspindeln belegen. Gleiche Spindel → nacheinander (drehend und C-Achse schließen sich aus). WAITM so setzen, dass jeder Abschnitt je Kanal eine andere Spindel nutzt. | dokumentiert |
| `Regel_WAITMimIF` | WAITM innerhalb einer Operation bricht den _HSP/_GSP-Block | regel: Steht WAITM mitten in einer Operation, schließt der Post den IF _HSP/_GSP-Block davor; Bearbeitung danach läuft ungeschützt, bei _HSP=0 mit falschem Werkzeug. Prüfen: keine Bewegung außerhalb IF in MAIN-Programmen. — Gefunden in 105733 AG 025 und 027 (04.12.2026). | bestätigt |
| `Regel_WechselEngpass` | Wechsel in Kanal 1 vermeiden | regel: Ein M06 in K1 kostet ca. 30 s, ein Revolverwechsel ca. 10 s. Werkzeuge nicht doppelt einwechseln, Operationen ohne B-Achse wenn möglich auf den Revolver legen. | dokumentiert |
| `Regel_KinematischeGruppe` | Programm läuft 1:1 auf jeder Maschine seiner kinematischen Gruppe | regel: Die zwei Buchstaben der NC-Nummer (AB00772 → AB) sind die kinematische Gruppe, für die das Programm gemacht ist. In Prodat trägt jede Kostenstelle ihre Gruppe (ksv.ks_kinematic_group). Gleiche Gruppe heißt: Programme sind 1:1 übertragbar, die Maschine muss nicht im Programmkopf stehen. Ist ein Auftrag an einer Maschine einer anderen Gruppe geplant, ist das eine Warnung (DQ25, Prüfbericht, Anzeige im Auftrag): Manchmal sind Maschinen ähnlich genug. Bekannt ähnliche Gruppen (MillTap AR / DMP AE, Unterschied nur eine Option in der Automation) ergeben nur einen Hinweis, keinen Befund. — Anwender 16.12.2026. prodat_auftraege.sql (kin_gruppe), ncprogramm.gruppe_abgleich(), datenqualitaet DQ25. Werte von ks_kinematic_group am ersten Export prüfen. | bestätigt |
| `Regel_NCNummer` | NC-Programmnummer = NC-Maschinenkürzel + laufende Nummer | regel: Die ersten zwei Buchstaben der NC-Programmnummer sind das Kürzel der NC-Maschine bzw. VF-Kostenstellengruppe (z. B. AJ = DMF 220, AB = Hermle C250U, AU = EMCO PM), danach eine 5-stellige laufende Nummer (AJ00033). 64 Kürzel in WinTool.NCMachines. | bestätigt |
| `Regel_Schneidend` | Verbrauchswerkzeug = schneidende Komponente | regel: Schneidend, wenn die WinTool-Komponente (Parts.UID = Prodat-Artikelnr., OwnerNr 0) Cutter=1 hat. Ohne WinTool-Satz über die Bezeichnung (Bohrer, Fräser, Gewinde, Wende-/Stechplatte, ISO-Plattenbezeichnung). Halter, Backen, Spannmittel und Hilfsmittel nie. Typ aus WinTool-Maske: Bohr-/Senk-/Reibwerkzeuge, Fräser mit Schaft/Bohrung, Gewinde, Schneidplatten, Stechen/Gewinden. — claude/findus/server/verbrauch_import.py; Stand 09.12.2026: 1.201 Verbrauchswerkzeuge (702 über WinTool, 499 über Text), 546 in Komplettwerkzeugen verbaut. | dokumentiert |
| `Regel_AuftraegeWerk2` | FINDUS-Aufträge = offene AG in Werk 2 | regel: ab2 offen (a2_ende, ab_done nicht gesetzt), Plan-KS COALESCE(a2w_oks, a2_ks) mit ksv.ks_bz ILIKE 'Werk 2%', ohne KS 60, ohne 5xxx, ohne ks_ausw/ks_sperr, Planstart < heute + 42 Tage. Ein AG = ein FINDUS-Auftrag (ID ABK-AG). Ohne Artikelbezeichnung, Kunde, Personen. — claude/findus/server/prodat_auftraege.sql + auftraege_import.py; Neu-Import ergänzt nur Prodat-Felder (Phase, Werkzeugliste, Buchungen bleiben). | bestätigt |
| `Regel_FilterRolle` | Sicht nach Bereich/Kostenstelle, später je Rolle | regel: Aufträge, Engpass und Werkzeugbau zeigen nur den gewählten Bereich (ksv.ks_bz) und die Kostenstelle; Auswahl je Gerät gespeichert. Ziel: Rolle/Benutzer bekommt Bereiche/KS zugeordnet und der Filter wird nach der Anmeldung gesetzt. | Vorschlag |
| `Regel_ZollerEinmessen` | Einmessen am Zoller über Chip-UID | regel: Zusammenbauen ohne Handwerte → Exemplar 'messen = offen', FINDUS legt Messauftrag (KPW = ToolId, Chip-UID im LongComment, Sollwerte, Stückliste) im Zoller-Auftragsordner ab. Zoller misst und legt Ist-Daten als XML in einen Share-Ordner (oder REST toolMeasurementResult); FINDUS liest alle 5 s, ordnet über die UID zu, hängt Messwert an, setzt 'messen = ok'. Ungemessene Werkzeuge werden in Werkzeugpass und Buchen markiert. — Server: --zoller-ein / --zoller-aus [KST=]Ordner je Zoller (oder FINDUS_ZOLLER_EIN / FINDUS_ZOLLER_AUS). Format seit 11.12.2026 nach echten Dateien (siehe Zoller_VF_Format). Einziger Empfänger ist server.py (13.12.2026). | Vorschlag |
| `Regel_Benennung` | WinTool-Benennungsschema | regel: Kürzel-Durchmesser-Zusatz, Dezimal mit Komma: BO-D3,3(-HSS)(-IK), NCA-D8, ZBO-A-1,25, STBO-M6, WPBO-D40, REIBE-D8H7-VHM, M5-SL-ALU, GEWFR-M10x1-ALU, M6-FORMER, FR-D16-ALU-IK, SRFR, MK-D50, FASE, VRFASE, VIERTEL, TORUS, SAEGE, ALESA, TNUT, SCHWALBE, KUGEL; Aufnahmen WELDON-D6x60-IK, ER16x100, PG10x120, HYDRO, MK-AUF, SCHR-D8x80-IK, SPKAUF; Spannmittel SPZ-ER16-D4, EPZ-PG10-D6-IK; Drehen A25-AL80-L-D11, I-D32-AL160-R-W08-IK, DVK-HSP, BST-32, AGW-AX-ER25, REDBU-8, HSKT-D11. Herstellersuffix -HORN, -ISCAR, -FIRE, -TISI … | dokumentiert |
| `Regel_Standardwerkzeug` | Standardwerkzeuge werden nicht zerlegt | regel: Ein als Standard gekennzeichnetes Komplettwerkzeug (FINDUS kpw.standard) bleibt nach dem Einsatz montiert und wird komplett eingelagert. Zerlegen nur als Ausnahme (Defekt, Schneidenwechsel, Ausmusterung) mit Warnhinweis. Das Kennzeichen wird in FINDUS gepflegt und bleibt beim WinTool-Neuimport erhalten. — Anforderung Anwender 10.12.2026; umgesetzt im FINDUS-Prototyp. | bestätigt |
| `Regel_Ausbau` | Ausbau: andere Maschine, einlagern oder zerlegen | regel: Beim Ausbau (Scan an der Maschine) werden Verschleiß DL/DR, Reststandzeit und Zustand als Messwert 'Ausbau #Maschine' angehängt. Ziele: 1) direkt auf andere Maschine – Länge, Radius, Verschleiß gehen mit, kein neues Einmessen; Vorschlag, wenn ein anderer offener Auftrag dasselbe KPW braucht; 2) komplett einlagern – Vorschlag bei Standardwerkzeug; 3) zerlegen – Montage wird archiviert, Schneide: Lager / Nachschleifen / Verschrotten. Später liest FINDUS die Werte selbst aus der Werkzeugtabelle (LSV2/OPC UA). — Umgesetzt im FINDUS-Prototyp 10.12.2026 (Ansicht 'Ausbauen'). | Vorschlag |
| `Entscheidung_Uebertragung` | Auslöser für das Schreiben in die Werkzeugtabelle (offen) | regel: Die Steuerung holt nichts selbst; FINDUS schreibt (LSV2/OPC UA). Variante A: FINDUS-gesteuert nach Einmessen/Buchung. Variante B (Empfehlung): Scan-gesteuert – an der Maschine Chip + QR-Code der Maschine/des Beladeplatzes scannen; FINDUS prüft Zielmaschine, Messwert/Toleranz, freien Platz und schreibt erst dann. Ausbau ebenso per Doppel-Scan: Werte lesen, Zeile freigeben. Umbuchen A→B ohne Regal: Ausbau-Scan an A, Einbau-Scan an B. Fehlerbild B = fehlende Daten (sicher) statt falsche Daten an falscher Maschine. — Stand 10.12.2026: QR-Code je Maschine (nicht je Beladeplatz – Platzinfo kommt über Werkzeugliste/Tabelle). Ausbau nur per Chip-Scan, die Maschine ist aus der Buchung bekannt. T-Nummer = KPW-Nummer (z. B. T10067): in den WinTool-Werkzeuglisten ist bei 44.414 von 53.675 Positionen T = KPW, bei den Fräs-NC-Kürzeln (AB, AL, AA, AI …) fast 100 %; Abweichungen fast nur in Listen ohne NC-Maschinenkürzel. Noch offen: Bestücker/Roboter und Schreiben während der Bearbeitung (LSV2-Test). 15.12.2026: Variante B umgesetzt bis einschließlich vorbereiteter Zeile (Regel_EinbauScan); das Schreiben selbst wartet auf LSV2/OPC UA. | Vorschlag |
| `Regel_TNummerKPW` | Name = KPW, T = Platz (Fräserei) | regel: Die NC-Programme rufen das Werkzeug über den Namen = KPW-Nummer auf (TOOL CALL "10067"). In der Werkzeugtabelle steht NAME = KPW und T = Platz; den Platz vergibt der Einrichter beim Einbau, FINDUS schlägt den nächsten freien vor (VF-Befund). — Belegt durch WinTool-Werkzeuglisten; am NC-Programm zu bestätigen. | Annahme |
| `Regel_BestandMaster` | Bestand: Übergang Prodat → FINDUS, Hänel Slave | regel: Ziel: Prodat wird langfristig abgelöst, die FINDUS-Datenbank wird führend. Übergang: Prodat führt den Bestand (lag, Lagerort 'HU \| WKZ'); FINDUS liest Prodat-Änderungen zurück (lagerlog, SUM(lg_anztot)). Testphase: FINDUS schreibt NICHT in die Prodat-Datenbank, sondern erzeugt Buchungssätze im Prodat-Format nur in der eigenen DB (Status 'vorbereitet') und gleicht sie mit Prodat ab. Danach schreibt FINDUS die Buchungssätze direkt in die Prodat-Datenbank (wie schon früher praktiziert). Jeder Buchungssatz hat eine eindeutige ID (keine Doppelbuchung). Hänel bleibt vorerst Slave. — Entscheidung Anwender 11.12.2026 (korrigiert: keine offizielle Schnittstelle nötig, direkter DB-Weg später gewollt). | bestätigt |
| `Regel_LagerVsInventar` | Lagerbuchung nur für schneidende Verbrauchswerkzeuge | regel: Nur schneidende Verbrauchswerkzeuge erhalten echte Lagerbuchungen (Bestand am Lagerort 'HU \| WKZ', Grundlage für die Beschaffung). Aufnahmen und andere nicht schneidende Komponenten ohne direkten Verschleiß werden als Inventar geführt (Einzelstück mit Standort, keine Bestandsbuchung), analog zu den Prüfmitteln in Prodat. Prodat-Entnahme an HU \| WKZ erfolgt heute als Lagerabgang (Tabelle lifsch: l_ks_abt = Kostenstelle, l_ab_ix = ABK, l_azutx = Text → lagerlog.lo_txt); lagerlog wird nur von Prodat-Triggern geschrieben. Prodat hat eine eingebaute Hänel-Anbindung: haenel_aktion ist eine kurzlebige Warteschlange, Prodat schreibt daraus .job-Dateien in den Ordner haenel.hl_outpath, die Hänel abholt und selbst bucht. Format Lagerbewegung: 1. Zeile Kennung als Freitext in Anführungszeichen (z. B. "FINDUS-00001"), danach je Position "Hänel-Artikelnr";"+" oder "-";Menge (Semikolon, cp1252). FINDUS erzeugt dieselben Dateien als Lagerbelege (Testphase nur vorbereitet, Schalter --haenel-aus). Rückweg vermutlich über haenel.hm_inpath. Hänel-Artikelnummer = art.ak_nrhl: in Prodat bereits harmonisierte Artikelnummer, damit der Hänel keine Leseprobleme hat (bestätigt 11.12.2026); Schlüssel für den Abgleich Hänel ↔ Prodat und für die .job-Aufträge. — Entscheidung Anwender 11.12.2026; Befund claude/findus/server/prodat_lager_befund.md | bestätigt |
| `Regel_ProdatLagerabgangHaenel` | Prodat-Lagerabgang steuert den Hänel | regel: Ein INSERT in lifsch mindert lag, schreibt lagerlog '-' und erzeugt bei Hänel-Lagerort automatisch haenel_aktion (→ .job an den Lift). Solange Prodat führt, schreibt FINDUS nur den Lagerabgang in Prodat und KEINE eigene .job-Datei (sonst doppelte Hänel-Buchung). Schreibender DB-Benutzer braucht die Gruppe SYS.Lager-Haenel. Heutige Texte in l_azutx enthalten Personennamen – nicht nach FINDUS übernehmen. — Quelltext lifsch__a_i, haenel_aktion__b_iu (11.12.2026). | bestätigt |
| `Regel_ZollerScan` | Einmessen per Chip-Scan, Status bestimmt den nächsten Schritt | regel: Der Messauftrag entsteht nicht beim Zusammenbau, sondern wenn der Chip zum Einmessen gescannt wird. Steht das Exemplar auf 'messen = offen', schlägt FINDUS beim Scan 'Am Zoller einmessen' als ersten Schritt vor; ein Tipp legt das Einrichteblatt in den Ordner des Zollers. Der Zoller ist am Gerät fest eingestellt (Station) oder wird gewählt; ein QR-Code am Zoller ist nicht nötig. Je Exemplar höchstens ein offener Messauftrag. Andere Schritte (Werkzeugpass, zerlegen) bleiben wählbar. Liste je ABK nur als Übersicht in FINDUS, nicht als Sammel-Einrichteblatt (Verwechslungsgefahr bei mehreren Exemplaren desselben KPW). — Entscheidung Anwender 13.12.2026, im FINDUS-Prototyp umgesetzt (server.py /api/zoller/einmessen, Werkzeugpass 'Am Zoller einmessen', Station je Gerät im Browser). Messauftrag Status offen / ersetzt / erledigt; die Messung schließt ihn ab. Noch nicht am echten Zoller erprobt. | bestätigt |
| `Regel_KPWAnlegen` | KPW legt nur der Programmierer an | regel: Ein neues Komplettwerkzeug (KPW) wird nur vom Programmierer angelegt, weil die Kollisionskontrolle nur im CAM stattfindet. Der Werkzeugraum baut, misst und gibt aus, legt aber keine KPW an. — Entscheidung Anwender 13.12.2026. | dokumentiert |
| `Regel_AusnahmeEskalation` | Werkzeug-Ausnahmen in zwei Stufen | regel: Ausnahmen wie Messwert außerhalb Toleranz, Zerlegen eines Standardwerkzeugs oder Einbau ohne Messung: Stufe 1 Werkzeugraum, Stufe 2 Programmierer (wenn das Programm berührt ist). Jede Freigabe mit Begründung protokolliert. — Entscheidung Anwender 13.12.2026. Offen: welche Ausnahme Stufe 2 braucht, Vertretung in der Schicht. | dokumentiert |
| `Regel_EineApp` | Eine App für alle Rollen | regel: Es gibt keine getrennten Apps je Rolle. Eine App zeigt nach der Anmeldung die Bereiche der eigenen Rollen; eine Person kann mehrere Rollen haben (z. B. Einrichter und Bediener). — Entscheidung Anwender 13.12.2026. | dokumentiert |
| `Regel_KundendatenClaude` | Kundendaten nicht an Claude | regel: Kundennamen und Artikelbezeichnungen gehen nicht an Claude (Chats, Projektdateien, Repo, freigegebene Ordner). In der FINDUS-Datenbank im Haus sind sie erlaubt. Excel-Rüstblätter werden vorher mit werkzeuge/excel_sammeln.py anonymisiert. — Klarstellung Anwender 13.12.2026. Ausnahme 18.12.2026: Teilenamen und Mitarbeiterkürzel in Rüstblättern sind interne Daten und dürfen in den Rüstblatt-Auswertungen stehen; Kundennamen weiterhin nicht. | dokumentiert |
| `Regel_Herkunft` | Jeder importierte Datensatz trägt seine Herkunft | regel: Feld _herkunft = {quelle, lauf, am, hash[, entfallen]}. Gleiche Prüfsumme → nicht schreiben (Geräte laden nichts neu). Ein Datensatz, der einer anderen Quelle gehört, wird nicht überschrieben (abgelehnt). — Umgesetzt 13.12.2026 in datenqualitaet.py; Import mit server.py --import … --quelle Q. | dokumentiert |
| `Regel_Feldhoheit` | Feldhoheit Quelle / FINDUS | regel: Die Quelle führt alle Felder, die sie liefert; liefert sie ein Feld nicht mehr, verschwindet es. FINDUS führt: KPW.standard, Auftrag.phase / wkz / wl. Den Bestand der Verbrauchswerkzeuge führt vorerst die Quelle (Hänel/Prodat). — Umgesetzt 13.12.2026. Zu bestätigen: Bestand der Verbrauchswerkzeuge (Quelle oder FINDUS-Nachbuchen?). | Vorschlag |
| `Regel_ImportEntfallen` | Entfallen markieren statt löschen, Schutz vor Massen-Entfallen | regel: Fehlt ein Datensatz im neuen Export einer vollständigen Quelle, wird er mit _herkunft.entfallen markiert, nicht gelöscht; taucht er wieder auf, gilt er als wieder da. Würden mehr als 20 % (mind. 20) einer Sammlung entfallen, bricht der Lauf ab und schreibt nichts (--entfallen-ok für Absicht). --probe zeigt die Änderungen ohne zu schreiben. — Umgesetzt 13.12.2026. | dokumentiert |
| `Regel_KisteUmlagern` | Kiste umlagern nimmt den Inhalt mit | regel: Werkzeug in die Kiste: Chip scannen, dann Kisten-QR. Kiste umlagern: Kisten-QR, dann Ort- oder Maschinen-QR; die Exemplare zeigen auf die Kiste und wandern mit. Einbau in die Maschine weiter über den Auftrag (T-Nummer). Freigeben nur, wenn die Kiste leer ist; Binden nur, wenn sie frei ist oder schon zu diesem Auftrag gehört. — Anwender 13.12.2026; umgesetzt in server.py (/api/bewegen, /api/kiste/…) und in der Ansicht 'Rüstkisten und Lagerorte'. | bestätigt |
| `Regel_WerkzeugErkennen` | KPW finden ohne die Nummer zu kennen | regel: Suche über Merkmale statt Nummer: Typ (Klasse, Kürzel FR/BO/GB/MK …), Ø der Schneide (± 0,3 mm), Länge (± 5 %, mind. 3 mm), Eckradius, Schneidenzahl, Aufnahme, Komponenten- und Herstellernummern der Stückliste. Jeder Begriff muss passen; kleine Tippfehler in Wörtern werden toleriert. Beim Zusammenbauen nur KPW, deren Aufnahme zum gescannten Chip passt. KPW aus Werkzeuglisten offener Aufträge stehen vorn. Auswahl wird mit der Zusammenbauskizze bestätigt. — Umgesetzt in der Oberfläche (Werkzeug finden, Werkzeug zusammenbauen, Abrüsten/Suche, Bestand aufnehmen). | Vorschlag |
| `Regel_StartseiteJeRolle` | Startseite zeigt zuerst die Funktionen der eigenen Rollen | regel: Kacheln der eigenen Rollen stehen unter „Für dich“ in der Reihenfolge, die für die Rolle zählt; alle übrigen unter „Weitere Funktionen“. Die Startseite ersetzt keine Rechte – was eine Rolle buchen darf, prüft der Server. Admins können die Startseite einer anderen Rolle ansehen. | Vorschlag |
| `Regel_PCAnsicht` | Eine Oberfläche für Handy und PC | regel: Es gibt eine Oberfläche (index.html), keine zweite für den PC. Ab 1024 px Breite zeigt sie links eine Seitenleiste mit den Funktionen der eigenen Rollen (gleiche Quelle wie die Kacheln der Startseite), einen breiten Inhalt und in Programmierer-, Zoller- und Admin-Ansichten zwei Spalten; darunter bleibt es die Handyansicht. Feste Arbeitsplätze (z. B. Zoller-PC) bekommen ein Lesezeichen /#ansicht-<Ansicht>. Am PC ohne NFC-Leser wird das Werkzeug aus der Liste gewählt; ein USB-Leser, der wie eine Tastatur tippt, wird erkannt. Die PC-Ansicht ersetzt keine Rechte. | Vorschlag |
| `Regel_NeuEinmessen` | Wann ein wiederverwendetes Exemplar neu gemessen wird | regel: Messpflicht nach Werkzeugbruch bzw. Schneidenwechsel. Ausnahme: KPW mit Kennzeichen 'Schneide maßhaltig wechselbar' (Wendeschneidplatte in festem Sitz). Unverändertes Werkzeug wird nicht neu gemessen; Kontrollmessungen jederzeit. Kollision: offen. — Anwender 13.12.2026. Kennzeichen noch nicht umgesetzt. | bestätigt |
| `Regel_SchneidenRueckgabe` | Rückgabe von Schneiden wird hart geprüft | regel: Gesperrt wird: angebrauchte Platte mit mehr als Schneiden − 1 freien Schneiden; freie Schneiden < angebrauchte Platten; mehr Platten zurück als für Kiste/Auftrag ausgegeben. Meldung nennt den konkreten Grund. — Anforderung Anwender 13.12.2026; noch nicht umgesetzt. | bestätigt |
| `Regel_AppUpdate` | App-Update über den FINDUS-Server | regel: GitHub baut die Android-App bei jeder Änderung als Release, signiert mit einem festen Schlüssel (Secrets FINDUS_KEYSTORE_B64/FINDUS_KEYSTORE_PASSWORT; Schlüssel nur im Passwort-Manager, nie im Repo), Versionsnummer = Laufnummer + 100. Das Artifact findus-app (findus.apk + version.json mit Prüfsumme) wird unverändert in den App-Ordner des Servers gelegt. Die App fragt beim Start /app/version.json und bietet eine höhere Version an; Android fragt vor der Installation. Angeboten wird nur eine signierte App mit passender Prüfsumme. Die Oberfläche selbst kommt ohnehin bei jedem Start vom Server.; dateiname: findus/android/README.md — Umgesetzt und am Handy getestet 13.12.2026 (App 0.3.124 mit festem Schlüssel, Update über den Testserver). Play Protect warnt bei der Installation; Installation ganz ohne Tippen nur mit Geräteverwaltung (MDM, IT). | bestätigt |
| `Regel_Benutzerverwaltung` | Benutzer und Rollen verwaltet der Admin in der App | regel: Nur Administratoren legen Benutzer an, vergeben Rollen (mehrere je Person, Schlüssel admin, werkzeugraum, programmierer, einrichter, bediener, meister, lager, qs, instandhaltung, controller, lesen), sperren Zugänge und setzen Passwörter zurück. Änderungen wirken sofort; Sperren oder Zurücksetzen beendet laufende Sitzungen. Es bleibt immer mindestens ein aktiver Administrator. Controlling und Nur lesen buchen nicht. Jeder ändert sein eigenes Passwort unter 'Mein Konto'. — Anforderung Anwender 13.12.2026; umgesetzt in server.py (/api/benutzer, /api/passwort) und der Oberfläche, Tests tests/test_server.py. Feinere Rechte je Funktion folgen. | bestätigt |
| `Regel_SelbstAktualisieren` | Der FINDUS-Server aktualisiert sich selbst von GitHub main | regel: Ein Timer (alle 15 min) holt main in einen schreibgeschützten Spiegel (Deploy-Key ohne Schreibrecht). Nur Vorwärts-Änderungen werden eingespielt. Vor geänderten Migrationen läuft die Sicherung. Programmdateien werden kopiert, nichts gelöscht; danach Migration, Neustart, Prüfung der Startseite. Antwortet der Server nicht, wird der vorige Stand wieder eingespielt. Migrationen dürfen deshalb nur ergänzen. Ändern sich nur Dokumente, gibt es keinen Neustart. — Wunsch Anwender 13.12.2026 (kein Pull/Kopieren von Hand). findus/server/aktualisieren.sh, findus-update.service/.timer, docs/SERVER-AUFBAU.md Schritt 11, tests/test_aktualisieren.py. Auf der Server-VM noch nicht eingerichtet. Zeitfenster (Anwender 14.12.2026): Testbetrieb alle 15 min, Live-Betrieb täglich 03:00 ohne Nachholen verpasster Läufe. | bestätigt |
| `Regel_ImportEingang` | Importe über einen Eingangsordner bis zur Live-Verbindung | regel: WinTool-CSV und Prodat-Aufträge-CSV kommen in <FINDUS_DATEN>\eingang\wintool bzw. \auftraege. Alle 15 min (Aufgabe FINDUS\Import, importe.py) werden nur ruhende (seit 60 s unveränderte) und vollständige Lieferungen umgewandelt, mit Herkunft/Feldhoheit abgeglichen und danach nach archiv\ bzw. bei Fehler/Abbruch nach fehler\ verschoben; anschließend Regelprüfung der Datenqualität. Später ersetzt eine Live-Abfrage nur das Holen der Dateien. — Umgesetzt 14.12.2026. WinTool soll langfristig ganz durch FINDUS ersetzt werden (Oberflächen für Programmierer in FINDUS). | dokumentiert |
| `Regel_Einsatz` | Einsatz öffnen und schließen | regel: Ändert sich der Ort eines Exemplars (exemplare.ort) auf eine Maschine (Kostenstelle, nur Ziffern), legt der Server einen Einsatz an (Sammlung einsaetze, fortlaufende Nummer). ABK/AG kommen aus der Buchung auf den Auftrag, sonst aus dem Auftrag an dieser Maschine, der das KPW braucht. Verlässt das Exemplar die Maschine (andere Maschine, Lager, Rüstkiste, zerlegt), wird der Einsatz mit Reststandzeit, Verschleiß DL/DR und Zustand aus dem Ausbau geschlossen. Einsätze schreibt nur der Server. Grafana: findus.v_einsatz, v_einsatz_je_kpw (Migration 0005). — Umgesetzt 14.12.2026 (server.py _einsatz_folgen, tests/test_einsaetze.py); Werkzeugpass zeigt die letzten 10 Einsätze. | bestätigt |
| `Regel_ControllingProdat` | Stückzahl und Preise kommen aus Prodat | regel: Stückzahlen: prodat_rueckmeldungen.sql (bdea, Werk 2, 90 Tage, ohne Personenfelder) → eingang\rueckmeldungen → Quelle prodat_rueckmeldungen (nicht vollständig: Älteres bleibt). Preise: prodat_preise.sql (letzter Einkaufspreis ld_ep je Werkzeugartikel am Lagerort 'HU \| WKZ') → eingang\preise → Quelle prodat_preise. Werkzeugkosten = Entnahmen (Lagerbelege) × Preis; je Teil über die Gutmenge der ABK (v_werkzeugkosten, v_werkzeugkosten_je_abk). Auswertung nur aggregiert, nie je Person. — Entscheidung Anwender 14.12.2026: beides aus Prodat. Offen: ld_ep wirklich Preis je Mengeneinheit (Preiseinheit/Rabatt)? Beim ersten Lauf prüfen. | Vorschlag |
| `Regel_SollStandzeitRuestblatt` | Soll-Standzeit wird iterativ bestimmt und steht im Rüstblatt | regel: Die Soll-Standzeit eines Werkzeugs gehört zum Rüstblatt (Artikel/AG/Werkzeug), nicht zum KPW-Stamm. Sie wird aus der Erfahrung iterativ angepasst und dort wieder eingetragen. Drehen: kommt heute schon aus dem Rüstblatt. Fräsen: soll genauso werden. FINDUS liest sie aus dem Rüstblatt, vergleicht sie mit den Ist-Werten der Einsätze und schreibt den angepassten Wert ins Rüstblatt zurück. — Vorgabe Anwender 14.12.2026. Heute liegt die Soll-Standzeit noch in auftraege.wkz[].standzeit (Ansicht 'Standzeiten anpassen', bearbeitet nur den ersten Auftrag der Liste). | bestätigt |
| `Regel_ProgrammIndex` | Interner Programmindex je Maschine | regel: Legt der Programmierer eine neue Fassung ab, steigt der Index; an keiner Maschine ändert sich etwas, bis sie übertragen wird. Kommt ein an Maschine X geändertes (optimiertes) Programm zurück, entsteht ein neuer Index mit Basis = Stand von X, und nur X steht darauf; Maschine Y bleibt sichtbar auf dem alten Index (Befund DQ22). Gleiche Prüfsumme = kein neuer Index. Legt der Programmierer nach einer Optimierung an der Maschine neu ab, fragt FINDUS, ob die Optimierung enthalten ist. — Wunsch Anwender 14.12.2026. Umgesetzt in ncprogramm.py (ablegen, uebertragen), tests/test_ncprogramm.py. Wo die NC-Dateien liegen (FINDUS oder Netzordner), bleibt bewusst offen. | Vorschlag |
| `Regel_WerkzeuglisteAusProgramm` | Werkzeugliste entsteht aus dem NC-Programm | regel: FINDUS liest beim Ablegen die Werkzeugaufrufe (Heidenhain TOOL CALL 12345 / "12345", Index-Werkzeug 12345.1 → KPW 12345; Siemens und DIN/ISO T12345 / T="12345") und bildet daraus die Werkzeugliste in der Reihenfolge des ersten Aufrufs. Platznummern (T < 10000), Namen, Variablen und Unterprogramme werden gemeldet, nicht geraten. Prüfbericht: unbekanntes/entfallenes KPW, kein Exemplar, keine Messvorgabe, Abweichung zur WinTool-Liste. Im Parallellauf hat die WinTool-Werkzeugliste Vorrang; fehlt sie, liefert /api/werkzeugliste die FINDUS-Liste (quelle=findus). — Umgesetzt 14.12.2026 (ncprogramm.py). Ersetzt das Auslesen durch ValueFacturing und die Werkzeugliste in WinTool. DMG-Programme rufen fast alle per KPW-ID auf; Ausnahmen sind alte Programme (Anwender 14.12.2026). | dokumentiert |
| `Regel_RuestfotoBezug` | Rüstfotos hängen an Artikel + Arbeitsgang | regel: Ein Foto oder Hinweis braucht einen Artikel (mit AG) oder eine Vorrichtung. Beim Rüsten zeigt FINDUS alle aktiven Einträge zu Artikel + AG: Hauptfoto zuerst, dann Fotos derselben Maschine, dann andere Maschinen, jeweils neueste zuerst; veraltete nur aufgeklappt. Fotos werden nie gelöscht. Pflegen (Tags, Hinweis, Hauptfoto, veraltet) darf vorerst jeder Einrichter (und Admin); Aufnehmen jede buchende Rolle. — Anwender 14.12.2026 (Pflege evtl. später restriktiver). Umgesetzt in fotos.py, server.py (/api/foto…), Ansichten ruesten/foto/fotobild; Tests tests/test_fotos.py. | bestätigt |
| `Regel_RuestfotoDatenschutz` | Rüstfotos ohne Personenbezug | regel: Es wird nicht gespeichert, wer ein Foto aufgenommen oder geändert hat. Die App verkleinert das Foto (1600 px) und zeichnet es neu, der Server entfernt zusätzlich alle Metadaten (EXIF/GPS, XMP, ICC, Kommentare). Das Foto liegt auf dem Handy nur im Cache der App, nicht in der Galerie, und wird nach einem Tag gelöscht. Hinweis im Dialog: keine Personen fotografieren. Fotos zeigen Kundenteile: Sie bleiben im Haus, Claude sieht sie nicht. — DSGVO/BDSG; Regeln 1.3 START.md. | bestätigt |
| `Regel_QRTypen` | QR-Codes tragen ihren Typ | regel: FINDUS:RK:<Nr> Rüstkiste, FINDUS:ORT:<Code> Lagerort, FINDUS:MA:<KST> Maschine, FINDUS:VR:<Artikelnr> Vorrichtung. Gescannt mit der Kamera der App (ZXing, ohne Internet) oder einem Handscanner im Tastaturmodus. Je Ansicht landet der Code im passenden Feld (Umlagern: Was/Wohin, Foto: Vorrichtung); sonst öffnet er das Objekt. — 14.12.2026: QR-Scan in der Android-App umgesetzt (FindusApp.qr → window.findusQr). | bestätigt |
| `Regel_EinbauScan` | Bereitstellen ist kein Einbau | regel: Am Auftrag wird ein Werkzeug nur für eine Maschine bereitgestellt (Feld ziel: Maschine, T, ABK/AG); Ort, Einsatz und Werkzeugtabelle ändern sich dabei nicht. Eingebaut wird an der Maschine mit Chip + Maschinen-QR (Reihenfolge egal). FINDUS prüft: vorgesehene Maschine, offener Auftrag, Messung, Platz frei, gleiche KPW schon drin. Hinweise brauchen eine Bestätigung und werden im Journal festgehalten; ein belegter Platz sperrt. Erst dann beginnt der Einsatz und die Werkzeugtabellenzeile wird vorbereitet; beim Ausbau wird die Freigabe der Zeile vorbereitet. — Anwender 15.12.2026 (Lücke: Einsatz begann schon beim Buchen im Werkzeugraum). server.py einbau(), /api/einbau, Ansicht 'Einbau an der Maschine', Tests tests/test_einbau.py. | bestätigt |
| `Regel_Schwesterwerkzeug` | Schwesterwerkzeug nur nach Rückfrage | regel: Ist dieselbe KPW an derselben Maschine im selben Magazin schon eingebaut, fragt FINDUS beim Einbau „Als Schwesterwerkzeug einbauen?“. Zweck: Ersatz bei Standzeitende oder angesprungener Bruchkontrolle. Bestätigt bekommt das Exemplar duplo (2, 3 …) und ersatz_fuer (Platz des ersten); die Zeile trägt DUPLO/ERSATZ_FUER (Heidenhain RT, Siemens Duplo). — Anwender 15.12.2026. server.py einbau(), tests/test_einbau.py. | bestätigt |
| `Regel_MagazinTwin` | Zwei Revolver an EMCO Twin und Duoturn | regel: An Maschinen mit zwei Revolvern (EMCO Twin 7072, EMCO Duoturn 7158 und 7159) wählt der Einrichter beim Einbau den Revolver (magazin 1/2). Platz-Belegung und Schwesterwerkzeug werden je Revolver geprüft; dieselbe KPW in beiden Revolvern ist kein Schwesterwerkzeug. — Anwender 15.12.2026: Zwei-Revolver-Maschinen sind 7072 (Twin) sowie 7158 und 7159 (Duoturn) (index.html MAGAZINE). Bedarf je Kanal aus dem NC-Programm noch offen. | bestätigt |
| `Regel_Ersatzanforderung` | Ersatz anfordern und priorisiert abarbeiten | regel: Einrichter oder Bediener fordern Ersatz per Chip (oder Maschine + KPW) an; Pflicht sind der Grund (Bruch, Schneidenausbruch, normaler Verschleiß, Kollision, Maßabweichung, Aufbauschneide, Sonstiges mit Notiz) und ob die Maschine steht. Je Maschine + KPW gibt es nur eine aktive Anforderung; eine zweite stuft nur auf „Maschine steht“ hoch. Der Werkzeugraum arbeitet nach Priorität ab: Maschine steht → zuerst, dann früheste Bedarfszeit (Auftragsbeginn), dann Eingang. Vorschlag: freies gemessenes Exemplar desselben KPW, sonst neu bauen. Bereitstellen setzt ziel am Exemplar; erledigt ist die Anforderung beim Einbau per Scan an der Maschine. In der Spätschicht darf der Einrichter selbst bereitstellen. Nach Bruch, Schneidenausbruch oder Kollision gilt für das beschädigte Exemplar Messpflicht (Regel_NeuEinmessen). — Anwender 15.12.2026: Ersatzanforderung bauen, priorisiert vom Werkzeugraum abzuarbeiten, langfristig als Push. | Vorschlag |
| `Regel_PushErsatz` | Neue Ersatzanforderungen sofort melden | regel: Jede neue (oder auf „Maschine steht“ hochgestufte) Ersatzanforderung erscheint beim Werkzeugraum und Meister sofort als Banner mit Vibration und Ton, auf der Startseite mit Anzahl und Alter der ältesten. Zusätzlich schickt der Server sie an einen Webhook (FINDUS_PUSH_URL, Teams-Workflow oder Power Automate). Geplant: Push auf das Handy auch bei geschlossener App. — ersatz.melden(); Hook window.FindusApp.melden für eine spätere Benachrichtigung der Android-App. | Vorschlag |
| `Regel_WerkzeugraumFlow` | Werkzeugraum-Flow am Auftrag | regel: Beim Bereitstellen wählt ein Kisten-QR die Rüstkiste; eine freie Kiste wird an Auftrag/AG gebunden und die ausgewählten Exemplare werden hineingebucht. Aus dem Auftrag heraus gebaute Exemplare bekommen sofort ziel (Maschine, ABK/AG) und als Lagerort die Rüstkiste des Auftrags, sonst Vorbereitungsregal 1. Auftragszeilen öffnen bei gebautem Exemplar den Werkzeugpass und markieren ungemessene. — Regressionstest Werkzeugraum 15.12.2026, Punkte 3–5; Anwender: ja bitte. index.html buchen/book, neu/anlegen, auftrag. | bestätigt |
| `Regel_Spannzyklen` | Auf- und Abbauten je Aufnahme zählen | regel: Wird das Exemplar auf einer Aufnahme aktiv (Zusammenbau), zählt der Server einen Aufbau; wird es zerlegt oder gelöscht, einen Abbau. Änderungen am aufgebauten Werkzeug (Ort, Standzeit, Messwerte) zählen nicht. Zähler schreibt nur der Server; Altbestand wird beim ersten Ereignis aus den archivierten Montagen nachgezählt. 'Wartung erfasst' setzt 'seit Wartung' auf 0 und protokolliert Stand und Notiz. Grafana: findus.v_aufnahme_zyklen (Migration 0006). — Anforderung Anwender 15.12.2026: Schrumpfaufnahmen verlieren mit jedem Schrumpfzyklus Spannkraft und ggf. Rundheit. Umgesetzt server.py _zyklus_folgen, aufnahme_wartung; tests/test_aufnahme_zyklen.py. | bestätigt |
| `Regel_Programmkopf` | Programmkopf mitlesen und gegen den Auftrag prüfen | regel: Beim Ablegen eines NC-Programms liest FINDUS den Programmkopf (Kommentarzeilen ; SCHLÜSSEL: Wert vom Esprit-Postprozessor oder ; (SCHLÜSSEL)(Wert) plus ; Welche Maschine: … vom Heidenhain-Postprozessor der Fräsmaschinen): Artikelnummer, Zeichnungsnummer, Zeichnungsindex, Maschine, Spannung, Postprozessor, Datum und Kürzel des Programmierers (Autor; nur in der FINDUS-Datenbank im Haus, keine Auswertung über Personen). „-“ gilt als keine Angabe. Anderer Artikel oder Zeichnungsindex als im Auftrag mit derselben NC-Nummer = Fehler (Prüfbericht, DQ24). Die Maschine entscheidet die kinematische Gruppe (Regel_KinematischeGruppe, DQ25); nur wenn der Auftrag keine Gruppe trägt, wird die Kostenstelle aus dem Kopf verglichen (Warnung; mehrere Kostenstellen wie 7044/7046 passen alle). Der Einrichter sieht die Angaben im Auftrag. Ziel: Stehen alle Angaben in FINDUS beim Einrichter, kann der Kopf im NC-Programm entfallen. — Anwender 15.12.2026: umsetzen; Programmkopf kann langfristig wegfallen. Klammerformat ergänzt 16.12.2026 (echte Programme DMU 50 eVo und Hermle). Autor wird gespeichert: Entscheidung Anwender 16.12.2026 (vorher: nie). ncprogramm.kopf(), kopf_abgleich(), tests/test_ncprogramm.py. | Vorschlag |
| `Quelle_STEPDMS` | 3D-Modelle als STEP aus dem Prodat-DMS | regel: 3D-Daten der Artikel liegen als STEP-Dateien im DMS von Prodat; FINDUS muss sie nicht aus Esprit (Parasolid) erzeugen. Zeichnung und 3D-Viewer werden parallel entwickelt und später angebunden. — Anwender 15.12.2026. Stand der parallelen Entwicklung folgt. | Vorschlag |
| `Regel_NCFuehrendFINDUS` | NC fertig = Programm in FINDUS abgelegt | regel: Ob das NC-Programm eines Auftrags fertig ist, zeigt FINDUS am abgelegten Programmstand (Sammlung ncprogramme), weil nur dann sicher eine Werkzeugliste vorhanden ist. Der Prodat-Haken a2w_ncdone steht nur als Zusatz dabei (z. B. „in Prodat noch nicht als fertig gemeldet“). — Entscheidung Anwender 15.12.2026. index.html ncText/ncDoc. | bestätigt |
| `Regel_AuftragsstandZaehlen` | Auftragsstand aus den Werkzeugen gezählt | regel: Der Stand eines Auftrags wird aus seinen Werkzeugen gezählt: eingebaut, bereitgestellt, im Lager, zu bauen, dazu nicht gemessen. Anzeige: zu rüsten → in Vorbereitung (bereitgestellt/alle) → bereit zum Einbau → Einbau läuft (eingebaut/alle) → an Maschine; abgeschlossen setzt der Anwender. — Regressionstest 15.12.2026, Punkt 8. | bestätigt |
| `Regel_ZollerNachBedarf` | Zoller-Liste nach Bedarf | regel: „Warten auf Messung“ steht nach Dringlichkeit: zuerst bereitgestellte, aber ungemessene Exemplare (blockieren den Einbau), dann nach dem frühesten Termin eines offenen Auftrags, der das KPW braucht, zuletzt ohne Auftrag. Offene Messaufträge lassen sich zurückziehen (/api/zoller/zurueckziehen, Datei im Zoller-Ordner bleibt liegen); älter als ein Tag wird markiert. — Regressionstest 15.12.2026, Punkte 6 und 9. Punkt 9 (Hinweis bleibt stehen) ließ sich nicht nachstellen: der Server löscht den Messauftrag am Exemplar bei der Messung, die Anzeige verschwindet sofort. | bestätigt |
| `Regel_AuftragsKontext` | Arbeitskontext Auftrag beim Zusammenbauen | regel: Wer ein Werkzeug „für einen Auftrag“ zusammenbaut (Auftrag → fehlendes Werkzeug antippen), bleibt im Kontext dieses Auftrags, bis er zur Startseite oder in ein anderes Menü geht. Ein neuer Chip (Scan oder „Neuen Chip initialisieren“) bekommt KPW und passende Aufnahme vorgewählt, das fertige Werkzeug wird für den Auftrag bereitgestellt, und der Werkzeugpass sowie die Chip-Scan-Seite schlagen „Weiter: nächstes Werkzeug des Auftrags“ vor, bis alle vorhanden sind. Ohne Kontext bleibt alles wie vorher. Ist am Server kein Zoller eingerichtet (FINDUS_ZOLLER_AUS), zeigt „Am Zoller einmessen“ das an, statt zu fehlen. — Befund Anwender 18.12.2026 am Test-PC im Browser; Browser-Test tests/test_e2e_auftragskontext.py. | bestätigt |
| `Regel_PlatzEindeutig` | Ein Platz je Maschine und Magazin | regel: Ein Platz (T) an einer Maschine ist je Magazin höchstens einmal belegt. server.py prüft das bei jedem Schreiben eines Exemplars (verständliche Meldung), die Datenbank sichert es zusätzlich mit dem eindeutigen Index exemplar_platz_eindeutig (Migration 0008, auch SQLite). Ausgenommen ist Altbestand aus dem Import; doppelte Plätze dort meldet DQ26. Der Browser darf über /api/write kein Exemplar auf eine Maschine buchen – auch „Ausbau direkt auf andere Maschine“ läuft durch /api/einbau. — Regressionstest Einrichter 15.12.2026, Befund 2. Umgesetzt 16.12.2026, Tests tests/test_regression_befunde.py, tests/test_e2e_einrichter.py. | bestätigt |
| `Regel_Altbestand` | Import an Maschinen ist Altbestand | regel: Ein Import (wer = import bzw. import:<quelle>) legt Werkzeuge an Maschinen als Altbestand an (Exemplar.altbestand = true): der Einsatz wird geöffnet und gekennzeichnet, die Zeile für die Werkzeugtabelle bekommt Status „altbestand“ und wird nie in die Steuerung geschrieben. Der erste normale Aus- oder Einbau hebt das Kennzeichen auf. Grafana: findus.v_uebertragung. — Regressionstest Einrichter 15.12.2026, Befund 6. Umgesetzt 16.12.2026. Zu bestätigen: Einsätze aus dem Import im Controlling herausfiltern? | Vorschlag |
| `Regel_BefundWirdTest` | Jeder Befund wird ein Test | regel: Jeder Befund aus einem Regressionstest oder Betrieb wird als automatischer Test festgeschrieben (tests/), bevor oder während er behoben wird. Kein Fix ohne Test. Die automatische Prüfung läuft bei jedem Push; ist sie rot, wird nichts nach main übernommen. — Entwicklungsstandard, Bereich 2 (16.12.2026). Erste Befunde: tests/test_regression_befunde.py. | Vorschlag |
| `Pruefung_Automatisch` | Automatische Prüfung bei jedem Push | regel: GitHub Actions (.github/workflows/pruefen.yml): Python übersetzbar, JSON gültig, Ontologie/Schaubild/Hilfe aktuell, Datenschutz (datenschutz.py: IP/MAC, Personenfelder, Zugangsdaten), alle Tests mit SQLite und mit PostgreSQL (FINDUS_TEST_PG), Selbsttest gegen PostgreSQL, Migrationen leer zweimal, Migrationen mit Daten vom Stand main (db/upgrade_pruefen.py, alle Grafana-Sichten abgefragt), Oberfläche im Browser (Playwright, Rolle Einrichter, 412 px), Tests mit Zufallseingaben (hypothesis), Beispieldateien gegen Sollstand (tests/beispiele/), Android-App bauen. — Ausgebaut 16.12.2026. Die PostgreSQL-Tests fanden sofort einen Fehler: jsonb kam als dict, Ausbau schloss unter PostgreSQL keinen Einsatz (DB.lade kopiert jetzt). | bestätigt |
| `Pruefung_Nachtlauf` | Nächtliche Prüfung mit echten Daten im Haus | regel: nachtlauf.py, Aufgabe FINDUS\Nachtlauf (Standard 03:40, FINDUS_NACHTLAUF_UM): Probe-Import der neuesten Lieferungen (schreibt nichts), Datenqualität mit Vergleich zur Vornacht (Alarm ab +20 % und +10 Befunden oder neuer Fehler-Regel), Selbsttest gegen findus_test, Datenschutz-Prüfung des Repos mit der Sperrliste FINDUS_SPERRLISTE (nur auf dem PC). Bericht <Daten>\nachtlauf\, Alarm an FINDUS_NACHT_URL. — 16.12.2026. Echte Daten verlassen das Haus nicht; deshalb läuft dieser Teil nicht auf GitHub. | Vorschlag |
| `Regel_ZollerSchneidenform` | Messauftrag nur mit gültiger Schneidenform | regel: CES = WinTool-Fokus ohne führende Null (VF reicht den Fokus 1:1 durch, ZollerSchneidenForm.js). „05“ zeigt Pilot als „SF 05“ und bricht beim Messen ab, „5“ läuft. Gültig sind die Pilot-Formen 0–246 ohne 184, 193, 194, 200, 213, 236, 239–242; sonst und ohne Fokus kein Messauftrag (server.zoller_form). — Tests 90000004–90000007 und VF-Datei 10153/10165 am Hyperion 7229, 18.12.2026. | bestätigt |
| `Regel_Feldbenennung` | Einheitliche Feldnamen in der FINDUS-Datenbank | regel: Alle Spalten und Felder folgen FELD_REGELN (FN01–FN11): deutsch, snake_case, Wörter aus dem Wortschatz, Endungen nach Typ (_am, _unix, _dauer, ist_/hat_, Einheit), ein Begriff ein Name. Verzeichnis: FELDER, Soll-Schema: TABELLEN/SICHTEN, Zuordnung der Dokumentfelder: DOKUMENTFELDER. Die automatische Prüfung vergleicht die echte Datenbank damit. — Entscheidung Anwender 17.12.2026: Tabellen und Sichten sofort (Migration 0009), Dokumentfelder nach dem Pilot; Verzeichnis in der Ontologie. Prüfung: db/feldnamen.py, tests/test_feldnamen.py. | bestätigt |
| `Regel_UmbauMigration` | Umbenennen nur als Umbau-Migration mit Rückfall auf die Sicherung | regel: Migrationen ergänzen nur – außer Umbau-Migrationen (Dateiname enthält _umbau_). Sie dürfen umbenennen; scheitert das Einspielen danach, spielt das Aktualisieren den alten Programmstand UND die Sicherung von unmittelbar vor der Migration zurück (db/sicherung_einspielen.py). server.py stellt alte Datenbanken beim Start genauso um, damit SQLite und PostgreSQL gleich bleiben. — 17.12.2026, erste Umbau-Migration: 0009_umbau_feldnamen.sql. | bestätigt |
| `Regel_Verweise` | Verweise zwischen Sammlungen (ER-Modell) | regel: Jeder Verweis zwischen Sammlungen steht in BEZIEHUNGEN (quelle.py) mit Ziel, Kardinalität und Bedeutung. Daraus entstehen das ER-Diagramm und die Regel DQ27 „Verweis ins Leere“. Jedes Feld …_id, …_nr oder uid ist eigener Schlüssel, Verweis oder externer Schlüssel (EXTERNE_SCHLUESSEL); die automatische Prüfung erzwingt das. — 17.12.2026 (Bereich 2/3). Grundlage für echte Fremdschlüssel, wenn FINDUS Prodat ablöst. | bestätigt |
| `Regel_ZollerMessmodus` | Messmodus je Fertigungsverfahren und Schneidenform | regel: Wie VF (ZollerMsrMode.js, vereinfacht): Bohren (WinTool-Klassen 01xxxx, 0301xx, 0303xx) mit Form 5/38/39 und Drehen (04xxxx/05xxxx) → Measure2dMoveCross, sonst Measure2dCris360. Ohne MsrMode scheitert der Gewindebohrer („Fehler im Schneidenablauf“). Sonderfälle (Torus 5012, Planfräser 5003 Focus360Interval, Messprogramme 12/17/19/87) noch nicht nachgebaut. — server.zoller_messmodus; VF-Datei 10153 (MoveCross) / 10165 (Cris360), 18.12.2026. | bestätigt |
| `Regel_ExcelSchutzfelder` | Excel-Sammeln leert immer den Kunden, mit --streng auch Teilename, Autor, Namen | regel: excel_sammeln.py leert neben der Schwärzliste immer den Wert neben „Kunde:“ und die Spalte „Kunde“. Teilename, Ersteller-Kürzel und Namensspalten bleiben (interne Daten); mit --streng werden auch sie geleert (bei „Autor/Datum:“ bleibt das Datum). ruestblatt_excel_lesen.py übernimmt den Kunden nie. — Entscheidung Anwender 18.12.2026: Kürzel, Teilename und Namen bleiben drin, „es sind ja eh interne Daten“. | bestätigt |
| `Regel_ZollerStandardtoleranz` | Messtoleranzen ohne WinTool-Min/Max | regel: Wie VF (LaengenOber/UnterTol.js, QuerOber/UnterTol.js): Fräser/Scheiben/Fasen (5001/5004/5007) Z +3/−0,2, Eckmesserkopf (5002) Z +0,5/−0,3, Bohren Z −0,2, Drehen Z ±2; X ±0,3 bei 5001/5002/5004/5005. Mit WinTool-Min/Max gelten diese. — server.zoller_toleranz_standard; VF-Dateien 18.12.2026. | bestätigt |
| `Regel_RuestplanBezug` | Rüstplan: Zeichnungsindex und interner Index | regel: Ein Rüstplan gilt für Artikel + Zeichnungsindex + Maschine + NC-Programm. Jede inhaltlich neue Fassung erhöht den internen Index des Rüstplans; jede Fassung trägt den internen Index des NC-Programms an dieser Maschine. Zeigt die Maschine heute einen anderen NC-Index oder verlangt der Auftrag einen anderen Zeichnungsindex, weist die Rüstansicht darauf hin. Unbekannte Maschine = „?“ im Schlüssel, künftig beim Rüsten festhalten. — Anwender 18.12.2026 („unbedingt Zeichnungsindex und internen Index berücksichtigen“). NC-Nummer im Schlüssel wegen mehrerer Aufspannungen je Artikel und Maschine. | bestätigt |
| `Regel_RevolverDarstellung` | Revolver im Maßstab, Annahmen sichtbar | regel: Der Rüstplan zeigt den Revolver in Spindelrichtung und die gewählte Station von der Seite (Hauptspindel links, Gegenspindel rechts). Werkzeugmaße kommen aus dem Rüstblatt (Schaft, Platte, Ø, Ausspannlänge) und aus den KPW-Maßen; was fehlt, wird als angenommen ausgewiesen. Scheibe und Halterkörper sind Typmaße (BMT55). Die Darstellung ist keine Kollisionsprüfung. — Umgesetzt 18.12.2026 in index.html (rpTeil, rpRevolver, rpStation, rpMagSkizze). | Vorschlag |
| `Regel_RuestplanStufen` | Weg von Excel zum digitalen Rüstplan | regel: Stufe 1: Excel führt, FINDUS übernimmt jede neue Fassung (fuehrende_quelle = excel). Stufe 2: je Plan „Ab jetzt führt FINDUS“ – Excel-Importe werden ignoriert, Pflege in FINDUS, Ausdruck als Tabelle. Stufe 3: nur digital in der Rüstumgebung (Revolver als Bild mit anklickbaren Plätzen, später per Scan). — Zielbild Anwender 18.12.2026: „komplett von Excel weg und alles über FINDUS abbilden“. | bestätigt |
| `Befund_EspritNameKeineID` | Esprit-Werkzeugname ist keine Werkzeug-ID | regel: Die Benennung im Rüstblatt (Esprit, z. B. HSP_W) beschreibt die Rolle eines Werkzeugs, nicht ein bestimmtes Werkzeug: HSP_W kommt 98-mal mit 65 verschiedenen Halter/Schneide-Kombinationen vor, nur 9 von 168 häufigen Namen sind eindeutig. KPW Drehen daher aus Halter + Schneide ableiten; esprit_name bleibt Zusatzangabe. — Auswertung 18.12.2026, docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md. | dokumentiert |
| `Regel_NCNummerDrehen` | NC-Nummern Drehen wie beim Fräsen | regel: Auch beim Drehen (EMCO) heißen NC-Programme künftig zwei Buchstaben der kinematischen Gruppe + 5 Ziffern (wie AJ00033 beim Fräsen). Die NC-Nummer ist Teil des Rüstplan-Schlüssels und trägt den internen Index. Alte Nummern aus den Excel-Rüstblättern (1000035656_RST7 …) bleiben lesbar; der Rüstplan weist auf sie hin. Hyperturn 7193/7194/7232 = Gruppe AU (laut VF); Gruppe für Duoturn 7158/7159 und Twin 7072 offen. — Anwender 18.12.2026. | bestätigt |
| `Regel_TasterPasspruefung` | Messtaster: Passprüfung im Konfigurator | regel: Aufbau von der Maschine weg: Wechselteller → Verlängerungen → Würfel mit Taststiften je Richtung, oder ein Taststift. Das Gewinde nach außen eines Gliedes muss zum Gewinde nach innen des nächsten passen (Groß-/Kleinschreibung und Leerzeichen zählen nicht); ein Würfel hat je Richtung einen eigenen Anschluss, jede Richtung höchstens einmal; das Gesamtgewicht darf das Höchstgewicht des Wechseltellers nicht übersteigen (nur geprüft, wenn dort eingetragen). Ein Wechsel im Betrieb muss ebenso passen und dieselbe Art haben. — Umgesetzt 18.12.2026 in messtaster.pruefen(); der Katalog (Gewinde je Element) kommt aus dem Zeiss-Konfigurator-Export, Anwender pflegt ihn. | Vorschlag |
| `Regel_TasterKalibrierung` | Messtaster: Kalibrierstand je Antastelement | regel: Je Antastelement zählt die letzte Kalibrierung. Status: ok; fällig (Intervall in Tagen abgelaufen, nur wenn ein Intervall eingetragen ist); nach_wechsel (seit einem Wechsel nicht neu kalibriert – bei einem Taststift nur dieses Antastelement, bei Wechselteller, Verlängerung, Würfel und Schraube alle); nie. Ein Messtaster ist für ein Messprogramm verfügbar, wenn er frei ist (oder an der Messmaschine des Programms im Einsatz) und alle Antastelemente ok sind. Ein Ø effektiv, der um mehr als 5 % (mindestens 0,05 mm) vom Kugel-Ø abweicht, wird als Tippfehler abgelehnt, außer bewusst bestätigt. — Umgesetzt 18.12.2026 in messtaster.kalibrierstatus(); Kalibrierintervall und Plausibilitätsgrenze mit dem Messraum abstimmen. | Vorschlag |
| `Regel_TasterOhneRFID` | Messtaster ohne Chip: Nummer eintippen oder aus der Liste wählen | regel: Messtaster tragen keinen RFID-Chip und kein QR-Etikett (Entscheidung Anwender 18.12.2026). Gefunden werden sie über die Nummer (TE-00001) in der Liste; Systemnummern sind die Zeiss-Nummer (z. B. QT42001) oder TS-00001 fortlaufend. Nicht gespeichert wird, wer kalibriert oder gewechselt hat (Journal nur mit Kürzel). — Anwender 18.12.2026. | bestätigt |

### Hauptprogramm (.MPF)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `1_MAIN_MPF` | 1_MAIN.MPF | dateiname: 1_MAIN.MPF; bedeutung: Kanal 1, aus Esprit; laeuftIn: Kanal 1 (Frässpindel, Magazin) | dokumentiert |
| `2_MAIN_MPF` | 2_MAIN.MPF | dateiname: 2_MAIN.MPF; bedeutung: Kanal 2, aus Esprit; laeuftIn: Kanal 2 (unterer Revolver) | dokumentiert |
| `PORTAL_DIENST_MPF` | PORTAL_DIENST.MPF | dateiname: PORTAL_DIENST.MPF; bedeutung: Ersetzt PORTAL_MAIN; Auftragsschleife; laeuftIn: Kanal 4 (Portal); liest: RG[30] – schreibt K1/K2; schreibt: RG[31] – schreibt K4; schreibt: RG[32] – schreibt K4; schreibt: RG[34] – schreibt K4; liest: RG[35] – schreibt Esprit-Makro; ruftAuf: ENTLADEN_GSP.SPF; ruftAuf: BELADEN_HSP.SPF; ruftAuf: STAUBAND_TAKTEN.SPF | Vorschlag |

### Unterprogramm (.SPF)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `PORTAL_AUFTRAG_SPF` | PORTAL_AUFTRAG.SPF | dateiname: PORTAL_AUFTRAG.SPF; bedeutung: Aufruf aus Esprit-Makro in K1/K2; Handshake, Timeout; schreibt: RG[30] – schreibt K1/K2; liest: RG[31] – schreibt K4; liest: RG[33] – schreibt PARAMETER_MAIN | Vorschlag |
| `ENTLADEN_GSP_SPF` | ENTLADEN_GSP.SPF | dateiname: ENTLADEN_GSP.SPF; bedeutung: FT aus GSP entnehmen; laeuftIn: Kanal 4 (Portal) | Vorschlag |
| `BELADEN_HSP_SPF` | BELADEN_HSP.SPF | dateiname: BELADEN_HSP.SPF; bedeutung: RT in HSP laden; laeuftIn: Kanal 4 (Portal) | Vorschlag |
| `STAUBAND_TAKTEN_SPF` | STAUBAND_TAKTEN.SPF | dateiname: STAUBAND_TAKTEN.SPF; bedeutung: Band takten mit G4 F=Zeit; laeuftIn: Kanal 4 (Portal) | Vorschlag |
| `PARAMETER_SPF` | PARAMETER.SPF | dateiname: PARAMETER.SPF; bedeutung: Nullpunkte, Spanndruck H1/H2, Kühlung | dokumentiert |

### Werkzeugliste

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `TOOLLIST_SPF` | TOOLLIST.SPF | dateiname: TOOLLIST.SPF; bedeutung: Werkzeugliste im ARC, getrennt WZG CH1/CH2 | dokumentiert |

### Esprit-Kundenmakro

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Makro_PARKEN` | Esprit-Makro PARKEN | bedeutung: K1 Z3=R60, WAITM(10); K2 parken | Vorschlag |
| `Makro_ENTLADEN` | Esprit-Makro ENTLADEN | bedeutung: K2: SPOS, PORTAL_AUFTRAG(1,Ablage) – im Block IF _GSP==1 | Vorschlag |
| `Makro_BELADEN` | Esprit-Makro BELADEN | bedeutung: K1: SPOS, PORTAL_AUFTRAG(2) – im Block IF _HSP==1 | Vorschlag |
| `Makro_ZYKLUSENDE` | Esprit-Makro ZYKLUSENDE | bedeutung: GOTOS bzw. M30 bei Losende | Vorschlag |
| `Makro_UEBERGABE` | Esprit-Makro UEBERGABE | bedeutung: Übergabe HSP→GSP parametrisch (R30–R33, FXS) | Vorschlag |

### Bearbeitungszyklus

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `CYCLE81` | CYCLE81 | bedeutung: Bohren (MCALL) | dokumentiert |
| `CYCLE82` | CYCLE82 | bedeutung: Bohren mit Verweilzeit (MCALL) | dokumentiert |
| `CYCLE800` | CYCLE800 | bedeutung: Schwenken; B90 = radiale Werkzeugachse | dokumentiert |

### Dokument

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `FINDUS_Ideen` | FINDUS – Ideenspeicher (Stand 11.12.2026) | bedeutung: Rüst-Oberfläche mit Fotos (ansehen und am Gerät hinterlegen), Fotos mit Tags/Textfeldern, 3D-Viewer, Zeichnungen anzeigen, Prüfplan und Prüfmittel inkl. Bereitschaft, Chat/Ticketsystem für Störungen, Bildschirm spiegeln (Link auf Hallenmonitor), Zielbild: jeder Mitarbeiter hat ein FINDUS-Gerät für Fertigungsbuchungen (BDE) und PZE, Mehrmaschinenbedienung mit Zeitanteilen je Maschine für die Deckungsbeitragsrechnung, morgendlicher Arbeitsvorrat personenbezogen; (11.12.) Standzeitwarnung an den Bediener; Zeiss-Messmaschinen: Verwaltung der NC-Messprogramme und Messtasterverwaltung (Tastersysteme mit vielen Tastkugeln, Aufbau analog KPW: Komponenten → Tastersystem → Tastkugel mit Kalibrierwerten). — In der Roadmap als Status 'Idee' (Bereich Vision). Personenbezogene Punkte (PZE, Zeitanteile je Person, persönlicher Arbeitsvorrat) sind Beschäftigtendaten (DSGVO/BDSG): vor Umsetzung Zweck, Umfang, Speicherdauer und Information der Mitarbeiter klären, ggf. Datenschutzbeauftragten einbinden. Es gibt keinen Betriebsrat. | Vorschlag |
| `Zeiss_Tastersystem` | Zeiss-Tastersysteme (Konzept, Prototyp seit 18.12.2026) | bedeutung: Tastersystem QT42xxx aus Tasterelementen (Wechselteller, Verlängerung, Würfel, Taststifte mit Zeiss-Best.-Nr.); Antastelemente mit Nummer und Richtungsname (1_-Z, 2_+Y, 3_+X, 4_-Y, 5_-X, 6_-Z); Abbildung analog KPW (System = KPW, Antastelement = Messpunkt, Kalibrierhistorie je Element). Details findus/zeiss-taster.md, umgesetzt als Prototyp in findus/server/messtaster.py (docs/MESSTASTER.md). | Vorschlag |
| `FINDUS_Start` | FINDUS – Einstieg für neue Threads | bedeutung: findus/START.md: Stand, feste Regeln, Dateiübersicht und Startsätze je Thema (Zoller, Maschinenanbindung, Lager/Prodat/Hänel, App/Server, Ideen). Neue Threads lesen diese Datei zuerst. — Angelegt 12.12.2026 bei Aufteilung in Themen-Threads. | bestätigt |
| `FINDUS_Schaubild` | FINDUS Schaubild (Funktionen, Ablauf, Datenflüsse) | dateiname: docs/SCHAUBILD.md → docs/schaubild/index.html; bedeutung: Mermaid-Diagramme: Lebenslauf eines Werkzeugs, Funktionen der App, Datenflüsse; Status fertig/Prototyp/wartet/geplant. Wird in jedem Thread mit Änderungen an Funktionen oder Abläufen nachgeführt und als Artifact „FINDUS Schaubild“ veröffentlicht. — Angelegt 12.12.2026. Die Prüfung auf GitHub meldet, wenn index.html nicht neu gebaut wurde. | bestätigt |
| `FINDUS_ServerAufbau` | FINDUS-Server aufbauen (Anleitung) | dateiname: docs/SERVER-AUFBAU.md; bedeutung: Schritt für Schritt einen neuen FINDUS-Server aufbauen: Pakete, Datenbank, Zugangsdaten in /etc/findus/findus.env, Migrationen (db/migrate.py), Datenübernahme aus Sicherung oder Quellen, Dienst (findus.service), HTTPS (Caddyfile), tägliche Sicherung (sicherung.sh). Programm und Schema liegen im Repo, Zugangsdaten im Passwort-Manager, Daten in PostgreSQL + Sicherung. — Angelegt 12.12.2026. Migrationen an PostgreSQL 16 geprüft: identisches Schema wie server.py --init. | bestätigt |
| `FINDUS_Hilfe` | FINDUS-Hilfe (Knopf „?“ je Ansicht) | dateiname: docs/hilfe/texte.json → findus/server/static/index.html + docs/HILFE.md; bedeutung: Hilfe für Anwender: je Ansicht der App Titel, Wozu, Schritte, Wirkung eines Chip-Scans, Tipp. Eine Quelle, angezeigt in der App unter „?“ und als druckbare Fassung. Die Prüfung auf GitHub verlangt einen Text für jede Ansicht. — Angelegt 13.12.2026 (24 Ansichten). Weitere Hilfen geplant: Kurzanleitungen zum Aushängen, Videos, Störungsliste, Schulungsplan Pilot. | bestätigt |
| `Etikett_L4776` | Etikett Rüstkiste (Avery Zweckform L4776, 99,1 × 42,3 mm, Folie) | bedeutung: QR links (FINDUS:RK:00017), rechts 'FINDUS · Rüstkiste', Nummer groß mit größeren letzten drei Ziffern, Fuß 'Werk 2 · bei Rückgabe Kiste scannen'. Kein Auftrag auf dem Etikett. Erzeugt von findus/server/etiketten.py. — Layout vom Anwender 13.12.2026 vorläufig übernommen. Fächer: L4773 (63,5 × 33,9 mm). Später Einzeletiketten über Brother, langfristig RFID. | bestätigt |
| `FINDUS_WindowsTestserver` | FINDUS auf einem Windows-PC als Testserver (Anleitung) | dateiname: docs/WINDOWS-TESTSERVER.md; findus/server/windows_betrieb.py; findus/server/windows/*.bat; bedeutung: Leerer Windows-PC mit Admin-Rechten wird Dauer-Testserver bis zur Server-VM: Python, PostgreSQL, Git; Repo-Klon C:\FINDUS mit Deploy-Key (nur lesen); Aufgabenplanung als SYSTEM für Server (Wächter, ohne Zeitgrenze), tägliche Sicherung (pg_dump, 30 Tage) und Aktualisieren von GitHub main (Sicherung vor Migration, Rückfall und Sperre bei Fehler); Rechte auf Programmordner und .env auf SYSTEM/Administratoren beschränkt. Ohne PowerShell (IT-Rahmen). — Angelegt 14.12.2026, noch nicht auf dem echten PC erprobt. | Vorschlag |
| `FINDUS_Selbsttest` | FINDUS-Selbsttest gegen eine Testdatenbank | dateiname: findus/server/selbsttest.py; bedeutung: 11 Prüfungen gegen FINDUS_TEST_DB (Name muss 'test' enthalten, wird geleert): Dokumente, Versionskonflikt, SQL-Fehler in der Transaktion, Verbindungsabbruch, zwei Prozesse gleichzeitig, Benutzer, Lagerbeleg, Nummerngenerator, Zoller, Importabgleich/Datenqualität, HTTP-API. — 11 von 11 gegen PostgreSQL auf dem Windows-Testserver (14.12.2026). | bestätigt |
| `Etikett_Vorrichtung` | Etikett Vorrichtung (Avery L4776, auch L4773) | bedeutung: QR FINDUS:VR:<Artikelnummer>, Kopf 'FINDUS · Vorrichtung', Artikelnummer groß, Fuß = Bezeichnung. Erzeugt von etiketten.py (art=vorrichtung). | Vorschlag |

### Zuordnungssicherheit

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `ZS_s` | s = sicher | wert: s | dokumentiert |
| `ZS_w` | w = wahrscheinlich | wert: w | dokumentiert |
| `ZS_u` | u = unsicher | wert: u | dokumentiert |
| `ZS_offen` | offen = offen (rot) | wert: offen | dokumentiert |
| `ZS_ALLG` | ALLG = allgemeine Angabe / Schriftfeld | wert: ALLG | dokumentiert |

### Layoutkonfiguration (layout.json)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `layout_json` | layout.json | dateiname: claude/werkzeuge/layout.json | dokumentiert |

### Skript

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `pipeline_py` | pipeline.py | dateiname: claude/werkzeuge/pipeline.py; bedeutung: Gesamtablauf | dokumentiert |
| `ruestblatt_extract_py` | ruestblatt_extract.py | dateiname: claude/werkzeuge/ruestblatt_extract.py; bedeutung: ARC, .esprit, .prnx lesen | dokumentiert |
| `komponenten_py` | komponenten.py | dateiname: claude/werkzeuge/komponenten.py; bedeutung: Inventar laden, Halter zuordnen | dokumentiert |
| `holders_py` | holders.py | dateiname: claude/werkzeuge/holders.py; bedeutung: Halterketten deuten | dokumentiert |
| `draw_py` | draw.py | dateiname: claude/werkzeuge/draw.py; bedeutung: SVG-Zusammenbauzeichnungen | dokumentiert |
| `nc_analyse_py` | nc_analyse.py | dateiname: claude/werkzeuge/nc_analyse.py; bedeutung: Schnittweg, Zeiten, X/Z-Bereiche je AG | dokumentiert |
| `gen_py` | gen.py | dateiname: claude/werkzeuge/gen.py; bedeutung: HTML Werkzeugraum + Rüstblatt, Plausibilitätsprüfungen | dokumentiert |
| `zuordnung_py` | zuordnung.py | dateiname: claude/werkzeuge/zuordnung.py; bedeutung: Prüfblasen → Werkzeug-Vorschlag | dokumentiert |
| `korrektur_py` | korrektur.py | dateiname: claude/werkzeuge/korrektur.py; bedeutung: Korrekturliste | dokumentiert |
| `markieren_py` | markieren.py | dateiname: claude/werkzeuge/markieren.py; bedeutung: Zeichnung einfärben | dokumentiert |

### Ampelstatus

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `A_Rot` | rot | regel: Ende inkl. Nachfolge-AG + Transport nach Bedarfstermin | dokumentiert |
| `A_Gelb` | gelb | regel: Puffer < 3 AT | dokumentiert |
| `A_Grau` | grau | regel: kein offener Bedarf (Lagerfertigung, Lückenfüller) | dokumentiert |
| `A_Fett` | fett = bereit | regel: Vorgänger erledigt bzw. Material abgebucht | dokumentiert |
| `A_Unterstrichen` | unterstrichen | regel: Termin verschoben (ag_termv) | dokumentiert |

### Materiallage

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `ML_lagernd` | lagernd | wert: lagernd | dokumentiert |
| `ML_bestellt` | bestellt | wert: bestellt | dokumentiert |
| `ML_fehlt` | fehlt | wert: fehlt | dokumentiert |

### Schicht

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `S_Frueh` | Frühschicht | zeitraum: Mo–Fr 06:00–14:30 | dokumentiert |
| `S_Spaet` | Spätschicht | zeitraum: Mo–Do 14:00–23:45 | dokumentiert |
| `S_Mannlos` | Mannlos | zeitraum: Nächte Mo–Do, Fr 14:30 – Mo 06:00, Feiertage SH | dokumentiert |
| `S_Sonder` | Sonderschicht | zeitraum: Samstag, nur zum Defizitabbau (mitpln oder Szenario) | dokumentiert |

### Fähigkeit

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `F_RuestenEMCO` | Rüsten EMCO | faehigkeitFuer: Maschine 7193; faehigkeitFuer: Maschine 7194; faehigkeitFuer: Maschine 7232; faehigkeitFuer: Maschine 7158; faehigkeitFuer: Maschine 7159 | dokumentiert |
| `F_Bedienen` | Bedienen EMCO + 7072 | faehigkeitFuer: Maschine 7072 | dokumentiert |

### Transportzeit

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `T_intern` | intern | wert: 15 min / 4 h (Zuordnung offen) | dokumentiert |
| `T_int_ext` | intern → extern | wert: 2 Tage | dokumentiert |
| `T_ext_int` | extern → intern | wert: 1 Tag | dokumentiert |
| `T_ext_ext` | extern → extern | wert: 3 Tage | dokumentiert |

### Problemregel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `PR_Termin` | Bedarfstermin überschritten | prioritaet: 1; regel: Kundenbezug und Bedarfstermin < heute; meldetUeber: Microsoft Teams (Workflow-Webhook) | dokumentiert |
| `PR_MatFehlt` | Material fehlt | prioritaet: 1; regel: mat_lage = 'fehlt'; meldetUeber: Microsoft Teams (Workflow-Webhook) | dokumentiert |
| `PR_MatSpaet` | Material kommt zu spät | prioritaet: 2; regel: bestellt und Materialtermin > Bedarfstermin − 3 Tage; meldetUeber: Microsoft Teams (Workflow-Webhook) | dokumentiert |
| `PR_Planstart` | Planstart überschritten, nicht startbar | prioritaet: 2; regel: Planstart < jetzt, nicht begonnen, Vorgänger offen oder Material bestellt/fehlt; meldetUeber: Microsoft Teams (Workflow-Webhook) | dokumentiert |
| `PR_NCfehlt` | NC-Programm fehlt, Start < 2 Tage | prioritaet: 3; regel: a2w_ncdone nicht gesetzt, Planstart < jetzt + 2 Tage; meldetUeber: Microsoft Teams (Workflow-Webhook) | dokumentiert |

### Grafana-Dashboard

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `DB_Plantafel` | Plantafel (Entwurf v4) | dateiname: claude/plantafel/plantafel_dashboard.json; liestAus: Prodat PostgreSQL (lesend) | dokumentiert |
| `DB_Test7044` | Plantafel Test 7044 | uid: plantafel-test-7044; liestAus: Prodat PostgreSQL (lesend) | dokumentiert |

### Grafana-Datenquelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `DS_Prodat` | Prodat PostgreSQL (lesend) | uid: aea9klmchyl1cf | dokumentiert |

### Benachrichtigungskanal

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Teams` | Microsoft Teams (Workflow-Webhook) |  | dokumentiert |

### Lagerort (Werkzeugraum)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `LO_Rueckgabe` | Rückgaberegal |  | Vorschlag |
| `LO_Vorbereitung` | Vorbereitungsregal |  | Vorschlag |
| `LO_Werkzeugregal` | Werkzeugregal (WR-…) |  | Vorschlag |

### IT-System

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Sys_Prodat` | Prodat (ERP, PostgreSQL) | fuehrendFuer: Artikel inkl. Werkzeugkomponenten, Lagerbestand, ABK/AG, Termine, Kosten; angebundenUeber: Prodat PostgreSQL lesend — Testphase FINDUS: nur lesend auf Prodat. Später schreibt FINDUS direkt in die Prodat-Datenbank (Entscheidung Anwender 11.12.2026, wurde schon früher so gemacht). Langfristig wird Prodat abgelöst; FINDUS-Datenbank wird führend. | dokumentiert |
| `Sys_FINDUS` | FINDUS (Fertigungsnahe Informationsplattform für Disposition und Übersicht von Schneidwerkzeugen) | fuehrendFuer: Komplettwerkzeug-Stamm, Exemplare (Chip-UID), Messwerte, Einsatz, Journal, NC-Freigabe-Metadaten — Eigenes Schema findus in eigener PostgreSQL-DB; UI als Web-App, Auswertung in Grafana. Prototyp mit Testdatenbank existiert (27.11.2026). | Vorschlag |
| `Sys_WinTool` | WinTool (SQL Server, WTData.dbo) | ersetztDurch: FINDUS (Fertigungsnahe Informationsplattform für Disposition und Übersicht von Schneidwerkzeugen); fuehrendFuer: bisher: KPW-Stamm (tools/toolparts), Komponenten (parts), Werkzeuglisten (toollists/toollist), Zusammenbauzeichnungen aus DXF-Vorlagen; fuehrendFuer: Speicherort NC-Mappen (Programme, Quelle für VF), Komponenten, Komplettwerkzeuge; liefert Werkzeuge an SolidCAM — Entscheidung des Anwenders 27.11.2026: WinTool spielt künftig keine Rolle; Abbildung über Prodat + FINDUS. Daten einmalig per ODBC (DSN wintool) migrieren. | Vorschlag |
| `Sys_ValueFacturing` | ValueFacturing (Reinhausen) | ersetztDurch: FINDUS (Fertigungsnahe Informationsplattform für Disposition und Übersicht von Schneidwerkzeugen); fuehrendFuer: bisher an DMG: Werkzeug-Management, Zoller-Voreinstellprogramm, Postprozessor, Datenübertragung, NC-Management; fuehrendFuer: parst NC-Programm (TOOL CALL), prüft Magazin der KS, Netto-Liste, Bereitstellung, Programmübertragung an die Maschine und zurück nach WinTool; speichert selbst keine NC-Daten — Ablösegrund: kein RFID, Messwerte gehen beim Ausbau aus der Maschine verloren. | Vorschlag |
| `Sys_Zoller` | Zoller Einstell- und Messgerät | angebundenUeber: Zoller DB-Service (REST am Einstellgerät); angebundenUeber: Zoller Austauschverzeichnis (XML über UNC-Freigabe) — Die Übertragung an die Maschine übernimmt FINDUS, nicht der Zoller. Am Hyperion geprüft (17.12.2026): TFK1 (Chip-UID) und TFK3 kommen zurück, LongComment kommt als Auftrag-GUID zurück, Pilot legt einen unbekannten Werkzeugdatensatz selbst an. | dokumentiert |
| `Sys_Esprit` | Esprit (CAM) | fuehrendFuer: Halterketten je Programm, Einstellmaß L, Werkzeugliste je NC-Programm — CAM der Dreherei (EMCO). Die Fräserei (DMG) nutzt SolidCAM. | dokumentiert |
| `Sys_Grafana` | Grafana |  | dokumentiert |
| `Sys_SolidCAM` | SolidCAM (CAM Fräserei, läuft aus) | fuehrendFuer: CAM-Programme Fräserei, Postprozessor-Einstellungen; Komplettwerkzeuge werden aus WinTool importiert; ersetztDurch: hyperMILL (CAM Fräserei, neu) — NC-Programme gehen per IntegrationPackage (.xml) in die WinTool-NC-Mappe. Nach WinTool-Ablösung braucht der Werkzeugimport eine neue Quelle. | Vorschlag |
| `Sys_hyperMILL` | hyperMILL (CAM Fräserei, neu) | fuehrendFuer: Fräsprogramme (DMG); Erstellung der Werkzeuglisten noch offen — Werkzeuglisten: FINDUS liest sie beim Ablegen des Programms selbst aus den TOOL CALL-Sätzen (ncprogramm.py, 14.12.2026). Wie die Listen heute nach WinTool kommen (von Hand oder über VF), ist zu bestätigen. Werkzeugdaten für hyperMILL nach WinTool: offen. | dokumentiert |
| `Repo_FINDUS` | GitHub-Repo JustusKreyenberg/FINDUS (privat) | fuehrendFuer: Code, Dokumente, Ontologie, Schaubild des ganzen Projekts CNCnow; Änderungen nur per Branch; nach grüner automatischer Prüfung legt GitHub Actions den Pull Request an und übernimmt ihn nach main (Branches entwurf/… nur prüfen, nicht übernehmen) — Entscheidung Anwender 12.12.2026 (vollautomatisches Zusammenführen gewählt). Lokale Kopie beim Anwender: GitHub Desktop, C:\dev\FINDUS. Seit 16.12.2026 liest das Claude-Projekt „FINDUS“ im Firmenkonto das Repo über die Synchronisierung; die Projekt-Kopie unter claude/… entfällt. | bestätigt |
| `Claude_Projekt_FINDUS` | Claude-Projekt „FINDUS“ im Firmenkonto | fuehrendFuer: Arbeit mit Claude am ganzen Projekt CNCnow; liest Repo_FINDUS über die Synchronisierung, keine Kopien von Repo-Dateien als Projektdateien; bedeutung: Artifacts: FINDUS Prototyp https://claude.ai/artifact/TYhK9Q2dyqmrmwW2ucHAf9, FINDUS Schaubild https://claude.ai/artifact/FjubNw5yi7jpPLz7vDFmnV; Sheet FINDUS Roadmap – Featureliste https://claude.ai/artifact/LSLxSsFViXoZRDTN6BdbXQ — Umzug 16.12.2026. Das alte Projekt „CNCnow“ im persönlichen Konto wird nur noch gelesen. | bestätigt |
| `Zoller_Hyperion_7229` | Zoller Hyperion 500 (KST 7229, Zoller-Hyp-1) | angebundenUeber: Zoller Austauschverzeichnis (XML über UNC-Freigabe) | bestätigt |
| `Zoller_Venturion_7202` | Zoller Venturion 450 (KST 7202, Zoller-Vent-1) | angebundenUeber: Zoller Austauschverzeichnis (XML über UNC-Freigabe) — Gleiches Dateiformat wie der Hyperion (geprüft 11.12.2026). | bestätigt |

### Datenschnittstelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `SS_OPCUA_Heidenhain` | OPC UA (Heidenhain, DMG) | bedeutung: vorhanden; Werkzeugtabelle/Standzeit lesen, ggf. Programme übertragen; bedeutung: HEIDENHAIN OPC UA NC Server: Werkzeugdaten lesen/schreiben (Tool data management ab NC-Software 17 auf TNC 640/TNC7/TNC 620), NC-Programme importieren (Automation ab 11), gesperrte Werkzeuge erkennen; je verbundene Anwendung eine Software-Option (SIK 56–61); X.509-Zertifikate, SignAndEncrypt; Rechte über Benutzerverwaltung der Steuerung. — Laut Anwender (10.12.2026) ist die OPC-UA-Lizenz an fast allen Maschinen vorhanden. Je Maschine prüfen: NC-Software-Stand, ob die Option durch VF belegt ist. | dokumentiert |
| `SS_OPCUA_Siemens` | OPC UA (Siemens Sinumerik, EMCO) | bedeutung: vorhanden; Werkzeugdaten lesen, ggf. Programme übertragen | dokumentiert |
| `SS_CMI_Siemens` | CMI (Siemens) | bedeutung: im Einsatz laut Anwender; genaue Bedeutung/Umfang offen | offen |
| `SS_ProdatLesend` | Prodat PostgreSQL lesend | bedeutung: Views/Abfragen, Grafana-Datenquelle aea9klmchyl1cf | dokumentiert |
| `SS_ZollerDbService` | Zoller DB-Service (REST am Einstellgerät) | bedeutung: Zoller-Produkt auf dem Einstellgerät; HTTP/HTTPS, Benutzer/Passwort; legt Werkzeugdatensätze (TransferType Tool) oder Einrichteblätter (SettingSheet) an; Rückmeldung der Messergebnisse aktiv per REST-Aufruf vom Gerät — Gehört zu Zoller, nicht zu VF – FINDUS nimmt die Rückmeldung unter demselben Pfad an (server.py, …/toolMeasurementResult). Einsatz erst nach VF-Abschaltung; im Pilot Ordnerweg. | dokumentiert |
| `SS_ZollerAustausch` | Zoller Austauschverzeichnis (XML über UNC-Freigabe) | bedeutung: Soll-Daten als XML in TargetData-Ordner, Montagegrafiken in ToolGraphics; Ist-Daten zurück über Pilot-Ausgabe 'Ausgabe der Daten zur Maschine' (PostProcessorId Zoller.Dnc.StandardFormatter.PilotXmlFormatter), zyklisch abgefragt — Einfachster Weg für FINDUS ohne VF. Ordner am Hyperion (17.12.2026): SollDaten (Pilot holt neue Einrichteblätter ab und entfernt sie), IstDatenProduktiv (VF verschiebt nach Archive/Error), IstDatenTest (seit 2021 ungenutzt), Etikettdateien. Einen Ordner SollDatenTest gibt es nicht. Der Rückweg hängt an der Maschine in Pilot (Postprozessor + Kommunikation), nicht am Ordner. | dokumentiert |
| `ZF_LongComment` | Zoller-Feld LongComment | zollerFeld: LongComment; bedeutung: Freitext im Einrichteblatt; kommt in den Ist-Daten als KopfDaten/Auftrag@GUID zurück. VF schreibt seine Auftragsnummer hinein, FINDUS die Messauftragsnummer (9xxxxxxx). | bestätigt |
| `ZF_DuploNo` | Zoller-Feld DuploNo | zollerFeld: DuploNo; bedeutung: Schwesterwerkzeug-Nummer je ToolId; mögliche Exemplar-Kennung neben der UID | Annahme |
| `SS_Prodat_VF_SOAP` | Prodat ↔ VF (SOAP, Modul VF-Synchronisation) | bedeutung: Prodat → VF: ABK-Index, AG-Nr., Kostenstelle, PT-AT, NC-Programmnummer, VF-AG-Status; VF → Prodat: VF-AG-Status — Kandidat: FINDUS übernimmt dieselbe Schnittstelle. | dokumentiert |
| `SS_IntegrationPackage` | SolidCAM → WinTool (IntegrationPackage .xml) | bedeutung: NC-Programme zur Einlagerung in NC-Mappen | dokumentiert |
| `Prodat_ncdone` | Prodat-Felder NC-Programm am AG | bedeutung: ab2.a2_ncnr = NC-Programmnummer; ab2_wkstplan.a2w_ncdone = Programm fertig; ab2.a2_vfjobid = VF-Auftrags-ID; a2w_ncby = wer programmiert hat (personenbezogen; seit 16.12.2026 als nc_von im Auftrag, damit der Einrichter weiß, wen er bei Änderungswünschen anspricht; nicht in Auswertungen) | bestätigt |
| `WT_Tabellen` | WinTool-Tabellen (WTData.dbo) | bedeutung: ToolLists(Nr, Ident = NC-Programm, Descript, MachineNr, NCP, FileName) → ToolList(ToolListNr, ToolNr = KPW-ID, T = T-Nummer/Platz, D, H, S, Time) → Tools(Nr = KPW-ID, Descript, DMC, Length, CRadius, X1/Z1/R1 mit Min/Max, ToolLife, Locked, ReplacedBy, Drawing = Zeichnung als Binärdaten) → ToolParts(ToolNr, Pos, PartID, Nbr = Menge) → Parts(ID, UNr = Komponentennummer, Descript, Cutter, Adapter) — Kein Revolver/Station in ToolList (Handout-Annahme falsch). Personenfelder (Who, MSign, GSign, USign) nicht übernehmen. [Order] und [T-Number] in SQL klammern. | bestätigt |
| `WT_Geometrie` | WinTool-Geometrie der Komponenten (Parts, PartPics, ToolParts) | bedeutung: Parts: DMC = Durchmesser, Length = Gesamtlänge, CLength = Schneidenlänge, UseLength = nutzbare Länge, NeckDia = Halsdurchmesser, DMNose/ZNose = Nase, ZMax = Einspanntiefe, Teeth = Zähnezahl, PartPicID → PartPics. PartPics: PartShape = Kontur im WinTool-eigenen Format (Kennung „WTC_1.8“, nicht offen), DXFFullFileName = Pfad der ursprünglich importierten DXF-Datei, Ref/Size = Bezugspunkte. ToolParts.AdjZVal = Ausspannlänge je Komplettwerkzeug. Tools.Drawing = aus der Kontur generierte 2D-Ansicht (ebenfalls proprietär). — Zusammenbauskizzen im FINDUS-Prototyp werden aus diesen Maßen schematisch gezeichnet. Echte Umrisse nur aus DXF: zentral liegen nur PG-Aufnahmen und PG-Zangen (\\fs1\Datenaustausch\…); übrige DXF-Pfade zeigen auf temporäre Ordner einzelner Rechner und enthalten Benutzerkürzel (nicht übernehmen). | bestätigt |
| `WT_Bestand` | WinTool-Datenbestand (Export 04.12.2026) | bedeutung: 4.037 Komplettwerkzeuge (Tools.Nr 10000–14081, durchgehend 5-stellig) mit 10.853 Stücklistenzeilen; 57.065 Komponenten, davon nur 3.882 eigene (OwnerNr 0 'WinTool Anwender', 2.291 in Stücklisten benutzt), der Rest sind Herstellerkataloge (Hoffmann 43.417, CERATIZIT 8.133, D'Andrea 1.218, WinTool-Katalog 415); 5.916 Werkzeuglisten (ToolLists.Ident = NC-Programmnummer, meist 'VF-Werkzeugliste') mit 53.675 Positionen; 5.798 NC-Mappen auf 64 NC-Maschinen; SiteParts (Bestand) praktisch ungenutzt; Locked=1 bei 3.620 von 4.037 Werkzeugen. — Export per Excel-Makro als CSV (Personenfelder und Bilddaten entfernt). Import nach FINDUS: claude/findus/server/wintool_import.py. | bestätigt |
| `WT_CAMtools` | WinTool CAMtools (Übertragung an CAM) | bedeutung: Matrix Werkzeug × CAM-System mit Flag Transferred. Übertragen: hyperMILL 3.439, SolidCAM 2.764, ESPRIT EDGE 116, Esprit 14. Das CAM führt das Werkzeug unter derselben Nummer (Tools.Nr = KPW-ID) – keine eigene Fremd-ID. | bestätigt |
| `WT_Messvorgabe` | WinTool-Messvorgabe je Komplettwerkzeug (Tools) | bedeutung: Bis zu 3 Messpunkte: Z1/X1 (Soll-Länge / Soll-Durchmesser, X1 = 0 → nur Länge), Z2/X2 (11 Werkzeuge), Z3/X3 (ungenutzt); R1 = Schneidenradius (877); Toleranzen Z1Min/Max (4), X1Min/Max (12), R1Min/Max (0); Focus1 = Messfokus am Einstellgerät (21 bei 2.302 KPW: Fräser, Durchmesser + Länge; 05 bei 1.556: Bohrer/Fase, Länge an der Spitze; 04 bei 102); Prog1 = Messprogramm (fast immer 1); AWV1 (130, Bedeutung offen). Z1 = Gesamtlänge bei 3.893 von 4.035 KPW, X1 = DMC bei 2.290. — Import in FINDUS als kpw.mess; Messauftrag an den Zoller und Soll/Ist-Vergleich im Werkzeugpass. | bestätigt |
| `WT_Komponentenpflege` | WinTool-Komponentenpflege laut Handbuch HA-002 | bedeutung: Bezeichnung nach Benennungsschema (Fräsen/Drehen), EDV-Nr. = Prodat-Artikelnr. (Parts.UID), Bestellnummer mit _XXX = Lieferantenkürzel (Parts.MID), Pflichtfelder je Geometrie, wirksame Länge = Gesamtlänge − Nullpunkt (Nullpunkt-Tabellen nach Schaft-Ø), Fügebedingungen (ZYL-A/B/E, FDL-xx, VKT), Kennzeichen ist Schneide / ist namensgebend / ist Messpunkt (Parts.Cutter, NameGiving, MeasurePoint – Messpunkt nur 1× gesetzt), einstellbare Länge/Ø mit Min/Max (Parts.AdjZ, ZMin/ZMax, DMChange, DMMin/DMMax). — Quelle: WinTool-Handbuch HA-002 Rev. 3.0 (Findus-Ordner). Benennungsschema = Grundlage für Texterkennung (verbrauch_import.py) und Skizzen. | dokumentiert |
| `Steuerung_iTNC530_alt` | DMG mit iTNC 530, NC-Software 340490-04 SP6 | bedeutung: Ältere iTNC 530 (Einprozessor, Stand ca. 2008, PLC 4A0000_HEDR_01E). Der HEIDENHAIN OPC UA NC Server ist nur für TNC 640 (ab 34059x-10), TNC 620 und TNC7 erhältlich – nicht für die iTNC 530. Möglicher Weg: LSV2-Protokoll über Ethernet (wie TNCremo; Dateien wie TOOL.T und NC-Programme lesen/schreiben) bzw. Option HEIDENHAIN DNC. — Foto vom MOD-Menü einer DMG (Maschine ohne Nummer im Bild), 10.12.2026. Welche DMG welche Steuerung hat, ist offen. | dokumentiert |
| `Prodat_KSParameter` | Prodat-Kostenstellenparameter (Maske Kostenstelle → Maschinendaten) | bedeutung: Views trecnoparam.pivot__by__ksv_spezifikationen__view (ks.steuerung, ks.baujahr, ks.seriennummer, ksv.maschinnentyp …), _maschineneigenschaften__view (ks.werkzeugaufnahme, ks.wzkapa, ks.achsen, Verfahrwege …), _maschinenkonfiguration__view (ks.best, ks.3dtaster, ks.werkzeugbruch, ks.gegenspindel …), _netzwerkeigenschaften__view (ks.ip, ks.mac, ks.schnittstelle LAN/Seriell); Join tbl_dbrid = ksv.dbrid. — IP/MAC nicht in Chats/Projektdokumente übernehmen – FINDUS liest sie auf dem eigenen Server direkt aus Prodat. | bestätigt |
| `Zoller_VF_Format` | Zoller-Dateiformat (ValueFacturing-Schnittstelle) | bedeutung: Ist: EinstellSystemIstDaten/KopfDaten/Auftrag@GUID; WerkzeugDaten/KomplettWerkzeug@Id (= KPW) @DuploNr; EinstellSchneide: Laenge1 = Z, Quer = X als RADIUS, Radius = Schneidenradius, Winkel1/2; ValueFacturingTFK1–5 aus dem Auftrag zurückgespiegelt; mehrere Werkzeuge je Datei. Soll: Data/SettingSheet (SettingSheetId, LongComment, ToolList/ToolInList/Tool mit ToolId/TNo = KPW, Steps mit ZNominal/XNominal/Toleranzen, CES = WinTool-Fokus). WinTool X1 = Durchmesser, Zoller X = Radius (XNominal = X1/2). Ablage KST 7229: IstDatenProduktiv (VF verschiebt nach Archive/Error), IstDatenTest, SollDaten(Test), Etikettdateien (Crystal-Report-Etikett). — Geprüft an echten Dateien KST 7229 Zoller-Hyp-1 und KST 7202 Zoller-Vent-1, 11.12.2026; Rundweg mit FINDUS-Einrichteblatt 90000001 am Hyperion 17.12.2026: GUID = LongComment, TFK1/TFK3 zurückgespiegelt, CES = Schneidenform (Pflicht), leere TFK-Felder kommen als 'Leer', HostName leer bei Ausgabe über eine Testmaschine. | bestätigt |
| `Prodat_Inventar` | Prodat-Inventar (artinventar, artinventarausgabe) | bedeutung: artinventar: Einzelstück je Artikel (ainv_nr, Seriennummer, Ort, Kategorie/Typ, Prüfzyklus, letzte/nächste Prüfung, Freigabe, ABK, Werkzeug-Verweis). artinventarausgabe: Ausgabe an Ort/Person/Auftrag mit Datum, geplanter und tatsächlicher Rückgabe, ABK. Vorbild für Aufnahmen (Einbau = Ausgabe) und Messtaster (Prüfzyklus = Kalibrierung). | dokumentiert |
| `Prodat_Lesezugang` | Prodat-Benutzer findus_lesen (nur lesend) | bedeutung: Eigener Datenbankbenutzer auf Prodat mit default_transaction_read_only, statement_timeout 60 s, SELECT nur auf abk, ab2, ab2_wkstplan, ksv, art, lag und die trecnoparam-Maschinensichten; pg_hba nur für den FINDUS-Rechner. Keine Tabellen/Views in Prodat. Vorlage für die IT: findus/server/prodat_lesezugang.sql, Prüfung: windows_betrieb.py prodat-test. — 14.12.2026 vorbereitet, wartet auf die IT. Voraussetzung für Aufträge direkt per SQL (Datenqualität Teil 2). | Vorschlag |
| `SS_NCAblage` | NC-Programm ablegen (FINDUS) | bedeutung: POST /api/ncprogramm/ablegen?datei=…[&maschine=KST] mit der NC-Datei als Body (Programmierer; Einrichter nur mit maschine=), POST /api/ncprogramm/uebertragen {nr, maschine, index}, GET /api/ncprogramm?nr=…; Kommandozeile ncprogramm.py ablegen/ordner/uebertragen/zeigen/lesen. ordner liest einen Netzordner nur (verschiebt nichts). — Oberfläche für die Rolle Programmierer noch offen (docs/NC-PROGRAMM-ABLAGE.md). | Vorschlag |
| `Zoller_Pilot_Maschine` | Pilot-Maschine = Ziel der Ist-Daten | bedeutung: In Pilot bestimmt die gewählte Maschine (Datenausgabe) Postprozessor und Kommunikation der Ist-Daten. Hyperion 7229: 'ValueFacturing' (Postprozessor ValueFacturing XML, Kommunikation ValueFacturing → IstDatenProduktiv), Testmaschinen M-2009/M-2010 (Kommunikation Lokale Festplatte; M-2010 seit 17.12.2026 mit Postprozessor ValueFacturing XML für Tests ohne VF), M-001 Hermle C 20 U. — Für den Pilot eine eigene Maschine 'FINDUS' mit Ausgabe in den Freigabeordner anlegen, den server.py liest (--zoller-ein). | bestätigt |
| `Zoller_Adapter_7229` | Spindeladapter am Hyperion 500 (KST 7229) | bedeutung: 1 HSK63, 2 BBT30, 10 HSK63, 11 BMT55, 12 BBT30, 13 BMT55 85 mm, 14 BMT55 100 mm, 20 VDI-D25, 60 VDI-30. VF (ZollerAdapterAuswahl.js): 01 HSK-A-063 / 02 HSK-T-063 → 1, 03 BBT30 → 2. Im Einrichteblatt als <Adapter><AdapterId> im Tool, dann vorgewählt. — VF-Datei am Hyperion 18.12.2026; AdapterId/UsedAdapterId direkt am Tool wirken nicht. | bestätigt |
| `Zoller_Pilot_Format` | Pilot-Format Data/SettingSheet (Ausgabe über Lokale Festplatte) | bedeutung: Komplettes Einrichteblatt wie Pilot es intern führt: SettingSheet mit Adapter (AdapterId, AdapterType, Kalibrierung), Machine (MachineId, PostProcessorId, CommunicationDevice), ToolList/ToolInList/Tool (ToolId, DuploNo, ValueFacturingTFK1–3, UsedAdapterId, UsedAdapterName) und Step (ZNominal/XNominal, ZActual/XActual als Radius, RadiusActual, Angle1/2Actual, MeasureStartTime/EndTime, MeasureResult mit IsToleranceOk). Postprozessor 'ValueFacturing XML' = Zoller.Dnc.Formatter.XMLReinhausen.XMLReinhausenFormatter; Kommunikation 'Lokale Festplatte' = File.LocalHarddisk. — Dateien XMLReinhausenFormatter_1/2.xml vom Hyperion 7229, Test 90000001 (17.12.2026); server._pilot_nach_ist liest es. | bestätigt |
| `Zoller_Pruefschritt` | Prüfschritt (IsCheckStep) vor der Messung | bedeutung: VF stellt bei Bohrern (VF-Gruppe 1001) und Gewindebohrern (1004) mit WinTool-Form nicht 4/14/104/21 eine Stufe IsCheckStep True voran (ZollerCheckStep.js, Global/Common/CheckStep*.js). Bohrer: Form 34, FocusArea.1, Measure2dMoveCenter, CountEdges = Zähne, Z = Z − tan(90° − Spitzenwinkel/2)·Ø/2, X = Ø/2 ±0,05, Messfenster Ø/3 bei Ø < 12. Gewindebohrer: Form 57, Cris 360°, Z = Z − Gewindeanschnitt (WinTool-Komponente ZNOSE) − 1, X = Ø/2 ±0,1, Suchlauf Z aus. Pilot schreibt dessen Z = Soll zurück; FINDUS überspringt Prüfschritte beim Einlesen. — server.zoller_pruefschritt; geprüft gegen VF-Dateien 59549 (M8) und 59551 (Bohrer Ø 11,5, M12×1,5), 18.12.2026. Ohne Spitzenwinkel bzw. Anschnitt entfällt der Prüfschritt. | bestätigt |
| `Quelle_ExcelRuestblattEMCO` | Excel-Rüstblätter der EMCO-Maschinen (Altbestand Drehen) | bedeutung: Zwei Vorlagen: Hyperturn (7193, 7194, 7232: Haupt-/Gegenspindel = Revolver CHAN2, Magazin 1–3 = Frässpindel CHAN1, Sonstiges, Zoller) und Duoturn (7158, 7159: CH1/CH2 × Haupt-/Gegenspindel). Kopf: Artikel, Zeichnung/Index, PGM, Maschine/Laufzeit, Rohteil, Spannung je Spindel. Tabelle: Platz, Benennung (= Esprit-Werkzeug-ID), Halter, Schneide, Operation, Ausspannlänge (Sonstiges), Bemerkung, Soll-Standzeit (Stk). Portal-Block, Prüfmittel, Änderungen. Blatt Zoller überall leer. Lesen: werkzeuge/ruestblatt_excel_lesen.py. — 141 von 165 anonymisierten Blättern ausgewertet, 2115 Werkzeugzeilen. Vorschlag Sammlung ruestplaene (Artikel + Zeichnungsindex + Maschine). | dokumentiert |

### VF-AG-Status

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `VFS_Erstellung` | Programm wird erstellt | wert: Programm wird erstellt | dokumentiert |
| `VFS_Neu` | Neu | wert: Neu | dokumentiert |

### Standort (Werk)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Standort_HU` | Henstedt-Ulzburg (HU, Werk 2) | nummer: HU — Kürzel HU = Henstedt-Ulzburg (Werk 2). NICHT Ungarn. Kommt vor in Dateinamen (Inventar_HU, Inventar_AWZ_HU) und Bezeichnungen (EMCO-Kapa „HU Drehen“). | bestätigt |

### Werkzeugausgabesystem (Hänel)

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Haenel_HU` | Hänel-Werkzeugausgabe HU | bedeutung: 26 Tableaus, ca. 1.320 Plätze; Export .amd (Semikolon-CSV); Prodat-Lagerort 'HU \| WKZ' — Inventurabgleich 09.12.2026: claude/inventur/haenel-hu-inventur.md. | dokumentiert |

### Importquelle

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `Quelle_WinTool` | WinTool-Export (wintool_import.py) | liefertSammlung: kpw, werkzeuglisten, ncmaschinen, komponenten; bedeutung: vollständige Quelle; gilt nach 7 Tage ohne Lauf als veraltet (DQ18) | dokumentiert |
| `Quelle_ProdatAuftraege` | Prodat-Aufträge (prodat_auftraege.sql → auftraege_import.py) | liefertSammlung: auftraege; bedeutung: vollständige Quelle; gilt nach 1 Tag ohne Lauf als veraltet (DQ18) | dokumentiert |
| `Quelle_Verbrauch` | Verbrauchswerkzeuge (Hänel-Zählliste, Prodat-Bestand, WinTool) | liefertSammlung: verbrauch; bedeutung: vollständige Quelle; gilt nach 30 Tage ohne Lauf als veraltet (DQ18) | dokumentiert |

### Datenqualitätsregel

| ID | Bezeichnung | Angaben | Status |
|---|---|---|---|
| `DQ_DQ01` | DQ01 Werkzeugliste verweist auf unbekanntes KPW | schwere: fehler; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ02` | DQ02 Auftrag mit NC-Nummer ohne Werkzeugliste | schwere: warnung; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ03` | DQ03 Auftrag in Prodat nicht mehr offen, in FINDUS noch offen | schwere: warnung; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ04` | DQ04 Exemplar zu unbekanntem KPW | schwere: fehler; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ05` | DQ05 KPW in WinTool entfallen, Exemplar noch aufgebaut | schwere: fehler; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ06` | DQ06 KPW ohne Stückliste | schwere: warnung; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ07` | DQ07 Benutztes KPW ohne Messvorgabe | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ08` | DQ08 Messvorgabe unplausibel | schwere: warnung; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ09` | DQ09 T-Nummer ≠ KPW-Nummer | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ10` | DQ10 Mehrere Werkzeuglisten zu einer NC-Nummer | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ11` | DQ11 Verbrauchswerkzeug ohne Hänel-Nummer | schwere: warnung; zustaendig: Lager / Einkauf | dokumentiert |
| `DQ_DQ12` | DQ12 Bestand Hänel ≠ Prodat | schwere: hinweis; zustaendig: Lager / Einkauf | dokumentiert |
| `DQ_DQ13` | DQ13 Verbrauchswerkzeug nur über die Bezeichnung erkannt | schwere: hinweis; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ14` | DQ14 Stücklistenposition ohne Komponentendaten | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ15` | DQ15 Auftrag mit unplausiblen Plandaten | schwere: warnung; zustaendig: Meister / Fertigungsleitung | dokumentiert |
| `DQ_DQ16` | DQ16 Exemplar gemessen ohne Messwert | schwere: warnung; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ17` | DQ17 Stammdatensatz ohne Herkunft | schwere: hinweis; zustaendig: Administrator / IT | dokumentiert |
| `DQ_DQ18` | DQ18 Import veraltet | schwere: warnung; zustaendig: Administrator / IT | dokumentiert |
| `DQ_DQ19` | DQ19 Import abgebrochen | schwere: fehler; zustaendig: Administrator / IT | dokumentiert |
| `DQ_DQ20` | DQ20 NC-Programm ruft Werkzeug ohne gültige KPW-ID auf | schwere: fehler; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ21` | DQ21 NC-Programm ruft Werkzeuge über Platznummer oder Variable auf | schwere: warnung; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ22` | DQ22 Maschine fährt nicht den neuesten Programmstand | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ23` | DQ23 Werkzeugliste aus dem NC-Programm weicht von WinTool ab | schwere: hinweis; zustaendig: NC-Programmierer (KS 5001) | dokumentiert |
| `DQ_DQ26` | DQ26 Platz an einer Maschine doppelt belegt | schwere: fehler; zustaendig: Werkzeugraum/Voreinstellung | dokumentiert |
| `DQ_DQ27` | DQ27 Verweis ins Leere | schwere: warnung; zustaendig: Administrator / IT | dokumentiert |

## Datenbank: Feldnamen

Einzige Quelle: `FELDER`, `TABELLEN`, `SICHTEN`, `DOKUMENTFELDER` in `quelle.py`. Die automatische Prüfung (`db/feldnamen.py`) vergleicht die echte Datenbank damit.

### Regeln

- **FN01** Kleinbuchstaben, Ziffern und Unterstrich (snake_case), beginnt mit einem Buchstaben, höchstens 40 Zeichen; ä/ö/ü/ß als ae/oe/ue/ss.
- **FN02** Deutsch. Jedes Wort steht im WORTSCHATZ; Abkürzungen nur aus dem FELD_GLOSSAR (kpw, abk, ag, kst, nc, uid, Einheiten).
- **FN03** Ein Begriff, ein Name: Jeder Name steht einmal in FELDER mit Typ, Einheit und Bedeutung und heißt in jeder Tabelle, Sicht und Sammlung dasselbe.
- **FN04** Zeitpunkte enden auf _am (Tabellen: ISO-8601-Text in UTC, Sichten: timestamptz), Unix-Sekunden auf _unix, Zeitspannen (interval) auf _dauer.
- **FN05** Ja/Nein-Felder beginnen mit ist_ oder hat_.
- **FN06** Mengen mit Einheit enden auf die Einheit: _mm, _min, _h, _s, _eur, _prozent, _stueck, _px, _byte, _grad. „min“ heißt immer Minuten; Grenzen heißen _untergrenze/_obergrenze.
- **FN07** Zählungen beginnen mit anzahl_, Mittelwerte mit mittel_, Summen mit summe_.
- **FN08** id und nr nur als Schlüssel der eigenen Tabelle; als Verweis <gegenstand>_id bzw. <gegenstand>_nr (dokument_id, importlauf_nr, kpw_nr, maschine_nr). Sichten haben kein nacktes id/nr.
- **FN09** Tabellen heißen in der Einzahl (befund, importlauf), Sichten v_<gegenstand>[_je_<gegenstand>], Dokument-Sammlungen in der Mehrzahl.
- **FN10** Fremdformate behalten die Namen des fremden Systems und stehen gesammelt in einem Feld, das nach dem System heißt (lagerbelege.prodat, uebertragungen.zeile). Systemfelder beginnen mit _ (_herkunft).
- **FN11** Umbenennen ist eine Umbau-Migration (…_umbau_….sql): Beim Rückfall spielt das Aktualisieren die Sicherung von vor der Migration zurück.

### Abkürzungen

`abk` Arbeitsbegleitkarte (Fertigungsauftrag in Prodat), `ag` Arbeitsgang, `kst` Kostenstelle (Prodat), `kpw` Komplettwerkzeug (nie KW), `nc` Numerical Control: NC-Programm, `uid` UID des NFC-Chips, `id` Schlüssel (Text), `nr` Nummer, `cam` CAM-System, `eur` Euro, `mm` Millimeter, `min` Minuten (nie Minimum), `h` Stunden, `s` Sekunden, `px` Bildpunkte, `unix` Unix-Zeit in Sekunden, `byte` Byte, `grad` Winkelgrad, `prozent` Prozent, `v` Sicht (Präfix vor dem Namen einer Sicht), `g` Gramm, `tage` Tage

### Tabellen und Sichten (Schema findus)

| Tabelle/Sicht | Spalten |
|---|---|
| `dokument` | sammlung, id, daten, version, nr, ist_geloescht, geaendert_am |
| `zaehler` | name, wert |
| `benutzer` | kuerzel, name, rolle, passwort_hash, ist_aktiv |
| `sitzung` | token, benutzer_kuerzel, gueltig_bis_unix |
| `zoller_roh` | nr, eingegangen_am, inhalt, ergebnis |
| `zoller_datei` | datei, geaendert_unix, ergebnis |
| `importlauf` | nr, quelle, datei, beginn_am, ende_am, status, anzahl_neu, anzahl_geaendert, anzahl_unveraendert, anzahl_entfallen, anzahl_wieder_da, anzahl_abgelehnt, meldung |
| `importaenderung` | importlauf_nr, sammlung, dokument_id, aenderungsart, felder |
| `befund` | regel, sammlung, dokument_id, schwere, text, erstmals_am, zuletzt_am, erledigt_am |
| `schema_version` | nr, name, pruefsumme, eingespielt_am |
| `v_befund_offen` | regel, sammlung, dokument_id, schwere, text, erstmals_am, zuletzt_am, offen_dauer |
| `v_befund_je_regel` | regel, schwere, anzahl_offen, aeltester_befund_am |
| `v_importlauf` | importlauf_nr, quelle, datei, beginn_am, ende_am, status, anzahl_neu, anzahl_geaendert, anzahl_unveraendert, anzahl_entfallen, anzahl_wieder_da, anzahl_abgelehnt, meldung |
| `v_import_stand` | quelle, letzter_lauf_am, alter_dauer |
| `v_rueckmeldung` | rueckmeldung_id, abk, ag, kst, beginn_am, ende_am, stueck, ausschuss_stueck, ist_ruesten |
| `v_einsatz` | einsatz_id, uid, kpw_nr, maschine_nr, platz, abk, ag, beginn_am, ende_am, reststandzeit_beginn_prozent, reststandzeit_ende_prozent, standzeit_soll_min, verschleiss_laenge_mm, verschleiss_radius_mm, zustand, ziel, ist_altbestand, ist_offen, dauer_min, standzeit_verbrauch_prozent, stueck, ausschuss_stueck, anzahl_rueckmeldungen |
| `v_einsatz_je_kpw` | kpw_nr, anzahl_einsaetze, mittel_dauer_min, mittel_stueck, mittel_standzeit_verbrauch_prozent, mittel_standzeit_soll_min, anzahl_verschlissen_oder_beschaedigt, letzter_einsatz_am |
| `v_preis` | artikel_nr, preis_eur, preis_am, lieferant |
| `v_werkzeugkosten` | beleg_nr, gebucht_am, kst, abk, status, artikel_nr, menge, preis_eur, kosten_eur |
| `v_werkzeugkosten_je_abk` | abk, werkzeugkosten_eur, anzahl_positionen_ohne_preis, stueck, werkzeugkosten_je_stueck_eur |
| `v_aufnahme_zyklen` | uid, bezeichnung, typ, inventar_nr, anzahl_aufbauten, anzahl_abbauten, anzahl_waermezyklen, anzahl_aufbauten_seit_wartung, wartung_alle_aufbauten, wartung_status, letzter_aufbau_am, letzte_wartung_am, ist_nachgezaehlt |
| `v_aufnahme_zyklen_je_typ` | bezeichnung, typ, anzahl_aufnahmen, summe_aufbauten, mittel_aufbauten, hoechste_aufbauten, anzahl_wartung_faellig |
| `v_ersatzanforderung` | anforderung_nr, status, kpw_nr, maschine_nr, platz, abk, ag, grund, ist_stillstand, standmenge_stueck, loesungsart, angefordert_am, uebernommen_am, bereit_am, erledigt_am, dauer_bis_uebernommen_min, dauer_bis_bereit_min, dauer_bis_eingebaut_min |
| `v_ersatzanforderung_je_kpw` | kpw_nr, grund, anzahl_anforderungen, anzahl_mit_stillstand, mittel_standmenge_stueck, mittel_dauer_bis_eingebaut_min, zuletzt_am |
| `v_uebertragung` | uebertragung_id, angelegt_am, maschine_nr, kpw_nr, vorgang, status, platz, magazin |

### Feldverzeichnis

| Name | Typ | Einheit | Bedeutung |
|---|---|---|---|
| `_herkunft` | objekt |  | Systemfeld: woher ein importierter Datensatz stammt (Quelle, Importlauf, Prüfsumme) |
| `abgeglichen_am` | zeitpunkt |  | Letzter Importabgleich, der den Datensatz geliefert hat |
| `abgelegt_am` | zeitpunkt |  | Ablage einer Fassung |
| `abk` | text |  | Arbeitsbegleitkarte (Fertigungsauftrag in Prodat) |
| `aeltester_befund_am` | zeitpunkt |  | Erstes Auftreten des ältesten offenen Befunds |
| `aenderungen` | liste |  | Änderungen am Rüstplan bzw. Programm (datum_text, maschine_nr, aenderungsgrund, beschreibung, korrektur, ergebnis, mitarbeiter_kuerzel) |
| `aenderungsart` | text |  | Art einer Änderung im Importlauf: neu, geaendert, entfallen, wieder_da |
| `aenderungsgrund` | text |  | Grund einer Änderung (Oberfläche, Maß, Laufzeit …) |
| `ag` | text |  | Arbeitsgang innerhalb der ABK |
| `aktueller_index` | ganzzahl |  | Interner Index der aktuellen Fassung |
| `alter_dauer` | dauer |  | Alter der Daten seit dem letzten erfolgreichen Importlauf |
| `anforderung_nr` | text |  | Nummer einer Ersatzanforderung (EA-00001) |
| `angefordert_am` | zeitpunkt |  | Anforderung |
| `angelegt_am` | zeitpunkt |  | Anlage des Datensatzes |
| `anschluesse` | liste |  | Anschlüsse eines Würfels je Richtung (antastrichtung, gewinde) |
| `antastelement_nr` | ganzzahl |  | Nummer eines Antastelements innerhalb eines Tasters (1, 2, 3 …) |
| `antastelemente` | liste |  | Antastelemente (Taststifte) eines Tastersystems mit Nummer, Name (1_-Z), Richtung, Kugel-Ø |
| `antastrichtung` | text |  | Richtung eines Antastelements bzw. Würfel-Anschlusses: -Z, +Y, +X, -Y, -X |
| `antriebsrichtung` | text |  | axial oder radial (angetriebenes Werkzeug) |
| `anwahlwert` | zahl |  | Anwahlwert (WinTool AWV) |
| `anzahl_abbauten` | ganzzahl |  | Anzahl Abbauten (Werkzeug zerlegt) |
| `anzahl_abgelehnt` | ganzzahl |  | Anzahl abgelehnter Datensätze in einem Importlauf |
| `anzahl_anforderungen` | ganzzahl |  | Anzahl Ersatzanforderungen |
| `anzahl_aufbauten` | ganzzahl |  | Anzahl Aufbauten (Werkzeug montiert) |
| `anzahl_aufbauten_seit_wartung` | ganzzahl |  | Aufbauten seit der letzten Wartung |
| `anzahl_aufnahmen` | ganzzahl |  | Anzahl Aufnahmen |
| `anzahl_bauteile` | ganzzahl |  | Anzahl Bauteile eines KPW |
| `anzahl_einsaetze` | ganzzahl |  | Anzahl Einsätze |
| `anzahl_entfallen` | ganzzahl |  | Anzahl Datensätze, die in der Quelle fehlen |
| `anzahl_geaendert` | ganzzahl |  | Anzahl geänderter Datensätze in einem Importlauf |
| `anzahl_mit_stillstand` | ganzzahl |  | Anzahl Anforderungen, bei denen die Maschine stand |
| `anzahl_neu` | ganzzahl |  | Anzahl neuer Datensätze in einem Importlauf |
| `anzahl_offen` | ganzzahl |  | Anzahl offener Befunde |
| `anzahl_positionen_ohne_preis` | ganzzahl |  | Belegpositionen, für die kein Preis bekannt ist |
| `anzahl_rueckmeldungen` | ganzzahl |  | Anzahl Rückmeldungen |
| `anzahl_unveraendert` | ganzzahl |  | Anzahl unveränderter Datensätze in einem Importlauf |
| `anzahl_verschlissen_oder_beschaedigt` | ganzzahl |  | Anzahl Einsätze, die verschlissen oder beschädigt endeten |
| `anzahl_waermezyklen` | ganzzahl |  | Erwärmungszyklen eines Schrumpffutters (Auf- + Abbauten) |
| `anzahl_wartung_faellig` | ganzzahl |  | Anzahl Aufnahmen mit fälliger Wartung |
| `anzahl_wieder_da` | ganzzahl |  | Anzahl Datensätze, die nach dem Fehlen wieder geliefert wurden |
| `anzahl_zaehne` | ganzzahl |  | Anzahl Schneiden/Zähne |
| `artikel_nr` | text |  | Artikelnummer (Prodat ak_nr); nie die Bezeichnung |
| `artikel_text` | text |  | Kurzer Artikeltext zur Anzeige, ohne Artikelbezeichnung (Regel 1.3) |
| `aufgenommen_am` | zeitpunkt |  | Aufnahme eines Fotos |
| `aufspannung` | text |  | Aufspannung laut Programmkopf (z. B. 2/2) |
| `auftrag` | objekt |  | Gebundener Auftrag (ABK, AG, Maschine) |
| `ausgebaut_am` | zeitpunkt |  | Letzter Ausbau aus einer Maschine |
| `auskraglaenge_mm` | zahl | mm | Auskraglänge des Werkzeugs |
| `ausschuss_stueck` | zahl | stueck | Ausschussteile |
| `ausspannlaenge_mm` | zahl | mm | Ausspannlänge |
| `backen` | text |  | Backen (Greifer, Spannfutter) |
| `backenposition` | text |  | Position der Backen |
| `basis_index` | ganzzahl |  | Fassung, auf der eine zurückgesicherte Fassung beruht |
| `bauform` | text |  | Bauform aus WinTool |
| `bedarf_am` | zeitpunkt |  | Ab wann der Ersatz gebraucht wird |
| `befunde` | liste |  | Befunde des Prüfberichts |
| `beginn_am` | zeitpunkt |  | Beginn (Importlauf, Einsatz, Rückmeldung, geplanter Auftragsbeginn) |
| `beleg_nr` | text |  | Nummer eines FINDUS-Lagerbelegs (FINDUS-00001) |
| `bemerkung` | text |  | Freitext-Bemerkung |
| `benutzer_kuerzel` | text |  | Verweis auf einen Benutzer über sein Anmeldekürzel |
| `bereich` | text |  | Fertigungsbereich (z. B. Werk 2) |
| `bereit_am` | zeitpunkt |  | Ersatz steht bereit |
| `beschreibung` | text |  | Beschreibung (Freitext) |
| `bestand` | zahl |  | Lagerbestand |
| `bestand_prodat` | zahl |  | Lagerbestand laut Prodat |
| `bestell_nr` | text |  | Bestellnummer in Prodat |
| `betrifft` | text |  | Welche Kalibrierung ein Wechsel ungültig macht: alle oder der Name eines Antastelements (z. B. 3_+X) |
| `bewegt_am` | zeitpunkt |  | Letzte Umlagerung |
| `bezeichnung` | text |  | Bezeichnung des Gegenstands (Werkzeug, Aufnahme, Vorrichtung …), nie eine Artikelbezeichnung von Kundenteilen |
| `breite_px` | ganzzahl | px | Bildbreite |
| `cam_systeme` | liste |  | CAM-Systeme, in die das KPW übertragen ist |
| `datei` | text |  | Dateiname (ohne Ordner, wo nicht anders gesagt) |
| `daten` | json |  | Inhalt eines Dokuments als JSON |
| `datum_text` | text |  | Datum, wie eingetragen (nicht normiert) |
| `dauer_bis_bereit_min` | zahl | min | Dauer von der Anforderung bis zur Bereitstellung |
| `dauer_bis_eingebaut_min` | zahl | min | Dauer von der Anforderung bis zum Einbau |
| `dauer_bis_uebernommen_min` | zahl | min | Dauer von der Anforderung bis zur Übernahme |
| `dauer_min` | zahl | min | Dauer |
| `distanzstuecke` | text |  | Distanzstücke |
| `dokument_id` | text |  | Verweis auf ein Dokument (zusammen mit sammlung) |
| `duplo_nr` | text |  | Nummer des Schwesterwerkzeugs (Heidenhain DUPLO) |
| `durchmesser_effektiv_mm` | zahl | mm | Effektiver Kugeldurchmesser aus der Kalibrierung |
| `durchmesser_mm` | zahl | mm | Durchmesser (X als Ø) |
| `durchmesser_obergrenze_mm` | zahl | mm | Obere Toleranzgrenze des Durchmessers |
| `durchmesser_untergrenze_mm` | zahl | mm | Untere Toleranzgrenze des Durchmessers |
| `effektivzeit_h` | zahl | h | Gebuchte Effektivzeit |
| `eingegangen_am` | zeitpunkt |  | Eingang einer Lieferung (Zoller-Datei, REST-Aufruf) |
| `eingespielt_am` | zeitpunkt |  | Zeitpunkt, zu dem eine Migration eingespielt wurde |
| `einsatz_id` | text |  | Verweis auf den offenen Einsatz an einer Maschine |
| `element_nr` | text |  | Bestellnummer des Herstellers eines Tasterelements (Schlüssel des Katalogs taster_elemente) |
| `element_nr_alt` | text |  | Element_nr vor dem Wechsel |
| `element_nr_neu` | text |  | Element_nr nach dem Wechsel |
| `elementart` | text |  | Art eines Tasterelements: wechselteller, verlaengerung, wuerfel, taststift, schraube |
| `eltern_id` | text |  | Übergeordneter Lagerort |
| `ende_am` | zeitpunkt |  | Ende (Importlauf, Einsatz, Rückmeldung, geplantes Auftragsende) |
| `entfallen_am` | zeitpunkt |  | Seit wann der Datensatz in der Quelle fehlt (nicht gelöscht, nur markiert) |
| `entfallen_importlauf_nr` | ganzzahl |  | Importlauf, in dem der Datensatz zuerst fehlte |
| `erfasst_am` | zeitpunkt |  | Zeitpunkt, zu dem ein Eintrag (Buchung, Verlauf, Beleg) erfasst wurde |
| `ergebnis` | text |  | Ergebnis der Verarbeitung für Menschen |
| `erkannt_aus` | text |  | Woher die Einordnung stammt: WinTool oder Text |
| `erledigt_am` | zeitpunkt |  | Erledigung (Befund, Messauftrag, Ersatzanforderung) |
| `ersatz_fuer_platz` | text |  | Platz des Werkzeugs, das ein Schwesterwerkzeug ersetzt |
| `ersetzt_durch_nr` | text |  | Messauftrag, der diesen ersetzt |
| `ersteller` | text |  | Ersteller und Datum, wie im Rüstblatt eingetragen (interne Daten, Entscheidung Anwender 18.12.2026) |
| `erstellt_am` | datum |  | Erstellungsdatum laut Programmkopf |
| `erstmals_am` | zeitpunkt |  | Erstes Auftreten eines Befunds |
| `esprit_name` | text |  | Werkzeugname in Esprit (Benennung im Rüstblatt, z. B. HSP_W) – beschreibt die Rolle, nicht ein bestimmtes Werkzeug |
| `exemplar_nr` | text |  | Nummer eines Messtaster-Exemplars (TE-00001) |
| `fassung` | objekt |  | Inhalt einer Fassung eines Rüstplans (Spannung, Portal, Werkzeuge, Prüfmittel, Änderungen) |
| `felder` | json |  | Geänderte Felder mit altem und neuem Wert |
| `fertigteil_spannung` | objekt |  | Spannung des Fertigteils am Portal (backen, distanzstuecke, bemerkung) |
| `fokus` | text |  | Fokus-Code am Zoller (WinTool Focus) |
| `form` | text |  | Bauform eines Taststifts (gerade, Zylinder …) |
| `formabweichung_mm` | zahl | mm | Formabweichung der Kugel aus der Kalibrierung |
| `fuehrende_quelle` | text |  | Wer einen Rüstplan führt: excel (Stufe 1, parallel) oder findus (Stufe 2/3) |
| `geaendert_am` | zeitpunkt |  | Letzte Änderung des Datensatzes |
| `geaendert_unix` | unix | s | Änderungszeit einer Datei in Unix-Sekunden |
| `gebucht_am` | zeitpunkt |  | Buchung eines Belegs |
| `gebunden_am` | zeitpunkt |  | Bindung an einen Auftrag |
| `gemessen_am` | zeitpunkt |  | Zeitpunkt der Messung |
| `geometrie` | objekt |  | Maße einer Komponente |
| `geraet_nr` | text |  | Einstellgerät, angegeben mit seiner Kostenstelle (z. B. 7229) |
| `gesendet_am` | zeitpunkt |  | Versand einer Benachrichtigung |
| `gewartet_am` | zeitpunkt |  | Zeitpunkt der Wartung |
| `gewicht_g` | zahl | g | Gewicht in Gramm |
| `gewinde` | text |  | Gewinde eines Würfel-Anschlusses (z. B. M2) |
| `gewinde_aus` | text |  | Gewinde-Anschluss nach außen, vom Sensor weg |
| `gewinde_ein` | text |  | Gewinde-Anschluss zur Maschine hin; passt nur an das Gewinde nach außen (gewinde_aus) des vorigen Gliedes |
| `gewindeanschnitt_mm` | zahl | mm | Länge des Gewindeanschnitts (WinTool-Komponente ZNOSE), für den Zoller-Prüfschritt beim Gewindebohrer |
| `groesse_byte` | ganzzahl | byte | Dateigröße |
| `grund` | text |  | Grund einer Ersatzanforderung (Liste aus dem Werkzeugraum-Konzept) |
| `gueltig_bis_unix` | unix | s | Ablauf einer Sitzung in Unix-Sekunden |
| `haenel_auftrag` | text |  | Inhalt der .job-Datei für den Hänel-Lift |
| `haenel_nr` | text |  | Hänel-Artikelnummer (art.ak_nrhl) |
| `halter` | text |  | Halter, wie im Rüstblatt eingetragen (Freitext, später Komponente) |
| `hat_messpflicht` | wahr |  | Ersatz muss vor dem Einbau gemessen werden |
| `hat_zeiss_messprogramm` | wahr |  | Für das Teil gibt es ein Zeiss-Messprogramm |
| `hersteller` | text |  | Hersteller eines Bauteils (Standard Zeiss) |
| `hersteller_nr` | text |  | Bestellnummer des Herstellers |
| `hoechstdrehzahl` | ganzzahl |  | Höchstdrehzahl eines angetriebenen Halters in 1/min |
| `hoechste_aufbauten` | ganzzahl |  | Höchste Anzahl Aufbauten |
| `hoechstgewicht_g` | zahl | g | Höchstgewicht, das ein Wechselteller tragen darf (Summe aller Elemente) |
| `hoehe_px` | ganzzahl | px | Bildhöhe |
| `id` | text |  | Schlüssel des Datensatzes in seiner eigenen Tabelle oder Sammlung (nur dort; als Verweis heißt er <gegenstand>_id) |
| `importlauf_nr` | ganzzahl |  | Verweis auf einen Importlauf |
| `index` | ganzzahl |  | Interner Index einer Fassung |
| `index_je_maschine` | objekt |  | Interner Index je Maschine |
| `inhalt` | text |  | Unveränderter Inhalt einer Lieferung |
| `initialisiert_am` | zeitpunkt |  | Zeitpunkt, zu dem der Chip fest mit der Aufnahme verbunden wurde |
| `inventar_nr` | text |  | Inventarnummer einer Aufnahme |
| `ist_abgelegt` | wahr |  | Das NC-Programm liegt in der FINDUS-Ablage (ncprogramme) |
| `ist_adapter` | wahr |  | Komponente ist ein Adapter |
| `ist_ag_fertig` | wahr |  | Arbeitsgang ist fertig gemeldet |
| `ist_aktiv` | wahr |  | Datensatz ist in Gebrauch (Benutzer nicht gesperrt, Werkzeug nicht zerlegt, Aufnahme nicht ausgemustert) |
| `ist_altbestand` | wahr |  | Stammt aus einem Import (Werkzeug stand schon an der Maschine); nichts an die Steuerung |
| `ist_angetrieben` | wahr |  | Angetriebenes Werkzeug (AGW) |
| `ist_benutzt` | wahr |  | Komponente kommt in mindestens einem KPW vor |
| `ist_bevorzugt` | wahr |  | In WinTool als bevorzugt markiert |
| `ist_geloescht` | wahr |  | Datensatz ist gelöscht (bleibt für den Abgleich der Geräte stehen) |
| `ist_gemessen` | wahr |  | Werkzeug ist gemessen |
| `ist_hauptfoto` | wahr |  | Hauptfoto für Artikel + AG |
| `ist_nachgezaehlt` | wahr |  | Zähler wurde aus dem Archiv nachgezählt |
| `ist_nachschliff` | wahr |  | Artikel ist ein Nachschliff |
| `ist_nc_fertig` | wahr |  | NC-Programm ist laut Prodat fertig |
| `ist_offen` | wahr |  | Vorgang ist noch nicht abgeschlossen |
| `ist_ruesten` | wahr |  | Rückmeldung betrifft das Rüsten, nicht die Fertigung |
| `ist_schneide` | wahr |  | Komponente ist eine Schneide (Verbrauchswerkzeug) |
| `ist_standardwerkzeug` | wahr |  | KPW bleibt montiert (Standardwerkzeug) |
| `ist_stillstand` | wahr |  | Die Maschine steht |
| `ist_wintool_gesperrt` | wahr |  | In WinTool gesperrt (Locked, Bedeutung offen) |
| `kalibrierintervall_tage` | ganzzahl | tage | Nach wie vielen Tagen eine Kalibrierung fällig wird (leer = nie fällig) |
| `kalibriert_am` | zeitpunkt |  | Zeitpunkt einer Kalibrierung |
| `kalibrierungen` | liste |  | Kalibrierhistorie eines Messtasters, ein Eintrag je Antastelement und Lauf |
| `kanal` | text |  | Kanal der Steuerung: CH1 (Frässpindel/oberer Revolver) oder CH2 (Revolver) |
| `kennungen` | liste |  | QR- oder RFID-Kennungen |
| `kinematik_gruppe` | text |  | Kinematische Gruppe von Maschinen, auf denen ein NC-Programm 1:1 läuft (AA, AE …) |
| `klasse` | text |  | Werkzeugklasse aus WinTool |
| `komponente_nr` | text |  | Nummer einer Werkzeugkomponente |
| `komponenten` | liste |  | Komponenten (Stückliste) eines KPW |
| `konfiguration` | objekt |  | Aufbau eines Tasters: wechselteller, verlaengerungen, wuerfel, staebe, schrauben |
| `korrektur` | text |  | Durchgeführte Korrektur |
| `kosten_eur` | zahl | eur | Kosten |
| `kpw_nr` | text |  | Nummer eines Komplettwerkzeugs (KPW) |
| `kpw_nr_liste` | liste |  | Mehrere KPW-Nummern |
| `kst` | text |  | Prodat-Kostenstelle, auf die gebucht wird (bei Maschinen = Maschinennummer) |
| `kuehlung` | ganzzahl |  | Kühlungsart (WinTool-Code) |
| `kuerzel` | text |  | Anmeldekürzel eines Benutzers (eigene Tabelle benutzer) |
| `kugel_durchmesser_mm` | zahl | mm | Durchmesser der Tastkugel (Nennwert) |
| `kunden_nr` | text |  | Kundennummer (nie der Kundenname) |
| `kurzname` | text |  | Kurzname aus WinTool |
| `laenge_mm` | zahl | mm | Länge (Z) |
| `laenge_obergrenze_mm` | zahl | mm | Obere Toleranzgrenze der Länge |
| `laenge_untergrenze_mm` | zahl | mm | Untere Toleranzgrenze der Länge |
| `laengenkorrektur_nr` | ganzzahl |  | Nummer der Längenkorrektur (H) aus der Werkzeugliste |
| `lagerort` | text |  | Lagerplatz als Text (z. B. Hänel-Tableau und Fach) |
| `laufzeit_text` | text |  | Laufzeit je Teil, wie im Rüstblatt eingetragen (z. B. „7:00 min“) |
| `letzte_wartung_am` | zeitpunkt |  | Letzte Wartung |
| `letzter_abbau_am` | zeitpunkt |  | Letzter Abbau |
| `letzter_aufbau_am` | zeitpunkt |  | Letzter Aufbau |
| `letzter_einsatz_am` | zeitpunkt |  | Ende des letzten Einsatzes |
| `letzter_lauf_am` | zeitpunkt |  | Ende des letzten erfolgreichen Importlaufs |
| `lieferant` | text |  | Lieferant (Firma, keine Person) |
| `loesung` | objekt |  | Gewählte Lösung einer Ersatzanforderung |
| `loesungsart` | text |  | Art der Lösung: exemplar, neu_bauen |
| `magazin` | text |  | Magazin bzw. Revolver der Maschine (1, 2) |
| `maschine_name` | text |  | Bezeichnung der Maschine aus Prodat |
| `maschine_nr` | text |  | Maschine, angegeben mit ihrer Kostenstellen-Nummer (z. B. 7044) |
| `maschine_text` | text |  | Maschinenangabe, wie sie im NC-Programm steht |
| `maschinen` | liste |  | Mehrere Maschinennummern |
| `material` | text |  | Werkstoff eines Tasterelements (z. B. Titan, Kohlefaser) |
| `meldung` | text |  | Meldung eines Laufs für Menschen |
| `meldungsart` | text |  | Art der Benachrichtigung |
| `menge` | zahl |  | Menge in der Einheit des Artikels bzw. Auftragsmenge |
| `messauftrag` | objekt |  | Offener Messauftrag am Einstellgerät |
| `messauftrag_nr` | text |  | Nummer eines Messauftrags (9xxxxxxx) |
| `messlaenge_mm` | zahl | mm | Messlänge eines Taststifts |
| `messmaschine_nr` | text |  | Messmaschine (Kostenstellen-Nummer), an der kalibriert wurde |
| `messprogramm` | text |  | Messprogramm am Zoller |
| `messprogramm_nr` | text |  | Name bzw. Nummer eines Zeiss-Messprogramms (Schlüssel von taster_bedarf) |
| `messpunkt_nr` | ganzzahl |  | Nummer des Messpunkts (1–3) |
| `messstatus` | text |  | Messstand des Werkzeugs: offen, gemessen |
| `messvorgaben` | liste |  | Messpunkte mit Soll und Toleranz für das Einstellgerät |
| `messwerte` | liste |  | Messwerte des Werkzeugs (Zoller, Hand, Ausbau) |
| `mitarbeiter_kuerzel` | text |  | Kürzel aus dem Rüstblatt (interne Daten, Entscheidung Anwender 18.12.2026) |
| `mittel_aufbauten` | zahl |  | Mittlere Anzahl Aufbauten |
| `mittel_dauer_bis_eingebaut_min` | zahl | min | Mittlere Dauer bis zum Einbau |
| `mittel_dauer_min` | zahl | min | Mittlere Dauer |
| `mittel_standmenge_stueck` | zahl | stueck | Mittlere Standmenge |
| `mittel_standzeit_soll_min` | zahl | min | Mittlere Soll-Standzeit |
| `mittel_standzeit_verbrauch_prozent` | zahl | prozent | Mittlerer Standzeitverbrauch |
| `mittel_stueck` | zahl | stueck | Mittlere Stückzahl |
| `name` | text |  | Name des Gegenstands der Tabelle (Zähler, Benutzer, Ort, Migration …) |
| `nc_index` | ganzzahl |  | Interner Index des NC-Programms an dieser Maschine (ncprogramme.index_je_maschine) |
| `nc_nr` | text |  | Nummer eines NC-Programms (zwei Buchstaben = kinematische Gruppe, dann Ziffern) |
| `nc_programm` | objekt |  | Bezug auf das NC-Programm in der FINDUS-Ablage (nc_nr, ist_abgelegt, nc_index, neuester_index) |
| `neuester_index` | ganzzahl |  | Höchster interner Index eines NC-Programms über alle Maschinen |
| `notiz` | text |  | Freie Notiz |
| `nr` | ganzzahl |  | Laufende Nummer des Datensatzes in seiner eigenen Tabelle (nur dort; als Verweis heißt sie <gegenstand>_nr) |
| `offen_dauer` | dauer |  | Wie lange ein Befund schon offen ist |
| `operation` | text |  | Arbeitsschritt des Werkzeugs (aussen schruppen, Bohren axial …) |
| `ort` | text |  | Aktueller Ort: Maschinennummer, Lagerort oder Rüstkiste |
| `ortsart` | text |  | Art eines Lagerorts: bereich, regal, fach |
| `palette` | text |  | Palette bzw. Teileträger des Portals |
| `passwort_hash` | text |  | Passwort als gesalzener Hash, nie im Klartext |
| `phase` | text |  | Stand eines Auftrags im Rüstablauf (FINDUS führt) |
| `platz` | text |  | Platz im Werkzeugmagazin der Maschine (T-Nummer) |
| `portal` | objekt |  | Portallader: palette, rohteil_spannung, fertigteil_spannung |
| `position` | ganzzahl |  | Position in einer Stückliste oder Liste |
| `positionen` | liste |  | Positionen eines Belegs oder einer Liste |
| `postprozessor` | text |  | Postprozessor laut Programmkopf |
| `preis_am` | datum |  | Datum des Preises (Bestellung) |
| `preis_eur` | zahl | eur | Preis je Einheit |
| `prioritaet` | ganzzahl |  | Priorität (1 = höchste) |
| `prodat` | liste |  | Fremdformat: Buchungssätze in den Spaltennamen von Prodat (l_aknr, l_abgg …) |
| `prodat_artikel_nr` | text |  | Artikelnummer in Prodat, wo sie von der Hänel-Nummer abweicht |
| `programmierer_kuerzel` | text |  | Kürzel des Programmierers (Entscheidung 16.12.2026: „Programmiert von“) |
| `programmkopf` | objekt |  | Angaben aus dem Kopf des NC-Programms |
| `pruefmittel` | liste |  | Mess- und Prüfmittel (Freitext je Eintrag) |
| `pruefsumme` | text |  | Prüfsumme eines Inhalts (Datei, Datensatz, Migration) |
| `push` | objekt |  | Stand der Benachrichtigung (Banner, Webhook) |
| `quelle` | text |  | Herkunft eines Werts oder Datensatzes (prodat, wintool, zoller, hand …) |
| `radius_mm` | zahl | mm | Schneidenradius |
| `radius_obergrenze_mm` | zahl | mm | Obere Toleranzgrenze des Radius |
| `radius_untergrenze_mm` | zahl | mm | Untere Toleranzgrenze des Radius |
| `radiuskorrektur_nr` | ganzzahl |  | Nummer der Radiuskorrektur (D) aus der Werkzeugliste |
| `reduzierbuchsen` | text |  | Reduzierbuchsen |
| `regel` | text |  | Kennung einer Datenqualitätsregel (DQ01 …) |
| `reststandzeit_beginn_prozent` | zahl | prozent | Reststandzeit zu Beginn eines Einsatzes |
| `reststandzeit_ende_prozent` | zahl | prozent | Reststandzeit am Ende eines Einsatzes |
| `reststandzeit_prozent` | zahl | prozent | Reststandzeit des Werkzeugs |
| `richtung` | text |  | Buchungsrichtung: - Abgang, + Zugang |
| `rohteil` | text |  | Rohteil (Abmessung, Werkstoff), wie im Rüstblatt eingetragen |
| `rohteil_spannung` | objekt |  | Spannung des Rohteils am Portal (backen, distanzstuecke, bemerkung) |
| `rolle` | text |  | Fachrolle(n) eines Benutzers, kommagetrennt |
| `rueckmeldung_id` | text |  | Kennung einer Prodat-Rückmeldung |
| `sammlung` | text |  | Name der Dokument-Sammlung (exemplare, auftraege …) |
| `schaft_durchmesser_mm` | zahl | mm | Durchmesser des Schafts eines Taststifts |
| `schlagworte` | liste |  | Schlagworte (in der Oberfläche „Tags“) |
| `schluessel` | text |  | Kurzschlüssel einer Konfiguration: gleiche Elemente in gleicher Richtung = gleicher Schlüssel |
| `schneide` | text |  | Schneide/Wendeplatte/Bohrer, wie im Rüstblatt eingetragen (Freitext, später Komponente) |
| `schrauben` | liste |  | Schrauben einer Konfiguration; mit antastrichtung verschließen sie einen freien Würfelanschluss |
| `schwere` | text |  | Schwere eines Befunds: fehler, warnung, hinweis |
| `seite` | text |  | Spindelseite: HSP (Hauptspindel) oder GSP (Gegenspindel) |
| `soll_standzeit_stueck` | zahl | stueck | Soll-Standzeit in Stück (Regel_SollStandzeitRuestblatt) |
| `sorte` | text |  | Werkzeugsorte aus WinTool |
| `spannbacken` | text |  | Spannbacken bzw. Spannmittel |
| `spanndruck` | text |  | Spanndruck, wie eingetragen (z. B. „22 bar“) |
| `spannungen` | liste |  | Spannung je Kanal und Spindelseite (Spanndruck, Backen, Position, Distanzstücke, Reduzierbuchsen) |
| `spitzenwinkel_grad` | zahl | grad | Spitzenwinkel (WinTool CARC), für den Zoller-Prüfschritt beim Bohrer |
| `staebe` | liste |  | Taststifte einer Konfiguration (antastrichtung, element_nr) |
| `staende` | liste |  | Abgelegte Fassungen eines NC-Programms |
| `standmenge_stueck` | ganzzahl | stueck | Teile bis zum Ausfall des Werkzeugs |
| `standort` | text |  | Werk/Standort (HU = Henstedt-Ulzburg) |
| `standzeit_soll_min` | zahl | min | Soll-Standzeit |
| `standzeit_text` | text |  | Standzeit, wie eingetragen |
| `standzeit_verbrauch_prozent` | zahl | prozent | Verbrauchte Standzeit in einem Einsatz |
| `station` | ganzzahl |  | Station am Revolver (1–12); Platz 13–24 = zweiter Platz derselben Station |
| `status` | text |  | Bearbeitungsstand des Datensatzes; erlaubte Werte je Tabelle in der Ontologie |
| `steuerung` | text |  | Steuerung: heidenhain, siemens … |
| `stichwort` | text |  | Stichwort aus WinTool |
| `storniert_am` | zeitpunkt |  | Storno |
| `stueck` | zahl | stueck | Gefertigte Gutteile |
| `stueckliste` | liste |  | Stückliste eines Tasters: position, elementart, element_nr, bezeichnung, antastrichtung |
| `summe_aufbauten` | ganzzahl |  | Summe der Aufbauten |
| `system_nr` | text |  | Nummer eines Tastersystems (z. B. Zeiss QT42001 oder FINDUS TS-00001) |
| `systeme` | liste |  | Tastersysteme, die ein Messprogramm braucht (system_nr, bemerkung) |
| `teilename` | text |  | Teilename laut Programmkopf bzw. Rüstblatt (interne Daten; in Rüstblättern darf er an Claude, Entscheidung 18.12.2026) |
| `text` | text |  | Beschreibung für Menschen |
| `token` | text |  | Sitzungsschlüssel nach der Anmeldung |
| `traeger` | text |  | Aufnahme-Schnittstelle des KPW (z. B. HSK-A63) |
| `typ` | text |  | Bauart des Gegenstands der Tabelle (Aufnahme-, Komponenten-, Buchungstyp) |
| `uebernommen_am` | zeitpunkt |  | Übernahme durch den Werkzeugraum |
| `uebertragung_id` | text |  | Kennung einer Zeile für die Werkzeugtabelle der Steuerung |
| `uid` | text |  | UID des NFC-Chips; der Chip ist fest an der Aufnahme |
| `uid_ersetzt` | text |  | UID des Werkzeugs, das ersetzt werden soll |
| `veraltet_am` | zeitpunkt |  | Seit wann ein Foto veraltet ist |
| `verlaengerungen` | liste |  | Element_nr der Verlängerungen, von der Maschine weg |
| `verlauf` | liste |  | Verlauf eines Vorgangs |
| `verschleiss_laenge_mm` | zahl | mm | Verschleiß in der Länge (DL) |
| `verschleiss_radius_mm` | zahl | mm | Verschleiß im Radius (DR) |
| `version` | ganzzahl |  | Versionszähler eines Dokuments, steigt mit jeder Änderung (Konfliktprüfung) |
| `verwendung` | liste |  | Wo eine Vorrichtung verwendet wird (Artikel + AG) |
| `vorgang` | text |  | Art der Übertragung: einbau, ausbau |
| `vorlage` | text |  | Excel-Vorlage, aus der ein Rüstplan stammt (hyperturn, duoturn, alt) |
| `vorrichtung_nr` | text |  | Artikelnummer einer Vorrichtung |
| `vorschau_datei` | text |  | Dateiname des Vorschaubilds |
| `wartung_alle_aufbauten` | ganzzahl | aufbauten | Wartungsintervall in Aufbauten |
| `wartung_status` | text |  | Wartungsstand: ok, bald, fällig |
| `wartungen` | liste |  | Erfasste Wartungen |
| `wechsel` | liste |  | Wechselhistorie eines Messtasters (getauschte Elemente mit Grund) |
| `wechsel_am` | zeitpunkt |  | Zeitpunkt eines Elementwechsels |
| `wechselteller` | text |  | Element_nr des Wechseltellers einer Konfiguration |
| `werkstoff` | text |  | Werkstoff des Teils |
| `werkzeuge` | liste |  | Werkzeuge eines Auftrags bzw. NC-Programms |
| `werkzeugkosten_eur` | zahl | eur | Werkzeugkosten |
| `werkzeugkosten_je_stueck_eur` | zahl | eur | Werkzeugkosten je Gutteil |
| `werkzeugtraeger` | text |  | revolver oder magazin |
| `wert` | ganzzahl |  | Stand eines Zählers |
| `winkel1_grad` | zahl | grad | Winkel 1 der Schneide |
| `winkel2_grad` | zahl | grad | Winkel 2 der Schneide |
| `wintool_id` | text |  | Schlüssel in WinTool |
| `wintool_nr` | text |  | Nummer in WinTool |
| `wuerfel` | text |  | Element_nr des Würfels (leer = Einzeltaster) |
| `zeichnung_nr` | text |  | Zeichnungsnummer |
| `zeichnungsindex` | text |  | Index der Zeichnung |
| `zeile` | objekt |  | Fremdformat: Zeile der Werkzeugtabelle in den Spaltennamen der Steuerung (T, NAME, L, R, DL, DR …) |
| `zeiten` | objekt |  | Zeitpunkte der Stationen eines Vorgangs |
| `zerlegt_am` | zeitpunkt |  | Zerlegen des Werkzeugs |
| `ziel` | text |  | Wohin ein Werkzeug soll bzw. ging (Maschine mit Auftrag, Lager, zerlegt) |
| `zuletzt_am` | zeitpunkt |  | Letztes Auftreten bzw. letzter Vorgang |
| `zusammengebaut_am` | zeitpunkt |  | Zusammenbau des Werkzeugs |
| `zustand` | text |  | Zustand beim Ausbau: in_ordnung, verschlissen, beschaedigt |
| `zyklen` | objekt |  | Zähler der Auf- und Abbauten einer Aufnahme |

### Dokumentfelder: heute → nach der Konvention (Umbau nach dem Pilot)

| Sammlung | heute | neu |
|---|---|---|
| anforderungen | `bedarf_ab` | `bedarf_am` |
| anforderungen | `bez` | `bezeichnung` |
| anforderungen | `kw` | `kpw_nr` |
| anforderungen | `loesung.art` | `loesung.loesungsart` |
| anforderungen | `loesung.gemessen` | `loesung.ist_gemessen` |
| anforderungen | `m` | `maschine_nr` |
| anforderungen | `messpflicht` | `hat_messpflicht` |
| anforderungen | `push.art` | `push.meldungsart` |
| anforderungen | `push.ts` | `push.gesendet_am` |
| anforderungen | `standmenge` | `standmenge_stueck` |
| anforderungen | `steht` | `ist_stillstand` |
| anforderungen | `t` | `platz` |
| anforderungen | `ts` | `angefordert_am` |
| anforderungen | `uid_alt` | `uid_ersetzt` |
| anforderungen | `verlauf[].ts` | `verlauf[].erfasst_am` |
| anforderungen | `zeiten.angefordert` | `zeiten.angefordert_am` |
| anforderungen | `zeiten.bereit` | `zeiten.bereit_am` |
| anforderungen | `zeiten.erledigt` | `zeiten.erledigt_am` |
| anforderungen | `zeiten.storniert` | `zeiten.storniert_am` |
| anforderungen | `zeiten.uebernommen` | `zeiten.uebernommen_am` |
| aufnahmen | `aktiv` | `ist_aktiv` |
| aufnahmen | `bez` | `bezeichnung` |
| aufnahmen | `initialisiert` | `initialisiert_am` |
| aufnahmen | `inv` | `inventar_nr` |
| aufnahmen | `wartung_alle` | `wartung_alle_aufbauten` |
| aufnahmen | `wartungen[].bei_aufbau` | `wartungen[].anzahl_aufbauten` |
| aufnahmen | `wartungen[].ts` | `wartungen[].gewartet_am` |
| aufnahmen | `zyklen.abbau` | `zyklen.anzahl_abbauten` |
| aufnahmen | `zyklen.aufbau` | `zyklen.anzahl_aufbauten` |
| aufnahmen | `zyklen.letzte_wartung` | `zyklen.letzte_wartung_am` |
| aufnahmen | `zyklen.letzter_abbau` | `zyklen.letzter_abbau_am` |
| aufnahmen | `zyklen.letzter_aufbau` | `zyklen.letzter_aufbau_am` |
| aufnahmen | `zyklen.nachgezaehlt` | `zyklen.ist_nachgezaehlt` |
| aufnahmen | `zyklen.seit_wartung` | `zyklen.anzahl_aufbauten_seit_wartung` |
| auftraege | `_herkunft.am` | `_herkunft.abgeglichen_am` |
| auftraege | `_herkunft.entfallen` | `_herkunft.entfallen_am` |
| auftraege | `_herkunft.hash` | `_herkunft.pruefsumme` |
| auftraege | `_herkunft.lauf` | `_herkunft.importlauf_nr` |
| auftraege | `_herkunft.lauf_entfallen` | `_herkunft.entfallen_importlauf_nr` |
| auftraege | `art` | `artikel_text` |
| auftraege | `artikel` | `artikel_nr` |
| auftraege | `doc` | `id` |
| auftraege | `ende` | `ende_am` |
| auftraege | `kin_gruppe` | `kinematik_gruppe` |
| auftraege | `m` | `maschine_nr` |
| auftraege | `mname` | `maschine_name` |
| auftraege | `nc` | `nc_nr` |
| auftraege | `nc_von` | `programmierer_kuerzel` |
| auftraege | `ncdone` | `ist_nc_fertig` |
| auftraege | `prio` | `prioritaet` |
| auftraege | `start` | `beginn_am` |
| auftraege | `wkz` | `werkzeuge` |
| auftraege | `wkz[].kw` | `werkzeuge[].kpw_nr` |
| auftraege | `wkz[].standzeit` | `werkzeuge[].standzeit_soll_min` |
| buchungen | `ts` | `erfasst_am` |
| buchungen | `wer` | `benutzer_kuerzel` |
| einsaetze | `altbestand` | `ist_altbestand` |
| einsaetze | `bis` | `ende_am` |
| einsaetze | `kw` | `kpw_nr` |
| einsaetze | `m` | `maschine_nr` |
| einsaetze | `st_bis` | `reststandzeit_ende_prozent` |
| einsaetze | `st_von` | `reststandzeit_beginn_prozent` |
| einsaetze | `t` | `platz` |
| einsaetze | `von` | `beginn_am` |
| einsaetze | `vx` | `verschleiss_radius_mm` |
| einsaetze | `vz` | `verschleiss_laenge_mm` |
| exemplare | `aktiv` | `ist_aktiv` |
| exemplare | `altbestand` | `ist_altbestand` |
| exemplare | `ausgebaut` | `ausgebaut_am` |
| exemplare | `bez` | `bezeichnung` |
| exemplare | `duplo` | `duplo_nr` |
| exemplare | `einsatz` | `einsatz_id` |
| exemplare | `ersatz_fuer` | `ersatz_fuer_platz` |
| exemplare | `kw` | `kpw_nr` |
| exemplare | `messen` | `messstatus` |
| exemplare | `mw` | `messwerte` |
| exemplare | `mw[].auftrag` | `messwerte[].messauftrag_nr` |
| exemplare | `mw[].geraet` | `messwerte[].geraet_nr` |
| exemplare | `mw[].q` | `messwerte[].quelle` |
| exemplare | `mw[].r` | `messwerte[].radius_mm` |
| exemplare | `mw[].ts` | `messwerte[].gemessen_am` |
| exemplare | `mw[].vx` | `messwerte[].verschleiss_radius_mm` |
| exemplare | `mw[].vz` | `messwerte[].verschleiss_laenge_mm` |
| exemplare | `mw[].w1` | `messwerte[].winkel1_grad` |
| exemplare | `mw[].w2` | `messwerte[].winkel2_grad` |
| exemplare | `mw[].x` | `messwerte[].durchmesser_mm` |
| exemplare | `mw[].z` | `messwerte[].laenge_mm` |
| exemplare | `mw[].zustand` | `messwerte[].zustand` |
| exemplare | `st` | `reststandzeit_prozent` |
| exemplare | `t` | `platz` |
| exemplare | `ziel.anf` | `ziel.anforderung_nr` |
| exemplare | `ziel.m` | `ziel.maschine_nr` |
| exemplare | `ziel.t` | `ziel.platz` |
| exemplare | `zoller` | `messauftrag` |
| exemplare | `zoller.geraet` | `messauftrag.geraet_nr` |
| exemplare | `zoller.sid` | `messauftrag.messauftrag_nr` |
| exemplare | `zoller.ts` | `messauftrag.angelegt_am` |
| exemplare | `zusammengebaut` | `zusammengebaut_am` |
| fotos | `artikel` | `artikel_nr` |
| fotos | `breite` | `breite_px` |
| fotos | `bytes` | `groesse_byte` |
| fotos | `geaendert` | `geaendert_am` |
| fotos | `haupt` | `ist_hauptfoto` |
| fotos | `hoehe` | `hoehe_px` |
| fotos | `m` | `maschine_nr` |
| fotos | `tags` | `schlagworte` |
| fotos | `ts` | `aufgenommen_am` |
| fotos | `veraltet_seit` | `veraltet_am` |
| fotos | `vorrichtung` | `vorrichtung_nr` |
| fotos | `vorschau` | `vorschau_datei` |
| kisten | `angelegt` | `angelegt_am` |
| kisten | `auftrag.m` | `auftrag.maschine_nr` |
| kisten | `gebunden` | `gebunden_am` |
| komponenten | `nr` | `komponente_nr` |
| komponenten | `wt_id` | `wintool_id` |
| komponenten | `bez` | `bezeichnung` |
| komponenten | `adapter` | `ist_adapter` |
| komponenten | `schneide` | `ist_schneide` |
| komponenten | `dmc` | `durchmesser_mm` |
| komponenten | `len` | `laenge_mm` |
| komponenten | `benutzt` | `ist_benutzt` |
| kpw | `_herkunft.am` | `_herkunft.abgeglichen_am` |
| kpw | `_herkunft.entfallen` | `_herkunft.entfallen_am` |
| kpw | `_herkunft.hash` | `_herkunft.pruefsumme` |
| kpw | `_herkunft.lauf` | `_herkunft.importlauf_nr` |
| kpw | `_herkunft.lauf_entfallen` | `_herkunft.entfallen_importlauf_nr` |
| kpw | `a` | `anzahl_aufnahmen` |
| kpw | `al` | `auskraglaenge_mm` |
| kpw | `b` | `anzahl_bauteile` |
| kpw | `bez` | `bezeichnung` |
| kpw | `d` | `durchmesser_mm` |
| kpw | `laenge` | `laenge_mm` |
| kpw | `r` | `radius_mm` |
| kpw | `zaehne` | `anzahl_zaehne` |
| kpw | `spitzenwinkel` | `spitzenwinkel_grad` |
| kpw | `anschnitt` | `gewindeanschnitt_mm` |
| kpw | `standzeit` | `standzeit_soll_min` |
| kpw | `wt_locked` | `ist_wintool_gesperrt` |
| kpw | `bevorzugt` | `ist_bevorzugt` |
| kpw | `cam` | `cam_systeme` |
| kpw | `angelegt` | `angelegt_am` |
| kpw | `geaendert` | `geaendert_am` |
| kpw | `kw` | `kpw_nr` |
| kpw | `standard` | `ist_standardwerkzeug` |
| kpw | `komp` | `komponenten` |
| kpw | `komp[].pos` | `komponenten[].position` |
| kpw | `komp[].nr` | `komponenten[].komponente_nr` |
| kpw | `komp[].bez` | `komponenten[].bezeichnung` |
| kpw | `komp[].menge` | `komponenten[].menge` |
| kpw | `komp[].schneide` | `komponenten[].ist_schneide` |
| kpw | `komp[].adapter` | `komponenten[].ist_adapter` |
| kpw | `komp[].typ` | `komponenten[].typ` |
| kpw | `komp[].g` | `komponenten[].geometrie` |
| kpw | `mess` | `messvorgaben` |
| kpw | `mess[].nr` | `messvorgaben[].messpunkt_nr` |
| kpw | `mess[].z` | `messvorgaben[].laenge_mm` |
| kpw | `mess[].x` | `messvorgaben[].durchmesser_mm` |
| kpw | `mess[].r` | `messvorgaben[].radius_mm` |
| kpw | `mess[].fokus` | `messvorgaben[].fokus` |
| kpw | `mess[].prog` | `messvorgaben[].messprogramm` |
| kpw | `mess[].awv` | `messvorgaben[].anwahlwert` |
| kpw | `mess[].zmin` | `messvorgaben[].laenge_untergrenze_mm` |
| kpw | `mess[].zmax` | `messvorgaben[].laenge_obergrenze_mm` |
| kpw | `mess[].xmin` | `messvorgaben[].durchmesser_untergrenze_mm` |
| kpw | `mess[].xmax` | `messvorgaben[].durchmesser_obergrenze_mm` |
| kpw | `mess[].rmin` | `messvorgaben[].radius_untergrenze_mm` |
| kpw | `mess[].rmax` | `messvorgaben[].radius_obergrenze_mm` |
| lagerbelege | `job` | `haenel_auftrag` |
| lagerbelege | `kennung` | `beleg_nr` |
| lagerbelege | `pos` | `positionen` |
| lagerbelege | `pos[].art` | `positionen[].artikel_nr` |
| lagerbelege | `pos[].prodat` | `positionen[].prodat_artikel_nr` |
| lagerbelege | `pos[].hl` | `positionen[].haenel_nr` |
| lagerbelege | `pos[].menge` | `positionen[].menge` |
| lagerbelege | `ts` | `erfasst_am` |
| lagerbelege | `wer` | `benutzer_kuerzel` |
| messauftraege | `erledigt` | `erledigt_am` |
| messauftraege | `ersetzt_durch` | `ersetzt_durch_nr` |
| messauftraege | `geraet` | `geraet_nr` |
| messauftraege | `pos` | `positionen` |
| messauftraege | `pos[].duplo` | `positionen[].duplo_nr` |
| messauftraege | `pos[].kw` | `positionen[].kpw_nr` |
| messauftraege | `pos[].uid` | `positionen[].uid` |
| messauftraege | `sid` | `messauftrag_nr` |
| messauftraege | `ts` | `angelegt_am` |
| montagen | `aktiv` | `ist_aktiv` |
| montagen | `bez` | `bezeichnung` |
| montagen | `kw` | `kpw_nr` |
| montagen | `mw` | `messwerte` |
| montagen | `st` | `reststandzeit_prozent` |
| montagen | `zerlegt` | `zerlegt_am` |
| montagen | `zusammengebaut` | `zusammengebaut_am` |
| ncmaschinen | `code` | `kinematik_gruppe` |
| ncmaschinen | `wt_nr` | `wintool_nr` |
| ncprogramme | `aktuell` | `aktueller_index` |
| ncprogramme | `kopf` | `programmkopf` |
| ncprogramme | `kopf.artikel` | `programmkopf.artikel_nr` |
| ncprogramme | `kopf.autor` | `programmkopf.programmierer_kuerzel` |
| ncprogramme | `kopf.erstellt` | `programmkopf.erstellt_am` |
| ncprogramme | `kopf.kundennummer` | `programmkopf.kunden_nr` |
| ncprogramme | `kopf.maschine` | `programmkopf.maschine_nr` |
| ncprogramme | `kopf.maschine_text` | `programmkopf.maschine_text` |
| ncprogramme | `kopf.maschinen` | `programmkopf.maschinen` |
| ncprogramme | `kopf.postprozessor` | `programmkopf.postprozessor` |
| ncprogramme | `kopf.spannung` | `programmkopf.aufspannung` |
| ncprogramme | `kopf.teilename` | `programmkopf.teilename` |
| ncprogramme | `kopf.zeichnung` | `programmkopf.zeichnung_nr` |
| ncprogramme | `kopf.zeichnungsindex` | `programmkopf.zeichnungsindex` |
| ncprogramme | `maschinen` | `index_je_maschine` |
| ncprogramme | `nc_maschine` | `kinematik_gruppe` |
| ncprogramme | `nr` | `nc_nr` |
| ncprogramme | `staende[].basis` | `staende[].basis_index` |
| ncprogramme | `staende[].kopf` | `staende[].programmkopf` |
| ncprogramme | `staende[].maschine` | `staende[].maschine_nr` |
| ncprogramme | `staende[].ts` | `staende[].abgelegt_am` |
| orte | `art` | `ortsart` |
| orte | `eltern` | `eltern_id` |
| preise | `_herkunft.am` | `_herkunft.abgeglichen_am` |
| preise | `_herkunft.entfallen` | `_herkunft.entfallen_am` |
| preise | `_herkunft.hash` | `_herkunft.pruefsumme` |
| preise | `_herkunft.lauf` | `_herkunft.importlauf_nr` |
| preise | `_herkunft.lauf_entfallen` | `_herkunft.entfallen_importlauf_nr` |
| preise | `art` | `artikel_nr` |
| preise | `bestellung` | `bestell_nr` |
| preise | `datum` | `preis_am` |
| preise | `preis` | `preis_eur` |
| rueckmeldungen | `_herkunft.am` | `_herkunft.abgeglichen_am` |
| rueckmeldungen | `_herkunft.entfallen` | `_herkunft.entfallen_am` |
| rueckmeldungen | `_herkunft.hash` | `_herkunft.pruefsumme` |
| rueckmeldungen | `_herkunft.lauf` | `_herkunft.importlauf_nr` |
| rueckmeldungen | `_herkunft.lauf_entfallen` | `_herkunft.entfallen_importlauf_nr` |
| rueckmeldungen | `ag_fertig` | `ist_ag_fertig` |
| rueckmeldungen | `anf` | `beginn_am` |
| rueckmeldungen | `auss` | `ausschuss_stueck` |
| rueckmeldungen | `efftime_h` | `effektivzeit_h` |
| rueckmeldungen | `ende` | `ende_am` |
| rueckmeldungen | `ruest` | `ist_ruesten` |
| rueckmeldungen | `stk` | `stueck` |
| uebertragungen | `art` | `vorgang` |
| uebertragungen | `kw` | `kpw_nr` |
| uebertragungen | `m` | `maschine_nr` |
| uebertragungen | `ts` | `angelegt_am` |
| verbrauch | `art` | `artikel_nr` |
| verbrauch | `bez` | `bezeichnung` |
| verbrauch | `erkannt` | `erkannt_aus` |
| verbrauch | `nachschliff` | `ist_nachschliff` |
| verbrauch | `kurz` | `kurzname` |
| verbrauch | `komp` | `komponente_nr` |
| verbrauch | `dmc` | `durchmesser_mm` |
| verbrauch | `len` | `laenge_mm` |
| verbrauch | `kpw` | `kpw_nr_liste` |
| verbrauch | `prodat` | `prodat_artikel_nr` |
| verbrauch | `hl` | `haenel_nr` |
| vorrichtungen | `angelegt` | `angelegt_am` |
| vorrichtungen | `artnr` | `artikel_nr` |
| vorrichtungen | `bewegt` | `bewegt_am` |
| vorrichtungen | `bez` | `bezeichnung` |
| vorrichtungen | `verwendung[].artikel` | `verwendung[].artikel_nr` |
| werkzeuglisten | `_herkunft.am` | `_herkunft.abgeglichen_am` |
| werkzeuglisten | `_herkunft.entfallen` | `_herkunft.entfallen_am` |
| werkzeuglisten | `_herkunft.hash` | `_herkunft.pruefsumme` |
| werkzeuglisten | `_herkunft.lauf` | `_herkunft.importlauf_nr` |
| werkzeuglisten | `_herkunft.lauf_entfallen` | `_herkunft.entfallen_importlauf_nr` |
| werkzeuglisten | `ident` | `nc_nr` |
| werkzeuglisten | `nc_maschine` | `kinematik_gruppe` |
| werkzeuglisten | `bez` | `bezeichnung` |
| werkzeuglisten | `angelegt` | `angelegt_am` |
| werkzeuglisten | `geaendert` | `geaendert_am` |
| werkzeuglisten | `pos` | `positionen` |
| werkzeuglisten | `pos[].kw` | `positionen[].kpw_nr` |
| werkzeuglisten | `pos[].t` | `positionen[].platz` |
| werkzeuglisten | `pos[].d` | `positionen[].radiuskorrektur_nr` |
| werkzeuglisten | `pos[].h` | `positionen[].laengenkorrektur_nr` |

### Verbotene Namen

`m` → `maschine_nr`, `maschine` → `maschine_nr`, `mname` → `maschine_name`, `nc_maschine` → `kinematik_gruppe`, `kw` → `kpw_nr`, `kpw` → `kpw_nr`, `t` → `platz`, `mw` → `messwerte`, `st` → `reststandzeit_prozent`, `ts` → `erfasst_am`, `bez` → `bezeichnung`, `art` → `artikel_nr / vorgang / ortsart / aenderungsart`, `pw` → `passwort_hash`, `aktiv` → `ist_aktiv`, `mtime` → `geaendert_unix`, `start` → `beginn_am`, `von` → `beginn_am`, `bis` → `ende_am`, `anf` → `beginn_am`, `stk` → `stueck`, `auss` → `ausschuss_stueck`, `doc` → `id`, `avg` → `mittel_…`, `pct` → `…_prozent`, `zeit` → `…_am`, `datum` → `…_am`, `geloescht` → `ist_geloescht`, `lauf` → `importlauf_nr`, `inv` → `inventar_nr`, `efftime_h` → `effektivzeit_h`

### ER-Modell (logisch)

Übersicht; je Bereich mit Schlüsseln und Verweisfeldern in `ER-MODELL.md`.

```mermaid
erDiagram
    kpw
    komponenten
    verbrauch
    werkzeuglisten
    ncmaschinen
    ncprogramme
    auftraege
    aufnahmen
    exemplare
    montagen
    einsaetze
    uebertragungen
    anforderungen
    messauftraege
    orte
    kisten
    vorrichtungen
    fotos
    lagerbelege
    buchungen
    rueckmeldungen
    preise
    benutzer
    sitzung
    importlauf
    importaenderung
    befund
    ruestplaene
    taster_elemente
    taster_systeme
    taster_exemplare
    taster_bedarf
    dokument
    prodat_abk
    prodat_artikel
    prodat_kostenstelle
    prodat_maschine
    kpw ||--o{ exemplare : "kpw_nr"
    aufnahmen ||--o| exemplare : "uid"
    einsaetze |o--o| exemplare : "einsatz_id"
    anforderungen |o--o{ exemplare : "ziel.anforderung_nr"
    prodat_maschine |o--o{ exemplare : "ziel.maschine_nr"
    prodat_abk |o--o{ exemplare : "ziel.abk+ziel.ag"
    orte |o--o{ exemplare : "ort"
    messauftraege |o--o| exemplare : "messauftrag.messauftrag_nr"
    messauftraege |o--o{ exemplare : "messwerte[].messauftrag_nr"
    kpw ||--o{ montagen : "kpw_nr"
    aufnahmen ||--o{ montagen : "uid"
    exemplare ||--o{ einsaetze : "uid"
    kpw ||--o{ einsaetze : "kpw_nr"
    prodat_maschine ||--o{ einsaetze : "maschine_nr"
    prodat_abk |o--o{ einsaetze : "abk+ag"
    exemplare ||--o{ uebertragungen : "uid"
    kpw ||--o{ uebertragungen : "kpw_nr"
    prodat_maschine ||--o{ uebertragungen : "maschine_nr"
    kpw ||--o{ anforderungen : "kpw_nr"
    exemplare |o--o{ anforderungen : "uid_ersetzt"
    exemplare |o--o{ anforderungen : "loesung.uid"
    prodat_maschine ||--o{ anforderungen : "maschine_nr"
    prodat_abk |o--o{ anforderungen : "abk+ag"
    exemplare ||--o{ messauftraege : "positionen[].uid"
    kpw ||--o{ messauftraege : "positionen[].kpw_nr"
    prodat_maschine ||--o{ messauftraege : "geraet_nr"
    messauftraege |o--o| messauftraege : "ersetzt_durch_nr"
    komponenten ||--o{ kpw : "komponenten[].komponente_nr"
    komponenten |o--o| verbrauch : "komponente_nr"
    kpw |o--o{ verbrauch : "kpw_nr_liste[]"
    kpw ||--o{ werkzeuglisten : "positionen[].kpw_nr"
    ncprogramme ||--o{ werkzeuglisten : "nc_nr"
    ncmaschinen |o--o{ werkzeuglisten : "kinematik_gruppe"
    ncmaschinen |o--o{ ncprogramme : "kinematik_gruppe"
    prodat_abk ||--o| auftraege : "abk+ag"
    prodat_maschine ||--o{ auftraege : "maschine_nr"
    ncprogramme |o--o{ auftraege : "nc_nr"
    kpw ||--o{ auftraege : "werkzeuge[].kpw_nr"
    prodat_artikel |o--o{ auftraege : "artikel_nr"
    prodat_abk |o--o| kisten : "auftrag.abk+auftrag.ag"
    orte |o--o{ kisten : "ort"
    orte |o--o{ orte : "eltern_id"
    orte |o--o{ vorrichtungen : "ort"
    vorrichtungen |o--o{ fotos : "vorrichtung_nr"
    prodat_maschine |o--o{ fotos : "maschine_nr"
    prodat_artikel ||--o{ fotos : "artikel_nr"
    verbrauch ||--o{ lagerbelege : "positionen[].artikel_nr"
    prodat_kostenstelle |o--o{ lagerbelege : "kst"
    benutzer ||--o{ lagerbelege : "benutzer_kuerzel"
    benutzer |o--o{ buchungen : "benutzer_kuerzel"
    prodat_abk ||--o{ rueckmeldungen : "abk+ag"
    prodat_kostenstelle ||--o{ rueckmeldungen : "kst"
    verbrauch ||--o| preise : "artikel_nr"
    benutzer ||--o{ sitzung : "benutzer_kuerzel"
    importlauf ||--o{ importaenderung : "importlauf_nr"
    dokument ||--o{ importaenderung : "dokument_id"
    dokument ||--o{ befund : "dokument_id"
    ncprogramme |o--o{ ruestplaene : "nc_programm.nc_nr"
    ncprogramme |o--o{ ruestplaene : "staende[].fassung.nc_nr"
    prodat_maschine |o--o{ ruestplaene : "maschine_nr"
    prodat_artikel ||--o{ ruestplaene : "artikel_nr"
    taster_elemente ||--o{ taster_systeme : "stueckliste[].element_nr"
    taster_elemente ||--o{ taster_systeme : "antastelemente[].element_nr"
    taster_elemente ||--o{ taster_systeme : "konfiguration.wechselteller"
    taster_elemente |o--o{ taster_systeme : "konfiguration.wuerfel"
    taster_systeme ||--o{ taster_exemplare : "system_nr"
    taster_elemente ||--o{ taster_exemplare : "konfiguration.wechselteller"
    prodat_maschine |o--o{ taster_exemplare : "kalibrierungen[].messmaschine_nr"
    taster_systeme ||--o{ taster_bedarf : "systeme[].system_nr"
    prodat_maschine |o--o{ taster_bedarf : "maschine_nr"
```

## Offene Punkte (Ontologie-relevant)

- RG[30]–RG[35] an allen Portalmaschinen frei?
- _HSP/_GSP-Werte je Betriebsart bestätigen; sind sie aus dem NC beschreibbar (GUD)?
- Korrektur-Vorzeichen je Revolverseite; X-Verschleiß an 7193 als Durchmesser oder Radius?
- radial/axial bei angetriebenen Haltern an der HT65.
- ag_astat-Codes (E, I, R …), ak_bes = Bestellt?, TRecnoParam param9/10/11.
- Transportzeit intern: wann 15 min, wann 4 h?
- Bedeutung M89/M90; RG[2] +10 je Teil.
- Speist WinTool heute die Esprit-Werkzeugbibliothek? Wenn ja: Esprit oder FINDUS wird führend für Halterketten/Sollgeometrie.
- KPW als Prodat-Stückliste abbilden oder nur in FINDUS?
- Siemens 'CMI': Bedeutung und Umfang.
- OPC UA: Dateizugriff für NC-Programme je Steuerungsversion verfügbar?
- Kann FINDUS die Prodat-SOAP-Schnittstelle der VF-Synchronisation übernehmen (gleiche Nachrichten)?
- Echte Konturen für Skizzen: DXF-Ordner PG-Aufnahmen/PG-Zangen von \\fs1 bereitstellen; für übrige Komponenten Herstellermodelle (STEP/DXF) nötig.
- Wird ein Chip bei Verschleiß/Verlust der Aufnahme deaktiviert oder auf eine neue Aufnahme umgesetzt (dann neue Initialisierung)?
- KPW-Nummernkreis: WinTool nutzt 10000–14081 (5-stellig) – FINDUS setzt fort ab 14082? (6-stellig laut Prozessdoku nicht bestätigt).
- WinTool Locked=1 (3.620 von 4.037): Bedeutung 'freigegeben/schreibgeschützt' annehmen und bestätigen.
- WinTool Focus1-Codes (21/05/04) und AWV1: Bedeutung am Zoller bestätigen (Messfokus/Bildfenster?).
- OPC UA je DMG: Steuerungstyp, NC-Software (≥ 17 für Werkzeugdaten), freie Option neben VF, Weg den VF heute nutzt (OPC UA oder Heidenhain-DNC).
- Liste aller DMG mit Steuerungstyp und NC-Software; welche haben TNC 640/TNC7 (OPC UA möglich), welche iTNC 530 (LSV2/DNC)?
- Über welchen Weg spricht ValueFacturing heute mit den iTNC 530 (LSV2, DNC, Netzlaufwerk)?
- Prodat: In welcher Tabelle/View liegen die Kostenstellenparameter (Steuerung, Baujahr, Netzwerkeigenschaften)?
- Steuerung für 7087, 7093, 7173, 7207, 7223, 7158, 7159, 7221 in Prodat nachtragen; Baujahr 7173/7207/7223 prüfen.
- Welche Maschinen haben tatsächlich eine OPC-UA-Lizenz (Siemens Access MyMachine/OPC UA?)
- Auslöser der Datenübertragung an die Maschine festlegen (FINDUS-gesteuert oder Doppel-Scan an der Maschine).
- Prodat lagerlog/lag: welche Felder muss ein Buchungssatz füllen (Vorlage aus früheren direkten Schreibzugriffen)?
- Hänel: wie kommen Entnahmen heute nach Prodat, und bekommt Hänel den Bestand von Prodat?
- Zeiss: Software (Calypso?), Ablage der Messprogramme, Export der Kalibrierwerte; sind QT42xxx feste Stammnummern?
- Zoller-Pilot: öffnet ein neu eingetroffenes Einrichteblatt selbst, bzw. lässt es sich per Scanner-Eingabe suchen?
- Datenqualität: Bestand der Verbrauchswerkzeuge – führt ihn die Quelle (Neuimport setzt ihn zurück) oder FINDUS (Nachbuchen)?
- Datenqualität: Befunde in der App (Kachel je Rolle) und Grafana-Dashboard „Datenqualität“ auf den Sichten v_befund_offen / v_import_stand.
- Prodat-Aufträge direkt per SQL aus dem Server lesen (statt CSV), dann stündlich als Importlauf prodat_auftraege.
- Werkzeugraum: Reservierung, Arbeitsliste (T−1), Lagercheck (T−7), Beipack und Lagereinheit Schneide umsetzen (Konzept docs/WERKZEUGRAUM-BEREITSTELLUNG.md).
- Kollision: Messpflicht wie bei Bruch? (Anwender entscheidet später.)
- Offene Bestellungen für die Bestandsübersicht: aus welcher Prodat-Tabelle?
- Google-Entwicklerprüfung für die Android-App (weltweit ab Januar 2027, voll ab voraussichtlich 01.03.2027): zuerst Konto mit begrenzter Verteilung (bis 50 Geräte), langfristig Firmenkonto oder Verteilung über die Geräteverwaltung (MDM) der IT.
- Windows-Testserver: selbsttest.bat gegen PostgreSQL laufen lassen; Sicherungsziel (UNC) festlegen; IT richtet findus_lesen auf Prodat ein.
- Ist-Standzeit aus der Steuerung: echte Schnittminuten bzw. Reststandzeit aus der Werkzeugtabelle lesen (LSV2 iTNC 530, OPC UA TNC 640/TNC7, später Siemens) und in den Einsatz schreiben; bis dahin ist die Reststandzeit beim Ausbau eine Schätzung von Hand.
- Soll-Standzeit aus dem Rüstblatt lesen und zurückschreiben (Drehen: Rüstblatt-Pipeline; Fräsen: gleiches Vorgehen festlegen); Ansicht 'Standzeiten anpassen' darauf umstellen (bearbeitet heute nur den ersten Auftrag).
- NC-Programme: Wo landen sie heute nach dem Postprozessor (WinTool-NC-Mappe oder Netzordner)? Davon hängt ab, welchen Ordner FINDUS liest.
- hyperMILL-Postprozessor: Kann er eine Werkzeugtabelle (Schnittzeit, Mindest-Ausspannlänge) als Begleitdatei ausgeben?
- NC-Programme: Speichert FINDUS die Dateien selbst (Programmverwaltung/DNC) oder bleibt ein Netzordner der Speicherort? Bewusst offen (Anwender 14.12.2026).
- Oberfläche für die Rolle Programmierer: Programmliste, Programmansicht mit Index je Maschine, Werkzeugkatalog, Magazinbelegung (Vorschlag in docs/NC-PROGRAMM-ABLAGE.md).
- TEMPORÄR Testphase (14.12.2026): Windows-Test-PC aktualisiert und importiert jede Minute (--takt 1, FINDUS_IMPORT_TAKT=1, FINDUS_IMPORT_RUHE=20). Vor dem Pilot auf 15 min bzw. live täglich 03:00 zurückstellen.
- Rüstfotos: Tag-Liste nach den ersten Wochen prüfen (erster Entwurf 14.12.2026); Pflegerechte evtl. auf Meister/Programmierer einschränken.
- Vorrichtungen: Stammdaten (Artikelnummer, Bezeichnung) später aus Prodat importieren statt von Hand anlegen.
- Rüstfotos: Zeichnungsindex als Bezug ergänzen, sobald er im Prodat-Export der Aufträge steht.
- Befund VF Drop (docs/analysen/VF-DROP-BEFUND.md, 15.12.2026): Werkzeugname = KPW-ID (VF schreibt T = Platz, NAME = KPW); Werkzeugtabelle je Steuerung (TOOL.T 530, TOOL.CSV 640, WZ_Daten.MPF 840D) in FINDUS nachbauen; WinTool-Klassen und -Felder (FOCUS, ABSOLUTE, PROG) übernehmen; NC-Programme aus der WinTool-NC-Mappe (10 NC-Code / 11 Opt Code), Programmgruppe = Maschine.
- Maschinen-IPs per Skript (Anwender 15.12.2026): Der FINDUS-Server liest die IP-Adressen aller Maschinen selbst aus (Prodat-Kostenstellenparameter ohne Maske, ersatzweise VF-Konfiguration) und speichert sie nur in der FINDUS-DB bzw. lokal außerhalb des Repos; nie in Repo, Projektdateien oder Chat.
- Wartungsintervalle je Art der Aufnahme festlegen (z. B. Schrumpffutter) und ob 'Wartung fällig' das Zusammenbauen sperrt oder nur warnt; Rundlauf/Spannkraft als Messwerte der Wartung erfassen?
- Beispieldateien: je Format ein bis zwei anonymisierte echte Dateien nach tests/beispiele/ (Heidenhain .H, Siemens .MPF, Zoller Hyperion/Venturion, Werkzeugtabellen aus „VF Drop“).
- Nachtlauf: Sperrliste (Personen, Kunden, Artikelbezeichnungen) auf dem Test-PC anlegen und FINDUS_SPERRLISTE / FINDUS_NACHT_URL setzen.
- Controlling: Einsätze aus dem Import (altbestand) in v_einsatz herausfiltern?
- Zoller: Feldname und Wert des Adapters in der Soll-Datei an einer VF-Datei bestätigen (VF-Einrichteblatt mit KPW 10165 erzeugen lassen).
- Zoller-Adapter: Unterschied zwischen 1 und 10 (HSK63) bzw. 2 und 12 (BBT30); wann 11, 13 oder 14 (BMT55)?
- Zoller: Zielordner der Kommunikation 'Lokale Festplatte' finden; für den Pilot eine Pilot-Maschine 'FINDUS' mit Ausgabe in einen Freigabeordner anlegen.
- Dokumentfelder nach dem Pilot umbenennen (DOKUMENTFELDER): Umbau-Migration für die Daten, server.py, Oberfläche (index.html), App; API-Felder (/api/datenqualitaet: start/ende/neu …) dabei mit umstellen.
- Zeitpunkte in Tabellen sind ISO-Text; prüfen, ob sie nach dem Pilot als timestamptz gespeichert werden sollen.
- ER-Modell: Feld „ort“ ist mehrdeutig (Lagerort, Rüstkiste oder Maschinennummer) – beim Umbau der Dokumentfelder trennen (ort_id / kiste_nr / maschine_nr) oder als Typ + Kennung speichern.
- Rüstplan Stufe 2: Bearbeiten in FINDUS (Platz belegen, Spannung, Standzeit, Maschine als Pflichtfeld) und Druck als Tabelle wie das Excel.
- Rüstplan Stufe 3: Scan am Revolver (Chip → Platz) gegen den Rüstplan prüfen, Verbindung zum Einbau per Scan.
- Rüstplan: KPW-Vorschläge Drehen aus Halter + Schneide über das Inventar (komponenten.py).
- Esprit-Werkzeugnamen: Anwender möchte auch beim Drehen echte Werkzeug-IDs (wie KPW-Nummern beim Fräsen) statt Rollennamen wie HSP_W – klärt er mit der Programmierung (18.12.2026).
- Kinematische Gruppe (2 Buchstaben) für Duoturn 7158/7159 und Twin 7072 festlegen (Hyperturn = AU).
- Messtaster: Katalog der Tasterelemente aus dem Zeiss-Konfigurator-Export (Tasterelemente.xlsx) einlesen – bisher legt der Messraum Elemente von Hand an; Gewinde je Element und Höchstgewicht je Wechselteller aus dem Zeiss-Katalog bestätigen.
- Messtaster: Zuordnung der alten Tasternamen (probe_mapping.csv, 43 Systeme) zu neuen Systemnummern QT42xxx einlesen; sind die QT42xxx feste Stammnummern?
- Messtaster: Kalibrierintervall je Taster (heute leer = nie fällig) und Plausibilitätsgrenze für Ø effektiv mit dem Messraum festlegen; Rechte (heute nur QS und Admin) → Bereich 16.
- Messtaster: Kalibrierergebnisse aus der Zeiss-Software (Calypso?) automatisch übernehmen statt von Hand eintragen; Liste der Messmaschinen (KST).

## Pflege

1. Neuen Begriff/Eintrag in `quelle.py` ergänzen (C, P oder I), Status setzen.
2. `python3 build.py` – prüft, dass alle Verweise existieren, und schreibt alle vier Ausgaben neu.
3. Geänderte Dateien wieder unter `claude/ontologie/` im Projekt speichern.
4. Versionsnummer in `quelle.py` erhöhen, wenn sich Bedeutungen ändern (nicht nur Ergänzungen).

Quellen: claude/ruestblatt-anleitung.md, claude/esprit-dateiformat-notizen.md, claude/portal-konzept.md, claude/plantafel/plantafel-konzept.md, claude/plantafel/alarmierung-und-material.md, Handout_Prodat_Grafana.md, FINDUS-Gespräch und -Prototyp (23.–27.11.2026).
