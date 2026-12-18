# FINDUS-Server

Eigenständiger Betrieb von FINDUS ohne Claude: ein Python-Programm (`server.py`) + PostgreSQL.
Dieselbe Oberfläche wie der Prototyp (`static/index.html`) – sie erkennt selbst, dass sie auf dem eigenen Server läuft.

## Was läuft wo

| Teil | Aufgabe |
|---|---|
| `server.py` | Oberfläche ausliefern, Anmeldung, Daten lesen/schreiben (`/api/…`), Zoller-Messwerte annehmen |
| PostgreSQL | Datenbank `findus`, Schema `findus` (Tabellen `dokument`, `benutzer`, `sitzung`, `zoller_roh`, `importlauf`, `importaenderung`, `befund`) |
| `datenqualitaet.py` | Importabgleich mit Herkunft und Feldhoheit, Regelkatalog der Datenqualität |
| `ncprogramm.py` | NC-Programm ablegen: Werkzeugliste aus den Werkzeugaufrufen, Prüfbericht, interner Index je Maschine (Konzept `docs/NC-PROGRAMM-ABLAGE.md`) |
| Reverse-Proxy (Caddy, nginx oder IIS) | HTTPS mit Zertifikat, leitet an `127.0.0.1:8080` weiter |

Abhängigkeiten: Python 3.10 oder neuer, Paket `psycopg` (`pip install -r requirements.txt`). Sonst nur Standardbibliothek.

**Kompletter Aufbau eines neuen Servers inklusive Sicherung und Wiederherstellung:** `docs/SERVER-AUFBAU.md`. Hier steht nur die Kurzfassung.

## Einrichten (Linux, z. B. Ubuntu 24.04)

```bash
# 1. PostgreSQL + Python
sudo apt install postgresql python3 python3-pip
sudo -u postgres psql -c "CREATE USER findus PASSWORD 'GEHEIM';"
sudo -u postgres psql -c "CREATE DATABASE findus OWNER findus;"

# 2. FINDUS
sudo useradd -r -m -d /opt/findus findus
sudo cp -r . /opt/findus/                     # ganzer Ordner findus/server
sudo pip3 install -r /opt/findus/requirements.txt --break-system-packages
export FINDUS_DB="postgresql://findus:GEHEIM@localhost/findus"
python3 db/migrate.py findus                  # aus dem Repo-Hauptordner; legt die Tabellen an (oder: server.py --init)
python3 /opt/findus/server.py --benutzer-anlegen jukr "Vorname Name" admin     # fragt nach dem Passwort

# 3. Daten übernehmen (Testdaten zuerst; die Quellen danach in beliebiger Reihenfolge)
#    a) Testdaten aus dem Prototyp (optional): Prototyp → Reporting → „Daten kopieren“ → daten.json
python3 /opt/findus/server.py --import daten.json
#    b) WinTool: Export-Makro in Excel → Ordner WinTool mit CSV-Dateien, dann
python3 /opt/findus/wintool_import.py /pfad/zu/WinTool wintool.json
python3 /opt/findus/server.py --import wintool.json --quelle wintool
#       → 4.037 Komplettwerkzeuge, 5.916 Werkzeuglisten, 64 NC-Maschinen, 3.882 eigene Komponenten

# 4. Als Dienst starten
sudo cp findus.service /etc/systemd/system/   # Zugangsdaten in /etc/findus/findus.env, nicht in der Datei
sudo systemctl enable --now findus
```

Danach HTTPS über den Reverse-Proxy einrichten (Beispiel: `Caddyfile`) und die tägliche Sicherung (`sicherung.sh`).
Windows (Testserver oder Windows Server): eigene Anleitung `docs/WINDOWS-TESTSERVER.md`. Die Starter liegen in `windows/`, die Logik in `windows_betrieb.py` (Dienst über die Aufgabenplanung, Sicherung, Aktualisieren von GitHub). `selbsttest.py` prüft den Server gegen eine Testdatenbank.

## Importe und Datenqualität

Stammdaten kommen aus Quellen. Jeder Import läuft mit `--quelle` als **Abgleich**:
Quelle → Eingangsprüfung → Unterschiede → Übernahme → Regelprüfung.

```
python server.py --import wintool.json   --quelle wintool            [--probe] [--entfallen-ok]
python server.py --import auftraege.json --quelle prodat_auftraege
python server.py --import verbrauch.json --quelle verbrauch
python server.py --pruefen                                           # Regelkatalog sofort, Befunde je Regel
```

| Quelle | Sammlungen | gilt als veraltet nach |
|---|---|---|
| `wintool` | kpw, werkzeuglisten, ncmaschinen, komponenten | 7 Tagen |
| `prodat_auftraege` | auftraege | 1 Tag |
| `verbrauch` | verbrauch | 30 Tagen |

**Eingangsordner (seit 14.12.2026, `importe.py`):** Solange es keine Live-Verbindung gibt, kommen WinTool-CSV und Prodat-Aufträge-CSV in `<FINDUS_DATEN>\eingang\wintool` bzw. `…\auftraege`. `windows_betrieb.py importieren` erledigt alles:
- holt nur ruhende, vollständige Lieferungen
- wandelt um und gleicht mit `--quelle` ab
- legt die Dateien nach `archiv\` oder `fehler\`
- prüft danach die Datenqualität

Unter Windows läuft das alle 15 min (Aufgabe „FINDUS\Import“). Später ersetzt eine Live-Abfrage nur das Holen der Dateien.

**Regeln des Abgleichs** (`datenqualitaet.py`):
- **Herkunft:** Jeder Datensatz trägt `_herkunft` mit Quelle, Lauf-Nr., Zeit und Prüfsumme.
- **Feldhoheit:** Die Quelle führt alle Felder, die sie liefert. Liefert sie ein Feld nicht mehr, verschwindet es auch in FINDUS. Ausnahme sind die Felder, die FINDUS führt; kein Import überschreibt sie:
  - KPW: `standard`
  - Auftrag: `phase`, `wkz`, `wl`
  
  Den Bestand der Verbrauchswerkzeuge führt vorerst die Quelle (Hänel/Prodat). Ein Neuimport setzt ihn also auf den Stand der Datei.
- **Unverändert** (gleiche Prüfsumme): Der Datensatz wird nicht geschrieben, die Geräte laden ihn nicht neu. Früher wurden bei jedem WinTool-Import alle 4.000 KPW neu verteilt.
- **Entfallen:** Fehlt ein Datensatz im neuen Export, wird er nicht gelöscht. Er bekommt `_herkunft.entfallen` mit Datum. Taucht er wieder auf, gilt er als „wieder da“.
- **Schutz:** Würden mehr als 20 % (mindestens 20) Datensätze einer Sammlung entfallen, bricht der Lauf ab und schreibt nichts (Exit-Code 2). Ursache ist meist ein abgeschnittener Export oder ein falscher Ordner. Ist es Absicht, mit `--entfallen-ok` wiederholen.
- **Abgelehnt:** Ein Datensatz wird nicht übernommen, wenn ein Pflichtfeld fehlt, die ID nicht zum Schlüsselfeld passt oder er schon einer anderen Quelle gehört.
- **Probelauf** `--probe`: Zeigt und protokolliert, was sich ändern würde, schreibt aber nichts.
- **Alte Bestände:** Datensätze von vor der Umstellung (ohne `_herkunft`) übernimmt der erste Lauf stillschweigend. Prodat-Aufträge erkennt er an `quelle = prodat`.

Jeder Lauf steht in `importlauf`. Was er geändert hat (Feld, alt, neu), steht in `importaenderung`.
Ohne `--quelle` funktioniert `--import` wie bisher (`set` bzw. `--ergaenzen`), aber ohne Abgleich. Das ist nur für Testdaten aus dem Prototyp gedacht.

**Regelkatalog:** Läuft nach jedem Import, im Server stündlich (`--pruefen-takt MIN`, 0 = aus) und mit `--pruefen`. Ergebnis ist die Tabelle `befund`, ein Eintrag je Regel und Datensatz mit `erstmals`, `zuletzt` und `erledigt`. Behobene Befunde bleiben als erledigt stehen.

| Regel | Schwere | Prüft | zuständig |
|---|---|---|---|
| DQ01 | Fehler | Werkzeugliste verweist auf unbekanntes/entfallenes KPW | Programmierer |
| DQ02 | Warnung | offener AG mit NC-Nummer ohne Werkzeugliste | Programmierer |
| DQ03 | Warnung | AG nicht mehr in Prodat, in FINDUS nicht fertig | Werkzeugraum |
| DQ04 | Fehler | Exemplar zu unbekanntem KPW | Werkzeugraum |
| DQ05 | Fehler | KPW in WinTool entfallen, Exemplar noch aufgebaut | Werkzeugraum |
| DQ06 | Warnung | KPW ohne Stückliste | Programmierer |
| DQ07 | Hinweis | benutztes KPW ohne Messvorgabe | Programmierer |
| DQ08 | Warnung | Messvorgabe unplausibel (Min > Soll, Max < Soll, negativ) | Programmierer |
| DQ09 | Hinweis | T-Nummer ≠ KPW-Nummer in einer Liste, die sonst T = KPW folgt | Programmierer |
| DQ10 | Hinweis | mehrere Werkzeuglisten zu einer NC-Nummer | Programmierer |
| DQ11 | Warnung | Verbrauchswerkzeug ohne Hänel-Nummer (`ak_nrhl`) | Lager/Einkauf |
| DQ12 | Hinweis | Bestand Hänel ≠ Prodat | Lager/Einkauf |
| DQ13 | Hinweis | Verbrauchswerkzeug nur über die Bezeichnung erkannt | Werkzeugraum |
| DQ14 | Hinweis | Stücklistenposition ohne Komponentendaten (Katalogteil) | Programmierer |
| DQ15 | Warnung | AG mit Ende vor Start oder Menge ≤ 0 | Meister/Fertigungsleitung |
| DQ16 | Warnung | Exemplar „gemessen“ ohne Messwert | Werkzeugraum |
| DQ17 | Hinweis | Stammdatensätze ohne Herkunft (Testdaten, Altbestand) | Admin/IT |
| DQ18 | Warnung | Import veraltet oder nie gelaufen | Admin/IT |
| DQ19 | Fehler | letzter Importlauf abgebrochen oder hängt | Admin/IT |
| DQ20 | Fehler | abgelegtes NC-Programm ruft Werkzeug ohne gültige KPW-ID auf | Programmierer |
| DQ21 | Warnung | NC-Programm ruft über Platznummer oder Variable auf (Altprogramm) | Programmierer |
| DQ22 | Hinweis | Maschine fährt nicht den neuesten Programmstand (an anderer Maschine optimiert) | Programmierer |
| DQ23 | Hinweis | Werkzeugliste aus dem NC-Programm weicht von WinTool ab (Parallellauf) | Programmierer |

Eine neue Regel ist eine Funktion mit `@regel(...)` in `datenqualitaet.py` und ein Test in `tests/test_datenqualitaet.py`. Die Nummern werden nicht wiederverwendet.

**Abfragen:**
- API: `GET /api/datenqualitaet` (Regeln mit Anzahl, offene Befunde, letzte 20 Läufe), `GET /api/importlauf?nr=N`, `POST /api/datenqualitaet/pruefen` (Admin, Werkzeugraum)
- Grafana (PostgreSQL, nur lesend): `findus.v_befund_offen`, `findus.v_befund_je_regel`, `findus.v_importlauf`, `findus.v_import_stand`

## NC-Programme ablegen (Rolle Programmierer)

Ersetzt das Auslesen der Werkzeugliste durch VF und die Liste in WinTool. Konzept und Oberflächen-Vorschlag: `docs/NC-PROGRAMM-ABLAGE.md`.

```bash
python ncprogramm.py lesen AJ00033.H                                   # nur auslesen, ohne Datenbank
python ncprogramm.py --db "$FINDUS_DB" ablegen AJ00033.H               # neue Fassung vom Programmierer
python ncprogramm.py --db "$FINDUS_DB" ablegen AJ00033.H --maschine 7044   # zurück von Maschine 7044 (optimiert)
python ncprogramm.py --db "$FINDUS_DB" uebertragen AJ00033 7137        # Stand läuft an 7137
python ncprogramm.py --db "$FINDUS_DB" ordner "\\server\nc"            # Ordner nur lesen (verschiebt nichts)
python ncprogramm.py --db "$FINDUS_DB" zeigen AJ00033
```

- Jede inhaltlich neue Fassung (Prüfsumme) bekommt einen internen Index; zurück von Maschine X steigt er nur für X. Die NC-Datei selbst speichert FINDUS nicht.
- API: `POST /api/ncprogramm/ablegen?datei=…[&maschine=…][&nr=…]` (Body = Datei; Programmierer/Admin, Einrichter nur mit `maschine=`), `POST /api/ncprogramm/uebertragen`, `GET /api/ncprogramm?nr=…`.
- Ohne WinTool-Liste liefert `/api/werkzeugliste` die Liste aus dem neuesten Programmstand (`quelle: "findus"`).

## Aufträge aus Prodat

1. `prodat_auftraege.sql` in Grafana, pgAdmin oder DBeaver gegen Prodat ausführen (nur lesend).
   Liefert alle offenen AG der nächsten 6 Wochen auf Kostenstellen in Werk 2 und zusätzlich auf den Testmaschinen in Norderstedt (KST 7246, 7247, 7248, seit 14.12.2026). Ohne Fremdvergabe und ohne gesperrte KS. Weitere einzelne Kostenstellen kommen in die Liste in der `WHERE`-Bedingung.
2. Ergebnis als CSV speichern (Grafana: Tabelle → Inspect → Data → Download CSV).
3. Auf dem FINDUS-Rechner die CSV auf `auftraege_laden.bat` ziehen.

Ein Arbeitsgang = ein Auftrag in FINDUS (Kennung `ABK-AG`). Erneutes Einlesen aktualisiert Termine, Menge und
NC-Status, lässt aber Phase, Werkzeugliste und Buchungen in FINDUS stehen (Feldhoheit, siehe oben). AG, die im neuen Export fehlen, werden als entfallen markiert (Regel DQ03).
Aufträge mit NC-Programmnummer holen sich die Werkzeugliste automatisch aus den WinTool-Daten.
In FINDUS unter „Auf Auftrag buchen“ nach Bereich und Kostenstelle filtern (gemerkt je Gerät; später je Rolle).
Übernommen werden nur ABK, AG, Artikelnummer, Menge, Kostenstelle mit Bezeichnung, Bereich, Plan-Start/-Ende, NC-Nummer, NC fertig, Priorität –
keine Artikelbezeichnung, kein Kunde, keine Personen.

## Verbrauchswerkzeuge (schneidende Komponenten)

Bohrer, Fräser, Gewindewerkzeuge, Wende- und Stechplatten aus dem Hänel-Ausgabesystem in HU, mit Hänel-Platz,
Bestand (Hänel; Prodat zum Vergleich), WinTool-Komponente und den Komplettwerkzeugen, in denen sie verbaut sind.

- `verbrauch_import.py <Findus-Ordner> verbrauch.json` baut die Datei aus Inventur-Zählliste, Prodat-Bestand und WinTool-Export
  (braucht `pip install openpyxl`). Schneidend = WinTool-Komponente mit Cutter-Kennzeichen; Artikel ohne WinTool-Satz
  werden über die Bezeichnung erkannt (Feld `erkannt`). Halter, Backen, Spannmittel, Hilfsmittel bleiben draußen.
- `verbrauch_laden.bat` liest `verbrauch.json` ein. Erneutes Einlesen setzt die Bestände auf den Stand der Datei.
- In der App: „Werkzeuge nachbuchen“ – Suche (z. B. `bo 6,8 ik`, `dcgt`, Artikelnr.), Filter nach Art, Menge wählen, buchen.

## Auf- und Abbauten je Aufnahme (Spannzyklen)

Der Server zählt an jeder Aufnahme mit Chip (`aufnahmen.zyklen`), wie oft darauf ein Werkzeug aufgebaut (Exemplar wird aktiv) und abgebaut (zerlegt oder gelöscht) wurde, dazu die Aufbauten seit der letzten Wartung. Das gilt für jeden Weg, auf dem ein Exemplar geschrieben wird; ändern lassen sich die Zähler nur durch den Server. Beim ersten Ereignis einer Aufnahme ohne Zähler zählt er den Altbestand aus `montagen` nach (`nachgezaehlt`).

- Wartungsintervall `wartung_alle` (in Aufbauten) je Aufnahme, in der Ansicht „Aufnahme“ auch für alle Aufnahmen derselben Art. Ab 90 % „Wartung bald“, ab 100 % „Wartung fällig“ (Werkzeugpass, Liste der Aufnahmen, Zusammenbauen).
- `POST /api/aufnahme/wartung {uid, notiz}` erfasst eine Wartung: „seit Wartung“ wird 0, Eintrag in `wartungen` und im Journal.
- Bei Schrumpffuttern ist jeder Auf- und Abbau ein Erwärmungszyklus (Summe in der Oberfläche und in `v_aufnahme_zyklen.waermezyklen_bei_schrumpf`).
- Grafana (Migration 0006): `findus.v_aufnahme_zyklen`, `findus.v_aufnahme_zyklen_je_typ`.

## Einsätze und Controlling

Kommt ein Exemplar auf eine Maschine (Ort = Kostenstelle, nur Ziffern), legt der Server selbst einen **Einsatz** an (Sammlung `einsaetze`, Nummer `0000001` …): Maschine, T-Nummer, ABK/AG (aus der Buchung auf den Auftrag, sonst aus dem Auftrag an dieser Maschine, der das KPW braucht), Beginn, Reststandzeit vorher und die geplante Standzeit aus der Werkzeugliste des Auftrags. Verlässt das Exemplar die Maschine (andere Maschine, Lager, Rüstkiste, zerlegt), wird der Einsatz geschlossen: Ende, Reststandzeit nachher, Verschleiß DL/DR und Zustand aus dem Ausbau, Ziel. Einsätze schreibt nur der Server, sie enthalten keine Personen. Der Werkzeugpass zeigt die letzten zehn.

Stückzahlen und Preise kommen aus Prodat, wie die Aufträge über den Eingangsordner:

| Datei | Abfrage | Eingangsordner | Quelle |
|---|---|---|---|
| Rückmeldungen (Gutmenge, Ausschuss) | `prodat_rueckmeldungen.sql` – bdea Werk 2, 90 Tage, ohne Personenfelder | `eingang\rueckmeldungen\` | `prodat_rueckmeldungen` |
| Preise der Werkzeugartikel | `prodat_preise.sql` – letzter Einkaufspreis `ld_ep` je Artikel am Lagerort `HU \| WKZ` | `eingang\preise\` | `prodat_preise` |

Beide Quellen sind **nicht vollständig**: Was im nächsten Export fehlt, bleibt stehen (gleitendes Zeitfenster bzw. letzter bekannter Preis). Von Hand: `python kennzahlen_import.py rueckmeldungen r.csv r.json` und `python server.py --import r.json --quelle prodat_rueckmeldungen`.

Grafana-Sichten (Migration 0005):
- `findus.v_einsatz` – je Einsatz Dauer, Standzeitverbrauch in %, Stück und Ausschuss (Rückmeldungen auf dieselbe ABK/AG, ohne Auftragsbezug auf dieselbe Kostenstelle, die während des Einsatzes enden)
- `findus.v_einsatz_je_kpw` – je KPW Anzahl Einsätze, Ø Minuten, Ø Stück, Ø Standzeitverbrauch, Soll-Standzeit
- `findus.v_werkzeugkosten` / `v_werkzeugkosten_je_abk` – Entnahmen × Preis, je ABK und je Teil

Grenzen: Die Reststandzeit beim Ausbau ist bis zur Maschinenanbindung eine Schätzung von Hand. Die Soll-Standzeit liegt noch am Auftrag; Ziel ist das Rüstblatt (iterativ angepasst, siehe `ontologie` Regel_SollStandzeitRuestblatt).

## Maschinenanbindung Heidenhain iTNC 530 (LSV2) – Lesetest

`lsv2_test.bat` (bzw. `python lsv2_test.py <IP> <KST>`) verbindet sich per LSV2 (TCP-Port 19000, wie TNCremo)
**nur lesend** mit der Steuerung und legt in `lsv2_<KST>/` ab: `info.txt` (Steuerung, Software, Status, ohne IP),
`TOOL.T` + `werkzeuge.csv` (Werkzeugtabelle), `TOOL_P.TCH` + `plaetze.csv` (Magazin).
Braucht `pip install pyLSV2` und Netzwerkzugang vom PC zur Maschine (Port 19000).
Ohne Netzwerk: TOOL.T per TNCremo holen und `python lsv2_test.py --datei TOOL.T <KST>`.
Keine Heidenhain-Option nötig (Option 18 „HEIDENHAIN DNC“ wäre nur für den offiziellen Windows-COM-Weg).

## Testbetrieb auf einem Windows-Laptop im (Heim-)WLAN

Ohne PostgreSQL und ohne Zertifikat – die Datenbank ist die Datei `findus.db` neben `server.py`.

1. Python 3.10+ installieren (python.org, „Add python.exe to PATH“ anhaken; „für aktuellen Benutzer“ braucht kein Admin).
2. Zip entpacken, z. B. nach `C:\FINDUS`.
3. `einrichten.bat` doppelklicken (liest eine `.env` neben `server.py` ein, falls vorhanden): Benutzer anlegen, WinTool-Ordner hineinziehen, optional `daten.json` aus dem Prototyp.
4. `starten.bat` doppelklicken. Das Fenster zeigt die Adresse, z. B. `http://<IP-des-PCs>:8080`.
   Windows-Firewall fragt beim ersten Start → **Private Netzwerke** zulassen. Das WLAN muss in Windows als „Privat“ eingestellt sein.
5. Handy im selben WLAN: App → ⚙ → diese Adresse eintragen → anmelden.

Die App erlaubt `http://` nur für private Adressen (192.168.…, 10.…, 172.16–31.…). Im Werk später immer `https://`.
Der Laptop muss wach bleiben (Energieeinstellungen: im Netzbetrieb nie in den Energiesparmodus).
Umzug auf den richtigen Server: `daten.json` wird nicht gebraucht – in FINDUS Reporting → „Daten kopieren“, auf dem Server `--import`.

## Benutzer und Rollen

**In der App:** Ein Administrator verwaltet Benutzer unter „Benutzer und Rollen“ (Kachel nur für Admins sichtbar): anlegen, Rollen anhaken, sperren, Passwort zurücksetzen. Jeder Benutzer ändert sein eigenes Passwort unter „Mein Konto“. Es bleibt immer mindestens ein aktiver Administrator.

**Erster Administrator** (oder Notfall-Zurücksetzen) über die Kommandozeile:
`python3 server.py --benutzer-anlegen KUERZEL "Name" ROLLE[,ROLLE…]`
Gleiches Kürzel noch einmal = Passwort zurücksetzen und wieder aktiv.

Eine Person kann mehrere Rollen haben (gespeichert kommagetrennt in `benutzer.rolle`). Fachliche Beschreibung: `docs/ROLLEN.md`.

| Rolle | Anzeige | Darf buchen |
|---|---|---|
| `admin` | Administrator / IT | ja, dazu Benutzerverwaltung |
| `werkzeugraum` | Werkzeugraum | ja, dazu Datenqualität prüfen |
| `programmierer` | Programmierer | ja |
| `einrichter` | Einrichter | ja |
| `bediener` | Bediener | ja |
| `meister` | Meister / Fertigungsleitung | ja |
| `lager` | Lager / Einkauf | ja |
| `qs` | QS / Messraum | ja |
| `instandhaltung` | Instandhaltung | ja |
| `controller` | Controlling | nein, nur lesen |
| `lesen` | Nur lesen | nein |

Die alte Rolle `maschine` wird als Einrichter + Bediener gelesen. Feinere Rechte je Funktion (z. B. nur Programmierer legt KPW an) folgen. Später Anmeldung über Active Directory/Entra ID möglich.

## Zoller

**Format (geprüft an echten Dateien des Hyperion 500, KST 7229, und des Venturion 450, KST 7202, 11.12.2026)** – die ValueFacturing-Schnittstelle des Zoller:
- **Ist-Daten** `EinstellSystemIstDaten`:
  - `Auftrag GUID` = Messauftrag
  - je `KomplettWerkzeug Id` = KPW, `DuploNr`
  - `EinstellSchneide`: `Laenge1` = Z, `Quer` = X **als Radius**, `Radius` = Schneidenradius, `Winkel1`/`Winkel2`
  - `ValueFacturingTFK1–5` werden aus dem Auftrag zurückgespiegelt
  - Eine Datei kann viele Werkzeuge enthalten.
- **Soll-Daten** `Data/SettingSheet`: SettingSheetId, LongComment, ToolList → Tool (ToolId/TNo = KPW, Steps mit ZNominal/XNominal und Toleranzen, CES = WinTool-Fokus).
- **X-Werte:** WinTool X1 ist der Durchmesser, der Zoller führt X als Radius. FINDUS rechnet um (Ist Ø = 2 × Quer, Soll XNominal = Ø / 2).

**Rückweg (Ist-Daten → FINDUS):** Ordner `--zoller-ein` (alle 5 s, Ordner wird nicht verändert). Es werden nur Dateien ab heute eingelesen, sonst `--zoller-ab JJJJ-MM-TT`.
Im Parallelbetrieb mit ValueFacturing den Ordner `IstDatenProduktiv\Archive` lesen: VF holt die Dateien ab und verschiebt sie dorthin.
Die Zuordnung zum Werkzeug läuft in dieser Reihenfolge:
1. über den FINDUS-Messauftrag (GUID)
2. über die Chip-UID in TFK1
3. wenn es genau ein offenes, nicht gemessenes Exemplar des KPW gibt, über dieses
Werkzeuge ohne Exemplar in FINDUS werden übersprungen und gemeldet. Auch der REST-Pfad wie bei VF nimmt dieses Format an.
Andere Formate werden nicht verarbeitet (Rohdaten bleiben in `zoller_roh`). Es gibt nur diesen einen Empfänger; der frühere eigenständige `findus_zoller_empfaenger.py` ist entfernt (13.12.2026).

**Pilot:** Ordnerweg, weil er parallel zu VF läuft, ohne am Zoller etwas umzustellen. Nach der VF-Abschaltung in Pilot nur Hostname/Port des Ein-/Ausgabegeräts auf FINDUS ändern (REST).

**Mehrere Zoller:** `--zoller-ein` und `--zoller-aus` je Zoller einmal angeben, Messauftragsordner als `KST=Ordner`; der erste ist der Standard.
```
python server.py --zoller-ein \\server\zoller7229\IstDatenProduktiv\Archive --zoller-aus 7229=\\server\zoller7229\SollDaten ^
                 --zoller-ein \\server\zoller7202\IstDatenProduktiv\Archive --zoller-aus 7202=\\server\zoller7202\SollDaten
```
Ohne Angabe gelten `FINDUS_ZOLLER_EIN` / `FINDUS_ZOLLER_AUS` aus der `.env` (mehrere mit `;` getrennt). `starten.bat` übernimmt sie so automatisch.

**Hinweg (Messauftrag → Zoller):** `--zoller-aus [KST=]ORDNER` schreibt `<SettingSheetId>_<KPW>.xml`.
- Ausgelöst wird er **beim Scan am Zoller**, nicht beim Zusammenbau: Werkzeugpass → „Am Zoller einmessen“ (`POST /api/zoller/einmessen` mit `uid`, `geraet`). Welcher Zoller, stellt jedes Tablet/Handy einmal ein („Dieses Gerät steht am“); `GET /api/zoller` liefert die eingerichteten Geräte.
- Je Exemplar höchstens ein offener Auftrag (Sammlung `messauftraege`, Status offen / ersetzt / erledigt; am Exemplar das Feld `zoller`). Erneuter Scan am selben Zoller schreibt keine zweite Datei, ein anderer Zoller ersetzt den Auftrag. Die eingehende Messung schließt ihn ab.
- Ist der Zoller-Ordner nicht erreichbar, meldet die App das und FINDUS bleibt unverändert.
- SettingSheetId kommt aus einem eigenen Nummernkreis 9xxxxxxx und kollidiert nicht mit VF. Dieselbe Nummer steht in `LongComment` und `TFK3`.
- Chip-UID steht in TFK1, Sollwerte aus der WinTool-Messvorgabe, Schneidenform (`CES`) aus dem WinTool-Fokus.
- **Ohne Schneidenform kein Messauftrag:** Fehlt der Fokus in der Messvorgabe, meldet FINDUS das (am Zoller würde das Messprogramm nicht starten). Notlösung: `FINDUS_ZOLLER_SCHNEIDENFORM=21`.
- **Adapter** aus der Aufnahme des KPW (WinTool-Maschinentyp, z. B. `01 HSK-A-063` → HSK63): Hyperion 7229 – 1 HSK63, 2 BBT30, 11 BMT55, 20 VDI-D25, 60 VDI-30 (`ZOLLER_ADAPTER` in `server.py`). Abweichend `FINDUS_ZOLLER_ADAPTER=HSK63=10;7202:VDI30=60`. Unbekannte Aufnahme → kein Adapter in der Datei, der Bediener wählt am Zoller. Geschrieben wird er wie von VF als `<Adapter><AdapterId>` im Tool (bestätigt 18.12.2026).
- **Stufe wie die VF-Vorlage** (StandardMP000): `CES` = WinTool-Fokus ohne führende Null, geprüft gegen die Pilot-Formen (`zoller_form`); `MsrMode` – Bohrwerkzeuge (Klassen 01xxxx, 0301xx, 0303xx) mit Form 5/38/39 und Drehwerkzeuge `Measure2dMoveCross`, sonst `Measure2dCris360` (`zoller_messmodus`); dazu `Focus FocusNo`, Messfenster 3,6, `SearchRunZ True`, `SearchRunX False`, `DoRotation True`, `MsrProgram` ProgDefault. Bei Bohrern und Gewindebohrern stellt FINDUS wie VF einen Prüfschritt voran (`zoller_pruefschritt`: Bohrer Form 34, MoveCenter, Z − Spitzenlänge; Gewindebohrer Form 57, Cris 360°, Z − Anschnitt − 1; X = Ø/2). Ohne WinTool-Min/Max gelten die VF-Standardtoleranzen (`zoller_toleranz_standard`).

**Test am Hyperion (17.12.2026), Ergebnis:**
- Am Gerät gibt es `SollDaten`, `IstDatenProduktiv`, `IstDatenTest` und `Etikettdateien`, aber **kein `SollDatenTest`**. Pilot holt neue Einrichteblätter aus `SollDaten` ab; im DNC-Betrieb lädt man sie über die ERB-Nr. (= SettingSheetId).
- **Der Rückweg hängt an der Maschine in Pilot**, nicht am Ordner: Maschine „ValueFacturing“ (Postprozessor ValueFacturing XML, Kommunikation ValueFacturing) schreibt nach `IstDatenProduktiv`. Zum Testen ohne VF: Testmaschine M-2010 mit Postprozessor „ValueFacturing XML“ und Kommunikation „Lokale Festplatte“. Für den Pilot eine Maschine „FINDUS“ mit Ausgabe in den Ordner anlegen, den `--zoller-ein` liest.
- `LongComment` kommt als `Auftrag GUID` zurück, TFK1 (Chip-UID) und TFK3 werden zurückgespiegelt, leere TFK-Felder als `Leer`. Bei Ausgabe über eine Testmaschine ist `HostName` leer; FINDUS nimmt den Zoller dann aus dem Messauftrag.
- Pilot legt einen unbekannten Werkzeugdatensatz aus dem Einrichteblatt selbst an (Gruppe „ohne Gruppenzugehörigkeit“).
- Beispiel der Ist-Daten (anonymisiert): `tests/beispiele/zoller/findus_rundweg_m2010.xml`.
- **Zweites Format (18.12.2026):** Über die Kommunikation „Lokale Festplatte“ schreibt Pilot sein eigenes Format `Data/SettingSheet` (Dateien `XMLReinhausenFormatter_N.xml` auf dem Zoller-PC; „ValueFacturing XML“ heißt intern `XMLReinhausenFormatter`). FINDUS liest es ebenfalls: Z = `Step/ZActual`, X = `XActual` (Radius), `RadiusActual`, `Angle1Actual`/`Angle2Actual`, erste gemessene Stufe je Tool ohne Prüfschritte (`IsCheckStep`). `MachineName` „Zoller-Hyp-1“/„Zoller-Vent-1“ → 7229/7202. Beispiel `tests/beispiele/zoller/pilot_lokale_festplatte_m2010.xml`.
- Pilot schreibt je Ausgabe zwei gleiche Dateien und überschreibt sie bei der nächsten. FINDUS liest überschriebene Dateien neu (Name + Änderungszeit) und bucht eine Messung, die schon am Exemplar steht (gleiche Werte, gleicher Auftrag), nicht ein zweites Mal.
- Den Adapter führt Pilot am Tool als `<UsedAdapterId>`; der Messauftrag enthält deshalb `<UsedAdapterId>` und `<AdapterId>`.

**Messvorgabe aus WinTool:** Je Komplettwerkzeug bis zu 3 Messpunkte (Tools.Z1/X1/R1, Z2/X2 …) mit Toleranzen
(Z1Min/Max, X1Min/Max), Messfokus (Focus1: 21 = Durchmesser + Länge, 05 = Länge an der Spitze) und Messprogramm (Prog1).
Steht im KPW, geht im Messauftrag mit und wird im Werkzeugpass mit der Ist-Messung verglichen (Δ Z, Toleranz-Ampel).
Nach Änderungen in WinTool: Export-Makro, dann `wintool_laden.bat` (ergänzt – in FINDUS gesetzte Kennzeichen wie „Standardwerkzeug“ bleiben erhalten).

**Standardwerkzeug:** In der KPW-Ansicht „Als Standard kennzeichnen“. Exemplare dieses KPW sind im Werkzeugpass, beim Buchen und in der Maschinenansicht markiert; „Zerlegen“ ist nur noch als Ausnahme mit Warnhinweis möglich.

**In der App:** Kachel „Zoller – einmessen“ zeigt gebaute, noch nicht gemessene Werkzeuge (mit offenem Auftrag und Zoller) und die letzten Messungen. Chip scannen öffnet den Werkzeugpass mit „Am Zoller einmessen“ als nächstem Schritt.
Werkzeugpass und Buchen markieren „nicht gemessen“. Messwerte von Hand sind beim Zusammenbauen weiter möglich (aufklappen).

## Rüstkisten, Lagerorte und Etiketten

Konzept: `docs/WERKZEUGRAUM-BEREITSTELLUNG.md`. In der App: Kachel „Rüstkisten und Lagerorte“ (nur mit diesem Server, nicht im Claude-Artifact).

- **Lagerorte** (Sammlung `orte`) bilden einen Baum Bereich → Regal → Fach. Der Code besteht nur aus Großbuchstaben, Ziffern und `-`, z. B. `A-03-02` = Regal A, Ebene 3, Platz 2. Reine Ziffern sind Maschinen, `RK-…` sind Kisten. Der Server prüft, dass der übergeordnete Ort existiert und kein Kreis entsteht.
- **Rüstkisten** (Sammlung `kisten`) entstehen nur über den Nummerngenerator: `POST /api/nummern {"kreis":"kiste","anzahl":12}` → `RK-00001 …`. Eine Kiste wird an Auftrag/AG gebunden (`/api/kiste/binden`) und nur leer wieder freigegeben (`/api/kiste/freigeben`).
- **Umlagern per Scan:** `POST /api/bewegen {"was":…, "nach":…}`.
  - Chip → Kiste oder Ort: `exemplar.ort` = Kistennummer bzw. Ort-Code.
  - Kiste → Ort oder Maschine: Die Kiste bekommt den neuen Ort; der Inhalt wandert mit.
  - Den Einbau in die Maschine bucht man weiter über den Auftrag (T-Nummer).
- **Scan-Codes** (`/api/scan?code=…`): `FINDUS:RK:00017`, `FINDUS:ORT:A-03-02`, `FINDUS:MA:7044`, `FINDUS:VR:<Artikelnr>` (Vorrichtung), Chip-UID `E0…`. Weitere Kennungen (z. B. RFID-UID einer Kiste) ordnet `/api/kennung` zu. Ein QR-Scanner im Tastaturmodus, der `FINDUS:…` + Enter schickt, öffnet das Objekt direkt; in der Android-App scannt der Knopf „QR scannen“ mit der Kamera.
- **Etiketten:** `/api/etiketten.pdf?art=kiste&von=1&bis=24` bzw. `?art=ort&unter=A`.
  - Optionen: `&format=L4776|L4773|3474`, `&start=5`. Die Startposition ist das erste freie Etikett auf einem angebrochenen Bogen.
  - Formate: Kisten Avery Zweckform **L4776** (Folie, 99,1 × 42,3 mm, 12 je Bogen), Fächer **L4773** (Folie, 63,5 × 33,9 mm, 24 je Bogen), Probedruck **3474** (Papier).
  - QR-Code und PDF erzeugt `etiketten.py`, ohne Zusatzpakete.
  - **Vor dem ersten Druck auf Folie einmal auf Normalpapier drucken und gegen den Bogen halten.** Die Ränder sind die Standardmaße der Bögen; der Drucker muss „Tatsächliche Größe“ (100 %) drucken, nicht „An Seite anpassen“.
- **KPW-Nummern:** Der Kreis `kpw` ist vorbereitet, vergibt aber erst, wenn `FINDUS_KPW_START` in der `.env` gesetzt ist (Start noch offen, siehe START.md Abschnitt 8).

## Ersatzanforderung (Bruch, Verschleiß)

Konzept: `docs/WERKZEUGRAUM-BEREITSTELLUNG.md` → „Eilanforderung“. In der App: Kachel „Ersatz anfordern“ (Einrichter, Bediener), Knopf im Werkzeugpass eines eingebauten Werkzeugs, Kachel „Ersatzanforderungen“ (Werkzeugraum, Meister).

- `ersatz.py`, Sammlung `anforderungen` (schreibt nur der Server), Nummern `EA-00001…`.
- `POST /api/ersatz {chip | kw+m, grund, steht, standmenge, notiz}` – Grund aus der festen Liste (Pflicht), bei „Sonstiges“ Notiz Pflicht. Für dieselbe Maschine + KPW gibt es nur eine aktive Anforderung; eine zweite stuft nur auf „Maschine steht“ hoch. Antwort mit `vorschlaege` (freie Exemplare desselben KPW, gemessene zuerst).
- `POST /api/ersatz/bearbeiten {id, aktion: uebernehmen | bereitstellen (chip, trotzdem) | bauen | zurueck | storno (grund)}` – Werkzeugraum, Einrichter, Meister, Admin; stornieren darf jeder mit Schreibrecht. Bereitstellen setzt am Exemplar `ziel` (Maschine, ABK/AG, `anf`).
- Der Einbau per Scan (`/api/einbau`) schließt die älteste aktive Anforderung für Maschine + KPW (Status `erledigt`).
- Priorität: Maschine steht → zuerst, dann Bedarfszeit (Auftragsbeginn), dann Eingang (`ersatz.prio_schluessel`).
- Push: Die Oberfläche zeigt neue Anforderungen beim Werkzeugraum sofort als Banner (Vibration, Ton). Mit `FINDUS_PUSH_URL` schickt der Server sie zusätzlich als JSON an einen Webhook; Ergebnis im Feld `push`.
- Grafana: `v_ersatzanforderung` (Minuten bis übernommen / bereit / eingebaut), `v_ersatzanforderung_je_kpw` (Migration 0007). Ohne Personenbezug.

## Rüstfotos, Hinweise und Vorrichtungen

Konzept: `docs/RUESTFOTOS.md`. In der App: Auftrag → „Rüsten: Fotos und Hinweise“, Kachel „Vorrichtungen“ (nur mit diesem Server).

- **Fotos** (`fotos.py`, Sammlung `fotos`, schreibt nur der Server): `POST /api/foto {artikel, ag, abk, m, vorrichtung, tags, notiz, bild, vorschau}` (Bilder als Base64-JPEG, die Seite verkleinert vorher auf 1600 px). Ohne Bild = Hinweis. Der Server entfernt alle Metadaten (EXIF/GPS). Pflegen (`POST /api/foto/aendern {id, tags|notiz|haupt|status}`) nur Einrichter und Admin. Abrufen: `/api/foto/F-000001.jpg`, Vorschau `?k=1`.
- **Ablage:** `--foto-ordner` bzw. `FINDUS_FOTO_DIR`, sonst `<FINDUS_DATEN>/fotos` (Windows `C:\FINDUS-Daten\fotos`, Linux `daten/fotos` neben `server.py`). Die Sicherung kopiert neue Fotos nach `<Sicherungsziel>/fotos`.
- **Vorrichtungen** (Sammlung `vorrichtungen`, Schlüssel = Artikelnummer): `POST /api/vorrichtung {artnr, bez, ort}`, QR `FINDUS:VR:<Artikelnr>`, umlagern über `/api/bewegen` (Ort oder Maschine), Etiketten `/api/etiketten.pdf?art=vorrichtung[&ids=…]`.

## Android-App und Chips

- App: ⚙ → Adresse `https://findus.EURE-DOMAIN.de` eintragen.
- NFC-Link auf den Chips (iPhone): `https://findus.EURE-DOMAIN.de/#chip-<UID ohne Doppelpunkte>`
  – steht im Werkzeugpass jedes Werkzeugs zum Kopieren.
- USB-Leser am PC (Tastatur-Modus) funktionieren ohne Einstellung.
- **App-Update:** `findus-app.zip` aus GitHub Actions (Artifact `findus-app`) unverändert in den Ordner `app` neben `server.py` legen (anderer Ordner: `--app-ordner` bzw. `FINDUS_APP_DIR`). Die Handys fragen beim Start `/app/version.json` (ohne Anmeldung) und bieten die höchste fest signierte Version an. Kein Neustart nötig. Details: `findus/android/README.md`.

## Selbst aktualisieren

`aktualisieren.sh` mit `findus-update.timer` holt alle 15 Minuten den geprüften Stand von `main`, sichert vor geänderten Migrationen, kopiert die Programmdateien, migriert, startet neu und spielt bei einem Fehler den vorigen Stand wieder ein. `--pruefen` zeigt, was käme, `--stand` was läuft, `--zurueck` holt den vorigen Stand. Einrichtung: `docs/SERVER-AUFBAU.md`, Schritt 11.

## Sicherung

Täglich `pg_dump -Fc findus > findus_$(date +%F).dump`, 30 Tage aufbewahren. Dazu den Foto-Ordner (Rüstfotos): neue Dateien dazukopieren, nie löschen (`sicherung.sh` bzw. `windows_betrieb.py sicherung` machen beides).

## Noch offen / Grenzen dieses Stands

- Mit PostgreSQL ist der Server noch nicht getestet (hier nur mit SQLite) – beim ersten Start auf eurem Server bitte die Ausgabe ansehen.
- Zoller: Einmessen per Scan am echten Zoller ausprobieren (START.md, Abschnitt 6).
- Schrift Lato kommt von Google Fonts. Hat der Server/das WLAN kein Internet, fällt die Anzeige auf die Systemschrift zurück; dann die Lato-Dateien lokal in `static/` legen.
- Aufträge aus Prodat kommen vorerst per CSV (siehe oben); später direkt per Abfrage im Server. OPC UA zur Maschine folgt.
- Aufträge ohne Werkzeugliste holen sie sich beim ersten Anzeigen aus den WinTool-Werkzeuglisten (gleiche NC-Programmnummer).
- Erstes Laden in der App ≈ 4 MB (alle Komplettwerkzeuge). Für den Pilot unkritisch, später nur bei Bedarf laden.


## Lagerbelege (Hänel-Auftrag und Prodat-Lagerabgang)
Jede Entnahme beim Nachbuchen erzeugt einen Lagerbeleg (Sammlung `lagerbelege`). Die Belegnummer vergibt der Server fortlaufend: `FINDUS-00001`, oder mit `--beleg-kennung benutzer` die Form `<KÜRZEL>-00001`. Der Beleg enthält:
- `job`: den Hänel-Auftrag im Format der .job-Dateien. Erste Zeile ist die Kennung, danach je Position `"Hänel-Artikelnr";"-";Menge`, Zeichensatz cp1252, Zeilenende CRLF.
- `prodat`: den vorbereiteten Prodat-Lagerabgang (Tabelle lifsch) mit l_aknr, l_lgort 'HU | WKZ', l_abgg, l_ks_abt = KST, ABK und l_azutx = Kennung.

**Testphase (Standard):** Es wird nichts gesendet; der Status bleibt `vorbereitet`. Die Belege sind unter „Werkzeuge nachbuchen“ zu sehen.
**Wichtig:** Ein Lagerabgang in Prodat (lifsch) schickt den Hänel-Auftrag selbst (Trigger lifsch__a_i). Solange Prodat führt, schreibt FINDUS daher keine eigene .job-Datei, sondern später nur den Lagerabgang in Prodat. Der Datenbankbenutzer braucht dafür die Gruppe SYS.Lager-Haenel.
**Nach der Ablösung von Prodat:** `--haenel-aus <Ordner>` legt die .job-Datei in den Hänel-Ordner und setzt den Status auf `gesendet`. Die Datei wird erst als .tmp geschrieben und dann umbenannt. Den Prodat-Lagerabgang schreibt FINDUS noch nicht.
Hänel-Artikelnummer: In Prodat gibt es dafür die harmonisierte Nummer `art.ak_nrhl`, damit der Hänel keine Leseprobleme hat. `prodat_haenel_nummern.sql` ausführen, das Ergebnis als `Haenel_Artikelnummern.xlsx` in den Findus-Ordner legen und `verbrauch_import.py` neu laufen lassen. Das Verbrauchswerkzeug bekommt dann `hl` (für die .job-Datei) und `prodat` (für den Lagerabgang). Ohne die Datei wird die Artikelnummer aus der Inventur verwendet.
