# FINDUS-Server aufbauen

Stand 13.12.2026. Diese Anleitung reicht, um FINDUS auf einem neuen Rechner komplett aufzubauen, auch wenn der alte Server ausgefallen ist.

## Was liegt wo

| Was | Wo | Warum dort |
|---|---|---|
| Programm, Oberfläche, Einrichtungsdateien, Datenbank-Schema | GitHub-Repo `JustusKreyenberg/FINDUS` | versioniert, jederzeit wiederherstellbar |
| Zugangsdaten (`findus.env` / `.env`) | Passwort-Manager | gehören nie ins Repo |
| Daten (Werkzeuge, Chips, Buchungen, Messwerte) | PostgreSQL + tägliche Sicherung auf einem Netzlaufwerk | ändern sich ständig, enthalten Betriebsdaten |

Ohne Sicherung lassen sich die Stammdaten aus den Quellen (WinTool, Prodat, Inventur) neu einlesen. Buchungen, Chip-Zuordnungen und Messwerte gibt es dann aber nicht mehr. Die Sicherung ist deshalb Pflicht.

## Was man braucht

- Einen Server mit Ubuntu 24.04 (empfohlen). Windows Server geht auch, siehe unten.
- PostgreSQL 16, Python 3.10 oder neuer, Caddy (HTTPS).
- Einen Namen im Firmennetz, z. B. `findus.firma.local`, den die IT im DNS einträgt.
- Ein Netzlaufwerk für die Sicherung, das auf einem **anderen** Rechner liegt.
- Später für Zoller und Hänel: Zugriff auf deren Austauschordner.

## Aufbau unter Linux

### 1. Pakete

```bash
sudo apt update
sudo apt install postgresql python3 python3-pip git caddy
```

### 2. Datenbank

```bash
sudo -u postgres psql -c "CREATE USER findus PASSWORD 'NEUES-PASSWORT';"
sudo -u postgres psql -c "CREATE DATABASE findus OWNER findus;"
```

Das Passwort sofort im Passwort-Manager ablegen.

### 3. Programm holen

Das Repo ist privat. Für das Herunterladen gibt es zwei Wege:
- **Einfach:** Auf github.com im Repo „Code“ → „Download ZIP“ anklicken, die Datei auf den Server kopieren und entpacken.
- **Für Updates per `git pull`:** Einen Deploy-Key einrichten. Das ist ein Schlüssel, der nur dieses Repo lesen darf (GitHub → Repo → Settings → Deploy keys).

```bash
git clone git@github.com:JustusKreyenberg/FINDUS.git ~/FINDUS      # oder ZIP entpacken
sudo useradd -r -m -d /opt/findus findus
sudo cp -r ~/FINDUS/findus/server/. /opt/findus/
sudo chown -R findus:findus /opt/findus
sudo pip3 install -r /opt/findus/requirements.txt --break-system-packages
```

### 4. Zugangsdaten

```bash
sudo mkdir -p /etc/findus
sudo nano /etc/findus/findus.env       # Inhalt siehe unten
sudo chmod 600 /etc/findus/findus.env
```

```
FINDUS_DB=postgresql://findus:NEUES-PASSWORT@localhost/findus
```

Weitere mögliche Einträge stehen in `.env.example` im Repo.

### 5. Tabellen anlegen

```bash
cd ~/FINDUS
sudo sh -c 'set -a; . /etc/findus/findus.env; python3 db/migrate.py findus'
```

Die Ausgabe zeigt jede Migration mit „eingespielt“. Ein zweiter Aufruf meldet „Datenbank ist auf dem neuesten Stand“.

### 6. Daten übernehmen

**Variante A – Umzug oder Wiederherstellung aus der Sicherung** (der Normalfall):

```bash
sudo sh -c 'set -a; . /etc/findus/findus.env; pg_restore -d "$FINDUS_DB" --no-owner --clean --if-exists /pfad/findus_JJJJ-MM-TT.dump'
```

Danach Schritt 5 noch einmal ausführen, falls die Sicherung älter ist als die letzte Migration.

**Variante B – neu aus den Quellen** (erster Aufbau oder ohne Sicherung). Jede Quelle führt ihre eigenen Sammlungen, die Reihenfolge ist deshalb egal. Nur die Testdaten aus dem Prototyp (ohne `--quelle`) kommen zuerst:

```bash
cd /opt/findus
set -a; . /etc/findus/findus.env; set +a
python3 server.py --import daten.json                         # optional: Testdaten aus dem Prototyp
python3 wintool_import.py /pfad/WinTool wintool.json && python3 server.py --import wintool.json --quelle wintool
python3 auftraege_import.py auftraege.csv auftraege.json && python3 server.py --import auftraege.json --quelle prodat_auftraege
python3 verbrauch_import.py /pfad/Findus verbrauch.json && python3 server.py --import verbrauch.json --quelle verbrauch
python3 server.py --pruefen                                   # Datenqualität: offene Befunde je Regel
```

Mit `--probe` zeigt jeder Import vorher, was er ändern würde. Bricht ein Import ab, weil zu viele Datensätze entfallen würden, ist meist der Export unvollständig. Siehe `findus/server/README.md`, Abschnitt „Importe und Datenqualität“.

Woher die Dateien kommen, steht in `findus/server/README.md`.

### 7. Benutzer anlegen

```bash
sudo sh -c 'set -a; . /etc/findus/findus.env; python3 /opt/findus/server.py --benutzer-anlegen KUERZEL "Name" admin'
```

Das Programm fragt nach dem Passwort. So wird nur der **erste Administrator** angelegt; alle weiteren Benutzer und Rollen verwaltet der Admin danach in der App unter „Benutzer und Rollen“. Rollen siehe `findus/server/README.md`.

### 8. Als Dienst starten

```bash
sudo cp /opt/findus/findus.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now findus
systemctl status findus            # muss "active (running)" zeigen
```

Zoller- und Hänel-Ordner erst nach dem Testbetrieb in `findus.service` eintragen. Die Hinweise dazu stehen in der Datei.

### 9. HTTPS

```bash
sudo cp /opt/findus/Caddyfile /etc/caddy/Caddyfile     # Servernamen anpassen
sudo systemctl reload caddy
```

NFC und Kamera funktionieren auf den Handys nur über `https://`. Mit `tls internal` muss das Caddy-Stammzertifikat einmal auf jedem Gerät installiert werden, die Hinweise stehen im `Caddyfile`. Hat die IT ein eigenes Zertifikat, wird das stattdessen eingetragen.

### 10. Tägliche Sicherung

```bash
sudo chmod 750 /opt/findus/sicherung.sh
sudo crontab -e
# Zeile ergänzen:
30 2 * * *  ZIEL=/mnt/sicherung/findus /opt/findus/sicherung.sh
```

Einmal von Hand starten und prüfen, ob die Datei auf dem Netzlaufwerk ankommt. Mindestens einmal im Quartal eine Wiederherstellung auf einem Testrechner üben (Variante A).

### 11. Selbst aktualisieren (empfohlen)

Der Server holt neue Versionen selbst von GitHub, sobald sie auf `main` angekommen sind. Auf `main` kommt nur, was die Prüfung auf GitHub bestanden hat. Ein Pull oder Kopieren von Hand ist dann nicht mehr nötig.

**Einmalig einrichten:**

```bash
# Schlüssel, der nur dieses Repo lesen darf
sudo ssh-keygen -t ed25519 -N "" -C "findus-server lesen" -f /root/.ssh/findus_deploy
sudo cat /root/.ssh/findus_deploy.pub
```

Den angezeigten Schlüssel auf GitHub eintragen: Repo → Settings → Deploy keys → Add deploy key, Titel „FINDUS-Server“, **„Allow write access“ nicht anhaken**.

```bash
sudo GIT_SSH_COMMAND="ssh -i /root/.ssh/findus_deploy -o IdentitiesOnly=yes" \
     git clone --bare git@github.com:JustusKreyenberg/FINDUS.git /opt/findus-repo
sudo git -C /opt/findus-repo config core.sshCommand "ssh -i /root/.ssh/findus_deploy -o IdentitiesOnly=yes"
sudo chmod 750 /opt/findus/aktualisieren.sh
sudo /opt/findus/aktualisieren.sh --pruefen          # zeigt, was käme – ändert nichts
sudo /opt/findus/aktualisieren.sh                    # erster Lauf: spielt den aktuellen Stand ein
sudo cp /opt/findus/findus-update.service /opt/findus/findus-update.timer /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable --now findus-update.timer
```

**Was bei jedem Lauf passiert (alle 15 Minuten):**

1. Neuen Stand von `main` holen. Gibt es nichts Neues, passiert nichts.
2. Haben sich nur Dokumente, Ontologie oder App-Quellen geändert, wird nichts neu gestartet.
3. Ändern sich Migrationen, läuft vorher `sicherung.sh`. Schlägt die Sicherung fehl, wird nichts eingespielt.
4. Programmdateien aus `findus/server/` nach `/opt/findus` kopieren. Daten und Laufzeitdateien (`app/`, `findus.db`, `.env`) bleiben unberührt, gelöscht wird nichts.
5. Python-Pakete nur, wenn sich `requirements.txt` geändert hat. Danach `db/migrate.py findus`.
6. Dienst neu starten (FINDUS ist dabei wenige Sekunden nicht erreichbar) und prüfen, ob die Startseite antwortet.
7. Antwortet sie nicht, wird der vorige Stand wieder eingespielt und der Lauf als Fehler gemeldet.

Der eingespielte Stand steht in `/opt/findus/STAND`. Wird `main` jemals umgeschrieben (statt nur ergänzt), spielt das Skript nichts ein und meldet einen Fehler.

**Nachsehen und eingreifen:**

```bash
systemctl list-timers findus-update.timer       # wann kommt der nächste Lauf
journalctl -u findus-update -n 50               # Meldungen der letzten Läufe
cat /var/lib/findus-update/verlauf.log          # Verlauf aller Einspielungen
sudo /opt/findus/aktualisieren.sh --stand       # was läuft gerade
sudo /opt/findus/aktualisieren.sh --zurueck     # vorigen Stand wieder einspielen …
sudo systemctl disable --now findus-update.timer   # … und den Timer anhalten, bis der Fehler behoben ist
```

**Zeitpunkt:** Im Testbetrieb alle 15 Minuten. **Für den Live-Betrieb** (Entscheidung 14.12.2026) in `/etc/systemd/system/findus-update.timer` `OnCalendar=*-*-* 03:00` und `Persistent=false` setzen, dann `sudo systemctl daemon-reload && sudo systemctl restart findus-update.timer`. `Persistent=false` verhindert, dass ein Server, der um 03:00 aus war, das Update beim Hochfahren mitten in der Schicht nachholt. Die Sicherung um 02:30 läuft vorher. Wer ein Update sofort braucht, startet `sudo /opt/findus/aktualisieren.sh` von Hand.

**Wichtig für Entwickler:** Migrationen dürfen nur ergänzen (neue Tabellen, neue Spalten). Beim Zurückrollen bleibt die Datenbank auf dem neuen Stand, der alte Programmstand muss damit weiterlaufen. **Ausnahme Umbau-Migration** (Dateiname enthält `_umbau_`, z. B. `0009_umbau_feldnamen.sql`): Scheitert das Einspielen danach, hält das Skript den Dienst an, spielt die Sicherung von unmittelbar vor der Migration zurück (`db/sicherung_einspielen.py`, nur Schema `findus`) und erst dann den alten Programmstand. Daten, die zwischen Migration und Fehler geschrieben wurden (Sekunden), gehen dabei verloren.

## Prüfliste nach dem Aufbau

- [ ] `https://findus.firma.local` zeigt die Anmeldung, das Schloss im Browser ist geschlossen.
- [ ] Anmelden mit dem neuen Benutzer klappt.
- [ ] Auf dem Handy: Adresse unter ⚙ eintragen, anmelden, einen Chip scannen.
- [ ] `python3 db/migrate.py findus --status` zeigt nur ✓.
- [ ] `python3 server.py --pruefen` läuft durch; Fehler (DQ01, DQ04, DQ05, DQ19) sind geklärt.
- [ ] Die Sicherungsdatei liegt auf dem Netzlaufwerk.
- [ ] Nach einem Neustart des Servers läuft FINDUS von selbst wieder (`sudo reboot`, danach Adresse aufrufen).
- [ ] `systemctl list-timers findus-update.timer` zeigt den nächsten Lauf, `aktualisieren.sh --stand` den eingespielten Stand.
- [ ] Beim Wechsel in den Live-Betrieb: Timer auf täglich 03:00 umgestellt (Schritt 11).

## Auf eine neue Version aktualisieren

Mit Schritt 11 macht der Server das selbst. Von Hand (ohne Schritt 11, oder um sofort zu aktualisieren: `sudo /opt/findus/aktualisieren.sh`):

```bash
cd ~/FINDUS && git pull                                   # oder neues ZIP entpacken
sudo /opt/findus/sicherung.sh                             # vorher sichern
sudo cp -r ~/FINDUS/findus/server/. /opt/findus/ && sudo chown -R findus:findus /opt/findus
sudo pip3 install -r /opt/findus/requirements.txt --break-system-packages
sudo sh -c 'set -a; . /etc/findus/findus.env; python3 db/migrate.py findus'
sudo systemctl restart findus
```

## Windows (Testserver oder Windows Server)

Eigene Anleitung: **`docs/WINDOWS-TESTSERVER.md`**. Kurz:
- Python, PostgreSQL und Git installieren, dann das Repo nach `C:\FINDUS` klonen (Deploy-Key).
- Drei Doppelklicks in `findus\server\windows\`: Pakete, PostgreSQL (Datenbank, `.env`, Migrationen, erster Admin), Dienst.
- Dienst, tägliche Sicherung und Aktualisieren von GitHub laufen über die Aufgabenplanung. Die Logik steckt in `windows_betrieb.py`, ohne PowerShell und ohne Zusatzprogramme.
- `selbsttest.bat` prüft den Server gegen eine Testdatenbank in PostgreSQL.

## Testbetrieb auf einem Windows-Laptop (ohne Server)

Ordner `findus/server` auf den Laptop kopieren, z. B. nach `C:\FINDUS`. Dann:
1. `einrichten.bat` doppelklicken.
2. `starten.bat` doppelklicken.

Die Daten liegen dann in `findus.db`. Eine PostgreSQL wird nicht gebraucht. Mehr dazu in `findus/server/README.md`.

## Noch offen

- **Schrift Lato:** Die Oberfläche lädt `Lato-Regular.ttf`, `Lato-Bold.ttf` und `Lato-Black.ttf` aus `static/`. Fehlen sie, nimmt der Browser eine Ersatzschrift und alles funktioniert trotzdem. Die Dateien gibt es kostenlos bei Google Fonts (Open Font License).
- **Zoller- und Hänel-Ordner:** Die Pfade legt die IT fest. Danach werden sie in `findus.service` eingetragen.
- **Anmeldung über Active Directory / Entra ID:** geplant, noch nicht gebaut.
