# FINDUS (Android)

Die App zeigt die FINDUS-Oberfläche direkt an und liest die Neosid-Chips (ICODE SLIX2, ISO 15693) selbst.
Jeder Scan geht an die gerade offene Seite, FINDUS entscheidet je nach Ansicht:

| Ansicht in FINDUS | Was ein Scan bewirkt |
|---|---|
| Lagerbuchung (z. B. „Auf Maschine“) | das gescannte Werkzeug wird abgehakt; gebucht werden nur die gescannten |
| Chip initialisieren | die UID wird ins Feld eingetragen |
| Werkzeug zusammenbauen | die gescannte Aufnahme wird ausgewählt |
| überall sonst | Werkzeugpass bzw. „zusammenbauen“/„initialisieren“ für diesen Chip |

Kopfleiste: letzter Chip · **Chrome** (nur beim Prototyp auf claude.ai) · **⚙** (Adresse von FINDUS ändern, UID kopieren, App-Version und „Nach Update suchen“).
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
2. Unten unter **Artifacts** `findus-app` herunterladen (ZIP mit `findus.apk` und `version.json`, 30 Tage verfügbar).
3. **Erstinstallation** auf einem Handy: ZIP entpacken, `findus.apk` öffnen, „Installation aus unbekannten Quellen“ erlauben.

Danach kommen neue Versionen über den FINDUS-Server (nächster Abschnitt), ohne Download auf jedem Handy.
Schlägt der Build fehl, wird die Prüfung rot und die Änderung kommt nicht nach `main`.

## App-Update über den FINDUS-Server

Die Oberfläche (Ansichten, Hilfe, Abläufe) kommt ohnehin bei jedem Start vom Server. Ein App-Update ist nur nötig, wenn sich am Rahmen etwas ändert (NFC, Berechtigungen, Standard-Adresse, Update-Funktion).

1. Neue App auf GitHub herunterladen (oben, Schritte 1–2): Datei `findus-app.zip` – **nicht entpacken**.
2. Die ZIP in den Ordner `app` neben `server.py` legen (Testbetrieb: `C:\dev\FINDUS\findus\server\app\`, Ordner bei Bedarf anlegen; anderer Ordner: `FINDUS_APP_DIR` in der `.env`). Alte ZIPs dürfen liegen bleiben, angeboten wird die höchste Version. Ein Neustart des Servers ist nicht nötig.
3. Jedes Handy fragt beim Start der App den Server (`/app/version.json`). Ist dort eine neuere Version, erscheint „Neue FINDUS-App … Jetzt aktualisieren?“ → **Aktualisieren** → Android fragt „Installieren?“ → bestätigen.
   Beim allerersten Update fragt Android einmal, ob FINDUS Apps installieren darf → in den Einstellungen erlauben, zurück, erneut bestätigen.
4. Von Hand prüfen: ⚙ → „App-Version … – Nach Update suchen“.

Angeboten wird nur eine App, die mit dem festen Schlüssel signiert ist und deren Prüfsumme stimmt (`version.json`: `signiert`, `sha256`). `starten.bat` zeigt beim Start an, welche Version der Server anbietet. Ganz ohne Tippen installiert Android Apps nur über eine Geräteverwaltung (MDM) – dafür wäre die IT zuständig.

## Fester Signierschlüssel (einmalig)

Android installiert ein Update nur, wenn es mit demselben Schlüssel signiert ist wie die installierte App. Deshalb signiert GitHub jede App mit einem festen Schlüssel aus den Secrets. Ohne diese Secrets baut GitHub mit einem Testschlüssel (Warnung im Lauf), und `version.json` trägt `"signiert": false` – der Server bietet so eine App nicht an.

1. **Schlüssel erzeugen:** im Explorer `C:\dev\FINDUS\findus\android\schluessel_erstellen.bat` doppelklicken. Passwort nur aus Buchstaben und Ziffern, mind. 12 Zeichen. Ergebnis in `%USERPROFILE%\FINDUS-Schluessel` (außerhalb des Repos).
2. **Passwort-Manager:** `findus-app.p12` als Anhang und das Passwort speichern. Geht der Schlüssel verloren, lässt sich die App auf keinem Handy mehr updaten (nur deinstallieren und neu installieren).
3. **GitHub:** Repo → Settings → Secrets and variables → Actions → Reiter **„Secrets“** → „New repository secret“:
   - `FINDUS_KEYSTORE_B64` = gesamter Inhalt von `findus-app.p12.base64.txt` (eine lange Zeile)
   - `FINDUS_KEYSTORE_PASSWORT` = das Passwort
4. `findus-app.p12.base64.txt` löschen. Dann einen neuen Build starten (Actions → „Prüfen“ → „Run workflow“). Im Lauf steht „Fester Signierschlüssel wird verwendet“.
5. **Einmal umsteigen:** Die bisher installierte App ist mit einem Testschlüssel signiert. Sie einmal deinstallieren und die neue `findus.apk` installieren. Ab dann laufen Updates über den Server.

Lokal in Android Studio mit demselben Schlüssel bauen (selten nötig): in `%USERPROFILE%\.gradle\gradle.properties` `findusKeystore=C:/Users/…/FINDUS-Schluessel/findus-app.p12` und `findusKeystorePasswort=…` eintragen, dann **Build → Build APK(s)** mit Variante `release`.
Der Schlüssel liegt **nie im Repo** (`.gitignore` schließt `*.p12`, `*.jks`, `*.keystore`, `*.base64.txt` aus).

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

## Stand (13.12.2026)

- Version 0.3.<Laufnummer + 100>, Paket `de.findus.scan`, minSdk 26 (Android 8), targetSdk 35, Gradle 8.14.3, AGP 8.7.3, Kotlin 2.0.21.
- Funktioniert: NFC-Scan (ISO 15693), Kaltstart über den Chip, eigene Server-Adresse (http nur privat), Scan in jeder FINDUS-Ansicht.
- USB zum Handy ist im Werk gesperrt: APK bauen und per Download/Teams/Mail aufs Handy bringen.
- Release-APK baut GitHub automatisch (Artifact `findus-app`), signiert mit festem Schlüssel, sobald die Secrets eingetragen sind.
- App-Update über den FINDUS-Server (`/app/version.json`, `/app/findus.apk`).
- **Kamera (14.12.2026):** Rüstfotos über `<input type="file" capture>` der Seite → Kamera-App, Foto nur im Cache der App (FileProvider `de.findus.scan.dateien`, Ordner `cache/fotos`, nach einem Tag gelöscht), nicht in der Galerie. **QR-Scan** über `FindusApp.qr()` → ZXing (`com.journeyapps:zxing-android-embedded`, ohne Internet und Google-Dienste) → `window.findusQr(text)`. Neue Berechtigung **Kamera**; Android fragt beim ersten Foto bzw. QR-Scan. Dafür ist ein App-Update nötig.
- Bibliotheken: nur ZXing und `androidx.core` (FileProvider).
- Offen: iPhone (dort NFC-Link auf dem Chip statt App); Verteilung ohne Tippen nur mit Geräteverwaltung (IT).
