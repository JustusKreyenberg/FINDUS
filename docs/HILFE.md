# FINDUS – Hilfe

Diese Texte erscheinen in der App unter dem **?** oben rechts, jeweils für die Ansicht, in der man gerade ist.
Erzeugt aus `docs/hilfe/texte.json` – Änderungen dort machen, dann `python3 docs/hilfe/build.py`.

## Grundlagen

### Startseite

Von hier aus erreichst du alle Funktionen von FINDUS. Oben links führt ‹ immer eine Ansicht zurück, das Haus oben rechts direkt zur Startseite, das ? daneben erklärt die Ansicht, in der du gerade bist.

1. Werkzeug in der Hand? Chip ans Handy halten – FINDUS öffnet den passenden Werkzeugpass.
2. Kein Chip zur Hand? „Chip scannen“ antippen und die UID eingeben.
3. Werkzeug gesucht? Ins Suchfeld schreiben, was du weißt, z. B. „Fräser 12 HSK63“ – die KPW-Nummer musst du nicht kennen.
4. Unter „Für dich“ stehen die Kacheln deiner Rolle, alles andere unter „Weitere Funktionen“.

**Chip scannen:** Ein Scan auf der Startseite öffnet den Werkzeugpass. Ist der Chip noch keiner Aufnahme zugeordnet, bietet FINDUS „Chip initialisieren“ an; ist die Aufnahme leer, „Werkzeug zusammenbauen“.

> Welche Kacheln oben stehen, hängt von deinen Rollen ab (vergibt der Administrator). Admins können mit „Startseite ansehen als“ prüfen, wie die Startseite einer anderen Rolle aussieht; die Rechte bleiben dabei die eigenen. Am PC (Browser ab 1024 px Breite) steht links eine Seitenleiste mit denselben Funktionen; Lesezeichen für feste Arbeitsplätze: Adresse des Servers + #ansicht-zoller (Zoller-PC) oder #ansicht-nc (NC-Programme).

### Chip scannen

Öffnet ein Werkzeug über seinen Chip – auch ohne NFC, zum Beispiel am PC.

1. Handy an den Chip halten, oder
2. die UID (z. B. aus NFC Tools, Schreibweise E0:04:01:…) ins Feld einfügen und „Chip öffnen“ tippen.
3. Für einen ganz neuen Chip „Neuen Chip initialisieren“ wählen. Kommst du aus einem Auftrag, steht oben eine Karte „Weiter: KPW … bauen“, und der neue Chip wird gleich für dieses Werkzeug initialisiert.

**Chip scannen:** Wie auf der Startseite: Werkzeugpass, „Chip initialisieren“ oder „Werkzeug zusammenbauen“ – je nachdem, was zum Chip schon bekannt ist.

> Am PC funktioniert ein USB-Chipleser, der wie eine Tastatur arbeitet, ohne Einstellung: einfach Chip auflegen.

## Werkzeug: vom Chip bis zum Zerlegen

### Bestand aufnehmen

Für die Ersterfassung: vorhandene Komplettwerkzeuge zügig nacheinander ins System bringen, ohne KPW-Nummern zu kennen.

1. Lagerort für diese Runde wählen.
2. Chip an der Aufnahme scannen. Neuer Chip: Aufnahme wählen und initialisieren.
3. Werkzeug erkennen: Typ antippen, Ø messen, Vorschlag mit der Skizze vergleichen und „Aufbauen“ tippen.
4. FINDUS kehrt hierher zurück – nächsten Chip scannen.
5. Zum Schluss „Aufnahme beenden“.

**Chip scannen:** Solange die Aufnahme läuft, führt jeder Scan zum Zusammenbauen und danach wieder hierher. Schon erfasste Chips öffnen den Werkzeugpass.

> Oben stehen KPW, die offene Aufträge brauchen und für die es noch kein Exemplar gibt – die zuerst aufnehmen. Werkzeug nicht im Stamm: mit Zettel ins Klärfach, der Programmierer legt das KPW an.

### Chip initialisieren

Verbindet einen neuen Chip einmalig und dauerhaft mit einer Aufnahme (z. B. Schrumpffutter, Spannzangenfutter). Der Chip bleibt über alle späteren Aufbauten an dieser Aufnahme.

1. Chip scannen – die UID wird eingetragen.
2. Die Art der Aufnahme auswählen.
3. Optional die Inventar- oder Ident-Nummer der Aufnahme eintragen.
4. „Initialisieren“ tippen.

**Chip scannen:** Ein Scan trägt die UID ins Feld ein. Ist der Chip schon initialisiert, meldet FINDUS das.

> Ein Chip gehört immer zu genau einer Aufnahme. Wird die Aufnahme ausgemustert, den Chip nicht einfach an eine andere kleben. Kommst du aus einem Auftrag, ist die passende Aufnahme vorgewählt und es geht danach direkt weiter zum Zusammenbauen für diesen Auftrag.

### Werkzeug zusammenbauen

Baut ein Komplettwerkzeug (KPW) auf einer Aufnahme mit Chip auf. Danach gibt es dieses Werkzeug als Exemplar mit eigenem Werkzeugpass.

1. Den Chip der Aufnahme scannen, die du in der Hand hast – oder sie bewusst aus der Liste wählen. FINDUS wählt keine vor, damit nicht versehentlich eine fremde Aufnahme belegt wird.
2. Unter „Welches Werkzeug ist das?“ den Typ antippen und den Ø der Schneide messen. FINDUS zeigt nur KPW, die zur Aufnahme passen; Länge, Eckradius, Schneidenzahl oder die Nummer auf der Schneide grenzen weiter ein.
3. Vorschlag antippen und mit der Skizze vergleichen. KPW-Nummer und Bezeichnung werden übernommen.
4. Lagerort wählen.
5. Messwerte leer lassen, wenn am Zoller gemessen wird. Von Hand nur, wenn es keinen Zoller-Weg gibt (aufklappen).
6. „Aufbauen“ tippen.

**Chip scannen:** Ein Scan wählt die gescannte Aufnahme aus. Ohne Scan oder Wahl baut FINDUS nicht auf.

> Ohne Messwerte steht das Werkzeug als „nicht gemessen“ und erscheint beim Zoller unter „Warten auf Messung“. Kommst du aus einem Auftrag, wird das neue Werkzeug gleich für dessen Maschine bereitgestellt und in die Rüstkiste des Auftrags gelegt (sonst Vorbereitungsregal 1). Hinter jeder Aufnahme steht, wie oft sie schon aufgebaut wurde; ist ihre Wartung fällig, steht es dabei.

### Zoller – einmessen

Schickt Werkzeuge zum Einmessen an den Zoller. Die Ist-Werte kommen automatisch zurück in den Werkzeugpass.

1. Gibt es mehrere Zoller: oben den Zoller wählen, an dem du stehst.
2. Werkzeug antippen und „Am Zoller einmessen“ wählen, oder in der Liste direkt „Einmessen“ tippen – der Messauftrag geht an diesen Zoller. (Chip scannen öffnet dasselbe Werkzeug.)
3. Am Zoller messen wie gewohnt.
4. Nach dem Messen verschwindet das Werkzeug aus „Warten auf Messung“ und steht unter „Zuletzt gemessen“.
5. Die Liste „Warten auf Messung“ steht nach Dringlichkeit: rot = schon bereitgestellt, aber nicht gemessen (blockiert den Einbau), dann nach Auftragstermin, zuletzt Werkzeuge ohne Auftrag.

**Chip scannen:** Ein Scan wählt das Werkzeug zum Einmessen aus.

> Kommt nach dem Messen nichts zurück, ist meist der Austauschordner des Zollers nicht erreichbar. Steht oben, dass kein Zoller eingerichtet ist, fehlt am Server die Einstellung FINDUS_ZOLLER_AUS (Austauschordner SollDaten des Zollers) – dann bitte der IT Bescheid geben.

### Werkzeugpass

Alles zu einem gebauten Werkzeug: KPW, Chip und Aufnahme, wo es gerade ist, aktuelle Messwerte mit Soll/Ist-Vergleich, die letzten Einsätze auf Maschinen und die ganze Messhistorie.

1. Oben stehen Ort (Regal oder Maschine mit T-Nummer) und Messstand.
2. „Einsätze“ zeigt, auf welcher Maschine das Werkzeug für welchen Auftrag wie lange war und wie sich die Reststandzeit dabei verändert hat. FINDUS legt sie beim Ein- und Ausbau selbst an.
3. „Am Zoller nachmessen“ schickt einen neuen Messauftrag an den Zoller.
4. Offener Messauftrag am falschen Zoller? „Zurückziehen“ oder an den richtigen Zoller „neu senden“. Ist er älter als einen Tag, weist FINDUS darauf hin.
5. „Messwert erfassen“ nur, wenn ohne Zoller gemessen wurde.
6. „Ausbauen“, wenn das Werkzeug aus der Maschine kommt.

**Chip scannen:** Ein Scan öffnet den Pass des gescannten Werkzeugs.

> „nicht gemessen“ heißt: Das Werkzeug darf so nicht auf die Maschine. Erst einmessen. Kommst du aus einem Auftrag, schlägt die Karte „Weiter: KPW … bauen“ das nächste fehlende Werkzeug dieses Auftrags vor.

### Aufnahme

Lebenslauf einer Aufnahme mit Chip (z. B. Schrumpffutter): wie oft darauf ein Werkzeug aufgebaut und wieder abgebaut wurde, wie viele Aufbauten seit der letzten Wartung, Wartungsintervall und erfasste Wartungen.

1. Die Zähler führt FINDUS selbst: jedes Zusammenbauen zählt als Aufbau, jedes Zerlegen als Abbau. Von Hand lässt sich daran nichts ändern.
2. Wartungsintervall in Aufbauten eintragen und für diese Aufnahme oder gleich für alle Aufnahmen derselben Art speichern.
3. Nach Prüfung oder Wartung (Rundlauf, Spannkraft) „Wartung erfasst“ tippen, kurz notieren, was gemacht wurde. Der Zähler „seit Wartung“ beginnt wieder bei 0.

**Chip scannen:** Im Werkzeugpass führt „Aufnahme“ hierher.

> Bei Schrumpffuttern ist jeder Auf- und jeder Abbau ein Erwärmungszyklus; angezeigt werden beide zusammen als Schrumpfzyklen. Ab 90 % des Intervalls zeigt FINDUS „Wartung bald“, ab 100 % „Wartung fällig“ – auch beim Zusammenbauen.

### Messwert erfassen

Messwerte von Hand nachtragen, wenn ein Werkzeug ohne Zoller-Anbindung gemessen wurde.

1. Länge Z, Länge X (Durchmesser) und Radius eintragen.
2. Quelle wählen (Zoller oder manuell).
3. „Speichern“ tippen.

> Weicht die Länge Z um mehr als 0,5 mm von der Erstmessung ab, warnt FINDUS. Bitte dann nachprüfen, bevor das Werkzeug auf die Maschine geht.

### Ausbauen

Bucht ein Werkzeug aus der Maschine aus und entscheidet, wohin es geht. Verschleiß, Reststandzeit und Zustand werden als Messwert festgehalten.

1. Verschleiß (DL, DR), Reststandzeit und Zustand prüfen bzw. eintragen.
2. Ziel wählen: direkt auf eine andere Maschine (Messwerte gehen mit, kein neues Einmessen), komplett einlagern oder zerlegen. Bei „andere Maschine“ prüft FINDUS wie beim Einbau-Scan Platz, Auftrag und Revolver; ein belegter Platz sperrt.
3. FINDUS schlägt das Ziel vor: andere Maschine, wenn dort ein Auftrag dasselbe KPW braucht, sonst komplett einlagern. Zerlegen wählst du immer bewusst.
4. „Ausbau buchen“ tippen.

**Chip scannen:** Zum Ausbauen reicht der Scan des Chips – die Maschine kennt FINDUS aus der letzten Buchung.

> Standardwerkzeuge werden normalerweise nicht zerlegt, sondern komplett eingelagert. Der Ausbau schließt den Einsatz auf der Maschine ab – Reststandzeit, Verschleiß und Zustand landen dort fürs Controlling.

### Zerlegen

Löst ein Komplettwerkzeug auf. Die Messhistorie wird archiviert, die Aufnahme ist danach frei für den nächsten Aufbau.

1. Prüfen, ob wirklich zerlegt werden soll (bei Standardwerkzeugen nur bei Defekt, Schneidenwechsel oder Ausmusterung).
2. „Zerlegen bestätigen“ tippen.
3. Schneide und Zwischenteile zurück ins Lager bzw. zum Nachschleifen oder Verschrotten.

> Der Chip bleibt an der Aufnahme. Nach dem Zerlegen zeigt ein Scan „Werkzeug zusammenbauen“ für diese Aufnahme.

## Aufträge und Maschinen

### Auf Auftrag buchen

Zeigt die offenen Arbeitsgänge aus Prodat nach Termin. Von hier aus werden die Werkzeuge für einen Auftrag bereitgestellt.

1. Oben Bereich und Kostenstelle wählen – FINDUS merkt sich die Auswahl auf diesem Gerät.
2. Auftrag antippen.
3. Rechts steht der Stand: zu rüsten, in Vorbereitung, bereit zum Einbau, Einbau läuft (eingebaut/alle) oder an Maschine. Der Balken zeigt die Werkzeuge: dunkel eingebaut, grün bereitgestellt, gelb im Lager, rot zu bauen.

> Die Aufträge kommen aus Prodat. Fehlt einer, wurde die Auftragsliste noch nicht neu eingelesen. Die NC-Zeile zeigt, ob das Programm in FINDUS abgelegt ist – nur dann gibt es sicher eine Werkzeugliste. Der Haken „fertig“ in Prodat steht nur als Zusatz dabei.

### Auftrag

Ein Arbeitsgang mit seinen Komplettwerkzeugen: was schon im Magazin ist, was im Regal liegt und was noch gebaut werden muss.

1. Oben das NC-Programm: „Index … abgelegt“ heißt, die Werkzeugliste kommt aus dem abgelegten Programm. Antippen öffnet Prüfbericht und Werkzeugliste.
2. Unter der NC-Zeile stehen die Angaben aus dem Programm: Zeichnung und Index, Spannung, Maschine. Rot markiert FINDUS, wenn Artikel oder Zeichnungsindex nicht zum Auftrag passen oder die Maschine zu einer anderen kinematischen Gruppe gehört als das Programm – dann vor dem Rüsten mit dem Programmierer klären. Innerhalb derselben Gruppe läuft ein Programm 1:1 auf jeder Maschine; bei einer anderen Gruppe nur, wenn die Maschinen gleichwertig sind (gelb, prüfen). Darunter steht, wer programmiert hat – den bei Änderungswünschen ansprechen.
3. Darunter der Stand aller Werkzeuge: eingebaut, bereitgestellt, im Lager, zu bauen, und wie viele noch nicht gemessen sind.
4. Gebautes Werkzeug antippen öffnet den Werkzeugpass – dort einmessen. Fehlendes antippen führt direkt zum Zusammenbauen für diesen Auftrag.
5. „Für Maschine bereitstellen“ oder „Auf Vorbereitungslager“ tippen. Bereitstellen bucht noch nicht in die Maschine – eingebaut wird per Scan an der Maschine.
6. Wenn alles erledigt ist: „Auftrag abschließen“.

> Ohne NC-Programm gibt es noch keine Werkzeugliste.

### Bereitstellen / Lagerbuchung

Stellt die Werkzeuge eines Auftrags für die Maschine bereit oder bucht sie ins Vorbereitungslager. Bereitstellen ist noch kein Einbau: Ort, Einsatz und Werkzeugtabelle ändern sich erst beim Scan an der Maschine.

1. Rüstkiste: QR der Kiste scannen oder wählen. Eine freie Kiste wird an den Auftrag gebunden, die bereitgestellten Werkzeuge landen darin. Ohne Kiste bleiben sie, wo sie sind.
2. Die Werkzeuge auf dem Wagen nacheinander scannen – jedes gescannte wird abgehakt, eine Meldung zählt mit.
3. Alternativ Haken von Hand setzen oder entfernen.
4. „Auswahl bereitstellen“ bzw. „Auswahl buchen“ tippen. Nur die ausgewählten Werkzeuge zählen.
5. An der Maschine: „Einbau an der Maschine“, Maschinen-QR und Chip scannen.

**Chip scannen:** Ein Chip-Scan hakt das Werkzeug ab, ein Kisten-QR wählt die Rüstkiste. Gehört ein Werkzeug nicht zum Auftrag, meldet FINDUS das – nichts wird gebucht.

> Nicht gemessene Werkzeuge sind markiert. Sie sollten vor dem Einbau eingemessen werden.

### Einbau an der Maschine

Hier kommt ein Werkzeug wirklich auf die Maschine. FINDUS prüft Maschine, Auftrag, Messung und Platz, bucht den Einbau, beginnt den Einsatz und bereitet die Zeile für die Werkzeugtabelle der Steuerung vor.

1. Den QR-Code an der Maschine scannen oder die Maschine wählen – das Gerät merkt sie sich.
2. An den Zwei-Revolver-Maschinen (EMCO Twin 7072, Duoturn 7158 und 7159) den Revolver wählen (1 oder 2). Platz und Schwesterwerkzeug gelten je Revolver.
3. Platz (T) prüfen: FINDUS schlägt den nächsten freien vor, du kannst ihn ändern. Ein belegter Platz wird abgelehnt.
4. Den Chip am Werkzeug scannen.
5. Meldet FINDUS etwas (andere Maschine vorgesehen, kein Auftrag, nicht gemessen, gleiches Werkzeug schon drin): prüfen und „Nicht einbauen“ oder „Trotzdem einbauen“ – das wird festgehalten.
6. Unten stehen die bereitgestellten Werkzeuge, das Magazin und die vorbereiteten Zeilen für die Steuerung.

**Chip scannen:** Maschinen-QR wählt die Maschine, ein Chip baut das Werkzeug ein. Auch im Werkzeugpass reicht es, danach den Maschinen-QR zu scannen.

> In der Werkzeugtabelle steht T = Platz und Name = KPW – so ruft das NC-Programm das Werkzeug auf. Ein zweites gleiches Werkzeug ist ein Schwesterwerkzeug: Ersatz, wenn die Standzeit endet oder die Bruchkontrolle anspringt (Heidenhain RT, Siemens Duplo). „vorbereitet“ heißt: Die Zeile liegt in FINDUS; geschrieben wird sie, sobald die Maschinenanbindung steht.

### Maschine

Zeigt, welche Werkzeuge in einer Maschine stecken, mit T-Nummer, Reststandzeit und ob sie noch gebraucht werden.

1. „nächster Bedarf hier“: Werkzeug bleibt drin.
2. „Bedarf an #…“: kann direkt an die andere Maschine.
3. „kein Bedarf geplant“: Kandidat zum Ausbauen.
4. Werkzeug antippen, dann „Ausbauen“.

### Ins Lager buchen

Holt Werkzeuge aus einer Maschine zurück ins Lager.

1. Maschine wählen.
2. Werkzeug antippen und „Ausbauen“ wählen – dort entscheidest du: andere Maschine, einlagern oder zerlegen.

**Chip scannen:** Schneller geht es mit dem Scan: Chip scannen, im Werkzeugpass „Ausbauen“.

### Abrüsten / Werkzeugsuche

Findet Werkzeuge und hilft beim Abrüsten: Was kann weg, was wird noch gebraucht?

1. Eingeben, was du weißt: KPW, Typ, Ø (z. B. „Bohrer 8,5“), Ort, Maschine oder Chip. Jeder Begriff muss passen.
2. Die Ampel zeigt: grün keine Nutzung geplant, gelb Nutzung an anderer Maschine, rot Nutzung an derselben Maschine.
3. Werkzeuge markieren, Lagerort wählen, „Markierte buchen“.

### Werkzeugbau

Was der Werkzeugraum bauen muss: Komplettwerkzeuge, die offene Aufträge brauchen und für die es kein Exemplar im Magazin oder Regal gibt – sortiert nach Bedarfstermin.

1. Von oben nach unten abarbeiten.
2. Eintrag antippen, KPW prüfen, „Exemplar zusammenbauen“.

> Gleiche Werkzeuge für mehrere Aufträge erscheinen nur einmal, mit der Anzahl rechts.

### Engpass

Zeigt Komplettwerkzeuge, die für die offenen Aufträge knapp werden – berechnet aus allen Aufträgen und vorhandenen Exemplaren.

1. Oben stehen die dringendsten Engpässe.
2. Abhilfe: weiteres Exemplar bauen (siehe „Werkzeugbau“) oder Aufträge anders verteilen.

## Ersatz bei Bruch und Verschleiß

### Ersatz anfordern

Bei Werkzeugbruch oder vorzeitigem Verschleiß forderst du hier Ersatz an. Der Werkzeugraum sieht die Anforderung sofort und arbeitet sie nach Priorität ab – eine stehende Maschine zuerst.

1. Den Chip am betroffenen Werkzeug scannen – oder die Maschine wählen und das Werkzeug im Magazin antippen.
2. Antippen, was passiert ist: Bruch, Schneidenausbruch, normaler Verschleiß, Kollision, Maßabweichung, Aufbauschneide oder Sonstiges (dann kurz beschreiben).
3. Antippen, ob die Maschine steht. Das bestimmt die Reihenfolge beim Werkzeugraum.
4. Wenn bekannt: Standmenge (Stück seit dem letzten Wechsel). Eine Notiz ist freiwillig.
5. „Ersatz anfordern“ – FINDUS zeigt sofort, ob ein gemessenes Exemplar desselben Werkzeugs im Lager liegt.
6. Nach Bruch, Schneidenausbruch oder Kollision das beschädigte Werkzeug ausbauen (Zustand „beschädigt“). Es muss neu eingemessen werden.

**Chip scannen:** Chip am Werkzeug wählt das Werkzeug, der QR-Code an der Maschine wählt die Maschine.

> Zweimal angefordert ist nicht schlimm: FINDUS legt für dieselbe Maschine und dasselbe KPW keine zweite Anforderung an. „Maschine steht“ lässt sich auch nachträglich setzen. In der Spätschicht ohne Werkzeugraum kannst du das vorgeschlagene Exemplar selbst holen und bereitstellen.

### Ersatzanforderungen

Arbeitsliste des Werkzeugraums für Ersatz bei Bruch und Verschleiß. Oben steht, was zuerst dran ist.

1. Die Liste ist sortiert: Maschine steht → zuerst, dann nach Bedarfszeit (Beginn des Auftrags), dann nach Eingang. Die Nummer links ist die Reihenfolge.
2. Eine Anforderung antippen, um sie zu übernehmen, ein Ersatzwerkzeug bereitzustellen oder neu zu bauen.
3. Unter „Bereitgestellt“ stehen Anforderungen, deren Ersatz schon bereitliegt. Sie sind erledigt, sobald das Werkzeug an der Maschine eingebaut ist.
4. Neue Anforderungen erscheinen sofort als rotes Banner oben, mit Vibration und Ton.

> Auf der Startseite steht, wie viele Anforderungen offen sind und wie alt die älteste ist. Die Zeiten von der Anforderung bis zum Einbau werden ohne Personenbezug gespeichert und zeigen später, wie schnell Ersatz an der Maschine ist.

### Ersatzanforderung

Eine einzelne Anforderung: was gebraucht wird, warum, und wie der Ersatz an die Maschine kommt.

1. „Übernehmen“ zeigt allen, dass sich jemand kümmert.
2. Liegt ein gemessenes Exemplar desselben KPW im Lager, steht es oben – „Bereitstellen“ antippen oder den Chip des Ersatzwerkzeugs scannen. Es ist dann für die Maschine und den Auftrag vorgesehen.
3. Gibt es keins: „Neu bauen“ führt direkt zum Zusammenbauen für diesen Auftrag. Danach am Zoller einmessen und bereitstellen.
4. Eingebaut wird an der Maschine per Scan (Chip + Maschinen-QR). Damit ist die Anforderung erledigt.
5. Wird der Ersatz doch nicht gebraucht: „Stornieren“ mit kurzem Grund.

**Chip scannen:** Hier scannt der Werkzeugraum den Chip des Ersatzwerkzeugs – das stellt es bereit.

> Ein ungemessenes Exemplar bereitzustellen fragt FINDUS nach. Der Verlauf unten zeigt alle Schritte mit Uhrzeit.

## Rüsten: Rüstpläne, Fotos, Hinweise, Vorrichtungen

### Rüstpläne

Alle Rüstpläne: je Artikel, Zeichnungsindex und Maschine, was beim Rüsten gilt (Spannung, Werkzeuge je Platz, Ausspannlänge, Soll-Standzeit, Portal, Prüfmittel). Heute kommen sie aus den Excel-Rüstblättern.

1. Rüstplan antippen, um Revolver, Spannung und Werkzeuge zu sehen.
2. „Maschine ?“: Im Excel stand keine eindeutige Maschine (z. B. nur „DuoTurn“). Beim nächsten Rüsten bitte festhalten.
3. Neue oder geänderte Excel-Blätter kommen mit dem nächsten Import als neue Fassung (interner Index + 1).

> Aus dem Auftrag führt „Rüstplan: Revolver, Spannung, Standzeiten“ direkt zum passenden Plan.

### Rüstplan

Was beim Rüsten dieses Artikels an dieser Maschine gilt: Spannung je Spindel, Revolver mit allen Plätzen, Magazin, Portal, Prüfmittel und Änderungen.

1. Oben stehen Hinweise: anderer Zeichnungsindex als im Auftrag, andere Maschine, NC-Programm inzwischen mit neuerem Index.
2. Der Revolver ist im Maßstab gezeichnet, Blick in Spindelrichtung. Dunkle Nummern 1–12 = Hauptspindel, orange 13–24 = Gegenspindel (zweiter Platz derselben Station), grüner Punkt = angetrieben, gestrichelt = liegt dahinter.
3. Nummer antippen: Darunter erscheint die Station von der Seite mit Ausspannlänge, dazu Halter, Schneide, Operation und Soll-Standzeit. „Gelesen“ zeigt, was FINDUS aus dem Text im Rüstblatt erkannt hat, „Angenommen“, was dort fehlt.
4. Beim Magazin der Frässpindel den Platz in der Tabelle antippen, dann erscheint die Skizze des Werkzeugs.
5. „Alle Plätze als Liste“ zeigt den Revolver als Tabelle, „Drucken“ druckt den Plan.
6. „Fassungen“ zeigt den internen Index jeder Fassung und zu welchem NC-Index sie gehört.
7. Einrichter, Programmierer und Meister können „Ab jetzt führt FINDUS“ wählen: Dann ändern Excel-Importe diesen Plan nicht mehr.

> Zeichnungsindex und interner Index gehören zusammen: Passt der Rüstplan nicht mehr zum NC-Programm an der Maschine, erscheint ein Hinweis.

### Rüsten: Fotos und Hinweise

Fotos und Hinweise zur Aufspannung, Vorrichtung und Rüstsituation eines Arbeitsgangs. Was beim Rüsten abgelegt wird, steht beim nächsten Auftrag mit demselben Artikel und Arbeitsgang wieder hier.

1. Oben stehen die Vorrichtungen, die für diesen Artikel und Arbeitsgang schon benutzt wurden, darunter die Hinweise.
2. Fotos von dieser Maschine stehen zuerst, das Hauptfoto ganz vorn. Mit den Tags darüber lässt sich filtern, z. B. nur „Nullpunkt/Bezug“.
3. Foto antippen, um es groß zu sehen.
4. „Foto aufnehmen“ öffnet die Kamera. „Hinweis ohne Foto“ für einen kurzen Text, z. B. „Spanndruck 30 bar“.

> Die Aufspannung ergibt sich aus dem Arbeitsgang. Fotos zu anderen Arbeitsgängen desselben Artikels erscheinen deshalb nicht hier. Bitte keine Personen fotografieren.

### Foto oder Hinweis ablegen

Legt ein oder mehrere Fotos bzw. einen Hinweis für diesen Artikel und Arbeitsgang ab, oder für eine Vorrichtung.

1. Fotos prüfen. Ein Foto antippen entfernt es wieder, „Weiteres Foto“ nimmt noch eins auf.
2. Antippen, was das Foto zeigt: Aufspannung, Vorrichtung, Nullpunkt … (mehrere möglich).
3. Falls eine Vorrichtung benutzt wurde, sie auswählen oder ihren QR-Code scannen.
4. Bei Bedarf einen kurzen Hinweis schreiben.
5. „Speichern“ tippen.

**Chip scannen:** Der QR-Code einer Vorrichtung (FINDUS:VR:…) wählt sie aus – mit „Vorrichtung per QR“ in der App oder mit einem Handscanner.

> FINDUS verkleinert die Fotos schon auf dem Handy und entfernt Ort und Gerätedaten. Wer ein Foto aufgenommen hat, wird nicht gespeichert.

### Foto

Ein Foto oder Hinweis in voller Größe, mit Tags, Hinweis, Maschine und Datum.

1. Foto antippen öffnet es in voller Auflösung zum Vergrößern.
2. Einrichter können Tags und Hinweis ändern und „Tags und Hinweis speichern“ tippen.
3. „Als Hauptfoto“: Dieses Foto steht beim Rüsten ganz vorn. Je Artikel und Arbeitsgang gibt es nur ein Hauptfoto.
4. „Als veraltet markieren“, wenn die Aufspannung so nicht mehr gilt. Das Foto bleibt erhalten und lässt sich wieder aktivieren.

> Fotos werden nie gelöscht. So bleibt nachvollziehbar, wie früher gespannt wurde.

### Vorrichtungen

Alle Vorrichtungen mit ihrem Platz, den Arbeitsgängen, für die sie benutzt werden, und der Zahl ihrer Fotos. Hier werden neue Vorrichtungen angelegt und Etiketten gedruckt.

1. Vorrichtung antippen, um Fotos, Verwendung und Platz zu sehen.
2. Neue Vorrichtung: Artikelnummer (aus Prodat), Bezeichnung und Platz eintragen, „Anlegen“ tippen.
3. Etiketten auf Avery L4776 drucken und an die Vorrichtung kleben. Der QR-Code lautet FINDUS:VR:<Artikelnummer>.

**Chip scannen:** Der QR-Code einer Vorrichtung öffnet sie direkt – in der App über „QR-Code scannen“, am PC mit einem Handscanner.

> Die Arbeitsgänge, für die eine Vorrichtung benutzt wird, ergeben sich von selbst aus den Fotos beim Rüsten.

### Vorrichtung

Eine Vorrichtung: wo sie steht, für welche Artikel und Arbeitsgänge sie benutzt wird, ihre Fotos und Hinweise.

1. „Verwendet für“: Gibt es dazu einen offenen Auftrag, führt ein Tipp zu dessen Rüstfotos.
2. „Foto aufnehmen“ legt ein Foto der Vorrichtung selbst ab, z. B. Bolzen, Anschläge, Zubehör.
3. Umlagern: Ziel (Fach, Regal oder Maschine) scannen oder eingeben, „Umlagern“ tippen.
4. „Etikett drucken“ druckt das Etikett dieser Vorrichtung neu.

**Chip scannen:** In dieser Ansicht landet der QR-Code eines Fachs oder einer Maschine im Feld „Wohin“.

> Vorrichtungen werden wie Rüstkisten verfolgt. Jede Bewegung steht im Buchungsjournal.

## Lager und Stammdaten

### Werkzeuge nachbuchen

Entnahme von Verbrauchswerkzeugen (Bohrer, Fräser, Wendeplatten …) aus dem Lager, mit Auftrag und Kostenstelle.

1. ABK und Kostenstelle eintragen.
2. Werkzeug suchen, z. B. „bo 6,8 ik“, „dcgt“ oder die Artikelnummer; optional nach Art filtern.
3. Menge mit + und − wählen.
4. „Buchen“ tippen. FINDUS legt einen Lagerbeleg an (FINDUS-00001 …).

> Testphase: Der Lagerbeleg wird nur vorbereitet – an Prodat und den Hänel geht noch nichts.

### Rüstkisten und Lagerorte

Hier werden Werkzeuge und Rüstkisten umgelagert, neue Kistennummern vergeben, Lagerorte angelegt und Etiketten gedruckt.

1. Umlagern: oben „Was“ scannen (Chip oder Kiste), dann „Wohin“ (Kiste, Fach oder Maschine), „Umlagern“.
2. Kiste umlagern: Alle Werkzeuge darin wandern mit. In die Maschine wird weiter über den Auftrag gebucht.
3. Neue Kisten: Anzahl eingeben, „Nummern vergeben“. Danach „Etiketten Rüstkisten (PDF)“ auf Avery L4776 drucken.
4. Lagerort anlegen: Code (z. B. A-03-02), Name, Art und übergeordneten Ort wählen.
5. Etiketten für Fächer: Regal oder Bereich wählen, PDF auf Avery L4773 drucken.

**Chip scannen:** Ein Chip-Scan landet im Feld „Was“, ist es schon gefüllt, im Feld „Wohin“.

> Vor dem ersten Druck auf Folie einmal auf Normalpapier drucken und gegen den Bogen halten (Drucken in tatsächlicher Größe).

### Rüstkiste

Zeigt, was in einer Rüstkiste liegt, wo sie steht und zu welchem Auftrag sie gehört.

1. Freie Kiste: Auftrag wählen und „Binden“. Ein Auftrag kann mehrere Kisten haben („Kiste 1 von 2“).
2. Werkzeug hineinlegen: unter „Rüstkisten und Lagerorte“ erst den Chip, dann die Kiste scannen.
3. Leere Kiste nach der Rückgabe mit „Kiste freigeben“ wieder frei machen.
4. „Kennung zuordnen“: später eine RFID-UID an der Kiste hinterlegen.
5. „Etikett drucken“ druckt das Etikett dieser Kiste neu.

> Ein QR-Scanner im Tastaturmodus öffnet die Kiste direkt, wenn er FINDUS:RK:… liest.

### Komplettwerkzeug (KPW)

Der Typ eines Werkzeugs: Stückliste, Sollmaße, Messvorgabe für den Zoller und alle gebauten Exemplare.

1. Stückliste und Skizze prüfen.
2. „Exemplar zusammenbauen“, um ein weiteres Stück aufzubauen.
3. „Als Standard kennzeichnen“ für Werkzeuge, die dauerhaft montiert bleiben.

> KPW = Komplettwerkzeug, die Nummer ist im Fräsprogramm zugleich die T-Nummer.

### Werkzeug finden

Findet ein Komplettwerkzeug (KPW), auch ohne die Nummer zu kennen. Gesucht wird in Typ, Maßen, Aufnahme, Stückliste und Herstellernummern.

1. Eingeben, was du weißt, z. B. „Fräser 12 HSK63“, „d8 l60“, „8x60“, „r0,5 z4“ oder die Nummer, die auf der Schneide steht.
2. Mit den Typ-Knöpfen weiter eingrenzen.
3. Treffer antippen: Stückliste, Messvorgabe, Skizze und Exemplare.

> Eine Zahl wie 12 sucht den Ø mit ± 0,3 mm. Kürzel wie FR, BO, GB, MK und kleine Tippfehler werden verstanden. Grün markierte KPW brauchen offene Aufträge.

## Weitere Funktionen

### Rüstblatt erzeugen

Erzeugt das Rüstblatt für einen Arbeitsgang.

1. ABK-Nummer und Arbeitsgang eintragen.
2. „Rüstblatt erzeugen“ tippen.

> Prototyp: Das Rüstblatt für die EMCO-Dreh-Fräszentren entsteht heute noch über die Rüstblatt-Pipeline außerhalb der App.

### Standzeiten anpassen

Passt die geplanten Standzeiten der Werkzeuge eines Auftrags an die Erfahrung an.

1. Je KPW die neue Standzeit in Minuten eintragen.
2. „Übernehmen“ tippen.

### Buchungsjournal

Alle Buchungen, neueste zuerst: Zusammenbau, Messung, Auftrag, Ausbau, Zerlegen, Nachbuchen.

1. Zum Nachvollziehen, wann ein Werkzeug wo war und wer gebucht hat.

### Reporting

Kennzahlen live aus der Datenbank: Werkzeuge in Maschinen, durchschnittliche Reststandzeit, Belegung je Maschine.

1. „Daten kopieren“ legt alle Daten in die Zwischenablage, z. B. für den Umzug auf einen anderen Server.

> Ausführliche Auswertungen gehören später nach Grafana.

## Messtaster

### Messtaster

Alle Messtaster und Tastersysteme mit Ort, Status und Kalibrierstand. Ein Tastersystem ist das Rezept (wie ein KPW), ein Messtaster das vorhandene Stück davon. Messtaster haben keinen Chip: Nummer in der Liste antippen.

1. Messtaster antippen: Kalibrierstand, Wechsel- und Kalibrierhistorie.
2. Tastersystem antippen: Stückliste, Antastelemente und alle Messtaster dieses Systems.
3. „Tastersystem konfigurieren“ baut einen neuen Taster aus dem Katalog zusammen (nur QS und Administratoren).
4. „Bedarf je Messprogramm“ zeigt, ob für ein Programm alle nötigen Messtaster bereit sind.

> Die Pille am Messtaster zeigt den schlechtesten Antastelement-Stand: nicht kalibriert, nach Wechsel neu kalibrieren, fällig oder kalibriert.

### Tastersystem konfigurieren

Hier wird ein Taster oder Sterntaster Schritt für Schritt aus dem Katalog zusammengesetzt, von der Maschine weg: Wechselteller, Verlängerungen, Würfel, Taststifte. FINDUS bietet nur an, was am vorigen Glied passt, und prüft Gewinde, Richtungen und Gewicht.

1. Wechselteller wählen.
2. Bei Bedarf „+ Verlängerung“ antippen und wählen.
3. Würfel wählen für einen Sterntaster, ohne Würfel entsteht ein Einzeltaster.
4. Je Richtung (-Z, +Y, +X, -Y, -X) Taststift oder Schraube wählen, nicht benutzte Richtungen bleiben frei.
5. Ergebnis und Skizze prüfen, bei „Passt“ optional Nummer und Bezeichnung eintragen und „Tastersystem anlegen“ tippen.

> Gleiche Elemente in gleicher Richtung ergeben dasselbe System. Gibt es es schon, zeigt FINDUS die vorhandene Nummer an und legt nichts doppelt an.

### Katalog der Tasterelemente

Alle Bausteine, aus denen Taster konfiguriert werden: Wechselteller, Verlängerungen, Würfel, Taststifte und Schrauben, jeweils mit Bestellnummer und Gewinden.

1. Element antippen, um es zu ändern.
2. Neues Element: Art wählen, Bestellnummer, Gewinde nach innen und außen sowie Maße eintragen.
3. Beim Würfel zusätzlich je Richtung das Gewinde des Anschlusses eintragen, leer heißt kein Anschluss.
4. „Wird noch verwendet“ abwählen, wenn ein Element nicht mehr bestellt wird, es bleibt in alten Tastern erhalten.

> Das Gewinde nach außen eines Elements muss zum Gewinde nach innen des nächsten passen, danach richtet sich der Konfigurator.

### Tastersystem

Aufbau eines Tastersystems mit Skizze, Antastelementen und Stückliste sowie alle Messtaster, die danach gebaut wurden.

1. Antastelemente prüfen: Nummer_Richtung, zum Beispiel 2_+Y, mit Kugeldurchmesser.
2. Messtaster antippen, um Kalibrierung oder Ort zu bearbeiten.
3. Unten „Messtaster anlegen“: Lagerort oder Messmaschine, Kalibrierintervall in Tagen und Notiz eintragen.

> Das Kalibrierintervall ist optional. Ohne Intervall wird ein Messtaster nie fällig, nur nach einem Wechsel neu kalibrieren.

### Messtaster-Exemplar

Ein einzelner Messtaster mit Ort, Status, Kalibrierstand je Antastelement, Stückliste, Wechselhistorie und Kalibrierhistorie.

1. Kalibrierung erfassen: Datum, Messmaschine und je Antastelement Ø effektiv und Formabweichung eintragen, leere Antastelemente bleiben unverändert.
2. Weicht der Ø deutlich von der Kugel ab, fragt FINDUS nach. Stimmen die Werte, Haken setzen und erneut speichern.
3. Element tauschen: Position und neues Element wählen, Grund angeben. Danach muss neu kalibriert werden: bei einem Taststift dieses Antastelement, sonst alle.
4. Ort und Status ändern: Lagerort oder Messmaschine, frei, im Einsatz, gesperrt oder ausgemustert.

> Schreiben dürfen nur QS und Administratoren. Es wird keine Person gespeichert, nur Datum, Maschine und Werte.

### Bedarf je Messprogramm

Welche Tastersysteme ein Messprogramm braucht und ob dafür ein passender Messtaster bereit ist.

1. Messprogramm antippen: Bereit oder nicht bereit.
2. „Messprogramm erfassen“: Name, optional Messmaschine, Tastersysteme per Haken wählen und speichern.
3. Bei jedem System steht, wie viele Messtaster verfügbar sind.

> Bereit heißt: frei oder an der Messmaschine des Programms und an allen Antastelementen gültig kalibriert.

## Programme und Datenqualität

### NC-Programme

Programm ablegen: FINDUS liest die Werkzeugaufrufe, bildet die Werkzeugliste, prüft sie gegen Stamm und Exemplare und führt einen internen Index je Maschine.

1. NC-Datei wählen.
2. Kommt das Programm von einer Maschine zurück (dort optimiert), die Maschine wählen. Sonst leer lassen.
3. „Ablegen und prüfen“ tippen und das Ergebnis ansehen.
4. In der Liste darunter jedes Programm suchen, auch nach KPW-Nummer.

> Ablegen dürfen Programmierer und Admin, zurück von einer Maschine auch Einrichter. Die Datei selbst speichert FINDUS nicht. Nur mit dem eigenen FINDUS-Server.

### NC-Programm

Ein Programm mit Stand je Maschine, Prüfbericht, Werkzeugliste und allen Ständen.

1. Oben sehen: An welcher Maschine läuft welcher Index, wo ist er veraltet?
2. „Läuft an dieser Maschine“ vermerkt einen Stand an einer Maschine.
3. Werkzeugliste: KPW antippen; gelb = noch kein Exemplar, rot = unbekannt.
4. Oben steht der Programmkopf des neuesten Stands: Artikel, Zeichnung mit Index, Spannung, Maschine, Postprozessor, Datum und Programmierer. Passt er nicht zum Auftrag mit dieser NC-Nummer, steht das im Prüfbericht (Datenqualität DQ24). Ist der Auftrag an einer Maschine einer anderen kinematischen Gruppe geplant (die zwei Buchstaben der NC-Nummer), meldet FINDUS das als DQ25 (Warnung; bekannt ähnliche Maschinen wie MillTap und DMP ohne Befund).

### Datenqualität

Zeigt, was die Prüfregeln (DQ01 ff.) nach Importen und stündlich gefunden haben, und die letzten Importläufe.

1. Regel antippen, um die einzelnen Befunde zu sehen.
2. Über „KPW“, „Pass“ oder „Programm“ direkt zum betroffenen Datensatz springen und dort korrigieren.
3. „Jetzt prüfen“ (Admin, Werkzeugraum) prüft sofort neu.

> Regeln, für die deine Rolle zuständig ist, stehen oben. Nur mit dem eigenen FINDUS-Server.

## Anmeldung und Verwaltung

### Mein Konto

Zeigt, als wer du angemeldet bist und welche Rollen du hast. Hier änderst du dein eigenes Passwort.

1. Altes Passwort eingeben.
2. Neues Passwort zweimal eingeben (mindestens 8 Zeichen).
3. „Passwort ändern“ tippen.

> Rollen vergibt ein Administrator unter „Benutzer und Rollen“.

### Benutzer und Rollen

Nur für Administratoren: alle Benutzer von FINDUS mit ihren Rollen. Hier werden Benutzer angelegt, Rollen verteilt und Zugänge gesperrt.

1. „Neuer Benutzer“ tippen, um jemanden anzulegen.
2. Einen Benutzer antippen, um Name, Rollen, Passwort oder Zugang zu ändern.
3. Unten stehen alle Rollen mit kurzer Beschreibung: „bucht“ heißt, die Rolle darf Buchungen machen, „liest“ heißt nur ansehen.

> Eine Person kann mehrere Rollen haben, zum Beispiel Einrichter und Bediener. Es muss immer mindestens ein aktiver Administrator bleiben.

### Benutzer bearbeiten

Legt einen Benutzer an oder ändert ihn: Kürzel zum Anmelden, Name, Rollen, Passwort und ob der Zugang aktiv ist.

1. Kürzel (2–20 Zeichen, nur Kleinbuchstaben, Ziffern, Punkt, Strich) und Namen eintragen. Das Kürzel lässt sich später nicht ändern.
2. Eine oder mehrere Rollen anhaken.
3. Bei einem neuen Benutzer ein Passwort mit mindestens 8 Zeichen vergeben. Bei einem bestehenden Benutzer setzt ein neues Passwort das alte zurück; leer lassen ändert nichts.
4. „Aktiv“ abhaken, um den Zugang zu sperren.
5. „Speichern“ bzw. „Benutzer anlegen“ tippen.

> Rollen wirken sofort. Wird ein Zugang gesperrt oder das Passwort zurückgesetzt, endet die laufende Anmeldung auf allen Geräten dieses Benutzers.
