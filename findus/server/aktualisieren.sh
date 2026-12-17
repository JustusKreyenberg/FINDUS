#!/usr/bin/env bash
# FINDUS – Server holt sich neue Versionen selbst von GitHub (Linux, läuft als root über findus-update.timer)
#
#   sudo /opt/findus/aktualisieren.sh              neuen Stand von main holen und einspielen (falls vorhanden)
#   sudo /opt/findus/aktualisieren.sh --pruefen    nur anzeigen, was käme – nichts ändern
#   sudo /opt/findus/aktualisieren.sh --stand      eingespielten Stand anzeigen
#   sudo /opt/findus/aktualisieren.sh --zurueck    vorherigen Stand wieder einspielen (danach Timer anhalten!)
#
# Ablauf bei einem neuen Stand auf main:
#   1. Nur vorwärts: Der neue Stand muss auf dem eingespielten aufbauen (kein umgeschriebenes main).
#   2. Ändern sich Migrationen, läuft vorher sicherung.sh (pg_dump).
#   3. Programmdateien aus findus/server/ nach /opt/findus kopieren. Daten und Laufzeitdateien
#      (app/, findus.db, .env …) bleiben unberührt, es wird nichts gelöscht.
#   4. Python-Pakete nur, wenn sich requirements.txt geändert hat.
#   5. db/migrate.py findus (nur mit FINDUS_DB = PostgreSQL).
#   6. Dienst neu starten und prüfen, ob die Startseite antwortet.
#   7. Antwortet sie nicht: alten Stand wieder einspielen, neu starten, mit Fehler beenden.
#      Migrationen werden dabei NICHT zurückgenommen – sie dürfen deshalb nur ergänzen (neue Tabellen/Spalten).
#      Ausnahme Umbau-Migration (Dateiname enthält _umbau_, benennt z. B. Spalten um): Dann wird zusätzlich die Sicherung
#      aus Schritt 2 zurückgespielt (db/sicherung_einspielen.py), damit der alte Programmstand zur Datenbank passt.
#
# Auf main kommt nur, was die Prüfung auf GitHub bestanden hat; dieses Skript holt nichts anderes.
# Meldungen: journalctl -u findus-update   Verlauf: /var/lib/findus-update/verlauf.log
#
# Einstellbar über Umgebung (Standardwerte für den Server; die Tests setzen eigene):
set -euo pipefail
shopt -s inherit_errexit

REPO="${FINDUS_REPO:-/opt/findus-repo}"            # reiner Spiegel (git clone --bare) des GitHub-Repos
ZIEL="${FINDUS_ZIEL:-/opt/findus}"                 # hier läuft der Dienst
ZWEIG="${FINDUS_ZWEIG:-main}"
STAND_DIR="${FINDUS_STAND_DIR:-/var/lib/findus-update}"
ENV_DATEI="${FINDUS_ENV:-/etc/findus/findus.env}"
DIENST="${FINDUS_DIENST:-findus}"
EIGENTUEMER="${FINDUS_EIGENTUEMER-findus:findus}"   # leer = chown auslassen
SYSTEMCTL="${FINDUS_SYSTEMCTL:-systemctl}"
PIP="${FINDUS_PIP:-pip3 install --break-system-packages -q -r}"
PYTHON="${FINDUS_PYTHON:-python3}"
GESUND_URL="${FINDUS_GESUND_URL:-http://127.0.0.1:8080/}"
GESUND_BEFEHL="${FINDUS_GESUND_BEFEHL:-}"           # statt URL: eigener Befehl, Erfolg = Rückgabewert 0
GESUND_VERSUCHE="${FINDUS_GESUND_VERSUCHE:-15}"
SICHERUNG="${FINDUS_SICHERUNG:-$ZIEL/sicherung.sh}"

MODUS="einspielen"
case "${1:-}" in
  "") ;;
  --pruefen) MODUS="pruefen" ;;
  --stand) MODUS="stand" ;;
  --zurueck) MODUS="zurueck" ;;
  -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
  *) echo "Unbekannte Option: $1 (--pruefen, --stand, --zurueck)" >&2; exit 2 ;;
esac

mkdir -p "$STAND_DIR"
STAND_DATEI="$STAND_DIR/stand"            # eingespielter Commit
VORHER_DATEI="$STAND_DIR/stand.vorher"    # Commit davor (für --zurueck)
VERLAUF="$STAND_DIR/verlauf.log"

meldung() { echo "$*"; echo "$(date '+%F %T') $*" >> "$VERLAUF"; }
kurz() { git -C "$REPO" rev-parse --short=12 "$1"; }
titel() { git -C "$REPO" log -1 --format=%s "$1"; }

# nur ein Lauf gleichzeitig
exec 9> "$STAND_DIR/.sperre"
if ! flock -n 9; then echo "Ein anderer Lauf ist noch aktiv – nichts zu tun."; exit 0; fi

ALT="$(cat "$STAND_DATEI" 2>/dev/null || true)"

if [ "$MODUS" = "stand" ]; then
  if [ -z "$ALT" ]; then echo "Noch kein Stand eingespielt."; exit 0; fi
  echo "Eingespielt: $(kurz "$ALT") – $(titel "$ALT")"
  [ -s "$VORHER_DATEI" ] && echo "Davor:       $(kurz "$(cat "$VORHER_DATEI")")"
  exit 0
fi

# Programmdateien eines Commits nach ZIEL kopieren (nichts löschen)
dateien_einspielen() {
  local rev="$1" tmp
  tmp="$(mktemp -d)"
  git -C "$REPO" archive "$rev" findus/server db | tar -x -C "$tmp"
  cp -a "$tmp/findus/server/." "$ZIEL/"
  rm -rf "$ZIEL/__pycache__"
  [ -n "$EIGENTUEMER" ] && chown -R "$EIGENTUEMER" "$ZIEL"
  echo "$tmp"
}

gesund() {
  local i
  for i in $(seq 1 "$GESUND_VERSUCHE"); do
    if [ -n "$GESUND_BEFEHL" ]; then
      sh -c "$GESUND_BEFEHL" >/dev/null 2>&1 && return 0
    else
      [ "$(curl -s -o /dev/null -w '%{http_code}' --max-time 3 "$GESUND_URL" || true)" = "200" ] && return 0
    fi
    sleep 2
  done
  return 1
}

neu_starten() { $SYSTEMCTL restart "$DIENST"; }

if [ "$MODUS" = "zurueck" ]; then
  ZURUECK="$(cat "$VORHER_DATEI" 2>/dev/null || true)"
  [ -n "$ZURUECK" ] || { echo "Kein vorheriger Stand bekannt."; exit 1; }
  meldung "Zurück auf $(kurz "$ZURUECK") (von Hand). Timer anhalten: systemctl disable --now findus-update.timer"
  tmp="$(dateien_einspielen "$ZURUECK")"; rm -rf "$tmp"
  neu_starten
  gesund || { meldung "FEHLER: Auch der vorherige Stand antwortet nicht – bitte von Hand prüfen."; exit 1; }
  printf '%s\n' "$ZURUECK" > "$STAND_DATEI"
  printf '%s\n' "$ALT" > "$VORHER_DATEI"
  meldung "Zurück auf $(kurz "$ZURUECK") – läuft."
  exit 0
fi

# neuen Stand holen
git -C "$REPO" fetch --quiet origin "+refs/heads/$ZWEIG:refs/heads/$ZWEIG"
NEU="$(git -C "$REPO" rev-parse "refs/heads/$ZWEIG")"

if [ "$NEU" = "$ALT" ]; then
  [ "$MODUS" = "pruefen" ] && echo "Auf dem neuesten Stand: $(kurz "$NEU") – $(titel "$NEU")"
  exit 0
fi

if [ -n "$ALT" ] && ! git -C "$REPO" merge-base --is-ancestor "$ALT" "$NEU"; then
  meldung "FEHLER: $ZWEIG ($(kurz "$NEU")) baut nicht auf dem eingespielten Stand $(kurz "$ALT") auf – nichts eingespielt. Bitte von Hand prüfen."
  exit 1
fi

if [ -n "$ALT" ]; then
  GEAENDERT="$(git -C "$REPO" diff --name-only "$ALT" "$NEU" -- findus/server db)"
else
  GEAENDERT="(erster Lauf: alles)"
fi

if [ "$MODUS" = "pruefen" ]; then
  echo "Neu auf $ZWEIG: $(kurz "$NEU") – $(titel "$NEU")"
  [ -n "$ALT" ] && git -C "$REPO" log --format='  %h %s' "$ALT..$NEU"
  echo "Geänderte Server-Dateien:"; printf '%s\n' "${GEAENDERT:-  (keine – nur Doku/Ontologie)}" | sed 's/^/  /'
  exit 0
fi

if [ -n "$ALT" ] && [ -z "$GEAENDERT" ]; then
  # nur Doku, Ontologie, App-Quellen o. Ä. geändert – Dienst muss nicht neu starten
  printf '%s\n' "$ALT" > "$VORHER_DATEI"; printf '%s\n' "$NEU" > "$STAND_DATEI"
  meldung "$(kurz "$NEU") übernommen, keine Server-Dateien geändert – kein Neustart."
  exit 0
fi

meldung "Spiele $(kurz "$NEU") ein: $(titel "$NEU")"

# Zugangsdaten (FINDUS_DB) für Sicherung und Migration
if [ -r "$ENV_DATEI" ]; then set -a; . "$ENV_DATEI"; set +a; fi
POSTGRES=""
case "${FINDUS_DB:-}" in postgres://*|postgresql://*) POSTGRES="ja" ;; esac

UMBAU=""
DUMP=""
if [ -n "$ALT" ] && printf '%s\n' "$GEAENDERT" | grep -q '^db/migrations/findus/.*_umbau_.*\.sql$'; then UMBAU="ja"; fi
if [ -n "$POSTGRES" ] && printf '%s\n' "$GEAENDERT" | grep -q -e '^db/migrations/findus/' -e '^(erster'; then
  if [ -x "$SICHERUNG" ]; then
    meldung "Migrationen ändern sich – Sicherung vorher."
    AUSGABE="$("$SICHERUNG")" || { meldung "FEHLER: Sicherung fehlgeschlagen – nichts eingespielt."; exit 1; }
    printf '%s\n' "$AUSGABE"
    DUMP="$(printf '%s\n' "$AUSGABE" | sed -n 's/^Sicherung: \([^ ]*\).*/\1/p' | tail -n 1)"
    if [ -n "$UMBAU" ] && [ ! -s "$DUMP" ]; then
      meldung "FEHLER: Umbau-Migration, aber die Sicherungsdatei ist nicht zu finden – nichts eingespielt."; exit 1
    fi
  else
    meldung "FEHLER: Migrationen ändern sich, aber $SICHERUNG fehlt – nichts eingespielt."; exit 1
  fi
fi

TMP="$(dateien_einspielen "$NEU")"
trap 'rm -rf "$TMP"' EXIT

if printf '%s\n' "$GEAENDERT" | grep -q -e '^findus/server/requirements.txt$' -e '^(erster'; then
  meldung "Python-Pakete aktualisieren."
  $PIP "$ZIEL/requirements.txt"
fi

zurueckrollen() {
  meldung "FEHLER: $1 – spiele $(kurz "$ALT") wieder ein."
  if [ -n "$UMBAU" ] && [ -n "$POSTGRES" ]; then
    # Umbau-Migration: Der alte Programmstand passt nicht zur umgebauten Datenbank → Sicherung von vorher zurück
    $SYSTEMCTL stop "$DIENST" || true
    if "$PYTHON" "$TMP/db/sicherung_einspielen.py" --datei "$DUMP"; then
      meldung "Datenbank auf die Sicherung von vor der Umbau-Migration zurückgesetzt ($DUMP)."
    else
      meldung "FEHLER: Sicherung $DUMP ließ sich nicht zurückspielen – Datenbank hat den neuen Stand, bitte sofort von Hand prüfen."
    fi
  fi
  local t; t="$(dateien_einspielen "$ALT")"; rm -rf "$t"
  neu_starten || true
  if gesund; then meldung "Zurück auf $(kurz "$ALT") – läuft wieder."; else meldung "FEHLER: Auch $(kurz "$ALT") antwortet nicht – bitte sofort von Hand prüfen."; fi
  exit 1
}

if [ -n "$POSTGRES" ]; then
  if ! "$PYTHON" "$TMP/db/migrate.py" findus; then
    [ -n "$ALT" ] && zurueckrollen "Migration fehlgeschlagen"
    meldung "FEHLER: Migration fehlgeschlagen."; exit 1
  fi
fi

neu_starten || true
if ! gesund; then
  [ -n "$ALT" ] && zurueckrollen "Server antwortet nach dem Neustart nicht"
  meldung "FEHLER: Server antwortet nach dem ersten Einspielen nicht."; exit 1
fi

[ -n "$ALT" ] && printf '%s\n' "$ALT" > "$VORHER_DATEI"
printf '%s\n' "$NEU" > "$STAND_DATEI"
printf '%s %s\n' "$(kurz "$NEU")" "$(date '+%F %T')" > "$ZIEL/STAND"
[ -n "$EIGENTUEMER" ] && chown "$EIGENTUEMER" "$ZIEL/STAND"
meldung "$(kurz "$NEU") läuft."
