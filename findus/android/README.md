# FINDUS (Android)

Die App zeigt die FINDUS-Oberfläche direkt an und liest die Neosid-Chips (ICODE SLIX2, ISO 15693) selbst.
Jeder Scan geht an die gerade offene Seite, FINDUS entscheidet je nach Ansicht:

| Ansicht in FINDUS | Was ein Scan bewirkt |
|---|---|
| Lagerbuchung (z. B. „Auf Maschine“) | das gescannte Werkzeug wird abgehakt; gebucht werden nur die gescannten |
| Chip initialisieren | die UID wird ins Feld eingetragen |
| Werkzeug zusammenbauen | die gescannte Aufnahme wird ausgewählt |
| überall sonst | Werkzeugpass bzw. „zusammenbauen“/„initialisieren“ für diesen Chip |

Kopfleiste: letzter Chip · **Chrome** (dieselbe Seite in Chrome öffnen, falls die Anmeldung in der App nicht klappt) · **⚙** (Adresse von FINDUS ändern, UID kopieren).
Läuft die App nicht, startet Android sie beim Antippen eines ISO-15693-Chips automatisch.

## Adresse von FINDUS (⚙)

- **Eigener Server (Regelfall):** ⚙ → Adresse eintragen, z. B. `http://192.168.178.23:8080` (Testbetrieb auf dem Laptop, `starten.bat` zeigt die Adresse) oder später `https://findus.<domain>`. Anmeldung mit FINDUS-Kürzel und Passwort.
- `http://` ist nur für private Adressen erlaubt (192.168.…, 10.…, 172.16–31.…, localhost; Emulator: `10.0.2.2`). Sonst nur `https://`.
- **Standard-Adresse beim Bauen (ab Version 0.2):** Ist unter ⚙ nichts eingetragen, nimmt die App die Adresse aus der GitHub-Variable `FINDUS_URL` (Repo → Settings → Secrets and variables → Actions → Reiter „Variables“). Die Adresse steht damit nicht im Code. Nach dem Ändern der Variable einen neuen Build starten: Actions → links „Prüfen“ → rechts **„Run workflow“** (Branch `main`) → grüner Knopf. Die neue APK liegt danach in diesem Lauf unter „Artifacts“. Lokal in Android Studio: `findusUrl=http://…` in `%USERPROFILE%\.gradle\gradle.properties`.
- Ohne Eintrag und ohne Variable öffnet die App noch den Prototyp auf claude.ai (Anmeldung dort mit E-Mail-Adresse, nicht „Mit Google anmelden“).
- **Kaltstart über den Chip:** Ist die App geschlossen, startet Android sie beim Scan. Der Chip wird gemerkt und angewendet, sobald die Seite geladen ist; dann öffnet sich direkt der Werkzeugpass.

## Fertige App herunterladen (ohne Android Studio)

GitHub baut die App bei jeder Änderung im Repo selbst (Job „android“ in `.github/workflows/pruefen.yml`).
1. github.com → Repo `FINDUS` → **Actions** → oberster grüner Lauf „Prüfen“ öffnen (oder selbst bauen lassen: links „Prüfen“ → „Run workflow“).
2. Unten unter **Artifacts** auf `findus-app-debug` tippen (ZIP mit `app-debug.apk`, 30 Tage verfügbar).
3. Auf dem Handy entpacken, APK öffnen, „Installation aus unbekannten Quellen“ erlauben.

Geht am besten direkt auf dem Handy im Browser (angemeldet bei GitHub) – USB ist nicht nötig.
Schlägt der Build fehl, wird die Prüfung rot und die Änderung kommt nicht nach `main`.

**Signaturschlüssel:** Die Debug-APK ist mit einem zufälligen Schlüssel des Build-Rechners signiert. Eine neue Debug-APK lässt sich deshalb nicht über eine von einem anderen Rechner installierte Version installieren (vorher deinstallieren). Für die Verteilung im Werk kommt eine Release-Signatur: Schlüssel (`.jks`) im Passwort-Manager und als GitHub-Secret, **nie im Repo** (`.gitignore` schließt `*.jks`, `*.keystore` aus).

## Bauen (einmalig, ca. 30 Minuten)

1. **Android Studio** installieren (kostenlos): https://developer.android.com/studio
2. Den Ordner `findus/android` (lokal über GitHub Desktop: `C:\dev\FINDUS\findus\android`) in Android Studio mit **File → Open** öffnen.
   Android Studio lädt beim ersten Mal Gradle und das Android-SDK herunter.
3. Am Handy: **Einstellungen → Telefoninfo → 7× auf „Build-Nummer“ tippen** (Entwickleroptionen),
   dann **Entwickleroptionen → USB-Debugging** einschalten.
4. Handy per USB anschließen, in Android Studio oben das Gerät wählen und auf ▶ (Run) klicken.

Alternativ ohne Kabel: **Build → Build App Bundle(s)/APK(s) → Build APK(s)**,
die Datei `app/build/outputs/apk/debug/app-debug.apk` aufs Handy kopieren und öffnen
(„Installation aus unbekannten Quellen“ erlauben).

Kein Google-Konto, keine Gebühr, kein Play Store nötig.

## Hinweise

- Der Knopf „Chrome“ öffnet bewusst Chrome und nicht die Claude-App: die würde den Link abfangen
  und die Chip-Kennung nach dem # verwerfen.
- Android liefert die ISO-15693-UID intern in umgekehrter Byte-Reihenfolge; die App dreht sie,
  damit sie mit NFC Tools und dem Zoller übereinstimmt.
- `gradle.properties` enthält `kotlin.compiler.execution.strategy=in-process`. Das verhindert den Absturz des Kotlin-Daemons auf Firmenrechnern; die Zeile drinlassen.
- Fragt Android Studio nach einer JVM: das mitgelieferte JDK von Android Studio nehmen.

## Stand (12.12.2026)

- Version 0.2, Paket `de.findus.scan`, minSdk 26 (Android 8), targetSdk 35, Gradle 8.14.3, AGP 8.7.3, Kotlin 2.0.21.
- Funktioniert: NFC-Scan (ISO 15693), Kaltstart über den Chip, eigene Server-Adresse (http nur privat), Scan in jeder FINDUS-Ansicht.
- USB zum Handy ist im Werk gesperrt: APK bauen und per Download/Teams/Mail aufs Handy bringen.
- Debug-APK baut GitHub automatisch (Artifact `findus-app-debug`).
- Offen: iPhone (dort NFC-Link auf dem Chip statt App), signierte Release-APK mit festem Schlüssel.
