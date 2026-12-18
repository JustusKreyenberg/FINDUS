# FINDUS auf einem Windows-PC als Testserver

Stand 14.12.2026. Für einen leeren Windows-PC (Windows 10/11 oder Windows Server) mit Admin-Rechten und Internetzugang.
Danach läuft FINDUS mit eigener PostgreSQL dauerhaft, startet mit Windows, sichert sich täglich und holt neue Stände selbst von GitHub, bis die Server-VM im Werk kommt.

Alles läuft über `.bat`-Dateien und Python, **ohne PowerShell**. Die Logik steckt in `findus/server/windows_betrieb.py`.

## Überblick

| Was | Wo auf dem PC |
|---|---|
| Programm (Klon des GitHub-Repos) | `C:\FINDUS` – der Server läuft aus `C:\FINDUS\findus\server` |
| Doppelklick-Starter | `C:\FINDUS\findus\server\windows\` |
| Zugangsdaten | `C:\FINDUS\findus\server\.env` (nicht im Repo, nur Admins dürfen sie lesen) |
| Daten | PostgreSQL, Datenbank `findus` (Testdatenbank `findus_test` für den Selbsttest) |
| Meldungen | `C:\FINDUS\findus\server\logs\` (`server.log`, `dienst.log`, `aktualisieren.log`, `sicherung.log`) |
| Sicherungen | `FINDUS_SICHERUNG` in der `.env`, Standard `C:\FINDUS-Sicherung`, besser ein Netzlaufwerk |
| Importe | `C:\FINDUS-Daten\eingang\…` → `archiv\` bzw. `fehler\` (`FINDUS_DATEN`) |
| Rüstfotos | `C:\FINDUS-Daten\fotos` (`FINDUS_FOTO_DIR`), die Sicherung kopiert neue Fotos nach `FINDUS_SICHERUNG\fotos` |
| Dauerbetrieb | Aufgabenplanung, Ordner „FINDUS“: Server, Sicherung, Aktualisieren, Import |

## 1. Programme installieren (einmal, als Administrator)

Nur von den offiziellen Seiten laden:

1. **Python** (3.10 oder neuer) von python.org.
   - Den klassischen **„Windows installer (64-bit)“** nehmen, nicht den „Python install manager“, denn der installiert nur für den eigenen Benutzer.
   - Im Installer „Use admin privileges when installing py.exe“ und **„Add python.exe to PATH“** anhaken.
   - Dann „Customize installation“ wählen und **„Install Python for all users“** anhaken. Das ist nötig, weil FINDUS später als Systemdienst läuft.
2. **PostgreSQL** (16 oder neuer) von postgresql.org → Download → Windows (Installer von EDB).
   - Das Passwort für den Benutzer `postgres` sofort im Passwort-Manager ablegen. Port 5432 lassen. Stack Builder wird nicht gebraucht.
3. **Git für Windows** von git-scm.com. Abweichend von den Voreinstellungen (Erfahrung 14.12.2026):
   - Editor: Notepad
   - `git pull`: „Fast-forward only“
   - Zeilenenden: „Checkout as-is, commit Unix-style“, damit die Prüfsummen der Migrationen gleich bleiben
   - Credential helper: „None“, weil der Server nur über SSH holt
   - Alles andere lassen.
4. Danach `where python` in einem neuen cmd-Fenster: Es muss `C:\Program Files\Python3xx\python.exe` erscheinen. Steht dort `…\WindowsApps\python.exe`: Einstellungen → Apps → Erweiterte App-Einstellungen → App-Ausführungsaliase → `python.exe` und `python3.exe` aus.

Danach ein **neues** Eingabeaufforderungs-Fenster öffnen (cmd, „Als Administrator ausführen“). Erst dann kennt es Python und Git.

## 2. Programm von GitHub holen

Das Repo ist privat. Der PC bekommt einen eigenen Schlüssel, der nur dieses Repo **lesen** darf (Deploy-Key):

```bat
mkdir C:\ProgramData\FINDUS
ssh-keygen -t ed25519 -N "" -C "findus-testserver lesen" -f C:\ProgramData\FINDUS\findus_deploy
icacls C:\ProgramData\FINDUS\findus_deploy /inheritance:r /grant:r *S-1-5-18:F *S-1-5-32-544:F
type C:\ProgramData\FINDUS\findus_deploy.pub
```

Die angezeigte Zeile auf GitHub eintragen: Repo → Settings → Deploy keys → Add deploy key, Titel „FINDUS-Testserver Windows“. **„Allow write access“ nicht anhaken.** Danach klonen:

```bat
git clone -c core.sshCommand="ssh -i C:/ProgramData/FINDUS/findus_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new" git@github.com:JustusKreyenberg/FINDUS.git C:\FINDUS
```

## 3. Einrichten: drei Doppelklicks

Im Ordner `C:\FINDUS\findus\server\windows\` jeweils mit **Rechtsklick → Als Administrator ausführen**:

| Schritt | Datei | Was passiert |
|---|---|---|
| 1 | `1_pakete_installieren.bat` | Python-Pakete (psycopg, openpyxl, pyLSV2) für alle Benutzer, mit Prüfung, ob der Dienst sie sieht |
| 2 | `2_postgres_einrichten.bat` | fragt das `postgres`-Passwort ab und legt den Benutzer `findus` mit zufälligem Passwort an, dazu die Datenbanken `findus` und `findus_test`. Zugangsdaten → `.env`, Migrationen einspielen, ersten Administrator für FINDUS anlegen (Kürzel, Name, Passwort). **Danach den Inhalt der `.env` in den Passwort-Manager.** |
| – | `selbsttest.bat` | prüft den Server gegen `findus_test`: muss mit **„11 von 11 Prüfungen bestanden“** enden. Zeilen mit ✗ bitte an Claude geben (sie enthalten keine Zugangsdaten). |
| 3 | `3_dienst_einrichten.bat` | Aufgabenplanung, Firewall, Rechte. Danach startet FINDUS sofort. |

Was Schritt 3 im Einzelnen einrichtet:
- **Aufgabe „FINDUS\Server“:** startet bei jedem Hochfahren als SYSTEM, ohne Anmeldung und ohne Zeitgrenze. Ein Wächter startet `server.py` neu, wenn er abstürzt.
- **Aufgabe „FINDUS\Sicherung“:** täglich um 02:30 ein `pg_dump`. Aufbewahrt werden 30 Tage.
- **Aufgabe „FINDUS\Aktualisieren“:** alle 15 Minuten den Stand von GitHub `main` prüfen. Wer das nicht will: `python windows_betrieb.py dienst-einrichten --ohne-aktualisieren`.
- **Firewall:** Port 8080 eingehend, nur Domäne und privates Netz.
- **Rechte:**
  - `C:\FINDUS` dürfen nur noch SYSTEM und Administratoren ändern. Sonst könnte jeder Benutzer des PCs Code einschleusen, der als SYSTEM läuft.
  - Die `.env` können nur noch SYSTEM und Administratoren lesen.

Prüfen: Browser auf dem PC → `http://localhost:8080`, anmelden. `status.bat` zeigt alles auf einen Blick.

## 4. Daten übernehmen

### Automatisch über den Eingangsordner (WinTool, Prodat-Aufträge)

Solange es keine Live-Verbindung zu WinTool und Prodat gibt, legst du die Exporte nur in einen Ordner. Die Aufgabe „FINDUS\Import“ sieht alle 15 Minuten nach.

| Ordner | Was hinein |
|---|---|
| `C:\FINDUS-Daten\eingang\wintool\` | alle CSV-Dateien des WinTool-Exports (Excel/Power Query): `Tools.csv`, `ToolParts.csv`, `Parts.csv`, `Machines.csv`, `Classes.csv`, `Masks.csv`, `CAMs.csv`, `CAMtools.csv`, `NCMachines.csv`, `ToolLists.csv`, `ToolList.csv` |
| `C:\FINDUS-Daten\eingang\auftraege\` | die CSV aus Grafana (`prodat_auftraege.sql`) |

Am einfachsten stellst du den Export in Excel/Power Query bzw. in Grafana direkt auf diese Ordner ein. Dann geht es so weiter:
- Importiert wird erst, wenn die Dateien seit einer Minute nicht mehr geändert wurden. Bei WinTool müssen außerdem alle elf Dateien da sein. Ein Export, der gerade noch schreibt, wird also nicht halb übernommen.
- Danach liegen die Dateien in `C:\FINDUS-Daten\archiv\<Datum_Uhrzeit>\…`, zusammen mit der erzeugten JSON-Datei.
- Ging etwas schief, liegen sie in `C:\FINDUS-Daten\fehler\<Datum_Uhrzeit>\…`:
  - Spalten fehlen
  - der Export ist abgeschnitten (mehr als 20 % der Datensätze würden entfallen)
- Ergebnis jedes Laufs in `logs\import.log` und in `status.bat`, zum Beispiel: „neu 12, geändert 3, entfallen 0“. Danach läuft die Prüfung der Datenqualität.
- Sofort statt in 15 Minuten: `windows\importieren.bat`.
- Ist kein Export da, kostet der Lauf praktisch nichts. Unveränderte Datensätze werden nicht neu geschrieben.
- Die Aufgabe legt sich beim nächsten Aktualisieren von selbst an. Abschalten: `FINDUS_IMPORT_TAKT=0` in der `.env`. Anderer Ordner: `FINDUS_DATEN=…`.
- **Schneller für die Testphase:** In der `.env` `FINDUS_IMPORT_TAKT=1` (jede Minute, kürzer erlaubt die Aufgabenplanung nicht) und `FINDUS_IMPORT_RUHE=20` (Datei nach 20 s statt 60 s übernehmen). Das Aktualisieren übernimmt den neuen Takt bei seinem nächsten Lauf selbst. Ein Export ist dann nach spätestens 1–2 Minuten in FINDUS.

### Eingangsordner auf einem Netzlaufwerk der Firma

So kann man die Exporte vom eigenen Arbeits-PC aus direkt hineinlegen, ganz ohne Kopieren:
1. Auf der Freigabe einen Ordner anlegen, z. B. `\\server\freigabe\findus-daten`.
2. **Rechte:** Die Aufgabe „FINDUS\Import“ läuft als SYSTEM und meldet sich im Netz als **Computerkonto des Test-PCs** an (`<PC-Name>$`). Dieses Konto braucht „Ändern“ auf dem Ordner, du selbst ebenfalls. Das richtet die IT ein. Voraussetzung: Der PC ist Mitglied der Firmendomäne (`systeminfo | findstr /i Domäne`).
3. In der `.env` eintragen: `FINDUS_DATEN=\\server\freigabe\findus-daten`. Immer den UNC-Pfad, keinen Laufwerksbuchstaben, denn SYSTEM kennt keine verbundenen Laufwerke.
4. Nach dem nächsten Lauf (≤ 15 min) zeigt `status.bat` → `import.log`, ob es klappt. „nicht erreichbar als SYSTEM“ heißt: Es fehlen die Rechte des Computerkontos.

Dasselbe gilt für das Sicherungsziel (`FINDUS_SICHERUNG`) und später die Zoller-Ordner.

### Von Hand (Verbrauchswerkzeuge, Testdaten)

Diese Dateien ändern sich selten, deshalb geht es hier weiter per Doppelklick in `C:\FINDUS\findus\server`, mit **Rechtsklick → Als Administrator**:
- `verbrauch_laden.bat` (Findus-Ordner mit `Inventur` und `WinTool` draufziehen)
- Testdaten aus dem Prototyp (optional): Reporting → „Daten kopieren“, dann `python server.py --import daten.json`

Die alten `wintool_laden.bat` und `auftraege_laden.bat` funktionieren weiterhin. Jeder Import läuft als Abgleich mit Protokoll (`findus/server/README.md`, „Importe und Datenqualität“).

## 5. Handys

- Der PC muss im selben Netz erreichbar sein wie die Handys (Firmen-WLAN). In der App unter ⚙ `http://<IP-des-PCs>:8080` eintragen. `ipconfig` zeigt die IP. Die App erlaubt `http://` nur für private Adressen.
- Mit `http://` läuft die App wie im Testbetrieb auf dem Surface. NFC und Kamera **im Browser** brauchen `https://`. Für den Pilot kommt dafür Caddy dazu (siehe `docs/SERVER-AUFBAU.md`, HTTPS). Auf Windows: `caddy.exe` mit dem `Caddyfile` als weitere Aufgabe. Wird eingerichtet, sobald die Handys den PC erreichen.

## 6. Lesender Zugang zu Prodat

FINDUS braucht für die Aufträge (heute per CSV, bald direkt) einen **eigenen Datenbankbenutzer auf Prodat, nur lesend**. Das richtet die IT ein:

1. Der IT `findus/server/prodat_lesezugang.sql` geben. Darin stehen:
   - der Benutzer `findus_lesen`, nur lesend, mit Zeitgrenze je Abfrage
   - Leserechte auf genau die Tabellen, die FINDUS braucht, nicht auf ganz Prodat (Datenschutz)
   - die Zeile für `pg_hba.conf`, die nur diesen PC zulässt
   - die Freigabe von Port 5432 in der Firewall
2. In `C:\FINDUS\findus\server\.env` eintragen:
   `PRODAT_DSN=postgresql://findus_lesen:PASSWORT@<Prodat-Server>/<Datenbank>`
3. `windows\prodat_test.bat` muss zeigen:
   - „nur lesend: on“
   - bei jeder Tabelle „lesen ok“, nirgends „SCHREIBRECHT“
   - die Anzahl offener Arbeitsgänge

Damit ist der Weg frei für Datenqualität Teil 2: Aufträge direkt aus Prodat statt über eine CSV.

## Betrieb

| Aufgabe | So geht's |
|---|---|
| Läuft alles? | `windows\status.bat` |
| Neustart | `windows\neustart.bat` |
| Sofort aktualisieren | `windows\aktualisieren.bat` (zeigt erst, was käme) |
| Sicherung jetzt | `windows\sicherung.bat` |
| Import jetzt | `windows\importieren.bat` (sonst alle 15 min aus `C:\FINDUS-Daten\eingang`) |
| Nachtlauf jetzt | `windows\nachtlauf.bat` (sonst täglich 03:40, Bericht in `C:\FINDUS-Daten\nachtlauf\`) |
| Anhalten / Starten | `windows\stopp.bat` / `windows\start.bat` |
| Server-Meldungen | `logs\server.log` (wird ab 10 MB gewechselt, 5 Stände) |

**Muss ich bei neuen Ständen etwas tun?** Normalerweise nicht. Pakete, Datenbank-Änderungen, Neustart und neue Aufgaben (z. B. „FINDUS\Import“) kommen von selbst. Von Hand nur, wenn eine Änderung es ausdrücklich sagt, etwa ein neuer Eintrag in der `.env`.

**Aktualisieren** arbeitet wie auf Linux (`aktualisieren.sh`):
1. Es kommt nur, was die Prüfung auf GitHub bestanden hat und auf `main` liegt.
2. Ändern sich Migrationen, wird vorher gesichert. Scheitert die Sicherung, wird nichts eingespielt.
3. Danach werden Pakete installiert (falls nötig), migriert und der Server neu gestartet. Dabei ist FINDUS wenige Sekunden weg.
4. Antwortet der Server danach nicht, wird der alte Stand wieder eingespielt und der neue gesperrt, bis ein neuerer auf `main` kommt.
5. Haben sich nur Dokumente geändert, gibt es keinen Neustart.

`.env`, `logs`, App-Stände und Daten bleiben bei jedem Update unberührt.

**Wiederherstellen aus einer Sicherung:**

```bat
cd C:\FINDUS\findus\server
windows\stopp.bat
"C:\Program Files\PostgreSQL\<Version>\bin\pg_restore" --no-owner --clean --if-exists -d "<FINDUS_DB aus der .env>" C:\FINDUS-Sicherung\findus_JJJJ-MM-TT_HHMM.dump
windows\start.bat
```

Mindestens einmal ausprobieren, solange es noch Testdaten sind.

**Nachtlauf** (Aufgabe „FINDUS\Nachtlauf“, legt das Aktualisieren selbst an): prüft jede Nacht mit den echten Daten, was GitHub nicht sehen darf.
1. Probe-Import der neuesten WinTool- und Auftrags-Lieferung aus dem Archiv – schreibt nichts. Abgebrochen oder abgelehnte Datensätze = Alarm.
2. Datenqualität über die ganze Datenbank, verglichen mit der Vornacht. Alarm bei deutlich mehr Befunden (≥ 20 % und ≥ 10) oder einer neuen Fehler-Regel.
3. Selbsttest gegen `findus_test`.
4. Datenschutz-Prüfung des Repo-Klons mit einer **Sperrliste**: eine Textdatei nur auf diesem PC (z. B. `C:\FINDUS-Daten\sperrliste.txt`, nie ins Repo), eine Zeile je Begriff – Personennamen, Kundennamen, Artikelbezeichnungen. Pfad in der `.env` als `FINDUS_SPERRLISTE`. Der Bericht nennt nur Datei und Zeile, nie den Begriff.

Ergebnis: `C:\FINDUS-Daten\nachtlauf\JJJJ-MM-TT.txt`, Kurzfassung in `logs\nachtlauf.log` und bei `status`. Bei Alarm geht eine Nachricht an `FINDUS_NACHT_URL` (sonst `FINDUS_PUSH_URL`), z. B. einen Teams-Workflow. Uhrzeit ändern: `FINDUS_NACHTLAUF_UM=04:15`, abschalten: `FINDUS_NACHTLAUF_UM=aus`.

## Störungen

| Meldung | Ursache und Abhilfe |
|---|---|
| `python … windows_betrieb.py: [Errno 13] Permission denied`, `localhost:8080` nicht erreichbar, keine Logdateien | Fehler in `3_dienst_einrichten.bat` bis 14.12.2026: Den Dateien in `C:\FINDUS` wurden alle Rechte entzogen. Abhilfe im Admin-cmd: `icacls C:\FINDUS /reset /T /C /Q`, danach `cd /d C:\FINDUS\findus\server` und `python windows_betrieb.py dienst-einrichten`. Das setzt die Rechte jetzt richtig, nur an der Wurzel. |
| `logs\server.log`: `No module named 'psycopg'`, Server startet nicht | Die Pakete liegen nur im eigenen Benutzerprofil, der Dienst (SYSTEM) sieht sie nicht. Im Admin-cmd in `C:\FINDUS\findus\server`: `python windows_betrieb.py pakete`. Seit 14.12.2026 prüft `3_dienst_einrichten` das vorher, `status` meldet es. |
| `logs\import.log`: „Datenordner … nicht erreichbar als NAME$ … Zugriff verweigert '…\eingang\ruestblaetter'“ | Der Datenordner liegt auf einer Freigabe (`FINDUS_DATEN=\\server\…`) und der Import läuft als SYSTEM = Computerkonto `NAME$`. Das darf dort keinen neuen Ordner anlegen. Abhilfe: Ordner von Hand anlegen (als Benutzer mit Rechten) **oder** die IT gibt `NAME$` Ändern-Rechte auf die Freigabe **oder** `FINDUS_DATEN` auf einen lokalen Ordner stellen. Seit 18.12.2026 hält ein gesperrter Unterordner die anderen Quellen nicht mehr auf. |
| `logs\aktualisieren.log`: `UnicodeEncodeError … '\u2713'` und „alter Stand … wieder eingespielt“ | Fehler bis 14.12.2026: `migrate.py` brach im Hintergrund am Zeichen ✓ ab, bevor es etwas änderte. Behoben in `migrate.py` und `windows_betrieb.py` (UTF-8 für alle Kind-Prozesse). Der PC holt die Korrektur selbst, weil jeder neue Stand auf `main` die Sperre aufhebt. |
| `status.bat` schließt sich sofort | Im Admin-cmd `cd /d C:\FINDUS\findus\server` und `python windows_betrieb.py status` eingeben, dann bleibt die Meldung stehen. |
| Titelleiste „Auswählen“, nichts passiert | Ins Fenster geklickt: Windows hält das Programm an. Esc drücken. |
| `where python` zeigt `AppData\…` | Python ist nur für einen Benutzer installiert. Klassischen Installer nehmen, „for all users“ (Schritt 1). |

## Noch offen

- **TEMPORÄR – vor dem Pilot zurückstellen** (Stand 14.12.2026): Der Test-PC läuft in der Testphase im 1-Minuten-Takt:
  - Aktualisieren: `dienst-einrichten --takt 1`
  - Import: `FINDUS_IMPORT_TAKT=1` und `FINDUS_IMPORT_RUHE=20` in der `.env`

  Zurück: `python windows_betrieb.py dienst-einrichten --takt 15` (Live-Betrieb: täglich 03:00, siehe `docs/SERVER-AUFBAU.md`) und die beiden `.env`-Zeilen löschen.

- **Sicherungsziel:** Ein Netzlaufwerk auf einem anderen Rechner als `FINDUS_SICHERUNG` eintragen. Die Aufgabe läuft als SYSTEM. Deshalb einen UNC-Pfad (`\\server\freigabe\findus`) nehmen, kein Laufwerksbuchstabe. Das Computerkonto des PCs braucht dort Schreibrecht.
- **HTTPS (Caddy)**, sobald die Handys den PC erreichen.
- **Nachtlauf:** Sperrliste anlegen und `FINDUS_SPERRLISTE` sowie `FINDUS_NACHT_URL` in der `.env` setzen (16.12.2026).
- **Zoller-Ordner:** `FINDUS_ZOLLER_EIN` / `FINDUS_ZOLLER_AUS` in der `.env`, ebenfalls als UNC-Pfade. Das Computerkonto braucht Lesezugriff auf die Zoller-Freigaben.
