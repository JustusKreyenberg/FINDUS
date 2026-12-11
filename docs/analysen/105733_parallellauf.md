# 105733 Deckel EK43 (Maschine 7193): Parallellauf und Laufzeit

Stand: 04.12.2026 (Wechselzeiten K1 30 s, Revolver 10 s). Grundlage: 105733_7193.arc (Postprozessor EMCO_LATHE_V2024.3.34_08, erstellt 26.11.2026).

**Methode der Schätzung** (nc_analyse.py):
- Zeiten aus den NC-Bahnen, ohne Beschleunigung, Schwenken, Spindelhochlauf und WAITM-Latenz.
- Werkzeugwechsel: Kanal 1 (Magazin/B-Kopf) ca. 30 s, Revolver ca. 10 s (Angaben Anwender 04.12.2026).
- Gewindebohren (CYCLE84) wird nicht mitgezählt.

**Kernaussage:** Kanal 1 braucht ≈ 766 s, davon **510 s Werkzeugwechsel** (17 × M06) und nur 256 s Bearbeitung. Kanal 2 braucht ≈ 424 s (294 s Bearbeitung, 13 Wechsel). Kanal 1 ist der Engpass. Jeder eingesparte Wechsel in Kanal 1 bringt etwa 30 s.

## Ist: Synchronabschnitte (Zeit inkl. Wechsel, in Klammern davon Wechsel)

| WAITM | Kanal 1 | Kanal 2 | Wartet |
|---|---|---|---|
| 3 | 004 BO D24 HSP: 36 s (30) | 036: 10 s (10) | K2 |
| 4 | 005–015 GSP: 315 s (180) | 037–042 HSP Drehen: 200 s (40) | K2 115 s |
| 5–6 | – | 043–046 GSP innen: 100 s (40) | **K1 100 s** |
| 7–8 | 017 Rollen GSP: 40 s (30) | – | K2 |
| 9 | 018–024 HSP Einstiche, M6, D6.1: 192 s (120) | 049 Einstich innen GSP: 42 s | **K2 150 s** |
| 10 | – | 050 AU NSL HSP: 35 s (10) | K1 |
| 11 | 025–026 Kontur HSP: 85 s (60) | – | K2 |
| 12 | – | 051–052 Stirnbohrungen: 27 s (20) | K1 |
| 13 | 027–029 BO/Fase D7.3: 34 s (30) | – | K2 |
| 15 | 030–031 Spülen/Parken: 65 s (60) | 053: 10 s (10) | K2 |

**Taktzeit Ist ≈ 928 s (15:28 min).**

## Vorschlag 1: nach Spindelbelegung umsortieren (nur Reihenfolge, keine neuen Werkzeuge)

**Regel:** Zwei Kanäle arbeiten gleichzeitig, wenn sie verschiedene Werkstückspindeln belegen. Auf derselben Spindel geht es nur nacheinander. Beide Konstellationen (K1 an HSP ‖ K2 an GSP und umgekehrt) laufen heute schon.

| Phase | Kanal 1 | Kanal 2 | Zeit |
|---|---|---|---|
| 0 | 004 BO D24 HSP: 36 s | 036: 10 s | 36 s |
| A | 005–015 GSP: 315 s | 037–042 HSP Drehen: 200 s | 315 s |
| B | 019–020 Einstiche HSP: 88 s | 043–045 GSP innen: 90 s | 90 s |
| C | 017 Rollen GSP: 40 s | 050 NSL + 051–052 Stirnbohrungen HSP: 62 s | 62 s |
| D | 021–031 HSP Fräsen/Bohren/Spülen/Parken: 287 s | 046/049 Einstich innen GSP, 053: 62 s | 287 s |

**Taktzeit ≈ 790 s (13:10 min), etwa −138 s (−15 %).**

**Reihenfolgen bleiben erhalten:**
- Einstich HSP vor NSL 050 vor Kontur 025
- Stirnbohrung 052 vor Fase 027
- Innenschlichten 044 vor Rollen 017 vor Einstich innen 049

In Phase A (115 s) und Phase D (225 s) bleibt der Revolver ungenutzt. Das ist der Platz für Vorschlag 2.

## Vorschlag 2: Wechsel in Kanal 1 einsparen (je ≈ 30 s)

1. **004 BO D24 auf den Revolver:** Kanal 2 wartet in Abschnitt 3 ohnehin. Mit einem Aufbohrwerkzeug im Revolver (statischer Halter) entfällt ein Wechsel in K1. Etwa −30 s.
2. **Ein Fasenfräser statt zwei:** Für 009/010 (GSP) läuft 10053 (D6), für 027–029 (HSP) 10538 (D10). Wenn einer für beide Seiten reicht, etwa −30 s.
3. **10106 wird zweimal eingewechselt** (008 GSP-Kontur, 025 HSP-Kontur). Liegen beide Konturen direkt nacheinander, etwa −30 s. Dafür muss die GSP zu dem Zeitpunkt frei sein, also umsortieren.
4. **M6 Kernloch und Gewinde (021/022) auf den Revolver:** Das geht, wenn es einen radialen angetriebenen Halter gibt. Der Revolver hat in Phase D genug Zeit. Etwa −60 s in K1, +20 s Wechsel in K2 (nicht im Engpass).
5. **Spülkopf (030) und Bürste (014):** Je ein eigener Wechsel nur für Spülen bzw. Bürsten. Prüfen, ob Spülen über die Innenkühlung eines ohnehin eingewechselten Werkzeugs geht.

Punkte 1–3 zusammen mit Vorschlag 1 ergeben grob **≈ 710 s (11:50 min), −23 %** (Punkt 1 spart netto nur ≈ 20 s, weil der Revolver das Bohren selbst übernimmt).

## Weitere Hebel in der Bearbeitung (Schnittdaten)

1. **037 AU SR HSP (108 s, größter Einzel-AG):**
   - 24 Längsschnitte von Ø144 auf Ø50 mit ap 2 mm, jeweils Eilgang-Rückzug auf Z3,25 (≈ 0,9 m Eilweg).
   - Größeres ap (WNMG 08 in Alu 3–4 mm) halbiert die Schnitte.
   - Plandrehen statt Längsdrehen bei 30 mm Länge prüfen.
2. **043 IN SR GSP (46 s):** Vc 150 m/min mit ECO_D20, ap 1,25 mm. Vc und f prüfen. Die Werte wirken für Alu niedrig, falls nicht die Auskragung begrenzt.
3. **049 Einstich innen GSP (42 s):** Je 0,1 mm radial ein Eilgang-Rückzug auf X38 (455 mm Eilweg). Ein Einstechzyklus mit Spanbruch über kurzen Rückzug spart den größten Teil.
4. **Revolver-Rückwechsel in 045:** Zum Spülen D42 wird wieder auf ECO_D20 gewechselt (+10 s). Mit INNEN_SL_GSP spülen, falls das Werkzeug Innenkühlung hat.

## Fehler im Programm (vor Produktion beheben)

1. **025 CH1 AU KONTUR HSP und 027 CH1 BO D7.3 FASEN:**
   - Die Bearbeitung steht außerhalb von `IF _HSP==1`. Werkzeugwechsel und Bearbeitung sind getrennt: `ENDIF` steht vor `WAITM(11)` bzw. `WAITM(13)`.
   - In der Betriebsart „letztes Teil“ (_HSP=0) entfällt der Werkzeugwechsel, aber Kontur und Bohrzyklus laufen mit dem Werkzeug, das gerade in der Spindel ist. **Kollisionsgefahr.**
   - Ursache: Der Postprozessor schließt den IF-Block vor einer WAITM mitten in der Operation.
2. **045 D42 SPUELEN GSP:** `ENDIF` doppelt (N4150 und nach N4154). Die Steuerung meldet einen Verschachtelungsfehler, wenn sie den Block erreicht. Der Block sieht von Hand eingefügt aus.
3. **016/018 und 047/048:** `GOTOF ROLLEN` bzw. `GOTOF SPRUNG` springt aus einem IF-Block in einen anderen IF-Block hinein. Das läuft nur, solange beide Bedingungen gleich sind. Sauberer ist es, das Rollen über RG[4] im selben Block zu überspringen.
4. **Wahlweiser Halt M1:** M1 steht nach fast jedem AG. Im Portalbetrieb muss „Wahlweiser Halt“ aus sein.

## Offen

- Taktzeit an der Maschine mit Ist vergleichen, um die Schätzung zu kalibrieren.
