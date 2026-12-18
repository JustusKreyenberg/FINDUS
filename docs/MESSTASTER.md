# Messtaster: Verwaltung und Konfigurator (Prototyp, 18.12.2026)

Aufbau wie bei den Werkzeugen, aber **ohne Chip und ohne QR**: Ein Messtaster wird über seine Nummer (`TE-00001`) aus einer Liste gewählt oder eingetippt. Zugehörige Kurzhilfe: Ansichten „Messtaster“ in der App (Knopf „?“).

## Bausteine

| Begriff | Bedeutung | Sammlung |
|---|---|---|
| Tasterelement | Baustein aus dem Katalog: Wechselteller, Verlängerung, Würfel, Taststift, Schraube. Bestellnummer des Herstellers, Gewinde nach innen und außen, Maße, Gewicht. Beim Würfel je Richtung ein Anschluss mit Gewinde. | `taster_elemente` |
| Tastersystem | Das Rezept (wie ein KPW): Stückliste, Antastelemente (`1_-Z`, `2_+Y`, `3_+X`, `4_-Y`, `5_-X`). Gleiche Kombination ergibt dasselbe System, nie doppelt. Nummer `TS-00001` fortlaufend oder eigene Nummer. | `taster_systeme` |
| Messtaster (Exemplar) | Das vorhandene Stück eines Systems: Ort (Lagerort oder Nummer der Messmaschine), Status (frei, im Einsatz, gesperrt, ausgemustert), Kalibrierungen, Wechsel. | `taster_exemplare` |
| Bedarf | Welche Tastersysteme ein Messprogramm braucht. „Bereit“ = je System ein Messtaster, frei oder an der Messmaschine des Programms, an allen Antastelementen gültig kalibriert. | `taster_bedarf` |

Die Sammlungen schreibt nur der Server (`NUR_SERVER`). Rechte zum Pflegen: Rollen **QS / Messraum** und **Admin**. Es wird keine Person gespeichert; Auswertungen nie je Person.

## Konfigurator mit Passprüfung

Reihenfolge von der Maschine weg: Wechselteller → Verlängerungen → Würfel (Sterntaster) oder Einzeltaststift → Taststifte oder Schrauben je Richtung. Die App bietet je Glied nur Elemente mit passendem Gewinde an; die Prüfung macht der Server (`POST /api/taster/pruefen`, beim Anlegen noch einmal):

- Gewinde nach außen = Gewinde nach innen des nächsten Elements, Art an der richtigen Stelle
- Richtung gehört zum Würfel, jede Richtung höchstens einmal, Taststift nur an Anschluss mit passendem Gewinde
- Gesamtgewicht gegen das Höchstgewicht des Wechseltellers (Warnung bei fehlenden Gewichten)

## Kalibrierung und Wechsel

- Je Antastelement: Datum, Messmaschine (optional), Ø effektiv, Formabweichung. Weicht Ø effektiv deutlich von der Kugel ab (mehr als 5 %, mindestens 0,05 mm), fragt FINDUS nach (`trotzdem`).
- Status je Antastelement: **ok**, **fällig** (nur mit gesetztem Kalibrierintervall), **nach Wechsel neu kalibrieren**, **nie kalibriert**. Der Messtaster zeigt den schlechtesten Stand.
- Wechsel eines Taststifts macht nur sein Antastelement ungültig, jeder andere Wechsel alle. Gründe: Verschleiß, Bruch, Kollision, Umbau, Sonstiges. Die Wechselhistorie bleibt am Messtaster.

## Technik

- Server: `findus/server/messtaster.py`; Routen `GET /api/taster/status`, `POST /api/taster/element|pruefen|system|exemplar|bewegen|kalibrieren|wechseln|bedarf`.
- Daten als Dokument-Sammlungen, **keine Migration** und keine neue Tabelle in Prodat.
- Tests: `tests/test_messtaster.py` (Server), `tests/test_e2e_messtaster.py` (Browser).
- Ontologie: Klassen `Tastersystem`, `Messtaster`, Regeln `Regel_TasterPasspruefung`, `Regel_TasterKalibrierung`, `Regel_TasterOhneRFID`.

## Offen

- Katalog füllt der Messraum; im Repo liegen keine Hersteller-Daten (Import aus der Tasterelemente-Tabelle des Zeiss-Konfigurators möglich, siehe `findus/zeiss-taster.md`).
- Zuordnung der bisherigen Systemnummern (QT42xxx) zu den Systemen.
- Kalibrierintervall, Plausibilitätsgrenzen und Rechte mit QS abstimmen (Bereich 16).
- Automatische Übernahme der Kalibrierwerte aus Calypso, Messtaster-Ort an der Messmaschine automatisch.
