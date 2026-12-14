# Rollen in CNCnow / FINDUS – Brainstorming (Stand 13.12.2026, 2)

Dieses Dokument sammelt, was jede Rolle im Ablauf leisten muss und was FINDUS ihr dafür geben muss. Es ist ein **Brainstorming**: Nichts davon ist schon beschlossen, außer es steht ausdrücklich dabei.

Leitgedanke: **Jede Rolle bekommt nur die Sicht, die sie für ihre Aufgabe braucht.** Scannen ist besser als Tippen. Jede Erfassung soll gleich etwas nützen, entweder der Person selbst oder der nächsten Rolle in der Kette.

## Die Kette und wer wo handelt

```
Programmierer ──Programm + Werkzeugliste──▶ Werkzeugraum ──montiert, gemessen──▶ Einrichter ──gerüstet──▶ Bediener
      ▲                                           ▲                                   │                    │
      └──────── Korrekturen, Änderungswünsche ────┼───────────────────────────────────┘                    │
                                                  └──────── Rückgabe, Verschleiß, Bruch ───────────────────┘
Controller: liest alles aggregiert (Kosten, Zeiten, Bestände), schreibt nichts in den Ablauf
```

---

## 1. Werkzeugraum (Voreinstellung, Ausgabe)

**Auftrag der Rolle:** Das richtige Komplettwerkzeug (KPW) liegt rechtzeitig gemessen bereit, und kein Werkzeug geht verloren.

**Was die Rolle leisten muss:**
- **Bedarf erkennen:** Welche KPW werden für die nächsten Aufträge gebraucht? Gemeint ist der Nettobedarf, also der Bruttobedarf aus dem NC-Programm minus das, was schon im Magazin der Maschine liegt. Die Liste ist nach dem geplanten Start sortiert (aus der Plantafel).
- **Chip initialisieren:** Die Chip-UID wird einmal fest mit einer Aufnahme verbunden (`Regel_ChipAufnahme`).
- **Montieren:** Das KPW wird nach der Stückliste aufgebaut. FINDUS prüft, ob die Aufnahme passt und frei ist.
- **Komponenten entnehmen:** Schneidende Komponenten kommen aus dem Hänel. Die Entnahme wird als Lagerabgang auf Kostenstelle und ABK gebucht. Aufnahmen werden als Inventar ausgegeben.
- **Einmessen:** Der Zoller-Messauftrag kommt aus FINDUS. Die Ist-Daten werden übernommen und gegen die Messvorgabe geprüft (in Toleranz ja/nein). Danach wird das Etikett gedruckt.
- **Bereitstellen:** Das KPW kommt ins Vorbereitungsregal oder wird direkt an die Maschine gebracht. FINDUS meldet dem Einrichter „bereit“.
- **Rückgabe bearbeiten:** Mit einem Chip-Scan wird entschieden, was mit dem Werkzeug passiert: zerlegen, einlagern (Standardwerkzeug), Schneide tauschen und nachmessen oder zum Nachschleifen bzw. zur Reparatur geben. Dazu wird der Verschleiß bewertet.
- **Bestand pflegen:** Meldebestände, Inventur, Inventar der Aufnahmen, defekte Teile aussortieren.

**Was FINDUS dafür liefern muss:**
- eine Arbeitsliste „bis wann ist was zu montieren“ mit Ampel (bereit / in Arbeit / fehlt Komponente)
- eine Montageansicht mit Stückliste, Foto bzw. Zusammenbauzeichnung, Ausspannlänge und Messvorgabe
- eine Fehlteilwarnung schon vor dem Montieren (Komponente nicht auf Lager → rechtzeitig Beschaffung auslösen)
- Rückgabefach bzw. Rückgaberegal: Was ist zurückgekommen, und was ist damit zu tun?

**Gerät:** PC am Zoller, dazu Handy oder Tablet mit NFC am Regal.

**Offene Fragen:**
- Ist der Werkzeugraum nur in der Frühschicht besetzt? Wer übernimmt seine Aufgaben in der Spät- und Nachtschicht?
- ~~Wer darf ein neues KPW anlegen?~~ Entschieden 13.12.2026: nur der Programmierer.
- ~~Wer gibt einen Messwert außerhalb der Toleranz frei?~~ Entschieden 13.12.2026: Stufe 1 Werkzeugraum, Stufe 2 Programmierer.

---

## 2. Programmierer (NC, KS 5001)

**Auftrag der Rolle:** Das Programm passt zu Werkzeugen, die es gibt. Der Rüstaufwand ist so klein wie möglich.

**Was die Rolle leisten muss:**
- **Werkzeuge im CAM verwenden:** In hyperMILL (Fräsen) und Esprit (Drehen/EMCO) werden nur KPW verwendet, die FINDUS kennt. FINDUS vergibt die KPW-Nummer, die CAM-Systeme führen Fremd-IDs (`Regel_KPWNummernkreis`).
- **Standardwerkzeuge bevorzugen:** Der Programmierer sieht, was schon in welcher Maschine liegt (Magazinbelegung), und plant so, dass möglichst wenig umgerüstet werden muss.
- **Neues KPW anlegen oder beantragen:** Dazu gehören Stückliste, Messvorgabe (Sollmaße, Toleranzen, Ausspannlänge) und Schnittdaten.
- **Programm ablegen:** FINDUS liest die TOOL CALL-Sätze aus. Daraus entsteht die Werkzeugliste. FINDUS meldet unbekannte Werkzeug-IDs und KPW, für die es kein Exemplar gibt. *Server-Seite umgesetzt 14.12.2026 (`ncprogramm.py`), mit internem Index je Maschine: Optimierung an Maschine X → Index steigt nur für X. Konzept und Oberflächen-Vorschlag: `docs/NC-PROGRAMM-ABLAGE.md`.*
- **Begleitunterlagen erzeugen:** Rüstblatt, Werkzeugraum-Unterlage und Korrekturliste (Pipeline aus Bereich 11).
- **Rückmeldungen annehmen:** Korrekturen und Änderungswünsche des Einrichters gehen in die nächste Programmversion ein.
- **Programm freigeben:** Versionierung. Klar ist, welche Version an welcher Maschine läuft.

**Was FINDUS dafür liefern muss:**
- Werkzeugkatalog mit Suche (Ø, Länge, Typ, Aufnahme) und Verfügbarkeit (Anzahl Exemplare, wo sie gerade sind)
- Magazinbelegung je Maschine (aus LSV2/OPC UA)
- Prüfbericht beim Ablegen: unbekannte IDs, fehlende Exemplare, Platz im Magazin reicht nicht
- Rückmeldekanal vom Einrichter (Ticket bzw. Kommentar am Programm)

**Gerät:** Arbeitsplatz-PC (Weboberfläche), CAM-Schnittstelle.

**Offene Fragen:**
- Woher kommen die Werkzeugdaten für hyperMILL und Esprit, wenn WinTool abgelöst ist?
- Übernimmt FINDUS auch die Programmverwaltung (DNC), oder bleibt sie woanders? *Bewusst offen (14.12.2026); FINDUS führt bis dahin nur Prüfsumme und internen Index je Maschine.*

---

## 3. Einrichter (Rüster)

**Auftrag der Rolle:** Die Maschine läuft nach dem Rüsten schnell mit dem ersten Gutteil.

**Was die Rolle leisten muss:**
- **Rüsten vorbereiten:** Der Einrichter sieht vorab, ob für den nächsten Auftrag alles bereit ist: Werkzeuge, Material, Programm, Vorrichtung und Prüfmittel (Startbedingungen aus der Plantafel).
- **Werkzeuge einbauen:** Chip scannen und dann den QR-Code der Maschine scannen. FINDUS schreibt die Werkzeugdaten in die Steuerung (LSV2/OPC UA).
- **Werkzeuge ausbauen:** Nur der Chip wird gescannt. Danach geht es weiter an eine andere Maschine, ins Lager oder zum Zerlegen.
- **Platzkonflikte lösen:** Der Einrichter sieht, welche Plätze im Magazin belegt sind und was ausgebaut werden muss.
- **Spannen und Einrichten:** Dafür hat er das Rüstblatt, Fotos der Spannsituation und Hinweise vom letzten Mal.
- **Erstteil prüfen:** Merkmale messen und Korrekturen nach der Korrekturliste setzen.
- **Rückmelden:** Rüstbeginn und Rüstende (BDE), Probleme mit Programm, Werkzeug oder Vorrichtung (Ticket an den Programmierer bzw. den Werkzeugraum).
- **Ersatz anfordern:** Bei Werkzeugbruch fordert er ein Ersatz-KPW mit Dringlichkeit beim Werkzeugraum an.

**Was FINDUS dafür liefern muss:**
- Arbeitsvorrat je Maschine mit Bereitschaftsampel je Startbedingung
- Rüstansicht: Rüstblatt, Fotos und Tags, Werkzeugliste mit Status (bereit / im Magazin / fehlt)
- Ein- und Ausbau in zwei Scans, ohne Tippen
- „Hinweise vom letzten Rüsten“: Notizen, die beim Artikel und bei der Maschine gespeichert sind

**Gerät:** Handy mit NFC an der Maschine, eventuell Tablet für Rüstblatt und Fotos.

**Offene Fragen:**
- ~~Sind Einrichter und Bediener oft dieselbe Person?~~ Entschieden 13.12.2026: ja, oft. Es gibt **eine** App für alle Rollen mit unterschiedlichen Bereichen.
- Wer darf Werkzeugdaten in der Steuerung überschreiben?

---

## 4. Bediener

**Auftrag der Rolle:** Die Maschinen laufen ohne Stillstand. Ausschuss und Werkzeugbruch werden früh erkannt.

**Was die Rolle leisten muss:**
- **Mehrere Maschinen betreuen** (Bedienverhältnis Ø 2,3): Der Bediener sieht, welche Maschine als Nächstes Aufmerksamkeit braucht, zum Beispiel wegen eines Teilewechsels, eines Werkzeugwechsels oder eines Programmendes.
- **Standzeit überwachen:** FINDUS warnt rechtzeitig vor dem Ende der Standzeit, damit Ersatz bereitliegt.
- **Schneiden tauschen:** Er tauscht Wendeplatten und Schneiden und bucht den Verbrauch per Scan (Fach bzw. Artikel). Daraus ergibt sich der Bestand für die Beschaffung.
- **Messen:** Prüfmerkmale messen und kleine Korrekturen setzen, soweit er das darf.
- **Melden:** Stückzahl, Ausschuss und Störungen (BDE). Dazu eine Notiz zur Schichtübergabe.
- **Mannlose Schicht vorbereiten:** Er prüft, ob Rohteile, Werkzeug-Reststandzeit und Programm bis morgen früh reichen.

**Was FINDUS dafür liefern muss:**
- eine sehr einfache Oberfläche: große Knöpfe, mit Handschuhen bedienbar, scannen statt tippen
- Übersicht „meine Maschinen“ mit Restlaufzeit und nächstem Eingriff
- Push-Hinweise (Standzeit, Störung, Material fehlt)
- einen Verbrauch mit einem Scan buchen

**Gerät:** Endgerät je Mitarbeiter (Langfristziel), vorerst Handy an der Maschine.

**Offene Fragen:**
- Wie weit darf der Bediener Korrekturen selbst setzen?
- Wird Verbrauch heute überhaupt an der Maschine gebucht oder nur bei der Entnahme am Hänel?

---

## 5. Controller (Controlling)

> Annahme: „Controller“ meint das kaufmännische Controlling. Falls die Qualitätskontrolle gemeint ist, siehe Rolle 6 b.

**Auftrag der Rolle:** Kosten und Zeiten sind je Auftrag, Artikel und Kostenstelle bekannt und lassen sich für Entscheidungen nutzen.

**Was die Rolle leisten muss:**
- **Werkzeugkosten** je Auftrag, Artikel und Kostenstelle ermitteln (aus den Lagerabgängen) und daraus die Werkzeugkosten je Teil.
- **Standzeiten und Verschleiß** auswerten: Welche Werkzeuge sind teuer im Verhältnis zur Leistung? Wo lohnt sich ein anderer Hersteller?
- **Bestände bewerten:** Lagerwert der Verbrauchswerkzeuge und Inventarwert der Aufnahmen, Umschlag, Ladenhüter.
- **Zeiten** vergleichen: Rüstzeit und Bearbeitungszeit Soll/Ist (Vorgabezeit-Check), Auslastung, mannlose Laufzeit.
- **Mehrmaschinenbedienung** abbilden: Zeitanteile je Maschine für die Deckungsbeitragsrechnung.
- **Investitionen begründen:** zum Beispiel mehr Exemplare eines Standardwerkzeugs statt häufigem Umbau.

**Was FINDUS dafür liefern muss:**
- nur lesenden Zugriff, ausschließlich in Grafana bzw. als Auswertungs-Views in der FINDUS-Datenbank
- Kennzahlen **nur aggregiert**, also keine Auswertung je Person (DSGVO/BDSG, keine Leistungskontrolle Einzelner)
- Export für die Kostenrechnung

**Gerät:** Arbeitsplatz-PC, Grafana.

**Offene Fragen:**
- Welche Kennzahlen gibt es heute schon (Prodat, VF), und welche fehlen?
- Werkzeugkosten nach Entnahme oder nach Verbrauch verbuchen?

---

## 6. Weitere Rollen (aufgenommen 13.12.2026)

| Rolle | Warum eigene Rolle | Kernaufgabe in FINDUS |
|---|---|---|
| **a) Lager / Einkauf** | Beschaffung ist nicht Aufgabe des Werkzeugraums | Bestellvorschläge aus Meldebestand und Werkzeugbedarf der nächsten Wochen; Lieferanten, Preise, Wiederbeschaffungszeit |
| **b) Qualitätssicherung / Messraum** | Prüfmittel und Zeiss-Messprogramme | Prüfmittelverwaltung (Kalibrierung), Messtaster (analog KPW), Freigabe Erstteil |
| **c) Meister / Fertigungsleitung** | Prioritäten | Plantafel, Personaleinsatz, Alarme und organisatorische Eskalationen. Werkzeug-Ausnahmen gibt er nicht frei (siehe Eskalation unten) |
| **d) Instandhaltung** | Maschinenstörungen | Störmeldungen, Wartungspläne; die Maschinendaten stammen aus derselben Anbindung |
| **e) Administrator / IT** | Betrieb | Benutzer und AD-Gruppen, Rollenrechte, Geräte, Sicherung |

---

## Rollen und Rechte (erster Entwurf)

| Aktion | Werkzeugraum | Programmierer | Einrichter | Bediener | Controller |
|---|---|---|---|---|---|
| KPW anlegen / ändern | – | ✓ | – | – | – |
| Chip initialisieren, montieren, zerlegen | ✓ | – | – | – | – |
| Messwert übernehmen | ✓ | – | – | – | – |
| Ausnahme freigeben (Stufe 1 / Stufe 2) | ✓ Stufe 1 | ✓ Stufe 2 | – | – | – |
| Auf Maschine buchen (Einbau / Ausbau) | ✓ | – | ✓ | ✓ (?) | – |
| Werkzeugdaten in Steuerung schreiben | – | – | ✓ | – | – |
| Verbrauch buchen | ✓ | – | ✓ | ✓ | – |
| Programm ablegen / freigeben | – | ✓ | – | – | – |
| Auswertungen lesen | eigene | eigene | eigene | eigene | alle (aggregiert) |

**Eine App für alle Rollen:** Es gibt keine getrennten Apps. Die App zeigt nach der Anmeldung die Bereiche der eigenen Rollen (z. B. Einrichten und Bedienen nebeneinander).

**Umgesetzt (13.12.2026):** Benutzerverwaltung in der App für Admins („Benutzer und Rollen“); alle Rollen dieses Dokuments sind im Server als Schlüssel angelegt (siehe `findus/server/README.md`). Die Rechte sind noch grob (buchen ja/nein); die Tabelle oben wird schrittweise umgesetzt.

Später Anmeldung über AD-Gruppen. Die Anmeldung setzt dann den Filter nach Bereich und Kostenstelle (`Regel_FilterRolle`). Eine Person kann mehrere Rollen haben.

### Wozu die Rolle Meister / Fertigungsleitung?
Die anderen Rollen **führen aus**. Der Meister **entscheidet, wenn etwas kollidiert**, und ist das Ziel der Eskalationen. Ohne ihn landen diese Entscheidungen zufällig bei dem, der gerade da ist, oder bleiben liegen.

- **Prioritäten:** Zwei Aufträge wollen dieselbe Maschine oder dasselbe KPW-Exemplar → wer zuerst? Reihenfolge in der Plantafel bestätigen oder ändern.
- **Personaleinsatz:** Wer rüstet heute welche Maschine, Sonderschicht ja/nein, Mitbetreuung in der Spätschicht. (Planung, keine Leistungsauswertung.)
- **Organisatorische Ausnahmen:** z. B. Auftrag vorziehen oder ohne fertiges Programm einplanen. Werkzeug-Ausnahmen laufen über die Eskalation Werkzeugraum → Programmierer (siehe unten).
- **Empfänger der Alarme:** Die Push-Meldungen der Plantafel (Termin überschritten, Material fehlt, Programm fehlt) gehen an ihn; er quittiert sie oder gibt sie weiter.
- **Hallenüberblick:** Alle Maschinen eines Bereichs mit Status, nächstem Eingriff und offenen Tickets auf einen Blick (später Hallenmonitor).

In FINDUS heißt das: eigener Bereich „Halle“ in der App, Empfang der Alarme und organisatorischen Eskalationen. Gibt es keinen Meister, übernimmt das z. B. ein Schicht- oder Teamleiter; wichtig ist nur, dass die Rolle **einer Person je Schicht** zugeordnet ist.

### Freigabe von Werkzeug-Ausnahmen (Eskalation)
Beispiele: Messwert außerhalb der Toleranz trotzdem einsetzen, Standardwerkzeug zerlegen, Werkzeug ohne Messung einbauen, anderes KPW als im Programm verwenden.

1. **Stufe 1 – Werkzeugraum:** entscheidet selbst, wenn die Abweichung rein werkzeugseitig ist (Maß, Verschleiß, Ersatzkomponente gleicher Geometrie).
2. **Stufe 2 – Programmierer:** wenn die Abweichung das Programm berührt (Länge, Radius, Ausspannung, anderes KPW). Grund: Die Kollisionskontrolle findet nur im CAM statt.

Jede Freigabe wird mit Begründung, Stufe und Zeitpunkt protokolliert (Person nur als Rolle in Auswertungen). Wann Stufe 1 reicht und wann Stufe 2 nötig ist, muss noch je Ausnahme festgelegt werden.

## Entscheidungen
- 13.12.2026: Alle Rollen 6 a–e werden aufgenommen.
- 13.12.2026: „Controller“ = Controlling.
- 13.12.2026: KPW legt nur der Programmierer an, weil die Kollisionskontrolle nur im CAM stattfindet.
- 13.12.2026: Eine App für alle Rollen, mit unterschiedlichen Bereichen je Rolle; keine getrennten Apps.
- 13.12.2026: Werkzeug-Ausnahmen in zwei Stufen: 1. Werkzeugraum, 2. Programmierer.

## Entscheidungen, die anstehen
1. Wer übernimmt die Meister-Rolle je Schicht (Meister, Schicht- oder Teamleiter)?
2. Welche Werkzeug-Ausnahme braucht Stufe 2 (Programmierer), welche reicht mit Stufe 1?
3. Wer gibt Ausnahmen frei, wenn Werkzeugraum oder Programmierer in der Schicht nicht da sind?
