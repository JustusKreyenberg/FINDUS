# Portal-Beladung: Esprit ist Master, Kanal 4 arbeitet Aufträge ab

Stand: 27.11.2026, Vorschlag Rev. 0.1. **Nicht an der Maschine getestet.** Die Programme liegen unter `claude/portal/`.

## Entscheidungen des Anwenders (27.11.2026)

- **WAITM nur zwischen Kanal 1 und 2:** Die Marken erzeugt Esprit. Kanal 4 soll universell bleiben, daher keine WAITM mit Kanal 4, nur RG-Parameter.
- **Klappe und Futter Auf/Zu macht weiter das Portalprogramm.**
- **Kundenmakros aus Esprit** geben die Portalaufrufe aus und steuern die Ablage über RG. Die Makro-Vorlage aus Esprit kommt noch.

## Ablauf (Beispiel ZN102421, Rohteil von Palette)

```
K1/K2 (Esprit)                                   K4 PORTAL_DIENST
Bearbeitung HSP ‖ GSP                            Leerlauf: FT ablegen, RT von Palette greifen
K1 PARKEN: Z3=R60, WAITM(10)  K2 PARKEN, WAITM(10)
K2: SPOS[2], PORTAL_AUFTRAG(1,Ablage) ─RG30=1─▶  ENTLADEN_GSP (Klappe, FTG, GSP auf) → RG31=1
WAITM(11)
K1: Übergabe HSP→GSP (Esprit), HSP lösen
K1: SPOS[1], PORTAL_AUFTRAG(2)   ─RG30=2─▶       BELADEN_HSP (Klappe, RTG, HSP zu) → RG31=2
K1/K2: ZYKLUSENDE → GOTOS                        Leerlauf: FT ablegen (Ablagewunsch aus RG35), nächstes RT greifen
```

**Handshake (4 Phasen):**
1. Die Maschine setzt RG[30] = Auftrag.
2. Das Portal setzt RG[31] = Auftrag, sobald es draußen und die Klappe zu ist.
3. Die Maschine setzt RG[30] = 0.
4. Das Portal setzt RG[31] = 0.

Ein neuer Auftrag wird erst gesendet, wenn RG[31] = 0 ist. Timeout ca. 5 min: dann Meldung + M0, danach wird weiter gewartet.

## RG-Schnittstelle

**Neu (bitte prüfen, ob an den Maschinen frei):**

| RG | Bedeutung | schreibt |
|---|---|---|
| 30 | Auftrag: 1 FT aus GSP, 2 RT in HSP, 3 Reststück aus HSP, 9 Grundstellung | K1/K2 |
| 31 | Quittung = erledigter Auftrag | K4 |
| 32 | Portalstatus: 0 bereit, n = arbeitet an Auftrag n | K4 |
| 33 | Portalbetrieb: 1 Portal, 0 Hand (PORTAL_AUFTRAG macht M0) | PARAMETER_MAIN |
| 34 | Losende: kein Rohteil mehr geladen → Zyklusende macht M30 | K4 |
| 35 | Ablagewunsch für das entladene FT: 0 nach PARAMETER_MAIN, 1 Palette, 2 Stauband, 3 Prüfteil | Esprit-Makro |

**Bestehend (aus den Portalprogrammen):**

| RG | Bedeutung |
|---|---|
| 1 | Teilezähler (ENTLADEN) |
| 2 | Ablageplatz (+10 je Teil, siehe Fragen) |
| 5 | FT auf Stauband |
| 6 | Stauband leeren |
| 7 | Stangenende |
| 9 | Greiferzustand: 0 leer, 1 RT, 2 FT, 3 beide, 4 Reststück |
| 21/22/24/25 | alter Handshake, entfällt |
| 40 | Stapelhöhe |
| 42–50 | Palette Q1 Teil 1–9 |
| 53 | Backen spülen |
| 54/55/56 | Takeover/Stangenlader/Entladen ja, entfällt im Dienstbetrieb |
| 57 | RT zentrieren |
| 58 | Maschinennummer |
| 59 | FT auskippen |
| 60 | Reihenfolge RTG auf / HSP zu beim Beladen |
| 80 | Stückzahl-Stopp Standzeit (9999 = aus) |

## Neue bzw. geänderte Programme

| Datei | Kanal | Inhalt |
|---|---|---|
| PORTAL_AUFTRAG.SPF | K1/K2 | Aufruf aus Esprit-Makro, Handshake, M0-Rückfall, Timeout; tut nichts bei Satzsuchlauf, Programmtest, Simulation und Probelauf |
| PORTAL_DIENST.MPF | K4 | Ersetzt PORTAL_MAIN. Variablen, Berechnungen und Startprüfung sind übernommen, dazu die Auftragsschleife. Im Leerlauf: FT ablegen, Reststück ablegen, RT vorab greifen. Neu: Stopp, wenn für RG[58] keine Portalformeln hinterlegt sind |
| ENTLADEN_GSP.SPF | K4 | ENTLADEN ohne Z3/SPOS/C2; Zähler erst nach Greifen und Futter auf |
| BELADEN_HSP.SPF | K4 | Beladeteil aus ENTLADEN_TAKEOVER_BELADE ohne Übergabe und ohne SPOS/C1 |
| STAUBAND_TAKTEN.SPF | K4 | G4 F=Zeit statt FOR-Schleife mit G4 F0.001: Jeder Durchlauf dauert länger als 1 ms, deshalb lief das Band zu lange |
| PARAMETER_MAIN_V2.SPF | alle | + RG[33] Portalbetrieb |
| ESPRIT_MAKROS_PORTAL.txt | – | Soll-Ausgabe der Makros im ARC (PARKEN, ENTLADEN, BELADEN, ZYKLUSENDE, Übergabe parametrisch) |

**Entfällt:** BEARBEITUNG_STARTEN, MASCHINE_FREIFAHREN, START_TAKEOVER_ABSTECHEN, ENTLADEN_TAKEOVER_BELADE, INIT/START/WAITE im Portal.

## Befunde in den bestehenden Programmen

- **Übergabe doppelt:** Esprit gibt die Übergabe schon aus (1_MAIN AG 130/131, Z3 = 384,16 fest, ohne Andrücken). Das Portal hatte eine zweite, parametrische Variante (R30–R33, FXS). Vorschlag: Der Post gibt die parametrische Variante aus.
- **R30/R31/R32:** In PARAMETER_MAIN auskommentiert und in PARAMETER (Esprit) nicht gesetzt. Nur R33 kommt aus Esprit.
- **R74:** Wird in PARAMETER (Esprit) gesetzt (−0,35). Das Rücksetzen in PORTAL_MAIN ist deshalb unkritisch.
- **TEACHPUNKTE_PORTAL_CACHS:** Setzt RG[58] = 7159 fest und enthält nur 7158/7159. PORTAL_MAIN rechnet nur für 7193/7194/7232. Für 7159 blieben alle Positionen 0.
- **ENTLADEN_TAKEOVER_BELADE:**
  - M90 nur im RG[60]-Zweig
  - wahlweiser Halt M1 (N70)
  - Debug-MSG Q1
- **Wahlweiser Halt M1 in Esprit:** Steht nach HSP LOESEN und FERTIGTEIL ENTNEHMEN, im Automatikbetrieb also störend.
- **Fertigungsmenge:** Bisher `RG[1] MOD (R77-2) == 0`. Neu `RG[1] >= R77-2`.
- **Stückzahl-Stopp:** Bisher `MOD (RG[80]-1) == 1`, was bei RG[80] ≤ 1 durch null teilt. Neu `RG[1] MOD RG[80] == 0`, nur wenn 1 < RG[80] < 9999.

## Offene Fragen

1. Sind RG[30]–RG[35] an allen Portalmaschinen frei? (Stand 27.11.: noch nicht verifiziert)
2. ~~_HSP/_GSP~~ **Geklärt (27.11.2026):**
   - Die Werte kommen aus einer Customer Mask an der Maschine. Die Esprit-Blöcke werden per IF danach gefiltert.
   - Die drei Betriebsarten:
     - erstes Teil: nur HSP
     - Produktion: beide Seiten
     - letztes Teil: nur GSP
   - **Annahme, bitte bestätigen:**
     - erstes Teil: _HSP = 1, _GSP = 2 (nur Übergabe, keine GSP-Bearbeitung)
     - Produktion: 1 / 1
     - letztes Teil: _HSP = 0, _GSP = 1
   - **Folgerungen für die Makros:**
     - ENTLADEN steht im Block `IF _GSP==1`.
     - BELADEN steht im Block `IF _HSP==1`.
   - **Vorschlag, nur wenn gewünscht:** Im Portalbetrieb (RG[33] = 1) schaltet das ZYKLUSENDE-Makro die Maske selbst weiter.
     - nach dem ersten Zyklus: _GSP = 1
     - wenn RG[34] = 1 (kein Rohteil mehr): _HSP = 0 für den letzten Zyklus
     - danach: M30
   - Voraussetzung: _HSP/_GSP sind aus dem NC-Programm beschreibbar (GUD).
3. (klärt der Anwender) **RG[2] +10 je Teil:** Passt das zu POSITIONSBESTIMMUNG_PAL? NEUE_PALETTE/NEUE_FAHNE vergleichen mit TEILE_REIHE + 1.
4. (klärt der Anwender) **Fehlende Unterprogramme:** Es fehlen noch RESTSTUECK_ENTLADEN, ABHOLEN_VON_PALETTE, HOME_ANFAHREN und WAIT_ANFAHREN. Fahren sie Maschinenachsen? Wenn ja, müssen diese Teile nach Esprit.
5. **Stangenlader-Maschinen:** STANGENLADER_STARTEN und TAKEOVER_ABSTECH_REVOLV müssen nach Esprit bzw. in den Post.
6. (klärt der Anwender) **M89/M90:** Was bedeuten sie? Davon hängt ab, ob M90 auch im ELSE-Zweig von BELADEN_HSP fehlt.
7. **Losende:** Die letzten zwei Teile laufen leer weiter, bis die Maschine leer ist (wie heute beim ersten Teil). Ist das so gewollt?
