# NC-Programm ablegen und Werkzeugliste – Konzept (Rolle Programmierer)

Stand: 14.12.2026 · Bereiche 8 (Werkzeugdaten), 10 (Ablösung VF/WinTool), 16 (Rolle Programmierer) · Code: `findus/server/ncprogramm.py`

## 1. Worum es geht

Heute bildet ValueFacturing (VF) die Werkzeugliste: Es liest die Werkzeugaufrufe (TOOL CALL) aus dem NC-Programm, gleicht sie mit dem Magazin der Kostenstelle ab, bildet die Netto-Liste, überträgt das Programm zur Maschine und wieder zurück nach WinTool. WinTool hält die NC-Mappen und die Werkzeuglisten (`ToolLists`/`ToolList`). Für hyperMILL werden die Listen im Übergang zumindest teilweise von Hand in WinTool gepflegt (genauer Weg noch zu bestätigen).

**Ziel:** FINDUS übernimmt beides. Der Programmierer legt ein Programm ab, FINDUS bildet daraus die Werkzeugliste, prüft sie und weiß, welcher Programmstand an welcher Maschine läuft. VF und WinTool werden dafür nicht mehr gebraucht.

**Bewusst offen (Anwender 14.12.2026):** ob FINDUS die NC-Dateien selbst speichert (Programmverwaltung/DNC) oder ein Netzordner der Speicherort bleibt. FINDUS merkt sich deshalb vorerst nur Prüfsumme, Dateiname und das, was es aus der Datei gelesen hat.

## 2. Ablauf

```mermaid
flowchart LR
    CAM["hyperMILL / Esprit<br/>Werkzeuge mit KPW-ID"] --> PP["Postprozessor<br/>TOOL CALL &quot;12345&quot;"]
    PP --> AB["Programm ablegen<br/>Index 1, 2, 3 …"]
    AB --> PB["Prüfbericht<br/>unbekannte KPW, kein Exemplar,<br/>keine Messvorgabe, Altprogramm"]
    AB --> WL["Werkzeugliste<br/>→ Werkzeugraum, Zoller, Rüstkiste"]
    AB --> UE["Übertragen an Maschine X<br/>(Bereich 7, heute von Hand vermerkt)"]
    UE --> MA["Maschine X optimiert"]
    MA -- "zurücksichern" --> AB
```

1. **Programmieren:** In hyperMILL/Esprit werden nur KPW verwendet, die FINDUS kennt. Aufruf per KPW-ID (`Regel_ToolCallName`). Bei den DMG-Programmen ist das fast überall schon so. Ausnahmen sind alte Programme.
2. **Ablegen:** Die NC-Datei geht an FINDUS (Oberfläche, Kommandozeile oder Ordner lesen). FINDUS erkennt die NC-Nummer (z. B. `AJ00033`) aus dem Dateinamen bzw. `BEGIN PGM`, liest die Werkzeugaufrufe und legt einen neuen Programmstand an.
3. **Prüfbericht:** sofort beim Ablegen, siehe Abschnitt 4.
4. **Werkzeugliste nutzen:** Gibt es keine WinTool-Liste zur NC-Nummer, liefert `/api/werkzeugliste` schon jetzt die FINDUS-Liste (`quelle: "findus"`). Werkzeugraum, Aufträge und Bereitstellung arbeiten damit unverändert.
5. **Übertragen und zurücksichern:** Welcher Stand an welcher Maschine läuft, steht im Programm (Abschnitt 3).

## 3. Interner Index je Maschine

Wunsch des Anwenders: Wird ein Programm an Maschine X optimiert, steigt der Index. So sieht man, dass Maschine Y noch nicht optimiert ist.

- Jede **inhaltlich neue Fassung** bekommt einen fortlaufenden internen Index (1, 2, 3 …) je NC-Nummer. Erkannt wird sie an der Prüfsumme (SHA-256). Zeilenenden und Leerzeichen am Zeilenende spielen keine Rolle.
- **Programmierer legt ab** → neuer Index. An keiner Maschine ändert sich etwas, bis der Stand dorthin übertragen wird.
- **Zurück von Maschine X, geändert** → neuer Index mit Basis = Stand von X. Nur X steht darauf, Y bleibt sichtbar auf dem alten Index (Befund **DQ22**).
- **Zurück von Maschine Y mit genau diesem Inhalt** → kein neuer Index, Y steht jetzt auch darauf.
- **Programmierer legt nach einer Optimierung neu ab** → FINDUS fragt nach: „Index n wurde an Maschine X optimiert – ist die Optimierung enthalten?“
- Zu jedem Stand vermerkt FINDUS, welche Werkzeuge gegenüber der Basis dazugekommen oder weggefallen sind. Das ist für den Werkzeugraum wichtig.
- Der interne Index ist **nicht** der Zeichnungs- oder ABK-Index.

Beispiel `AJ00033`: Index 1 vom Programmierer, an 7044 und 7137 übertragen. An 7044 wird der Vorschub optimiert und zurückgesichert → Index 2, Basis 1. Dann zeigt FINDUS: „7044: neuester Stand · 7137: Index 1, neuester ist 2 (optimiert an 7044)“.

## 4. Werkzeugliste und Prüfbericht

| Steuerung | erkannt an | Werkzeugaufruf |
|---|---|---|
| Heidenhain Klartext | `.H`, `BEGIN PGM` | `TOOL CALL 12345 Z S…`, `TOOL CALL "12345"`; Index-Werkzeug `12345.1` → KPW 12345; `TOOL CALL Z S…` ohne Werkzeug zählt nicht |
| Heidenhain DIN/ISO | `.I` | `T12345` |
| Siemens | `.MPF`/`.SPF`, `M6` | `T="12345"`, `T=12345`, `T12345`; `T0` zählt nicht |

Kommentare (`;`, bei DIN/ISO `( … )`) werden übergangen. Die Werkzeugliste enthält jedes Werkzeug einmal, in der Reihenfolge des ersten Aufrufs, mit Anzahl der Aufrufe und erster Zeile.

| Befund | Schwere | DQ-Regel |
|---|---|---|
| Nummer ≥ 10000, aber kein KPW in FINDUS | Fehler | DQ20 |
| Werkzeugname statt KPW-ID | Fehler | DQ20 |
| KPW in der Quelle entfallen | Fehler | DQ20 |
| Platznummer (T < 10000), Altprogramm | Warnung | DQ21 |
| Aufruf über Variable (`QS…`, `R…`) | Warnung | DQ21 |
| KPW ohne aufgebautes Exemplar | Hinweis (Werkzeugraum muss montieren) | – |
| KPW ohne Messvorgabe | Hinweis | (DQ07) |
| Unterprogramme aufgerufen (Werkzeuge darin fehlen) | Hinweis | – |
| Liste weicht von der WinTool-Liste ab (Parallellauf) | Hinweis | DQ23 |
| Maschine fährt nicht den neuesten Stand | Hinweis | DQ22 |

DQ02 („Auftrag mit NC-Nummer ohne Werkzeugliste“) zählt jetzt auch eine FINDUS-Liste.

## 5. Daten

Sammlung `ncprogramme` (Dokumente, keine neue Tabelle), id = NC-Nummer. Schreiben dürfen nur `ncprogramm.py` bzw. der Server, nicht der Browser über `/api/write`. So kann der Index nicht von Hand springen.

```json
{ "nr": "AJ00033", "nc_maschine": "AJ", "aktuell": 2,
  "maschinen": {"7044": 2, "7137": 1},
  "staende": [ { "index": 2, "basis": 1, "quelle": "maschine", "maschine": "7044",
                 "pruefsumme": "…", "datei": "AJ00033.H", "ts": "…", "steuerung": "heidenhain",
                 "werkzeuge": [{"pos": 1, "kw": "10079", "t": "10079", "art": "nummer", "aufrufe": 2, "zeile": 2}],
                 "aenderung": {"dazu": [], "weg": ["10345"]},
                 "befunde": [{"schwere": "hinweis", "kw": "10345", "text": "…"}] } ] }
```

Keine Personen: Wer abgelegt hat, wird nicht gespeichert (DSGVO/BDSG). Falls die Freigabe später nachvollziehbar sein muss, wird das in Bereich 16 entschieden.

## 6. Schnittstellen (umgesetzt)

| Weg | Wer | Zweck |
|---|---|---|
| `POST /api/ncprogramm/ablegen?datei=…[&nr=…]`, Body = NC-Datei | Programmierer, Admin | neue Fassung ablegen |
| `POST /api/ncprogramm/ablegen?datei=…&maschine=7044` | zusätzlich Einrichter | Programm von der Maschine zurücksichern |
| `POST /api/ncprogramm/uebertragen {nr, maschine[, index]}` | Programmierer, Einrichter, Admin | Stand an einer Maschine vermerken (später automatisch bei der Übertragung, Bereich 7) |
| `GET /api/ncprogramm?nr=AJ00033` | alle Angemeldeten | Stände, Werkzeuglisten, Prüfberichte, `je_maschine` |
| `python ncprogramm.py lesen DATEI` | – | nur auslesen, ohne Datenbank (zum Ausprobieren mit echten Programmen) |
| `python ncprogramm.py --db … ablegen DATEI… [--maschine 7044]` | – | ablegen von der Kommandozeile |
| `python ncprogramm.py --db … ordner ORDNER [--maschine 7044]` | – | alle Programme eines Ordners registrieren; **liest nur, verschiebt nichts** |
| `python ncprogramm.py --db … uebertragen AJ00033 7044` / `zeigen AJ00033` | – | wie oben |

Bewusst nicht im Eingangsordner von `importe.py`, weil der verarbeitete Dateien ins Archiv verschiebt. Das wäre schon eine Entscheidung über den Speicherort. Sobald klar ist, wo die Programme nach dem Postprozessor landen, kann `ordner` regelmäßig über diesen Ordner laufen.

## 6a. Programmkopf (umgesetzt 15.12.2026)
- Beim Ablegen liest `ncprogramm.kopf()` die Kommentarzeilen `; SCHLÜSSEL: Wert` in den ersten 200 Zeilen (Esprit-Postprozessor, Format `docs/esprit-dateiformat-notizen.md`): Artikelnummer, Zeichnungsnummer, Zeichnungsindex, Maschine (daraus die Kostenstelle), Spannung, Postprozessor, Datum, Teilename, Kundennummer und das **Kürzel des Programmierers** aus AUTOR/ERSTELLDATUM (Entscheidung Anwender 16.12.2026; vorher wurde der Autor nie gespeichert). Teilename, Kundennummer und Autor bleiben in der FINDUS-Datenbank im Haus; keine Auswertung über Personen.
- **Zweites Format (16.12.2026):** Der Heidenhain-Postprozessor der Fräsmaschinen (DMU 50 eVo, Hermle) schreibt `; (ARTIKELNUMMER)(…)`, `; (AUTOR/ERSTELLDATUM)(… / 28-NOV-2024 - 10:17:13)` usw. und darunter `; Welche Maschine: DMU50EVO-BEST 7044/7046`. Beide Formate werden gelesen, Schlüssel ohne Rücksicht auf Groß-/Kleinschreibung. `-`/`---`/`()` = keine Angabe. Mehrere Kostenstellen → `maschinen`, jede passt. Nur ein Name ohne Kostenstelle („Hermle C250“) → Maschine wird nicht geprüft. Weitere Zeilen des Kopfs (Kunde, Material, Spannmittel, Einrichter/Datum, Werkzeugliste als Kommentar) werden bewusst nicht übernommen.
- Gespeichert am Stand (`staende[].kopf`) und am Programm (`kopf`, neuester Stand). Neue Fassung mit anderem Zeichnungsindex → Meldung „Zeichnungsindex C → D“.
- Abgleich mit jedem offenen Auftrag derselben NC-Nummer (`kopf_abgleich`): anderer Artikel oder Zeichnungsindex = Fehler. Im Prüfbericht und als Regel **DQ24** (läuft auch, wenn der Auftrag erst später kommt). Ohne Kopf wird nichts behauptet, nur ein Hinweis.
- **Maschine über die kinematische Gruppe (16.12.2026, Anwender):** Die zwei Buchstaben der NC-Nummer sind die kinematische Gruppe; innerhalb einer Gruppe laufen Programme 1:1 auf jeder Maschine. Der Auftragsexport liefert dazu `kin_gruppe` aus `ksv.ks_kinematic_group`. Andere Gruppe als das Programm = Warnung (`gruppe_abgleich`, **DQ25**, Prüfbericht, gelb im Auftrag), weil Maschinen manchmal ähnlich genug sind. Bekannt ähnliche Gruppen (`GRUPPEN_AEHNLICH`, bisher MillTap AR / DMP AE) nur Hinweis ohne Befund. Der Auftrag zeigt außerdem, wer programmiert hat (Prodat `a2w_ncby` → `nc_von`). Die Kostenstelle aus dem Kopf wird nur noch verglichen, wenn der Auftrag keine Gruppe trägt (alter Export).
- **`;VFSTART;` / `;VFENDE;`** sind Trigger an VF für Beginn/Ende des Zyklus (Stückzählung in VF). FINDUS ignoriert sie beim Lesen.
- Der Zeichnungsindex des Auftrags kommt, sobald der Prodat-Export eine Spalte `zeichnungsindex` liefert (`auftraege_import.py` liest sie schon).
- **Ziel (Anwender 15.12.2026):** Der Programmkopf ist ein Übergang. Wenn FINDUS dem Einrichter Artikel, Zeichnung mit Index, Spannung, Fotos und Werkzeugliste selbst zeigt (Auftrag → Block „Programm“), kann der Kopf im NC-Programm entfallen. Bis dahin liest FINDUS ihn mit und prüft ihn.

## 7. Übergang ohne harten Schnitt

1. **Parallellauf (ab jetzt möglich):** Programme laufen weiter über VF/WinTool. FINDUS liest zusätzlich den NC-Ordner (`ordner`, nur lesend). DQ23 zeigt, wo die eigene Liste von WinTool abweicht. DQ21 zeigt die Altprogramme mit Platznummern.
2. **Neue hyperMILL-Programme nur noch über FINDUS:** keine Werkzeuglisten mehr in WinTool. Der Werkzeugraum bekommt die FINDUS-Liste automatisch, sobald es keine WinTool-Liste gibt.
3. **Werkzeugdaten für hyperMILL/Esprit aus FINDUS** (Bereich 8). Danach fällt WinTool weg. VF fällt weg, sobald Übertragung zur Maschine (Bereich 7) und Zoller-Weg (Bereich 6) stehen.

## 8. Oberfläche für die Rolle Programmierer (Vorschlag, noch nicht gebaut)

Andere Rolle, anderes Gerät: Der Programmierer sitzt am **PC**, nicht am Regal. Die Ansichten sind deshalb breit, tabellarisch und mit Maus und Tastatur bedienbar. Scannen spielt hier kaum eine Rolle. Es bleibt eine App (Entscheidung 13.12.2026), mit einer eigenen Startseite für diese Rolle.

| Ansicht | Inhalt |
|---|---|
| **Startseite Programmierer** | Kacheln: Programm ablegen · Programme · Werkzeugkatalog · Meine Befunde (DQ01, 02, 06–10, 14, 20–23) |
| **Programm ablegen** | Datei ziehen oder auswählen, optional „zurück von Maschine“. Danach sofort Prüfbericht und Index, Änderung der Werkzeugliste gegenüber der Basis |
| **Programme** | Liste mit Suche nach NC-Nummer/Maschinenkürzel. Spalten: neuester Index, Maschinen mit Ampel (grün = neuester Stand, gelb = älterer Index), offene Befunde |
| **Programmansicht** | Zeitleiste der Stände (wer: Programmierer/Maschine X, Basis), Werkzeugliste mit Verfügbarkeit (Exemplare, wo sie gerade sind), Vergleich zweier Stände, „an Maschine übertragen“ |
| **Werkzeugkatalog** | Suche nach Ø, Länge, Typ, Aufnahme. Exemplare und Standort, Standardwerkzeug, in welchen Programmen das KPW vorkommt |
| **Magazinbelegung je Maschine** | Was steckt wo, damit möglichst wenig umgerüstet wird (sobald LSV2/OPC UA liefert, Bereich 7) |
| **KPW anlegen** | nur Programmierer (entschieden 13.12.2026): Stückliste, Messvorgabe, Ausspannlänge, Schnittdaten (Bereich 8) |

Zu klären: Reicht der Vergleich zweier Stände als Werkzeugliste, oder braucht es einen Textvergleich des NC-Codes? Letzterer geht nur, wenn FINDUS die Dateien speichert oder den Netzordner lesen darf.

## 9. Offen

- Wo landen die NC-Programme heute nach dem Postprozessor (WinTool-NC-Mappe oder Netzordner)?
- Kann der hyperMILL-Postprozessor eine Werkzeugtabelle als Begleitdatei ausgeben (Schnittzeit je Werkzeug, Mindest-Ausspannlänge)? Dann ergänzt FINDUS die Liste damit und gleicht sie mit den TOOL CALL-Sätzen ab.
- Speicherort der NC-Dateien (FINDUS oder Netzordner). Bewusst offen.
- Wie kommen die hyperMILL-Werkzeuglisten heute nach WinTool: von Hand oder über VF?
- Unterprogramme: deren Werkzeuge mitzählen, sobald FINDUS den Ordner kennt.
- Oberfläche (Abschnitt 8) mit dem Anwender abstimmen.
- Programmkopf: Schreibt der hyperMILL-Postprozessor (Heidenhain) einen Kopf? Wenn nicht, gilt der Abgleich nur für Esprit-Programme. Welche Prodat-Spalte trägt den Zeichnungsindex des Auftrags?
