# Rüstfotos, Hinweise und Vorrichtungen

Stand 14.12.2026. Umgesetzt als Prototyp: Server `findus/server/fotos.py` + `server.py`, Ansichten „Rüsten: Fotos und Hinweise“, „Foto ablegen“, „Foto“, „Vorrichtungen“, „Vorrichtung“, Android-App mit Kamera und QR-Scan. Tests: `tests/test_fotos.py`. Ontologie: `Ruestfoto`, `RuestHinweis`, `FotoTag`, `Vorrichtung`, `Regel_RuestfotoBezug`, `Regel_RuestfotoDatenschutz`, `Regel_QRTypen`.

## Ziel

Der Einrichter bzw. Bediener fotografiert beim Rüsten mit dem Handy Aufspannung, Vorrichtung, Nullpunkt usw., versieht die Fotos mit Tags und legt sie ab. Beim nächsten Auftrag mit demselben Artikel und Arbeitsgang stehen sie wieder zur Verfügung.

## Entscheidungen (Anwender 14.12.2026)

| Frage | Entscheidung |
|---|---|
| Woran hängt ein Foto? | **Artikel + Arbeitsgang.** Die Aufspannung ergibt sich aus dem AG, ein eigenes Feld gibt es nicht. Dazu die Maschine der Aufnahme. |
| Vorrichtungen | Haben eine **eigene Artikelnummer** und werden in FINDUS mitverfolgt (Platz, QR, Verwendung). |
| Tags | Feste Liste, erster Entwurf (siehe unten). |
| Wer pflegt? | Erst einmal **jeder Einrichter** (und Admin). Wird evtl. später restriktiver (`fotos.PFLEGE_ROLLEN`). |
| Umfang | Server, Oberfläche, Kamera in der App und QR-Scan in einem Zug. |

## Ablauf

1. **Auf Auftrag buchen** → Auftrag → **„Rüsten: Fotos und Hinweise“**.
2. **„Foto aufnehmen“** öffnet die Kamera (in der App direkt, am PC der Dateidialog). Mehrere Fotos nacheinander möglich, „Foto aus der Galerie“ für schon aufgenommene.
3. Tags antippen, Vorrichtung wählen (Liste oder QR), optional Hinweis schreiben, **Speichern**.
4. **„Hinweis ohne Foto“** für reinen Text („Spanndruck 30 bar“).
5. Beim nächsten Auftrag mit demselben Artikel und AG: Vorrichtungen, Hinweise und Fotos stehen in der Rüstansicht. Reihenfolge: **Hauptfoto**, dann **gleiche Maschine**, dann andere Maschinen, jeweils neueste zuerst. Filter über die Tags.
6. Pflege (Einrichter): Tags/Hinweis ändern, **Als Hauptfoto** (eins je Artikel + AG), **Als veraltet markieren** (bleibt erhalten, steht unter „Veraltete“, lässt sich wieder aktivieren). **Gelöscht wird nie.**

Tags (erster Entwurf): Aufspannung · Vorrichtung · Spannmittel/Backen · Nullpunkt/Bezug · Anschlag/Ausrichtung · Werkzeugsituation · Achtung/Kollision · Messen/Prüfen · Fertigteil.

## Vorrichtungen

- Anlegen unter **Vorrichtungen**: Artikelnummer, Bezeichnung, Platz. Etikett (Avery L4776 oder L4773) mit QR **`FINDUS:VR:<Artikelnummer>`**.
- **Umlagern** wie Rüstkisten: in der Vorrichtung oder unter „Rüstkisten und Lagerorte“ (Was = Vorrichtung, Wohin = Ort oder Maschine). Jede Bewegung steht im Buchungsjournal.
- **Verwendung** (für welche Artikel/AG) ergibt sich von selbst: Wird beim Ablegen eines Fotos eine Vorrichtung gewählt, trägt der Server Artikel + AG bei ihr ein. In der Rüstansicht erscheinen dann die Vorrichtungen dieses Arbeitsgangs.
- Fotos der Vorrichtung selbst (Bolzen, Zubehör) werden in der Vorrichtung abgelegt.

## QR-Codes

| Code | Objekt | Wirkung |
|---|---|---|
| `FINDUS:RK:00017` | Rüstkiste | öffnet die Kiste |
| `FINDUS:ORT:A-03-02` | Lagerort | Ziel beim Umlagern |
| `FINDUS:MA:7044` | Maschine | öffnet die Maschine, Ziel beim Umlagern |
| `FINDUS:VR:<Artikelnr>` | Vorrichtung | öffnet die Vorrichtung; im Fotodialog: wählt sie aus |

In Ansichten mit Eingabefeldern (Umlagern, Vorrichtung) landet der Code im passenden Feld. Gescannt wird mit der **Kamera der App** (Knopf „QR scannen“) oder einem **Handscanner im Tastaturmodus**.

## Technik

- **Ablage:** Sammlung `fotos` (Angaben, nur der Server schreibt) + Bilddatei `<Foto-Ordner>/<Jahr>/F-000001.jpg` und Vorschau `…_k.jpg`. Foto-Ordner: `FINDUS_FOTO_DIR`, sonst `<FINDUS_DATEN>/fotos` (Windows `C:\FINDUS-Daten\fotos`), bewusst außerhalb des Programmordners.
- **Größe:** Die Seite verkleinert jedes Foto auf dem Handy (lange Seite 1600 px, JPEG 82 %, Vorschau 360 px), etwa 200–500 kB je Foto.
- **API:** `POST /api/foto` (jede buchende Rolle), `POST /api/foto/aendern` (Einrichter, Admin), `GET /api/foto/F-000001.jpg[?k=1]` (angemeldet, darf zwischengespeichert werden, weil sich ein Foto nie ändert), `POST /api/vorrichtung`, `/api/etiketten.pdf?art=vorrichtung`.
- **Sicherung:** `windows_betrieb.py sicherung` und `sicherung.sh` kopieren neue Fotos nach `<Sicherungsziel>/fotos` (nur dazu, nie löschen). Wiederherstellen: Ordner zurückkopieren.
- **App:** `<input type="file" capture>` öffnet die Kamera (FileProvider, Foto nur im Cache der App, nach einem Tag gelöscht). QR mit ZXing (`zxing-android-embedded`, ohne Internet und ohne Google-Dienste), Ergebnis an `window.findusQr(text)`. Neue Berechtigung: Kamera (Android fragt beim ersten Mal).
- Im Prototyp auf claude.ai gibt es keine Fotos (kein Server).

## Datenschutz

- Kein Feld „aufgenommen von“ oder „geändert von“ (DSGVO/BDSG, START.md 1.3).
- Metadaten werden doppelt entfernt: Neuzeichnen in der App, dann entfernt der Server alle APP1–APP15- und COM-Segmente (EXIF/GPS, XMP, ICC).
- Hinweis im Dialog: **keine Personen fotografieren.**
- Fotos zeigen Kundenteile. Sie bleiben im Haus; Claude sieht sie nicht (Tests nur mit Platzhalterbildern).

## Offen

- Tag-Liste nach den ersten Wochen prüfen.
- Pflegerechte evtl. einschränken (Meister/Programmierer).
- Vorrichtungs-Stammdaten aus Prodat importieren.
- Zeichnungsindex als Bezug, sobald er im Prodat-Export der Aufträge steht (heute nur Artikelnummer).
- Rüstblatt (Bereich 11): Hauptfotos ins Rüstblatt übernehmen.
