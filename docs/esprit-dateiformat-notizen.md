# Dateiformate: ARC, ESPRIT, PRNX, GDML (Stand 23.11.2026)

Alles umgesetzt in `claude/werkzeuge/ruestblatt_extract.py` und `nc_analyse.py` (nur Python-Standardbibliothek + `gzip`). An ZN102421 getestet, Laufzeit unter 1 s.

## .arc (Sinumerik-Archiv aus dem EMCO-Postprozessor, Text, latin-1, CRLF)
- **Abschnitte beginnen mit `%_N_…`:** TOOLLIST_SPF, `1_<WPD>_JOB`, 1_MAIN_MPF (Kanal 1), 2_MAIN_MPF (Kanal 2), PARAMETER_SPF, MM05_SPF.
- **TOOLLIST_SPF:** Zeilen `; T="<ID>" <Bezeichnung>`, getrennt nach „WZG CH1“ und „WZG CH2“.
- **Programmkopf:** Kommentarzeilen `; MASCHINE:`, `ARTIKELNUMMER`, `TEILENAME`, `KUNDENNUMMER`, `ZEICHNUNGSNUMMER`, `ZEICHNUNGSINDEX`, `AUTOR/ERSTELLDATUM`, `SPANNUNG`, `POSTPROZESSOR`.
- **Rohteil:** `WORKPIECE(,"C",,"CYLINDER",64,<Zstart>,<Zende>,<…>,<Ø>)`.
- **Arbeitsgänge:** `GROUP_BEGIN(0,"NNN: <Name>",…)` … `GROUP_END`. In Kanal 1 steht ein Werkzeugwechsel `T="<ID>"` + `M06`, danach die Vorauswahl `T="<nächstes>"`; der erste T im Block ist das aktive Werkzeug. In Kanal 2 steht nur `T="<ID>"` (Revolver). Folge-AG ohne T erben das Werkzeug, außer PARKEN/UEBERGABE/LOESEN/ENTNEHMEN.
- **Bewegungen (für nc_analyse):**
  - G0/G1/G2/G3, Kreise mit I/J (G17) oder CR=, häufig Helix mit Z-Anteil.
  - DIAMON = X ist Durchmesser.
  - C-Achse über `C1=ACP()/ACN()`, Schwenken über CYCLE800, `FGROUP`/`TMCON`.
  - Bohrzyklen CYCLE81/82 als MCALL über Positionen.
  - Verweilzeit `G4 F<s>`: F ist hier Sekunden, nicht Vorschub.
- **Weitere Inhalte:** Schnittdaten `G94/G95/G96 S… M3/M4`, `LIMS=`, Spindelwahl `SETMS(n)`, Synchronisation `WAITM(n,1,2)`, Hochdruck `M=R57`, Halt `M0`.

## .esprit (ESPRIT-EDGE-Dokument, binär)
- **Eigener Container.** Die Abschnitte sind Unix-compress-Streams (LZW, Signatur `1F 9D 90`), entpacken mit `gzip -dc`. Beispiel: 36 Abschnitte, 2,6 MB → 8,3 MB.
- **3D-Modelle:** ein Abschnitt ist eine **Parasolid-Transmit-Datei (binär, .x_b)**. Kopf `**PARASOLID…`, `APPL=ESPRIT EDGE 2025.1`, Schema SCH_3600156_36001. Bei ZN102421 ist das der Abschnitt ab Offset 196632, 1,5 MB. Als .x_b gespeichert öffnet er sich in CAD-Programmen mit Parasolid-Import. Welche Körper drin sind (Fertigteil, Rohteil, Spannmittel), ist noch nicht geprüft.
- **Werkzeugtechnologie:** Klartext-Abschnitt (mit Null-Bytes) `BEGIN_PROCESS; …` / `BEGIN_OPERATION; <typ>; <WZ-ID>; 0;`. Parameter als `Name; Code; Wert; CAPTION; …`, Strings über `BEGIN_STRING; <code>;; :<text>`. Wichtig: ToolDiameter, CuttingLength, ToolLength, OverallLength, NumberOfFlutes, ToolNoseRadius, ToolOffsetX/Y/Z (Einstellmaß), NewCoolant, HolderHand, String 7 = Kommentar.
- **Werkzeugbaugruppen:** Binärabschnitt mit UTF-16-Strings (Präfix `FF FE FF` + Längenbyte), Reihenfolge Grundhalter → Zwischenstücke → Werkzeug-ID. Erkennbar daran, dass jede Werkzeug-ID genau einmal vorkommt.
- **Pfade der Halter-.gdml:** UTF-16 in einem eigenen Abschnitt.
- **Sonstiges:** Features/Geometrie (EspritGeometry/EspritFeatures-Properties), Maschinenmodell als boost-serialization-XML, CL-Daten, Bitmaps.

## .prnx (Esprit-Werkzeugreport)
- **DevExpress-Druckvorschau:** gzip-komprimiertes XML. Zeilen = `BrickType="Row"`, Spalten über die X-Position im Attribut `Rect`: Revolver 0, Station 149, Bild 213, ID 303, Art 561, Nr 917, Ø 997, Radius 1297, Längenkomp. 1597, Schneidenlänge 1747, Werkzeuglänge 2047, Ausführung 2347, Kommentar 2531.

## .gdml (Halter-/Adaptermodul)
- **XML:** `MachineComponent/Holder nodeName=…`, Montagepunkte `HolderAdapter HA_x` / `ToolAdapter TA_x` mit Translation.
- **Geometrie:** `FaceMesh/Binary` = base64, Kopf `BS_FaceMesh\0 2.0\0`, ab Byte 49 raw deflate. Die ersten 6 doubles sind die Hüllbox. Die Kontur ist nicht entschlüsselt.
