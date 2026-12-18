# Werkzeugraum – Bereitstellung (Konzept, Stand 13.12.2026, 5)

Bereich 4 (UI und Workflow), berührt 6 (Zoller), 9 (Lager), 16 (Rollen). **Entwurf.** Was der Anwender bestätigt hat, ist als „bestätigt“ markiert; alles andere ist Vorschlag.

## Umsetzungsstand (13.12.2026)
| Baustein | Stand |
|---|---|
| Lagerorte als Baum, Rüstkisten, Nummerngenerator, Umlagern per Scan, Kiste binden/freigeben, Kennungen, Etiketten-PDF | **Prototyp** (`findus/server/server.py`, `etiketten.py`, Ansicht „Rüstkisten und Lagerorte“, Tests `tests/test_ruestkisten.py`, `tests/test_etiketten.py`) |
| Eilanforderung (Ersatzanforderung, `ersatz.py`, 15.12.2026) | Prototyp |
| Reservierung, Arbeitsliste T−1, Lagercheck T−7, Beipack, Lagereinheit Schneide, Bestandsübersicht, Kennzeichen „Schneide maßhaltig wechselbar“ | geplant |

## Ausgangslage (Anwender 13.12.2026)
- Heute wird jedes Werkzeug **immer wieder neu eingemessen**. Ohne Identifikation der montierten Werkzeuge gibt es keine Reservierung, und das System hat Lücken.
- Bereitgestellt wird in **Rüstkisten**. Davon gibt es sehr viele; sie werden zufällig gewählt und sind keiner Maschine fest zugeordnet. Ein Auftrag kann **mehrere Rüstkisten** belegen.
- **Auslöser:** Grundlage ist der Plan. Dazu kommt eine **Eilanforderung**, die schlank und sicher sein muss.
- **Vorlauf:** Bereitstellung möglichst 1 Tag vorher, **Lagercheck 1 Woche vorher**.
- **Der Werkzeugraum ist nur in der Frühschicht besetzt.** In der Spätschicht kümmern sich die Einrichter selbst um Sonderfälle.
- **Unverbrauchte Wendeschneidplatten** kommen heute ohne Zusammenhang in den Werkzeugraum zurück und lassen sich nicht zuordnen (bekannte Schwäche).
- **Wunsch:** Lagerbestände der Komponenten überwachen. Ersatzschneiden nach prognostiziertem Verbrauch gleich beilegen. Pflichtangaben beim Neuanfordern, damit das Controlling Daten hat.

## Grundidee: Das Exemplar behält seine Identität
Der Chip ist fest an der Aufnahme. Deshalb behält das montierte Exemplar seine Messwerte über Ausbau, Einlagern und Wiedereinbau hinweg. Ein vorhandenes, gemessenes Exemplar wird **reserviert und wiederverwendet**, statt neu aufgebaut und neu gemessen zu werden.

Lebenslauf eines Exemplars:
`frei → montiert → messen offen → gemessen → reserviert (Auftrag/AG) → in Rüstkiste → in Maschine → Rückgabe → (wiederverwenden | einlagern | zerlegen)`

### Regel Neu-Einmessen (bestätigt 13.12.2026)
- **Messpflicht** nach **Werkzeugbruch** bzw. Schneidenwechsel.
- **Ausnahme:** Wendeschneidplatten in festem Sitz mit identischen Maßen. Das KPW bekommt dafür das Kennzeichen „Schneide maßhaltig wechselbar“. Es wird in FINDUS gepflegt und bleibt beim Neuimport erhalten.
- Bleibt das Werkzeug unverändert, muss **nicht** neu gemessen werden.
- **Kontrollmessungen** sind jederzeit möglich (Messauftrag von Hand).
- **Kollision:** zurückgestellt. Der Anwender legt den Ablauf später fest.

## Orte, Ladungsträger, Lagerbewegungen
### Modell (umgesetzt)
- **Ort** als Baum: Bereich → Regal → Fach. Gebucht werden kann auf jeden Knoten, also fein oder grob. Sammlung `orte`, Code z. B. `A-03-02`.
- **Ladungsträger** ist die Rüstkiste. Sie hat eine eigene Nummer und steht auf einem Ort oder an einer Maschine. Sammlung `kisten`.
- Ein **Exemplar liegt** in einer Rüstkiste (`ort = "RK-00017"`), auf einem Ort (`ort = "A-03-02"`) oder in einer Maschine (`ort = "7044"`). Wo es tatsächlich ist, ergibt sich über die Kiste.
- **Kiste umlagern:** Nur die Kiste bekommt einen neuen Ort; alle Exemplare darin wandern mit (bestätigt). Jede Bewegung wird im Buchungsjournal protokolliert.
- Rüstkiste ↔ Auftrag/AG: n:1, solange die Kiste genutzt wird. Freigeben nur, wenn sie leer ist.

### Genauigkeit (Empfehlung)
Ein Ort wird nur so fein definiert, wie er zuverlässig **gescannt** wird.
- **Fein (Fach mit QR):** eingelagerte Standardwerkzeuge, Aufnahmen (Inventar).
- **Grob (Regal oder Zone):** Vorbereitungs- und Rückgaberegal. Dort steckt die Information in der Kistennummer.
- **Hänel** bleibt eigenständig (Tableau + Fach).
- Eine feinere Einteilung ist später möglich, ohne alte Buchungen umzubauen.

## Kennungen, Nummerngenerator, Etiketten (umgesetzt)
- **Nummernkreise** in FINDUS (Präfix, nächste Nummer, Stellen):
  - Rüstkisten `RK-00001…`
  - KPW-Nummern (`Regel_KPWNummernkreis`, siehe Bereich 8): vorbereitet, gesperrt bis `FINDUS_KPW_START` gesetzt ist
  - Messaufträge (9xxxxxxx) und Lagerbelege (`FINDUS-00001`) gibt es schon.
  - Fächer bekommen sprechende Codes nach dem Schema Regal-Ebene-Platz (kein Zähler).
- **Kennung getrennt von der Nummer:** Ein Objekt kann mehrere Kennungen haben (QR-Text, später RFID-UID). Der spätere Umstieg auf RFID braucht deshalb keinen Umbau (bestätigt: langfristig RFID).
- **QR-Inhalt mit Typ:** `FINDUS:RK:00017`, `FINDUS:ORT:A-03-02`, Maschinen genauso (`FINDUS:MA:<Nr>`). Die App erkennt daran, was gescannt wurde: Chip + Kiste heißt „in die Kiste legen“, Chip + Maschine heißt „einbauen“. Ein Scan, der nicht passt, wird abgewiesen.

### Etiketten (Layout vorläufig bestätigt 13.12.2026)
Für die Erstausstattung werden A4-Bögen im Laser gedruckt. FINDUS erzeugt ein druckfertiges PDF, das Bogenformat ist wählbar.

| Zweck | Bogen | Format | je Bogen |
|---|---|---|---|
| Rüstkiste | Avery Zweckform **L4776** (wetterfeste Folie, öl- und schmutzabweisend) | 99,1 × 42,3 mm | 12 |
| Fach | Avery Zweckform **L4773** (wetterfeste Folie) | 63,5 × 33,9 mm | 24 |
| Layout-Test | Avery Zweckform 3474 (Papier) | 70 × 37 mm | 24 |

Aufbau der Etiketten:
- **Rüstkiste:** QR links (ca. 36 mm), rechts „FINDUS · Rüstkiste“, darunter groß `RK-00017` mit größeren letzten drei Ziffern, Fußzeile „Werk 2 · bei Rückgabe Kiste scannen“. **Kein Auftrag auf dem Etikett**, weil die Kisten zufällig wiederverwendet werden.
- **Fach:** QR links (ca. 27 mm), rechts „FINDUS · Fach“, darunter groß `A-03-02`, Fußzeile „Regal A · Ebene 3 · Platz 2“.
- Vor dem ersten Druck auf Folie einen Probedruck auf Normalpapier machen und gegen den Bogen halten (Drucken in tatsächlicher Größe, 100 %).
- Einzeletiketten im laufenden Betrieb später über den vorhandenen **Brother**-Drucker.
- Für RFID an Metallkisten werden On-Metal-Tags gebraucht.

## Lagereinheit „Schneide“ (bestätigt 13.12.2026)
Wendeschneidplatten werden zusätzlich in **Schneiden** geführt, nicht nur in Stück.

### Schneidenzahl je Artikel
Die Schneidenzahl wird **aus der ISO-Bezeichnung (ISO 1832) vorgeschlagen** und einmal je Artikel bestätigt. Ausnahmen werden von Hand gepflegt.
- Die **Grundform** (1. Buchstabe) gibt die nutzbaren Ecken je Seite an: C, D, V, K = 2 (nur die spitzen Ecken), T, W = 3, S = 4. R (rund) ist ein Sonderfall, der von Hand gepflegt wird.
- Ob die Platte **beidseitig** nutzbar ist, ergibt sich aus Freiwinkel (2. Buchstabe, N = negativ) und Spanbrecher/Befestigung (4. Buchstabe, z. B. G/M beidseitig). Positive Platten (z. B. CCMT) sind einseitig.
- Beispiele: CNMG = 4, DNMG = 4, WNMG = 6, TNMG = 6, SNMG = 8, CCMT = 2.

### Bestand und Entnahme
- **Bestand in Schneiden** = neue Platten × Schneiden je Platte + freie Schneiden der angebrauchten Platten.
- Neue und angebrauchte Platten liegen **im selben Fach**, aber physisch getrennt (z. B. eine Tüte „angebraucht“).
- **Senke für angebrauchte Platten:** Bei der Entnahme und beim Beipack schlägt FINDUS zuerst angebrauchte Platten vor.
- **Prognose und Reichweite** werden in Schneiden gerechnet. **Einkauf und Prodat** bleiben bei Stück; FINDUS rechnet um.

### Rückgabe mit harter Prüfung (Anforderung Anwender 13.12.2026)
Erfasst werden je Artikel die neuen Platten, die angebrauchten Platten und die freien Schneiden. Die freien Schneiden sind vorbelegt mit „angebraucht × (Schneiden − 1)“.

FINDUS **sperrt** die Buchung (keine bloße Warnung), wenn:
- eine angebrauchte Platte mehr als **Schneiden − 1** freie Schneiden haben soll (Platte mit 2 Schneiden → höchstens 1 frei),
- freie Schneiden < angebrauchte Platten (jede angebrauchte Platte hat mindestens 1 freie Schneide, sonst ist sie verbraucht und gehört nicht in den Bestand),
- mehr Platten zurückkommen, als für diese Kiste bzw. diesen Auftrag ausgegeben wurden.

Die Meldung nennt den konkreten Grund, z. B. „CCMT hat 2 Schneiden – angebraucht höchstens 1 frei“.
Verbrauchte Platten (0 freie Schneiden) werden als verbraucht gebucht und gehen in den Schrott bzw. die Hartmetallsammlung.

### Nachgeschliffene Werkzeuge (später)
- Eigene **Variante der Komponente** mit Zustand „nachgeschliffen“, Ist-Maß und Nachschliff-Zähler.
- Kleine Maßänderungen werden über die Zoller-Messung und die Korrektur ausgeglichen. Größere brauchen die Freigabe des Programmierers bzw. eine Programmänderung.
- Wird nach dem Pilot ausgearbeitet.

## Ablauf
### 1. Lagercheck (T − 7 Tage)
Aufträge der nächsten 7 Tage → KPW-Bedarf → Komponenten- und Schneidenbedarf (inkl. Prognose) → Abgleich mit Bestand und freien Aufnahmen.
Ergebnis: Fehlteilliste mit Ampel und Bestellvorschlag.

### 2. Arbeitsliste Werkzeugraum (T − 1 Tag, Frühschicht)
Sie reicht bis zum nächsten Frühschichtbeginn. Je Bedarf schlägt FINDUS die günstigste Quelle vor:
1. ein Exemplar ist vorrätig und gemessen → **reservieren**
2. ein Exemplar wird auf einer anderen Maschine frei → **umsetzen**
3. die Komponenten sind da → montieren und einmessen
4. eine Komponente fehlt → rot

### 3. Rüstkiste packen
- Freie Kiste scannen → sie ist an den Auftrag/AG gebunden.
- Werkzeug in die Kiste: Chip scannen, dann Kisten-QR scannen.
- Weitere Kisten nach Bedarf („Kiste 2 von 2“).
- **Beipack** (Schneiden, angebrauchte zuerst): Lagerabgang auf KST/ABK, an die Kiste gebunden.
- Alle Kisten vollständig → Status „bereit“.

### 4. Übergabe und Einbau
Einbau mit Chip + Maschinen-QR; damit ist die Reservierung erfüllt. Bei „messen offen“ ist der Einbau gesperrt.

### 5. Rückgabe
- Kisten-QR scannen → FINDUS zeigt die Exemplare und den Beipack.
- Je Chip: wiederverwenden, einlagern oder zerlegen (`Regel_Ausbau`).
- Beipack zurückbuchen mit Prüfung (siehe oben). Daraus ergibt sich der echte Verbrauch je Auftrag.
- Lose Rückläufer ohne Kiste: Artikel scannen, als „ohne Auftrag“ buchen. Diese Buchungen bleiben sichtbar.

## Eilanforderung (Bruch, vorzeitiger Verschleiß)
Muss auch in der Spätschicht ohne Werkzeugraum funktionieren.
1. Chip des betroffenen KPW scannen (oder aus der Magazinliste wählen).
2. **Pflichtangaben** in höchstens 2 Tipps (Liste bestätigt 13.12.2026):
   - Grund: normaler Verschleiß / Bruch / Schneidenausbruch / Kollision / Maßabweichung / Aufbauschneide / Sonstiges (+ Freitext)
   - Standmenge (vorbelegt, später aus BDE)
   - Foto (optional)
3. FINDUS sucht die schnellste Lösung: ein gemessenes Schwester-Exemplar mit Ortsangabe, sonst die Montageansicht.
4. Einbau nur mit Messwert in Toleranz. Ausnahmen nach `Regel_AusnahmeEskalation`.
5. In der Frühschicht sieht der Werkzeugraum alle Eilanforderungen der Nacht.

**Umgesetzt (15.12.2026):** `findus/server/ersatz.py`, Ansichten „Ersatz anfordern“, „Ersatzanforderungen“ (Arbeitsliste nach Priorität: Maschine steht → Bedarfszeit → Eingang) und Detail. Status offen → in Arbeit → bereitgestellt → erledigt (beim Einbau per Scan) bzw. storniert, jeder Schritt mit Zeit. Push: Banner mit Vibration und Ton beim Werkzeugraum; optional Webhook `FINDUS_PUSH_URL` (Teams/Power Automate). Push auf das Handy bei geschlossener App: Hintergrund-Abfrage in der Android-App (19.12.2026, `/api/ersatz/offen`, noch am Gerät zu prüfen). Noch offen: Foto zur Anforderung, Standmenge aus BDE.

Dieselben Pflichtangaben gelten beim Ausbau mit Verschleiß und beim Nachbuchen von Schneiden. Die Angaben hängen an KPW, Auftrag und Maschine, nicht an der Person; ausgewertet wird nur aggregiert (DSGVO/BDSG).

## Prognostizierter Verbrauch
Schneiden je Auftrag = geplante Stückzahl × Eingriffszeit je Teil ÷ Standzeit je Schneide.
- Anfangs: Erfahrungswert je KPW oder Historie (`lifsch` je Artikel/KST ÷ Stückzahl × Schneiden je Platte).
- Später: aus Pflichtangaben, Beipack-Rücklauf und Steuerungsdaten.
- Beilegen: aufgerundet plus einstellbarer Zuschlag.

## UI: Bestandsüberwachung Komponenten
- Je Komponente: Bestand (Stück **und** Schneiden), Meldebestand, reserviert (7 Tage inkl. Prognose), verfügbar, bestellt, Reichweite in Tagen.
- Ampel: rot = verfügbar < 0, gelb = unter Meldebestand.
- Filter: kommende Aufträge (= Lagercheck), Maschine, KST.
- Aufnahmen (Inventar): frei / montiert / in Kiste / in Maschine / defekt.

## Zu bestätigen
1. Kollision: Messpflicht ja/nein (Anwender entscheidet später).
2. Offene Bestellungen: Aus welcher Prodat-Tabelle kommen sie?
3. Rückbuchung in Prodat/Hänel erst später; in der Testphase nur in FINDUS (Prodat lesend)?
4. Probedruck der Etiketten: Sitzen die Ränder auf den echten Bögen?
