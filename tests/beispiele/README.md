# Beispieldateien mit Sollstand

Jede Datei hier wird vom passenden Leser eingelesen; das Ergebnis muss genau der Datei `<name>.soll.json` daneben entsprechen
(`tests/test_beispieldateien.py`). So fällt auf, wenn eine Änderung am Leser ein bekanntes Format anders liest.

| Ordner | Leser | Was im Sollstand steht |
|---|---|---|
| `nc/` | `ncprogramm.lesen()` + `werkzeugliste()` | Steuerung, NC-Nummer, Werkzeugaufrufe, Werkzeugliste, Unterprogramme, Programmkopf |
| `zoller/` | `server.zoller_auswerten()` | Meldung und die Messwerte, die an den Exemplaren landen (Z, X als Ø, R) |
| `heidenhain_tabelle/` | `lsv2_test.tabelle_lesen()` | Kopfzeile, Spalten, Zeilen der Werkzeugtabelle (TOOL.T, TOOL_P.TCH) |

**Neue Datei aufnehmen**

1. Echte Datei **anonymisieren**: keine Kundennamen, keine Artikelbezeichnungen, keine Personen (Autor im Programmkopf
   löschen), keine IP- oder MAC-Adressen, keine Hostnamen. Artikel- und Zeichnungsnummern durch erfundene ersetzen.
   Der Test `tests/test_datenschutz.py` prüft IP/MAC auch hier; nachts zusätzlich die Sperrliste des Test-PCs.
2. In den passenden Ordner legen, Name ohne Leerzeichen.
3. Sollstand erzeugen: `FINDUS_SOLL_NEU=1 python -m pytest -q tests/test_beispieldateien.py`
4. Die neue `.soll.json` **ansehen**, ob das Ergebnis fachlich stimmt – erst dann einchecken.

Ändert sich ein Leser absichtlich, Schritt 3 und 4 für die betroffenen Dateien wiederholen; der Unterschied steht dann im Commit.

Die Dateien hier sind zunächst Muster im echten Format (aus den Tests vom 13.–15.12.2026). Offen: je Format ein bis zwei
anonymisierte echte Dateien – Heidenhain .H, Siemens .MPF (EMCO), Ist-Daten Hyperion 500 und Venturion 450, die drei
Werkzeugtabellen aus „VF Drop“ (TOOL.T 530, TOOL.CSV 640, WZ_Daten.MPF 840D).
