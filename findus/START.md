# FINDUS – Einstieg für neue Threads (Stand 12.12.2026)

**Erst diese ganze Datei lesen, dann arbeiten.** Sie fasst den Stand zusammen; Details stehen in den verlinkten Dateien.

## Arbeitsweise (gilt für jeden Thread)
**Quelle der Wahrheit ist das GitHub-Repo `JustusKreyenberg/FINDUS`.** Die Ordner heißen dort wie hier, nur ohne `claude/` (z. B. `claude/findus/server/server.py` → `findus/server/server.py`). Die Projektdateien unter `claude/…` sind eine Kopie.

Am Ende jedes Threads, in dieser Reihenfolge:
1. **Repo:** Änderungen auf einem neuen Branch committen (Name z. B. `findus/zoller-test`) und pushen. Nie direkt auf `main`. Ist die automatische Prüfung grün, übernimmt GitHub den Branch selbst nach `main` und löscht ihn. Ist sie rot, Fehler beheben und erneut pushen. Soll der Anwender vorher draufschauen: Branch `entwurf/…` nennen, dann wird nur geprüft.
2. **Ontologie:** nur in `ontologie/quelle.py` ändern, danach `python3 ontologie/build.py`.
   **Oberfläche:** Wurde das Artifact „FINDUS Prototyp“ geändert, dieselbe Datei als `findus/server/static/index.html` einchecken. **Datenbank:** neue Tabellen nur als Migration in `db/migrations/` (siehe README dort).
3. **Schaubild:** Hat sich eine Funktion der App, ein Ablauf oder ein Status (fertig / Prototyp / wartet / geplant) geändert, `docs/SCHAUBILD.md` anpassen (Stand-Datum und Zeile unter „Änderungen“). Danach `python3 docs/schaubild/build.py` ausführen und das Artifact **„FINDUS Schaubild“** (https://claude.ai/artifact/Nx6Qc5zVSxjyRxZF5hQBKa) mit `docs/schaubild/index.html` neu veröffentlichen, dieselbe Adresse.
4. **Diese Datei** (Stand je Thema) und die Roadmap aktualisieren.
5. **Projekt-Kopie:** Solange das Projekt nicht direkt aus GitHub liest, geänderte Dateien mit gleichem Inhalt auch ins Projekt unter `claude/…` schreiben.

Hat ein Thread keinen Zugriff auf das Repo: geänderte Dateien vollständig ausgeben und im nächsten Thread mit Repo-Zugriff einchecken. Claude arbeitet in der Cloud und braucht keinen Zugriff vom Firmen-PC. Der Anwender hat das Repo lokal in GitHub Desktop (`C:\dev\FINDUS`) und holt den Stand mit „Fetch origin“ / „Pull origin“.

## Worum es geht
FINDUS ist die Werkzeugverwaltung für Werk 2 Henstedt-Ulzburg (**HU = Henstedt-Ulzburg, nicht Ungarn**).
- FINDUS **ersetzt ValueFacturing (VF) und WinTool**.
- **Ziel:** Ende Januar 2027 läuft der Weg Zoller → FINDUS → Maschine im Pilot auf den DMG-Fräsmaschinen.
- **Langfristig** wird Prodat abgelöst; die FINDUS-Datenbank wird führend.

Kette: Chip (Neosid, ISO 15693, fest an der Aufnahme) → Komplettwerkzeug montieren → am Zoller einmessen → auf die Maschine buchen → Ausbau (andere Maschine / einlagern / zerlegen).

## Feste Regeln (immer einhalten)
- **Benennung:** Komplettwerkzeug = **KPW**, nie „KW“.
- **Datenschutz:**
  - keine Personennamen und keine MA-Nummern in Ontologie und Testdaten
  - Personenfelder nicht übernehmen: Who, MSign, GSign, USign, a2w_ncby, WindowsUser, WinToolUser, Signed, UserIDInserted/Modified, Personennamen in lifsch.l_azutx
  - Es gibt keinen Betriebsrat; die Begründung ist DSGVO/BDSG.
- **Keine IP- oder MAC-Adressen** von Maschinen in Chats oder Projektdateien. FINDUS liest sie selbst auf dem eigenen Server aus Prodat.
- **Keine Artikelbezeichnung und kein Kundenname** in der Test-DB der Aufträge.
- **Prodat:**
  - **Testphase:** nur lesend.
  - **Später** schreibt FINDUS direkt in die Prodat-DB (Entscheidung 11.12.2026).
  - Keine neuen Tabellen in Prodat.
- **Ordner auf dem Rechner** (`claude/ordner-zuordnung.md`):
  - Zugriff je Unterhaltung nur auf den passenden Unterordner, für FINDUS `…\Desktop\Claude\Findus`
  - Standard ist nur Lesen; Schreiben nur auf ausdrücklichen Wunsch und nur in einen Unterordner `Ausgabe`
  - nie löschen
- **IT-Rahmen:** PowerShell-Skripte und USB zum Handy sind gesperrt.

## Wo liegt was (Projekt CNCnow)
| Thema | Datei |
|---|---|
| Server, Start, Importe, Zoller, LSV2, Lagerbelege | `claude/findus/server/README.md`, `server.py` |
| **Neuen Server aufbauen**, Sicherung, Wiederherstellung | `docs/SERVER-AUFBAU.md`, Migrationen `db/migrations/` + `db/migrate.py` |
| Prodat-Lager, Hänel, Inventar (Befund) | `claude/findus/server/prodat_lager_befund.md` |
| Inventur Hänel | `claude/inventur/haenel-hu-inventur.md` |
| Zeiss-Taster (Idee) | `claude/findus/zeiss-taster.md` |
| Begriffe, Regeln, offene Punkte | `claude/ontologie/ONTOLOGIE.md` (Quelle `quelle.py`) |
| Roadmap / Featureliste | Claude-Sheet „FINDUS Roadmap – Featureliste“ (Blätter Übersicht, Features, Maschinen) |
| Prototyp-Oberfläche | Artifact „FINDUS Prototyp“ = `static/index.html` im Server-Paket |
| **Android-App** (Quellcode, Bauen, Stand) | `findus/android/`, Anleitung `findus/android/README.md` |
| **Schaubild** Funktionen, Ablauf, Datenflüsse | `docs/SCHAUBILD.md` → Artifact „FINDUS Schaubild“ |
| Repo, Arbeitsweise, Prüfung | GitHub `JustusKreyenberg/FINDUS`, `README.md`, `.github/workflows/pruefen.yml` |

## Stand je Thema

### 1. Zoller
- **Echtes Format eingebaut** (VF-Schnittstelle, geprüft an Dateien des Hyperion 500, KST 7229).
  - Ist-Daten `EinstellSystemIstDaten`: Laenge1 = Z, **Quer = X als Radius**, Radius, Winkel1/2; mehrere KPW je Datei.
  - Soll-Daten `Data/SettingSheet`.
  - WinTool X1 ist der Ø, FINDUS rechnet um. CES = WinTool-Fokus.
- FINDUS-Messauftrag:
  - eigener Nummernkreis 9xxxxxxx
  - Chip-UID in LongComment/TFK1
- **Offen:**
  - Test am Zoller über `SollDatenTest`/`IstDatenTest`: Spiegelt der Zoller TFK1 zurück? Misst er ohne AdapterId?
  - Parallelbetrieb: `IstDatenProduktiv\Archive` lesend mit `--zoller-ab`
  - Etiketten (VF-Crystal-Report)
  - Zoller Venturion 450 = KST 7202

### 2. Maschinenanbindung
- **iTNC 530 (7035, 7044, 7137): kein OPC UA → LSV2** (Port 19000, ohne Lizenz).
  - `lsv2_test.py` liest TOOL.T und TOOL_P.TCH, nur lesend.
  - **Wartet** auf einen IT-PC mit Netzzugang zur Maschine.
- OPC UA nur für TNC 640/620/TNC7; Siemens 840D sl (7193, 7194, 7232 …) später.
- **T-Nummer = KPW-Nummer** (WinTool-Daten: nahezu 100 % bei Fräsprogrammen). Bestätigung mit einem Heidenhain-.H-Programm steht aus.
- **Übertragung:** FINDUS schreibt, die Maschine holt nicht.
  - Einbau = Chip scannen + QR-Code der Maschine (einer je Maschine)
  - Ausbau = nur Chip
  - Verhalten des Bestückers/Roboters ergibt sich aus dem LSV2-Test.
- Steuerung fehlt in Prodat für 7087, 7093, 7173, 7207, 7223, 7158, 7159, 7221.

### 3. Lager / Prodat / Hänel
- **Grundsatz:**
  - Nur **schneidende Verbrauchswerkzeuge** bekommen Lagerbuchungen; der Bestand ist die Grundlage für die Beschaffung.
  - **Aufnahmen und andere nicht schneidende Teile = Inventar** (Vorbild Prodat `artinventar` / `artinventarausgabe`).
- **Prodat ist heute Master, Hänel Slave.** Ein Lagerabgang in `lifsch` mindert `lag`, schreibt `lagerlog` und schickt selbst `haenel_aktion` → .job an den Lift.
  - **Daher schreibt FINDUS solange keine eigene .job-Datei**, sondern später nur den Lagerabgang in Prodat.
  - Der DB-Benutzer braucht dafür die Gruppe SYS.Lager-Haenel.
- Hänel-Artikelnummer = **`art.ak_nrhl`** (harmonisiert).
- .job-Format:
  - 1. Zeile Kennung in Anführungszeichen
  - je Position `"Nr";"+/-";Menge`
- FINDUS-Lagerbelege (`FINDUS-00001`):
  - bisher nur **vorbereitet**: Hänel-Auftrag und Prodat-Lagerabgang mit KST/ABK/Belegnr.
- **Offen:**
  - `prodat_haenel_nummern.sql` ausführen → `Haenel_Artikelnummern.xlsx` → Inventur über ak_nrhl neu abgleichen
  - Inventar für Aufnahmen bauen
  - lesender Abgleich Prodat → FINDUS

### 4. App / Server
- Python-Server (`server.py`, nur Standardbibliothek + psycopg); SQLite zum Testen, PostgreSQL produktiv. Das PostgreSQL-Schema ist über die Migrationen geprüft; der laufende Server gegen PostgreSQL ist noch ungetestet.
- **Server-Paket komplett im Repo (12.12.2026):**
  - Oberfläche `static/index.html`, `requirements.txt`, `.bat`-Dateien (lesen `.env`)
  - `findus.service` (Zugangsdaten in `/etc/findus/findus.env`), `Caddyfile`, `sicherung.sh`
  - Migrationen `db/migrations/` + `db/migrate.py`; die Prüfung auf GitHub spielt sie bei jedem Push in eine leere PostgreSQL ein
  - Anleitung: `docs/SERVER-AUFBAU.md`
  - Noch nicht im Repo: Lato-Schriften (optional), Logo für LUNA-Export (`export/assets/kreyenberg_logo.png`), `portal/PARAMETER_MAIN_V2.SPF`.
- Android-App mit NFC-Scan, Kaltstart über den Chip funktioniert. **Quellcode im Repo unter `findus/android/`** (12.12.2026). GitHub baut bei jeder Änderung die Debug-APK (Actions → Artifacts → `findus-app-debug`); Android Studio nur noch zum Entwickeln nötig.
- Testbetrieb auf dem Surface im Heim-WLAN/Hotspot (`starten.bat`).
- Fertig bzw. Prototyp:
  - Aufträge aus Prodat (CSV, Werk 2, Filter Bereich/KST)
  - WinTool-Import inkl. Messvorgabe
  - Verbrauchswerkzeuge (1.201) mit Nachbuchen
  - Kennzeichen Standardwerkzeug
  - Ausbau-Ablauf
- **Wartet:** Server-VM im Werk, HTTPS, Anmeldung über AD.
- **Entscheidungen offen:**
  - KPW-Nummernkreis (ab 14082?)
  - Bedeutung WinTool Locked
  - Liste der Standardwerkzeuge

### 5. Ideen (nur festhalten, nicht ungefragt bauen)
- Rüst-UI mit Fotos und Tags
- 3D-Viewer
- Zeichnungen
- Prüfplan/Prüfmittel
- Ticketsystem
- Bildschirm spiegeln
- BDE/PZE-Gerät je Mitarbeiter
- Mehrmaschinenbedienung (DB-Rechnung)
- Arbeitsvorrat je Person
- Standzeitwarnung an den Bediener
- Zeiss-Messprogramme und Messtasterverwaltung

## Startsätze für neue Threads
- „Lies `claude/findus/START.md`, Abschnitt 1. Wir machen mit dem **Zoller** weiter.“
- „Lies `claude/findus/START.md`, Abschnitt 2. **LSV2-Test**: Ich habe die Ergebnisse im Findus-Ordner.“
- „Lies `claude/findus/START.md`, Abschnitt 3. **Lager/Hänel**: Die Hänel-Nummern liegen im Findus-Ordner.“
- „Lies `claude/findus/START.md`, Abschnitt 4. **App/Server**: …“
