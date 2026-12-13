# FINDUS-Server aufbauen

Stand 12.12.2026. Diese Anleitung reicht, um FINDUS auf einem neuen Rechner komplett aufzubauen, auch wenn der alte Server ausgefallen ist.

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

## Prüfliste nach dem Aufbau

- [ ] `https://findus.firma.local` zeigt die Anmeldung, das Schloss im Browser ist geschlossen.
- [ ] Anmelden mit dem neuen Benutzer klappt.
- [ ] Auf dem Handy: Adresse unter ⚙ eintragen, anmelden, einen Chip scannen.
- [ ] `python3 db/migrate.py findus --status` zeigt nur ✓.
- [ ] `python3 server.py --pruefen` läuft durch; Fehler (DQ01, DQ04, DQ05, DQ19) sind geklärt.
- [ ] Die Sicherungsdatei liegt auf dem Netzlaufwerk.
- [ ] Nach einem Neustart des Servers läuft FINDUS von selbst wieder (`sudo reboot`, danach Adresse aufrufen).

## Auf eine neue Version aktualisieren

```bash
cd ~/FINDUS && git pull                                   # oder neues ZIP entpacken
sudo /opt/findus/sicherung.sh                             # vorher sichern
sudo cp -r ~/FINDUS/findus/server/. /opt/findus/ && sudo chown -R findus:findus /opt/findus
sudo pip3 install -r /opt/findus/requirements.txt --break-system-packages
sudo sh -c 'set -a; . /etc/findus/findus.env; python3 db/migrate.py findus'
sudo systemctl restart findus
```

## Windows Server

- Python und PostgreSQL für Windows installieren, Schritte 2, 5 und 7 wie oben, `psql` liegt in `C:\Program Files\PostgreSQL\16\bin`.
- Die Zugangsdaten stehen in `.env` neben `server.py`. Die `.bat`-Dateien lesen sie selbst ein.
- Als Dienst mit NSSM: `nssm install FINDUS python C:\FINDUS\server.py`. HTTPS über IIS (URL Rewrite + ARR) auf `127.0.0.1:8080`.
- Sicherung per Aufgabenplanung mit `pg_dump --format=custom`. PowerShell ist gesperrt, deshalb als `.bat`.

## Testbetrieb auf einem Windows-Laptop (ohne Server)

Ordner `findus/server` auf den Laptop kopieren, z. B. nach `C:\FINDUS`. Dann:
1. `einrichten.bat` doppelklicken.
2. `starten.bat` doppelklicken.

Die Daten liegen dann in `findus.db`. Eine PostgreSQL wird nicht gebraucht. Mehr dazu in `findus/server/README.md`.

## Noch offen

- **Schrift Lato:** Die Oberfläche lädt `Lato-Regular.ttf`, `Lato-Bold.ttf` und `Lato-Black.ttf` aus `static/`. Fehlen sie, nimmt der Browser eine Ersatzschrift und alles funktioniert trotzdem. Die Dateien gibt es kostenlos bei Google Fonts (Open Font License).
- **Zoller- und Hänel-Ordner:** Die Pfade legt die IT fest. Danach werden sie in `findus.service` eingetragen.
- **Anmeldung über Active Directory / Entra ID:** geplant, noch nicht gebaut.
