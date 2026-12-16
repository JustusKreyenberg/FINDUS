# Befund „VF Drop“ – was ValueFacturing (VF3 / MR CM3Core) heute tut (Stand 15.12.2026)

Quelle: Ordner `Desktop\Claude\Findus\VF Drop` (nur gelesen). Inhalt: VF-Konfiguration `CM3Core_Config` (Config-XML, JScripts, Razor-Vorlagen, C#-Skripte), VF-Paket 03.01.001.01 (+ ChangeLog), vier SQL-Server-Sicherungen vom 10.12.2026, Installationsdateien Heidenhain DNC 1.7.1 und Siemens MotionControl, drei Beispiel-Werkzeugtabellen (.txt).
**Nicht übernommen:** IP-Adressen, Zugangsdaten, Personennamen (stehen teils im Klartext in den Dateien, siehe Abschnitt 9).

Betrifft die Bereiche 7 (Maschine), 6 (Zoller), 8 (Werkzeugdaten), 10 (VF-Ablösung), 12 (MDE/Plantafel).

---

## 1. Maschinen in VF (Id = KST)

| KST | Maschine | Werk | Steuerung | Plätze | Programmgruppe | Werkzeugdaten-Weg in VF |
|---|---|---|---|---|---|---|
| 7035 | DMC 635 V mit Roboter | HU | iTNC 530 | 30 | AF | TOOL.T über DNC („TNCTable_1.4.4“) |
| 7044 | DMU 50 eVo mit Bestücker | HU | iTNC 530 | 30 | AC | TOOL.T über DNC |
| 7137 | DMU 60 eVo mit Roboter | HU | iTNC 530 | 120 | AN | TOOL.T über DNC |
| 7173 | DMU 60 eVo | HU | TNC 640 | 60 | AT | TOOL.CSV nach `TNC:\system\tooltab` („JHDataAccess“) |
| 7207 | DMU 40 eVo mit Bestücker | HU | TNC 640 | 60 | AY | TOOL.CSV (NC-Ordner früher `TNC:\robo2go`) |
| 7223 | DMU 40 eVo mit Bestücker | HU | TNC 640 | 60 | AY | TOOL.CSV |
| 7033 | DMC 60 H linear | HU | 840D Powerline | 60 | AG | Programm `WZ_DATEN.WPD\WZ_Daten.MPF` |
| 7193, 7194, 7232 | EMCO Hyperturn 65 | HU | 840D sl | 40 | AU | `WZ_Daten` (EMCO-Vorlage, Magazin „1“) |
| 7166, 7167 | MillTap 700 | HU | 840D sl | 25 (BBT30) | AR | `WZ_Daten.MPF`, platzlos |
| 7087 | DMP 70 | HU | 840D sl | 25 (BBT30) | AE | `WZ_Daten.MPF`, platzlos |
| 7088 | DMP 70 | Nordst. | 840D sl | 25 | AE (Gruppe in Metadaten: AR – Widerspruch) | wie 7087 |
| 7028, 7052, 7055, 7051, 7127, 7186, 7190 | DMF/DMU/DMC | Nordst. | iTNC 530 | 30–120 | AJ, AI, AH, AO, AQ, AX, AK | TOOL.T über DNC |
| 7143, 7191, 7192, 7246–7248, 7249, 7271, 7276 | DMC/DMU/Hermle/DMF | Nordst. | TNC 640 | 30–183 | AL, AA, AB, BD, BC, BE | TOOL.CSV |
| 7061, 7169 | Star SR-20R II / SR-32 | Nordst. | Fanuc 18i / 32i | – | BB, BA | nur DNC, keine Werkzeugdaten |

- Alle HSK-A63 außer MillTap/DMP 70 (BBT30) und EMCO (VDI 30 / HSK-T63).
- **Füllt die Lücke aus Bereich 7:** In Prodat fehlte die Steuerung für 7087, 7173, 7207, 7223 → laut VF 840D sl, TNC 640, TNC 640, TNC 640. (7093, 7158, 7159, 7221 kennt VF nicht.)
- **Programmgruppe = die zwei Buchstaben der NC-Nummer** (`AF00033` → 7035). Bestätigt `Regel_NCNummer`; die Tabelle oben ist die Zuordnung Kürzel ↔ Maschine.

## 2. Werkzeugaufruf: Name statt Platz (bestätigt)
- VF schreibt die Werkzeugtabelle mit **T = Platz** (fortlaufend, nach KPW sortiert, ab 4 bzw. 1) und **NAME = KPW-ID**. Beispiel 7044: T 4 → 10061, T 5 → 10107 …
- Die NC-Programme rufen **per Name** auf: Heidenhain `TOOL CALL "12345"`, Siemens `T="12345"` (genau 5 Ziffern, so prüft der VF-Parser). Siemens legt Werkzeuge mit `NEWT("12345")` an, platzlos.
- Folge für FINDUS: Die Aussage „T-Nummer = KPW-Nummer“ in Bereich 7 genauer fassen: **Werkzeugname = KPW-ID**; die T-Nummer/Platznummer vergibt der Schreiber der Tabelle. `Regel_ToolCallName` ist damit belegt; `ncprogramm.py` erkennt beides.
- Mehrere Korrekturen je Schneide → Index-Zeilen `T.1`, `T.2` (aus WinTool `PROG` = Korrekturschalterliste, „|“-getrennt).

## 3. Was VF in die Werkzeugtabelle schreibt (Heidenhain)
Rechenkette je Schneide: WinTool-Sollwerte + Zoller-Istwerte → **Berechnungsvorschrift** → Ergebnis X/Z/R → maschinenspezifische Felder.

| Feld | Herkunft (Fräsmaschinen) |
|---|---|
| L | Zoller `Laenge1` (Regel ZLaenge1) |
| R | Fräser: Zoller `Quer` als Radius (RQuerVollRadius). **Bohrer (FV 1), Kugel-/Torusfräser Klasse 5005 mit Schneidenform 5/8, Fasen 5007 mit Form 4/5: R = WinTool-Ø/2** (nicht gemessen). Klassen 020105/020111: R = Ø2/2 |
| R2 | Torus (5005): min(R gemessen, Eckenradius); 5001/5012 mit Radius: Eckenradius; sonst 0 |
| DOC | KPW-Bezeichnung (530: 15 Zeichen, 640: 31) |
| CUT. | Zähnezahl · TIME2 = Standzeit (WinTool `TOOLLIFE`) |
| DIRECT. | Drehrichtung WinTool `SENSE`: 3 → „+“, sonst „−“ |
| PLC | Bit 1 Innenkühlung immer an; Messtaster (5017): Bit 4 Infrarot an, Kühlung aus, Bit 2 Drehzahl sperren; Bruchkontrolle-Bit bewusst aus (läuft übers Programm). TNC 640: als Zahl 0–4 |
| LBREAK/RBREAK | Bohren 0,1/0; Fräsen 0,1/0,5; **7044: 0,9/0** |
| TYP | 530: DRILL, TAP, REAM, MILL, MILL_FACE … · 640: Nummer (1 Bohrer, 4 Zentrier, 9/10/12 Schrupp/Schlicht/Tiefen, 14 Stirn, 15/18 Gewindefräser, 21 Taster) |
| PTYP | Größenklasse je Maschine aus Länge + Quer + Kollisions-Ø (+ Kennzeichen Handwerkzeug) |
| ANGLE | Eintauchwinkel: zentrumsschneidend 90°, 5001/5005 6°, Planfräser 3° |
| T-ANGLE, PITCH, LCUTS, LIFTOFF (640) | Spitzenwinkel, Steigung, Schneidenlänge, LIFTOFF „N“ bei Rückwärtssenker/Taster |
| DL/DR | immer 0 |

Prüfungen, die VF vor dem Schreiben macht: Länge 0 → Abbruch; R < 0 bei Fräsern → Fehler; Gewicht > 6 kg an 7035 → Fehler. Siemens: Werkzeug schon vorhanden → `MSG` + `M0`, nicht überschreiben.

Die vollständigen Regeln liegen in `JScripts/MachineSpecificData/Common/*.js` und `Templates/MachineSpecificData/<KST>/`. **Vorschlag:** in FINDUS als ein Modul „Werkzeugtabelle je Steuerung“ nachbauen und gegen die drei Beispieltabellen testen (Ausgabe muss zeilengleich sein).

## 4. WinTool-Klassen → Werkzeugklasse / Fertigungsverfahren
VF ordnet die WinTool-Klasse (`CLASSES.NAME`, 6-stellig) einer Werkzeugklasse (WGK) und einem Fertigungsverfahren (FV: 1 Bohren, 4 Drehen, 5 Fräsen) zu, z. B. 0101xx → 1001 Bohrer, 010103 → 1003 Flachsenker, 0301xx → 1004 Gewindebohrer, 0103xx → 1005 Reibahle, 0106xx → 1008 Ausspindeln, 010402 → 1010 Kegelsenker, 020101/02/07 … → 5001 Fräser, 0202xx → 5002/5003 Planfräser, 020103/09 → 5005 Torus/Kugel, 020104/05/10/11 → 5007 Fasen/Zentrieren, 0302xx → 5010 Gewindefräser, 5017 Messtaster, 4xxx Drehwerkzeuge. Quelle `Global/Common/WerkzeugGruppenKlasseundFertigungsVerfahren.js` → für die FINDUS-Typ-Knöpfe und die Suche (Bereich 4/8) übernehmen.

## 5. WinTool-Felder (Bedeutung laut VF-Mapping)
Komplettwerkzeug `TOOLS`: DMC Ø, DA Ø2, R1 Eckenradius, CARC Spitzenwinkel, TEETH Zähne, SENSE Drehrichtung, COOLENTTYPE Kühlung, TOOLLIFE Standzeit, P Steigung, CLENGTH Schneidenlänge/Stechtiefe, X1MIN/MAX · Z1MIN/MAX · R1MIN/MAX Toleranzen, C12 Dmin, C13 Schneidenlänge min, C10/C15 Messfenster, SIEMENSTYPE, WEIGHT, DESIGN werksinterne Bezeichnung.
Schneide: Z → XS, X → YS, **PROG Korrekturschalterliste**, AWV theoretischer Ø, **FOCUS Schneidenform**, MEASURE, RANGE Schneidenlage, **ABSOLUTE Fertigungsverfahren**, FORM Schneidenradius.
Komponente `PARTS`: UNR Artikelnummer, UID EDV-Nr., MID Bestellnummer, ADAPTER/CUTTER/NAMEGIVING Kennzeichen, MATCHSIZE1 Schaft, LENGTH, U9 max. Drehzahl. `TOOLPARTS.ADJZVAL` Ausspannlänge, `HOW` Hinweis.
→ Abgleich mit `wintool_import.py` (Bereich 8): FOCUS/ABSOLUTE/PROG sind die Felder, die für die Tabelle gebraucht werden.

## 6. NC-Programme (beantwortet offenen Punkt in Bereich 10 teilweise)
- NC-Programme liegen in **WinTool-NC-Mappen** (Datenbank WTData): Dateiart „10 NC-Code“ (Original), „11 Opt Code“ (an der Maschine geändert, zurückgesichert). Dokumente: 30 Zeichnung, 50 Rüstblatt, 60 Fotos, 61 Fotos VF; VF legt seine Werkzeugliste als „40 WZ Liste“ ab.
- EMCO (Gruppe AU) zusätzlich über einen Austauschordner „AU_Post_Container“ auf dem WinTool-Share.
- Zurückgesendete Programme vergleicht VF und **sperrt automatisch** bei kritischen Änderungen: Werkzeugaufruf, Drehzahl, Vorschub, Gliederung, andere Zeilenzahl. Gründe-Liste: Drehzahl / Nullpunkte / Werkzeugaufruf verändert. → Vorbild für DQ22 / internen Index in `ncprogramm.py`.
- An die Maschine: Heidenhain nach `TNC:\VFDNC` (höchstens 10 Programme), Siemens `\WKS.DIR` (20–150).
- Für 7052, 7127, 7190 erzeugt VF einen Programmkopf mit Werkzeugliste und `TOOL DEF`/`TOOL CALL "…"`-Folge (Vorladen).

## 7. Zoller (Bereich 6)
- Zwei Geräte: „Zoller-Hyp-1“ (Hyperion, HU, KST 7229, horizontal) und „Zoller-Vent-1“ (Venturion, Norderstedt, KST 7202, vertikal), Arbeitslisten IS1 Norderstedt / IS2 HU. Software „Pilot“.
- Beim Venturion dreht VF das Vorzeichen von Quer um, wenn die Schneide „Quer-Orientierung tauschen“ hat.
- Die Erzeugung der Soll-Daten (Messprogramm, Schneidenform, Messfenster, Suchlauf, Toleranzen, Adapterwahl, Sortierung nach Zoller-Adapter/Mehrfachhalter) steht in `JScripts/SettingProgram/Common/Zoller*.js` und `Templates/SettingProgram/Common/Zoller/Pilot/…` → Vorlage, falls FINDUS die Messvorgaben selbst vollständiger erzeugen soll.

## 8. Weiteres
- **MDE:** Heidenhain-Livedaten in VF abgeschaltet, Siemens aktiv (Logdatei `LIVEDATA.MPF`). Standby nach 240 s ohne Spindel, offline nach 10 min. Stillstandsgründe (OEE): Geplanter Stillstand, Rüsten, Fehlendes Werkzeug, Fehlendes Material, Störung elektrisch, Selbstkontrolle/QS-Freigabe … → Bereich 12 / BDE-Idee.
- **Ersatzwerkzeug-Gründe:** Werkzeugbruch, Werkzeug fehlt, Verschleiß → passt zum Ausbau-Ablauf und zu „Neu einmessen nur nach Bruch“ (Bereich 4).
- **Lager in VF:** Kardex-Shuttles (Werk 1) nur als Mock angebunden, nicht in Betrieb.
- **Prodat-Rückmeldung von VF:** nur Mock (keine echte Schnittstelle).
- **Datenbank-Sicherungen** (Machine 98 MB, NcHandling 2 MB, ToolHandling 4 MB, Schema): komprimierte SQL-Server-2016-Sicherungen, ohne Wiederherstellung in einen SQL Server nicht lesbar. ToolHandling enthält vermutlich Messaufträge/Istdaten der Vergangenheit → nur nötig, wenn Altdaten übernommen werden sollen (Bereich 10).
- Heidenhain DNC 1.7.1 ist die (lizenzierte) Bibliothek, über die VF die Tabellen schreibt. FINDUS bleibt beim LSV2-Weg (Bereich 7).

## 8a. Zyklus-Trigger im NC-Programm (Anwender 16.12.2026)
- In den Fräsprogrammen stehen `;VFSTART;(BITTE NICHT LOESCHEN)` vor dem Hauptprogramm und `;VFENDE;` am Ende. Beim Abarbeiten wird ein Trigger an VF gemeldet, damit VF weiß, wann ein Zyklus beginnt und endet, und die Stückzahl explizit zählt.
- Folge für die Ablösung: Wer die Zykluszählung weiter braucht (Stück je Werkzeugeinsatz, Controlling), muss sie aus der Steuerung lesen (Bereich 7, LSV2/OPC UA) oder aus den Prodat-Rückmeldungen nehmen (heute `prodat_rueckmeldungen.sql`). Die Marken selbst stören nicht (Kommentare).

## 9. Hinweis Sicherheit / Datenschutz
Die Konfiguration enthält im Klartext: SQL-Zugang zur WinTool-Datenbank, Windows-Konten mit Passwort für Maschinen-PCs, IP-Adressen aller Maschinen und Namen von Meistern. Der Ordner liegt in OneDrive. Empfehlung: Ordner nach der Auswertung aus OneDrive nehmen oder Zugriff einschränken; die Passwörter sollte die IT ohnehin ändern, da sie in Dateien stehen.

**IP-Adressen der Maschinen (Anwender 15.12.2026):** Sie werden für die Maschinenanbindung gebraucht, stehen aber nicht in diesem Befund, nicht im Repo und nicht im Chat. Ein Skript auf dem FINDUS-Server liest sie später selbst aus: Hauptquelle sind die Prodat-Kostenstellenparameter (wie `prodat_maschinen.sql`, nur ohne Maske); wo Prodat keine Adresse hat, ersatzweise die VF-Konfiguration. Ergebnis nur in der FINDUS-Datenbank bzw. einer lokalen Datei außerhalb des Repos; die Ausgabe für Exporte und Chats zeigt weiter „(ausgeblendet)“.

## 10. Offene Punkte daraus
1. Werkzeugtabelle je Steuerung in FINDUS nachbauen (530 TOOL.T, 640 TOOL.CSV, 840D `WZ_Daten.MPF`) und mit den Beispieltabellen testen (Bereich 7).
2. Bereich 7: Formulierung „T-Nummer = KPW-Nummer“ ersetzen durch „Werkzeugname = KPW-ID, Platz/T vergibt FINDUS“.
3. Bereich 8: Klassenzuordnung (Abschnitt 4) und Feldbedeutungen (Abschnitt 5) in Ontologie und `wintool_import.py` übernehmen.
4. Bereich 10: NC-Programme aus WinTool-NC-Mappe „10 NC-Code“/„11 Opt Code“ lesen (nur lesend) statt Netzordner; Programmgruppen-Tabelle (Abschnitt 1) übernehmen; 7088 AE/AR klären.
5. Bereich 10: Werden die VF-Sicherungen für Altdaten gebraucht? Dann Wiederherstellung auf einem SQL Server durch die IT.
6. TOOL.CSV an TNC 640: Wie liest die Steuerung die Datei aus `tooltab` ein (Import-Funktion/Zyklus)? Beim LSV2-Test klären.
7. Bereich 7/10: Skript „Maschinen-IPs auslesen“ auf dem FINDUS-Server (Abschnitt 9), Ergebnis nur lokal.
