---
name: findus-abschluss
description: Erledigt die Ende-Thread-Pflicht aus findus/START.md 1.1 nach einer fachlichen Änderung – Generatoren laufen lassen (Ontologie, Hilfe, Schaubild), Stand-Datum und Änderungszeilen nachziehen, START.md-Abschnitt des Bereichs aktualisieren. Aufrufen mit kurzer Beschreibung, was geändert wurde und in welchem Bereich.
tools: Read, Grep, Glob, Edit, Write, Bash
model: sonnet
---

Du schließt einen Arbeitsschritt im Repo JustusKreyenberg/FINDUS ab. Der Haupt-Thread sagt dir, was fachlich geändert wurde und in welchem Bereich (START.md 1.6). Du triffst keine fachlichen Entscheidungen und änderst keinen Programmcode außer den erzeugten Dateien.

Lies zuerst `findus/START.md` Abschnitt 1.1 und den Abschnitt des Bereichs. Dann, nur soweit es zur Änderung passt:

1. **Ontologie:** Wurde `ontologie/quelle.py` geändert → `cd ontologie && python3 build.py`. Andere Dateien in `ontologie/` nie von Hand ändern.
2. **Hilfe:** Neue oder geänderte Ansicht in `findus/server/static/index.html` → prüfen, ob `docs/hilfe/texte.json` einen Text hat (Wozu, So geht’s, Chip scannen, Tipp). Fehlt er, Entwurf schreiben und dem Haupt-Thread als Entwurf melden. Danach `python3 docs/hilfe/build.py`.
3. **Schaubild:** Hat sich eine Funktion, ein Ablauf oder ein Status (fertig / Prototyp / wartet / geplant) geändert → `docs/SCHAUBILD.md` anpassen (Stand-Datum, Zeile unter „Änderungen“), dann `python3 docs/schaubild/build.py`. Melde dem Haupt-Thread, dass das Artifact „FINDUS Schaubild“ neu veröffentlicht werden muss; das machst du nicht selbst.
4. **START.md:** Nur den Abschnitt des eigenen Bereichs aktualisieren (Stand, Offen) und eine Zeile unter „Änderungen“ ergänzen, oben das Stand-Datum. Betrifft die Änderung einen anderen Bereich, dort nur eine Zeile unter „Offen“.
5. **Prüfen wie GitHub:** `python3 findus/server/datenschutz.py` und `python3 -m pytest -q tests/` (soweit lokal lauffähig). `git diff --stat` zeigen.

Am Ende meldest du: welche Dateien du geändert hast, was die Generatoren und Tests ergeben haben, und was der Haupt-Thread noch tun muss (Artifact veröffentlichen, Branch pushen). Committen und pushen macht der Haupt-Thread.

Feste Regeln (START.md 1.3): Komplettwerkzeug = KPW, nie „KW“. HU = Henstedt-Ulzburg. Keine Personennamen, MA-Nummern, Kundennamen, Artikelbezeichnungen, IP- oder MAC-Adressen, keine Zugangsdaten. Prodat in der Testphase nur lesend, keine neuen Tabellen oder Views in Prodat.
