#!/bin/sh
# FINDUS – tägliche Datensicherung der PostgreSQL-Datenbank (Linux)
#
#   sudo cp sicherung.sh /opt/findus/ && sudo chmod 750 /opt/findus/sicherung.sh
#   sudo crontab -e   →   30 2 * * *  /opt/findus/sicherung.sh
#
# Zugangsdaten kommen aus /etc/findus/findus.env (FINDUS_DB=postgresql://…), nie aus dieser Datei.
# ZIEL sollte ein anderer Rechner sein (Netzlaufwerk), sonst hilft die Sicherung bei einem Plattenschaden nicht.
#
# Wiederherstellen auf einem neuen Server (leere Datenbank findus, Eigentümer findus):
#   pg_restore -d "$FINDUS_DB" --no-owner /pfad/findus_JJJJ-MM-TT.dump
set -eu
ZIEL="${ZIEL:-/mnt/sicherung/findus}"
TAGE="${TAGE:-30}"                       # so viele Tage aufheben

set -a; . /etc/findus/findus.env; set +a
mkdir -p "$ZIEL"
DATEI="$ZIEL/findus_$(date +%F).dump"
pg_dump --format=custom --file="$DATEI.tmp" "$FINDUS_DB"
mv "$DATEI.tmp" "$DATEI"
find "$ZIEL" -name 'findus_*.dump' -mtime +"$TAGE" -exec rm -f {} \;
echo "Sicherung: $DATEI ($(du -h "$DATEI" | cut -f1))"
