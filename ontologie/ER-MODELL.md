# FINDUS – ER-Modell (logisch)

Erzeugt aus `ontologie/quelle.py` (ENTITAETEN, BEZIEHUNGEN, ER_BEREICHE) – nicht von Hand ändern.

FINDUS speichert fast alles als JSON in der Tabelle `dokument`; die Struktur steckt in den Verweisen zwischen den Sammlungen. Feldnamen in der Zielform nach der Konvention (Regel_Feldbenennung); die heutigen Namen stehen in `DOKUMENTFELDER`. Kästen `prodat_…` sind Dinge in Prodat, `dokument` ist ein beliebiger Datensatz. `||` = Verweis muss gesetzt sein, `|o` = darf fehlen; `o{` = viele, `o|` = höchstens einer. Leere Kästen gehören zu einem anderen Bereich.

## Übersicht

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

## Werkzeuge und Stammdaten

```mermaid
erDiagram
    kpw {
        text kpw_nr PK
        text komponenten_komponente_nr FK
    }
    komponenten {
        text komponente_nr PK
    }
    verbrauch {
        text artikel_nr PK
        text komponente_nr FK
        liste kpw_nr_liste FK
    }
    werkzeuglisten {
        text id PK
        text positionen_kpw_nr FK
        text nc_nr FK
        text kinematik_gruppe FK
    }
    ncmaschinen {
        text kinematik_gruppe PK
    }
    ncprogramme {
        text nc_nr PK
        text kinematik_gruppe FK
    }
    komponenten ||--o{ kpw : "komponenten[].komponente_nr"
    komponenten |o--o| verbrauch : "komponente_nr"
    kpw |o--o{ verbrauch : "kpw_nr_liste[]"
    kpw ||--o{ werkzeuglisten : "positionen[].kpw_nr"
    ncprogramme ||--o{ werkzeuglisten : "nc_nr"
    ncmaschinen |o--o{ werkzeuglisten : "kinematik_gruppe"
    ncmaschinen |o--o{ ncprogramme : "kinematik_gruppe"
```

## Exemplar, Ersatz und Messen

```mermaid
erDiagram
    aufnahmen {
        text uid PK
    }
    exemplare {
        text uid PK, FK
        text kpw_nr FK
        text einsatz_id FK
        text ziel_anforderung_nr FK
        text ziel_maschine_nr FK
        text ziel_abk FK
        text ziel_ag FK
        text ort FK
        text messauftrag_messauftrag_nr FK
        text messwerte_messauftrag_nr FK
    }
    anforderungen {
        text id PK
        text kpw_nr FK
        text uid_ersetzt FK
        text loesung_uid FK
        text maschine_nr FK
        text abk FK
        text ag FK
    }
    messauftraege {
        text messauftrag_nr PK
        text positionen_uid FK
        text positionen_kpw_nr FK
        text geraet_nr FK
        text ersetzt_durch_nr FK
    }
    einsaetze
    kpw
    orte
    prodat_abk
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
    kpw ||--o{ anforderungen : "kpw_nr"
    exemplare |o--o{ anforderungen : "uid_ersetzt"
    exemplare |o--o{ anforderungen : "loesung.uid"
    prodat_maschine ||--o{ anforderungen : "maschine_nr"
    prodat_abk |o--o{ anforderungen : "abk+ag"
    exemplare ||--o{ messauftraege : "positionen[].uid"
    kpw ||--o{ messauftraege : "positionen[].kpw_nr"
    prodat_maschine ||--o{ messauftraege : "geraet_nr"
    messauftraege |o--o| messauftraege : "ersetzt_durch_nr"
```

## Auftrag und Maschine

```mermaid
erDiagram
    auftraege {
        text id PK
        text abk FK
        text ag FK
        text maschine_nr FK
        text nc_nr FK
        text werkzeuge_kpw_nr FK
        text artikel_nr FK
    }
    montagen {
        text id PK
        text kpw_nr FK
        text uid FK
    }
    einsaetze {
        text id PK
        text uid FK
        text kpw_nr FK
        text maschine_nr FK
        text abk FK
        text ag FK
    }
    uebertragungen {
        text id PK
        text uid FK
        text kpw_nr FK
        text maschine_nr FK
    }
    aufnahmen
    exemplare
    kpw
    ncprogramme
    prodat_abk
    prodat_artikel
    prodat_maschine
    kpw ||--o{ montagen : "kpw_nr"
    aufnahmen ||--o{ montagen : "uid"
    exemplare ||--o{ einsaetze : "uid"
    kpw ||--o{ einsaetze : "kpw_nr"
    prodat_maschine ||--o{ einsaetze : "maschine_nr"
    prodat_abk |o--o{ einsaetze : "abk+ag"
    exemplare ||--o{ uebertragungen : "uid"
    kpw ||--o{ uebertragungen : "kpw_nr"
    prodat_maschine ||--o{ uebertragungen : "maschine_nr"
    prodat_abk ||--o| auftraege : "abk+ag"
    prodat_maschine ||--o{ auftraege : "maschine_nr"
    ncprogramme |o--o{ auftraege : "nc_nr"
    kpw ||--o{ auftraege : "werkzeuge[].kpw_nr"
    prodat_artikel |o--o{ auftraege : "artikel_nr"
```

## Lager, Rüsten, Controlling

```mermaid
erDiagram
    orte {
        text id PK
        text eltern_id FK
    }
    kisten {
        ganzzahl nr PK
        text auftrag_abk FK
        text auftrag_ag FK
        text ort FK
    }
    vorrichtungen {
        text artikel_nr PK
        text ort FK
    }
    fotos {
        text id PK
        text vorrichtung_nr FK
        text maschine_nr FK
        text artikel_nr FK
    }
    lagerbelege {
        text beleg_nr PK
        text positionen_artikel_nr FK
        text kst FK
        text benutzer_kuerzel FK
    }
    rueckmeldungen {
        text id PK
        text abk FK
        text ag FK
        text kst FK
    }
    preise {
        text artikel_nr PK, FK
    }
    ruestplaene {
        text id PK
        text nc_programm_nc_nr FK
        text staende_fassung_nc_nr FK
        text maschine_nr FK
        text artikel_nr FK
    }
    benutzer
    ncprogramme
    prodat_abk
    prodat_artikel
    prodat_kostenstelle
    prodat_maschine
    verbrauch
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
    prodat_abk ||--o{ rueckmeldungen : "abk+ag"
    prodat_kostenstelle ||--o{ rueckmeldungen : "kst"
    verbrauch ||--o| preise : "artikel_nr"
    ncprogramme |o--o{ ruestplaene : "nc_programm.nc_nr"
    ncprogramme |o--o{ ruestplaene : "staende[].fassung.nc_nr"
    prodat_maschine |o--o{ ruestplaene : "maschine_nr"
    prodat_artikel ||--o{ ruestplaene : "artikel_nr"
```

## Verwaltung (Tabellen)

```mermaid
erDiagram
    buchungen {
        text id PK
        text benutzer_kuerzel FK
    }
    benutzer {
        text kuerzel PK
    }
    sitzung {
        text token PK
        text benutzer_kuerzel FK
    }
    importlauf {
        ganzzahl nr PK
    }
    importaenderung {
        ganzzahl importlauf_nr PK, FK
        text dokument_id FK
    }
    befund {
        text regel PK
        text dokument_id FK
    }
    dokument
    benutzer |o--o{ buchungen : "benutzer_kuerzel"
    benutzer ||--o{ sitzung : "benutzer_kuerzel"
    importlauf ||--o{ importaenderung : "importlauf_nr"
    dokument ||--o{ importaenderung : "dokument_id"
    dokument ||--o{ befund : "dokument_id"
```

## Messtaster

```mermaid
erDiagram
    taster_elemente {
        text element_nr PK
    }
    taster_systeme {
        text system_nr PK
        text stueckliste_element_nr FK
        text antastelemente_element_nr FK
        text konfiguration_wechselteller FK
        text konfiguration_wuerfel FK
    }
    taster_exemplare {
        text exemplar_nr PK
        text system_nr FK
        text konfiguration_wechselteller FK
        text kalibrierungen_messmaschine_nr FK
    }
    taster_bedarf {
        text messprogramm_nr PK
        text systeme_system_nr FK
        text maschine_nr FK
    }
    prodat_maschine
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

## Verweise

| von | Feld | nach | Art | Pflicht | Geprüft | Bedeutung |
|---|---|---|---|---|---|---|
| exemplare | `kpw_nr` | kpw | n:1 | ja | DQ04 | Exemplar ist ein Stück dieses KPW |
| exemplare | `uid` | aufnahmen | 1:1 | ja | – | Exemplar sitzt auf der Aufnahme mit diesem Chip (Aufnahme-Dokument nicht für alle Chips) |
| exemplare | `einsatz_id` | einsaetze | 1:1 | nein | DQ27 | Offener Einsatz an einer Maschine |
| exemplare | `ziel.anforderung_nr` | anforderungen | n:1 | nein | DQ27 | Bereitgestellt für eine Ersatzanforderung |
| exemplare | `ziel.maschine_nr` | prodat_maschine | n:1 | nein | – | Bereitgestellt für diese Maschine |
| exemplare | `ziel.abk+ziel.ag` | prodat_abk | n:1 | nein | – | Bereitgestellt für diesen Auftrag |
| exemplare | `ort` | orte | n:1 | nein | – | Ort: Lagerort, Rüstkiste oder Maschinennummer (mehrdeutig, nicht geprüft) |
| exemplare | `messauftrag.messauftrag_nr` | messauftraege | 1:1 | nein | DQ27 | Offener Messauftrag am Zoller |
| exemplare | `messwerte[].messauftrag_nr` | messauftraege | n:1 | nein | – | Messung stammt aus diesem Messauftrag |
| montagen | `kpw_nr` | kpw | n:1 | ja | – | Archiviertes Exemplar dieses KPW (KPW kann inzwischen entfallen sein) |
| montagen | `uid` | aufnahmen | n:1 | ja | – | Auf dieser Aufnahme montiert gewesen |
| einsaetze | `uid` | exemplare | n:1 | ja | DQ27 | Einsatz dieses Exemplars |
| einsaetze | `kpw_nr` | kpw | n:1 | ja | – | KPW zum Zeitpunkt des Einsatzes |
| einsaetze | `maschine_nr` | prodat_maschine | n:1 | ja | – | An dieser Maschine |
| einsaetze | `abk+ag` | prodat_abk | n:1 | nein | – | Für diesen Auftrag |
| uebertragungen | `uid` | exemplare | n:1 | ja | DQ27 | Zeile für dieses Exemplar |
| uebertragungen | `kpw_nr` | kpw | n:1 | ja | – | Name in der Werkzeugtabelle |
| uebertragungen | `maschine_nr` | prodat_maschine | n:1 | ja | – | Für die Steuerung dieser Maschine |
| anforderungen | `kpw_nr` | kpw | n:1 | ja | DQ27 | Ersatz für dieses KPW |
| anforderungen | `uid_ersetzt` | exemplare | n:1 | nein | DQ27 | Das defekte Exemplar |
| anforderungen | `loesung.uid` | exemplare | n:1 | nein | DQ27 | Das Ersatz-Exemplar |
| anforderungen | `maschine_nr` | prodat_maschine | n:1 | ja | – | An dieser Maschine |
| anforderungen | `abk+ag` | prodat_abk | n:1 | nein | – | Für diesen Auftrag |
| messauftraege | `positionen[].uid` | exemplare | n:1 | ja | DQ27 | Zu messendes Exemplar |
| messauftraege | `positionen[].kpw_nr` | kpw | n:1 | ja | – | KPW des zu messenden Exemplars |
| messauftraege | `geraet_nr` | prodat_maschine | n:1 | ja | – | Am Einstellgerät (Kostenstelle) |
| messauftraege | `ersetzt_durch_nr` | messauftraege | 1:1 | nein | DQ27 | Neuer Messauftrag, der diesen ersetzt |
| kpw | `komponenten[].komponente_nr` | komponenten | n:1 | ja | DQ14 | Stücklistenposition |
| verbrauch | `komponente_nr` | komponenten | 1:1 | nein | DQ27 | WinTool-Komponente des Verbrauchswerkzeugs |
| verbrauch | `kpw_nr_liste[]` | kpw | n:1 | nein | – | In diesen KPW verbaut |
| werkzeuglisten | `positionen[].kpw_nr` | kpw | n:1 | ja | DQ01 | Werkzeug in der Liste |
| werkzeuglisten | `nc_nr` | ncprogramme | n:1 | ja | – | Liste zu diesem NC-Programm (WinTool, Übergang) |
| werkzeuglisten | `kinematik_gruppe` | ncmaschinen | n:1 | nein | DQ27 | Kinematische Gruppe |
| ncprogramme | `kinematik_gruppe` | ncmaschinen | n:1 | nein | – | Kinematische Gruppe (aus der NC-Nummer) |
| auftraege | `abk+ag` | prodat_abk | 1:1 | ja | – | Arbeitsgang in Prodat |
| auftraege | `maschine_nr` | prodat_maschine | n:1 | ja | – | Geplante Maschine |
| auftraege | `nc_nr` | ncprogramme | n:1 | nein | – | NC-Programm (Ablage in FINDUS oder nur in Prodat) |
| auftraege | `werkzeuge[].kpw_nr` | kpw | n:1 | ja | – | Benötigtes Werkzeug (meist aus der Werkzeugliste, DQ01) |
| auftraege | `artikel_nr` | prodat_artikel | n:1 | nein | – | Gefertigter Artikel |
| kisten | `auftrag.abk+auftrag.ag` | prodat_abk | 1:1 | nein | – | Gebunden an diesen Auftrag |
| kisten | `ort` | orte | n:1 | nein | – | Steht an diesem Ort (oder an einer Maschine) |
| orte | `eltern_id` | orte | n:1 | nein | DQ27 | Übergeordneter Ort |
| vorrichtungen | `ort` | orte | n:1 | nein | – | Steht an diesem Ort (oder an einer Maschine) |
| fotos | `vorrichtung_nr` | vorrichtungen | n:1 | nein | DQ27 | Foto zeigt diese Vorrichtung |
| fotos | `maschine_nr` | prodat_maschine | n:1 | nein | – | Aufgenommen an dieser Maschine |
| fotos | `artikel_nr` | prodat_artikel | n:1 | ja | – | Foto zu diesem Artikel (mit AG) |
| lagerbelege | `positionen[].artikel_nr` | verbrauch | n:1 | ja | DQ27 | Entnommenes Verbrauchswerkzeug |
| lagerbelege | `kst` | prodat_kostenstelle | n:1 | nein | – | Gebucht auf diese Kostenstelle |
| lagerbelege | `benutzer_kuerzel` | benutzer | n:1 | ja | – | Gebucht von (Kürzel) |
| buchungen | `benutzer_kuerzel` | benutzer | n:1 | nein | – | Gebucht von (Kürzel, auch zoller/import) |
| rueckmeldungen | `abk+ag` | prodat_abk | n:1 | ja | – | Rückmeldung zu diesem Arbeitsgang |
| rueckmeldungen | `kst` | prodat_kostenstelle | n:1 | ja | – | Gebucht auf diese Kostenstelle |
| preise | `artikel_nr` | verbrauch | 1:1 | ja | – | Preis eines Verbrauchswerkzeugs (auch andere Artikel) |
| sitzung | `benutzer_kuerzel` | benutzer | n:1 | ja | – | Sitzung dieses Benutzers |
| importaenderung | `importlauf_nr` | importlauf | n:1 | ja | – | Änderung in diesem Lauf |
| importaenderung | `dokument_id` | Dokument (Sammlung im Datensatz) | n:1 | ja | – | Geändertes Dokument der Sammlung in importaenderung.sammlung |
| befund | `dokument_id` | Dokument (Sammlung im Datensatz) | n:1 | ja | – | Befund zu einem Dokument der Sammlung in befund.sammlung |
| ruestplaene | `nc_programm.nc_nr` | ncprogramme | n:1 | nein | – | Rüstplan gehört zu diesem NC-Programm (falls abgelegt) |
| ruestplaene | `staende[].fassung.nc_nr` | ncprogramme | n:1 | nein | – | Programmnummer, wie im Rüstblatt eingetragen |
| ruestplaene | `maschine_nr` | prodat_maschine | n:1 | nein | – | Rüstplan gilt für diese Maschine („?“ = unbekannt) |
| ruestplaene | `artikel_nr` | prodat_artikel | n:1 | ja | – | Rüstplan für diesen Artikel |
| taster_systeme | `stueckliste[].element_nr` | taster_elemente | n:1 | ja | DQ27 | Dieses Element steckt im Tastersystem |
| taster_systeme | `antastelemente[].element_nr` | taster_elemente | n:1 | ja | DQ27 | Taststift des Antastelements |
| taster_systeme | `konfiguration.wechselteller` | taster_elemente | n:1 | ja | DQ27 | Wechselteller des Systems |
| taster_systeme | `konfiguration.wuerfel` | taster_elemente | n:1 | nein | DQ27 | Würfel des Systems (leer bei Einzeltaster) |
| taster_exemplare | `system_nr` | taster_systeme | n:1 | ja | DQ27 | Exemplar dieses Tastersystems |
| taster_exemplare | `konfiguration.wechselteller` | taster_elemente | n:1 | ja | DQ27 | Aktueller Wechselteller (nach Wechseln) |
| taster_exemplare | `kalibrierungen[].messmaschine_nr` | prodat_maschine | n:1 | nein | – | Kalibriert an dieser Messmaschine |
| taster_bedarf | `systeme[].system_nr` | taster_systeme | n:1 | ja | DQ27 | Das Messprogramm braucht dieses Tastersystem |
| taster_bedarf | `maschine_nr` | prodat_maschine | n:1 | nein | – | Messmaschine des Messprogramms |

## Entitäten

| Sammlung/Tabelle | Schlüssel | Bedeutung |
|---|---|---|
| kpw | `kpw_nr` | Komplettwerkzeug (Typ): Stückliste, Sollmaße, Messvorgabe; aus WinTool, später FINDUS führend |
| komponenten | `komponente_nr` | Werkzeugkomponente (Halter, Futter, Schneide) aus WinTool |
| verbrauch | `artikel_nr` | Verbrauchswerkzeug (schneidend) mit Lagerbestand |
| werkzeuglisten | `id` | Werkzeugliste eines NC-Programms aus WinTool (Übergang) |
| ncmaschinen | `kinematik_gruppe` | Kinematische Gruppe (WinTool-NC-Maschine, z. B. AJ) |
| ncprogramme | `nc_nr` | NC-Programm mit Fassungen und internem Index je Maschine |
| auftraege | `id` | Arbeitsgang eines Fertigungsauftrags (id = ABK-AG) aus Prodat, Rüststand in FINDUS |
| aufnahmen | `uid` | Aufnahme mit fest verbundenem NFC-Chip (Inventar, Spannzyklen) |
| exemplare | `uid` | Aufgebautes Werkzeug auf einer Aufnahme (Chip-UID), mit Messwerten und Ort |
| montagen | `id` | Archiv zerlegter Exemplare |
| einsaetze | `id` | Einsatz eines Exemplars an einer Maschine (vom Einbau bis zum Ausbau) |
| uebertragungen | `id` | Zeile für die Werkzeugtabelle der Steuerung (Einbau/Ausbau) |
| anforderungen | `id` | Ersatzanforderung (EA-00001) bei Bruch oder Verschleiß |
| messauftraege | `messauftrag_nr` | Messauftrag an das Einstellgerät (Zoller) |
| orte | `id` | Lagerort als Baum: Bereich → Regal → Fach |
| kisten | `nr` | Rüstkiste (RK-00001) |
| vorrichtungen | `artikel_nr` | Vorrichtung mit eigener Artikelnummer |
| fotos | `id` | Rüstfoto oder Hinweis zu Artikel + AG |
| lagerbelege | `beleg_nr` | Lagerbeleg (FINDUS-00001): Entnahme für Hänel und Prodat |
| buchungen | `id` | Buchungsjournal |
| rueckmeldungen | `id` | Rückmeldung aus Prodat (Stück, Zeiten) |
| preise | `artikel_nr` | Letzter Einkaufspreis eines Artikels aus Prodat |
| benutzer | `kuerzel` | Benutzer mit Rollen (Tabelle) |
| sitzung | `token` | Angemeldete Sitzung (Tabelle) |
| importlauf | `nr` | Importlauf (Tabelle) |
| importaenderung | `importlauf_nr` | Änderung eines Datensatzes in einem Importlauf (Tabelle) |
| befund | `regel` | Befund der Datenqualität (Tabelle) |
| ruestplaene | `id` | Rüstplan je Artikel + Zeichnungsindex + Maschine mit Fassungen (interner Index); Stufe 1 aus Excel |
| taster_elemente | `element_nr` | Tasterelement (Wechselteller, Verlängerung, Würfel, Taststift, Schraube) mit Hersteller-Bestellnummer und Gewinde-Anschlüssen |
| taster_systeme | `system_nr` | Tastersystem (Rezept wie ein KPW): Stückliste der Elemente und Antastelemente (1_-Z …) |
| taster_exemplare | `exemplar_nr` | Vorhandener Messtaster mit Ort, Status, Kalibrierhistorie je Antastelement und Wechselhistorie (ohne RFID) |
| taster_bedarf | `messprogramm_nr` | Welche Tastersysteme ein Zeiss-Messprogramm braucht |
| prodat_maschine | – | Maschine = Prodat-Kostenstelle (Nummer wie 7044) |
| prodat_abk | – | Fertigungsauftrag (ABK) mit Arbeitsgang in Prodat |
| prodat_artikel | – | Artikel in Prodat |
| prodat_kostenstelle | – | Kostenstelle in Prodat (Maschine oder Bereich) |
