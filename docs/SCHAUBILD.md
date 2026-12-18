# FINDUS – Schaubild: Funktionen und Ablauf

Stand: 19.12.2026

**Pflege:** Diese Datei ist die einzige Quelle des Schaubilds. Ändert ein Thread eine Funktion der App oder einen Ablauf, passt er sie hier an. Danach `python3 docs/schaubild/build.py` ausführen und das Artifact „FINDUS Schaubild“ neu veröffentlichen. Die Prüfung auf GitHub meldet, wenn die HTML-Seite nicht neu gebaut wurde.

**Status der Kästen:**
- Grün: fertig im Prototyp
- Blau: Prototyp, noch nicht im Werk erprobt
- Orange: wartet auf etwas Äußeres (IT, Test am Gerät)
- Grau gestrichelt: geplant oder Idee

## 1. Lebenslauf eines Werkzeugs

```mermaid
flowchart TD
    A["Chip an Aufnahme initialisieren<br/>(Chip-UID fest an der Aufnahme)"]:::fertig
    B["Komplettwerkzeug (KPW) aufbauen<br/>nur passende Aufnahme, Aufnahme frei"]:::fertig
    C["Chip am Zoller scannen → „Am Zoller einmessen“<br/>Messauftrag an diesen Zoller (Station je Gerät)<br/>SettingSheet 9xxxxxxx, UID in TFK1, Adapter und Schneidenform"]:::prototyp
    D["Zoller misst<br/>Rundweg ohne VF am Hyperion getestet (17.12.)<br/>Pilot-Maschine „FINDUS“ für den Rückweg fehlt noch"]:::prototyp
    E["Ist-Daten einlesen (alle 5 s)<br/>Messwert anhängen, messen = ok"]:::prototyp
    F["Für Maschine bereitstellen<br/>Aufträge aus Prodat, Filter Bereich/KST<br/>noch kein Einbau, nur Ziel vermerkt"]:::fertig
    F2["In Rüstkiste legen<br/>Chip + Kisten-QR, Kiste an Auftrag/AG gebunden"]:::prototyp
    F3["Reservierung, Arbeitsliste T−1, Lagercheck T−7, Beipack"]:::geplant
    G["Einbau an der Maschine<br/>Chip + QR-Code der Maschine scannen, Prüfung<br/>Server öffnet Einsatz, Zeile für die Steuerung vorbereitet"]:::prototyp
    H["FINDUS schreibt Werkzeugtabelle<br/>LSV2 (iTNC 530) / OPC UA"]:::wartet
    I["Ausbau: nur Chip scannen<br/>Verschleiß, Reststandzeit, Zustand<br/>Einsatz wird geschlossen"]:::prototyp
    J{"Wohin?"}
    K["Andere Maschine<br/>Messwerte gehen mit, Einbau-Prüfung<br/>(Platz, Auftrag, Revolver)"]:::prototyp
    L["Komplett einlagern<br/>(Vorschlag ohne Folgebedarf)"]:::fertig
    M["Zerlegen<br/>Montage archiviert, Aufnahme frei"]:::fertig
    N["Schneide: Lager / Nachschleifen / Verschrotten"]:::fertig

    A --> B --> C --> D --> E --> F --> F2 --> G --> H
    F3 -.-> F
    G --> I --> J
    J --> K --> G
    J --> L --> F
    J --> M --> N
    M --> B
    B -. "Messwerte von Hand (aufklappen)" .-> F

    classDef fertig fill:#d3f0dc,stroke:#2f8a4c,color:#10331c
    classDef prototyp fill:#dbe8fb,stroke:#3567b5,color:#0f2747
    classDef wartet fill:#fde5cc,stroke:#c56a12,color:#4a2600
    classDef geplant fill:#f1f2f4,stroke:#8a9099,color:#3a3f45,stroke-dasharray:5 4
```

## 2. Funktionen der App

```mermaid
flowchart LR
    APP(["FINDUS-App<br/>Android mit NFC, Kamera (Fotos, QR), Browser, USB-Leser"])

    subgraph Werkzeug["Werkzeuge"]
        W1["Zusammenbauen"]:::fertig
        W2["Werkzeugpass<br/>Messwerte, Ort, Historie, Soll/Ist, Einsätze"]:::fertig
        W3["Zoller – einmessen<br/>offene Messungen mit Auftrag, letzte Messungen"]:::prototyp
        W4["KPW-Ansicht<br/>Stückliste, Messvorgabe, Standardwerkzeug"]:::fertig
        W5["Ausbauen"]:::prototyp
        W6["Werkzeug finden / erkennen<br/>Typ, Ø, Länge, Aufnahme, Schneiden-Nr., Tippfehler"]:::prototyp
        W7["Bestand aufnehmen<br/>Ersterfassung Scan → erkennen → aufbauen"]:::prototyp
    end

    subgraph Fertigung["Fertigung"]
        F1["Für Maschine bereitstellen<br/>offene AG Werk 2, 6 Wochen"]:::fertig
        F7["Einbau an der Maschine<br/>Maschinen-QR + Chip, Ausnahmen mit Bestätigung"]:::prototyp
        F2["Engpass"]:::prototyp
        F3["Werkzeugbau<br/>was ist zu bauen"]:::prototyp
        F4["Maschinenansicht<br/>was steckt wo"]:::prototyp
        F5["Rüstkisten<br/>Nummerngenerator RK-00001, binden, freigeben"]:::prototyp
        F6["Ersatz anfordern (Bruch, Verschleiß)<br/>Grund, Maschine steht, Standmenge<br/>Liste Werkzeugraum nach Priorität, Banner, Webhook"]:::prototyp
        F10["Ersatz als Push aufs Handy<br/>(Hintergrund-Abfrage der App, am Gerät zu prüfen)"]:::prototyp
        F7["Rüsten: Fotos und Hinweise<br/>je Artikel + AG, Tags, Hauptfoto, veraltet<br/>gleiche Maschine zuerst"]:::prototyp
        F10["Rüstplan: Revolver im Maßstab<br/>Station von der Seite, Spannung, Standzeit<br/>Zeichnungsindex + interner Index"]:::prototyp
        F11["Rüstplan in FINDUS pflegen, Druck,<br/>Scan am Revolver (Stufe 2/3)"]:::geplant
        F8["Vorrichtungen<br/>Artikelnummer, QR FINDUS:VR:…, Platz, Verwendung"]:::prototyp
        F9["QR-Scan mit der Kamera der App<br/>Kiste, Fach, Maschine, Vorrichtung"]:::prototyp
    end

    subgraph Programmierung["Programmierung"]
        P1["NC-Programm ablegen<br/>Werkzeugliste aus TOOL CALL / T=, Prüfbericht<br/>(Server-API, Kommandozeile, Ordner lesen)"]:::prototyp
        P5["Programmkopf lesen<br/>Artikel, Zeichnungsindex, Spannung, Programmierer<br/>Abgleich mit dem Auftrag (DQ24), kinematische Gruppe (DQ25), Anzeige für den Einrichter"]:::prototyp
        P2["Interner Index je Maschine<br/>optimiert an X → Index steigt nur für X"]:::prototyp
        P3["Ansicht NC-Programme<br/>ablegen, Prüfbericht, Index je Maschine"]:::prototyp
        P4["Magazinbelegung je Maschine"]:::geplant
        P4["Werkzeugdaten an hyperMILL / Esprit<br/>statt WinTool"]:::geplant
    end

    subgraph Lager["Lager"]
        L1["Werkzeuge nachbuchen<br/>1.201 Verbrauchswerkzeuge, Suche, Filter"]:::fertig
        L2["Lagerbelege FINDUS-00001<br/>Hänel-Auftrag + Prodat-Abgang, vorbereitet"]:::prototyp
        L3["Inventar für Aufnahmen"]:::geplant
        L7["Aufnahme: Auf- und Abbauten zählen<br/>Wartungsintervall, Wartung erfassen"]:::prototyp
        L4["Lagerorte Bereich → Regal → Fach<br/>Umlagern per Scan, Kiste nimmt Inhalt mit"]:::prototyp
        L5["Etiketten-PDF (QR)<br/>Avery L4776 Kisten und Maschinen, L4773 Fächer"]:::prototyp
        L6["Bestandsübersicht in Stück und Schneiden"]:::geplant
    end

    subgraph Verwaltung["Verwaltung"]
        V1["Anmeldung, Mein Konto<br/>eigenes Passwort ändern"]:::fertig
        V8["Benutzer und Rollen (Admin)<br/>anlegen, 11 Rollen verteilen, sperren"]:::fertig
        V2["Reporting<br/>Daten kopieren"]:::fertig
        V3["Einstellungen ⚙<br/>Serveradresse"]:::fertig
        V4["Anmeldung über AD"]:::wartet
        V5["Hilfe ? in jeder Ansicht<br/>Texte: docs/hilfe/texte.json"]:::fertig
        V6["App-Update vom Server<br/>fester Schlüssel, Nachfrage beim Start"]:::prototyp
        V6["Datenqualität<br/>Importabgleich, Regelkatalog DQ01–DQ26, Befunde"]:::prototyp
        V11["Nachtlauf im Haus<br/>Probe-Import, Datenqualität, Selbsttest, Datenschutz"]:::prototyp
        V7["Befunde in der App je Rolle"]:::geplant
        V9["Controlling (Grafana)<br/>Einsätze, Stück je Einsatz, Werkzeugkosten je ABK/Teil"]:::prototyp
        V10["Soll-Standzeit aus dem Rüstblatt<br/>iterativ anpassen und zurückschreiben"]:::geplant
    end

    APP --> Werkzeug
    APP --> Fertigung
    APP --> Programmierung
    APP --> Lager
    APP --> Verwaltung

    classDef fertig fill:#d3f0dc,stroke:#2f8a4c,color:#10331c
    classDef prototyp fill:#dbe8fb,stroke:#3567b5,color:#0f2747
    classDef wartet fill:#fde5cc,stroke:#c56a12,color:#4a2600
    classDef geplant fill:#f1f2f4,stroke:#8a9099,color:#3a3f45,stroke-dasharray:5 4
```

## 3. Datenflüsse zu anderen Systemen

```mermaid
flowchart LR
    PR[("Prodat<br/>PostgreSQL")]
    WT[("WinTool<br/>wird abgelöst")]
    Z["Zoller<br/>Hyperion 500 (7229)<br/>Venturion 450 (7202)"]
    HA["Hänel<br/>Ausgabesystem HU"]
    MA["Maschinen<br/>DMG iTNC 530: 7035, 7044, 7137"]
    FI[["FINDUS-Server<br/>Python + SQLite / PostgreSQL"]]
    GR["Grafana"]
    GH[("GitHub<br/>main, geprüft")]
    NC["NC-Programme<br/>hyperMILL / Esprit, Ablage offen"]

    PR -- "Aufträge (CSV, lesend)" --> FI
    XL["Excel-Rüstblätter EMCO<br/>(Stufe 1, parallel)"] -- "ruestblaetter.json<br/>(ruestblatt_excel_lesen.py)" --> FI
    PR -- "Bestand, Hänel-Nr. ak_nrhl (lesend)" --> FI
    PR -- "Rückmeldungen (Stück), Preise (CSV, lesend)" --> FI
    WT -- "Export: KPW, Werkzeuglisten, Messvorgabe" --> FI
    NC -- "Programm ablegen / zurück von Maschine X<br/>(Werkzeugliste, Prüfsumme, interner Index)" --> FI
    FI -- "Messauftrag SettingSheet" --> Z
    Z -- "Ist-Daten EinstellSystemIstDaten" --> FI
    FI -. "Lagerabgang lifsch (später)" .-> PR
    PR -- "haenel_aktion → .job" --> HA
    FI -. "Werkzeugtabelle LSV2 (wartet auf IT-PC)" .-> MA
    MA -. "Ist-Standzeit, Verschleiß (offen, LSV2/OPC UA)" .-> FI
    GH -- "neue Version alle 15 min, nur nach grüner Prüfung<br/>(SQLite + PostgreSQL, Upgrade mit Daten, Browser)" --> FI
    FI -- "Sichten v_befund_offen, v_import_stand,<br/>v_einsatz, v_werkzeugkosten_je_abk (lesend)" --> GR

    class FI fertig
    class Z,PR prototyp
    class MA wartet
    class GH prototyp
    class GR,WT geplant
    class NC prototyp
    class XL prototyp
    classDef fertig fill:#d3f0dc,stroke:#2f8a4c,color:#10331c
    classDef prototyp fill:#dbe8fb,stroke:#3567b5,color:#0f2747
    classDef wartet fill:#fde5cc,stroke:#c56a12,color:#4a2600
    classDef geplant fill:#f1f2f4,stroke:#8a9099,color:#3a3f45,stroke-dasharray:5 4
```

## Änderungen

| Datum | Was |
|---|---|
| 12.12.2026 | Erste Fassung aus START.md, Server-README und Ontologie |
| 13.12.2026 | Zoller: Messauftrag erst beim Scan am Zoller (Station je Gerät, ein Auftrag je Exemplar) |
| 13.12.2026 | Hilfe: Knopf „?“ in jeder Ansicht, druckbare Fassung docs/HILFE.md |
| 13.12.2026 | Datenqualität: Importe als Abgleich mit Herkunft und Feldhoheit, Regelkatalog DQ01–DQ19, Grafana-Sichten |
| 13.12.2026 | Werkzeugraum: Rüstkisten, Lagerorte, Umlagern per Scan, Etiketten-PDF; Reservierung, Arbeitsliste, Eilanforderung, Schneiden geplant |
| 13.12.2026 | Android: App-Update über den FINDUS-Server, App mit festem Schlüssel signiert |
| 13.12.2026 | Benutzerverwaltung für Admins: Benutzer anlegen, mehrere Rollen je Person (Fachrollen aus ROLLEN.md), sperren, Passwort zurücksetzen; „Mein Konto“ mit eigenem Passwort |
| 13.12.2026 | Server holt neue Versionen selbst von GitHub (main), Sicherung vor Migrationen, Rückfall auf den alten Stand bei Fehler |
| 14.12.2026 | Einsätze: Server öffnet/schließt sie beim Ein- und Ausbau, Werkzeugpass zeigt sie; Stückzahlen und Preise aus Prodat; Controlling-Sichten in Grafana; Ist-Standzeit aus der Steuerung und Soll-Standzeit aus dem Rüstblatt offen |
| 14.12.2026 | Startseite je Rolle (Für dich / Weitere Funktionen), Werkzeug finden ohne KPW-Nummer, „Bestand aufnehmen“ für die Ersterfassung, Ansichten NC-Programme und Datenqualität |
| 14.12.2026 | Programmierung: NC-Programm ablegen (Werkzeugliste aus den Werkzeugaufrufen, Prüfbericht), interner Index je Maschine, Regeln DQ20–DQ23; Oberfläche Programmierer und Werkzeugdaten an hyperMILL/Esprit geplant |
| 14.12.2026 | Rüsten: Fotos und Hinweise je Artikel + AG mit Tags (Kamera der App), Vorrichtungen mit QR und Platz, QR-Scan mit der Kamera |
| 15.12.2026 | Buchen am Auftrag stellt nur noch bereit; Einbau, Einsatzbeginn und Zeile für die Werkzeugtabelle (vorbereitet) erst beim Scan an der Maschine |
| 15.12.2026 | Einbau: Platz (T) vergibt der Einrichter, Rückfrage bei Schwesterwerkzeug, Revolverwahl an den EMCO Twin |
| 15.12.2026 | Werkzeugraum: Bereitstellen in die Rüstkiste des Auftrags, fehlende Werkzeuge direkt aus dem Auftrag bauen |
| 15.12.2026 | Aufnahmen: Server zählt Auf- und Abbauten je Aufnahme (Spannzyklen, bei Schrumpffuttern Erwärmungszyklen), Wartungsintervall und Wartung erfassen, Hinweis „Wartung fällig“; Grafana-Sicht v_aufnahme_zyklen |
| 15.12.2026 | Zoller-Liste nach Bedarf, NC-Stand aus der FINDUS-Ablage, Auftragsstand gezählt, Messauftrag zurückziehen |
| 15.12.2026 | Programmkopf: FINDUS liest Artikel, Zeichnungsindex, Maschine und Spannung aus dem NC-Programm, prüft sie gegen den Auftrag (DQ24) und zeigt sie dem Einrichter im Auftrag |
| 15.12.2026 | Ersatzanforderung: Einrichter/Bediener fordern mit Grund an, Werkzeugraum arbeitet nach Priorität ab (Maschine steht zuerst), Banner in der App, Webhook; Einbau per Scan erledigt sie |
| 16.12.2026 | NC-Programmkopf auch im Klammerformat der Fräsprogramme (DMU, Hermle) mit Programmierer-Kürzel; Maschine über die kinematische Gruppe aus Prodat geprüft (DQ25) |
| 16.12.2026 | Automatische Prüfung ausgebaut (PostgreSQL, Upgrade mit Daten, Browser-Test Einrichter, Datenschutz, Zufallseingaben, Beispieldateien); Nachtlauf im Haus; Ausbau auf andere Maschine mit Einbau-Prüfung, Vorschlag „einlagern“ statt „zerlegen“; ein Platz je Maschine und Magazin (DQ26) |
| 17.12.2026 | Zoller: Rundweg FINDUS → Hyperion → FINDUS ohne VF getestet (TFK1 kommt zurück); Messauftrag mit Adapter aus der Aufnahme, nur mit Schneidenform, Messauftragsnummer im LongComment |
| 17.12.2026 | Oberfläche: PC-/Browser-Ansicht ab 1024 px (Seitenleiste mit den Funktionen der Rolle, breiter Inhalt, zwei Spalten für NC-Programme, Zoller, Datenqualität, KPW); Lesezeichen `/#ansicht-zoller` für feste Arbeitsplätze wie den Zoller-PC (Prototyp) |
| 17.12.2026 | Teil 4 Datenmodell (ER) – wird von `docs/schaubild/build.py` aus `ontologie/ER-MODELL.md` übernommen |
| 18.12.2026 | Oberfläche: Arbeitskontext Auftrag beim Zusammenbauen (neuer Chip mit vorgewähltem KPW und passender Aufnahme, danach „Weiter: nächstes Werkzeug des Auftrags“); „Am Zoller einmessen“ nennt fehlende Zoller-Einrichtung (FINDUS_ZOLLER_AUS) und steht auch in der Zoller-Liste |
| 18.12.2026 | Rüstpläne aus den Excel-Rüstblättern (Zeichnungsindex, interner Index, NC-Index), Ansicht mit Revolver als Bild und anklickbaren Plätzen; Pflege in FINDUS und Scan geplant |
| 18.12.2026 | Rüstplan: Revolver im Maßstab (Halter, Platten, Ausspannlängen), Seitenansicht der gewählten Station, Skizze für Magazinplätze |
| 19.12.2026 | Etiketten: Maschinen-QR (FINDUS:MA:<Nr>) auf Avery L4776, Knopf in „Rüstkisten und Lagerorte“ (Prototyp) |
| 19.12.2026 | Bereitstellen: schon bereitgestellte Werkzeuge lassen sich nachträglich in eine später gewählte Rüstkiste legen |
| 19.12.2026 | Grafana: drei Dashboards für die FINDUS-Datenbank (Datenqualität, Controlling Werkzeuge, Betrieb) aus den Sichten `v_*`, erzeugt aus `findus/grafana/erzeugen.py` und in der Prüfung gegen PostgreSQL ausgeführt |
| 19.12.2026 | Inventar der Aufnahmen: Inventarnummer, Anschaffung, Ausmustern mit Grund (nur ohne aufgebautes Werkzeug, rückgängig möglich), Ansicht „Inventar Aufnahmen“, Grafana-Sicht `v_aufnahme_inventar` (Migration 0010) |
| 19.12.2026 | Android: Hintergrund-Meldung für neue Ersatzanforderungen (Vordergrunddienst, Abfrage `/api/ersatz/offen`, ohne Google-Dienste), einschaltbar unter ⚙; noch nicht am Gerät geprüft |
| 19.12.2026 | Werkzeugraum: Ansicht „Arbeitsliste und Lagercheck“ (T−1 / T−7 Arbeitstage, Quelle je Werkzeug, Beipack bei kurzer Standzeit), nur berechnet; Reservierung speichern geplant |
| 19.12.2026 | Datenmodell: `ort` wird in `maschine_nr` und `lagerort_id` getrennt nachgeführt (Migration 0011, `ort` bleibt bis zur Umstellung der Leser) |
| 19.12.2026 | PC-Ansicht: sortierbare Tabellen (ab 1024 px) für Aufträge, Ersatzanforderungen, NC-Programme und Werkzeugsuche; am Handy bleiben die Karten |
