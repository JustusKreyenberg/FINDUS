# -*- coding: utf-8 -*-
"""
CNCnow-Ontologie – einzige Quelle (v0.2, Stand 27.11.2026).

Aus dieser Datei erzeugt build.py:
  cncnow.ttl            OWL/SKOS (Turtle) für Protégé, GraphDB, rdflib …
  ONTOLOGIE.md          lesbare Übersicht für Menschen und andere Claude-Projekte
  ontologie_pg.sql      Ladeskript für eine EIGENE PostgreSQL-Datenbank (nicht Prodat!)
  cncnow.json           maschinenlesbar, z. B. für Skripte oder Grafana

Änderungen IMMER hier machen, dann `python3 build.py` laufen lassen.

Status-Werte:
  bestätigt   – in Praxis/Test verifiziert (laut Projektnotizen)
  dokumentiert– steht so in den Projektnotizen, nicht ausdrücklich getestet
  Annahme     – Arbeitsannahme, bitte prüfen
  Vorschlag   – Konzept, noch nicht umgesetzt/getestet
  offen       – Bedeutung ungeklärt

v0.2: Modul findus ergänzt (Werkzeugexemplar, Chip, Messwert, Einsatz, Systeme, Schnittstellen;
      Entscheidung WinTool/ValueFacturing → Prodat + FINDUS).
"""

VERSION = "0.1"
STAND = "27.11.2026"
BASIS = "http://cncnow.local/ont#"

MODULE = {
    "kern":      "Produkt, Auftrag, Ressource, Person – die gemeinsamen Grundbegriffe",
    "maschine":  "EMCO-Dreh-Fräszentren, Kanäle, Spindeln, Revolver, Portal, Steuerungsvariablen",
    "werkzeug":  "Werkzeuge, Halterketten, Schnittstellen, Inventar, Einstellmaße, Korrektur",
    "nc_cam":    "Esprit, ARC-Archiv, NC-Programme, NC-Arbeitsgänge, Synchronisation",
    "dokumente": "Rüstblatt, Werkzeugraum, Korrekturliste, Merkmalszeichnung, Skripte",
    "planung":   "Prodat-ERP, Plantafel, Bedarf/Deckung, Schichten, Personal, Grafana-Alarme",
}

# ---------------------------------------------------------------- Klassen
# (id, label, oberklasse, modul, definition, extras)
K = []
def C(id, label, ober, modul, defi, **kw):
    K.append(dict(id=id, label=label, ober=ober, modul=modul, definition=defi, **kw))

# --- kern
C("Ressource", "Ressource", None, "kern", "Alles, was zur Fertigung Kapazität bereitstellt (Maschine, Kostenstelle, Mitarbeiter, Werkzeug).")
C("Kostenstelle", "Kostenstelle", "Ressource", "kern", "Organisations- und Kapazitätseinheit in Prodat. Bei den Maschinen ist die KS-Nummer gleich der Maschinennummer.", prodat="ksv (ks_abt)", synonyme=["KS"])
C("Kopfkostenstelle", "Kopfkostenstelle", "Kostenstelle", "kern", "Übergeordnete Kostenstelle, die Maschinen zur Kapazitätsüberwachung bündelt (z. B. EMCO).", prodat="ksv.ks_top_ksabt / ks_allg1 = 'Kopfkostenstelle'")
C("Maschine", "Maschine", "Kostenstelle", "kern", "Werkzeugmaschine; zugleich Prodat-Kostenstelle mit gleicher Nummer.", synonyme=["Anlage"])
C("Mitarbeiter", "Mitarbeiter", "Ressource", "kern", "Person mit Personalnummer (MA-Nr.). In der Ontologie nur als Rolle/Fähigkeit, ohne Namen und ohne einzelne MA-Nummern (Datenschutz; Kreyenberg hat keinen Betriebsrat).", prodat="llv (ll_minr)")
C("Rolle", "Rolle", None, "kern", "Fachliche Rolle einer Person im Fertigungsablauf.")
C("Produkt", "Produkt", None, "kern", "Oberbegriff für Artikel und physische Teile.")
C("Artikel", "Artikel", "Produkt", "kern", "Stammdatensatz eines Teils/Materials in Prodat (Artikelnummer).", prodat="art (ak_nr)", synonyme=["Artikelnummer", "Teil"])
C("Werkstoff", "Werkstoff", None, "kern", "Material des Artikels.", prodat="art.ak_mat")
C("Zeichnung", "Zeichnung", None, "kern", "Technische Zeichnung mit Zeichnungsnummer und Index, ggf. mit Prüfblasen (Inventor-Stempel-PDF).", prodat="art.ak_znr / ak_idx")
C("Merkmal", "Prüfmerkmal", None, "kern", "Einzelnes Maß/Merkmal der Zeichnung, gekennzeichnet durch eine nummerierte Prüfblase.", synonyme=["Prüfblase", "Blase", "Maß"])
C("Werkstueck", "Werkstück", "Produkt", "kern", "Physisches Teil in einem Bearbeitungszustand.")
C("Rohteil", "Rohteil (RT)", "Werkstueck", "kern", "Unbearbeitetes Werkstück (z. B. Abschnitt von der Palette, WORKPIECE im ARC).", synonyme=["RT"])
C("Fertigteil", "Fertigteil (FT)", "Werkstueck", "kern", "Fertig bearbeitetes Werkstück nach der GSP.", synonyme=["FT"])
C("Reststueck", "Reststück", "Werkstueck", "kern", "Rest in der HSP (Portalauftrag 3).")
C("Auftrag", "Auftrag", None, "kern", "Oberbegriff für Kunden-, interne und Fertigungsaufträge.")
C("Fertigungsauftrag", "Fertigungsauftrag (ABK)", "Auftrag", "kern", "Arbeitsbegleitkarte: Auftrag, einen Artikel in einer Menge zu fertigen.", prodat="abk (ab_ix)", synonyme=["ABK", "Arbeitsbegleitkarte"])
C("PlanArbeitsgang", "Arbeitsgang (Prodat)", None, "kern", "Arbeitsgang eines Fertigungsauftrags im ERP (AG-Nr. a2_n) mit Kostenstelle, Soll-Zeiten und Planterminen. NICHT der NC-Arbeitsgang.", prodat="ab2 (a2_id, a2_n)", synonyme=["AG", "Prodat-AG"], verwechsle=["NCArbeitsgang"])
C("Arbeitsplan", "Arbeitsplan (ASK)", None, "kern", "Fertigungsvariante eines Artikels mit Soll-AGs.", prodat="opl / op2")
C("Kundenauftrag", "Kundenauftragsposition", "Auftrag", "kern", "Verkaufsauftragsposition (ag_lkn nicht '#').", prodat="auftg")
C("Materialposition", "Materialposition", "Auftrag", "kern", "Materialbedarf einer ABK (ag_astat = 'I', ag_parentabk = ABK).", prodat="auftg (ag_astat='I')", status="bestätigt")
C("Bestellung", "Bestellung", "Auftrag", "kern", "Einkaufsbestellung (ld_code E), interne Bestellung (I) oder Rahmen (R).", prodat="ldsdok")
C("Wareneingang", "Wareneingang", None, "kern", "Zugang zu einer Bestellung.", prodat="wendat")
C("Lagerbestand", "Lagerbestand", None, "kern", "Menge je Artikel und Lagerort, immer SUM(lg_anztot).", prodat="lag")
C("Qualitaetsabweichung", "Qualitätsabweichung (QAB)", None, "kern", "Prüfauftrag / Abweichung mit Kosten und Entscheid.", prodat="qab")
C("BDERueckmeldung", "BDE-Rückmeldung", None, "kern", "Stempelung von Rüst- oder Fertigungszeit und Menge auf einen AG.", prodat="bdea", synonyme=["Stempelung"])

# --- maschine
C("DrehFraeszentrum", "Dreh-Fräszentrum EMCO", "Maschine", "maschine", "EMCO Hyperturn/Twin mit Haupt- und Gegenspindel, Revolver und ggf. Frässpindel.")
C("Maschinenkomponente", "Maschinenkomponente", None, "maschine", "Baugruppe einer Maschine.")
C("Kanal", "NC-Kanal", None, "maschine", "Sinumerik-Kanal mit eigenem Programm. HT65: K1 Frässpindel, K2 unterer Revolver, K4 Portal.", verwechsle=["Kostenstelle"])
C("Spindel", "Spindel", "Maschinenkomponente", "maschine", "Rotierende Werkstück- oder Werkzeugspindel, gewählt mit SETMS(n).")
C("Werkstueckspindel", "Werkstückspindel", "Spindel", "maschine", "Spindel, die das Werkstück spannt (HSP, GSP).")
C("Werkzeugspindel", "Werkzeugspindel", "Spindel", "maschine", "Spindel, die ein Werkzeug antreibt (Frässpindel, angetriebene Werkzeuge).")
C("Revolver", "Revolver", "Maschinenkomponente", "maschine", "Werkzeugrevolver mit Stationen (HT65: BMT55, 12 Stationen).")
C("RevolverStation", "Revolverstation", "Maschinenkomponente", "maschine", "Platz im Revolver. Esprit-Station > 12 = zweiter Platz derselben Station (Doppelhalter).", status="dokumentiert")
C("Werkzeugmagazin", "Werkzeugmagazin", "Maschinenkomponente", "maschine", "Magazin der Frässpindel (HSK-A63).")
C("Portallader", "Portallader", "Maschinenkomponente", "maschine", "Beladeportal, gesteuert über Kanal 4 (PORTAL_DIENST).", synonyme=["Portal"])
C("Greifer", "Greifer", "Maschinenkomponente", "maschine", "Portalgreifer: RTG (Rohteilgreifer) und FTG (Fertigteilgreifer).")
C("Ablageort", "Ablageort", None, "maschine", "Ziel für entladene Teile: Palette, Stauband, Prüfteil.")
C("Betriebsart", "Betriebsart (Customer Mask)", None, "maschine", "Zyklusvariante: erstes Teil, Produktion, letztes Teil – gesteuert über _HSP/_GSP.")
C("Steuerungsvariable", "Steuerungsvariable", None, "maschine", "Variable der Sinumerik (R-Parameter, globale RG-Parameter, GUD).")
C("RParameter", "R-Parameter", "Steuerungsvariable", "maschine", "Kanallokaler R-Parameter, z. B. R57 Hochdruck, R60 Z-Übergabe.", verwechsle=["RGParameter"])
C("RGParameter", "Globaler R-Parameter RG[n]", "Steuerungsvariable", "maschine", "Kanalübergreifender Parameter; Schnittstelle zwischen K1/K2 und Portal-Kanal K4.", verwechsle=["RParameter"])
C("GUDVariable", "GUD-Variable", "Steuerungsvariable", "maschine", "Globale Anwenderdaten, z. B. _HSP/_GSP aus der Customer Mask.")
C("Nullpunkt", "Nullpunktverschiebung", None, "maschine", "G54 (HSP) / G55 (GSP), berechnet in PARAMETER.SPF.")
C("PortalAuftrag", "Portalauftrag", None, "maschine", "Code in RG[30], den K1/K2 an das Portal schicken.", status="Vorschlag")
C("Handshake", "Handshake", None, "maschine", "Vier-Phasen-Quittung RG[30]/RG[31] zwischen Maschine und Portal.", status="Vorschlag")

# --- werkzeug
C("Werkzeug", "Werkzeug (CAM/NC)", "Ressource", "werkzeug", "Schneidwerkzeug mit Werkzeug-ID wie in Esprit und im NC (T=\"<ID>\"), inkl. Einstellmaß.", verwechsle=["Inventarposition", "WerkzeugArtikel"], synonyme=["WZ", "T-Nummer"])
C("WerkzeugArtikel", "Werkzeug als Prodat-Artikel", "Artikel", "werkzeug", "Werkzeug als Lager-/Einkaufsartikel (Artikelklasse WKZ1001 …).", prodat="art (ak_ac LIKE 'WKZ%')", verwechsle=["Werkzeug"])
C("Drehwerkzeug", "Drehwerkzeug", "Werkzeug", "werkzeug", "Werkzeug für Außen-/Innendrehen, Stechen, Gewinde.")
C("Fraeser", "Fräser", "Werkzeug", "werkzeug", "Rotierendes Fräswerkzeug (Frässpindel oder angetrieben).")
C("Bohrwerkzeug", "Bohrwerkzeug", "Werkzeug", "werkzeug", "Bohrer, Reibahle, Senker. Durchmesser nicht über Verschleiß korrigierbar.")
C("Werkzeugkomponente", "Werkzeugkomponente", None, "werkzeug", "Einzelteil einer Halterkette.", synonyme=["Halter", "Bauteil"])
C("Grundhalter", "Grundhalter BMT55 (starr)", "Werkzeugkomponente", "werkzeug", "Starrer Revolverhalter (WTO, Sauter, MT, EWS, Arno, Horn).", quelle="Inventar_Grundhalter_Starr_HU.xlsx")
C("AngetriebenerHalter", "Angetriebener Halter", "Werkzeugkomponente", "werkzeug", "Angetriebenes Werkzeug (AWZ) radial/axial, z. B. WTO 420525027-55.", quelle="Inventar_AWZ_HU.xlsx", synonyme=["AWZ"])
C("Klemmhalter", "Klemmhalter", "Werkzeugkomponente", "werkzeug", "Halter für Wendeschneidplatten; Name = WinTool-Syntax, z. B. A25-AL80-L-W08-IK.", quelle="Inventar_HU.xlsx")
C("Bohrstange", "Bohrstange", "Werkzeugkomponente", "werkzeug", "Innendrehhalter (I…-AL…).")
C("Adapter", "Adapter/Reduzierbuchse", "Werkzeugkomponente", "werkzeug", "Zwischenstück, z. B. REDBU-D16, ER25-Vorbau.")
C("Werkzeugfutter", "Werkzeugfutter", "Werkzeugkomponente", "werkzeug", "Spannt das Werkzeug: Schrumpffutter, Spannzangenfutter, Weldon.")
C("Schrumpffutter", "Schrumpffutter", "Werkzeugfutter", "werkzeug", "HSK-A63-Schrumpffutter; Name trägt Ø und Auskraglänge A (SCHR-D16X75IK).")
C("Spannzangenfutter", "Spannzangenfutter", "Werkzeugfutter", "werkzeug", "ER-/PG-Spannzangenfutter (PG10X120 → A = 120).")
C("Schneidplatte", "Wendeschneidplatte", "Werkzeugkomponente", "werkzeug", "Wechselbare Schneide.")
C("Werkzeugbaugruppe", "Werkzeugbaugruppe (Halterkette)", None, "werkzeug", "Grundhalter → Zwischenstücke → Werkzeug, wie in der .esprit gespeichert.", synonyme=["Zusammenbau", "Halterkette"])
C("Werkzeugschnittstelle", "Werkzeugschnittstelle", None, "werkzeug", "Mechanische Schnittstelle Maschine–Halter (BMT55, HSK-A63).")
C("Inventarliste", "Inventarliste", None, "werkzeug", "Excel-Bestandsliste Werk 2 (Inventar_HU, Grundhalter, AWZ, Spannzangen).")
C("Inventarposition", "Inventarposition", None, "werkzeug", "Physisch vorhandenes Bauteil mit Ident-Nr., Hersteller, Artikelnr., Zustand, Bestand.", verwechsle=["Werkzeug"])
C("Werkstueckspannmittel", "Werkstückspannmittel", None, "werkzeug", "Spannt das Werkstück: Spannzange SK65BZI/SK45BZI/SKZ100BZ, Backen.", quelle="Spannzangenbestand_Werk_2_BZI65.xlsx")
C("Korrekturregister", "Korrekturregister", None, "werkzeug", "Werkzeug + D-Nummer; getrennte D = getrennt korrigierbar.", synonyme=["D-Nummer", "Schneide"])
C("Korrekturregel", "Korrekturregel", None, "werkzeug", "Formel Merkmalsart → Verschleißkorrektur (ΔX, ΔZ, ΔR, ΔL), Ziel Toleranzmitte.")
C("Plausibilitaetspruefung", "Plausibilitätsprüfung", None, "werkzeug", "Automatischer Prüfpunkt in gen.py (z. B. Einstellmaß = 0).")

# --- nc_cam
C("Datei", "Datei", None, "nc_cam", "Datei als Informationsträger.")
C("EspritDokument", "Esprit-Dokument (.esprit)", "Datei", "nc_cam", "Binärer ESPRIT-EDGE-Container: Werkzeugtechnologie, Halterketten, Parasolid-Modell, Features.")
C("ARCArchiv", "ARC-Archiv (.arc)", "Datei", "nc_cam", "Sinumerik-Archiv aus dem EMCO-Postprozessor (latin-1, Abschnitte %_N_…).")
C("NCProgramm", "NC-Programm", "Datei", "nc_cam", "Sinumerik-Programm.")
C("Hauptprogramm", "Hauptprogramm (.MPF)", "NCProgramm", "nc_cam", "z. B. 1_MAIN_MPF (K1), 2_MAIN_MPF (K2), PORTAL_DIENST.MPF (K4).")
C("Unterprogramm", "Unterprogramm (.SPF)", "NCProgramm", "nc_cam", "z. B. PARAMETER_SPF, TOOLLIST_SPF, PORTAL_AUFTRAG.SPF.")
C("Werkzeugliste", "Werkzeugliste", "Datei", "nc_cam", "TOOLLIST_SPF im ARC bzw. .prnx-Report aus Esprit.")
C("PRNXReport", "Esprit-Werkzeugreport (.prnx)", "Werkzeugliste", "nc_cam", "DevExpress-Druckvorschau, gzip-XML.")
C("GDMLModul", "Halter-/Adaptermodul (.gdml)", "Datei", "nc_cam", "XML mit Montagepunkten HA_x/TA_x und Facettengeometrie.")
C("ParasolidModell", "Parasolid-Modell (.x_b)", "Datei", "nc_cam", "Aus der .esprit extrahiertes 3D-Modell.")
C("Postprozessor", "Postprozessor", None, "nc_cam", "Erzeugt das ARC aus Esprit; Name steht im Programmkopf.")
C("Kundenmakro", "Esprit-Kundenmakro", None, "nc_cam", "Makro, das Portalaufrufe und RG-Steuerung ins NC schreibt (PARKEN, ENTLADEN, BELADEN, ZYKLUSENDE).", status="Vorschlag")
C("NCArbeitsgang", "NC-Arbeitsgang (Esprit-Operation)", None, "nc_cam", "Block GROUP_BEGIN(0,\"NNN: Name\") … GROUP_END mit aktivem Werkzeug. NICHT der Prodat-AG.", verwechsle=["PlanArbeitsgang"], synonyme=["Operation", "AG (im Rüstblatt)"])
C("Zyklus", "Bearbeitungszyklus", None, "nc_cam", "Sinumerik-Zyklus, z. B. CYCLE81/82 (Bohren, MCALL), CYCLE800 (Schwenken).")
C("Synchronmarke", "Synchronmarke WAITM", None, "nc_cam", "WAITM(n,1,2): Wartemarke zwischen K1 und K2; erzeugt Esprit. Nie mit K4.", status="bestätigt")
C("Synchronabschnitt", "Synchronabschnitt", None, "nc_cam", "Bereich zwischen zwei WAITM; Taktzeit = Summe des längeren Kanals je Abschnitt.")
C("Schnittdaten", "Schnittdaten", None, "nc_cam", "vc/n, f, Vorschubart G94/G95/G96, LIMS.")

# --- dokumente
C("Dokument", "Dokument", None, "dokumente", "Erzeugte Unterlage (HTML/PDF/JSON).")
C("Ruestblatt", "Rüstblatt (Einrichter)", "Dokument", "dokumente", "4 A4-Blätter: Spannung+Ablauf, Revolverplan+Magazin, Arbeitsgänge+Taktzeit, Synchronplan+Prüfpunkte+Freigabe.", synonyme=["Einrichterunterlage"])
C("Werkzeugraumunterlage", "Werkzeugraum-Unterlage", "Dokument", "dokumente", "Deckblatt + je Werkzeug (HSK-A63) bzw. Revolverstation (BMT55) eine Karte.")
C("Werkzeugkarte", "Werkzeugkarte", "Dokument", "dokumente", "Zusammenbauzeichnung, Stückliste mit Inventar, Soll/Ist-Felder, Prüfpunkte.")
C("Korrekturliste", "Korrekturliste", "Dokument", "dokumente", "Je Korrekturregister: Merkmale, Achse, Formel, mitbeeinflusste Merkmale.")
C("Merkmalszeichnung", "Zeichnung „Merkmale nach Werkzeug“", "Dokument", "dokumente", "Zeichnung, jede Prüfblase in der Farbe des fertigenden Werkzeugs + Legende.")
C("MerkmalZuordnung", "Merkmal-Zuordnung (zuordnung.json)", "Dokument", "dokumente", "Blase → Werkzeug, AG, Sicherheit; geprüft gespeichert unter claude/merkmale/.")
C("Zuordnungssicherheit", "Zuordnungssicherheit", None, "dokumente", "s = sicher, w = wahrscheinlich, u = unsicher, offen.")
C("Layoutkonfiguration", "Layoutkonfiguration (layout.json)", "Dokument", "dokumente", "Gestaltung, vom Anwender änderbar.")
C("Skript", "Skript", "Datei", "dokumente", "Python-Baustein der Rüstblatt-Pipeline.")

# --- planung
C("Plantafel", "Plantafel", None, "planung", "Kapazitäts- und Reihenfolgeplanung je Maschine; eigene Version in Grafana ersetzt PRODAT-Plantafel.")
C("Bedarf", "Bedarf", None, "planung", "Kundenbedarf oder Materialbedarf anderer ABKs mit Termin und Menge.")
C("Deckung", "Deckung", None, "planung", "Lagerbestand bzw. offene ABK/Bestellung, die kumuliert einen Bedarf deckt.")
C("Ampelstatus", "Ampelstatus", None, "planung", "Terminstatus eines AG in der Plantafel.")
C("Materiallage", "Materiallage", None, "planung", "lagernd / bestellt / fehlt je ABK.")
C("Schicht", "Schicht", None, "planung", "Zeitfenster mit/ohne Personal.")
C("Faehigkeit", "Fähigkeit", None, "planung", "Rüsten oder Bedienen bestimmter Maschinen mit Faktor.", status="dokumentiert")
C("Transportzeit", "Transportzeit", None, "planung", "Zuschlag zwischen AGs (intern/extern).")
C("Problemregel", "Problemregel", None, "planung", "Serverseitige Regel, die ein Problem als Alarm meldet (alarm_probleme.sql).")
C("GrafanaDashboard", "Grafana-Dashboard", "Dokument", "planung", "Dashboard in Grafana 11.4.")
C("Datenquelle", "Grafana-Datenquelle", None, "planung", "Datasource, z. B. PostgreSQL Prodat lesend.")
C("Benachrichtigungskanal", "Benachrichtigungskanal", None, "planung", "Contact Point, z. B. Microsoft Teams Workflow-Webhook.")

# ---------------------------------------------------------------- Eigenschaften
P_ = []
def P(id, label, dom, rng, art, defi, **kw):
    P_.append(dict(id=id, label=label, domain=dom, range=rng, art=art, definition=defi, **kw))

# Objekt-Eigenschaften
P("fertigtArtikel", "fertigt Artikel", "Fertigungsauftrag", "Artikel", "obj", "ABK → Fertigungsartikel.", prodat="abk.ab_ap_nr")
P("hatArbeitsgang", "hat Arbeitsgang", "Fertigungsauftrag", "PlanArbeitsgang", "obj", "ABK → AG.", prodat="ab2.a2_ab_ix")
P("geplantAuf", "geplant auf", "PlanArbeitsgang", "Kostenstelle", "obj", "Plan-KS des AG: COALESCE(a2w_oks, a2_ks).", prodat="ab2_wkstplan.a2w_oks / ab2.a2_ks")
P("hatVorgaenger", "hat Vorgänger", "PlanArbeitsgang", "PlanArbeitsgang", "obj", "Vorheriger AG derselben ABK.")
P("deckt", "deckt", "Deckung", "Bedarf", "obj", "Zuordnung Deckung → frühester gedeckter Bedarf.")
P("bedarfFuer", "Bedarf für", "Bedarf", "Artikel", "obj", "Artikel des Bedarfs.")
P("rueckgemeldetAuf", "rückgemeldet auf", "BDERueckmeldung", "PlanArbeitsgang", "obj", "bdea.ba_ix = a2_ab_ix AND ba_op = a2_n.", prodat="bdea.ba_ix, ba_op")
P("gehoertZuKopfkostenstelle", "gehört zu Kopfkostenstelle", "Maschine", "Kopfkostenstelle", "obj", "Bündelung zur Kapa-Überwachung.", prodat="ksv.ks_top_ksabt")
P("beschreibtArtikel", "beschreibt Artikel", "Zeichnung", "Artikel", "obj", "Zeichnung gehört zum Artikel.")
P("ersetzt", "ersetzt", "Zeichnung", "Zeichnung", "obj", "Neue Zeichnung ersetzt ältere (z. B. ZN103458_c ersetzt ZN102421).")
P("hatMerkmal", "hat Merkmal", "Zeichnung", "Merkmal", "obj", "Prüfblase auf der Zeichnung.")
P("fertigbearbeitetVon", "fertig bearbeitet von", "Merkmal", "Werkzeug", "obj", "Werkzeug, das das Maß fertig erzeugt (Farbe in der Merkmalszeichnung).")
P("entstehtIn", "entsteht in", "Merkmal", "NCArbeitsgang", "obj", "NC-Arbeitsgang, der das Merkmal fertigt.")
P("korrigierbarUeber", "korrigierbar über", "Merkmal", "Korrekturregister", "obj", "Register, über das das Maß korrigiert wird.")
P("beeinflusst", "beeinflusst (mitverschoben)", "Merkmal", "Merkmal", "obj", "Merkmale mit gleichem Register und gleicher Achse verschieben sich mit.")
P("zuordnungSicherheit", "Zuordnungssicherheit", "Merkmal", "Zuordnungssicherheit", "obj", "s/w/u/offen.")
P("hatKanal", "hat Kanal", "Maschine", "Kanal", "obj", "NC-Kanäle der Maschine.")
P("hatKomponente", "hat Komponente", "Maschine", "Maschinenkomponente", "obj", "Spindeln, Revolver, Magazin, Portal.")
P("steuert", "steuert", "Kanal", "Maschinenkomponente", "obj", "Kanal → gesteuerte Komponente.")
P("hatStation", "hat Station", "Revolver", "RevolverStation", "obj", "Stationen des Revolvers.")
P("hatSchnittstelle", "hat Schnittstelle", None, "Werkzeugschnittstelle", "obj", "Revolver/Magazin/Halter → BMT55 bzw. HSK-A63.")
P("bestuecktMit", "bestückt mit", None, "Werkzeugbaugruppe", "obj", "Station oder Magazinplatz → Baugruppe.")
P("bestehtAus", "besteht aus", "Werkzeugbaugruppe", "Werkzeugkomponente", "obj", "Reihenfolge Grundhalter → Zwischenstücke.")
P("traegtWerkzeug", "trägt Werkzeug", "Werkzeugbaugruppe", "Werkzeug", "obj", "Schneidwerkzeug am Ende der Kette.")
P("entsprichtInventar", "entspricht Inventarposition", "Werkzeugkomponente", "Inventarposition", "obj", "Zuordnung Esprit-Halter → Bestand (komponenten.match). Mehrdeutig möglich.")
P("stehtIn", "steht in", "Inventarposition", "Inventarliste", "obj", "Quelle der Position.")
P("zuletztAn", "zuletzt an", "Inventarposition", "Maschine", "obj", "Spalte „Kostenstelle“ in Inventar_AWZ.")
P("hatRegister", "hat Korrekturregister", "Werkzeug", "Korrekturregister", "obj", "D-Nummern des Werkzeugs.")
P("nutztWerkzeug", "nutzt Werkzeug", "NCArbeitsgang", "Werkzeug", "obj", "Aktives Werkzeug (erstes T im Block; Folge-AG erben).")
P("laeuftInKanal", "läuft in Kanal", "NCArbeitsgang", "Kanal", "obj", "K1 oder K2.")
P("bearbeitetAn", "bearbeitet an", "NCArbeitsgang", "Werkstueckspindel", "obj", "HSP oder GSP (G54/G55, CH1/CH2 im Namen).")
P("liegtInAbschnitt", "liegt in Abschnitt", "NCArbeitsgang", "Synchronabschnitt", "obj", "max(aktueller Abschnitt, WAITM vor der MSG-Zeile).")
P("nutztZyklus", "nutzt Zyklus", "NCArbeitsgang", "Zyklus", "obj", "Verwendete Zyklen.")
P("hatSchnittdaten", "hat Schnittdaten", "NCArbeitsgang", "Schnittdaten", "obj", "")
P("enthaeltProgramm", "enthält Programm", "ARCArchiv", "NCProgramm", "obj", "Abschnitte %_N_….")
P("erzeugtAus", "erzeugt aus", None, None, "obj", "Herkunft eines Artefakts (ARC aus Esprit, Rüstblatt aus ARC …).")
P("erzeugtVon", "erzeugt von", None, "Skript", "obj", "Skript, das das Dokument/die Datei erzeugt.")
P("ruftAuf", "ruft auf", "NCProgramm", "NCProgramm", "obj", "Unterprogrammaufruf.")
P("schreibt", "schreibt Variable", None, "Steuerungsvariable", "obj", "Programm/Kanal/Makro schreibt Variable.")
P("liest", "liest Variable", None, "Steuerungsvariable", "obj", "Programm/Kanal liest Variable.")
P("laeuftIn", "läuft in Kanal", "NCProgramm", "Kanal", "obj", "Programm → Kanal.")
P("hatFaehigkeit", "hat Fähigkeit", "Rolle", "Faehigkeit", "obj", "")
P("faehigkeitFuer", "Fähigkeit für", "Faehigkeit", "Maschine", "obj", "")
P("liestAus", "liest aus", "GrafanaDashboard", "Datenquelle", "obj", "")
P("meldetUeber", "meldet über", "Problemregel", "Benachrichtigungskanal", "obj", "")
P("definiertIn", "definiert in", None, "Dokument", "obj", "Projektdokument mit der ausführlichen Beschreibung.")

# Daten-Eigenschaften
P("nummer", "Nummer", None, "xsd:string", "dat", "Fachliche Nummer (Maschinen-, KS-, Artikel-, AG-, RG-Nummer …).")
P("maschinentyp", "Maschinentyp", "Maschine", "xsd:string", "dat", "")
P("normkapazitaet_h", "Normkapazität [h/Woche]", "Kostenstelle", "xsd:decimal", "dat", "", prodat="ksv.ks_nk")
P("leistungsgrad", "Leistungsgrad (soll/anwesend)", "Maschine", "xsd:decimal", "dat", "BDE 12 Monate, Stand 26.11.2026; > 1 in der Plantafel auf 1,0 begrenzt.")
P("bedienverhaeltnis", "Bedienverhältnis (Maschinen je Bediener)", "Maschine", "xsd:decimal", "dat", "Gemessen, Ø 2,3.")
P("portal", "Portal", "Maschine", "xsd:string", "dat", "links/rechts/keins.")
P("materialMaxDurchmesser_mm", "Material max. Ø [mm]", "Maschine", "xsd:decimal", "dat", "")
P("werkzeugId", "Werkzeug-ID", "Werkzeug", "xsd:string", "dat", "ID in Esprit/NC, z. B. HSP_V, ECO_D12.")
P("einstellmass_mm", "Einstellmaß L [mm]", "Werkzeug", "xsd:decimal", "dat", "ToolOffsetX/Y/Z aus Esprit. 0 = nicht vermessen.")
P("auskraglaenge_A_mm", "Auskraglänge A des Futters [mm]", "Werkzeugfutter", "xsd:decimal", "dat", "Aus dem Halternamen (SCHR-D16X75IK → 75).")
P("ausspannlaenge_mm", "Ausspannlänge [mm]", "Werkzeug", "xsd:decimal", "dat", "= Einstellmaß L − A; soll AL im Namen entsprechen.")
P("ausladung_AL_mm", "Ausladung AL [mm]", "Werkzeugkomponente", "xsd:decimal", "dat", "„AL“ im WinTool-Namen = Ausladung (bestätigt durch Inventarliste).", status="bestätigt")
P("durchmesser_mm", "Durchmesser [mm]", None, "xsd:decimal", "dat", "")
P("schneidenradius_mm", "Schneidenradius [mm]", "Werkzeug", "xsd:decimal", "dat", "ToolNoseRadius.")
P("dNummer", "D-Nummer", "Korrekturregister", "xsd:integer", "dat", "")
P("achse", "Korrekturachse", None, "xsd:string", "dat", "X, Z, R oder L.")
P("formel", "Formel", None, "xsd:string", "dat", "")
P("identNr", "Ident-Nr.", "Inventarposition", "xsd:string", "dat", "")
P("wintoolSyntax", "WinTool-Syntax", "Werkzeugkomponente", "xsd:string", "dat", "Entspricht genau dem Halternamen in Esprit.", status="bestätigt")
P("sollmass", "Sollmaß", "Merkmal", "xsd:string", "dat", "")
P("toleranz", "Toleranz", "Merkmal", "xsd:string", "dat", "ISO-286-Kurzzeichen oder Abmaße.")
P("blasenNr", "Blasen-Nr.", "Merkmal", "xsd:integer", "dat", "")
P("bedeutung", "Bedeutung", None, "xsd:string", "dat", "Bedeutung eines Codes/Parameters.")
P("wert", "Wert/Code", None, "xsd:string", "dat", "")
P("prioritaet", "Priorität", "Problemregel", "xsd:integer", "dat", "1 = höchste.")
P("regel", "Regel", None, "xsd:string", "dat", "Fachliche Regel in Worten/SQL-Kurzform.")
P("zeitraum", "Zeitraum", "Schicht", "xsd:string", "dat", "")
P("uid", "UID", None, "xsd:string", "dat", "Grafana-UID.")
P("dateiname", "Dateiname/Pfad", None, "xsd:string", "dat", "")

# Annotationen (gelten für alles)
ANNOT = [
    ("status", "Status", "bestätigt / dokumentiert / Annahme / Vorschlag / offen"),
    ("prodat", "Prodat-Abbildung", "Tabelle/Spalte in der Prodat-PostgreSQL"),
    ("quelle", "Quelle", "Datei oder Projektdokument, aus dem der Begriff stammt"),
    ("modul", "Modul", "Ontologie-Modul"),
    ("nichtVerwechselnMit", "nicht verwechseln mit", "Ähnlich benannter, aber anderer Begriff"),
]

# ---------------------------------------------------------------- Instanzen
I_ = []
def I(id, klasse, label, props=(), status=None, notiz=None):
    I_.append(dict(id=id, klasse=klasse, label=label, props=list(props), status=status, notiz=notiz))
R = lambda x: ("ref", x)   # Verweis auf Instanz/Klasse

# Kostenstellen / Maschinen
I("KS_EMCO", "Kopfkostenstelle", "EMCO (Kapa-Überwachung HU Drehen)", [("normkapazitaet_h", "334.08")])
I("KS_60", "Kostenstelle", "KS 60 Fremdvergabe", [("nummer", "60")])
I("KS_5001", "Kostenstelle", "KS 5001 NC-Programmierung", [("nummer", "5001")])
for nr, typ, kapa, lg, bv, portal in [
    ("7193", "EMCO Hyperturn 65 Powermill", "91", "0.87", "2.44", "links"),
    ("7194", "EMCO Hyperturn 65 Powermill", "91", "0.91", "2.39", "links"),
    ("7232", "EMCO Hyperturn 65 Powermill Big Bore", "91", "1.03", "2.60", "rechts"),
    ("7158", "EMCO Hyperturn 65-1000 Duoturn", "91", "0.98", "2.27", None),
    ("7159", "EMCO Hyperturn 65-1000 Duoturn", "72", "1.13", "2.56", None),
    ("7072", "EMCO Twin 65 RG II", "40", "0.75", "2.06", None),
]:
    p = [("nummer", nr), ("maschinentyp", typ), ("normkapazitaet_h", kapa), ("leistungsgrad", lg),
         ("bedienverhaeltnis", bv), ("gehoertZuKopfkostenstelle", R("KS_EMCO"))]
    if portal: p.append(("portal", portal))
    if nr == "7072": p.append(("materialMaxDurchmesser_mm", "65"))
    I("M" + nr, "DrehFraeszentrum", "Maschine " + nr, p, notiz="Leistungsgrad/Bedienverhältnis: BDE-Auswertung 12 Monate (Stückzeit-Buchung), Stand 26.11.2026.")
I("M7044", "Maschine", "Maschine 7044 (Testmaschine Plantafel)", [("nummer", "7044")], notiz="Einzelmaschine, Rüsten nur Frühschicht, Spät nur Mitbetreuung.")

# Kanäle / Komponenten HT65 (Referenz 7193)
I("HT65_K1", "Kanal", "Kanal 1 (Frässpindel, Magazin)", [("nummer", "1"), ("steuert", R("Fraesspindel")), ("steuert", R("HT65_Magazin"))], status="dokumentiert", notiz="Referenz Maschine 7193.")
I("HT65_K2", "Kanal", "Kanal 2 (unterer Revolver)", [("nummer", "2"), ("steuert", R("HT65_Revolver"))], status="dokumentiert")
I("HT65_K4", "Kanal", "Kanal 4 (Portal)", [("nummer", "4"), ("steuert", R("HT65_Portal"))], status="Vorschlag", notiz="Universell, keine WAITM mit K4, nur RG-Parameter.")
I("HSP", "Werkstueckspindel", "Hauptspindel (HSP)", [("bedeutung", "SETMS(1), Nullpunkt G54, CH1 im AG-Namen")])
I("GSP", "Werkstueckspindel", "Gegenspindel (GSP)", [("bedeutung", "SETMS(2), Nullpunkt G55, CH2 im AG-Namen")])
I("AngetriebeneWZ", "Werkzeugspindel", "Antrieb angetriebene Werkzeuge", [("bedeutung", "SETMS(4)")])
I("Fraesspindel", "Werkzeugspindel", "Frässpindel (Spindel 3)", [("hatSchnittstelle", R("HSK_A63"))])
I("HT65_Revolver", "Revolver", "Unterer Revolver BMT55, 12 Stationen", [("hatSchnittstelle", R("BMT55"))])
I("HT65_Magazin", "Werkzeugmagazin", "Werkzeugmagazin Frässpindel", [("hatSchnittstelle", R("HSK_A63"))])
I("HT65_Portal", "Portallader", "Portallader", [])
I("RTG", "Greifer", "Rohteilgreifer (RTG)")
I("FTG", "Greifer", "Fertigteilgreifer (FTG)")
# Verknüpfung Maschine 7193 → Kanäle/Komponenten
for inst in I_:
    if inst["id"] == "M7193":
        inst["props"] += [("hatKanal", R("HT65_K1")), ("hatKanal", R("HT65_K2")), ("hatKanal", R("HT65_K4")),
                          ("hatKomponente", R("HSP")), ("hatKomponente", R("GSP")), ("hatKomponente", R("Fraesspindel")),
                          ("hatKomponente", R("HT65_Revolver")), ("hatKomponente", R("HT65_Magazin")), ("hatKomponente", R("HT65_Portal"))]

I("BMT55", "Werkzeugschnittstelle", "BMT55", [("bedeutung", "Revolverschnittstelle, Anlagefläche 64 × 64; Bezugspunkt Mitte Schnittstelle")])
I("HSK_A63", "Werkzeugschnittstelle", "HSK-A63", [("bedeutung", "Bund Ø63, Kegel ca. 32 lang; Bezugsebene HSK-Planfläche")])

# Betriebsarten
I("BA_ErstesTeil", "Betriebsart", "Erstes Teil (nur HSP)", [("bedeutung", "_HSP=1, _GSP=2 (nur Übergabe)")], status="Annahme")
I("BA_Produktion", "Betriebsart", "Produktion (beide Seiten)", [("bedeutung", "_HSP=1, _GSP=1")], status="Annahme")
I("BA_LetztesTeil", "Betriebsart", "Letztes Teil (nur GSP)", [("bedeutung", "_HSP=0, _GSP=1")], status="Annahme")
I("GUD_HSP", "GUDVariable", "_HSP", [("bedeutung", "Customer Mask: HSP-Bearbeitung aktiv")], status="bestätigt")
I("GUD_GSP", "GUDVariable", "_GSP", [("bedeutung", "Customer Mask: GSP-Bearbeitung aktiv")], status="bestätigt")

# Nullpunkte, R-Parameter
I("G54", "Nullpunkt", "G54 (HSP)", [("formel", "R62+R63+R64+R74")])
I("G55", "Nullpunkt", "G55 (GSP)", [("formel", "R60−R65−R66−R67")])
for nr, bed in [("57", "Hochdruck-Kühlung"), ("58", "Wasser"), ("59", "Spülung"), ("60", "Z-Lage GSP / Übergabe (Z3=R60 beim Parken)"), ("74", "Nullpunktanteil, in PARAMETER (Esprit) gesetzt (−0,35)")]:
    I("R" + nr, "RParameter", "R" + nr, [("nummer", nr), ("bedeutung", bed)])

# RG-Parameter
RG = [
    ("30", "Portalauftrag (1 FT aus GSP, 2 RT in HSP, 3 Reststück aus HSP, 9 Grundstellung)", "Vorschlag", "K1/K2"),
    ("31", "Quittung = erledigter Auftrag", "Vorschlag", "K4"),
    ("32", "Portalstatus: 0 bereit, n = arbeitet an Auftrag n", "Vorschlag", "K4"),
    ("33", "Portalbetrieb: 1 Portal, 0 Hand (PORTAL_AUFTRAG macht M0)", "Vorschlag", "PARAMETER_MAIN"),
    ("34", "Losende: kein Rohteil mehr → Zyklusende M30", "Vorschlag", "K4"),
    ("35", "Ablagewunsch FT: 0 nach PARAMETER_MAIN, 1 Palette, 2 Stauband, 3 Prüfteil", "Vorschlag", "Esprit-Makro"),
    ("1", "Teilezähler (ENTLADEN)", "dokumentiert", None),
    ("2", "Ablageplatz (+10 je Teil, offen)", "dokumentiert", None),
    ("5", "FT auf Stauband", "dokumentiert", None),
    ("6", "Stauband leeren", "dokumentiert", None),
    ("7", "Stangenende", "dokumentiert", None),
    ("9", "Greiferzustand: 0 leer, 1 RT, 2 FT, 3 beide, 4 Reststück", "dokumentiert", None),
    ("40", "Stapelhöhe", "dokumentiert", None),
    ("57", "RT zentrieren", "dokumentiert", None),
    ("58", "Maschinennummer", "dokumentiert", None),
    ("59", "FT auskippen", "dokumentiert", None),
    ("60", "Reihenfolge RTG auf / HSP zu beim Beladen", "dokumentiert", None),
    ("80", "Stückzahl-Stopp Standzeit (9999 = aus)", "dokumentiert", None),
]
for nr, bed, st, schreiber in RG:
    n = f"RG[{nr}]" + (f" – schreibt {schreiber}" if schreiber else "")
    I("RG" + nr, "RGParameter", n, [("nummer", nr), ("bedeutung", bed)], status=st,
      notiz="Frei an allen Portalmaschinen? noch nicht verifiziert." if st == "Vorschlag" else None)
I("RG42_50", "RGParameter", "RG[42]–RG[50]", [("bedeutung", "Palette Q1 Teil 1–9")])
I("RG21_25", "RGParameter", "RG[21/22/24/25]", [("bedeutung", "alter Handshake, entfällt")], status="Vorschlag")

for code, bed in [("1", "Fertigteil aus GSP entladen"), ("2", "Rohteil in HSP beladen"), ("3", "Reststück aus HSP"), ("9", "Grundstellung")]:
    I("PA" + code, "PortalAuftrag", f"Portalauftrag {code}", [("wert", code), ("bedeutung", bed), ("schreibt", R("RG30"))], status="Vorschlag")
I("HS_Portal", "Handshake", "Handshake Maschine–Portal",
  [("regel", "1) Maschine RG30=Auftrag 2) Portal RG31=Auftrag (draußen, Klappe zu) 3) Maschine RG30=0 4) Portal RG31=0; neuer Auftrag erst bei RG31=0; Timeout ~5 min → Meldung + M0")], status="Vorschlag")
for code, n in [("0", "nach PARAMETER_MAIN"), ("1", "Palette"), ("2", "Stauband"), ("3", "Prüfteil")]:
    I("Ablage" + code, "Ablageort", f"Ablage {code}: {n}", [("wert", code)])

# Programme
for name, kl, kanal, bed in [
    ("1_MAIN_MPF", "Hauptprogramm", "HT65_K1", "Kanal 1, aus Esprit"),
    ("2_MAIN_MPF", "Hauptprogramm", "HT65_K2", "Kanal 2, aus Esprit"),
    ("PORTAL_DIENST_MPF", "Hauptprogramm", "HT65_K4", "Ersetzt PORTAL_MAIN; Auftragsschleife"),
    ("PORTAL_AUFTRAG_SPF", "Unterprogramm", None, "Aufruf aus Esprit-Makro in K1/K2; Handshake, Timeout"),
    ("ENTLADEN_GSP_SPF", "Unterprogramm", "HT65_K4", "FT aus GSP entnehmen"),
    ("BELADEN_HSP_SPF", "Unterprogramm", "HT65_K4", "RT in HSP laden"),
    ("STAUBAND_TAKTEN_SPF", "Unterprogramm", "HT65_K4", "Band takten mit G4 F=Zeit"),
    ("PARAMETER_SPF", "Unterprogramm", None, "Nullpunkte, Spanndruck H1/H2, Kühlung"),
    ("TOOLLIST_SPF", "Werkzeugliste", None, "Werkzeugliste im ARC, getrennt WZG CH1/CH2"),
]:
    p = [("dateiname", name.replace("_MPF", ".MPF").replace("_SPF", ".SPF")), ("bedeutung", bed)]
    if kanal: p.append(("laeuftIn", R(kanal)))
    st = "Vorschlag" if name.startswith(("PORTAL", "ENTLADEN", "BELADEN", "STAUBAND")) else None
    I(name, kl, name.replace("_MPF", ".MPF").replace("_SPF", ".SPF"), p, status=st)
for i in I_:
    if i["id"] == "PORTAL_AUFTRAG_SPF":
        i["props"] += [("schreibt", R("RG30")), ("liest", R("RG31")), ("liest", R("RG33"))]
    if i["id"] == "PORTAL_DIENST_MPF":
        i["props"] += [("liest", R("RG30")), ("schreibt", R("RG31")), ("schreibt", R("RG32")), ("schreibt", R("RG34")), ("liest", R("RG35")),
                       ("ruftAuf", R("ENTLADEN_GSP_SPF")), ("ruftAuf", R("BELADEN_HSP_SPF")), ("ruftAuf", R("STAUBAND_TAKTEN_SPF"))]

for z, b in [("CYCLE81", "Bohren (MCALL)"), ("CYCLE82", "Bohren mit Verweilzeit (MCALL)"), ("CYCLE800", "Schwenken; B90 = radiale Werkzeugachse")]:
    I(z, "Zyklus", z, [("bedeutung", b)])

for m, b in [("PARKEN", "K1 Z3=R60, WAITM(10); K2 parken"), ("ENTLADEN", "K2: SPOS, PORTAL_AUFTRAG(1,Ablage) – im Block IF _GSP==1"),
             ("BELADEN", "K1: SPOS, PORTAL_AUFTRAG(2) – im Block IF _HSP==1"), ("ZYKLUSENDE", "GOTOS bzw. M30 bei Losende"),
             ("UEBERGABE", "Übergabe HSP→GSP parametrisch (R30–R33, FXS)")]:
    I("Makro_" + m, "Kundenmakro", f"Esprit-Makro {m}", [("bedeutung", b)], status="Vorschlag")

# Korrekturregeln
for id, merk, achse, f in [
    ("KR_DmGedreht", "Ø gedreht (außen/innen)", "X", "ΔX = Soll − Ist (Durchmesserwert)"),
    ("KR_FraesInnen", "Ø/Breite gefräst mit G41/G42, innen", "R", "ΔR = (Ist − Soll)/2"),
    ("KR_FraesAussen", "Ø/Breite gefräst mit G41/G42, außen", "R", "ΔR = (Soll − Ist)/2"),
    ("KR_FraesOhneG41", "Ø/Breite gefräst ohne G41/G42", "-", "nicht korrigierbar"),
    ("KR_Bohrer", "Bohrer-/Reibahlen-Ø", "-", "nicht korrigierbar, Werkzeug prüfen"),
    ("KR_TiefeStirn", "Tiefe ab Stirn (Drehen)", "Z", "ΔZ = Ist − Soll"),
    ("KR_LaengeDreh", "Länge/Dicke bis gedrehte Fläche", "Z", "ΔZ = Soll − Ist"),
    ("KR_Fraestiefe", "Frästiefe", "L", "ΔL = Ist − Soll"),
    ("KR_Restdicke", "Restdicke", "L", "ΔL = Soll − Ist"),
    ("KR_Fase", "Fase mit Fasenfräser", "L", "ΔL = Ist − Soll"),
    ("KR_FormLage", "Form/Lage, Rauheit, Winkel, Radien", "-", "nicht über Verschleiß"),
]:
    I(id, "Korrekturregel", merk, [("achse", achse), ("formel", f)], status="dokumentiert",
      notiz="Ziel Toleranzmitte; Vorzeichen je Revolverseite und Durchmesser/Radius an 7193 noch zu bestätigen.")

for id, regel in [
    ("PP_Einstellmass0", "Einstellmaß = 0 → Werkzeug nicht vermessen"),
    ("PP_Ausspannung", "Ausspannung (L − A) ≠ AL im Namen"),
    ("PP_Schrumpf", "Schrumpffutter-Ø passt nicht zum Werkzeug-Ø"),
    ("PP_FutterNr", "Futter-Nummer (#…) ≠ Werkzeug-ID"),
    ("PP_Inventar", "Bauteil im Inventar mehrdeutig oder nicht vorhanden"),
]:
    I(id, "Plausibilitaetspruefung", regel, [("regel", regel), ("erzeugtVon", R("gen_py"))])

for c, b in [("s", "sicher"), ("w", "wahrscheinlich"), ("u", "unsicher"), ("offen", "offen (rot)"), ("ALLG", "allgemeine Angabe / Schriftfeld")]:
    I("ZS_" + c, "Zuordnungssicherheit", f"{c} = {b}", [("wert", c)])

# Inventarlisten
for id, d, b in [("Inv_HU", "Inventar_HU.xlsx", "Klemmhalter, Bohrstangen, Adapter"),
                 ("Inv_Grundhalter", "Inventar_Grundhalter_Starr_HU.xlsx", "starre BMT55-Grundhalter"),
                 ("Inv_AWZ", "Inventar_AWZ_HU.xlsx", "angetriebene Halter; Spalte Kostenstelle = Maschine zuletzt"),
                 ("Inv_Spannzangen", "Spannzangenbestand_Werk_2_BZI65.xlsx", "Werkstück-Spannzangen; noch nicht im Rüstblatt")]:
    I(id, "Inventarliste", d, [("dateiname", d), ("bedeutung", b)])

# Skripte
for s, b in [("pipeline_py", "Gesamtablauf"), ("ruestblatt_extract_py", "ARC, .esprit, .prnx lesen"),
             ("komponenten_py", "Inventar laden, Halter zuordnen"), ("holders_py", "Halterketten deuten"),
             ("draw_py", "SVG-Zusammenbauzeichnungen"), ("nc_analyse_py", "Schnittweg, Zeiten, X/Z-Bereiche je AG"),
             ("gen_py", "HTML Werkzeugraum + Rüstblatt, Plausibilitätsprüfungen"), ("zuordnung_py", "Prüfblasen → Werkzeug-Vorschlag"),
             ("korrektur_py", "Korrekturliste"), ("markieren_py", "Zeichnung einfärben")]:
    I(s, "Skript", s.replace("_py", ".py"), [("dateiname", "claude/werkzeuge/" + s.replace("_py", ".py")), ("bedeutung", b)])
I("layout_json", "Layoutkonfiguration", "layout.json", [("dateiname", "claude/werkzeuge/layout.json")])

# Beispiel-Auftrag
I("Art_ZN102421", "Artikel", "ZN102421 Planetenträger i20", [("nummer", "ZN102421")], notiz="Erstes Rüstblatt-Beispiel, Maschine 7193, Taktzeit ≈ 23:55 min (Schätzung).")
I("Z_ZN102421_C", "Zeichnung", "ZN102421 Index C", [("beschreibtArtikel", R("Art_ZN102421"))])
I("Z_ZN103458_c", "Zeichnung", "ZN103458_c", [("ersetzt", R("Z_ZN102421_C")), ("beschreibtArtikel", R("Art_ZN102421"))],
  notiz="133 Blasen, 24 automatisch sicher zugeordnet; geprüfte Zuordnung claude/merkmale/ZN103458_c.zuordnung.json")
I("Art_49221010_1", "Artikel", "49221010-1", [("nummer", "49221010-1")], notiz="Dauerläufer auf 7232/7159/7158; Bedarf über Artikel zugeordnet.")

# Planung
for id, n, z in [("S_Frueh", "Frühschicht", "Mo–Fr 06:00–14:30"), ("S_Spaet", "Spätschicht", "Mo–Do 14:00–23:45"),
                 ("S_Mannlos", "Mannlos", "Nächte Mo–Do, Fr 14:30 – Mo 06:00, Feiertage SH"),
                 ("S_Sonder", "Sonderschicht", "Samstag, nur zum Defizitabbau (mitpln oder Szenario)")]:
    I(id, "Schicht", n, [("zeitraum", z)])
for id, n, r in [("A_Rot", "rot", "Ende inkl. Nachfolge-AG + Transport nach Bedarfstermin"), ("A_Gelb", "gelb", "Puffer < 3 AT"),
                 ("A_Grau", "grau", "kein offener Bedarf (Lagerfertigung, Lückenfüller)"), ("A_Fett", "fett = bereit", "Vorgänger erledigt bzw. Material abgebucht"),
                 ("A_Unterstrichen", "unterstrichen", "Termin verschoben (ag_termv)")]:
    I(id, "Ampelstatus", n, [("regel", r)])
for id, n in [("ML_lagernd", "lagernd"), ("ML_bestellt", "bestellt"), ("ML_fehlt", "fehlt")]:
    I(id, "Materiallage", n, [("wert", n)])
for id, n, z in [("T_intern", "intern", "15 min / 4 h (Zuordnung offen)"), ("T_int_ext", "intern → extern", "2 Tage"),
                 ("T_ext_int", "extern → intern", "1 Tag"), ("T_ext_ext", "extern → extern", "3 Tage")]:
    I(id, "Transportzeit", n, [("wert", z)])

for id, n, r in [("Rolle_Einrichter", "Einrichter/Rüster", "rüstet und bedient; Rüsten bindet voll (mit Faktor)"),
                 ("Rolle_Bediener", "Bediener", "bedient anteilig (Bedienverhältnis)"),
                 ("Rolle_Programmierer", "NC-Programmierer (KS 5001)", "erstellt Esprit/ARC"),
                 ("Rolle_Werkzeugraum", "Werkzeugraum/Voreinstellung", "baut Halterketten, misst Einstellmaße")]:
    I(id, "Rolle", n, [("bedeutung", r)])
I("Rolle_Controller", "Rolle", "Controller (Controlling)",
  [("bedeutung", "wertet Werkzeugkosten je Auftrag/Artikel/KST, Standzeiten, Bestandswerte, Rüst- und Laufzeiten aus; nur lesend und nur aggregiert, keine Auswertung je Person (DSGVO/BDSG). Brainstorming aller Rollen: docs/ROLLEN.md")],
  status="Vorschlag", notiz="Anwender 13.12.2026: Rolle aufnehmen; gemeint ist das Controlling (nicht die Qualitätskontrolle).")
for id, n, r in [("Rolle_LagerEinkauf", "Lager / Einkauf", "Bestellvorschläge aus Meldebestand und Werkzeugbedarf, Lieferanten, Preise, Wiederbeschaffungszeit"),
                 ("Rolle_QS", "Qualitätssicherung / Messraum", "Prüfmittel und Kalibrierung, Messtaster, Zeiss-Messprogramme, Freigabe Erstteil"),
                 ("Rolle_Meister", "Meister / Fertigungsleitung", "entscheidet bei Konflikten: Prioritäten, Personaleinsatz, organisatorische Ausnahmen; Empfänger der Alarme; eine Person je Schicht. Werkzeug-Ausnahmen gibt er nicht frei (Regel_AusnahmeEskalation)"),
                 ("Rolle_Instandhaltung", "Instandhaltung", "Störmeldungen und Wartung der Maschinen"),
                 ("Rolle_Admin", "Administrator / IT", "Benutzer, AD-Gruppen, Rollenrechte, Geräte, Sicherung")]:
    I(id, "Rolle", n, [("bedeutung", r)], status="Vorschlag", notiz="Anwender 13.12.2026: aufgenommen. Details docs/ROLLEN.md.")
I("F_RuestenEMCO", "Faehigkeit", "Rüsten EMCO", [("faehigkeitFuer", R("M7193")), ("faehigkeitFuer", R("M7194")), ("faehigkeitFuer", R("M7232")), ("faehigkeitFuer", R("M7158")), ("faehigkeitFuer", R("M7159"))])
I("F_Bedienen", "Faehigkeit", "Bedienen EMCO + 7072", [("faehigkeitFuer", R("M7072"))])

for id, prio, n, r in [("PR_Termin", 1, "Bedarfstermin überschritten", "Kundenbezug und Bedarfstermin < heute"),
                       ("PR_MatFehlt", 1, "Material fehlt", "mat_lage = 'fehlt'"),
                       ("PR_MatSpaet", 2, "Material kommt zu spät", "bestellt und Materialtermin > Bedarfstermin − 3 Tage"),
                       ("PR_Planstart", 2, "Planstart überschritten, nicht startbar", "Planstart < jetzt, nicht begonnen, Vorgänger offen oder Material bestellt/fehlt"),
                       ("PR_NCfehlt", 3, "NC-Programm fehlt, Start < 2 Tage", "a2w_ncdone nicht gesetzt, Planstart < jetzt + 2 Tage")]:
    I(id, "Problemregel", n, [("prioritaet", str(prio)), ("regel", r), ("meldetUeber", R("Teams"))])
I("Teams", "Benachrichtigungskanal", "Microsoft Teams (Workflow-Webhook)")
I("DS_Prodat", "Datenquelle", "Prodat PostgreSQL (lesend)", [("uid", "aea9klmchyl1cf")])
I("DB_Plantafel", "GrafanaDashboard", "Plantafel (Entwurf v4)", [("dateiname", "claude/plantafel/plantafel_dashboard.json"), ("liestAus", R("DS_Prodat"))])
I("DB_Test7044", "GrafanaDashboard", "Plantafel Test 7044", [("uid", "plantafel-test-7044"), ("liestAus", R("DS_Prodat"))])

# ---------------------------------------------------------------- Begriffsfallen
BEGRIFFSFALLEN = [
    ("Arbeitsgang", "Prodat-AG (ab2.a2_n, Kostenstelle, Soll-Zeit) ≠ NC-Arbeitsgang (GROUP_BEGIN „NNN: Name“ in Esprit/ARC). Eine Prodat-AG „Drehen 7193“ enthält viele NC-Arbeitsgänge.", ["PlanArbeitsgang", "NCArbeitsgang"]),
    ("Werkzeug", "Esprit/NC-Werkzeug (T=\"ID\", Einstellmaß) ≠ Inventarposition (physisches Teil, Ident-Nr.) ≠ Prodat-Artikel der Klasse WKZ…", ["Werkzeug", "Inventarposition", "WerkzeugArtikel"]),
    ("Kanal / Kostenstelle", "„Kanal 2“ ist ein NC-Kanal der Steuerung, keine Kostenstelle. Maschinen-Nr. = KS-Nr.", ["Kanal", "Kostenstelle"]),
    ("R-Parameter / RG", "R57 (kanallokal, Hochdruck) ≠ RG[57] (global, RT zentrieren). Gleiche Nummer, andere Bedeutung!", ["RParameter", "RGParameter"]),
    ("A / AL / L", "A = Auskraglänge des Futters (Name), AL = Ausladung im WinTool-Namen, L = Einstellmaß aus Esprit. Ausspannung = L − A ≈ AL.", ["Werkzeugfutter", "Werkzeugkomponente", "Werkzeug"]),
    ("Station > 12", "Esprit-Station 13–24 = zweiter Platz derselben BMT55-Station (Doppelhalter), keine eigene Station.", ["RevolverStation"]),
    ("radial / axial", "Inventar führt WTO 420525027-55 als RADIAL, Esprit nutzt es auf der GSP-Stirn. Bedeutung an der HT65 offen.", ["AngetriebenerHalter"]),
    ("Spindel 3", "Frässpindel heißt Spindel 3; SETMS(4) sind die angetriebenen Werkzeuge.", ["Spindel"]),
]

OFFEN = [
    "RG[30]–RG[35] an allen Portalmaschinen frei?",
    "_HSP/_GSP-Werte je Betriebsart bestätigen; sind sie aus dem NC beschreibbar (GUD)?",
    "Korrektur-Vorzeichen je Revolverseite; X-Verschleiß an 7193 als Durchmesser oder Radius?",
    "radial/axial bei angetriebenen Haltern an der HT65.",
    "ag_astat-Codes (E, I, R …), ak_bes = Bestellt?, TRecnoParam param9/10/11.",
    "Transportzeit intern: wann 15 min, wann 4 h?",
    "Bedeutung M89/M90; RG[2] +10 je Teil.",
]

# =================================================================== Modul findus (ab v0.2)
# Werkzeugpass, Exemplare, Messwerte, Einsatz, Systemlandschaft. Quelle: Chat 23.–27.11.2026, FINDUS-Prototyp.
VERSION = "0.2"
MODULE["findus"] = "FINDUS: Werkzeugpass, Exemplare mit Chip, Messwerte, Einsatz, Systemlandschaft und Schnittstellen"

C("Komplettwerkzeug", "Komplettwerkzeug (KPW)", "Werkzeugbaugruppe", "findus", "Typ eines zusammengebauten Werkzeugs mit eindeutiger KPW-ID (laut Prozessdoku Fräserei 6-stellig; WinTool-Handout nannte 5-stellig – prüfen): Stückliste aus Komponenten plus Sollgeometrie. Beschreibt WAS gebaut wird, nicht das einzelne Stück.", synonyme=["KPW", "KPW-Nummer", "Komplettwerkzeugnummer"], verwechsle=["Werkzeugexemplar"], status="Vorschlag")
C("Werkzeugexemplar", "Werkzeugexemplar (physische ID)", None, "findus", "Ein real zusammengebautes Komplettwerkzeug, eindeutig über die Chip-UID. Trägt Messwerte und Einsatzhistorie vom Zusammenbau bis zum Zerlegen.", synonyme=["Exemplar", "phys. ID", "physisches Werkzeug"], verwechsle=["Komplettwerkzeug", "Inventarposition"], status="Vorschlag")
C("RFIDChip", "RFID-Chip (Neosid NeoTAG)", None, "findus", "HF-Datenträger 13,56 MHz, ISO/IEC 15693, NFC Forum Type 5 am Halter. FINDUS nutzt nur die feste UID als Identität; Messdaten liegen führend in der Datenbank.", synonyme=["Chip", "Datenträger", "Tag"], status="Vorschlag")
C("Messwert", "Messwert", None, "findus", "Messung eines Exemplars (Länge Z/X, Radius, Verschleiß, Standzeit) mit Zeitpunkt und Quelle (Zoller, Steuerung, manuell). Wird nie überschrieben, nur ergänzt.", status="Vorschlag")
C("Einsatz", "Einsatz", None, "findus", "Aufenthalt eines Exemplars an einem Ort (Maschine mit T-Nummer/Platz oder Lagerort) von–bis, optional für eine ABK. Ersetzt die WinTool-/VF-Sicht 'Werkzeug in Maschine'.", status="Vorschlag")
C("Werkzeugpass", "Werkzeugpass", "Dokument", "findus", "Sicht auf ein Exemplar: aktuelle Messwerte, aktueller Ort, Messhistorie. Ziel: jederzeit wissen, welche Messwerte ein zusammengebautes Werkzeug hat – auch außerhalb der Maschine.", status="Vorschlag")
C("Lagerort", "Lagerort (Werkzeugraum)", None, "findus", "Ort außerhalb der Maschine: Werkzeugregal, Vorbereitungsregal, Rückgaberegal.", status="Vorschlag")
C("Buchung", "Buchung (Journal)", None, "findus", "Protokollierter Vorgang: Zusammenbau, Messung, Auftrag, Rückgabe, Umlagerung, Zerlegen, Nachbuchen. Mit Zeitpunkt und Person (nur ID).", status="Vorschlag")
C("ITSystem", "IT-System", None, "findus", "Software/Plattform in der Werkzeug- und Fertigungsdatenkette.", status="dokumentiert")
C("Datenschnittstelle", "Datenschnittstelle", None, "findus", "Technischer Zugang zu einer Steuerung oder einem System (OPC UA, CMI, Netzlaufwerk, ODBC).", status="dokumentiert")

P("istExemplarVon", "ist Exemplar von", "Werkzeugexemplar", "Komplettwerkzeug", "obj", "Exemplar → KPW-Typ.")
P("hatChip", "hat Chip", "Werkzeugexemplar", "RFIDChip", "obj", "Identität des Exemplars.")
P("hatMesswert", "hat Messwert", "Werkzeugexemplar", "Messwert", "obj", "Alle Messungen, chronologisch.")
P("hatEinsatz", "hat Einsatz", "Werkzeugexemplar", "Einsatz", "obj", "Aufenthalte; genau einer ohne Ende = aktueller Ort.")
P("einsatzAn", "Einsatz an", "Einsatz", None, "obj", "Maschine oder Lagerort.")
P("einsatzFuer", "Einsatz für", "Einsatz", "Fertigungsauftrag", "obj", "ABK, für die das Exemplar bereitgestellt/eingesetzt wurde.")
P("gemessenMit", "gemessen mit", "Messwert", "ITSystem", "obj", "Quelle: Zoller, Steuerung (über OPC UA) oder manuell.")
P("ersetztDurch", "wird ersetzt durch", "ITSystem", "ITSystem", "obj", "Geplante Ablösung.")
P("angebundenUeber", "angebunden über", None, "Datenschnittstelle", "obj", "System/Maschine → Schnittstelle.")
P("fuehrendFuer", "führend für", "ITSystem", "xsd:string", "dat", "Welche Daten das System führend hält.")
P("chipUid", "Chip-UID", "RFIDChip", "xsd:string", "dat", "ISO-15693-UID, 8 Byte hex, beginnt mit E0.")
P("standzeit_prozent", "Reststandzeit [%]", "Werkzeugexemplar", "xsd:decimal", "dat", "")
P("verschleiss_mm", "Verschleißkorrektur [mm]", "Messwert", "xsd:decimal", "dat", "Aus der Steuerung zurückgelesen.")
P("zeitpunkt", "Zeitpunkt", None, "xsd:string", "dat", "ISO-8601.")

# Systeme
I("Sys_Prodat", "ITSystem", "Prodat (ERP, PostgreSQL)", [("fuehrendFuer", "Artikel inkl. Werkzeugkomponenten, Lagerbestand, ABK/AG, Termine, Kosten"), ("angebundenUeber", R("SS_ProdatLesend"))], status="dokumentiert", notiz="Testphase FINDUS: nur lesend auf Prodat. Später schreibt FINDUS direkt in die Prodat-Datenbank (Entscheidung Anwender 11.12.2026, wurde schon früher so gemacht). Langfristig wird Prodat abgelöst; FINDUS-Datenbank wird führend.")
I("Sys_FINDUS", "ITSystem", "FINDUS (Fertigungsnahe Informationsplattform für Disposition und Übersicht von Schneidwerkzeugen)", [("fuehrendFuer", "Komplettwerkzeug-Stamm, Exemplare (Chip-UID), Messwerte, Einsatz, Journal, NC-Freigabe-Metadaten")], status="Vorschlag", notiz="Eigenes Schema findus in eigener PostgreSQL-DB; UI als Web-App, Auswertung in Grafana. Prototyp mit Testdatenbank existiert (27.11.2026).")
I("Sys_WinTool", "ITSystem", "WinTool (SQL Server, WTData.dbo)", [("ersetztDurch", R("Sys_FINDUS")), ("fuehrendFuer", "bisher: KPW-Stamm (tools/toolparts), Komponenten (parts), Werkzeuglisten (toollists/toollist), Zusammenbauzeichnungen aus DXF-Vorlagen")], status="Vorschlag", notiz="Entscheidung des Anwenders 27.11.2026: WinTool spielt künftig keine Rolle; Abbildung über Prodat + FINDUS. Daten einmalig per ODBC (DSN wintool) migrieren.")
I("Sys_ValueFacturing", "ITSystem", "ValueFacturing (Reinhausen)", [("ersetztDurch", R("Sys_FINDUS")), ("fuehrendFuer", "bisher an DMG: Werkzeug-Management, Zoller-Voreinstellprogramm, Postprozessor, Datenübertragung, NC-Management")], status="Vorschlag", notiz="Ablösegrund: kein RFID, Messwerte gehen beim Ausbau aus der Maschine verloren.")
I("Sys_Zoller", "ITSystem", "Zoller Einstell- und Messgerät", [], status="dokumentiert", notiz="Die Übertragung an die Maschine übernimmt FINDUS, nicht der Zoller (Abschnitt Maschinenanbindung). Die Chip-UID läuft über LongComment/TFK1; ob der Zoller TFK1 zurückspiegelt, wird am Gerät getestet (siehe Offen).")
I("Sys_Esprit", "ITSystem", "Esprit (CAM)", [("fuehrendFuer", "Halterketten je Programm, Einstellmaß L, Werkzeugliste je NC-Programm")], status="dokumentiert")
I("Sys_Grafana", "ITSystem", "Grafana", [], status="dokumentiert")
# Schnittstellen
I("SS_OPCUA_Heidenhain", "Datenschnittstelle", "OPC UA (Heidenhain, DMG)", [("bedeutung", "vorhanden; Werkzeugtabelle/Standzeit lesen, ggf. Programme übertragen")], status="dokumentiert")
I("SS_OPCUA_Siemens", "Datenschnittstelle", "OPC UA (Siemens Sinumerik, EMCO)", [("bedeutung", "vorhanden; Werkzeugdaten lesen, ggf. Programme übertragen")], status="dokumentiert")
I("SS_CMI_Siemens", "Datenschnittstelle", "CMI (Siemens)", [("bedeutung", "im Einsatz laut Anwender; genaue Bedeutung/Umfang offen")], status="offen")
I("SS_ProdatLesend", "Datenschnittstelle", "Prodat PostgreSQL lesend", [("bedeutung", "Views/Abfragen, Grafana-Datenquelle aea9klmchyl1cf")], status="dokumentiert")
# Lagerorte
for id, n in [("LO_Rueckgabe", "Rückgaberegal"), ("LO_Vorbereitung", "Vorbereitungsregal"), ("LO_Werkzeugregal", "Werkzeugregal (WR-…)")]:
    I(id, "Lagerort", n, [], status="Vorschlag")

BEGRIFFSFALLEN.append(("Komplettwerkzeug / Exemplar", "KPW 10423 ist ein TYP (Stückliste, Sollmaße). Das Exemplar mit Chip E0:04:… ist EIN gebautes Stück mit eigenen Messwerten. Zwei gleiche KPW in einer Maschine = zwei Exemplare.", ["Komplettwerkzeug", "Werkzeugexemplar"]))
BEGRIFFSFALLEN.append(("Exemplar / Inventarposition", "Inventarposition = einzelne Komponente im Bestand (Halter, Futter). Exemplar = zusammengebautes Werkzeug aus mehreren Komponenten.", ["Werkzeugexemplar", "Inventarposition"]))
OFFEN += [
    "Speist WinTool heute die Esprit-Werkzeugbibliothek? Wenn ja: Esprit oder FINDUS wird führend für Halterketten/Sollgeometrie.",
    "KPW als Prodat-Stückliste abbilden oder nur in FINDUS?",
    "Siemens 'CMI': Bedeutung und Umfang.",
    "OPC UA: Dateizugriff für NC-Programme je Steuerungsversion verfügbar?",
]

# --- Zoller-Anbindung (aus VF-Hilfe „SettingDevice Adapter Zoller“, 30.11.2026)
I("SS_ZollerDbService", "Datenschnittstelle", "Zoller DB-Service (REST am Einstellgerät)", [("bedeutung", "Zoller-Produkt auf dem Einstellgerät; HTTP/HTTPS, Benutzer/Passwort; legt Werkzeugdatensätze (TransferType Tool) oder Einrichteblätter (SettingSheet) an; Rückmeldung der Messergebnisse aktiv per REST-Aufruf vom Gerät")], status="dokumentiert", notiz="Gehört zu Zoller, nicht zu VF – FINDUS kann dieselbe Schnittstelle nutzen.")
I("SS_ZollerAustausch", "Datenschnittstelle", "Zoller Austauschverzeichnis (XML über UNC-Freigabe)", [("bedeutung", "Soll-Daten als XML in TargetData-Ordner, Montagegrafiken in ToolGraphics; Ist-Daten zurück über Pilot-Ausgabe 'Ausgabe der Daten zur Maschine' (PostProcessorId Zoller.Dnc.StandardFormatter.PilotXmlFormatter), zyklisch abgefragt")], status="dokumentiert", notiz="Einfachster Weg für FINDUS ohne VF.")
for i in I_:
    if i["id"] == "Sys_Zoller":
        i["props"] += [("angebundenUeber", R("SS_ZollerDbService")), ("angebundenUeber", R("SS_ZollerAustausch"))]
P("zollerFeld", "Zoller-XML-Feld", None, "xsd:string", "dat", "Feld im Zoller-Werkzeugdatensatz.")
I("ZF_LongComment", "Datenschnittstelle", "Zoller-Feld LongComment", [("zollerFeld", "LongComment"), ("bedeutung", "Freitext, wird in der Standard-XML-Ausgabe zurückgegeben; VF legt dort eigene Felder als JSON ab → Träger für Chip-UID")], status="Vorschlag")
I("ZF_DuploNo", "Datenschnittstelle", "Zoller-Feld DuploNo", [("zollerFeld", "DuploNo"), ("bedeutung", "Schwesterwerkzeug-Nummer je ToolId; mögliche Exemplar-Kennung neben der UID")], status="Annahme")
OFFEN += [
    "Zoller-Werkzeugdatensätze (Messschritte, AdapterId) bleiben nach VF-Abschaltung in der Zoller-DB? Wer pflegt neue?",
]

# --- 30.11.2026: Abkürzung KPW statt KW (Verwechslung mit Kalenderwoche); Programmnummer aus der ABK
P("hatNCProgramm", "hat NC-Programm", "PlanArbeitsgang", "NCProgramm", "obj", "Die NC-Programmnummer steht in Prodat am Arbeitsgang der ABK.", prodat="ab2.a2_ncnr", status="bestätigt")
BEGRIFFSFALLEN.append(("KPW / KW", "Komplettwerkzeug wird mit KPW abgekürzt, nie mit KW – KW bedeutet immer Kalenderwoche.", ["Komplettwerkzeug"]))

# --- 30.11.2026: Ist-Prozess „ERP-gestützte NC-Programmerstellung“ (Fräserei, DMG) und Datenbank-Verknüpfungen
C("NCProgrammnummer", "NC-Programmnummer", None, "nc_cam", "Wird im Prodat-Modul „NC-Programmnummer“ fortlaufend je VF-Kostenstellengruppe vergeben (z. B. AB0001, AB0002) und in ASK und ABK geschrieben; die WinTool-NC-Mappe heißt genauso.", status="dokumentiert")
C("NCLebenslauf", "NC-Lebenslauf", "Dokument", "nc_cam", "Änderungsprotokoll eines NC-Programms; Änderungen an der Maschine werden mit Namenskürzel eingetragen.", status="dokumentiert")
C("VFAGStatus", "VF-AG-Status", None, "planung", "Status eines Arbeitsgangs zwischen Prodat und ValueFacturing (per SOAP), z. B. „Programm wird erstellt“, „Neu“.", status="dokumentiert")
C("Werkzeugbedarf", "Werkzeugbedarf (Brutto/Netto)", None, "findus", "Brutto = alle Werkzeug-IDs aus den TOOL CALL-Sätzen des NC-Programms; Netto = Brutto minus Inhalt des Werkzeugmagazins der Kostenstelle. Netto wird ausgelagert, montiert, vermessen, bereitgestellt.", status="dokumentiert")
I("Sys_SolidCAM", "ITSystem", "SolidCAM (CAM Fräserei)", [("fuehrendFuer", "CAM-Programme Fräserei, Postprozessor-Einstellungen; Komplettwerkzeuge werden aus WinTool importiert")], status="dokumentiert", notiz="NC-Programme gehen per IntegrationPackage (.xml) in die WinTool-NC-Mappe. Nach WinTool-Ablösung braucht der Werkzeugimport eine neue Quelle.")
for i in I_:
    if i["id"] == "Sys_Esprit":
        i["notiz"] = "CAM der Dreherei (EMCO). Die Fräserei (DMG) nutzt SolidCAM."
    if i["id"] == "Sys_WinTool":
        i["props"].append(("fuehrendFuer", "Speicherort NC-Mappen (Programme, Quelle für VF), Komponenten, Komplettwerkzeuge; liefert Werkzeuge an SolidCAM"))
    if i["id"] == "Sys_ValueFacturing":
        i["props"].append(("fuehrendFuer", "parst NC-Programm (TOOL CALL), prüft Magazin der KS, Netto-Liste, Bereitstellung, Programmübertragung an die Maschine und zurück nach WinTool; speichert selbst keine NC-Daten"))
I("SS_Prodat_VF_SOAP", "Datenschnittstelle", "Prodat ↔ VF (SOAP, Modul VF-Synchronisation)", [("bedeutung", "Prodat → VF: ABK-Index, AG-Nr., Kostenstelle, PT-AT, NC-Programmnummer, VF-AG-Status; VF → Prodat: VF-AG-Status")], status="dokumentiert", notiz="Kandidat: FINDUS übernimmt dieselbe Schnittstelle.")
I("SS_IntegrationPackage", "Datenschnittstelle", "SolidCAM → WinTool (IntegrationPackage .xml)", [("bedeutung", "NC-Programme zur Einlagerung in NC-Mappen")], status="dokumentiert")
I("Regel_ToolCallName", "Plausibilitaetspruefung", "Heidenhain: Werkzeuge per Name aufrufen", [("regel", "TOOL CALL mit KPW-ID (Name), nicht mit Platznummer")], status="dokumentiert")
for s, n in [("VFS_Erstellung", "Programm wird erstellt"), ("VFS_Neu", "Neu")]:
    I(s, "VFAGStatus", n, [("wert", n)], status="dokumentiert")
OFFEN += [
    "hyperMILL-Werkzeugdatenbank ↔ FINDUS: welche Seite ist führend für Komplettwerkzeuge der Fräserei?",
    "Kann FINDUS die Prodat-SOAP-Schnittstelle der VF-Synchronisation übernehmen (gleiche Nachrichten)?",
    "KPW-ID: WinTool zeigt 5-stellige ToolNr (z. B. 10003), Prozessdoku nennt 6 Stellen – Nummernkreis für FINDUS festlegen.",
    "Zusammenbauskizzen Fräserei: draw.py arbeitet mit Esprit-Halterketten (Dreherei); für SolidCAM/WinTool-Werkzeuge andere Geometriequelle nötig.",
]

# --- 30.11.2026: Fräserei wechselt auf hyperMILL
for i in I_:
    if i["id"] == "Sys_SolidCAM":
        i["status"] = "Vorschlag"
        i["label"] = "SolidCAM (CAM Fräserei, läuft aus)"
        i["props"].append(("ersetztDurch", R("Sys_hyperMILL")))
I("Sys_hyperMILL", "ITSystem", "hyperMILL (CAM Fräserei, neu)", [("fuehrendFuer", "Fräsprogramme (DMG); Erstellung der Werkzeuglisten noch offen")], status="dokumentiert",
  notiz="Übergang: Werkzeuglisten zunächst von Hand in WinTool; später extrahiert FINDUS sie beim Ablegen des Programms selbst (TOOL CALL-Sätze, Werkzeugaufruf per KPW-ID).")

# --- 30.11.2026: Nummernkreis Komplettwerkzeuge
C("FremdID", "Fremd-ID eines Komplettwerkzeugs", None, "findus", "Kennung desselben Komplettwerkzeugs in einem anderen System (hyperMILL, Esprit, WinTool). Zuordnung KPW-ID ↔ Fremd-ID je System, eindeutig pro System.", status="Vorschlag")
P("hatFremdID", "hat Fremd-ID", "Komplettwerkzeug", "FremdID", "obj", "Abgleich der KPW-ID mit den IDs in hyperMILL und Esprit.")
I("Regel_KPWNummernkreis", "Plausibilitaetspruefung", "FINDUS vergibt die KPW-ID", [("regel", "FINDUS ist führend für den Nummernkreis der Komplettwerkzeuge; hyperMILL und Esprit führen ihre Technologie- und Geometriedaten selbst und werden über Fremd-IDs abgeglichen. Beim Ablegen eines Programms werden unbekannte Werkzeug-IDs gemeldet.")], status="Vorschlag")
I("Prodat_ncdone", "Datenschnittstelle", "Prodat-Felder NC-Programm am AG", [("bedeutung", "ab2.a2_ncnr = NC-Programmnummer; ab2_wkstplan.a2w_ncdone = Programm fertig; ab2.a2_vfjobid = VF-Auftrags-ID; a2w_ncby = wer programmiert hat (personenbezogen; seit 16.12.2026 als nc_von im Auftrag, damit der Einrichter weiß, wen er bei Änderungswünschen anspricht; nicht in Auswertungen)")], status="bestätigt")

# --- 30.11.2026: WinTool-Datenmodell (INFORMATION_SCHEMA, Power Query/ODBC DSN wintool)
I("WT_Tabellen", "Datenschnittstelle", "WinTool-Tabellen (WTData.dbo)", [("bedeutung",
  "ToolLists(Nr, Ident = NC-Programm, Descript, MachineNr, NCP, FileName) → ToolList(ToolListNr, ToolNr = KPW-ID, T = T-Nummer/Platz, D, H, S, Time) → Tools(Nr = KPW-ID, Descript, DMC, Length, CRadius, X1/Z1/R1 mit Min/Max, ToolLife, Locked, ReplacedBy, Drawing = Zeichnung als Binärdaten) → ToolParts(ToolNr, Pos, PartID, Nbr = Menge) → Parts(ID, UNr = Komponentennummer, Descript, Cutter, Adapter)")],
  status="bestätigt", notiz="Kein Revolver/Station in ToolList (Handout-Annahme falsch). Personenfelder (Who, MSign, GSign, USign) nicht übernehmen. [Order] und [T-Number] in SQL klammern.")

# --- 02.12.2026: Standort HU, Bestand Drehbereich, WinTool-Geometrie
C("Standort", "Standort (Werk)", None, "kern", "Werk bzw. Fertigungsstandort, dem Kostenstellen, Maschinen und Bestände zugeordnet sind.", status="dokumentiert")
P("amStandort", "am Standort", "Kostenstelle", "Standort", "obj", "Zuordnung einer Kostenstelle/Maschine zu einem Werk.")
I("Standort_HU", "Standort", "Henstedt-Ulzburg (HU, Werk 2)", [("nummer", "HU")], status="bestätigt",
  notiz="Kürzel HU = Henstedt-Ulzburg (Werk 2). NICHT Ungarn. Kommt vor in Dateinamen (Inventar_HU, Inventar_AWZ_HU) und Bezeichnungen (EMCO-Kapa „HU Drehen“).")
for i in I_:
    if i["id"] == "KS_EMCO" or (i["id"].startswith("M7") and any(p[0] == "gehoertZuKopfkostenstelle" for p in i["props"])):
        i["props"].append(("amStandort", R("Standort_HU")))
BEGRIFFSFALLEN.append(("HU", "HU heißt Henstedt-Ulzburg (Werk 2), nicht Ungarn.", ["Standort"]))
I("Bestand_Drehen_HU", "Inventarliste", "Werkzeugbestand EMCO-Drehbereich HU (Findus.xlsm, Blatt „Werkzeuge“)",
  [("bedeutung", "Artikelnummer, Bezeichnung, Gesamtbestand, Menge je Maschine 7158/7159/7232/7193/7194/7066/7072, im Werkzeugraum, Standardlagerplatz; Standort Henstedt-Ulzburg")],
  status="dokumentiert", notiz="Betrifft nur den EMCO-Drehbereich, nicht den DMG-Pilot (Fräserei). Relevant, wenn FINDUS auf die EMCOs ausgeweitet wird.")
I("WT_Geometrie", "Datenschnittstelle", "WinTool-Geometrie der Komponenten (Parts, PartPics, ToolParts)", [("bedeutung",
  "Parts: DMC = Durchmesser, Length = Gesamtlänge, CLength = Schneidenlänge, UseLength = nutzbare Länge, NeckDia = Halsdurchmesser, DMNose/ZNose = Nase, ZMax = Einspanntiefe, Teeth = Zähnezahl, PartPicID → PartPics. "
  "PartPics: PartShape = Kontur im WinTool-eigenen Format (Kennung „WTC_1.8“, nicht offen), DXFFullFileName = Pfad der ursprünglich importierten DXF-Datei, Ref/Size = Bezugspunkte. "
  "ToolParts.AdjZVal = Ausspannlänge je Komplettwerkzeug. Tools.Drawing = aus der Kontur generierte 2D-Ansicht (ebenfalls proprietär).")],
  status="bestätigt", notiz="Zusammenbauskizzen im FINDUS-Prototyp werden aus diesen Maßen schematisch gezeichnet. Echte Umrisse nur aus DXF: zentral liegen nur PG-Aufnahmen und PG-Zangen (\\\\fs1\\Datenaustausch\\…); übrige DXF-Pfade zeigen auf temporäre Ordner einzelner Rechner und enthalten Benutzerkürzel (nicht übernehmen).")
OFFEN[:] = [o for o in OFFEN if not o.startswith("Zusammenbauskizzen Fräserei")]
OFFEN += ["WinTool Tools.Locked ist bei 44 von 47 Werkzeugen gesetzt – Bedeutung klären (gesperrt? freigegeben? übertragen?).",
          "Echte Konturen für Skizzen: DXF-Ordner PG-Aufnahmen/PG-Zangen von \\\\fs1 bereitstellen; für übrige Komponenten Herstellermodelle (STEP/DXF) nötig."]

# --- 02.12.2026: Chip ist fest mit einer Aufnahme verheiratet
P("festVerbundenMit", "fest verbunden mit", "RFIDChip", "Inventarposition", "obj", "Beim Initialisieren wird der Chip einmal fest mit einer physischen Aufnahme (Spindelseite, z. B. PG10X80, SCHR-D8X80-IK) verbunden. Die Verbindung bleibt über alle Aufbauten bestehen.", status="bestätigt")
P("aufgebautAuf", "aufgebaut auf", "Werkzeugexemplar", "Inventarposition", "obj", "Das Exemplar ist die aktuelle Montage eines Komplettwerkzeugs auf einer Aufnahme mit Chip. Pro Aufnahme höchstens ein Exemplar gleichzeitig.", status="Vorschlag")
I("Regel_ChipAufnahme", "Plausibilitaetspruefung", "Chip ↔ Aufnahme fest, Aufbau nur passend", [("regel", "1) Initialisieren: Chip-UID einmal einer Aufnahme (Komponentennummer + optional Inventar-Nr.) zuordnen. 2) Aufbauen: nur Komplettwerkzeuge, deren Stückliste genau diese Aufnahme enthält; Aufnahme muss frei sein. 3) Zerlegen: Montage samt Messhistorie wird archiviert, Chip bleibt an der Aufnahme, Aufnahme ist wieder frei.")], status="Vorschlag", notiz="Umgesetzt im FINDUS-Prototyp (Sammlungen aufnahmen, exemplare, montagen).")
BEGRIFFSFALLEN.append(("Chip / Exemplar", "Die Chip-UID identifiziert die AUFNAHME dauerhaft, nicht das Komplettwerkzeug. Das Exemplar ist die jeweils aktuelle Montage auf dieser Aufnahme; nach dem Zerlegen trägt derselbe Chip später ein anderes (passendes) KPW.", ["RFIDChip", "Werkzeugexemplar"]))
OFFEN += ["Wird ein Chip bei Verschleiß/Verlust der Aufnahme deaktiviert oder auf eine neue Aufnahme umgesetzt (dann neue Initialisierung)?"]

# =================================================================== Nachtrag 04.12.2026 (anderer Thread: Parallellauf 105733)
C("Spindelbelegung", "Spindelbelegung", None, "nc_cam", "Welche Werkstückspindel (HSP/GSP) ein NC-Arbeitsgang nutzt und wie: drehend (G96/G95, SETMS) oder positioniert (SPOS/C-Achse, TRANSMIT).", status="dokumentiert")
C("Parallellaufanalyse", "Parallellaufanalyse", "Dokument", "dokumente", "Zeiten je Synchronabschnitt und Kanal, Wartezeiten, Umsortierungsvorschlag nach Spindelbelegung.", status="dokumentiert")
P("belegt", "belegt Spindel", "NCArbeitsgang", "Spindelbelegung", "obj", "Spindel und Art der Nutzung.")
I("Regel_Spindelkonflikt", "Plausibilitaetspruefung", "K1 und K2 nur auf verschiedenen Werkstückspindeln gleichzeitig",
  [("regel", "Zwei Kanäle dürfen parallel arbeiten, wenn sie verschiedene Werkstückspindeln belegen. Gleiche Spindel → nacheinander (drehend und C-Achse schließen sich aus). WAITM so setzen, dass jeder Abschnitt je Kanal eine andere Spindel nutzt.")], status="dokumentiert")
I("Regel_WAITMimIF", "Plausibilitaetspruefung", "WAITM innerhalb einer Operation bricht den _HSP/_GSP-Block",
  [("regel", "Steht WAITM mitten in einer Operation, schließt der Post den IF _HSP/_GSP-Block davor; Bearbeitung danach läuft ungeschützt, bei _HSP=0 mit falschem Werkzeug. Prüfen: keine Bewegung außerhalb IF in MAIN-Programmen.")],
  status="bestätigt", notiz="Gefunden in 105733 AG 025 und 027 (04.12.2026).")
I("Art_105733", "Artikel", "105733 Deckel EK43 Steigung 0,75", [("nummer", "105733")],
  notiz="Maschine 7193, Kunde Hemro; Parallellauf-Analyse claude/analysen/105733_parallellauf.md: Taktzeit Schätzung 484 s → ≈ 400 s durch Umsortieren.")
P("werkzeugwechselzeit_s", "Werkzeugwechselzeit [s]", None, "xsd:decimal", "dat", "Dauer eines Werkzeugwechsels; Grundlage der Taktzeitschätzung.")
for i in I_:
    if i["id"] == "HT65_Revolver":
        i["props"].append(("werkzeugwechselzeit_s", "10"))
    if i["id"] == "HT65_Magazin":
        i["props"].append(("werkzeugwechselzeit_s", "30"))
        i["notiz"] = "Wechsel Frässpindel ca. 30 s, Revolver ca. 10 s (Angabe Anwender 04.12.2026). Bei 105733 sind 510 s von 766 s in K1 Wechselzeit."
I("Regel_WechselEngpass", "Plausibilitaetspruefung", "Wechsel in Kanal 1 vermeiden", [("regel", "Ein M06 in K1 kostet ca. 30 s, ein Revolverwechsel ca. 10 s. Werkzeuge nicht doppelt einwechseln, Operationen ohne B-Achse wenn möglich auf den Revolver legen.")], status="dokumentiert")

# =================================================================== 04.12.2026: WinTool-Vollexport ausgewertet (FINDUS)
I("WT_Bestand", "Datenschnittstelle", "WinTool-Datenbestand (Export 04.12.2026)", [("bedeutung",
  "4.037 Komplettwerkzeuge (Tools.Nr 10000–14081, durchgehend 5-stellig) mit 10.853 Stücklistenzeilen; 57.065 Komponenten, davon nur 3.882 eigene (OwnerNr 0 'WinTool Anwender', 2.291 in Stücklisten benutzt), der Rest sind Herstellerkataloge (Hoffmann 43.417, CERATIZIT 8.133, D'Andrea 1.218, WinTool-Katalog 415); "
  "5.916 Werkzeuglisten (ToolLists.Ident = NC-Programmnummer, meist 'VF-Werkzeugliste') mit 53.675 Positionen; 5.798 NC-Mappen auf 64 NC-Maschinen; SiteParts (Bestand) praktisch ungenutzt; Locked=1 bei 3.620 von 4.037 Werkzeugen.")],
  status="bestätigt", notiz="Export per Excel-Makro als CSV (Personenfelder und Bilddaten entfernt). Import nach FINDUS: claude/findus/server/wintool_import.py.")
I("WT_CAMtools", "Datenschnittstelle", "WinTool CAMtools (Übertragung an CAM)", [("bedeutung",
  "Matrix Werkzeug × CAM-System mit Flag Transferred. Übertragen: hyperMILL 3.439, SolidCAM 2.764, ESPRIT EDGE 116, Esprit 14. Das CAM führt das Werkzeug unter derselben Nummer (Tools.Nr = KPW-ID) – keine eigene Fremd-ID.")],
  status="bestätigt")
I("Regel_KinematischeGruppe", "Plausibilitaetspruefung", "Programm läuft 1:1 auf jeder Maschine seiner kinematischen Gruppe",
  [("regel", "Die zwei Buchstaben der NC-Nummer (AB00772 → AB) sind die kinematische Gruppe, für die das Programm gemacht ist. In Prodat trägt jede Kostenstelle ihre Gruppe (ksv.ks_kinematic_group). Gleiche Gruppe heißt: Programme sind 1:1 übertragbar, die Maschine muss nicht im Programmkopf stehen. Ist ein Auftrag an einer Maschine einer anderen Gruppe geplant, ist das eine Warnung (DQ25, Prüfbericht, Anzeige im Auftrag): Manchmal sind Maschinen ähnlich genug. Bekannt ähnliche Gruppen (MillTap AR / DMP AE, Unterschied nur eine Option in der Automation) ergeben nur einen Hinweis, keinen Befund.")],
  status="bestätigt", notiz="Anwender 16.12.2026. prodat_auftraege.sql (kin_gruppe), ncprogramm.gruppe_abgleich(), datenqualitaet DQ25. Werte von ks_kinematic_group am ersten Export prüfen.")
C("VFZyklusTrigger", "VF-Zyklustrigger (;VFSTART; / ;VFENDE;)", None, "nc_cam", "Kommentarmarken im NC-Programm („BITTE NICHT LOESCHEN“). Beim Abarbeiten wird ein Trigger an VF gemeldet, damit VF Beginn und Ende eines Zyklus kennt und die Stückzahl explizit zählt. Für die Werkzeugliste ohne Bedeutung; mit der Ablösung von VF braucht es einen Nachfolger, falls die Zykluszählung weiter gebraucht wird.", status="bestätigt")
I("Regel_NCNummer", "Plausibilitaetspruefung", "NC-Programmnummer = NC-Maschinenkürzel + laufende Nummer",
  [("regel", "Die ersten zwei Buchstaben der NC-Programmnummer sind das Kürzel der NC-Maschine bzw. VF-Kostenstellengruppe (z. B. AJ = DMF 220, AB = Hermle C250U, AU = EMCO PM), danach eine 5-stellige laufende Nummer (AJ00033). 64 Kürzel in WinTool.NCMachines.")],
  status="bestätigt")
for sid, name, bed in [("BBT30", "BBT30", "Steilkegel-Schnittstelle (332 Komplettwerkzeuge in WinTool)"),
                       ("HSK_T63", "HSK-T-063", "HSK für Dreh-Fräsen (4 Komplettwerkzeuge in WinTool)")]:
    I(sid, "Werkzeugschnittstelle", name, [("bedeutung", bed)], status="bestätigt")
BEGRIFFSFALLEN.append(("WinTool 'Machines'", "In WinTool heißen die Werkzeugträger/Schnittstellen 'Machines' (01 HSK-A-063: 3.661 Werkzeuge, 03 BBT30: 332, 14 BMT 55: 40, 02 HSK-T-063: 4). Die echten Maschinen stehen in NCMachines (Kürzel wie AJ, AB).", ["Werkzeugschnittstelle", "Maschine"]))
BEGRIFFSFALLEN.append(("NC-Mappe: Kunde/Artikel", "WinTool.NCFolders.Descript2/Descript3 enthalten Artikelbezeichnung und Kundenname – werden nicht nach FINDUS übernommen.", ["NCProgrammnummer"]))
OFFEN[:] = [o for o in OFFEN if not o.startswith("KPW-ID: WinTool zeigt 5-stellige") and not o.startswith("hyperMILL-Werkzeugdatenbank ↔ FINDUS")]
OFFEN += ["KPW-Nummernkreis: WinTool nutzt 10000–14081 (5-stellig) – FINDUS setzt fort ab 14082? (6-stellig laut Prozessdoku nicht bestätigt).",
          "WinTool Locked=1 (3.620 von 4.037): Bedeutung 'freigegeben/schreibgeschützt' annehmen und bestätigen."]
OFFEN[:] = [o for o in OFFEN if not o.startswith("WinTool Tools.Locked ist bei 44 von 47")]

# =================================================================== 09.12.2026: Aufträge aus Prodat, Verbrauchswerkzeuge (FINDUS)
C("Verbrauchswerkzeug", "Verbrauchswerkzeug (schneidende Komponente)", "WerkzeugArtikel", "findus", "Schneidende Komponente, die verbraucht und nachgebucht wird: Bohrer, Senker, Reibahle, Fräser, Gewindewerkzeug, Wende-, Stech- und Gewindeplatte. Lager-Artikel mit Bestand, ohne Chip.", status="dokumentiert", verwechsle=["Komplettwerkzeug", "Werkzeugexemplar"])
C("AusgabeSystem", "Werkzeugausgabesystem (Hänel)", None, "findus", "Lagerautomat mit Tableaus und Fächern; führt den physischen Bestand der Verbrauchswerkzeuge in HU.", status="dokumentiert")
P("liegtIn", "liegt in", "Verbrauchswerkzeug", "AusgabeSystem", "obj", "Platz im Hänel: Tableau + Fach (z. B. T7 F7/7); ein Artikel kann mehrere Plätze haben.")
P("verbautIn", "verbaut in", "Verbrauchswerkzeug", "Komplettwerkzeug", "obj", "Komplettwerkzeuge, deren WinTool-Stückliste die Komponente enthält.")
I("Haenel_HU", "AusgabeSystem", "Hänel-Werkzeugausgabe HU", [("bedeutung", "26 Tableaus, ca. 1.320 Plätze; Export .amd (Semikolon-CSV); Prodat-Lagerort 'HU | WKZ'")], status="dokumentiert",
  notiz="Inventurabgleich 09.12.2026: claude/inventur/haenel-hu-inventur.md.")
I("Regel_Schneidend", "Plausibilitaetspruefung", "Verbrauchswerkzeug = schneidende Komponente",
  [("regel", "Schneidend, wenn die WinTool-Komponente (Parts.UID = Prodat-Artikelnr., OwnerNr 0) Cutter=1 hat. Ohne WinTool-Satz über die Bezeichnung (Bohrer, Fräser, Gewinde, Wende-/Stechplatte, ISO-Plattenbezeichnung). Halter, Backen, Spannmittel und Hilfsmittel nie. Typ aus WinTool-Maske: Bohr-/Senk-/Reibwerkzeuge, Fräser mit Schaft/Bohrung, Gewinde, Schneidplatten, Stechen/Gewinden.")],
  status="dokumentiert", notiz="claude/findus/server/verbrauch_import.py; Stand 09.12.2026: 1.201 Verbrauchswerkzeuge (702 über WinTool, 499 über Text), 546 in Komplettwerkzeugen verbaut.")
I("Regel_AuftraegeWerk2", "Plausibilitaetspruefung", "FINDUS-Aufträge = offene AG in Werk 2",
  [("regel", "ab2 offen (a2_ende, ab_done nicht gesetzt), Plan-KS COALESCE(a2w_oks, a2_ks) mit ksv.ks_bz ILIKE 'Werk 2%', ohne KS 60, ohne 5xxx, ohne ks_ausw/ks_sperr, Planstart < heute + 42 Tage. Ein AG = ein FINDUS-Auftrag (ID ABK-AG). Ohne Artikelbezeichnung, Kunde, Personen.")],
  status="bestätigt", notiz="claude/findus/server/prodat_auftraege.sql + auftraege_import.py; Neu-Import ergänzt nur Prodat-Felder (Phase, Werkzeugliste, Buchungen bleiben).")
I("Regel_FilterRolle", "Plausibilitaetspruefung", "Sicht nach Bereich/Kostenstelle, später je Rolle",
  [("regel", "Aufträge, Engpass und Werkzeugbau zeigen nur den gewählten Bereich (ksv.ks_bz) und die Kostenstelle; Auswahl je Gerät gespeichert. Ziel: Rolle/Benutzer bekommt Bereiche/KS zugeordnet und der Filter wird nach der Anmeldung gesetzt.")],
  status="Vorschlag")
BEGRIFFSFALLEN.append(("Verbrauchswerkzeug / Komplettwerkzeug", "Verbrauchswerkzeug = Lagerartikel (Bohrer, Platte) mit Bestand im Hänel. Komplettwerkzeug = montierter Typ aus Aufnahme + Schneide. Eine Schneide ist Komponente vieler KPW.", ["Verbrauchswerkzeug", "Komplettwerkzeug"]))
OFFEN += ["Hänel-Bestand oder Prodat-Bestand führend für Verbrauchswerkzeuge? (Inventur 09.12.: 27 Plätze mit Differenz, 124 nicht in Prodat)",
          "Nachbuchen in FINDUS soll auch den Hänel- bzw. Prodat-Bestand mindern – über welche Schnittstelle?"]

# =================================================================== 10.12.2026: Zoller-Einmessen in FINDUS
I("Regel_ZollerEinmessen", "Plausibilitaetspruefung", "Einmessen am Zoller über Chip-UID",
  [("regel", "Zusammenbauen ohne Handwerte → Exemplar 'messen = offen', FINDUS legt Messauftrag (KPW = ToolId, Chip-UID im LongComment, Sollwerte, Stückliste) im Zoller-Auftragsordner ab. Zoller misst und legt Ist-Daten als XML in einen Share-Ordner (oder REST toolMeasurementResult); FINDUS liest alle 5 s, ordnet über die UID zu, hängt Messwert an, setzt 'messen = ok'. Ungemessene Werkzeuge werden in Werkzeugpass und Buchen markiert.")],
  status="Vorschlag", notiz="Server: --zoller-ein / --zoller-aus [KST=]Ordner je Zoller (oder FINDUS_ZOLLER_EIN / FINDUS_ZOLLER_AUS). Format seit 11.12.2026 nach echten Dateien (siehe Zoller_VF_Format). Einziger Empfänger ist server.py (13.12.2026).")
for i in I_:
    if i["id"] == "SS_ZollerAustausch":
        i["notiz"] = "Einfachster Weg für FINDUS ohne VF. Ordner je Gerät: IstDatenProduktiv (VF verschiebt nach Archive/Error), IstDatenTest, SollDaten, SollDatenTest. Echte Dateien liegen seit 11.12.2026 vor."

# =================================================================== 10.12.2026: WinTool-Handbuch (HA-002, Rev. 3.0) und Messvorgabe
I("WT_Messvorgabe", "Datenschnittstelle", "WinTool-Messvorgabe je Komplettwerkzeug (Tools)", [("bedeutung",
  "Bis zu 3 Messpunkte: Z1/X1 (Soll-Länge / Soll-Durchmesser, X1 = 0 → nur Länge), Z2/X2 (11 Werkzeuge), Z3/X3 (ungenutzt); R1 = Schneidenradius (877); "
  "Toleranzen Z1Min/Max (4), X1Min/Max (12), R1Min/Max (0); Focus1 = Messfokus am Einstellgerät (21 bei 2.302 KPW: Fräser, Durchmesser + Länge; 05 bei 1.556: Bohrer/Fase, Länge an der Spitze; 04 bei 102); "
  "Prog1 = Messprogramm (fast immer 1); AWV1 (130, Bedeutung offen). Z1 = Gesamtlänge bei 3.893 von 4.035 KPW, X1 = DMC bei 2.290.")],
  status="bestätigt", notiz="Import in FINDUS als kpw.mess; Messauftrag an den Zoller und Soll/Ist-Vergleich im Werkzeugpass.")
I("WT_Komponentenpflege", "Datenschnittstelle", "WinTool-Komponentenpflege laut Handbuch HA-002", [("bedeutung",
  "Bezeichnung nach Benennungsschema (Fräsen/Drehen), EDV-Nr. = Prodat-Artikelnr. (Parts.UID), Bestellnummer mit _XXX = Lieferantenkürzel (Parts.MID), "
  "Pflichtfelder je Geometrie, wirksame Länge = Gesamtlänge − Nullpunkt (Nullpunkt-Tabellen nach Schaft-Ø), Fügebedingungen (ZYL-A/B/E, FDL-xx, VKT), "
  "Kennzeichen ist Schneide / ist namensgebend / ist Messpunkt (Parts.Cutter, NameGiving, MeasurePoint – Messpunkt nur 1× gesetzt), einstellbare Länge/Ø mit Min/Max (Parts.AdjZ, ZMin/ZMax, DMChange, DMMin/DMMax).")],
  status="dokumentiert", notiz="Quelle: WinTool-Handbuch HA-002 Rev. 3.0 (Findus-Ordner). Benennungsschema = Grundlage für Texterkennung (verbrauch_import.py) und Skizzen.")
I("Regel_Benennung", "Plausibilitaetspruefung", "WinTool-Benennungsschema", [("regel",
  "Kürzel-Durchmesser-Zusatz, Dezimal mit Komma: BO-D3,3(-HSS)(-IK), NCA-D8, ZBO-A-1,25, STBO-M6, WPBO-D40, REIBE-D8H7-VHM, M5-SL-ALU, GEWFR-M10x1-ALU, M6-FORMER, FR-D16-ALU-IK, SRFR, MK-D50, FASE, VRFASE, VIERTEL, TORUS, SAEGE, ALESA, TNUT, SCHWALBE, KUGEL; "
  "Aufnahmen WELDON-D6x60-IK, ER16x100, PG10x120, HYDRO, MK-AUF, SCHR-D8x80-IK, SPKAUF; Spannmittel SPZ-ER16-D4, EPZ-PG10-D6-IK; Drehen A25-AL80-L-D11, I-D32-AL160-R-W08-IK, DVK-HSP, BST-32, AGW-AX-ER25, REDBU-8, HSKT-D11. Herstellersuffix -HORN, -ISCAR, -FIRE, -TISI …")],
  status="dokumentiert")
OFFEN += ["WinTool Focus1-Codes (21/05/04) und AWV1: Bedeutung am Zoller bestätigen (Messfokus/Bildfenster?)."]

# --- 10.12.2026: OPC UA an den DMG
for i in I_:
    if i["id"] == "SS_OPCUA_Heidenhain":
        i["props"].append(("bedeutung", "HEIDENHAIN OPC UA NC Server: Werkzeugdaten lesen/schreiben (Tool data management ab NC-Software 17 auf TNC 640/TNC7/TNC 620), NC-Programme importieren (Automation ab 11), gesperrte Werkzeuge erkennen; je verbundene Anwendung eine Software-Option (SIK 56–61); X.509-Zertifikate, SignAndEncrypt; Rechte über Benutzerverwaltung der Steuerung."))
        i["notiz"] = "Laut Anwender (10.12.2026) ist die OPC-UA-Lizenz an fast allen Maschinen vorhanden. Je Maschine prüfen: NC-Software-Stand, ob die Option durch VF belegt ist."
OFFEN += ["OPC UA je DMG: Steuerungstyp, NC-Software (≥ 17 für Werkzeugdaten), freie Option neben VF, Weg den VF heute nutzt (OPC UA oder Heidenhain-DNC)."]

# --- 10.12.2026: erste DMG-Steuerung fotografiert
I("Steuerung_iTNC530_alt", "Datenschnittstelle", "DMG mit iTNC 530, NC-Software 340490-04 SP6", [("bedeutung",
  "Ältere iTNC 530 (Einprozessor, Stand ca. 2008, PLC 4A0000_HEDR_01E). Der HEIDENHAIN OPC UA NC Server ist nur für TNC 640 (ab 34059x-10), TNC 620 und TNC7 erhältlich – nicht für die iTNC 530. "
  "Möglicher Weg: LSV2-Protokoll über Ethernet (wie TNCremo; Dateien wie TOOL.T und NC-Programme lesen/schreiben) bzw. Option HEIDENHAIN DNC.")],
  status="dokumentiert", notiz="Foto vom MOD-Menü einer DMG (Maschine ohne Nummer im Bild), 10.12.2026. Welche DMG welche Steuerung hat, ist offen.")
OFFEN += ["Liste aller DMG mit Steuerungstyp und NC-Software; welche haben TNC 640/TNC7 (OPC UA möglich), welche iTNC 530 (LSV2/DNC)?",
          "Über welchen Weg spricht ValueFacturing heute mit den iTNC 530 (LSV2, DNC, Netzlaufwerk)?"]

# --- 10.12.2026: Maschinendaten in Prodat (Kostenstellenparameter)
for i in I_:
    if i["id"] == "M7044":
        i["label"] = "Maschine 7044 – DMU 50 eVolution mit Bestücker (Werk 2 Fräsen)"
        i["props"] += [("maschinentyp", "DMU 50 eVolution, Fräsmaschine, Baujahr 2008, Steuerung Heidenhain iTNC 530"), ("amStandort", R("Standort_HU"))]
I("Prodat_KSParameter", "Datenschnittstelle", "Prodat-Kostenstellenparameter (Maske Kostenstelle → Maschinendaten)", [("bedeutung",
  "Je Kostenstelle frei definierbare Parameter in Gruppen, z. B. 'Netzwerkeigenschaften' und 'Spezifikationen' (Baujahr, Seriennummer, Steuerung, Leistungsaufnahme, Gewicht, Nutzfläche, Maschinentyp, Abmessungen) sowie Kennzeichen wie 'Bestücker'. "
  "Tabelle/View noch zu ermitteln (vermutlich TRecnoParam-Mechanismus wie bei ab2, Join über ksv.dbrid).")],
  status="Annahme", notiz="Prodat: ksv + Parameter-Tabelle (offen). Quelle für die Steuerungsliste aller Maschinen (OPC UA ja/nein).")
OFFEN += ["Prodat: In welcher Tabelle/View liegen die Kostenstellenparameter (Steuerung, Baujahr, Netzwerkeigenschaften)?"]

# --- 10.12.2026: Maschinenliste Werk 2 aus Prodat-Kostenstellenparametern
for i in I_:
    if i["id"] == "Prodat_KSParameter":
        i["status"] = "bestätigt"
        i["props"] = [("bedeutung", "Views trecnoparam.pivot__by__ksv_spezifikationen__view (ks.steuerung, ks.baujahr, ks.seriennummer, ksv.maschinnentyp …), _maschineneigenschaften__view (ks.werkzeugaufnahme, ks.wzkapa, ks.achsen, Verfahrwege …), _maschinenkonfiguration__view (ks.best, ks.3dtaster, ks.werkzeugbruch, ks.gegenspindel …), _netzwerkeigenschaften__view (ks.ip, ks.mac, ks.schnittstelle LAN/Seriell); Join tbl_dbrid = ksv.dbrid.")]
        i["notiz"] = "IP/MAC nicht in Chats/Projektdokumente übernehmen – FINDUS liest sie auf dem eigenen Server direkt aus Prodat."
I("Maschinenpark_W2", "Inventarliste", "Steuerungen Werk 2 (Prodat, 10.12.2026)", [("bedeutung",
  "Heidenhain iTNC 530: 7035 DMC 635 V (2009), 7044 DMU 50 eVo (2008), 7137 DMU 60 eVo (iTNC 530 HSCI, 2014) → kein Heidenhain OPC UA, Weg LSV2/DNC. "
  "Siemens 840D(sl): 7033 DMC 60 H (840D, 2008), 7166/7167 MillTap 700 (2018), 7193/7194/7232 EMCO (840D sl), 7072 TWIN 65 (840D, seriell). "
  "Steuerung in Prodat leer: 7087 DMP 70 (2023), 7093 DMU 70 eVo (2007), 7173 DMU 60 eVo, 7207/7223 DMU 40 eVo, 7158/7159 EMCO, 7221 Chiron. Einstellgeräte: 7229 Zoller Hyperion 500, 7202 Zoller Venturion 450.")],
  status="dokumentiert", notiz="Tabelle 'Maschinen' in der FINDUS-Roadmap.")
OFFEN += ["Steuerung für 7087, 7093, 7173, 7207, 7223, 7158, 7159, 7221 in Prodat nachtragen; Baujahr 7173/7207/7223 prüfen.",
          "Welche Maschinen haben tatsächlich eine OPC-UA-Lizenz (Siemens Access MyMachine/OPC UA?)"]

# --- 10.12.2026: Standardwerkzeug
P("standardwerkzeug", "ist Standardwerkzeug", "Komplettwerkzeug", "xsd:boolean", "dat", "Bleibt dauerhaft montiert: nach dem Einsatz komplett einlagern, nicht zerlegen.")
I("Regel_Standardwerkzeug", "Plausibilitaetspruefung", "Standardwerkzeuge werden nicht zerlegt",
  [("regel", "Ein als Standard gekennzeichnetes Komplettwerkzeug (FINDUS kpw.standard) bleibt nach dem Einsatz montiert und wird komplett eingelagert. Zerlegen nur als Ausnahme (Defekt, Schneidenwechsel, Ausmusterung) mit Warnhinweis. Das Kennzeichen wird in FINDUS gepflegt und bleibt beim WinTool-Neuimport erhalten.")],
  status="bestätigt", notiz="Anforderung Anwender 10.12.2026; umgesetzt im FINDUS-Prototyp.")

# --- 10.12.2026: Ideen für später (Brainstorming, NICHT umsetzen ohne Auftrag)
I("FINDUS_Ideen", "Dokument", "FINDUS – Ideenspeicher (Stand 11.12.2026)", [("bedeutung",
  "Rüst-Oberfläche mit Fotos (ansehen und am Gerät hinterlegen), Fotos mit Tags/Textfeldern, 3D-Viewer, Zeichnungen anzeigen, Prüfplan und Prüfmittel inkl. Bereitschaft, "
  "Chat/Ticketsystem für Störungen, Bildschirm spiegeln (Link auf Hallenmonitor), Zielbild: jeder Mitarbeiter hat ein FINDUS-Gerät für Fertigungsbuchungen (BDE) und PZE, "
  "Mehrmaschinenbedienung mit Zeitanteilen je Maschine für die Deckungsbeitragsrechnung, morgendlicher Arbeitsvorrat personenbezogen; (11.12.) Standzeitwarnung an den Bediener; Zeiss-Messmaschinen: Verwaltung der NC-Messprogramme und Messtasterverwaltung (Tastersysteme mit vielen Tastkugeln, Aufbau analog KPW: Komponenten → Tastersystem → Tastkugel mit Kalibrierwerten).")],
  status="Vorschlag", notiz="In der Roadmap als Status 'Idee' (Bereich Vision). Personenbezogene Punkte (PZE, Zeitanteile je Person, persönlicher Arbeitsvorrat) sind Beschäftigtendaten (DSGVO/BDSG): vor Umsetzung Zweck, Umfang, Speicherdauer und Information der Mitarbeiter klären, ggf. Datenschutzbeauftragten einbinden. Es gibt keinen Betriebsrat.")

# --- 10.12.2026: Rückweg von der Maschine (Ausbau)
I("Regel_Ausbau", "Plausibilitaetspruefung", "Ausbau: andere Maschine, einlagern oder zerlegen",
  [("regel", "Beim Ausbau (Scan an der Maschine) werden Verschleiß DL/DR, Reststandzeit und Zustand als Messwert 'Ausbau #Maschine' angehängt. Ziele: 1) direkt auf andere Maschine – Länge, Radius, Verschleiß gehen mit, kein neues Einmessen; Vorschlag, wenn ein anderer offener Auftrag dasselbe KPW braucht; "
              "2) komplett einlagern – Vorschlag bei Standardwerkzeug; 3) zerlegen – Montage wird archiviert, Schneide: Lager / Nachschleifen / Verschrotten. Später liest FINDUS die Werte selbst aus der Werkzeugtabelle (LSV2/OPC UA).")],
  status="Vorschlag", notiz="Umgesetzt im FINDUS-Prototyp 10.12.2026 (Ansicht 'Ausbauen').")

# --- 10.12.2026: Wann bekommt die Maschine die Werkzeugdaten?
I("Entscheidung_Uebertragung", "Plausibilitaetspruefung", "Auslöser für das Schreiben in die Werkzeugtabelle (offen)",
  [("regel", "Die Steuerung holt nichts selbst; FINDUS schreibt (LSV2/OPC UA). Variante A: FINDUS-gesteuert nach Einmessen/Buchung. Variante B (Empfehlung): Scan-gesteuert – an der Maschine Chip + QR-Code der Maschine/des Beladeplatzes scannen; FINDUS prüft Zielmaschine, Messwert/Toleranz, freien Platz und schreibt erst dann. "
              "Ausbau ebenso per Doppel-Scan: Werte lesen, Zeile freigeben. Umbuchen A→B ohne Regal: Ausbau-Scan an A, Einbau-Scan an B. Fehlerbild B = fehlende Daten (sicher) statt falsche Daten an falscher Maschine.")],
  status="Vorschlag", notiz="Offen: T-Nummern-Vergabe (frei/fest je KPW), Ablauf bei Bestücker/Roboter (7035, 7044, 7137), Schreiben während Bearbeitung (LSV2-Test), QR je Maschine oder je Beladeplatz.")
OFFEN += ["Auslöser der Datenübertragung an die Maschine festlegen (FINDUS-gesteuert oder Doppel-Scan an der Maschine)."]

# --- 10.12.2026: Festlegungen zur Übertragung
for i in I_:
    if i["id"] == "Entscheidung_Uebertragung":
        i["notiz"] = ("Stand 10.12.2026: QR-Code je Maschine (nicht je Beladeplatz – Platzinfo kommt über Werkzeugliste/Tabelle). "
                      "Ausbau nur per Chip-Scan, die Maschine ist aus der Buchung bekannt. T-Nummer = KPW-Nummer (z. B. T10067): in den WinTool-Werkzeuglisten "
                      "ist bei 44.414 von 53.675 Positionen T = KPW, bei den Fräs-NC-Kürzeln (AB, AL, AA, AI …) fast 100 %; Abweichungen fast nur in Listen ohne NC-Maschinenkürzel. "
                      "Noch offen: Bestücker/Roboter und Schreiben während der Bearbeitung (LSV2-Test).")
I("Regel_TNummerKPW", "Plausibilitaetspruefung", "Name = KPW, T = Platz (Fräserei)", [("regel", "Die NC-Programme rufen das Werkzeug über den Namen = KPW-Nummer auf (TOOL CALL \"10067\"). In der Werkzeugtabelle steht NAME = KPW und T = Platz; den Platz vergibt der Einrichter beim Einbau, FINDUS schlägt den nächsten freien vor (VF-Befund).")],
  status="Annahme", notiz="Belegt durch WinTool-Werkzeuglisten; am NC-Programm zu bestätigen.")

# --- 11.12.2026: Bestandsführung Verbrauchswerkzeuge
OFFEN[:] = [o for o in OFFEN if not o.startswith("Hänel-Bestand oder Prodat-Bestand führend") and not o.startswith("Nachbuchen in FINDUS soll auch")]
I("Regel_BestandMaster", "Plausibilitaetspruefung", "Bestand: Übergang Prodat → FINDUS, Hänel Slave",
  [("regel", "Ziel: Prodat wird langfristig abgelöst, die FINDUS-Datenbank wird führend. Übergang: Prodat führt den Bestand (lag, Lagerort 'HU | WKZ'); "
              "FINDUS liest Prodat-Änderungen zurück (lagerlog, SUM(lg_anztot)). Testphase: FINDUS schreibt NICHT in die Prodat-Datenbank, sondern erzeugt Buchungssätze "
              "im Prodat-Format nur in der eigenen DB (Status 'vorbereitet') und gleicht sie mit Prodat ab. Danach schreibt FINDUS die Buchungssätze direkt in die Prodat-Datenbank "
              "(wie schon früher praktiziert). Jeder Buchungssatz hat eine eindeutige ID (keine Doppelbuchung). Hänel bleibt vorerst Slave.")],
  status="bestätigt", notiz="Entscheidung Anwender 11.12.2026 (korrigiert: keine offizielle Schnittstelle nötig, direkter DB-Weg später gewollt).")
OFFEN += ["Prodat lagerlog/lag: welche Felder muss ein Buchungssatz füllen (Vorlage aus früheren direkten Schreibzugriffen)?",
          "Hänel: wie kommen Entnahmen heute nach Prodat, und bekommt Hänel den Bestand von Prodat?"]
I("Regel_LagerVsInventar", "Plausibilitaetspruefung", "Lagerbuchung nur für schneidende Verbrauchswerkzeuge",
  [("regel", "Nur schneidende Verbrauchswerkzeuge erhalten echte Lagerbuchungen (Bestand am Lagerort 'HU | WKZ', Grundlage für die Beschaffung). "
              "Aufnahmen und andere nicht schneidende Komponenten ohne direkten Verschleiß werden als Inventar geführt (Einzelstück mit Standort, keine Bestandsbuchung), analog zu den Prüfmitteln in Prodat. "
              "Prodat-Entnahme an HU | WKZ erfolgt heute als Lagerabgang (Tabelle lifsch: l_ks_abt = Kostenstelle, l_ab_ix = ABK, l_azutx = Text → lagerlog.lo_txt); lagerlog wird nur von Prodat-Triggern geschrieben. "
              "Prodat hat eine eingebaute Hänel-Anbindung: haenel_aktion ist eine kurzlebige Warteschlange, Prodat schreibt daraus .job-Dateien in den Ordner haenel.hl_outpath, die Hänel abholt und selbst bucht. Format Lagerbewegung: 1. Zeile Kennung als Freitext in Anführungszeichen (z. B. \"FINDUS-00001\"), danach je Position \"Hänel-Artikelnr\";\"+\" oder \"-\";Menge (Semikolon, cp1252). FINDUS erzeugt dieselben Dateien als Lagerbelege (Testphase nur vorbereitet, Schalter --haenel-aus). Rückweg vermutlich über haenel.hm_inpath. "
              "Hänel-Artikelnummer = art.ak_nrhl: in Prodat bereits harmonisierte Artikelnummer, damit der Hänel keine Leseprobleme hat (bestätigt 11.12.2026); Schlüssel für den Abgleich Hänel ↔ Prodat und für die .job-Aufträge.")],
  status="bestätigt", notiz="Entscheidung Anwender 11.12.2026; Befund claude/findus/server/prodat_lager_befund.md")


# --- 11.12.2026: echtes Zoller-Format, Prodat-Lagerabgang → Hänel, Inventar, Zeiss
I("Zoller_VF_Format", "Datenschnittstelle", "Zoller-Dateiformat (ValueFacturing-Schnittstelle)",
  [("bedeutung", "Ist: EinstellSystemIstDaten/KopfDaten/Auftrag@GUID; WerkzeugDaten/KomplettWerkzeug@Id (= KPW) @DuploNr; "
                 "EinstellSchneide: Laenge1 = Z, Quer = X als RADIUS, Radius = Schneidenradius, Winkel1/2; ValueFacturingTFK1–5 aus dem Auftrag zurückgespiegelt; mehrere Werkzeuge je Datei. "
                 "Soll: Data/SettingSheet (SettingSheetId, LongComment, ToolList/ToolInList/Tool mit ToolId/TNo = KPW, Steps mit ZNominal/XNominal/Toleranzen, CES = WinTool-Fokus). "
                 "WinTool X1 = Durchmesser, Zoller X = Radius (XNominal = X1/2). Ablage KST 7229: IstDatenProduktiv (VF verschiebt nach Archive/Error), IstDatenTest, SollDaten(Test), Etikettdateien (Crystal-Report-Etikett).")],
  status="bestätigt", notiz="Geprüft an echten Dateien KST 7229 Zoller-Hyp-1 und KST 7202 Zoller-Vent-1 (Venturion 450), 11.12.2026. FINDUS: eigener Nummernkreis 9xxxxxxx für SettingSheetId, Chip-UID in LongComment/TFK1 (Rückspiegelung noch am Zoller testen).")
I("Regel_ProdatLagerabgangHaenel", "Plausibilitaetspruefung", "Prodat-Lagerabgang steuert den Hänel",
  [("regel", "Ein INSERT in lifsch mindert lag, schreibt lagerlog '-' und erzeugt bei Hänel-Lagerort automatisch haenel_aktion (→ .job an den Lift). "
             "Solange Prodat führt, schreibt FINDUS nur den Lagerabgang in Prodat und KEINE eigene .job-Datei (sonst doppelte Hänel-Buchung). "
             "Schreibender DB-Benutzer braucht die Gruppe SYS.Lager-Haenel. Heutige Texte in l_azutx enthalten Personennamen – nicht nach FINDUS übernehmen.")],
  status="bestätigt", notiz="Quelltext lifsch__a_i, haenel_aktion__b_iu (11.12.2026).")
I("Prodat_Inventar", "Datenschnittstelle", "Prodat-Inventar (artinventar, artinventarausgabe)",
  [("bedeutung", "artinventar: Einzelstück je Artikel (ainv_nr, Seriennummer, Ort, Kategorie/Typ, Prüfzyklus, letzte/nächste Prüfung, Freigabe, ABK, Werkzeug-Verweis). "
                 "artinventarausgabe: Ausgabe an Ort/Person/Auftrag mit Datum, geplanter und tatsächlicher Rückgabe, ABK. Vorbild für Aufnahmen (Einbau = Ausgabe) und Messtaster (Prüfzyklus = Kalibrierung).")],
  status="dokumentiert")
I("Zeiss_Tastersystem", "Dokument", "Zeiss-Tastersysteme (Konzept, Prototyp seit 18.12.2026)",
  [("bedeutung", "Tastersystem QT42xxx aus Tasterelementen (Wechselteller, Verlängerung, Würfel, Taststifte mit Zeiss-Best.-Nr.); Antastelemente mit Nummer und Richtungsname (1_-Z, 2_+Y, 3_+X, 4_-Y, 5_-X, 6_-Z); "
                 "Abbildung analog KPW (System = KPW, Antastelement = Messpunkt, Kalibrierhistorie je Element). Details findus/zeiss-taster.md, umgesetzt als Prototyp in findus/server/messtaster.py (docs/MESSTASTER.md).")],
  status="Vorschlag")
OFFEN += ["Zoller: spiegelt der Zoller ValueFacturingTFK1 (Chip-UID) zurück, und misst er ohne AdapterId/Messprogramm im Soll? Test über SollDatenTest/IstDatenTest.",
          "Zoller Venturion 450 (KST 7202) anbinden: gleiches Format wie der Hyperion 500, aber server.py beobachtet bisher nur einen Ist-Daten-Ordner und schreibt in einen Soll-Ordner.",
          "Zeiss: Software (Calypso?), Ablage der Messprogramme, Export der Kalibrierwerte; sind QT42xxx feste Stammnummern?"]

I("FINDUS_Start", "Dokument", "FINDUS – Einstieg für neue Threads",
  [("bedeutung", "findus/START.md: Stand, feste Regeln, Dateiübersicht und Startsätze je Thema (Zoller, Maschinenanbindung, Lager/Prodat/Hänel, App/Server, Ideen). Neue Threads lesen diese Datei zuerst.")],
  status="bestätigt", notiz="Angelegt 12.12.2026 bei Aufteilung in Themen-Threads.")

# --- 12.12.2026: Repo als Quelle der Wahrheit, Schaubild
I("Repo_FINDUS", "ITSystem", "GitHub-Repo JustusKreyenberg/FINDUS (privat)",
  [("fuehrendFuer", "Code, Dokumente, Ontologie, Schaubild des ganzen Projekts CNCnow; Änderungen nur per Branch; nach grüner automatischer Prüfung legt GitHub Actions den Pull Request an und übernimmt ihn nach main (Branches entwurf/… nur prüfen, nicht übernehmen)")],
  status="bestätigt", notiz="Entscheidung Anwender 12.12.2026 (vollautomatisches Zusammenführen gewählt). Lokale Kopie beim Anwender: GitHub Desktop, C:\\dev\\FINDUS. Seit 16.12.2026 liest das Claude-Projekt „FINDUS“ im Firmenkonto das Repo über die Synchronisierung; die Projekt-Kopie unter claude/… entfällt.")
I("Claude_Projekt_FINDUS", "ITSystem", "Claude-Projekt „FINDUS“ im Firmenkonto",
  [("fuehrendFuer", "Arbeit mit Claude am ganzen Projekt CNCnow; liest Repo_FINDUS über die Synchronisierung, keine Kopien von Repo-Dateien als Projektdateien"),
   ("bedeutung", "Artifacts: FINDUS Prototyp https://claude.ai/artifact/TYhK9Q2dyqmrmwW2ucHAf9, FINDUS Schaubild https://claude.ai/artifact/FjubNw5yi7jpPLz7vDFmnV; Sheet FINDUS Roadmap – Featureliste https://claude.ai/artifact/LSLxSsFViXoZRDTN6BdbXQ")],
  status="bestätigt", notiz="Umzug 16.12.2026. Das alte Projekt „CNCnow“ im persönlichen Konto wird nur noch gelesen.")
I("FINDUS_Schaubild", "Dokument", "FINDUS Schaubild (Funktionen, Ablauf, Datenflüsse)",
  [("dateiname", "docs/SCHAUBILD.md → docs/schaubild/index.html"),
   ("bedeutung", "Mermaid-Diagramme: Lebenslauf eines Werkzeugs, Funktionen der App, Datenflüsse; Status fertig/Prototyp/wartet/geplant. Wird in jedem Thread mit Änderungen an Funktionen oder Abläufen nachgeführt und als Artifact „FINDUS Schaubild“ veröffentlicht.")],
  status="bestätigt", notiz="Angelegt 12.12.2026. Die Prüfung auf GitHub meldet, wenn index.html nicht neu gebaut wurde.")
I("FINDUS_ServerAufbau", "Dokument", "FINDUS-Server aufbauen (Anleitung)",
  [("dateiname", "docs/SERVER-AUFBAU.md"),
   ("bedeutung", "Schritt für Schritt einen neuen FINDUS-Server aufbauen: Pakete, Datenbank, Zugangsdaten in /etc/findus/findus.env, Migrationen (db/migrate.py), Datenübernahme aus Sicherung oder Quellen, Dienst (findus.service), HTTPS (Caddyfile), tägliche Sicherung (sicherung.sh). Programm und Schema liegen im Repo, Zugangsdaten im Passwort-Manager, Daten in PostgreSQL + Sicherung.")],
  status="bestätigt", notiz="Angelegt 12.12.2026. Migrationen an PostgreSQL 16 geprüft: identisches Schema wie server.py --init.")

# --- 13.12.2026: Zoller – ein Empfänger, mehrere Geräte, Einmessen per Scan
for i in I_:
    if i["id"] == "SS_ZollerDbService":
        i["notiz"] = "Gehört zu Zoller, nicht zu VF – FINDUS nimmt die Rückmeldung unter demselben Pfad an (server.py, …/toolMeasurementResult). Einsatz erst nach VF-Abschaltung; im Pilot Ordnerweg."
I("Zoller_Hyperion_7229", "ITSystem", "Zoller Hyperion 500 (KST 7229, Zoller-Hyp-1)", [("angebundenUeber", R("SS_ZollerAustausch"))], status="bestätigt")
I("Zoller_Venturion_7202", "ITSystem", "Zoller Venturion 450 (KST 7202, Zoller-Vent-1)", [("angebundenUeber", R("SS_ZollerAustausch"))], status="bestätigt",
  notiz="Gleiches Dateiformat wie der Hyperion (geprüft 11.12.2026).")
I("Regel_ZollerScan", "Plausibilitaetspruefung", "Einmessen per Chip-Scan, Status bestimmt den nächsten Schritt",
  [("regel", "Der Messauftrag entsteht nicht beim Zusammenbau, sondern wenn der Chip zum Einmessen gescannt wird. Steht das Exemplar auf 'messen = offen', schlägt FINDUS beim Scan 'Am Zoller einmessen' als ersten Schritt vor; ein Tipp legt das Einrichteblatt in den Ordner des Zollers. "
             "Der Zoller ist am Gerät fest eingestellt (Station) oder wird gewählt; ein QR-Code am Zoller ist nicht nötig. Je Exemplar höchstens ein offener Messauftrag. Andere Schritte (Werkzeugpass, zerlegen) bleiben wählbar. "
             "Liste je ABK nur als Übersicht in FINDUS, nicht als Sammel-Einrichteblatt (Verwechslungsgefahr bei mehreren Exemplaren desselben KPW).")],
  status="Vorschlag", notiz="Vorschlag 13.12.2026, wartet auf Bestätigung und Test am Zoller (öffnet Pilot neue Einrichteblätter selbst?).")
OFFEN += ["Zoller-Pilot: öffnet ein neu eingetroffenes Einrichteblatt selbst, bzw. lässt es sich per Scanner-Eingabe suchen?"]
OFFEN[:] = [o for o in OFFEN if not o.startswith("Zoller Venturion 450 (KST 7202) anbinden")]

# --- 13.12.2026: Einmessen per Scan umgesetzt
for i in I_:
    if i["id"] == "Regel_ZollerScan":
        i["status"] = "bestätigt"
        i["notiz"] = ("Entscheidung Anwender 13.12.2026, im FINDUS-Prototyp umgesetzt (server.py /api/zoller/einmessen, Werkzeugpass 'Am Zoller einmessen', Station je Gerät im Browser). "
                      "Messauftrag Status offen / ersetzt / erledigt; die Messung schließt ihn ab. Noch nicht am echten Zoller erprobt.")

# --- 13.12.2026: Rollen-Entscheidungen des Anwenders
I("Regel_KPWAnlegen", "Plausibilitaetspruefung", "KPW legt nur der Programmierer an",
  [("regel", "Ein neues Komplettwerkzeug (KPW) wird nur vom Programmierer angelegt, weil die Kollisionskontrolle nur im CAM stattfindet. Der Werkzeugraum baut, misst und gibt aus, legt aber keine KPW an.")],
  status="dokumentiert", notiz="Entscheidung Anwender 13.12.2026.")
I("Regel_AusnahmeEskalation", "Plausibilitaetspruefung", "Werkzeug-Ausnahmen in zwei Stufen",
  [("regel", "Ausnahmen wie Messwert außerhalb Toleranz, Zerlegen eines Standardwerkzeugs oder Einbau ohne Messung: Stufe 1 Werkzeugraum, Stufe 2 Programmierer (wenn das Programm berührt ist). Jede Freigabe mit Begründung protokolliert.")],
  status="dokumentiert", notiz="Entscheidung Anwender 13.12.2026. Offen: welche Ausnahme Stufe 2 braucht, Vertretung in der Schicht.")
I("Regel_EineApp", "Plausibilitaetspruefung", "Eine App für alle Rollen",
  [("regel", "Es gibt keine getrennten Apps je Rolle. Eine App zeigt nach der Anmeldung die Bereiche der eigenen Rollen; eine Person kann mehrere Rollen haben (z. B. Einrichter und Bediener).")],
  status="dokumentiert", notiz="Entscheidung Anwender 13.12.2026.")
OFFEN.append("Initialdaten Drehen: keine WinTool-Basis, nur Excel-Rüstblätter in verschachtelten Ordnern (teils mit Kundendaten). Format an Mustern klären, Import im Haus nur über Werkzeugzellen.")

# --- 13.12.2026: Initialdaten Drehen und Klarstellung Kundendaten
I("Regel_KundendatenClaude", "Plausibilitaetspruefung", "Kundendaten nicht an Claude",
  [("regel", "Kundennamen und Artikelbezeichnungen gehen nicht an Claude (Chats, Projektdateien, Repo, freigegebene Ordner). In der FINDUS-Datenbank im Haus sind sie erlaubt. Excel-Rüstblätter werden vorher mit werkzeuge/excel_sammeln.py anonymisiert.")],
  status="dokumentiert", notiz="Klarstellung Anwender 13.12.2026. Ausnahme 18.12.2026: Teilenamen und Mitarbeiterkürzel in Rüstblättern sind interne Daten und dürfen in den Rüstblatt-Auswertungen stehen; Kundennamen weiterhin nicht.")
OFFEN[:] = [o for o in OFFEN if not o.startswith("Initialdaten Drehen:")]
OFFEN.append("Initialdaten Drehen: Excel-Rüstblätter mit werkzeuge/excel_sammeln.py anonymisiert herausziehen, Claude wertet den Zielordner aus und schlägt das Import-Schema vor.")

# --- 13.12.2026: Hilfe in der App, Server-Kern getestet
I("FINDUS_Hilfe", "Dokument", "FINDUS-Hilfe (Knopf „?“ je Ansicht)",
  [("dateiname", "docs/hilfe/texte.json → findus/server/static/index.html + docs/HILFE.md"),
   ("bedeutung", "Hilfe für Anwender: je Ansicht der App Titel, Wozu, Schritte, Wirkung eines Chip-Scans, Tipp. Eine Quelle, angezeigt in der App unter „?“ und als druckbare Fassung. Die Prüfung auf GitHub verlangt einen Text für jede Ansicht.")],
  status="bestätigt", notiz="Angelegt 13.12.2026 (24 Ansichten). Weitere Hilfen geplant: Kurzanleitungen zum Aushängen, Videos, Störungsliste, Schulungsplan Pilot.")
# --- 13.12.2026: Importabgleich und Datenqualität (findus/server/datenqualitaet.py, Migration 0004)
C("Importlauf", "Importlauf", None, "findus", "Ein Lauf eines Imports aus einer Quelle (WinTool, Prodat-Aufträge, Verbrauchswerkzeuge) mit Zählern neu / geändert / unverändert / entfallen / wieder da / abgelehnt und Änderungsprotokoll je Datensatz. Tabelle findus.importlauf, Änderungen in findus.importaenderung.", status="dokumentiert")
C("Importquelle", "Importquelle", None, "findus", "System, aus dem FINDUS Stammdaten übernimmt. Jede Quelle führt eine feste Menge von Sammlungen; ein Datensatz gehört genau einer Quelle.", status="dokumentiert")
C("Datenqualitaetsregel", "Datenqualitätsregel", "Plausibilitaetspruefung", "findus", "Regel des Regelkatalogs (DQ01 …) mit Schwere (Fehler, Warnung, Hinweis) und zuständiger Rolle. Läuft über die ganze FINDUS-Datenbank nach jedem Import, stündlich im Server und auf Abruf.", status="dokumentiert")
C("Befund", "Befund (Datenqualität)", None, "findus", "Ergebnis einer Datenqualitätsregel für einen Datensatz, mit erstmals / zuletzt / erledigt. Tabelle findus.befund; Grafana-Sichten v_befund_offen, v_befund_je_regel.", status="dokumentiert")
P("liefertSammlung", "liefert Sammlung", "Importquelle", None, "dat", "FINDUS-Sammlung, die eine Quelle führt.")
P("zustaendig", "zuständig", "Datenqualitaetsregel", "Rolle", "obj", "Rolle, die einen Befund dieser Regel behebt.")
P("schwere", "Schwere", "Datenqualitaetsregel", "xsd:string", "dat", "fehler | warnung | hinweis")

for qid, label, samml, alter in [
    ("Quelle_WinTool", "WinTool-Export (wintool_import.py)", "kpw, werkzeuglisten, ncmaschinen, komponenten", "7 Tage"),
    ("Quelle_ProdatAuftraege", "Prodat-Aufträge (prodat_auftraege.sql → auftraege_import.py)", "auftraege", "1 Tag"),
    ("Quelle_Verbrauch", "Verbrauchswerkzeuge (Hänel-Zählliste, Prodat-Bestand, WinTool)", "verbrauch", "30 Tage"),
]:
    I(qid, "Importquelle", label, [("liefertSammlung", samml), ("bedeutung", f"vollständige Quelle; gilt nach {alter} ohne Lauf als veraltet (DQ18)")], status="dokumentiert")

I("Regel_Herkunft", "Plausibilitaetspruefung", "Jeder importierte Datensatz trägt seine Herkunft",
  [("regel", "Feld _herkunft = {quelle, lauf, am, hash[, entfallen]}. Gleiche Prüfsumme → nicht schreiben (Geräte laden nichts neu). Ein Datensatz, der einer anderen Quelle gehört, wird nicht überschrieben (abgelehnt).")],
  status="dokumentiert", notiz="Umgesetzt 13.12.2026 in datenqualitaet.py; Import mit server.py --import … --quelle Q.")
I("Regel_Feldhoheit", "Plausibilitaetspruefung", "Feldhoheit Quelle / FINDUS",
  [("regel", "Die Quelle führt alle Felder, die sie liefert; liefert sie ein Feld nicht mehr, verschwindet es. FINDUS führt: KPW.standard, Auftrag.phase / wkz / wl. Den Bestand der Verbrauchswerkzeuge führt vorerst die Quelle (Hänel/Prodat).")],
  status="Vorschlag", notiz="Umgesetzt 13.12.2026. Zu bestätigen: Bestand der Verbrauchswerkzeuge (Quelle oder FINDUS-Nachbuchen?).")
I("Regel_ImportEntfallen", "Plausibilitaetspruefung", "Entfallen markieren statt löschen, Schutz vor Massen-Entfallen",
  [("regel", "Fehlt ein Datensatz im neuen Export einer vollständigen Quelle, wird er mit _herkunft.entfallen markiert, nicht gelöscht; taucht er wieder auf, gilt er als wieder da. Würden mehr als 20 % (mind. 20) einer Sammlung entfallen, bricht der Lauf ab und schreibt nichts (--entfallen-ok für Absicht). --probe zeigt die Änderungen ohne zu schreiben.")],
  status="dokumentiert", notiz="Umgesetzt 13.12.2026.")

for rid, titel, schwere, rolle in [
    ("DQ01", "Werkzeugliste verweist auf unbekanntes KPW", "fehler", "Rolle_Programmierer"),
    ("DQ02", "Auftrag mit NC-Nummer ohne Werkzeugliste", "warnung", "Rolle_Programmierer"),
    ("DQ03", "Auftrag in Prodat nicht mehr offen, in FINDUS noch offen", "warnung", "Rolle_Werkzeugraum"),
    ("DQ04", "Exemplar zu unbekanntem KPW", "fehler", "Rolle_Werkzeugraum"),
    ("DQ05", "KPW in WinTool entfallen, Exemplar noch aufgebaut", "fehler", "Rolle_Werkzeugraum"),
    ("DQ06", "KPW ohne Stückliste", "warnung", "Rolle_Programmierer"),
    ("DQ07", "Benutztes KPW ohne Messvorgabe", "hinweis", "Rolle_Programmierer"),
    ("DQ08", "Messvorgabe unplausibel", "warnung", "Rolle_Programmierer"),
    ("DQ09", "T-Nummer ≠ KPW-Nummer", "hinweis", "Rolle_Programmierer"),
    ("DQ10", "Mehrere Werkzeuglisten zu einer NC-Nummer", "hinweis", "Rolle_Programmierer"),
    ("DQ11", "Verbrauchswerkzeug ohne Hänel-Nummer", "warnung", "Rolle_LagerEinkauf"),
    ("DQ12", "Bestand Hänel ≠ Prodat", "hinweis", "Rolle_LagerEinkauf"),
    ("DQ13", "Verbrauchswerkzeug nur über die Bezeichnung erkannt", "hinweis", "Rolle_Werkzeugraum"),
    ("DQ14", "Stücklistenposition ohne Komponentendaten", "hinweis", "Rolle_Programmierer"),
    ("DQ15", "Auftrag mit unplausiblen Plandaten", "warnung", "Rolle_Meister"),
    ("DQ16", "Exemplar gemessen ohne Messwert", "warnung", "Rolle_Werkzeugraum"),
    ("DQ17", "Stammdatensatz ohne Herkunft", "hinweis", "Rolle_Admin"),
    ("DQ18", "Import veraltet", "warnung", "Rolle_Admin"),
    ("DQ19", "Import abgebrochen", "fehler", "Rolle_Admin"),
]:
    I("DQ_" + rid, "Datenqualitaetsregel", f"{rid} {titel}", [("schwere", schwere), ("zustaendig", R(rolle))], status="dokumentiert")

OFFEN += ["Datenqualität: Bestand der Verbrauchswerkzeuge – führt ihn die Quelle (Neuimport setzt ihn zurück) oder FINDUS (Nachbuchen)?",
          "Datenqualität: Befunde in der App (Kachel je Rolle) und Grafana-Dashboard „Datenqualität“ auf den Sichten v_befund_offen / v_import_stand.",
          "Prodat-Aufträge direkt per SQL aus dem Server lesen (statt CSV), dann stündlich als Importlauf prodat_auftraege."]
# --- 13.12.2026: Werkzeugraum-Bereitstellung (Konzept docs/WERKZEUGRAUM-BEREITSTELLUNG.md), erster Baustein umgesetzt
for k in K:
    if k["id"] == "Lagerort":
        k["definition"] = ("Ort außerhalb der Maschine als Baum Bereich → Regal → Fach (Code z. B. A-03-02 = Regal A, Ebene 3, Platz 2). "
                           "Gebucht wird auf jeden Knoten, fein (Fach mit QR) dort, wo gesucht wird, grob (Regal) für Vorbereitungs- und Rückgaberegal. "
                           "FINDUS-Sammlung orte; Code nur Großbuchstaben, Ziffern und -, nicht nur Ziffern (= Maschine), nicht RK-….")
        k["status"] = "bestätigt"
C("Ruestkiste", "Rüstkiste (Ladungsträger)", None, "findus",
  "Kiste, in der die Werkzeuge eines Auftrags bereitgestellt werden. Eindeutige Nummer RK-00001 … aus dem FINDUS-Nummerngenerator, QR-Etikett. "
  "Wird zufällig gewählt und ist nicht maschinengebunden; während der Nutzung an genau einen Auftrag/AG gebunden, ein Auftrag kann mehrere Kisten haben. "
  "Steht auf einem Lagerort oder an einer Maschine; wird sie umgelagert, wandert ihr Inhalt mit.",
  synonyme=["Kiste", "RK", "Ladungsträger"], verwechsle=["Lagerort"], status="bestätigt")
C("Kennung", "Kennung (QR / RFID)", None, "findus",
  "Lesbares Kennzeichen eines Objekts, getrennt von seiner Nummer: QR-Text (FINDUS:RK:00017, FINDUS:ORT:A-03-02, FINDUS:MA:7044) oder später RFID-UID. "
  "Ein Objekt kann mehrere Kennungen haben; eine Kennung gehört genau einem Objekt. Der Typ im QR-Text sagt der App, was gescannt wurde.",
  verwechsle=["RFIDChip"], status="Vorschlag")
C("Nummernkreis", "Nummernkreis", None, "findus",
  "Fortlaufende Nummernvergabe im FINDUS-Server (Präfix, Stellen, Zähler): Rüstkisten RK-00001, KPW-Nummern (Start erst nach Festlegung), Messaufträge 9xxxxxxx, Lagerbelege FINDUS-00001.",
  status="Vorschlag")
C("Reservierung", "Reservierung", None, "findus",
  "Ein vorhandenes, gemessenes Werkzeugexemplar ist für Auftrag/AG vorgesehen. Grundlage dafür, nicht jedes Mal neu zu montieren und einzumessen.",
  status="Vorschlag")
C("Beipack", "Beipack", None, "findus",
  "Ersatzschneiden bzw. -komponenten, die nach prognostiziertem Verbrauch in die Rüstkiste gelegt werden. Lagerabgang auf KST/ABK, an die Kiste gebunden; Rückgabe mit Bezug auf Auftrag und Kiste.",
  status="Vorschlag")
C("Schneide", "Schneide (Lagereinheit)", None, "findus",
  "Zähleinheit für Wendeschneidplatten neben Stück: Bestand in Schneiden = neue Platten × Schneiden je Platte + freie Schneiden angebrauchter Platten. "
  "Schneidenzahl aus der ISO-1832-Bezeichnung vorgeschlagen (Grundform: C/D/V/K 2, T/W 3, S 4 Ecken je Seite; N…G/M beidseitig) und je Artikel bestätigt.",
  synonyme=["Schneidecke"], status="bestätigt")
P("liegtInKiste", "liegt in Rüstkiste", "Werkzeugexemplar", "Ruestkiste", "obj", "Exemplar.ort = Kistennummer; der tatsächliche Ort ergibt sich über die Kiste.", status="bestätigt")
P("stehtAuf", "steht auf", "Ruestkiste", "Lagerort", "obj", "Kiste auf einem Lagerort oder an einer Maschine (Kiste.ort).", status="bestätigt")
P("gehoertZuAuftrag", "gehört zu Auftrag", "Ruestkiste", "Fertigungsauftrag", "obj", "Bindung während der Bereitstellung (ABK + AG); n Kisten je Auftrag.", status="bestätigt")
P("liegtUnter", "liegt unter", "Lagerort", "Lagerort", "obj", "Ortsbaum Bereich → Regal → Fach.", status="bestätigt")
P("hatKennung", "hat Kennung", "Ruestkiste", "Kennung", "obj", "QR-Text, später RFID-UID; auch für Lagerorte.", status="Vorschlag")
I("Regel_KisteUmlagern", "Plausibilitaetspruefung", "Kiste umlagern nimmt den Inhalt mit",
  [("regel", "Werkzeug in die Kiste: Chip scannen, dann Kisten-QR. Kiste umlagern: Kisten-QR, dann Ort- oder Maschinen-QR; die Exemplare zeigen auf die Kiste und wandern mit. "
             "Einbau in die Maschine weiter über den Auftrag (T-Nummer). Freigeben nur, wenn die Kiste leer ist; Binden nur, wenn sie frei ist oder schon zu diesem Auftrag gehört.")],
  status="bestätigt", notiz="Anwender 13.12.2026; umgesetzt in server.py (/api/bewegen, /api/kiste/…) und in der Ansicht 'Rüstkisten und Lagerorte'.")
# --- 14.12.2026: Werkzeug erkennen ohne Nummer, Startseite je Rolle (Bereich 4/16)
I("Regel_WerkzeugErkennen", "Plausibilitaetspruefung", "KPW finden ohne die Nummer zu kennen", [("regel", "Suche über Merkmale statt Nummer: Typ (Klasse, Kürzel FR/BO/GB/MK …), Ø der Schneide (± 0,3 mm), Länge (± 5 %, mind. 3 mm), Eckradius, Schneidenzahl, Aufnahme, Komponenten- und Herstellernummern der Stückliste. Jeder Begriff muss passen; kleine Tippfehler in Wörtern werden toleriert. Beim Zusammenbauen nur KPW, deren Aufnahme zum gescannten Chip passt. KPW aus Werkzeuglisten offener Aufträge stehen vorn. Auswahl wird mit der Zusammenbauskizze bestätigt.")], status="Vorschlag", notiz="Umgesetzt in der Oberfläche (Werkzeug finden, Werkzeug zusammenbauen, Abrüsten/Suche, Bestand aufnehmen).")
I("Regel_StartseiteJeRolle", "Plausibilitaetspruefung", "Startseite zeigt zuerst die Funktionen der eigenen Rollen", [("regel", "Kacheln der eigenen Rollen stehen unter „Für dich“ in der Reihenfolge, die für die Rolle zählt; alle übrigen unter „Weitere Funktionen“. Die Startseite ersetzt keine Rechte – was eine Rolle buchen darf, prüft der Server. Admins können die Startseite einer anderen Rolle ansehen.")], status="Vorschlag")
I("Regel_PCAnsicht", "Plausibilitaetspruefung", "Eine Oberfläche für Handy und PC", [("regel", "Es gibt eine Oberfläche (index.html), keine zweite für den PC. Ab 1024 px Breite zeigt sie links eine Seitenleiste mit den Funktionen der eigenen Rollen (gleiche Quelle wie die Kacheln der Startseite), einen breiten Inhalt und in Programmierer-, Zoller- und Admin-Ansichten zwei Spalten; darunter bleibt es die Handyansicht. Feste Arbeitsplätze (z. B. Zoller-PC) bekommen ein Lesezeichen /#ansicht-<Ansicht>. Am PC ohne NFC-Leser wird das Werkzeug aus der Liste gewählt; ein USB-Leser, der wie eine Tastatur tippt, wird erkannt. Die PC-Ansicht ersetzt keine Rechte.")], status="Vorschlag")
I("Regel_NeuEinmessen", "Plausibilitaetspruefung", "Wann ein wiederverwendetes Exemplar neu gemessen wird",
  [("regel", "Messpflicht nach Werkzeugbruch bzw. Schneidenwechsel. Ausnahme: KPW mit Kennzeichen 'Schneide maßhaltig wechselbar' (Wendeschneidplatte in festem Sitz). "
             "Unverändertes Werkzeug wird nicht neu gemessen; Kontrollmessungen jederzeit. Kollision: offen.")],
  status="bestätigt", notiz="Anwender 13.12.2026. Kennzeichen noch nicht umgesetzt.")
I("Regel_SchneidenRueckgabe", "Plausibilitaetspruefung", "Rückgabe von Schneiden wird hart geprüft",
  [("regel", "Gesperrt wird: angebrauchte Platte mit mehr als Schneiden − 1 freien Schneiden; freie Schneiden < angebrauchte Platten; mehr Platten zurück als für Kiste/Auftrag ausgegeben. Meldung nennt den konkreten Grund.")],
  status="bestätigt", notiz="Anforderung Anwender 13.12.2026; noch nicht umgesetzt.")
I("Etikett_L4776", "Dokument", "Etikett Rüstkiste (Avery Zweckform L4776, 99,1 × 42,3 mm, Folie)",
  [("bedeutung", "QR links (FINDUS:RK:00017), rechts 'FINDUS · Rüstkiste', Nummer groß mit größeren letzten drei Ziffern, Fuß 'Werk 2 · bei Rückgabe Kiste scannen'. Kein Auftrag auf dem Etikett. Erzeugt von findus/server/etiketten.py.")],
  status="bestätigt", notiz="Layout vom Anwender 13.12.2026 vorläufig übernommen. Fächer: L4773 (63,5 × 33,9 mm). Später Einzeletiketten über Brother, langfristig RFID.")
OFFEN += ["Werkzeugraum: Reservierung, Arbeitsliste (T−1), Lagercheck (T−7), Beipack und Lagereinheit Schneide umsetzen (Konzept docs/WERKZEUGRAUM-BEREITSTELLUNG.md).",
          "Kollision: Messpflicht wie bei Bruch? (Anwender entscheidet später.)",
          "Offene Bestellungen für die Bestandsübersicht: aus welcher Prodat-Tabelle?"]

# --- 13.12.2026: App-Update für Android über den FINDUS-Server
I("Regel_AppUpdate", "Plausibilitaetspruefung", "App-Update über den FINDUS-Server",
  [("regel", "GitHub baut die Android-App bei jeder Änderung als Release, signiert mit einem festen Schlüssel (Secrets FINDUS_KEYSTORE_B64/FINDUS_KEYSTORE_PASSWORT; Schlüssel nur im Passwort-Manager, nie im Repo), Versionsnummer = Laufnummer + 100. Das Artifact findus-app (findus.apk + version.json mit Prüfsumme) wird unverändert in den App-Ordner des Servers gelegt. Die App fragt beim Start /app/version.json und bietet eine höhere Version an; Android fragt vor der Installation. Angeboten wird nur eine signierte App mit passender Prüfsumme. Die Oberfläche selbst kommt ohnehin bei jedem Start vom Server."),
   ("dateiname", "findus/android/README.md")],
  status="Vorschlag", notiz="Umgesetzt 13.12.2026; wartet auf Schlüssel und Secrets. Installation ganz ohne Tippen nur mit Geräteverwaltung (MDM, IT).")

# --- 13.12.2026: Benutzerverwaltung in der App
I("Regel_Benutzerverwaltung", "Plausibilitaetspruefung", "Benutzer und Rollen verwaltet der Admin in der App",
  [("regel", "Nur Administratoren legen Benutzer an, vergeben Rollen (mehrere je Person, Schlüssel admin, werkzeugraum, programmierer, einrichter, bediener, meister, lager, qs, instandhaltung, controller, lesen), sperren Zugänge und setzen Passwörter zurück. Änderungen wirken sofort; Sperren oder Zurücksetzen beendet laufende Sitzungen. Es bleibt immer mindestens ein aktiver Administrator. Controlling und Nur lesen buchen nicht. Jeder ändert sein eigenes Passwort unter 'Mein Konto'.")],
  status="bestätigt", notiz="Anforderung Anwender 13.12.2026; umgesetzt in server.py (/api/benutzer, /api/passwort) und der Oberfläche, Tests tests/test_server.py. Feinere Rechte je Funktion folgen.")
I("Regel_SelbstAktualisieren", "Plausibilitaetspruefung", "Der FINDUS-Server aktualisiert sich selbst von GitHub main",
  [("regel", "Ein Timer (alle 15 min) holt main in einen schreibgeschützten Spiegel (Deploy-Key ohne Schreibrecht). Nur Vorwärts-Änderungen werden eingespielt. Vor geänderten Migrationen läuft die Sicherung. Programmdateien werden kopiert, nichts gelöscht; danach Migration, Neustart, Prüfung der Startseite. Antwortet der Server nicht, wird der vorige Stand wieder eingespielt. Migrationen dürfen deshalb nur ergänzen. Ändern sich nur Dokumente, gibt es keinen Neustart.")],
  status="bestätigt", notiz="Wunsch Anwender 13.12.2026 (kein Pull/Kopieren von Hand). findus/server/aktualisieren.sh, findus-update.service/.timer, docs/SERVER-AUFBAU.md Schritt 11, tests/test_aktualisieren.py. Auf der Server-VM noch nicht eingerichtet. Zeitfenster (Anwender 14.12.2026): Testbetrieb alle 15 min, Live-Betrieb täglich 03:00 ohne Nachholen verpasster Läufe.")
OFFEN += ["Google-Entwicklerprüfung für die Android-App (weltweit ab Januar 2027, voll ab voraussichtlich 01.03.2027): zuerst Konto mit begrenzter Verteilung (bis 50 Geräte), langfristig Firmenkonto oder Verteilung über die Geräteverwaltung (MDM) der IT."]
for i in I_:
    if i["id"] == "Regel_AppUpdate":
        i["status"] = "bestätigt"
        i["notiz"] = "Umgesetzt und am Handy getestet 13.12.2026 (App 0.3.124 mit festem Schlüssel, Update über den Testserver). Play Protect warnt bei der Installation; Installation ganz ohne Tippen nur mit Geräteverwaltung (MDM, IT)."

# --- 14.12.2026: Windows-Testserver, Selbsttest, Prodat-Lesezugang
I("FINDUS_WindowsTestserver", "Dokument", "FINDUS auf einem Windows-PC als Testserver (Anleitung)",
  [("dateiname", "docs/WINDOWS-TESTSERVER.md; findus/server/windows_betrieb.py; findus/server/windows/*.bat"),
   ("bedeutung", "Leerer Windows-PC mit Admin-Rechten wird Dauer-Testserver bis zur Server-VM: Python, PostgreSQL, Git; Repo-Klon C:\\FINDUS mit Deploy-Key (nur lesen); "
                 "Aufgabenplanung als SYSTEM für Server (Wächter, ohne Zeitgrenze), tägliche Sicherung (pg_dump, 30 Tage) und Aktualisieren von GitHub main (Sicherung vor Migration, Rückfall und Sperre bei Fehler); "
                 "Rechte auf Programmordner und .env auf SYSTEM/Administratoren beschränkt. Ohne PowerShell (IT-Rahmen).")],
  status="Vorschlag", notiz="Angelegt 14.12.2026, noch nicht auf dem echten PC erprobt.")
I("FINDUS_Selbsttest", "Dokument", "FINDUS-Selbsttest gegen eine Testdatenbank",
  [("dateiname", "findus/server/selbsttest.py"),
   ("bedeutung", "11 Prüfungen gegen FINDUS_TEST_DB (Name muss 'test' enthalten, wird geleert): Dokumente, Versionskonflikt, SQL-Fehler in der Transaktion, Verbindungsabbruch, zwei Prozesse gleichzeitig, Benutzer, Lagerbeleg, Nummerngenerator, Zoller, Importabgleich/Datenqualität, HTTP-API.")],
  status="dokumentiert", notiz="Mit SQLite bestanden; PostgreSQL-Lauf auf dem Windows-Testserver steht aus.")
I("Prodat_Lesezugang", "Datenschnittstelle", "Prodat-Benutzer findus_lesen (nur lesend)",
  [("bedeutung", "Eigener Datenbankbenutzer auf Prodat mit default_transaction_read_only, statement_timeout 60 s, SELECT nur auf abk, ab2, ab2_wkstplan, ksv, art, lag und die trecnoparam-Maschinensichten; pg_hba nur für den FINDUS-Rechner. Keine Tabellen/Views in Prodat. Vorlage für die IT: findus/server/prodat_lesezugang.sql, Prüfung: windows_betrieb.py prodat-test.")],
  status="Vorschlag", notiz="14.12.2026 vorbereitet, wartet auf die IT. Voraussetzung für Aufträge direkt per SQL (Datenqualität Teil 2).")
OFFEN.append("Windows-Testserver: selbsttest.bat gegen PostgreSQL laufen lassen; Sicherungsziel (UNC) festlegen; IT richtet findus_lesen auf Prodat ein.")

# --- 14.12.2026: Selbsttest auf dem Windows-Testserver bestanden
for i in I_:
    if i["id"] == "FINDUS_Selbsttest":
        i["status"] = "bestätigt"
        i["notiz"] = "11 von 11 gegen PostgreSQL auf dem Windows-Testserver (14.12.2026)."

# --- 14.12.2026: Importe über Eingangsordner
I("Regel_ImportEingang", "Plausibilitaetspruefung", "Importe über einen Eingangsordner bis zur Live-Verbindung",
  [("regel", "WinTool-CSV und Prodat-Aufträge-CSV kommen in <FINDUS_DATEN>\\eingang\\wintool bzw. \\auftraege. Alle 15 min (Aufgabe FINDUS\\Import, importe.py) werden nur ruhende (seit 60 s unveränderte) und vollständige Lieferungen umgewandelt, mit Herkunft/Feldhoheit abgeglichen und danach nach archiv\\ bzw. bei Fehler/Abbruch nach fehler\\ verschoben; anschließend Regelprüfung der Datenqualität. Später ersetzt eine Live-Abfrage nur das Holen der Dateien.")],
  status="dokumentiert", notiz="Umgesetzt 14.12.2026. WinTool soll langfristig ganz durch FINDUS ersetzt werden (Oberflächen für Programmierer in FINDUS).")

# --- 14.12.2026: Einsätze und Controlling (Standzeit, Stückzahl, Preise)
for k in K:
    if k["id"] == "Einsatz":
        k["definition"] = ("Aufenthalt eines Werkzeugexemplars auf einer Maschine von–bis, mit T-Nummer, ABK/AG, Reststandzeit vorher/nachher, "
                           "Verschleiß und Zustand beim Ausbau sowie der geplanten Standzeit (min) aus dem Auftrag. "
                           "Der Server öffnet ihn, sobald das Exemplar auf eine Maschine kommt, und schließt ihn, sobald es sie verlässt. Ohne Personenbezug. "
                           "Ersetzt die WinTool-/VF-Sicht 'Werkzeug in Maschine'.")
        k["status"] = "bestätigt"
P("standzeit_soll_min", "Soll-Standzeit [min]", "Einsatz", "xsd:decimal", "dat",
  "Geplante Standzeit des KPW im Arbeitsgang; heute aus der Werkzeugliste des Auftrags, Ziel: aus dem Rüstblatt (iterativ, siehe Regel_SollStandzeitRuestblatt).")
P("stueck_je_einsatz", "Stück je Einsatz", "Einsatz", "xsd:decimal", "dat",
  "Gutmenge der Prodat-Rückmeldungen (bdea.ba_stk) auf dieselbe ABK/AG – ohne Auftragsbezug auf dieselbe Kostenstelle –, die während des Einsatzes enden. Sicht findus.v_einsatz.")
P("preis_eur", "Preis [EUR]", "Verbrauchswerkzeug", "xsd:decimal", "dat",
  "Einkaufspreis der letzten Einzelbestellung (ldsdok.ld_ep, ld_code 'E') aus Prodat.")
I("Regel_Einsatz", "Plausibilitaetspruefung", "Einsatz öffnen und schließen",
  [("regel", "Ändert sich der Ort eines Exemplars (exemplare.ort) auf eine Maschine (Kostenstelle, nur Ziffern), legt der Server einen Einsatz an (Sammlung einsaetze, fortlaufende Nummer). "
             "ABK/AG kommen aus der Buchung auf den Auftrag, sonst aus dem Auftrag an dieser Maschine, der das KPW braucht. Verlässt das Exemplar die Maschine (andere Maschine, Lager, Rüstkiste, zerlegt), "
             "wird der Einsatz mit Reststandzeit, Verschleiß DL/DR und Zustand aus dem Ausbau geschlossen. Einsätze schreibt nur der Server. Grafana: findus.v_einsatz, v_einsatz_je_kpw (Migration 0005).")],
  status="bestätigt", notiz="Umgesetzt 14.12.2026 (server.py _einsatz_folgen, tests/test_einsaetze.py); Werkzeugpass zeigt die letzten 10 Einsätze.")
I("Regel_ControllingProdat", "Plausibilitaetspruefung", "Stückzahl und Preise kommen aus Prodat",
  [("regel", "Stückzahlen: prodat_rueckmeldungen.sql (bdea, Werk 2, 90 Tage, ohne Personenfelder) → eingang\\rueckmeldungen → Quelle prodat_rueckmeldungen (nicht vollständig: Älteres bleibt). "
             "Preise: prodat_preise.sql (letzter Einkaufspreis ld_ep je Werkzeugartikel am Lagerort 'HU | WKZ') → eingang\\preise → Quelle prodat_preise. "
             "Werkzeugkosten = Entnahmen (Lagerbelege) × Preis; je Teil über die Gutmenge der ABK (v_werkzeugkosten, v_werkzeugkosten_je_abk). Auswertung nur aggregiert, nie je Person.")],
  status="Vorschlag", notiz="Entscheidung Anwender 14.12.2026: beides aus Prodat. Offen: ld_ep wirklich Preis je Mengeneinheit (Preiseinheit/Rabatt)? Beim ersten Lauf prüfen.")
I("Regel_SollStandzeitRuestblatt", "Plausibilitaetspruefung", "Soll-Standzeit wird iterativ bestimmt und steht im Rüstblatt",
  [("regel", "Die Soll-Standzeit eines Werkzeugs gehört zum Rüstblatt (Artikel/AG/Werkzeug), nicht zum KPW-Stamm. Sie wird aus der Erfahrung iterativ angepasst und dort wieder eingetragen. "
             "Drehen: kommt heute schon aus dem Rüstblatt. Fräsen: soll genauso werden. FINDUS liest sie aus dem Rüstblatt, vergleicht sie mit den Ist-Werten der Einsätze und schreibt den angepassten Wert ins Rüstblatt zurück.")],
  status="bestätigt", notiz="Vorgabe Anwender 14.12.2026. Heute liegt die Soll-Standzeit noch in auftraege.wkz[].standzeit (Ansicht 'Standzeiten anpassen', bearbeitet nur den ersten Auftrag der Liste).")
OFFEN += [
    "Ist-Standzeit aus der Steuerung: echte Schnittminuten bzw. Reststandzeit aus der Werkzeugtabelle lesen (LSV2 iTNC 530, OPC UA TNC 640/TNC7, später Siemens) und in den Einsatz schreiben; bis dahin ist die Reststandzeit beim Ausbau eine Schätzung von Hand.",
    "Soll-Standzeit aus dem Rüstblatt lesen und zurückschreiben (Drehen: Rüstblatt-Pipeline; Fräsen: gleiches Vorgehen festlegen); Ansicht 'Standzeiten anpassen' darauf umstellen (bearbeitet heute nur den ersten Auftrag).",
]

# --- 14.12.2026: NC-Programm ablegen, Werkzeugliste aus dem Programm, interner Index je Maschine (findus/server/ncprogramm.py)
for k in K:
    if k["id"] == "NCProgramm":
        k["definition"] = ("NC-Programm einer Maschine: Sinumerik (.MPF/.SPF), Heidenhain Klartext (.H) oder DIN/ISO (.I). "
                           "In FINDUS je NC-Programmnummer (Sammlung ncprogramme) mit Programmständen (interner Index), Werkzeugliste und Prüfbericht; "
                           "die Datei selbst speichert FINDUS (noch) nicht.")
C("Programmstand", "Programmstand (interner Index)", None, "nc_cam",
  "Inhaltlich eigene Fassung eines NC-Programms, erkannt an der Prüfsumme (SHA-256 über den Text, Zeilenenden und Leerzeichen am Zeilenende egal). "
  "Bekommt einen fortlaufenden internen Index 1, 2, 3 … je NC-Nummer, mit Quelle (Programmierer oder Maschine X), Basis-Index, Werkzeugliste und Prüfbericht. "
  "Nicht verwechseln mit dem Zeichnungs-/ABK-Index.", status="Vorschlag", verwechsle=["NCProgrammnummer"])
P("hatProgrammstand", "hat Programmstand", "NCProgramm", "Programmstand", "obj", "Alle Fassungen eines NC-Programms; die höchste ist die neueste.")
P("laeuftAn", "läuft an", "Programmstand", "Maschine", "obj",
  "Welcher Index an welcher Maschine (Kostenstelle) gefahren wird (ncprogramme.maschinen). Gesetzt beim Zurücksichern von der Maschine und beim Übertragen.")
I("Regel_ProgrammIndex", "Plausibilitaetspruefung", "Interner Programmindex je Maschine",
  [("regel", "Legt der Programmierer eine neue Fassung ab, steigt der Index; an keiner Maschine ändert sich etwas, bis sie übertragen wird. "
             "Kommt ein an Maschine X geändertes (optimiertes) Programm zurück, entsteht ein neuer Index mit Basis = Stand von X, und nur X steht darauf; "
             "Maschine Y bleibt sichtbar auf dem alten Index (Befund DQ22). Gleiche Prüfsumme = kein neuer Index. "
             "Legt der Programmierer nach einer Optimierung an der Maschine neu ab, fragt FINDUS, ob die Optimierung enthalten ist.")],
  status="Vorschlag", notiz="Wunsch Anwender 14.12.2026. Umgesetzt in ncprogramm.py (ablegen, uebertragen), tests/test_ncprogramm.py. Wo die NC-Dateien liegen (FINDUS oder Netzordner), bleibt bewusst offen.")
I("Regel_WerkzeuglisteAusProgramm", "Plausibilitaetspruefung", "Werkzeugliste entsteht aus dem NC-Programm",
  [("regel", "FINDUS liest beim Ablegen die Werkzeugaufrufe (Heidenhain TOOL CALL 12345 / \"12345\", Index-Werkzeug 12345.1 → KPW 12345; Siemens und DIN/ISO T12345 / T=\"12345\") "
             "und bildet daraus die Werkzeugliste in der Reihenfolge des ersten Aufrufs. Platznummern (T < 10000), Namen, Variablen und Unterprogramme werden gemeldet, nicht geraten. "
             "Prüfbericht: unbekanntes/entfallenes KPW, kein Exemplar, keine Messvorgabe, Abweichung zur WinTool-Liste. "
             "Im Parallellauf hat die WinTool-Werkzeugliste Vorrang; fehlt sie, liefert /api/werkzeugliste die FINDUS-Liste (quelle=findus).")],
  status="dokumentiert", notiz="Umgesetzt 14.12.2026 (ncprogramm.py). Ersetzt das Auslesen durch ValueFacturing und die Werkzeugliste in WinTool. DMG-Programme rufen fast alle per KPW-ID auf; Ausnahmen sind alte Programme (Anwender 14.12.2026).")
I("SS_NCAblage", "Datenschnittstelle", "NC-Programm ablegen (FINDUS)",
  [("bedeutung", "POST /api/ncprogramm/ablegen?datei=…[&maschine=KST] mit der NC-Datei als Body (Programmierer; Einrichter nur mit maschine=), "
                 "POST /api/ncprogramm/uebertragen {nr, maschine, index}, GET /api/ncprogramm?nr=…; Kommandozeile ncprogramm.py ablegen/ordner/uebertragen/zeigen/lesen. "
                 "ordner liest einen Netzordner nur (verschiebt nichts).")],
  status="Vorschlag", notiz="Oberfläche für die Rolle Programmierer noch offen (docs/NC-PROGRAMM-ABLAGE.md).")
for i in I_:
    if i["id"] == "Sys_hyperMILL":
        i["notiz"] = ("Werkzeuglisten: FINDUS liest sie beim Ablegen des Programms selbst aus den TOOL CALL-Sätzen (ncprogramm.py, 14.12.2026). "
                      "Wie die Listen heute nach WinTool kommen (von Hand oder über VF), ist zu bestätigen. Werkzeugdaten für hyperMILL nach WinTool: offen.")
for rid, titel, schwere in [
    ("DQ20", "NC-Programm ruft Werkzeug ohne gültige KPW-ID auf", "fehler"),
    ("DQ21", "NC-Programm ruft Werkzeuge über Platznummer oder Variable auf", "warnung"),
    ("DQ22", "Maschine fährt nicht den neuesten Programmstand", "hinweis"),
    ("DQ23", "Werkzeugliste aus dem NC-Programm weicht von WinTool ab", "hinweis"),
]:
    I("DQ_" + rid, "Datenqualitaetsregel", f"{rid} {titel}", [("schwere", schwere), ("zustaendig", R("Rolle_Programmierer"))], status="dokumentiert")
OFFEN += [
    "NC-Programme: Wo landen sie heute nach dem Postprozessor (WinTool-NC-Mappe oder Netzordner)? Davon hängt ab, welchen Ordner FINDUS liest.",
    "hyperMILL-Postprozessor: Kann er eine Werkzeugtabelle (Schnittzeit, Mindest-Ausspannlänge) als Begleitdatei ausgeben?",
    "NC-Programme: Speichert FINDUS die Dateien selbst (Programmverwaltung/DNC) oder bleibt ein Netzordner der Speicherort? Bewusst offen (Anwender 14.12.2026).",
    "Oberfläche für die Rolle Programmierer: Programmliste, Programmansicht mit Index je Maschine, Werkzeugkatalog, Magazinbelegung (Vorschlag in docs/NC-PROGRAMM-ABLAGE.md).",
]
OFFEN.append("TEMPORÄR Testphase (14.12.2026): Windows-Test-PC aktualisiert und importiert jede Minute (--takt 1, FINDUS_IMPORT_TAKT=1, FINDUS_IMPORT_RUHE=20). Vor dem Pilot auf 15 min bzw. live täglich 03:00 zurückstellen.")

# --- 14.12.2026: Testmaschinen Norderstedt
for _nr in ("7246", "7247", "7248"):
    I("M" + _nr, "Maschine", f"Maschine {_nr} (Testmaschine Norderstedt)", [("nummer", _nr)], status="dokumentiert",
      notiz="Seit 14.12.2026 zusätzlich zu Werk 2 in prodat_auftraege.sql und prodat_maschinen.sql (Fokus des Anwenders für Tests).")

# --- 14.12.2026: Rüstfotos, Hinweise und Vorrichtungen (Konzept docs/RUESTFOTOS.md), Kamera und QR-Scan in der App
C("Ruestfoto", "Rüstfoto", None, "findus",
  "Foto einer Rüstsituation (Aufspannung, Vorrichtung, Nullpunkt …), aufgenommen mit dem Handy beim Rüsten. Hängt an Artikel + Arbeitsgang "
  "(die Aufspannung ergibt sich aus dem AG), optional an der Maschine der Aufnahme und an einer Vorrichtung. Steht beim nächsten Auftrag mit demselben "
  "Artikel und AG unter „Rüsten“. Nummer F-000001 …; nie gelöscht, nur veraltet; ein Hauptfoto je Artikel + AG. FINDUS-Sammlung fotos, Bild als Datei im Foto-Ordner.",
  synonyme=["Foto", "Spannfoto"], verwechsle=["Ruestblatt"], status="bestätigt")
C("RuestHinweis", "Rüsthinweis", None, "findus",
  "Kurzer Text zu Artikel + AG oder Vorrichtung, mit oder ohne Foto (z. B. „Spanndruck 30 bar“). Gleiche Ablage wie das Rüstfoto, nur ohne Bilddatei.",
  synonyme=["Hinweis vom letzten Rüsten", "Notiz"], status="bestätigt")
C("FotoTag", "Foto-Tag", None, "findus",
  "Feste Schlagwortliste für Rüstfotos (erster Entwurf): Aufspannung, Vorrichtung, Spannmittel/Backen, Nullpunkt/Bezug, Anschlag/Ausrichtung, "
  "Werkzeugsituation, Achtung/Kollision, Messen/Prüfen, Fertigteil. Mehrere je Foto; dienen als Filter in der Rüstansicht.", status="Vorschlag")
C("Vorrichtung", "Vorrichtung", None, "findus",
  "Spannvorrichtung mit eigener Prodat-Artikelnummer, von FINDUS mitverfolgt wie eine Rüstkiste: steht auf einem Lagerort oder an einer Maschine, "
  "QR-Etikett FINDUS:VR:<Artikelnummer>, weitere Kennungen (RFID) möglich. Für welche Artikel/AG sie benutzt wird, ergibt sich aus den Rüstfotos. FINDUS-Sammlung vorrichtungen.",
  synonyme=["Spannvorrichtung", "VR"], verwechsle=["Ruestkiste"], status="bestätigt")
P("fotoZuArbeitsgang", "Foto zu Artikel + AG", "Ruestfoto", "Artikel", "obj", "fotos.artikel + fotos.ag; Bezug für das nächste Rüsten.", status="bestätigt")
P("fotoZuVorrichtung", "Foto zu Vorrichtung", "Ruestfoto", "Vorrichtung", "obj", "fotos.vorrichtung (optional).", status="bestätigt")
P("fotoAnMaschine", "aufgenommen an", "Ruestfoto", "Maschine", "obj", "fotos.m; Fotos derselben Maschine werden zuerst gezeigt.", status="bestätigt")
P("vorrichtungStehtAuf", "steht auf", "Vorrichtung", "Lagerort", "obj", "Vorrichtung.ort = Lagerort oder Maschine; Umlagern per Scan wie bei der Rüstkiste.", status="bestätigt")
P("vorrichtungFuer", "verwendet für", "Vorrichtung", "Artikel", "obj", "Vorrichtung.verwendung [{artikel, ag}], vom Server beim Ablegen eines Fotos mit Vorrichtung ergänzt.", status="bestätigt")
I("Regel_RuestfotoBezug", "Plausibilitaetspruefung", "Rüstfotos hängen an Artikel + Arbeitsgang",
  [("regel", "Ein Foto oder Hinweis braucht einen Artikel (mit AG) oder eine Vorrichtung. Beim Rüsten zeigt FINDUS alle aktiven Einträge zu Artikel + AG: "
             "Hauptfoto zuerst, dann Fotos derselben Maschine, dann andere Maschinen, jeweils neueste zuerst; veraltete nur aufgeklappt. "
             "Fotos werden nie gelöscht. Pflegen (Tags, Hinweis, Hauptfoto, veraltet) darf vorerst jeder Einrichter (und Admin); Aufnehmen jede buchende Rolle.")],
  status="bestätigt", notiz="Anwender 14.12.2026 (Pflege evtl. später restriktiver). Umgesetzt in fotos.py, server.py (/api/foto…), Ansichten ruesten/foto/fotobild; Tests tests/test_fotos.py.")
I("Regel_RuestfotoDatenschutz", "Plausibilitaetspruefung", "Rüstfotos ohne Personenbezug",
  [("regel", "Es wird nicht gespeichert, wer ein Foto aufgenommen oder geändert hat. Die App verkleinert das Foto (1600 px) und zeichnet es neu, der Server entfernt zusätzlich "
             "alle Metadaten (EXIF/GPS, XMP, ICC, Kommentare). Das Foto liegt auf dem Handy nur im Cache der App, nicht in der Galerie, und wird nach einem Tag gelöscht. "
             "Hinweis im Dialog: keine Personen fotografieren. Fotos zeigen Kundenteile: Sie bleiben im Haus, Claude sieht sie nicht.")],
  status="bestätigt", notiz="DSGVO/BDSG; Regeln 1.3 START.md.")
I("Regel_QRTypen", "Plausibilitaetspruefung", "QR-Codes tragen ihren Typ",
  [("regel", "FINDUS:RK:<Nr> Rüstkiste, FINDUS:ORT:<Code> Lagerort, FINDUS:MA:<KST> Maschine, FINDUS:VR:<Artikelnr> Vorrichtung. Gescannt mit der Kamera der App (ZXing, ohne Internet) "
             "oder einem Handscanner im Tastaturmodus. Je Ansicht landet der Code im passenden Feld (Umlagern: Was/Wohin, Foto: Vorrichtung); sonst öffnet er das Objekt.")],
  status="bestätigt", notiz="14.12.2026: QR-Scan in der Android-App umgesetzt (FindusApp.qr → window.findusQr).")
I("Etikett_Vorrichtung", "Dokument", "Etikett Vorrichtung (Avery L4776, auch L4773)",
  [("bedeutung", "QR FINDUS:VR:<Artikelnummer>, Kopf 'FINDUS · Vorrichtung', Artikelnummer groß, Fuß = Bezeichnung. Erzeugt von etiketten.py (art=vorrichtung).")],
  status="Vorschlag")
OFFEN += [
    "Rüstfotos: Tag-Liste nach den ersten Wochen prüfen (erster Entwurf 14.12.2026); Pflegerechte evtl. auf Meister/Programmierer einschränken.",
    "Vorrichtungen: Stammdaten (Artikelnummer, Bezeichnung) später aus Prodat importieren statt von Hand anlegen.",
    "Rüstfotos: Zeichnungsindex als Bezug ergänzen, sobald er im Prodat-Export der Aufträge steht.",
]

# --- 15.12.2026: Befund VF Drop, Maschinen-IPs per Skript
OFFEN += [
    "Befund VF Drop (docs/analysen/VF-DROP-BEFUND.md, 15.12.2026): Werkzeugname = KPW-ID (VF schreibt T = Platz, NAME = KPW); Werkzeugtabelle je Steuerung (TOOL.T 530, TOOL.CSV 640, WZ_Daten.MPF 840D) in FINDUS nachbauen; WinTool-Klassen und -Felder (FOCUS, ABSOLUTE, PROG) übernehmen; NC-Programme aus der WinTool-NC-Mappe (10 NC-Code / 11 Opt Code), Programmgruppe = Maschine.",
    "Maschinen-IPs per Skript (Anwender 15.12.2026): Der FINDUS-Server liest die IP-Adressen aller Maschinen selbst aus (Prodat-Kostenstellenparameter ohne Maske, ersatzweise VF-Konfiguration) und speichert sie nur in der FINDUS-DB bzw. lokal außerhalb des Repos; nie in Repo, Projektdateien oder Chat.",
]

# --- 15.12.2026: Einbau per Scan an der Maschine (Bereich 4/7)
C("Werkzeugtabellenzeile", "Werkzeugtabellenzeile (Übertragung)", None, "findus", "Zeile für die Werkzeugtabelle einer Steuerung, die FINDUS beim Ein- oder Ausbau anlegt: Name = KPW, T, Länge, Radius, Verschleiß DL/DR bzw. Freigabe beim Ausbau. Status vorbereitet → geschrieben (sobald LSV2/OPC UA angebunden sind). Sammlung uebertragungen, schreibt nur der Server.", status="Vorschlag")
I("Regel_EinbauScan", "Plausibilitaetspruefung", "Bereitstellen ist kein Einbau", [("regel", "Am Auftrag wird ein Werkzeug nur für eine Maschine bereitgestellt (Feld ziel: Maschine, T, ABK/AG); Ort, Einsatz und Werkzeugtabelle ändern sich dabei nicht. Eingebaut wird an der Maschine mit Chip + Maschinen-QR (Reihenfolge egal). FINDUS prüft: vorgesehene Maschine, offener Auftrag, Messung, Platz frei, gleiche KPW schon drin. Hinweise brauchen eine Bestätigung und werden im Journal festgehalten; ein belegter Platz sperrt. Erst dann beginnt der Einsatz und die Werkzeugtabellenzeile wird vorbereitet; beim Ausbau wird die Freigabe der Zeile vorbereitet.")], status="bestätigt", notiz="Anwender 15.12.2026 (Lücke: Einsatz begann schon beim Buchen im Werkzeugraum). server.py einbau(), /api/einbau, Ansicht 'Einbau an der Maschine', Tests tests/test_einbau.py.")
for i in I_:
    if i["id"] == "Entscheidung_Uebertragung":
        i["notiz"] += " 15.12.2026: Variante B umgesetzt bis einschließlich vorbereiteter Zeile (Regel_EinbauScan); das Schreiben selbst wartet auf LSV2/OPC UA."

# 15.12.2026 (2): Platz, Schwesterwerkzeug, Twin
I("Regel_Schwesterwerkzeug", "Plausibilitaetspruefung", "Schwesterwerkzeug nur nach Rückfrage", [("regel", "Ist dieselbe KPW an derselben Maschine im selben Magazin schon eingebaut, fragt FINDUS beim Einbau „Als Schwesterwerkzeug einbauen?“. Zweck: Ersatz bei Standzeitende oder angesprungener Bruchkontrolle. Bestätigt bekommt das Exemplar duplo (2, 3 …) und ersatz_fuer (Platz des ersten); die Zeile trägt DUPLO/ERSATZ_FUER (Heidenhain RT, Siemens Duplo).")], status="bestätigt", notiz="Anwender 15.12.2026. server.py einbau(), tests/test_einbau.py.")
I("Regel_MagazinTwin", "Plausibilitaetspruefung", "Zwei Revolver an EMCO Twin und Duoturn", [("regel", "An Maschinen mit zwei Revolvern (EMCO Twin 7072, EMCO Duoturn 7158 und 7159) wählt der Einrichter beim Einbau den Revolver (magazin 1/2). Platz-Belegung und Schwesterwerkzeug werden je Revolver geprüft; dieselbe KPW in beiden Revolvern ist kein Schwesterwerkzeug.")], status="bestätigt", notiz="Anwender 15.12.2026: Zwei-Revolver-Maschinen sind 7072 (Twin) sowie 7158 und 7159 (Duoturn) (index.html MAGAZINE). Bedarf je Kanal aus dem NC-Programm noch offen.")
# --- 15.12.2026: Ersatzanforderung (Bereich 4, berührt 9 und 16)
C("Ersatzanforderung", "Ersatzanforderung (Eilanforderung)", None, "findus", "Anforderung eines Ersatz-KPW für eine Maschine bei Bruch oder vorzeitigem Verschleiß (ersatz.py, Sammlung anforderungen, Nummer EA-00001, schreibt nur der Server). Felder: KPW, Maschine, Platz, Revolver, ABK/AG, Grund, Maschine steht, Standmenge, Notiz, Status (offen, in Arbeit, bereitgestellt, erledigt, storniert) mit Zeiten, Lösung (Exemplar oder neu bauen), Verlauf. Ohne Personenbezug. Grafana v_ersatzanforderung, v_ersatzanforderung_je_kpw (Migration 0007).")
I("Regel_Ersatzanforderung", "Plausibilitaetspruefung", "Ersatz anfordern und priorisiert abarbeiten", [("regel", "Einrichter oder Bediener fordern Ersatz per Chip (oder Maschine + KPW) an; Pflicht sind der Grund (Bruch, Schneidenausbruch, normaler Verschleiß, Kollision, Maßabweichung, Aufbauschneide, Sonstiges mit Notiz) und ob die Maschine steht. Je Maschine + KPW gibt es nur eine aktive Anforderung; eine zweite stuft nur auf „Maschine steht“ hoch. Der Werkzeugraum arbeitet nach Priorität ab: Maschine steht → zuerst, dann früheste Bedarfszeit (Auftragsbeginn), dann Eingang. Vorschlag: freies gemessenes Exemplar desselben KPW, sonst neu bauen. Bereitstellen setzt ziel am Exemplar; erledigt ist die Anforderung beim Einbau per Scan an der Maschine. In der Spätschicht darf der Einrichter selbst bereitstellen. Nach Bruch, Schneidenausbruch oder Kollision gilt für das beschädigte Exemplar Messpflicht (Regel_NeuEinmessen).")], status="Vorschlag", notiz="Anwender 15.12.2026: Ersatzanforderung bauen, priorisiert vom Werkzeugraum abzuarbeiten, langfristig als Push.")
I("Regel_PushErsatz", "Plausibilitaetspruefung", "Neue Ersatzanforderungen sofort melden", [("regel", "Jede neue (oder auf „Maschine steht“ hochgestufte) Ersatzanforderung erscheint beim Werkzeugraum und Meister sofort als Banner mit Vibration und Ton, auf der Startseite mit Anzahl und Alter der ältesten. Zusätzlich schickt der Server sie an einen Webhook (FINDUS_PUSH_URL, Teams-Workflow oder Power Automate). Geplant: Push auf das Handy auch bei geschlossener App.")], status="Vorschlag", notiz="ersatz.melden(); Hook window.FindusApp.melden für eine spätere Benachrichtigung der Android-App.")
I("Regel_WerkzeugraumFlow", "Plausibilitaetspruefung", "Werkzeugraum-Flow am Auftrag", [("regel", "Beim Bereitstellen wählt ein Kisten-QR die Rüstkiste; eine freie Kiste wird an Auftrag/AG gebunden und die ausgewählten Exemplare werden hineingebucht. Aus dem Auftrag heraus gebaute Exemplare bekommen sofort ziel (Maschine, ABK/AG) und als Lagerort die Rüstkiste des Auftrags, sonst Vorbereitungsregal 1. Auftragszeilen öffnen bei gebautem Exemplar den Werkzeugpass und markieren ungemessene.")], status="bestätigt", notiz="Regressionstest Werkzeugraum 15.12.2026, Punkte 3–5; Anwender: ja bitte. index.html buchen/book, neu/anlegen, auftrag.")

# --- 15.12.2026: Spannzyklen je Aufnahme (Lebensdauer, Wartungsintervalle)
P("aufbauten", "Aufbauten (Spannzyklen)", "Inventarposition", "xsd:integer", "dat",
  "Wie oft auf dieser Aufnahme ein Komplettwerkzeug aufgebaut wurde (Exemplar wird aktiv). Zählt der Server (aufnahmen.zyklen.aufbau).", status="bestätigt")
P("abbauten", "Abbauten", "Inventarposition", "xsd:integer", "dat",
  "Wie oft ein Komplettwerkzeug von dieser Aufnahme abgebaut wurde (zerlegt oder gelöscht). Bei Schrumpffuttern ist jeder Auf- und Abbau ein Erwärmungszyklus.", status="bestätigt")
P("wartung_alle", "Wartungsintervall [Aufbauten]", "Inventarposition", "xsd:integer", "dat",
  "Nach wie vielen Aufbauten seit der letzten Wartung die Aufnahme geprüft werden soll (Rundlauf, Spannkraft). Ab 90 % 'bald', ab 100 % 'fällig'.", status="Vorschlag")
I("Regel_Spannzyklen", "Plausibilitaetspruefung", "Auf- und Abbauten je Aufnahme zählen",
  [("regel", "Wird das Exemplar auf einer Aufnahme aktiv (Zusammenbau), zählt der Server einen Aufbau; wird es zerlegt oder gelöscht, einen Abbau. "
             "Änderungen am aufgebauten Werkzeug (Ort, Standzeit, Messwerte) zählen nicht. Zähler schreibt nur der Server; Altbestand wird beim ersten Ereignis aus den archivierten Montagen nachgezählt. "
             "'Wartung erfasst' setzt 'seit Wartung' auf 0 und protokolliert Stand und Notiz. Grafana: findus.v_aufnahme_zyklen (Migration 0006).")],
  status="bestätigt", notiz="Anforderung Anwender 15.12.2026: Schrumpfaufnahmen verlieren mit jedem Schrumpfzyklus Spannkraft und ggf. Rundheit. Umgesetzt server.py _zyklus_folgen, aufnahme_wartung; tests/test_aufnahme_zyklen.py.")
OFFEN += ["Wartungsintervalle je Art der Aufnahme festlegen (z. B. Schrumpffutter) und ob 'Wartung fällig' das Zusammenbauen sperrt oder nur warnt; Rundlauf/Spannkraft als Messwerte der Wartung erfassen?"]
I("Regel_Programmkopf", "Plausibilitaetspruefung", "Programmkopf mitlesen und gegen den Auftrag prüfen", [("regel", "Beim Ablegen eines NC-Programms liest FINDUS den Programmkopf (Kommentarzeilen ; SCHLÜSSEL: Wert vom Esprit-Postprozessor oder ; (SCHLÜSSEL)(Wert) plus ; Welche Maschine: … vom Heidenhain-Postprozessor der Fräsmaschinen): Artikelnummer, Zeichnungsnummer, Zeichnungsindex, Maschine, Spannung, Postprozessor, Datum und Kürzel des Programmierers (Autor; nur in der FINDUS-Datenbank im Haus, keine Auswertung über Personen). „-“ gilt als keine Angabe. Anderer Artikel oder Zeichnungsindex als im Auftrag mit derselben NC-Nummer = Fehler (Prüfbericht, DQ24). Die Maschine entscheidet die kinematische Gruppe (Regel_KinematischeGruppe, DQ25); nur wenn der Auftrag keine Gruppe trägt, wird die Kostenstelle aus dem Kopf verglichen (Warnung; mehrere Kostenstellen wie 7044/7046 passen alle). Der Einrichter sieht die Angaben im Auftrag. Ziel: Stehen alle Angaben in FINDUS beim Einrichter, kann der Kopf im NC-Programm entfallen.")], status="Vorschlag", notiz="Anwender 15.12.2026: umsetzen; Programmkopf kann langfristig wegfallen. Klammerformat ergänzt 16.12.2026 (echte Programme DMU 50 eVo und Hermle). Autor wird gespeichert: Entscheidung Anwender 16.12.2026 (vorher: nie). ncprogramm.kopf(), kopf_abgleich(), tests/test_ncprogramm.py.")
I("Quelle_STEPDMS", "Plausibilitaetspruefung", "3D-Modelle als STEP aus dem Prodat-DMS", [("regel", "3D-Daten der Artikel liegen als STEP-Dateien im DMS von Prodat; FINDUS muss sie nicht aus Esprit (Parasolid) erzeugen. Zeichnung und 3D-Viewer werden parallel entwickelt und später angebunden.")], status="Vorschlag", notiz="Anwender 15.12.2026. Stand der parallelen Entwicklung folgt.")
I("Regel_NCFuehrendFINDUS", "Plausibilitaetspruefung", "NC fertig = Programm in FINDUS abgelegt", [("regel", "Ob das NC-Programm eines Auftrags fertig ist, zeigt FINDUS am abgelegten Programmstand (Sammlung ncprogramme), weil nur dann sicher eine Werkzeugliste vorhanden ist. Der Prodat-Haken a2w_ncdone steht nur als Zusatz dabei (z. B. „in Prodat noch nicht als fertig gemeldet“).")], status="bestätigt", notiz="Entscheidung Anwender 15.12.2026. index.html ncText/ncDoc.")
I("Regel_AuftragsstandZaehlen", "Plausibilitaetspruefung", "Auftragsstand aus den Werkzeugen gezählt", [("regel", "Der Stand eines Auftrags wird aus seinen Werkzeugen gezählt: eingebaut, bereitgestellt, im Lager, zu bauen, dazu nicht gemessen. Anzeige: zu rüsten → in Vorbereitung (bereitgestellt/alle) → bereit zum Einbau → Einbau läuft (eingebaut/alle) → an Maschine; abgeschlossen setzt der Anwender.")], status="bestätigt", notiz="Regressionstest 15.12.2026, Punkt 8.")
I("Regel_ZollerNachBedarf", "Plausibilitaetspruefung", "Zoller-Liste nach Bedarf", [("regel", "„Warten auf Messung“ steht nach Dringlichkeit: zuerst bereitgestellte, aber ungemessene Exemplare (blockieren den Einbau), dann nach dem frühesten Termin eines offenen Auftrags, der das KPW braucht, zuletzt ohne Auftrag. Offene Messaufträge lassen sich zurückziehen (/api/zoller/zurueckziehen, Datei im Zoller-Ordner bleibt liegen); älter als ein Tag wird markiert.")], status="bestätigt", notiz="Regressionstest 15.12.2026, Punkte 6 und 9. Punkt 9 (Hinweis bleibt stehen) ließ sich nicht nachstellen: der Server löscht den Messauftrag am Exemplar bei der Messung, die Anzeige verschwindet sofort.")
I("Regel_AuftragsKontext", "Plausibilitaetspruefung", "Arbeitskontext Auftrag beim Zusammenbauen", [("regel", "Wer ein Werkzeug „für einen Auftrag“ zusammenbaut (Auftrag → fehlendes Werkzeug antippen), bleibt im Kontext dieses Auftrags, bis er zur Startseite oder in ein anderes Menü geht. Ein neuer Chip (Scan oder „Neuen Chip initialisieren“) bekommt KPW und passende Aufnahme vorgewählt, das fertige Werkzeug wird für den Auftrag bereitgestellt, und der Werkzeugpass sowie die Chip-Scan-Seite schlagen „Weiter: nächstes Werkzeug des Auftrags“ vor, bis alle vorhanden sind. Ohne Kontext bleibt alles wie vorher. Ist am Server kein Zoller eingerichtet (FINDUS_ZOLLER_AUS), zeigt „Am Zoller einmessen“ das an, statt zu fehlen.")], status="bestätigt", notiz="Befund Anwender 18.12.2026 am Test-PC im Browser; Browser-Test tests/test_e2e_auftragskontext.py.")

# --- 16.12.2026: Automatische Prüfung ausgebaut (Bereich 2, berührt 3, 4, 7, 15)
I("DQ_DQ26", "Datenqualitaetsregel", "DQ26 Platz an einer Maschine doppelt belegt",
  [("schwere", "fehler"), ("zustaendig", R("Rolle_Werkzeugraum"))], status="dokumentiert")
I("Regel_PlatzEindeutig", "Plausibilitaetspruefung", "Ein Platz je Maschine und Magazin",
  [("regel", "Ein Platz (T) an einer Maschine ist je Magazin höchstens einmal belegt. server.py prüft das bei jedem Schreiben eines "
             "Exemplars (verständliche Meldung), die Datenbank sichert es zusätzlich mit dem eindeutigen Index exemplar_platz_eindeutig "
             "(Migration 0008, auch SQLite). Ausgenommen ist Altbestand aus dem Import; doppelte Plätze dort meldet DQ26. Der Browser darf "
             "über /api/write kein Exemplar auf eine Maschine buchen – auch „Ausbau direkt auf andere Maschine“ läuft durch /api/einbau.")],
  status="bestätigt", notiz="Regressionstest Einrichter 15.12.2026, Befund 2. Umgesetzt 16.12.2026, Tests tests/test_regression_befunde.py, tests/test_e2e_einrichter.py.")
I("Regel_Altbestand", "Plausibilitaetspruefung", "Import an Maschinen ist Altbestand",
  [("regel", "Ein Import (wer = import bzw. import:<quelle>) legt Werkzeuge an Maschinen als Altbestand an (Exemplar.altbestand = true): "
             "der Einsatz wird geöffnet und gekennzeichnet, die Zeile für die Werkzeugtabelle bekommt Status „altbestand“ und wird nie in "
             "die Steuerung geschrieben. Der erste normale Aus- oder Einbau hebt das Kennzeichen auf. Grafana: findus.v_uebertragung.")],
  status="Vorschlag", notiz="Regressionstest Einrichter 15.12.2026, Befund 6. Umgesetzt 16.12.2026. Zu bestätigen: Einsätze aus dem Import im Controlling herausfiltern?")
I("Regel_BefundWirdTest", "Plausibilitaetspruefung", "Jeder Befund wird ein Test",
  [("regel", "Jeder Befund aus einem Regressionstest oder Betrieb wird als automatischer Test festgeschrieben (tests/), bevor oder während er "
             "behoben wird. Kein Fix ohne Test. Die automatische Prüfung läuft bei jedem Push; ist sie rot, wird nichts nach main übernommen.")],
  status="Vorschlag", notiz="Entwicklungsstandard, Bereich 2 (16.12.2026). Erste Befunde: tests/test_regression_befunde.py.")
I("Pruefung_Automatisch", "Plausibilitaetspruefung", "Automatische Prüfung bei jedem Push",
  [("regel", "GitHub Actions (.github/workflows/pruefen.yml): Python übersetzbar, JSON gültig, Ontologie/Schaubild/Hilfe aktuell, Datenschutz "
             "(datenschutz.py: IP/MAC, Personenfelder, Zugangsdaten), alle Tests mit SQLite und mit PostgreSQL (FINDUS_TEST_PG), Selbsttest gegen "
             "PostgreSQL, Migrationen leer zweimal, Migrationen mit Daten vom Stand main (db/upgrade_pruefen.py, alle Grafana-Sichten abgefragt), "
             "Oberfläche im Browser (Playwright, Rolle Einrichter, 412 px), Tests mit Zufallseingaben (hypothesis), Beispieldateien gegen Sollstand "
             "(tests/beispiele/), Android-App bauen.")],
  status="bestätigt", notiz="Ausgebaut 16.12.2026. Die PostgreSQL-Tests fanden sofort einen Fehler: jsonb kam als dict, Ausbau schloss unter PostgreSQL keinen Einsatz (DB.lade kopiert jetzt).")
I("Pruefung_Nachtlauf", "Plausibilitaetspruefung", "Nächtliche Prüfung mit echten Daten im Haus",
  [("regel", "nachtlauf.py, Aufgabe FINDUS\\Nachtlauf (Standard 03:40, FINDUS_NACHTLAUF_UM): Probe-Import der neuesten Lieferungen (schreibt nichts), "
             "Datenqualität mit Vergleich zur Vornacht (Alarm ab +20 % und +10 Befunden oder neuer Fehler-Regel), Selbsttest gegen findus_test, "
             "Datenschutz-Prüfung des Repos mit der Sperrliste FINDUS_SPERRLISTE (nur auf dem PC). Bericht <Daten>\\nachtlauf\\, Alarm an FINDUS_NACHT_URL.")],
  status="Vorschlag", notiz="16.12.2026. Echte Daten verlassen das Haus nicht; deshalb läuft dieser Teil nicht auf GitHub.")
OFFEN += [
    "Beispieldateien: je Format ein bis zwei anonymisierte echte Dateien nach tests/beispiele/ (Heidenhain .H, Siemens .MPF, Zoller Hyperion/Venturion, Werkzeugtabellen aus „VF Drop“).",
    "Nachtlauf: Sperrliste (Personen, Kunden, Artikelbezeichnungen) auf dem Test-PC anlegen und FINDUS_SPERRLISTE / FINDUS_NACHT_URL setzen.",
    "Controlling: Einsätze aus dem Import (altbestand) in v_einsatz herausfiltern?",
]

# =================================================================== 17.12.2026: Zoller-Test am Hyperion 500 (KST 7229)
for i in I_:
    if i["id"] == "SS_ZollerAustausch":
        i["notiz"] = ("Einfachster Weg für FINDUS ohne VF. Ordner am Hyperion (17.12.2026): SollDaten (Pilot holt neue Einrichteblätter ab "
                      "und entfernt sie), IstDatenProduktiv (VF verschiebt nach Archive/Error), IstDatenTest (seit 2021 ungenutzt), Etikettdateien. "
                      "Einen Ordner SollDatenTest gibt es nicht. Der Rückweg hängt an der Maschine in Pilot (Postprozessor + Kommunikation), nicht am Ordner.")
    if i["id"] == "Sys_Zoller":
        i["notiz"] = ("Die Übertragung an die Maschine übernimmt FINDUS, nicht der Zoller. Am Hyperion geprüft (17.12.2026): TFK1 (Chip-UID) und TFK3 "
                      "kommen zurück, LongComment kommt als Auftrag-GUID zurück, Pilot legt einen unbekannten Werkzeugdatensatz selbst an.")
    if i["id"] == "ZF_LongComment":
        i["props"] = [("zollerFeld", "LongComment"), ("bedeutung", "Freitext im Einrichteblatt; kommt in den Ist-Daten als KopfDaten/Auftrag@GUID zurück. "
                      "VF schreibt seine Auftragsnummer hinein, FINDUS die Messauftragsnummer (9xxxxxxx).")]
        i["status"] = "bestätigt"
    if i["id"] == "Zoller_VF_Format":
        i["notiz"] = ("Geprüft an echten Dateien KST 7229 Zoller-Hyp-1 und KST 7202 Zoller-Vent-1, 11.12.2026; Rundweg mit FINDUS-Einrichteblatt "
                      "90000001 am Hyperion 17.12.2026: GUID = LongComment, TFK1/TFK3 zurückgespiegelt, CES = Schneidenform (Pflicht), "
                      "leere TFK-Felder kommen als 'Leer', HostName leer bei Ausgabe über eine Testmaschine.")
I("Zoller_Pilot_Maschine", "Datenschnittstelle", "Pilot-Maschine = Ziel der Ist-Daten",
  [("bedeutung", "In Pilot bestimmt die gewählte Maschine (Datenausgabe) Postprozessor und Kommunikation der Ist-Daten. Hyperion 7229: "
                 "'ValueFacturing' (Postprozessor ValueFacturing XML, Kommunikation ValueFacturing → IstDatenProduktiv), Testmaschinen M-2009/M-2010 "
                 "(Kommunikation Lokale Festplatte; M-2010 seit 17.12.2026 mit Postprozessor ValueFacturing XML für Tests ohne VF), M-001 Hermle C 20 U.")],
  status="bestätigt", notiz="Für den Pilot eine eigene Maschine 'FINDUS' mit Ausgabe in den Freigabeordner anlegen, den server.py liest (--zoller-ein).")
I("Regel_ZollerSchneidenform", "Plausibilitaetspruefung", "Messauftrag nur mit Schneidenform",
  [("regel", "Ohne Schneidenform (CES, = WinTool-Fokus, z. B. 21 = Durchmesser + Länge) startet das Messprogramm am Zoller nicht. FINDUS schreibt "
             "keinen Messauftrag für ein KPW ohne Fokus in der Messvorgabe, sondern meldet es (Ersatz nur über FINDUS_ZOLLER_SCHNEIDENFORM).")],
  status="bestätigt", notiz="Test am Hyperion 17.12.2026; server.zoller_messauftrag.")
I("Zoller_Adapter_7229", "Datenschnittstelle", "Spindeladapter am Hyperion 500 (KST 7229)",
  [("bedeutung", "1 HSK63, 2 BBT30, 10 HSK63, 11 BMT55, 12 BBT30, 13 BMT55 85 mm, 14 BMT55 100 mm, 20 VDI-D25, 60 VDI-30. "
                 "FINDUS wählt den Adapter aus der Aufnahme des KPW (WinTool-Maschinentyp, z. B. '01 HSK-A-063' → HSK63 → 1), "
                 "abweichend über FINDUS_ZOLLER_ADAPTER (auch je Zoller).")],
  status="Vorschlag", notiz="Liste vom Anwender 17.12.2026. Offen: Unterschied 1/10 und 2/12, Wahl zwischen 11/13/14; Feldname AdapterId an einer VF-Soll-Datei bestätigen.")
OFFEN[:] = [o for o in OFFEN if not o.startswith("Zoller: spiegelt der Zoller ValueFacturingTFK1")
            and not o.startswith("Zoller-Werkzeugdatensätze (Messschritte, AdapterId)")]
OFFEN += [
    "Zoller: Feldname und Wert des Adapters in der Soll-Datei an einer VF-Datei bestätigen (VF-Einrichteblatt mit KPW 10165 erzeugen lassen).",
    "Zoller-Adapter: Unterschied zwischen 1 und 10 (HSK63) bzw. 2 und 12 (BBT30); wann 11, 13 oder 14 (BMT55)?",
    "Zoller: Zielordner der Kommunikation 'Lokale Festplatte' finden; für den Pilot eine Pilot-Maschine 'FINDUS' mit Ausgabe in einen Freigabeordner anlegen.",
]


# ======================================================================================================================
# Datenbank: Konvention für Feldnamen und Feldverzeichnis (17.12.2026, Bereich 2/3)
# ----------------------------------------------------------------------------------------------------------------------
# Einzige Quelle für die Namen aller Spalten (Tabellen, Sichten) und Felder (Dokumente) der FINDUS-Datenbank.
# Die automatische Prüfung (db/feldnamen.py, tests/test_feldnamen.py) vergleicht die echte Datenbank damit:
#   - jede Spalte jeder Tabelle und Sicht im Schema findus steht in TABELLEN/SICHTEN und in FELDER, mit passendem Typ;
#   - jeder Name folgt FELD_REGELN, jedes Wort steht im WORTSCHATZ oder im FELD_GLOSSAR;
#   - jedes Feld, das ein Test in ein Dokument schreibt, steht in DOKUMENTFELDER (neue Felder: gleich nach der Konvention).
# Neuer Name: Wort in den WORTSCHATZ (wenn neu), Eintrag in FELDER (Typ, Einheit, Bedeutung), dann Tabelle/Sicht/Sammlung.
# Gleicher Name heißt überall dasselbe und hat denselben Typ – ein Begriff, ein Name.

FELD_REGELN = [
    ("FN01", "Kleinbuchstaben, Ziffern und Unterstrich (snake_case), beginnt mit einem Buchstaben, höchstens 40 Zeichen; ä/ö/ü/ß als ae/oe/ue/ss."),
    ("FN02", "Deutsch. Jedes Wort steht im WORTSCHATZ; Abkürzungen nur aus dem FELD_GLOSSAR (kpw, abk, ag, kst, nc, uid, Einheiten)."),
    ("FN03", "Ein Begriff, ein Name: Jeder Name steht einmal in FELDER mit Typ, Einheit und Bedeutung und heißt in jeder Tabelle, Sicht und Sammlung dasselbe."),
    ("FN04", "Zeitpunkte enden auf _am (Tabellen: ISO-8601-Text in UTC, Sichten: timestamptz), Unix-Sekunden auf _unix, Zeitspannen (interval) auf _dauer."),
    ("FN05", "Ja/Nein-Felder beginnen mit ist_ oder hat_."),
    ("FN06", "Mengen mit Einheit enden auf die Einheit: _mm, _min, _h, _s, _eur, _prozent, _stueck, _px, _byte, _grad. „min“ heißt immer Minuten; Grenzen heißen _untergrenze/_obergrenze."),
    ("FN07", "Zählungen beginnen mit anzahl_, Mittelwerte mit mittel_, Summen mit summe_."),
    ("FN08", "id und nr nur als Schlüssel der eigenen Tabelle; als Verweis <gegenstand>_id bzw. <gegenstand>_nr (dokument_id, importlauf_nr, kpw_nr, maschine_nr). Sichten haben kein nacktes id/nr."),
    ("FN09", "Tabellen heißen in der Einzahl (befund, importlauf), Sichten v_<gegenstand>[_je_<gegenstand>], Dokument-Sammlungen in der Mehrzahl."),
    ("FN10", "Fremdformate behalten die Namen des fremden Systems und stehen gesammelt in einem Feld, das nach dem System heißt (lagerbelege.prodat, uebertragungen.zeile). Systemfelder beginnen mit _ (_herkunft)."),
    ("FN11", "Umbenennen ist eine Umbau-Migration (…_umbau_….sql): Beim Rückfall spielt das Aktualisieren die Sicherung von vor der Migration zurück."),
]

FELD_GLOSSAR = {
    'abk': 'Arbeitsbegleitkarte (Fertigungsauftrag in Prodat)',
    'ag': 'Arbeitsgang',
    'kst': 'Kostenstelle (Prodat)',
    'kpw': 'Komplettwerkzeug (nie KW)',
    'nc': 'Numerical Control: NC-Programm',
    'uid': 'UID des NFC-Chips',
    'id': 'Schlüssel (Text)',
    'nr': 'Nummer',
    'cam': 'CAM-System',
    'eur': 'Euro',
    'mm': 'Millimeter',
    'min': 'Minuten (nie Minimum)',
    'h': 'Stunden',
    's': 'Sekunden',
    'px': 'Bildpunkte',
    'unix': 'Unix-Zeit in Sekunden',
    'byte': 'Byte',
    'grad': 'Winkelgrad',
    'prozent': 'Prozent',
    'v': 'Sicht (Präfix vor dem Namen einer Sicht)',
}

WORTSCHATZ = [
    'abbau', 'abbauten', 'abgeglichen', 'abgelegt', 'abgelehnt', 'adapter', 'aeltester', 'aenderungsart',
    'aktiv', 'aktueller', 'alle', 'altbestand', 'alter', 'am', 'anforderung', 'anforderungen', 'angefordert',
    'angelegt', 'anwahlwert', 'anzahl', 'artikel', 'aufbau', 'aufbauten', 'aufgenommen', 'aufnahme',
    'aufnahmen', 'aufspannung', 'auftrag', 'aus', 'ausgebaut', 'auskraglaenge', 'ausschuss', 'basis',
    'bauform', 'bauteile', 'bedarf', 'befund', 'befunde', 'beginn', 'beleg', 'benutzer', 'benutzt',
    'bereich', 'bereit', 'beschaedigt', 'bestand', 'bestell', 'bevorzugt', 'bewegt', 'bezeichnung', 'bis',
    'breite', 'da', 'datei', 'daten', 'dauer', 'dokument', 'duplo', 'durch', 'durchmesser', 'effektivzeit',
    'eingebaut', 'eingegangen', 'eingespielt', 'einsaetze', 'einsatz', 'eltern', 'ende', 'entfallen',
    'erfasst', 'ergebnis', 'erkannt', 'erledigt', 'ersatz', 'ersatzanforderung', 'ersetzt', 'erstellt',
    'erstmals', 'faellig', 'felder', 'fertig', 'fokus', 'fuer', 'geaendert', 'gebucht', 'gebunden',
    'geloescht', 'gemessen', 'geometrie', 'geraet', 'gesendet', 'gesperrt', 'gewartet', 'groesse', 'grund',
    'gruppe', 'gueltig', 'haenel', 'hash', 'hat', 'hauptfoto', 'herkunft', 'hersteller', 'hoechste', 'hoehe',
    'import', 'importaenderung', 'importlauf', 'index', 'inhalt', 'inventar', 'ist', 'je', 'kennungen',
    'kinematik', 'klasse', 'komponente', 'komponenten', 'kosten', 'kuehlung', 'kuerzel', 'kunden',
    'kurzname', 'laenge', 'laengenkorrektur', 'lagerort', 'lauf', 'letzte', 'letzter', 'lieferant', 'liste',
    'loesung', 'loesungsart', 'magazin', 'maschine', 'maschinen', 'meldung', 'meldungsart', 'menge',
    'messauftrag', 'messpflicht', 'messprogramm', 'messpunkt', 'messstatus', 'messvorgaben', 'messwerte',
    'mit', 'mittel', 'nachgezaehlt', 'nachschliff', 'name', 'neu', 'notiz', 'obergrenze', 'oder', 'offen',
    'ohne', 'ort', 'ortsart', 'passwort', 'phase', 'platz', 'position', 'positionen', 'postprozessor',
    'preis', 'prioritaet', 'prodat', 'programmierer', 'programmkopf', 'pruefsumme', 'push', 'quelle',
    'radius', 'radiuskorrektur', 'regel', 'reststandzeit', 'richtung', 'roh', 'rolle', 'rueckmeldung',
    'rueckmeldungen', 'ruesten', 'sammlung', 'schema', 'schlagworte', 'schneide', 'schwere', 'seit',
    'initialisiert', 'sitzung', 'soll', 'sorte', 'staende', 'stand', 'standardwerkzeug', 'standmenge', 'standort',
    'spitzenwinkel', 'gewindeanschnitt', 'standzeit', 'status', 'steuerung', 'stichwort', 'stillstand', 'storniert', 'stueck', 'summe', 'systeme',
    'teilename', 'text', 'token', 'traeger', 'typ', 'uebernommen', 'uebertragung', 'untergrenze',
    'unveraendert', 'veraltet', 'verbrauch', 'verlauf', 'verschleiss', 'verschlissen', 'version',
    'verwendung', 'vorgang', 'vorrichtung', 'vorschau', 'waermezyklen', 'wartung', 'wartungen', 'werkzeuge',
    'werkzeugkosten', 'wert', 'wieder', 'winkel1', 'winkel2', 'wintool', 'zaehler', 'zaehne', 'zeichnung',
    'zeichnungsindex', 'zeile', 'zeiten', 'zerlegt', 'ziel', 'zoller', 'zuletzt', 'zusammengebaut',
    'zustand', 'zyklen',
]

FELDER = {
    'id': ('text', '', 'Schlüssel des Datensatzes in seiner eigenen Tabelle oder Sammlung (nur dort; als Verweis heißt er <gegenstand>_id)'),
    'nr': ('ganzzahl', '', 'Laufende Nummer des Datensatzes in seiner eigenen Tabelle (nur dort; als Verweis heißt sie <gegenstand>_nr)'),
    'sammlung': ('text', '', 'Name der Dokument-Sammlung (exemplare, auftraege …)'),
    'daten': ('json', '', 'Inhalt eines Dokuments als JSON'),
    'version': ('ganzzahl', '', 'Versionszähler eines Dokuments, steigt mit jeder Änderung (Konfliktprüfung)'),
    'dokument_id': ('text', '', 'Verweis auf ein Dokument (zusammen mit sammlung)'),
    'ist_geloescht': ('wahr', '', 'Datensatz ist gelöscht (bleibt für den Abgleich der Geräte stehen)'),
    'geaendert_am': ('zeitpunkt', '', 'Letzte Änderung des Datensatzes'),
    'angelegt_am': ('zeitpunkt', '', 'Anlage des Datensatzes'),
    'erfasst_am': ('zeitpunkt', '', 'Zeitpunkt, zu dem ein Eintrag (Buchung, Verlauf, Beleg) erfasst wurde'),
    'name': ('text', '', 'Name des Gegenstands der Tabelle (Zähler, Benutzer, Ort, Migration …)'),
    'wert': ('ganzzahl', '', 'Stand eines Zählers'),
    '_herkunft': ('objekt', '', 'Systemfeld: woher ein importierter Datensatz stammt (Quelle, Importlauf, Prüfsumme)'),
    'abgeglichen_am': ('zeitpunkt', '', 'Letzter Importabgleich, der den Datensatz geliefert hat'),
    'entfallen_am': ('zeitpunkt', '', 'Seit wann der Datensatz in der Quelle fehlt (nicht gelöscht, nur markiert)'),
    'entfallen_importlauf_nr': ('ganzzahl', '', 'Importlauf, in dem der Datensatz zuerst fehlte'),
    'importlauf_nr': ('ganzzahl', '', 'Verweis auf einen Importlauf'),
    'pruefsumme': ('text', '', 'Prüfsumme eines Inhalts (Datei, Datensatz, Migration)'),
    'quelle': ('text', '', 'Herkunft eines Werts oder Datensatzes (prodat, wintool, zoller, hand …)'),
    'eingespielt_am': ('zeitpunkt', '', 'Zeitpunkt, zu dem eine Migration eingespielt wurde'),
    'kuerzel': ('text', '', 'Anmeldekürzel eines Benutzers (eigene Tabelle benutzer)'),
    'benutzer_kuerzel': ('text', '', 'Verweis auf einen Benutzer über sein Anmeldekürzel'),
    'rolle': ('text', '', 'Fachrolle(n) eines Benutzers, kommagetrennt'),
    'passwort_hash': ('text', '', 'Passwort als gesalzener Hash, nie im Klartext'),
    'ist_aktiv': ('wahr', '', 'Datensatz ist in Gebrauch (Benutzer nicht gesperrt, Werkzeug nicht zerlegt, Aufnahme nicht ausgemustert)'),
    'token': ('text', '', 'Sitzungsschlüssel nach der Anmeldung'),
    'gueltig_bis_unix': ('unix', 's', 'Ablauf einer Sitzung in Unix-Sekunden'),
    'datei': ('text', '', 'Dateiname (ohne Ordner, wo nicht anders gesagt)'),
    'beginn_am': ('zeitpunkt', '', 'Beginn (Importlauf, Einsatz, Rückmeldung, geplanter Auftragsbeginn)'),
    'ende_am': ('zeitpunkt', '', 'Ende (Importlauf, Einsatz, Rückmeldung, geplantes Auftragsende)'),
    'status': ('text', '', 'Bearbeitungsstand des Datensatzes; erlaubte Werte je Tabelle in der Ontologie'),
    'meldung': ('text', '', 'Meldung eines Laufs für Menschen'),
    'anzahl_neu': ('ganzzahl', '', 'Anzahl neuer Datensätze in einem Importlauf'),
    'anzahl_geaendert': ('ganzzahl', '', 'Anzahl geänderter Datensätze in einem Importlauf'),
    'anzahl_unveraendert': ('ganzzahl', '', 'Anzahl unveränderter Datensätze in einem Importlauf'),
    'anzahl_entfallen': ('ganzzahl', '', 'Anzahl Datensätze, die in der Quelle fehlen'),
    'anzahl_wieder_da': ('ganzzahl', '', 'Anzahl Datensätze, die nach dem Fehlen wieder geliefert wurden'),
    'anzahl_abgelehnt': ('ganzzahl', '', 'Anzahl abgelehnter Datensätze in einem Importlauf'),
    'aenderungsart': ('text', '', 'Art einer Änderung im Importlauf: neu, geaendert, entfallen, wieder_da'),
    'felder': ('json', '', 'Geänderte Felder mit altem und neuem Wert'),
    'regel': ('text', '', 'Kennung einer Datenqualitätsregel (DQ01 …)'),
    'schwere': ('text', '', 'Schwere eines Befunds: fehler, warnung, hinweis'),
    'text': ('text', '', 'Beschreibung für Menschen'),
    'erstmals_am': ('zeitpunkt', '', 'Erstes Auftreten eines Befunds'),
    'zuletzt_am': ('zeitpunkt', '', 'Letztes Auftreten bzw. letzter Vorgang'),
    'erledigt_am': ('zeitpunkt', '', 'Erledigung (Befund, Messauftrag, Ersatzanforderung)'),
    'eingegangen_am': ('zeitpunkt', '', 'Eingang einer Lieferung (Zoller-Datei, REST-Aufruf)'),
    'inhalt': ('text', '', 'Unveränderter Inhalt einer Lieferung'),
    'ergebnis': ('text', '', 'Ergebnis der Verarbeitung für Menschen'),
    'geaendert_unix': ('unix', 's', 'Änderungszeit einer Datei in Unix-Sekunden'),
    'offen_dauer': ('dauer', '', 'Wie lange ein Befund schon offen ist'),
    'aeltester_befund_am': ('zeitpunkt', '', 'Erstes Auftreten des ältesten offenen Befunds'),
    'anzahl_offen': ('ganzzahl', '', 'Anzahl offener Befunde'),
    'letzter_lauf_am': ('zeitpunkt', '', 'Ende des letzten erfolgreichen Importlaufs'),
    'alter_dauer': ('dauer', '', 'Alter der Daten seit dem letzten erfolgreichen Importlauf'),
    'abk': ('text', '', 'Arbeitsbegleitkarte (Fertigungsauftrag in Prodat)'),
    'ag': ('text', '', 'Arbeitsgang innerhalb der ABK'),
    'kst': ('text', '', 'Prodat-Kostenstelle, auf die gebucht wird (bei Maschinen = Maschinennummer)'),
    'maschine_nr': ('text', '', 'Maschine, angegeben mit ihrer Kostenstellen-Nummer (z. B. 7044)'),
    'maschine_name': ('text', '', 'Bezeichnung der Maschine aus Prodat'),
    'maschine_text': ('text', '', 'Maschinenangabe, wie sie im NC-Programm steht'),
    'maschinen': ('liste', '', 'Mehrere Maschinennummern'),
    'bereich': ('text', '', 'Fertigungsbereich (z. B. Werk 2)'),
    'artikel_nr': ('text', '', 'Artikelnummer (Prodat ak_nr); nie die Bezeichnung'),
    'artikel_text': ('text', '', 'Kurzer Artikeltext zur Anzeige, ohne Artikelbezeichnung (Regel 1.3)'),
    'menge': ('zahl', '', 'Menge in der Einheit des Artikels bzw. Auftragsmenge'),
    'stueck': ('zahl', 'stueck', 'Gefertigte Gutteile'),
    'ausschuss_stueck': ('zahl', 'stueck', 'Ausschussteile'),
    'phase': ('text', '', 'Stand eines Auftrags im Rüstablauf (FINDUS führt)'),
    'prioritaet': ('ganzzahl', '', 'Priorität (1 = höchste)'),
    'nc_nr': ('text', '', 'Nummer eines NC-Programms (zwei Buchstaben = kinematische Gruppe, dann Ziffern)'),
    'ist_nc_fertig': ('wahr', '', 'NC-Programm ist laut Prodat fertig'),
    'programmierer_kuerzel': ('text', '', 'Kürzel des Programmierers (Entscheidung 16.12.2026: „Programmiert von“)'),
    'kinematik_gruppe': ('text', '', 'Kinematische Gruppe von Maschinen, auf denen ein NC-Programm 1:1 läuft (AA, AE …)'),
    'zeichnungsindex': ('text', '', 'Index der Zeichnung'),
    'zeichnung_nr': ('text', '', 'Zeichnungsnummer'),
    'kunden_nr': ('text', '', 'Kundennummer (nie der Kundenname)'),
    'werkzeuge': ('liste', '', 'Werkzeuge eines Auftrags bzw. NC-Programms'),
    'rueckmeldung_id': ('text', '', 'Kennung einer Prodat-Rückmeldung'),
    'ist_ruesten': ('wahr', '', 'Rückmeldung betrifft das Rüsten, nicht die Fertigung'),
    'ist_ag_fertig': ('wahr', '', 'Arbeitsgang ist fertig gemeldet'),
    'effektivzeit_h': ('zahl', 'h', 'Gebuchte Effektivzeit'),
    'kpw_nr': ('text', '', 'Nummer eines Komplettwerkzeugs (KPW)'),
    'kpw_nr_liste': ('liste', '', 'Mehrere KPW-Nummern'),
    'uid': ('text', '', 'UID des NFC-Chips; der Chip ist fest an der Aufnahme'),
    'uid_ersetzt': ('text', '', 'UID des Werkzeugs, das ersetzt werden soll'),
    'bezeichnung': ('text', '', 'Bezeichnung des Gegenstands (Werkzeug, Aufnahme, Vorrichtung …), nie eine Artikelbezeichnung von Kundenteilen'),
    'typ': ('text', '', 'Bauart des Gegenstands der Tabelle (Aufnahme-, Komponenten-, Buchungstyp)'),
    'ort': ('text', '', 'Aktueller Ort: Maschinennummer, Lagerort oder Rüstkiste'),
    'ortsart': ('text', '', 'Art eines Lagerorts: bereich, regal, fach'),
    'eltern_id': ('text', '', 'Übergeordneter Lagerort'),
    'lagerort': ('text', '', 'Lagerplatz als Text (z. B. Hänel-Tableau und Fach)'),
    'standort': ('text', '', 'Werk/Standort (HU = Henstedt-Ulzburg)'),
    'platz': ('text', '', 'Platz im Werkzeugmagazin der Maschine (T-Nummer)'),
    'magazin': ('text', '', 'Magazin bzw. Revolver der Maschine (1, 2)'),
    'duplo_nr': ('text', '', 'Nummer des Schwesterwerkzeugs (Heidenhain DUPLO)'),
    'ersatz_fuer_platz': ('text', '', 'Platz des Werkzeugs, das ein Schwesterwerkzeug ersetzt'),
    'einsatz_id': ('text', '', 'Verweis auf den offenen Einsatz an einer Maschine'),
    'ziel': ('text', '', 'Wohin ein Werkzeug soll bzw. ging (Maschine mit Auftrag, Lager, zerlegt)'),
    'zustand': ('text', '', 'Zustand beim Ausbau: in_ordnung, verschlissen, beschaedigt'),
    'messstatus': ('text', '', 'Messstand des Werkzeugs: offen, gemessen'),
    'messwerte': ('liste', '', 'Messwerte des Werkzeugs (Zoller, Hand, Ausbau)'),
    'gemessen_am': ('zeitpunkt', '', 'Zeitpunkt der Messung'),
    'laenge_mm': ('zahl', 'mm', 'Länge (Z)'),
    'laenge_untergrenze_mm': ('zahl', 'mm', 'Untere Toleranzgrenze der Länge'),
    'laenge_obergrenze_mm': ('zahl', 'mm', 'Obere Toleranzgrenze der Länge'),
    'durchmesser_mm': ('zahl', 'mm', 'Durchmesser (X als Ø)'),
    'durchmesser_untergrenze_mm': ('zahl', 'mm', 'Untere Toleranzgrenze des Durchmessers'),
    'durchmesser_obergrenze_mm': ('zahl', 'mm', 'Obere Toleranzgrenze des Durchmessers'),
    'radius_mm': ('zahl', 'mm', 'Schneidenradius'),
    'spitzenwinkel_grad': ('zahl', 'grad', 'Spitzenwinkel (WinTool CARC), für den Zoller-Prüfschritt beim Bohrer'),
    'gewindeanschnitt_mm': ('zahl', 'mm', 'Länge des Gewindeanschnitts (WinTool-Komponente ZNOSE), für den Zoller-Prüfschritt beim Gewindebohrer'),
    'radius_untergrenze_mm': ('zahl', 'mm', 'Untere Toleranzgrenze des Radius'),
    'radius_obergrenze_mm': ('zahl', 'mm', 'Obere Toleranzgrenze des Radius'),
    'winkel1_grad': ('zahl', 'grad', 'Winkel 1 der Schneide'),
    'winkel2_grad': ('zahl', 'grad', 'Winkel 2 der Schneide'),
    'verschleiss_laenge_mm': ('zahl', 'mm', 'Verschleiß in der Länge (DL)'),
    'verschleiss_radius_mm': ('zahl', 'mm', 'Verschleiß im Radius (DR)'),
    'auskraglaenge_mm': ('zahl', 'mm', 'Auskraglänge des Werkzeugs'),
    'reststandzeit_prozent': ('zahl', 'prozent', 'Reststandzeit des Werkzeugs'),
    'reststandzeit_beginn_prozent': ('zahl', 'prozent', 'Reststandzeit zu Beginn eines Einsatzes'),
    'reststandzeit_ende_prozent': ('zahl', 'prozent', 'Reststandzeit am Ende eines Einsatzes'),
    'standzeit_soll_min': ('zahl', 'min', 'Soll-Standzeit'),
    'standzeit_verbrauch_prozent': ('zahl', 'prozent', 'Verbrauchte Standzeit in einem Einsatz'),
    'standmenge_stueck': ('ganzzahl', 'stueck', 'Teile bis zum Ausfall des Werkzeugs'),
    'zusammengebaut_am': ('zeitpunkt', '', 'Zusammenbau des Werkzeugs'),
    'zerlegt_am': ('zeitpunkt', '', 'Zerlegen des Werkzeugs'),
    'ausgebaut_am': ('zeitpunkt', '', 'Letzter Ausbau aus einer Maschine'),
    'ist_altbestand': ('wahr', '', 'Stammt aus einem Import (Werkzeug stand schon an der Maschine); nichts an die Steuerung'),
    'ist_standardwerkzeug': ('wahr', '', 'KPW bleibt montiert (Standardwerkzeug)'),
    'ist_wintool_gesperrt': ('wahr', '', 'In WinTool gesperrt (Locked, Bedeutung offen)'),
    'ist_bevorzugt': ('wahr', '', 'In WinTool als bevorzugt markiert'),
    'anzahl_aufnahmen': ('ganzzahl', '', 'Anzahl Aufnahmen'),
    'anzahl_bauteile': ('ganzzahl', '', 'Anzahl Bauteile eines KPW'),
    'anzahl_zaehne': ('ganzzahl', '', 'Anzahl Schneiden/Zähne'),
    'traeger': ('text', '', 'Aufnahme-Schnittstelle des KPW (z. B. HSK-A63)'),
    'klasse': ('text', '', 'Werkzeugklasse aus WinTool'),
    'sorte': ('text', '', 'Werkzeugsorte aus WinTool'),
    'bauform': ('text', '', 'Bauform aus WinTool'),
    'stichwort': ('text', '', 'Stichwort aus WinTool'),
    'kuehlung': ('ganzzahl', '', 'Kühlungsart (WinTool-Code)'),
    'cam_systeme': ('liste', '', 'CAM-Systeme, in die das KPW übertragen ist'),
    'komponenten': ('liste', '', 'Komponenten (Stückliste) eines KPW'),
    'komponente_nr': ('text', '', 'Nummer einer Werkzeugkomponente'),
    'position': ('ganzzahl', '', 'Position in einer Stückliste oder Liste'),
    'positionen': ('liste', '', 'Positionen eines Belegs oder einer Liste'),
    'ist_schneide': ('wahr', '', 'Komponente ist eine Schneide (Verbrauchswerkzeug)'),
    'ist_adapter': ('wahr', '', 'Komponente ist ein Adapter'),
    'ist_benutzt': ('wahr', '', 'Komponente kommt in mindestens einem KPW vor'),
    'geometrie': ('objekt', '', 'Maße einer Komponente'),
    'hersteller_nr': ('text', '', 'Bestellnummer des Herstellers'),
    'wintool_id': ('text', '', 'Schlüssel in WinTool'),
    'wintool_nr': ('text', '', 'Nummer in WinTool'),
    'messvorgaben': ('liste', '', 'Messpunkte mit Soll und Toleranz für das Einstellgerät'),
    'messpunkt_nr': ('ganzzahl', '', 'Nummer des Messpunkts (1–3)'),
    'fokus': ('text', '', 'Fokus-Code am Zoller (WinTool Focus)'),
    'messprogramm': ('text', '', 'Messprogramm am Zoller'),
    'anwahlwert': ('zahl', '', 'Anwahlwert (WinTool AWV)'),
    'radiuskorrektur_nr': ('ganzzahl', '', 'Nummer der Radiuskorrektur (D) aus der Werkzeugliste'),
    'laengenkorrektur_nr': ('ganzzahl', '', 'Nummer der Längenkorrektur (H) aus der Werkzeugliste'),
    'inventar_nr': ('text', '', 'Inventarnummer einer Aufnahme'),
    'zyklen': ('objekt', '', 'Zähler der Auf- und Abbauten einer Aufnahme'),
    'anzahl_aufbauten': ('ganzzahl', '', 'Anzahl Aufbauten (Werkzeug montiert)'),
    'anzahl_abbauten': ('ganzzahl', '', 'Anzahl Abbauten (Werkzeug zerlegt)'),
    'anzahl_waermezyklen': ('ganzzahl', '', 'Erwärmungszyklen eines Schrumpffutters (Auf- + Abbauten)'),
    'anzahl_aufbauten_seit_wartung': ('ganzzahl', '', 'Aufbauten seit der letzten Wartung'),
    'wartung_alle_aufbauten': ('ganzzahl', 'aufbauten', 'Wartungsintervall in Aufbauten'),
    'wartung_status': ('text', '', 'Wartungsstand: ok, bald, fällig'),
    'wartungen': ('liste', '', 'Erfasste Wartungen'),
    'gewartet_am': ('zeitpunkt', '', 'Zeitpunkt der Wartung'),
    'initialisiert_am': ('zeitpunkt', '', 'Zeitpunkt, zu dem der Chip fest mit der Aufnahme verbunden wurde'),
    'letzter_aufbau_am': ('zeitpunkt', '', 'Letzter Aufbau'),
    'letzter_abbau_am': ('zeitpunkt', '', 'Letzter Abbau'),
    'letzte_wartung_am': ('zeitpunkt', '', 'Letzte Wartung'),
    'ist_nachgezaehlt': ('wahr', '', 'Zähler wurde aus dem Archiv nachgezählt'),
    'anzahl_wartung_faellig': ('ganzzahl', '', 'Anzahl Aufnahmen mit fälliger Wartung'),
    'summe_aufbauten': ('ganzzahl', '', 'Summe der Aufbauten'),
    'mittel_aufbauten': ('zahl', '', 'Mittlere Anzahl Aufbauten'),
    'hoechste_aufbauten': ('ganzzahl', '', 'Höchste Anzahl Aufbauten'),
    'dauer_min': ('zahl', 'min', 'Dauer'),
    'ist_offen': ('wahr', '', 'Vorgang ist noch nicht abgeschlossen'),
    'anzahl_rueckmeldungen': ('ganzzahl', '', 'Anzahl Rückmeldungen'),
    'anzahl_einsaetze': ('ganzzahl', '', 'Anzahl Einsätze'),
    'mittel_dauer_min': ('zahl', 'min', 'Mittlere Dauer'),
    'mittel_stueck': ('zahl', 'stueck', 'Mittlere Stückzahl'),
    'mittel_standzeit_verbrauch_prozent': ('zahl', 'prozent', 'Mittlerer Standzeitverbrauch'),
    'mittel_standzeit_soll_min': ('zahl', 'min', 'Mittlere Soll-Standzeit'),
    'anzahl_verschlissen_oder_beschaedigt': ('ganzzahl', '', 'Anzahl Einsätze, die verschlissen oder beschädigt endeten'),
    'letzter_einsatz_am': ('zeitpunkt', '', 'Ende des letzten Einsatzes'),
    'uebertragung_id': ('text', '', 'Kennung einer Zeile für die Werkzeugtabelle der Steuerung'),
    'vorgang': ('text', '', 'Art der Übertragung: einbau, ausbau'),
    'zeile': ('objekt', '', 'Fremdformat: Zeile der Werkzeugtabelle in den Spaltennamen der Steuerung (T, NAME, L, R, DL, DR …)'),
    'preis_eur': ('zahl', 'eur', 'Preis je Einheit'),
    'preis_am': ('datum', '', 'Datum des Preises (Bestellung)'),
    'lieferant': ('text', '', 'Lieferant (Firma, keine Person)'),
    'bestell_nr': ('text', '', 'Bestellnummer in Prodat'),
    'beleg_nr': ('text', '', 'Nummer eines FINDUS-Lagerbelegs (FINDUS-00001)'),
    'gebucht_am': ('zeitpunkt', '', 'Buchung eines Belegs'),
    'kosten_eur': ('zahl', 'eur', 'Kosten'),
    'werkzeugkosten_eur': ('zahl', 'eur', 'Werkzeugkosten'),
    'werkzeugkosten_je_stueck_eur': ('zahl', 'eur', 'Werkzeugkosten je Gutteil'),
    'anzahl_positionen_ohne_preis': ('ganzzahl', '', 'Belegpositionen, für die kein Preis bekannt ist'),
    'richtung': ('text', '', 'Buchungsrichtung: - Abgang, + Zugang'),
    'haenel_nr': ('text', '', 'Hänel-Artikelnummer (art.ak_nrhl)'),
    'haenel_auftrag': ('text', '', 'Inhalt der .job-Datei für den Hänel-Lift'),
    'prodat': ('liste', '', 'Fremdformat: Buchungssätze in den Spaltennamen von Prodat (l_aknr, l_abgg …)'),
    'prodat_artikel_nr': ('text', '', 'Artikelnummer in Prodat, wo sie von der Hänel-Nummer abweicht'),
    'bestand': ('zahl', '', 'Lagerbestand'),
    'bestand_prodat': ('zahl', '', 'Lagerbestand laut Prodat'),
    'erkannt_aus': ('text', '', 'Woher die Einordnung stammt: WinTool oder Text'),
    'ist_nachschliff': ('wahr', '', 'Artikel ist ein Nachschliff'),
    'kurzname': ('text', '', 'Kurzname aus WinTool'),
    'anforderung_nr': ('text', '', 'Nummer einer Ersatzanforderung (EA-00001)'),
    'grund': ('text', '', 'Grund einer Ersatzanforderung (Liste aus dem Werkzeugraum-Konzept)'),
    'ist_stillstand': ('wahr', '', 'Die Maschine steht'),
    'loesung': ('objekt', '', 'Gewählte Lösung einer Ersatzanforderung'),
    'loesungsart': ('text', '', 'Art der Lösung: exemplar, neu_bauen'),
    'ist_gemessen': ('wahr', '', 'Werkzeug ist gemessen'),
    'hat_messpflicht': ('wahr', '', 'Ersatz muss vor dem Einbau gemessen werden'),
    'bedarf_am': ('zeitpunkt', '', 'Ab wann der Ersatz gebraucht wird'),
    'notiz': ('text', '', 'Freie Notiz'),
    'push': ('objekt', '', 'Stand der Benachrichtigung (Banner, Webhook)'),
    'meldungsart': ('text', '', 'Art der Benachrichtigung'),
    'gesendet_am': ('zeitpunkt', '', 'Versand einer Benachrichtigung'),
    'verlauf': ('liste', '', 'Verlauf eines Vorgangs'),
    'zeiten': ('objekt', '', 'Zeitpunkte der Stationen eines Vorgangs'),
    'angefordert_am': ('zeitpunkt', '', 'Anforderung'),
    'uebernommen_am': ('zeitpunkt', '', 'Übernahme durch den Werkzeugraum'),
    'bereit_am': ('zeitpunkt', '', 'Ersatz steht bereit'),
    'storniert_am': ('zeitpunkt', '', 'Storno'),
    'dauer_bis_uebernommen_min': ('zahl', 'min', 'Dauer von der Anforderung bis zur Übernahme'),
    'dauer_bis_bereit_min': ('zahl', 'min', 'Dauer von der Anforderung bis zur Bereitstellung'),
    'dauer_bis_eingebaut_min': ('zahl', 'min', 'Dauer von der Anforderung bis zum Einbau'),
    'anzahl_anforderungen': ('ganzzahl', '', 'Anzahl Ersatzanforderungen'),
    'anzahl_mit_stillstand': ('ganzzahl', '', 'Anzahl Anforderungen, bei denen die Maschine stand'),
    'mittel_standmenge_stueck': ('zahl', 'stueck', 'Mittlere Standmenge'),
    'mittel_dauer_bis_eingebaut_min': ('zahl', 'min', 'Mittlere Dauer bis zum Einbau'),
    'messauftrag': ('objekt', '', 'Offener Messauftrag am Einstellgerät'),
    'messauftrag_nr': ('text', '', 'Nummer eines Messauftrags (9xxxxxxx)'),
    'geraet_nr': ('text', '', 'Einstellgerät, angegeben mit seiner Kostenstelle (z. B. 7229)'),
    'ersetzt_durch_nr': ('text', '', 'Messauftrag, der diesen ersetzt'),
    'programmkopf': ('objekt', '', 'Angaben aus dem Kopf des NC-Programms'),
    'erstellt_am': ('datum', '', 'Erstellungsdatum laut Programmkopf'),
    'postprozessor': ('text', '', 'Postprozessor laut Programmkopf'),
    'aufspannung': ('text', '', 'Aufspannung laut Programmkopf (z. B. 2/2)'),
    'teilename': ('text', '', 'Teilename laut Programmkopf bzw. Rüstblatt (interne Daten; in Rüstblättern darf er an Claude, Entscheidung 18.12.2026)'),
    'aktueller_index': ('ganzzahl', '', 'Interner Index der aktuellen Fassung'),
    'index_je_maschine': ('objekt', '', 'Interner Index je Maschine'),
    'staende': ('liste', '', 'Abgelegte Fassungen eines NC-Programms'),
    'index': ('ganzzahl', '', 'Interner Index einer Fassung'),
    'basis_index': ('ganzzahl', '', 'Fassung, auf der eine zurückgesicherte Fassung beruht'),
    'befunde': ('liste', '', 'Befunde des Prüfberichts'),
    'steuerung': ('text', '', 'Steuerung: heidenhain, siemens …'),
    'abgelegt_am': ('zeitpunkt', '', 'Ablage einer Fassung'),
    'breite_px': ('ganzzahl', 'px', 'Bildbreite'),
    'hoehe_px': ('ganzzahl', 'px', 'Bildhöhe'),
    'groesse_byte': ('ganzzahl', 'byte', 'Dateigröße'),
    'ist_hauptfoto': ('wahr', '', 'Hauptfoto für Artikel + AG'),
    'schlagworte': ('liste', '', 'Schlagworte (in der Oberfläche „Tags“)'),
    'aufgenommen_am': ('zeitpunkt', '', 'Aufnahme eines Fotos'),
    'veraltet_am': ('zeitpunkt', '', 'Seit wann ein Foto veraltet ist'),
    'vorrichtung_nr': ('text', '', 'Artikelnummer einer Vorrichtung'),
    'vorschau_datei': ('text', '', 'Dateiname des Vorschaubilds'),
    'auftrag': ('objekt', '', 'Gebundener Auftrag (ABK, AG, Maschine)'),
    'gebunden_am': ('zeitpunkt', '', 'Bindung an einen Auftrag'),
    'kennungen': ('liste', '', 'QR- oder RFID-Kennungen'),
    'bewegt_am': ('zeitpunkt', '', 'Letzte Umlagerung'),
    'verwendung': ('liste', '', 'Wo eine Vorrichtung verwendet wird (Artikel + AG)'),
}

# Soll-Schema: Spalten je Tabelle und Sicht im Schema findus (Reihenfolge wie in der Datenbank)
TABELLEN = {
    "dokument": ["sammlung", "id", "daten", "version", "nr", "ist_geloescht", "geaendert_am"],
    "zaehler": ["name", "wert"],
    "benutzer": ["kuerzel", "name", "rolle", "passwort_hash", "ist_aktiv"],
    "sitzung": ["token", "benutzer_kuerzel", "gueltig_bis_unix"],
    "zoller_roh": ["nr", "eingegangen_am", "inhalt", "ergebnis"],
    "zoller_datei": ["datei", "geaendert_unix", "ergebnis"],
    "importlauf": ["nr", "quelle", "datei", "beginn_am", "ende_am", "status", "anzahl_neu", "anzahl_geaendert",
                   "anzahl_unveraendert", "anzahl_entfallen", "anzahl_wieder_da", "anzahl_abgelehnt", "meldung"],
    "importaenderung": ["importlauf_nr", "sammlung", "dokument_id", "aenderungsart", "felder"],
    "befund": ["regel", "sammlung", "dokument_id", "schwere", "text", "erstmals_am", "zuletzt_am", "erledigt_am"],
    "schema_version": ["nr", "name", "pruefsumme", "eingespielt_am"],
}

SICHTEN = {
    "v_befund_offen": ["regel", "sammlung", "dokument_id", "schwere", "text", "erstmals_am", "zuletzt_am", "offen_dauer"],
    "v_befund_je_regel": ["regel", "schwere", "anzahl_offen", "aeltester_befund_am"],
    "v_importlauf": ["importlauf_nr", "quelle", "datei", "beginn_am", "ende_am", "status", "anzahl_neu", "anzahl_geaendert",
                     "anzahl_unveraendert", "anzahl_entfallen", "anzahl_wieder_da", "anzahl_abgelehnt", "meldung"],
    "v_import_stand": ["quelle", "letzter_lauf_am", "alter_dauer"],
    "v_rueckmeldung": ["rueckmeldung_id", "abk", "ag", "kst", "beginn_am", "ende_am", "stueck", "ausschuss_stueck", "ist_ruesten"],
    "v_einsatz": ["einsatz_id", "uid", "kpw_nr", "maschine_nr", "platz", "abk", "ag", "beginn_am", "ende_am",
                  "reststandzeit_beginn_prozent", "reststandzeit_ende_prozent", "standzeit_soll_min", "verschleiss_laenge_mm",
                  "verschleiss_radius_mm", "zustand", "ziel", "ist_altbestand", "ist_offen", "dauer_min",
                  "standzeit_verbrauch_prozent", "stueck", "ausschuss_stueck", "anzahl_rueckmeldungen"],
    "v_einsatz_je_kpw": ["kpw_nr", "anzahl_einsaetze", "mittel_dauer_min", "mittel_stueck", "mittel_standzeit_verbrauch_prozent",
                         "mittel_standzeit_soll_min", "anzahl_verschlissen_oder_beschaedigt", "letzter_einsatz_am"],
    "v_preis": ["artikel_nr", "preis_eur", "preis_am", "lieferant"],
    "v_werkzeugkosten": ["beleg_nr", "gebucht_am", "kst", "abk", "status", "artikel_nr", "menge", "preis_eur", "kosten_eur"],
    "v_werkzeugkosten_je_abk": ["abk", "werkzeugkosten_eur", "anzahl_positionen_ohne_preis", "stueck", "werkzeugkosten_je_stueck_eur"],
    "v_aufnahme_zyklen": ["uid", "bezeichnung", "typ", "inventar_nr", "anzahl_aufbauten", "anzahl_abbauten", "anzahl_waermezyklen",
                          "anzahl_aufbauten_seit_wartung", "wartung_alle_aufbauten", "wartung_status", "letzter_aufbau_am",
                          "letzte_wartung_am", "ist_nachgezaehlt"],
    "v_aufnahme_zyklen_je_typ": ["bezeichnung", "typ", "anzahl_aufnahmen", "summe_aufbauten", "mittel_aufbauten",
                                 "hoechste_aufbauten", "anzahl_wartung_faellig"],
    "v_ersatzanforderung": ["anforderung_nr", "status", "kpw_nr", "maschine_nr", "platz", "abk", "ag", "grund", "ist_stillstand",
                            "standmenge_stueck", "loesungsart", "angefordert_am", "uebernommen_am", "bereit_am", "erledigt_am",
                            "dauer_bis_uebernommen_min", "dauer_bis_bereit_min", "dauer_bis_eingebaut_min"],
    "v_ersatzanforderung_je_kpw": ["kpw_nr", "grund", "anzahl_anforderungen", "anzahl_mit_stillstand", "mittel_standmenge_stueck",
                                   "mittel_dauer_bis_eingebaut_min", "zuletzt_am"],
    "v_uebertragung": ["uebertragung_id", "angelegt_am", "maschine_nr", "kpw_nr", "vorgang", "status", "platz", "magazin"],
}

# Felder, die die Namen eines fremden Systems behalten (FN10): Sammlung → Feld, unter dem das Fremdformat steht
FREMDFORMATE = {"lagerbelege": ["prodat"], "uebertragungen": ["zeile"]}

# Namen, die es nicht mehr geben darf (Kürzel, Englisch, mehrdeutig) → richtiger Name. Gilt für Tabellen und Sichten sofort,
# für Dokumente beim Umbau nach dem Pilot.
FELD_SYNONYME_VERBOTEN = {
    "m": "maschine_nr", "maschine": "maschine_nr", "mname": "maschine_name", "nc_maschine": "kinematik_gruppe",
    "kw": "kpw_nr", "kpw": "kpw_nr", "t": "platz", "mw": "messwerte", "st": "reststandzeit_prozent", "ts": "erfasst_am",
    "bez": "bezeichnung", "art": "artikel_nr / vorgang / ortsart / aenderungsart", "pw": "passwort_hash", "aktiv": "ist_aktiv",
    "mtime": "geaendert_unix", "start": "beginn_am", "von": "beginn_am", "bis": "ende_am", "anf": "beginn_am", "stk": "stueck",
    "auss": "ausschuss_stueck", "doc": "id", "avg": "mittel_…", "pct": "…_prozent", "zeit": "…_am", "datum": "…_am",
    "geloescht": "ist_geloescht", "lauf": "importlauf_nr", "inv": "inventar_nr", "efftime_h": "effektivzeit_h",
}

# Dokumentfelder heute → nach der Konvention (gleicher Pfad = schon konform). Umbenannt wird nach dem Pilot (eigene Umbau-
# Migration, Oberfläche und App). Bis dahin: Neue Felder nur nach der Konvention, die Liste wird nur kürzer.
# Erzeugt aus den Feldern, die Server, Importe und Tests schreiben (17.12.2026), ergänzt um die Importe aus WinTool/Prodat.
DOKUMENTFELDER = {
    'anforderungen': {
        'id': 'id',
        'abk': 'abk',
        'ag': 'ag',
        'bedarf_ab': 'bedarf_am',
        'bez': 'bezeichnung',
        'grund': 'grund',
        'kw': 'kpw_nr',
        'loesung': 'loesung',
        'loesung.art': 'loesung.loesungsart',
        'loesung.gemessen': 'loesung.ist_gemessen',
        'loesung.ort': 'loesung.ort',
        'loesung.uid': 'loesung.uid',
        'm': 'maschine_nr',
        'magazin': 'magazin',
        'messpflicht': 'hat_messpflicht',
        'notiz': 'notiz',
        'push': 'push',
        'push.art': 'push.meldungsart',
        'push.status': 'push.status',
        'push.ts': 'push.gesendet_am',
        'standmenge': 'standmenge_stueck',
        'status': 'status',
        'steht': 'ist_stillstand',
        't': 'platz',
        'ts': 'angefordert_am',
        'uid_alt': 'uid_ersetzt',
        'verlauf': 'verlauf',
        'verlauf[].text': 'verlauf[].text',
        'verlauf[].ts': 'verlauf[].erfasst_am',
        'zeiten': 'zeiten',
        'zeiten.angefordert': 'zeiten.angefordert_am',
        'zeiten.bereit': 'zeiten.bereit_am',
        'zeiten.erledigt': 'zeiten.erledigt_am',
        'zeiten.storniert': 'zeiten.storniert_am',
        'zeiten.uebernommen': 'zeiten.uebernommen_am',
    },
    'aufnahmen': {
        'aktiv': 'ist_aktiv',
        'bez': 'bezeichnung',
        'initialisiert': 'initialisiert_am',
        'inv': 'inventar_nr',
        'typ': 'typ',
        'uid': 'uid',
        'wartung_alle': 'wartung_alle_aufbauten',
        'wartungen': 'wartungen',
        'wartungen[].bei_aufbau': 'wartungen[].anzahl_aufbauten',
        'wartungen[].notiz': 'wartungen[].notiz',
        'wartungen[].ts': 'wartungen[].gewartet_am',
        'zyklen': 'zyklen',
        'zyklen.abbau': 'zyklen.anzahl_abbauten',
        'zyklen.aufbau': 'zyklen.anzahl_aufbauten',
        'zyklen.letzte_wartung': 'zyklen.letzte_wartung_am',
        'zyklen.letzter_abbau': 'zyklen.letzter_abbau_am',
        'zyklen.letzter_aufbau': 'zyklen.letzter_aufbau_am',
        'zyklen.nachgezaehlt': 'zyklen.ist_nachgezaehlt',
        'zyklen.seit_wartung': 'zyklen.anzahl_aufbauten_seit_wartung',
    },
    'auftraege': {
        '_herkunft': '_herkunft',
        '_herkunft.am': '_herkunft.abgeglichen_am',
        '_herkunft.entfallen': '_herkunft.entfallen_am',
        '_herkunft.hash': '_herkunft.pruefsumme',
        '_herkunft.lauf': '_herkunft.importlauf_nr',
        '_herkunft.lauf_entfallen': '_herkunft.entfallen_importlauf_nr',
        '_herkunft.quelle': '_herkunft.quelle',
        'abk': 'abk',
        'ag': 'ag',
        'art': 'artikel_text',
        'artikel': 'artikel_nr',
        'bereich': 'bereich',
        'doc': 'id',
        'ende': 'ende_am',
        'kin_gruppe': 'kinematik_gruppe',
        'm': 'maschine_nr',
        'menge': 'menge',
        'mname': 'maschine_name',
        'nc': 'nc_nr',
        'nc_von': 'programmierer_kuerzel',
        'ncdone': 'ist_nc_fertig',
        'phase': 'phase',
        'prio': 'prioritaet',
        'quelle': 'quelle',
        'start': 'beginn_am',
        'wkz': 'werkzeuge',
        'wkz[].kw': 'werkzeuge[].kpw_nr',
        'wkz[].standzeit': 'werkzeuge[].standzeit_soll_min',
        'zeichnungsindex': 'zeichnungsindex',
    },
    'buchungen': {
        'text': 'text',
        'ts': 'erfasst_am',
        'typ': 'typ',
        'wer': 'benutzer_kuerzel',
    },
    'einsaetze': {
        'id': 'id',
        'abk': 'abk',
        'ag': 'ag',
        'altbestand': 'ist_altbestand',
        'bis': 'ende_am',
        'kw': 'kpw_nr',
        'm': 'maschine_nr',
        'st_bis': 'reststandzeit_ende_prozent',
        'st_von': 'reststandzeit_beginn_prozent',
        'standzeit_soll_min': 'standzeit_soll_min',
        't': 'platz',
        'uid': 'uid',
        'von': 'beginn_am',
        'vx': 'verschleiss_radius_mm',
        'vz': 'verschleiss_laenge_mm',
        'ziel': 'ziel',
        'zustand': 'zustand',
    },
    'exemplare': {
        'aktiv': 'ist_aktiv',
        'altbestand': 'ist_altbestand',
        'ausgebaut': 'ausgebaut_am',
        'bez': 'bezeichnung',
        'duplo': 'duplo_nr',
        'einsatz': 'einsatz_id',
        'ersatz_fuer': 'ersatz_fuer_platz',
        'kw': 'kpw_nr',
        'magazin': 'magazin',
        'messen': 'messstatus',
        'mw': 'messwerte',
        'mw[].auftrag': 'messwerte[].messauftrag_nr',
        'mw[].geraet': 'messwerte[].geraet_nr',
        'mw[].q': 'messwerte[].quelle',
        'mw[].r': 'messwerte[].radius_mm',
        'mw[].ts': 'messwerte[].gemessen_am',
        'mw[].vx': 'messwerte[].verschleiss_radius_mm',
        'mw[].vz': 'messwerte[].verschleiss_laenge_mm',
        'mw[].w1': 'messwerte[].winkel1_grad',
        'mw[].w2': 'messwerte[].winkel2_grad',
        'mw[].x': 'messwerte[].durchmesser_mm',
        'mw[].z': 'messwerte[].laenge_mm',
        'mw[].zustand': 'messwerte[].zustand',
        'ort': 'ort',
        'st': 'reststandzeit_prozent',
        't': 'platz',
        'uid': 'uid',
        'ziel': 'ziel',
        'ziel.abk': 'ziel.abk',
        'ziel.ag': 'ziel.ag',
        'ziel.anf': 'ziel.anforderung_nr',
        'ziel.m': 'ziel.maschine_nr',
        'ziel.magazin': 'ziel.magazin',
        'ziel.t': 'ziel.platz',
        'zoller': 'messauftrag',
        'zoller.geraet': 'messauftrag.geraet_nr',
        'zoller.sid': 'messauftrag.messauftrag_nr',
        'zoller.ts': 'messauftrag.angelegt_am',
        'zusammengebaut': 'zusammengebaut_am',
        'zustand': 'zustand',
    },
    'fotos': {
        'id': 'id',
        'abk': 'abk',
        'ag': 'ag',
        'artikel': 'artikel_nr',
        'breite': 'breite_px',
        'bytes': 'groesse_byte',
        'datei': 'datei',
        'geaendert': 'geaendert_am',
        'haupt': 'ist_hauptfoto',
        'hoehe': 'hoehe_px',
        'm': 'maschine_nr',
        'notiz': 'notiz',
        'status': 'status',
        'tags': 'schlagworte',
        'ts': 'aufgenommen_am',
        'veraltet_seit': 'veraltet_am',
        'vorrichtung': 'vorrichtung_nr',
        'vorschau': 'vorschau_datei',
    },
    'kisten': {
        'angelegt': 'angelegt_am',
        'auftrag': 'auftrag',
        'auftrag.abk': 'auftrag.abk',
        'auftrag.ag': 'auftrag.ag',
        'auftrag.m': 'auftrag.maschine_nr',
        'gebunden': 'gebunden_am',
        'kennungen': 'kennungen',
        'nr': 'nr',
        'ort': 'ort',
        'status': 'status',
    },
    'komponenten': {
        'nr': 'komponente_nr',
        'wt_id': 'wintool_id',
        'bez': 'bezeichnung',
        'typ': 'typ',
        'adapter': 'ist_adapter',
        'schneide': 'ist_schneide',
        'hersteller_nr': 'hersteller_nr',
        'dmc': 'durchmesser_mm',
        'len': 'laenge_mm',
        'benutzt': 'ist_benutzt',
    },
    'kpw': {
        '_herkunft': '_herkunft',
        '_herkunft.am': '_herkunft.abgeglichen_am',
        '_herkunft.entfallen': '_herkunft.entfallen_am',
        '_herkunft.hash': '_herkunft.pruefsumme',
        '_herkunft.lauf': '_herkunft.importlauf_nr',
        '_herkunft.lauf_entfallen': '_herkunft.entfallen_importlauf_nr',
        '_herkunft.quelle': '_herkunft.quelle',
        'id': 'id',
        'a': 'anzahl_aufnahmen',
        'al': 'auskraglaenge_mm',
        'b': 'anzahl_bauteile',
        'bez': 'bezeichnung',
        'd': 'durchmesser_mm',
        'laenge': 'laenge_mm',
        'r': 'radius_mm',
        'zaehne': 'anzahl_zaehne',
        'spitzenwinkel': 'spitzenwinkel_grad',
        'anschnitt': 'gewindeanschnitt_mm',
        'traeger': 'traeger',
        'klasse': 'klasse',
        'sorte': 'sorte',
        'bauform': 'bauform',
        'stichwort': 'stichwort',
        'kuehlung': 'kuehlung',
        'standzeit': 'standzeit_soll_min',
        'wt_locked': 'ist_wintool_gesperrt',
        'bevorzugt': 'ist_bevorzugt',
        'cam': 'cam_systeme',
        'angelegt': 'angelegt_am',
        'geaendert': 'geaendert_am',
        'kw': 'kpw_nr',
        'standard': 'ist_standardwerkzeug',
        'komp': 'komponenten',
        'komp[].pos': 'komponenten[].position',
        'komp[].nr': 'komponenten[].komponente_nr',
        'komp[].bez': 'komponenten[].bezeichnung',
        'komp[].menge': 'komponenten[].menge',
        'komp[].schneide': 'komponenten[].ist_schneide',
        'komp[].adapter': 'komponenten[].ist_adapter',
        'komp[].typ': 'komponenten[].typ',
        'komp[].g': 'komponenten[].geometrie',
        'mess': 'messvorgaben',
        'mess[].nr': 'messvorgaben[].messpunkt_nr',
        'mess[].z': 'messvorgaben[].laenge_mm',
        'mess[].x': 'messvorgaben[].durchmesser_mm',
        'mess[].r': 'messvorgaben[].radius_mm',
        'mess[].fokus': 'messvorgaben[].fokus',
        'mess[].prog': 'messvorgaben[].messprogramm',
        'mess[].awv': 'messvorgaben[].anwahlwert',
        'mess[].zmin': 'messvorgaben[].laenge_untergrenze_mm',
        'mess[].zmax': 'messvorgaben[].laenge_obergrenze_mm',
        'mess[].xmin': 'messvorgaben[].durchmesser_untergrenze_mm',
        'mess[].xmax': 'messvorgaben[].durchmesser_obergrenze_mm',
        'mess[].rmin': 'messvorgaben[].radius_untergrenze_mm',
        'mess[].rmax': 'messvorgaben[].radius_obergrenze_mm',
    },
    'lagerbelege': {
        'abk': 'abk',
        'job': 'haenel_auftrag',
        'kennung': 'beleg_nr',
        'kst': 'kst',
        'pos': 'positionen',
        'pos[].art': 'positionen[].artikel_nr',
        'pos[].prodat': 'positionen[].prodat_artikel_nr',
        'pos[].hl': 'positionen[].haenel_nr',
        'pos[].menge': 'positionen[].menge',
        'richtung': 'richtung',
        'status': 'status',
        'ts': 'erfasst_am',
        'wer': 'benutzer_kuerzel',
        'prodat': 'prodat',
    },
    'messauftraege': {
        'datei': 'datei',
        'erledigt': 'erledigt_am',
        'ersetzt_durch': 'ersetzt_durch_nr',
        'geraet': 'geraet_nr',
        'pos': 'positionen',
        'pos[].duplo': 'positionen[].duplo_nr',
        'pos[].kw': 'positionen[].kpw_nr',
        'pos[].uid': 'positionen[].uid',
        'sid': 'messauftrag_nr',
        'status': 'status',
        'ts': 'angelegt_am',
    },
    'montagen': {
        'aktiv': 'ist_aktiv',
        'bez': 'bezeichnung',
        'kw': 'kpw_nr',
        'mw': 'messwerte',
        'ort': 'ort',
        'st': 'reststandzeit_prozent',
        'uid': 'uid',
        'zerlegt': 'zerlegt_am',
        'zusammengebaut': 'zusammengebaut_am',
    },
    'ncmaschinen': {
        'code': 'kinematik_gruppe',
        'name': 'name',
        'wt_nr': 'wintool_nr',
    },
    'ncprogramme': {
        'aktuell': 'aktueller_index',
        'kopf': 'programmkopf',
        'kopf.artikel': 'programmkopf.artikel_nr',
        'kopf.autor': 'programmkopf.programmierer_kuerzel',
        'kopf.erstellt': 'programmkopf.erstellt_am',
        'kopf.kundennummer': 'programmkopf.kunden_nr',
        'kopf.maschine': 'programmkopf.maschine_nr',
        'kopf.maschine_text': 'programmkopf.maschine_text',
        'kopf.maschinen': 'programmkopf.maschinen',
        'kopf.postprozessor': 'programmkopf.postprozessor',
        'kopf.spannung': 'programmkopf.aufspannung',
        'kopf.teilename': 'programmkopf.teilename',
        'kopf.zeichnung': 'programmkopf.zeichnung_nr',
        'kopf.zeichnungsindex': 'programmkopf.zeichnungsindex',
        'maschinen': 'index_je_maschine',
        'nc_maschine': 'kinematik_gruppe',
        'nr': 'nc_nr',
        'staende': 'staende',
        'staende[].basis': 'staende[].basis_index',
        'staende[].befunde': 'staende[].befunde',
        'staende[].datei': 'staende[].datei',
        'staende[].index': 'staende[].index',
        'staende[].kopf': 'staende[].programmkopf',
        'staende[].maschine': 'staende[].maschine_nr',
        'staende[].pruefsumme': 'staende[].pruefsumme',
        'staende[].quelle': 'staende[].quelle',
        'staende[].steuerung': 'staende[].steuerung',
        'staende[].ts': 'staende[].abgelegt_am',
        'staende[].werkzeuge': 'staende[].werkzeuge',
    },
    'orte': {
        'id': 'id',
        'art': 'ortsart',
        'eltern': 'eltern_id',
        'name': 'name',
    },
    'preise': {
        '_herkunft': '_herkunft',
        '_herkunft.am': '_herkunft.abgeglichen_am',
        '_herkunft.entfallen': '_herkunft.entfallen_am',
        '_herkunft.hash': '_herkunft.pruefsumme',
        '_herkunft.lauf': '_herkunft.importlauf_nr',
        '_herkunft.lauf_entfallen': '_herkunft.entfallen_importlauf_nr',
        '_herkunft.quelle': '_herkunft.quelle',
        'art': 'artikel_nr',
        'bestellung': 'bestell_nr',
        'datum': 'preis_am',
        'lieferant': 'lieferant',
        'preis': 'preis_eur',
        'quelle': 'quelle',
    },
    'rueckmeldungen': {
        '_herkunft': '_herkunft',
        '_herkunft.am': '_herkunft.abgeglichen_am',
        '_herkunft.entfallen': '_herkunft.entfallen_am',
        '_herkunft.hash': '_herkunft.pruefsumme',
        '_herkunft.lauf': '_herkunft.importlauf_nr',
        '_herkunft.lauf_entfallen': '_herkunft.entfallen_importlauf_nr',
        '_herkunft.quelle': '_herkunft.quelle',
        'id': 'id',
        'abk': 'abk',
        'ag': 'ag',
        'ag_fertig': 'ist_ag_fertig',
        'anf': 'beginn_am',
        'auss': 'ausschuss_stueck',
        'efftime_h': 'effektivzeit_h',
        'ende': 'ende_am',
        'kst': 'kst',
        'ruest': 'ist_ruesten',
        'stk': 'stueck',
    },
    'uebertragungen': {
        'id': 'id',
        'art': 'vorgang',
        'kw': 'kpw_nr',
        'm': 'maschine_nr',
        'status': 'status',
        'ts': 'angelegt_am',
        'uid': 'uid',
        'zeile': 'zeile',
    },
    'verbrauch': {
        'art': 'artikel_nr',
        'bez': 'bezeichnung',
        'typ': 'typ',
        'lagerort': 'lagerort',
        'bestand': 'bestand',
        'bestand_prodat': 'bestand_prodat',
        'standort': 'standort',
        'erkannt': 'erkannt_aus',
        'nachschliff': 'ist_nachschliff',
        'kurz': 'kurzname',
        'komp': 'komponente_nr',
        'hersteller_nr': 'hersteller_nr',
        'dmc': 'durchmesser_mm',
        'len': 'laenge_mm',
        'kpw': 'kpw_nr_liste',
        'prodat': 'prodat_artikel_nr',
        'hl': 'haenel_nr',
    },
    'vorrichtungen': {
        'angelegt': 'angelegt_am',
        'artnr': 'artikel_nr',
        'bewegt': 'bewegt_am',
        'bez': 'bezeichnung',
        'kennungen': 'kennungen',
        'ort': 'ort',
        'verwendung': 'verwendung',
        'verwendung[].ag': 'verwendung[].ag',
        'verwendung[].artikel': 'verwendung[].artikel_nr',
    },
    'werkzeuglisten': {
        '_herkunft': '_herkunft',
        '_herkunft.am': '_herkunft.abgeglichen_am',
        '_herkunft.entfallen': '_herkunft.entfallen_am',
        '_herkunft.hash': '_herkunft.pruefsumme',
        '_herkunft.lauf': '_herkunft.importlauf_nr',
        '_herkunft.lauf_entfallen': '_herkunft.entfallen_importlauf_nr',
        '_herkunft.quelle': '_herkunft.quelle',
        'id': 'id',
        'ident': 'nc_nr',
        'nc_maschine': 'kinematik_gruppe',
        'bez': 'bezeichnung',
        'angelegt': 'angelegt_am',
        'geaendert': 'geaendert_am',
        'pos': 'positionen',
        'pos[].kw': 'positionen[].kpw_nr',
        'pos[].t': 'positionen[].platz',
        'pos[].d': 'positionen[].radiuskorrektur_nr',
        'pos[].h': 'positionen[].laengenkorrektur_nr',
    },
}

I("Regel_Feldbenennung", "Plausibilitaetspruefung", "Einheitliche Feldnamen in der FINDUS-Datenbank",
  [("regel", "Alle Spalten und Felder folgen FELD_REGELN (FN01–FN11): deutsch, snake_case, Wörter aus dem Wortschatz, Endungen nach Typ "
             "(_am, _unix, _dauer, ist_/hat_, Einheit), ein Begriff ein Name. Verzeichnis: FELDER, Soll-Schema: TABELLEN/SICHTEN, "
             "Zuordnung der Dokumentfelder: DOKUMENTFELDER. Die automatische Prüfung vergleicht die echte Datenbank damit.")],
  status="bestätigt", notiz="Entscheidung Anwender 17.12.2026: Tabellen und Sichten sofort (Migration 0009), Dokumentfelder nach dem Pilot; "
                            "Verzeichnis in der Ontologie. Prüfung: db/feldnamen.py, tests/test_feldnamen.py.")
I("Regel_UmbauMigration", "Plausibilitaetspruefung", "Umbenennen nur als Umbau-Migration mit Rückfall auf die Sicherung",
  [("regel", "Migrationen ergänzen nur – außer Umbau-Migrationen (Dateiname enthält _umbau_). Sie dürfen umbenennen; scheitert das "
             "Einspielen danach, spielt das Aktualisieren den alten Programmstand UND die Sicherung von unmittelbar vor der Migration "
             "zurück (db/sicherung_einspielen.py). server.py stellt alte Datenbanken beim Start genauso um, damit SQLite und PostgreSQL gleich bleiben.")],
  status="bestätigt", notiz="17.12.2026, erste Umbau-Migration: 0009_umbau_feldnamen.sql.")
OFFEN += [
    "Dokumentfelder nach dem Pilot umbenennen (DOKUMENTFELDER): Umbau-Migration für die Daten, server.py, Oberfläche (index.html), App; "
    "API-Felder (/api/datenqualitaet: start/ende/neu …) dabei mit umstellen.",
    "Zeitpunkte in Tabellen sind ISO-Text; prüfen, ob sie nach dem Pilot als timestamptz gespeichert werden sollen.",
]

# ======================================================================================================================
# Datenbank: ER-Modell (logisch, 17.12.2026, Bereich 2/3)
# ----------------------------------------------------------------------------------------------------------------------
# FINDUS speichert fast alles als JSON in der Tabelle dokument; die Struktur steckt in den Verweisen zwischen den
# Sammlungen. Sie stehen hier – in der Zielform, also mit den Feldnamen nach der Konvention (DOKUMENTFELDER bildet
# sie auf die heutigen Felder ab). Daraus erzeugt build.py das ER-Diagramm (ONTOLOGIE.md, ER-MODELL.md, Schaubild)
# und findus/server/datenmodell.json für die Datenqualität (DQ27 „Verweis ins Leere“).
# Die automatische Prüfung (db/feldnamen.py) verlangt: jedes Verweisfeld (…_id, …_nr, uid …) ist entweder der eigene
# Schlüssel, ein Verweis aus BEZIEHUNGEN oder ein externer Schlüssel (EXTERNE_SCHLUESSEL).

# Sammlung bzw. Tabelle → Schlüssel (Feldname nach der Konvention; bei Sammlungen = Dokument-id) und Bedeutung
ENTITAETEN = {
    "kpw": ("kpw_nr", "Komplettwerkzeug (Typ): Stückliste, Sollmaße, Messvorgabe; aus WinTool, später FINDUS führend"),
    "komponenten": ("komponente_nr", "Werkzeugkomponente (Halter, Futter, Schneide) aus WinTool"),
    "verbrauch": ("artikel_nr", "Verbrauchswerkzeug (schneidend) mit Lagerbestand"),
    "werkzeuglisten": ("id", "Werkzeugliste eines NC-Programms aus WinTool (Übergang)"),
    "ncmaschinen": ("kinematik_gruppe", "Kinematische Gruppe (WinTool-NC-Maschine, z. B. AJ)"),
    "ncprogramme": ("nc_nr", "NC-Programm mit Fassungen und internem Index je Maschine"),
    "auftraege": ("id", "Arbeitsgang eines Fertigungsauftrags (id = ABK-AG) aus Prodat, Rüststand in FINDUS"),
    "aufnahmen": ("uid", "Aufnahme mit fest verbundenem NFC-Chip (Inventar, Spannzyklen)"),
    "exemplare": ("uid", "Aufgebautes Werkzeug auf einer Aufnahme (Chip-UID), mit Messwerten und Ort"),
    "montagen": ("id", "Archiv zerlegter Exemplare"),
    "einsaetze": ("id", "Einsatz eines Exemplars an einer Maschine (vom Einbau bis zum Ausbau)"),
    "uebertragungen": ("id", "Zeile für die Werkzeugtabelle der Steuerung (Einbau/Ausbau)"),
    "anforderungen": ("id", "Ersatzanforderung (EA-00001) bei Bruch oder Verschleiß"),
    "messauftraege": ("messauftrag_nr", "Messauftrag an das Einstellgerät (Zoller)"),
    "orte": ("id", "Lagerort als Baum: Bereich → Regal → Fach"),
    "kisten": ("nr", "Rüstkiste (RK-00001)"),
    "vorrichtungen": ("artikel_nr", "Vorrichtung mit eigener Artikelnummer"),
    "fotos": ("id", "Rüstfoto oder Hinweis zu Artikel + AG"),
    "lagerbelege": ("beleg_nr", "Lagerbeleg (FINDUS-00001): Entnahme für Hänel und Prodat"),
    "buchungen": ("id", "Buchungsjournal"),
    "rueckmeldungen": ("id", "Rückmeldung aus Prodat (Stück, Zeiten)"),
    "preise": ("artikel_nr", "Letzter Einkaufspreis eines Artikels aus Prodat"),
    # Tabellen
    "benutzer": ("kuerzel", "Benutzer mit Rollen (Tabelle)"),
    "sitzung": ("token", "Angemeldete Sitzung (Tabelle)"),
    "importlauf": ("nr", "Importlauf (Tabelle)"),
    "importaenderung": ("importlauf_nr", "Änderung eines Datensatzes in einem Importlauf (Tabelle)"),
    "befund": ("regel", "Befund der Datenqualität (Tabelle)"),
}

# Dinge außerhalb von FINDUS, auf die verwiesen wird (im Diagramm als eigene Kästen „prodat_…“)
EXTERNE_ENTITAETEN = {
    "prodat_maschine": "Maschine = Prodat-Kostenstelle (Nummer wie 7044)",
    "prodat_abk": "Fertigungsauftrag (ABK) mit Arbeitsgang in Prodat",
    "prodat_artikel": "Artikel in Prodat",
    "prodat_kostenstelle": "Kostenstelle in Prodat (Maschine oder Bereich)",
}

# Feldnamen, die auf ein fremdes System zeigen und in FINDUS keinen Verweis haben müssen
EXTERNE_SCHLUESSEL = {
    "abk": "prodat_abk", "ag": "prodat_abk", "kst": "prodat_kostenstelle", "maschine_nr": "prodat_maschine",
    "geraet_nr": "prodat_maschine", "artikel_nr": "prodat_artikel", "prodat_artikel_nr": "prodat_artikel",
    "bestell_nr": "prodat_artikel", "haenel_nr": "prodat_artikel", "zeichnung_nr": "prodat_artikel",
    "kunden_nr": "prodat_artikel", "hersteller_nr": "prodat_artikel", "wintool_id": "", "wintool_nr": "",
    "inventar_nr": "", "duplo_nr": "", "messpunkt_nr": "", "radiuskorrektur_nr": "", "laengenkorrektur_nr": "",
}

# Verweise: (von, feld, nach, art, pflicht, pruefen, bedeutung)
#   feld    Feldpfad nach der Konvention (Listen als name[].feld), bei zusammengesetzten Schlüsseln "abk+ag"
#   nach    Sammlung/Tabelle aus ENTITAETEN oder EXTERNE_ENTITAETEN; Ziel ist deren Schlüssel
#   art     n:1 (viele von → ein nach) oder 1:1
#   pruefen True = DQ27 meldet Verweise ins Leere; "DQxx" = eine eigene Regel prüft das schon; False = nicht prüfen
BEZIEHUNGEN = [
    ("exemplare", "kpw_nr", "kpw", "n:1", True, "DQ04", "Exemplar ist ein Stück dieses KPW"),
    ("exemplare", "uid", "aufnahmen", "1:1", True, False, "Exemplar sitzt auf der Aufnahme mit diesem Chip (Aufnahme-Dokument nicht für alle Chips)"),
    ("exemplare", "einsatz_id", "einsaetze", "1:1", False, True, "Offener Einsatz an einer Maschine"),
    ("exemplare", "ziel.anforderung_nr", "anforderungen", "n:1", False, True, "Bereitgestellt für eine Ersatzanforderung"),
    ("exemplare", "ziel.maschine_nr", "prodat_maschine", "n:1", False, False, "Bereitgestellt für diese Maschine"),
    ("exemplare", "ziel.abk+ziel.ag", "prodat_abk", "n:1", False, False, "Bereitgestellt für diesen Auftrag"),
    ("exemplare", "ort", "orte", "n:1", False, False, "Ort: Lagerort, Rüstkiste oder Maschinennummer (mehrdeutig, nicht geprüft)"),
    ("exemplare", "messauftrag.messauftrag_nr", "messauftraege", "1:1", False, True, "Offener Messauftrag am Zoller"),
    ("exemplare", "messwerte[].messauftrag_nr", "messauftraege", "n:1", False, False, "Messung stammt aus diesem Messauftrag"),
    ("montagen", "kpw_nr", "kpw", "n:1", True, False, "Archiviertes Exemplar dieses KPW (KPW kann inzwischen entfallen sein)"),
    ("montagen", "uid", "aufnahmen", "n:1", True, False, "Auf dieser Aufnahme montiert gewesen"),
    ("einsaetze", "uid", "exemplare", "n:1", True, True, "Einsatz dieses Exemplars"),
    ("einsaetze", "kpw_nr", "kpw", "n:1", True, False, "KPW zum Zeitpunkt des Einsatzes"),
    ("einsaetze", "maschine_nr", "prodat_maschine", "n:1", True, False, "An dieser Maschine"),
    ("einsaetze", "abk+ag", "prodat_abk", "n:1", False, False, "Für diesen Auftrag"),
    ("uebertragungen", "uid", "exemplare", "n:1", True, True, "Zeile für dieses Exemplar"),
    ("uebertragungen", "kpw_nr", "kpw", "n:1", True, False, "Name in der Werkzeugtabelle"),
    ("uebertragungen", "maschine_nr", "prodat_maschine", "n:1", True, False, "Für die Steuerung dieser Maschine"),
    ("anforderungen", "kpw_nr", "kpw", "n:1", True, True, "Ersatz für dieses KPW"),
    ("anforderungen", "uid_ersetzt", "exemplare", "n:1", False, True, "Das defekte Exemplar"),
    ("anforderungen", "loesung.uid", "exemplare", "n:1", False, True, "Das Ersatz-Exemplar"),
    ("anforderungen", "maschine_nr", "prodat_maschine", "n:1", True, False, "An dieser Maschine"),
    ("anforderungen", "abk+ag", "prodat_abk", "n:1", False, False, "Für diesen Auftrag"),
    ("messauftraege", "positionen[].uid", "exemplare", "n:1", True, True, "Zu messendes Exemplar"),
    ("messauftraege", "positionen[].kpw_nr", "kpw", "n:1", True, False, "KPW des zu messenden Exemplars"),
    ("messauftraege", "geraet_nr", "prodat_maschine", "n:1", True, False, "Am Einstellgerät (Kostenstelle)"),
    ("messauftraege", "ersetzt_durch_nr", "messauftraege", "1:1", False, True, "Neuer Messauftrag, der diesen ersetzt"),
    ("kpw", "komponenten[].komponente_nr", "komponenten", "n:1", True, "DQ14", "Stücklistenposition"),
    ("verbrauch", "komponente_nr", "komponenten", "1:1", False, True, "WinTool-Komponente des Verbrauchswerkzeugs"),
    ("verbrauch", "kpw_nr_liste[]", "kpw", "n:1", False, False, "In diesen KPW verbaut"),
    ("werkzeuglisten", "positionen[].kpw_nr", "kpw", "n:1", True, "DQ01", "Werkzeug in der Liste"),
    ("werkzeuglisten", "nc_nr", "ncprogramme", "n:1", True, False, "Liste zu diesem NC-Programm (WinTool, Übergang)"),
    ("werkzeuglisten", "kinematik_gruppe", "ncmaschinen", "n:1", False, True, "Kinematische Gruppe"),
    ("ncprogramme", "kinematik_gruppe", "ncmaschinen", "n:1", False, False, "Kinematische Gruppe (aus der NC-Nummer)"),
    ("auftraege", "abk+ag", "prodat_abk", "1:1", True, False, "Arbeitsgang in Prodat"),
    ("auftraege", "maschine_nr", "prodat_maschine", "n:1", True, False, "Geplante Maschine"),
    ("auftraege", "nc_nr", "ncprogramme", "n:1", False, False, "NC-Programm (Ablage in FINDUS oder nur in Prodat)"),
    ("auftraege", "werkzeuge[].kpw_nr", "kpw", "n:1", True, False, "Benötigtes Werkzeug (meist aus der Werkzeugliste, DQ01)"),
    ("auftraege", "artikel_nr", "prodat_artikel", "n:1", False, False, "Gefertigter Artikel"),
    ("kisten", "auftrag.abk+auftrag.ag", "prodat_abk", "1:1", False, False, "Gebunden an diesen Auftrag"),
    ("kisten", "ort", "orte", "n:1", False, False, "Steht an diesem Ort (oder an einer Maschine)"),
    ("orte", "eltern_id", "orte", "n:1", False, True, "Übergeordneter Ort"),
    ("vorrichtungen", "ort", "orte", "n:1", False, False, "Steht an diesem Ort (oder an einer Maschine)"),
    ("fotos", "vorrichtung_nr", "vorrichtungen", "n:1", False, True, "Foto zeigt diese Vorrichtung"),
    ("fotos", "maschine_nr", "prodat_maschine", "n:1", False, False, "Aufgenommen an dieser Maschine"),
    ("fotos", "artikel_nr", "prodat_artikel", "n:1", True, False, "Foto zu diesem Artikel (mit AG)"),
    ("lagerbelege", "positionen[].artikel_nr", "verbrauch", "n:1", True, True, "Entnommenes Verbrauchswerkzeug"),
    ("lagerbelege", "kst", "prodat_kostenstelle", "n:1", False, False, "Gebucht auf diese Kostenstelle"),
    ("lagerbelege", "benutzer_kuerzel", "benutzer", "n:1", True, False, "Gebucht von (Kürzel)"),
    ("buchungen", "benutzer_kuerzel", "benutzer", "n:1", False, False, "Gebucht von (Kürzel, auch zoller/import)"),
    ("rueckmeldungen", "abk+ag", "prodat_abk", "n:1", True, False, "Rückmeldung zu diesem Arbeitsgang"),
    ("rueckmeldungen", "kst", "prodat_kostenstelle", "n:1", True, False, "Gebucht auf diese Kostenstelle"),
    ("preise", "artikel_nr", "verbrauch", "1:1", True, False, "Preis eines Verbrauchswerkzeugs (auch andere Artikel)"),
    ("sitzung", "benutzer_kuerzel", "benutzer", "n:1", True, False, "Sitzung dieses Benutzers"),
    ("importaenderung", "importlauf_nr", "importlauf", "n:1", True, False, "Änderung in diesem Lauf"),
    ("importaenderung", "dokument_id", "*", "n:1", True, False, "Geändertes Dokument der Sammlung in importaenderung.sammlung"),
    ("befund", "dokument_id", "*", "n:1", True, False, "Befund zu einem Dokument der Sammlung in befund.sammlung"),
]

# Für die Diagramme: Bereiche mit je einem eigenen ER-Diagramm (jede Entität genau einmal). Verweise in einen anderen
# Bereich erscheinen dort mit dem Ziel als leerem Kasten.
ER_BEREICHE = {
    "Werkzeuge und Stammdaten": ["kpw", "komponenten", "verbrauch", "werkzeuglisten", "ncmaschinen", "ncprogramme"],
    "Exemplar, Ersatz und Messen": ["aufnahmen", "exemplare", "anforderungen", "messauftraege"],
    "Auftrag und Maschine": ["auftraege", "montagen", "einsaetze", "uebertragungen"],
    "Lager, Rüsten, Controlling": ["orte", "kisten", "vorrichtungen", "fotos", "lagerbelege", "preise", "rueckmeldungen"],
    "Verwaltung (Tabellen)": ["benutzer", "sitzung", "buchungen", "importlauf", "importaenderung", "befund"],
}

I("DQ_DQ27", "Datenqualitaetsregel", "DQ27 Verweis ins Leere",
  [("schwere", "warnung"), ("zustaendig", R("Rolle_Admin"))], status="dokumentiert")
I("Regel_Verweise", "Plausibilitaetspruefung", "Verweise zwischen Sammlungen (ER-Modell)",
  [("regel", "Jeder Verweis zwischen Sammlungen steht in BEZIEHUNGEN (quelle.py) mit Ziel, Kardinalität und Bedeutung. "
             "Daraus entstehen das ER-Diagramm und die Regel DQ27 „Verweis ins Leere“. Jedes Feld …_id, …_nr oder uid ist "
             "eigener Schlüssel, Verweis oder externer Schlüssel (EXTERNE_SCHLUESSEL); die automatische Prüfung erzwingt das.")],
  status="bestätigt", notiz="17.12.2026 (Bereich 2/3). Grundlage für echte Fremdschlüssel, wenn FINDUS Prodat ablöst.")
OFFEN += [
    "ER-Modell: Feld „ort“ ist mehrdeutig (Lagerort, Rüstkiste oder Maschinennummer) – beim Umbau der Dokumentfelder trennen "
    "(ort_id / kiste_nr / maschine_nr) oder als Typ + Kennung speichern.",
]

# =================================================================== 18.12.2026: Pilot-eigenes Format (Lokale Festplatte)
I("Zoller_Pilot_Format", "Datenschnittstelle", "Pilot-Format Data/SettingSheet (Ausgabe über Lokale Festplatte)",
  [("bedeutung", "Komplettes Einrichteblatt wie Pilot es intern führt: SettingSheet mit Adapter (AdapterId, AdapterType, Kalibrierung), "
                 "Machine (MachineId, PostProcessorId, CommunicationDevice), ToolList/ToolInList/Tool (ToolId, DuploNo, ValueFacturingTFK1–3, "
                 "UsedAdapterId, UsedAdapterName) und Step (ZNominal/XNominal, ZActual/XActual als Radius, RadiusActual, Angle1/2Actual, "
                 "MeasureStartTime/EndTime, MeasureResult mit IsToleranceOk). Postprozessor 'ValueFacturing XML' = Zoller.Dnc.Formatter.XMLReinhausen.XMLReinhausenFormatter; "
                 "Kommunikation 'Lokale Festplatte' = File.LocalHarddisk.")],
  status="bestätigt", notiz="Dateien XMLReinhausenFormatter_1/2.xml vom Hyperion 7229, Test 90000001 (17.12.2026); server._pilot_nach_ist liest es.")

# =================================================================== 18.12.2026 (3): Messauftrag wie VF (Bereich 6)
for i in I_:
    if i["id"] == "Regel_ZollerSchneidenform":
        i["label"] = "Messauftrag nur mit gültiger Schneidenform"
        i["props"] = [("regel", "CES = WinTool-Fokus ohne führende Null (VF reicht den Fokus 1:1 durch, ZollerSchneidenForm.js). „05“ zeigt Pilot "
                                "als „SF 05“ und bricht beim Messen ab, „5“ läuft. Gültig sind die Pilot-Formen 0–246 ohne 184, 193, 194, 200, 213, "
                                "236, 239–242; sonst und ohne Fokus kein Messauftrag (server.zoller_form).")]
        i["status"] = "bestätigt"
        i["notiz"] = "Tests 90000004–90000007 und VF-Datei 10153/10165 am Hyperion 7229, 18.12.2026."
    if i["id"] == "Zoller_Adapter_7229":
        i["props"] = [("bedeutung", "1 HSK63, 2 BBT30, 10 HSK63, 11 BMT55, 12 BBT30, 13 BMT55 85 mm, 14 BMT55 100 mm, 20 VDI-D25, 60 VDI-30. "
                                    "VF (ZollerAdapterAuswahl.js): 01 HSK-A-063 / 02 HSK-T-063 → 1, 03 BBT30 → 2. Im Einrichteblatt als "
                                    "<Adapter><AdapterId> im Tool, dann vorgewählt.")]
        i["status"] = "bestätigt"
        i["notiz"] = "VF-Datei am Hyperion 18.12.2026; AdapterId/UsedAdapterId direkt am Tool wirken nicht."
I("Regel_ZollerMessmodus", "Plausibilitaetspruefung", "Messmodus je Fertigungsverfahren und Schneidenform",
  [("regel", "Wie VF (ZollerMsrMode.js, vereinfacht): Bohren (WinTool-Klassen 01xxxx, 0301xx, 0303xx) mit Form 5/38/39 und "
             "Drehen (04xxxx/05xxxx) → Measure2dMoveCross, sonst Measure2dCris360. Ohne MsrMode scheitert der Gewindebohrer "
             "(„Fehler im Schneidenablauf“). Sonderfälle (Torus 5012, Planfräser 5003 Focus360Interval, Messprogramme 12/17/19/87) "
             "noch nicht nachgebaut.")],
  status="bestätigt", notiz="server.zoller_messmodus; VF-Datei 10153 (MoveCross) / 10165 (Cris360), 18.12.2026.")
I("Zoller_Pruefschritt", "Datenschnittstelle", "Prüfschritt (IsCheckStep) vor der Messung",
  [("bedeutung", "VF stellt bei Bohrern/Gewindebohrern (VF-Gruppen 1001/1004, Form nicht 4/14/104/21) eine Stufe mit "
                 "IsCheckStep True voran: Ø-Kontrolle knapp hinter der Spitze (10153: Form 57, Cris 360°, Z 147,1, X 4 ±0,1, "
                 "ohne Etikett). Pilot schreibt deren Z = Soll zurück; FINDUS überspringt Prüfschritte beim Einlesen.")],
  status="vorschlag", notiz="Herleitung von Form und Abstand fehlt (VF-Skript nicht im VF-Drop). FINDUS sendet ihn noch nicht.")
OFFEN += [
    "Zoller: Prüfschritt (IsCheckStep) wie VF nachbauen – Herleitung von Schneidenform 57 und 2,9 mm unter der Spitze klären.",
    "Zoller: Z-Toleranzen der VF-Datei (−0,2 / +3) ohne WinTool-Min/Max – Herkunft klären.",
]

# --- 18.12.2026: Excel-Rüstblätter EMCO ausgewertet (docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md)
I("Quelle_ExcelRuestblattEMCO", "Datenschnittstelle", "Excel-Rüstblätter der EMCO-Maschinen (Altbestand Drehen)",
  [("bedeutung", "Zwei Vorlagen: Hyperturn (7193, 7194, 7232: Haupt-/Gegenspindel = Revolver CHAN2, Magazin 1–3 = Frässpindel CHAN1, Sonstiges, Zoller) "
                 "und Duoturn (7158, 7159: CH1/CH2 × Haupt-/Gegenspindel). Kopf: Artikel, Zeichnung/Index, PGM, Maschine/Laufzeit, Rohteil, Spannung je Spindel. "
                 "Tabelle: Platz, Benennung (= Esprit-Werkzeug-ID), Halter, Schneide, Operation, Ausspannlänge (Sonstiges), Bemerkung, Soll-Standzeit (Stk). "
                 "Portal-Block, Prüfmittel, Änderungen. Blatt Zoller überall leer. Lesen: werkzeuge/ruestblatt_excel_lesen.py.")],
  status="dokumentiert", notiz="141 von 165 anonymisierten Blättern ausgewertet, 2115 Werkzeugzeilen. Vorschlag Sammlung ruestplaene (Artikel + Zeichnungsindex + Maschine).")
I("Regel_ExcelSchutzfelder", "Plausibilitaetspruefung", "Excel-Sammeln leert immer den Kunden, mit --streng auch Teilename, Autor, Namen",
  [("regel", "excel_sammeln.py leert neben der Schwärzliste immer den Wert neben „Kunde:“ und die Spalte „Kunde“. Teilename, Ersteller-Kürzel und Namensspalten "
             "bleiben (interne Daten); mit --streng werden auch sie geleert (bei „Autor/Datum:“ bleibt das Datum). ruestblatt_excel_lesen.py übernimmt den Kunden nie.")],
  status="bestätigt", notiz="Entscheidung Anwender 18.12.2026: Kürzel, Teilename und Namen bleiben drin, „es sind ja eh interne Daten“.")
OFFEN[:] = [o for o in OFFEN if not o.startswith("Initialdaten Drehen: Excel-Rüstblätter mit werkzeuge/excel_sammeln.py")]
OFFEN += [
    "Excel-Rüstblätter EMCO: Fragen in docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md Abschnitt 4 (KST bei „DuoTurn“/„HT65“, Bezug mit/ohne Index, Esprit-IDs einheitlich?, Excel weiter pflegen?), danach Import in Sammlung ruestplaene und KPW-Vorschläge Drehen über das Inventar.",
]

# =================================================================== 18.12.2026 (4): Prüfschritt und Standardtoleranzen wie VF
for i in I_:
    if i["id"] == "Zoller_Pruefschritt":
        i["props"] = [("bedeutung", "VF stellt bei Bohrern (VF-Gruppe 1001) und Gewindebohrern (1004) mit WinTool-Form nicht "
                                    "4/14/104/21 eine Stufe IsCheckStep True voran (ZollerCheckStep.js, Global/Common/CheckStep*.js). "
                                    "Bohrer: Form 34, FocusArea.1, Measure2dMoveCenter, CountEdges = Zähne, Z = Z − tan(90° − "
                                    "Spitzenwinkel/2)·Ø/2, X = Ø/2 ±0,05, Messfenster Ø/3 bei Ø < 12. Gewindebohrer: Form 57, "
                                    "Cris 360°, Z = Z − Gewindeanschnitt (WinTool-Komponente ZNOSE) − 1, X = Ø/2 ±0,1, Suchlauf Z aus. "
                                    "Pilot schreibt dessen Z = Soll zurück; FINDUS überspringt Prüfschritte beim Einlesen.")]
        i["status"] = "bestätigt"
        i["notiz"] = ("server.zoller_pruefschritt; geprüft gegen VF-Dateien 59549 (M8) und 59551 (Bohrer Ø 11,5, M12×1,5), "
                      "18.12.2026. Ohne Spitzenwinkel bzw. Anschnitt entfällt der Prüfschritt.")
I("Regel_ZollerStandardtoleranz", "Plausibilitaetspruefung", "Messtoleranzen ohne WinTool-Min/Max",
  [("regel", "Wie VF (LaengenOber/UnterTol.js, QuerOber/UnterTol.js): Fräser/Scheiben/Fasen (5001/5004/5007) Z +3/−0,2, "
             "Eckmesserkopf (5002) Z +0,5/−0,3, Bohren Z −0,2, Drehen Z ±2; X ±0,3 bei 5001/5002/5004/5005. Mit WinTool-"
             "Min/Max gelten diese.")],
  status="bestätigt", notiz="server.zoller_toleranz_standard; VF-Dateien 18.12.2026.")
OFFEN[:] = [o for o in OFFEN if not o.startswith(("Zoller: Prüfschritt (IsCheckStep) wie VF nachbauen",
                                                  "Zoller: Z-Toleranzen der VF-Datei"))]

# =================================================================== 18.12.2026: Rüstpläne (findus/server/ruestplan.py)
WORTSCHATZ += ["vorlage", "fuehrende", "programm", "neuester", "fassung", "ersteller", "laufzeit", "rohteil", "werkstoff",
               "spannungen", "kanal", "seite", "spanndruck", "spannbacken", "backenposition", "distanzstuecke",
               "reduzierbuchsen", "portal", "palette", "spannung", "fertigteil", "backen", "bemerkung", "station", "esprit",
               "halter", "operation", "ausspannlaenge", "angetrieben", "hoechstdrehzahl", "antriebsrichtung", "pruefmittel",
               "zeiss", "aenderungen", "beschreibung", "korrektur", "aenderungsgrund", "werkzeugtraeger", "mitarbeiter",
               "standzeit", "soll", "stueck", "datum"]
WORTSCHATZ[:] = sorted(set(WORTSCHATZ))
FELDER.update({
    "vorlage": ("text", "", "Excel-Vorlage, aus der ein Rüstplan stammt (hyperturn, duoturn, alt)"),
    "fuehrende_quelle": ("text", "", "Wer einen Rüstplan führt: excel (Stufe 1, parallel) oder findus (Stufe 2/3)"),
    "nc_programm": ("objekt", "", "Bezug auf das NC-Programm in der FINDUS-Ablage (nc_nr, ist_abgelegt, nc_index, neuester_index)"),
    "ist_abgelegt": ("wahr", "", "Das NC-Programm liegt in der FINDUS-Ablage (ncprogramme)"),
    "nc_index": ("ganzzahl", "", "Interner Index des NC-Programms an dieser Maschine (ncprogramme.index_je_maschine)"),
    "neuester_index": ("ganzzahl", "", "Höchster interner Index eines NC-Programms über alle Maschinen"),
    "fassung": ("objekt", "", "Inhalt einer Fassung eines Rüstplans (Spannung, Portal, Werkzeuge, Prüfmittel, Änderungen)"),
    "ersteller": ("text", "", "Ersteller und Datum, wie im Rüstblatt eingetragen (interne Daten, Entscheidung Anwender 18.12.2026)"),
    "laufzeit_text": ("text", "", "Laufzeit je Teil, wie im Rüstblatt eingetragen (z. B. „7:00 min“)"),
    "rohteil": ("text", "", "Rohteil (Abmessung, Werkstoff), wie im Rüstblatt eingetragen"),
    "werkstoff": ("text", "", "Werkstoff des Teils"),
    "spannungen": ("liste", "", "Spannung je Kanal und Spindelseite (Spanndruck, Backen, Position, Distanzstücke, Reduzierbuchsen)"),
    "kanal": ("text", "", "Kanal der Steuerung: CH1 (Frässpindel/oberer Revolver) oder CH2 (Revolver)"),
    "seite": ("text", "", "Spindelseite: HSP (Hauptspindel) oder GSP (Gegenspindel)"),
    "spanndruck": ("text", "", "Spanndruck, wie eingetragen (z. B. „22 bar“)"),
    "spannbacken": ("text", "", "Spannbacken bzw. Spannmittel"),
    "backenposition": ("text", "", "Position der Backen"),
    "distanzstuecke": ("text", "", "Distanzstücke"),
    "reduzierbuchsen": ("text", "", "Reduzierbuchsen"),
    "portal": ("objekt", "", "Portallader: palette, rohteil_spannung, fertigteil_spannung"),
    "palette": ("text", "", "Palette bzw. Teileträger des Portals"),
    "rohteil_spannung": ("objekt", "", "Spannung des Rohteils am Portal (backen, distanzstuecke, bemerkung)"),
    "fertigteil_spannung": ("objekt", "", "Spannung des Fertigteils am Portal (backen, distanzstuecke, bemerkung)"),
    "backen": ("text", "", "Backen (Greifer, Spannfutter)"),
    "bemerkung": ("text", "", "Freitext-Bemerkung"),
    "station": ("ganzzahl", "", "Station am Revolver (1–12); Platz 13–24 = zweiter Platz derselben Station"),
    "werkzeugtraeger": ("text", "", "revolver oder magazin"),
    "esprit_name": ("text", "", "Werkzeugname in Esprit (Benennung im Rüstblatt, z. B. HSP_W) – beschreibt die Rolle, nicht ein bestimmtes Werkzeug"),
    "halter": ("text", "", "Halter, wie im Rüstblatt eingetragen (Freitext, später Komponente)"),
    "schneide": ("text", "", "Schneide/Wendeplatte/Bohrer, wie im Rüstblatt eingetragen (Freitext, später Komponente)"),
    "operation": ("text", "", "Arbeitsschritt des Werkzeugs (aussen schruppen, Bohren axial …)"),
    "ausspannlaenge_mm": ("zahl", "mm", "Ausspannlänge"),
    "ist_angetrieben": ("wahr", "", "Angetriebenes Werkzeug (AGW)"),
    "hoechstdrehzahl": ("ganzzahl", "", "Höchstdrehzahl eines angetriebenen Halters in 1/min"),
    "antriebsrichtung": ("text", "", "axial oder radial (angetriebenes Werkzeug)"),
    "standzeit_text": ("text", "", "Standzeit, wie eingetragen"),
    "soll_standzeit_stueck": ("zahl", "stueck", "Soll-Standzeit in Stück (Regel_SollStandzeitRuestblatt)"),
    "pruefmittel": ("liste", "", "Mess- und Prüfmittel (Freitext je Eintrag)"),
    "hat_zeiss_messprogramm": ("wahr", "", "Für das Teil gibt es ein Zeiss-Messprogramm"),
    "aenderungen": ("liste", "", "Änderungen am Rüstplan bzw. Programm (datum_text, maschine_nr, aenderungsgrund, beschreibung, korrektur, ergebnis, mitarbeiter_kuerzel)"),
    "datum_text": ("text", "", "Datum, wie eingetragen (nicht normiert)"),
    "aenderungsgrund": ("text", "", "Grund einer Änderung (Oberfläche, Maß, Laufzeit …)"),
    "beschreibung": ("text", "", "Beschreibung (Freitext)"),
    "korrektur": ("text", "", "Durchgeführte Korrektur"),
    "mitarbeiter_kuerzel": ("text", "", "Kürzel aus dem Rüstblatt (interne Daten, Entscheidung Anwender 18.12.2026)"),
})
_RP = ["id", "artikel_nr", "zeichnung_nr", "zeichnungsindex", "maschine_nr", "vorlage", "fuehrende_quelle", "aktueller_index",
       "angelegt_am", "geaendert_am", "nc_programm", "nc_programm.nc_nr", "nc_programm.ist_abgelegt", "nc_programm.nc_index",
       "nc_programm.neuester_index", "staende", "staende[].index", "staende[].pruefsumme", "staende[].quelle", "staende[].datei",
       "staende[].erfasst_am", "staende[].nc_index", "staende[].fassung"]
_RP += ["staende[].fassung." + f for f in (
    "teilename", "ersteller", "nc_nr", "laufzeit_text", "rohteil", "werkstoff", "maschine_text", "spannungen", "portal",
    "werkzeuge", "pruefmittel", "hat_zeiss_messprogramm", "aenderungen",
    "spannungen[].kanal", "spannungen[].seite", "spannungen[].spanndruck", "spannungen[].spannbacken",
    "spannungen[].backenposition", "spannungen[].distanzstuecke", "spannungen[].reduzierbuchsen",
    "portal.palette", "portal.rohteil_spannung", "portal.fertigteil_spannung",
    "portal.rohteil_spannung.backen", "portal.rohteil_spannung.distanzstuecke", "portal.rohteil_spannung.bemerkung",
    "portal.fertigteil_spannung.backen", "portal.fertigteil_spannung.distanzstuecke", "portal.fertigteil_spannung.bemerkung",
    "werkzeuge[].kanal", "werkzeuge[].werkzeugtraeger", "werkzeuge[].seite", "werkzeuge[].platz", "werkzeuge[].station",
    "werkzeuge[].esprit_name", "werkzeuge[].halter", "werkzeuge[].schneide", "werkzeuge[].operation", "werkzeuge[].bemerkung",
    "werkzeuge[].ausspannlaenge_mm", "werkzeuge[].ist_angetrieben", "werkzeuge[].hoechstdrehzahl", "werkzeuge[].antriebsrichtung",
    "werkzeuge[].standzeit_text", "werkzeuge[].soll_standzeit_stueck",
    "aenderungen[].datum_text", "aenderungen[].maschine_nr", "aenderungen[].aenderungsgrund", "aenderungen[].beschreibung",
    "aenderungen[].korrektur", "aenderungen[].ergebnis", "aenderungen[].mitarbeiter_kuerzel")]
DOKUMENTFELDER["ruestplaene"] = {p: p for p in _RP}
ENTITAETEN["ruestplaene"] = ("id", "Rüstplan je Artikel + Zeichnungsindex + Maschine mit Fassungen (interner Index); Stufe 1 aus Excel")
ER_BEREICHE["Lager, Rüsten, Controlling"].append("ruestplaene")
BEZIEHUNGEN += [
    ("ruestplaene", "nc_programm.nc_nr", "ncprogramme", "n:1", False, False, "Rüstplan gehört zu diesem NC-Programm (falls abgelegt)"),
    ("ruestplaene", "staende[].fassung.nc_nr", "ncprogramme", "n:1", False, False, "Programmnummer, wie im Rüstblatt eingetragen"),
    ("ruestplaene", "maschine_nr", "prodat_maschine", "n:1", False, False, "Rüstplan gilt für diese Maschine („?“ = unbekannt)"),
    ("ruestplaene", "artikel_nr", "prodat_artikel", "n:1", True, False, "Rüstplan für diesen Artikel"),
]

C("Ruestplan", "Rüstplan", None, "findus",
  "Was beim Rüsten eines Artikels an einer Maschine gilt: Spannung je Kanal/Spindel, Werkzeuge je Platz (Revolver mit 12 Stationen, innen 1–12, "
  "außen 13–24; Magazin der Frässpindel), Ausspannlänge, Soll-Standzeit, Portal, Prüfmittel, Änderungen. Schlüssel Artikel + Zeichnungsindex + Maschine + NC-Programm. "
  "Fassungen mit internem Index; jede Fassung merkt sich den internen Index des NC-Programms an der Maschine. Sammlung ruestplaene (ruestplan.py).",
  synonyme=["Rüstblatt (Excel)", "Einrichteblatt"], verwechsle=["Ruestblatt"], status="bestätigt")
I("Regel_RuestplanBezug", "Plausibilitaetspruefung", "Rüstplan: Zeichnungsindex und interner Index",
  [("regel", "Ein Rüstplan gilt für Artikel + Zeichnungsindex + Maschine + NC-Programm. Jede inhaltlich neue Fassung erhöht den internen Index des Rüstplans; "
             "jede Fassung trägt den internen Index des NC-Programms an dieser Maschine. Zeigt die Maschine heute einen anderen NC-Index oder verlangt der Auftrag "
             "einen anderen Zeichnungsindex, weist die Rüstansicht darauf hin. Unbekannte Maschine = „?“ im Schlüssel, künftig beim Rüsten festhalten.")],
  status="bestätigt", notiz="Anwender 18.12.2026 („unbedingt Zeichnungsindex und internen Index berücksichtigen“). NC-Nummer im Schlüssel wegen mehrerer Aufspannungen je Artikel und Maschine.")
I("Regel_RevolverDarstellung", "Plausibilitaetspruefung", "Revolver im Maßstab, Annahmen sichtbar",
  [("regel", "Der Rüstplan zeigt den Revolver in Spindelrichtung und die gewählte Station von der Seite (Hauptspindel links, Gegenspindel rechts). "
    "Werkzeugmaße kommen aus dem Rüstblatt (Schaft, Platte, Ø, Ausspannlänge) und aus den KPW-Maßen; was fehlt, wird als angenommen ausgewiesen. "
    "Scheibe und Halterkörper sind Typmaße (BMT55). Die Darstellung ist keine Kollisionsprüfung.")],
  status="Vorschlag", notiz="Umgesetzt 18.12.2026 in index.html (rpTeil, rpRevolver, rpStation, rpMagSkizze).")
I("Regel_RuestplanStufen", "Plausibilitaetspruefung", "Weg von Excel zum digitalen Rüstplan",
  [("regel", "Stufe 1: Excel führt, FINDUS übernimmt jede neue Fassung (fuehrende_quelle = excel). Stufe 2: je Plan „Ab jetzt führt FINDUS“ – Excel-Importe "
             "werden ignoriert, Pflege in FINDUS, Ausdruck als Tabelle. Stufe 3: nur digital in der Rüstumgebung (Revolver als Bild mit anklickbaren Plätzen, später per Scan).")],
  status="bestätigt", notiz="Zielbild Anwender 18.12.2026: „komplett von Excel weg und alles über FINDUS abbilden“.")
I("Befund_EspritNameKeineID", "Plausibilitaetspruefung", "Esprit-Werkzeugname ist keine Werkzeug-ID",
  [("regel", "Die Benennung im Rüstblatt (Esprit, z. B. HSP_W) beschreibt die Rolle eines Werkzeugs, nicht ein bestimmtes Werkzeug: HSP_W kommt 98-mal mit 65 "
             "verschiedenen Halter/Schneide-Kombinationen vor, nur 9 von 168 häufigen Namen sind eindeutig. KPW Drehen daher aus Halter + Schneide ableiten; "
             "esprit_name bleibt Zusatzangabe.")],
  status="dokumentiert", notiz="Auswertung 18.12.2026, docs/analysen/EXCEL-RUESTBLAETTER-EMCO.md.")
OFFEN[:] = [o for o in OFFEN if not o.startswith("Excel-Rüstblätter EMCO: Fragen in docs/analysen")]
OFFEN += [
    "Rüstplan Stufe 2: Bearbeiten in FINDUS (Platz belegen, Spannung, Standzeit, Maschine als Pflichtfeld) und Druck als Tabelle wie das Excel.",
    "Rüstplan Stufe 3: Scan am Revolver (Chip → Platz) gegen den Rüstplan prüfen, Verbindung zum Einbau per Scan.",
    "Rüstplan: KPW-Vorschläge Drehen aus Halter + Schneide über das Inventar (komponenten.py).",
]

I("Regel_NCNummerDrehen", "Plausibilitaetspruefung", "NC-Nummern Drehen wie beim Fräsen",
  [("regel", "Auch beim Drehen (EMCO) heißen NC-Programme künftig zwei Buchstaben der kinematischen Gruppe + 5 Ziffern (wie AJ00033 beim Fräsen). "
             "Die NC-Nummer ist Teil des Rüstplan-Schlüssels und trägt den internen Index. Alte Nummern aus den Excel-Rüstblättern (1000035656_RST7 …) "
             "bleiben lesbar; der Rüstplan weist auf sie hin. Hyperturn 7193/7194/7232 = Gruppe AU (laut VF); Gruppe für Duoturn 7158/7159 und Twin 7072 offen.")],
  status="bestätigt", notiz="Anwender 18.12.2026.")
OFFEN += [
    "Esprit-Werkzeugnamen: Anwender möchte auch beim Drehen echte Werkzeug-IDs (wie KPW-Nummern beim Fräsen) statt Rollennamen wie HSP_W – klärt er mit der Programmierung (18.12.2026).",
    "Kinematische Gruppe (2 Buchstaben) für Duoturn 7158/7159 und Twin 7072 festlegen (Hyperturn = AU).",
]


# =================================================================== 18.12.2026: Messtaster (findus/server/messtaster.py, docs/MESSTASTER.md)
WORTSCHATZ += ["element", "elementart", "hersteller", "material", "form", "gewicht", "hoechstgewicht", "gewinde", "ein", "anschluesse",
               "antastrichtung", "kugel", "messlaenge", "schaft", "konfiguration", "wechselteller", "verlaengerungen", "wuerfel",
               "staebe", "schrauben", "stueckliste", "antastelemente", "antastelement", "system", "schluessel", "exemplar",
               "kalibrierintervall", "kalibrierungen", "kalibriert", "effektiv", "formabweichung", "wechsel", "alt", "betrifft",
               "messmaschine", "taster", "systeme", "bemerkung"]
WORTSCHATZ[:] = sorted(set(WORTSCHATZ))
FELD_GLOSSAR.update({"g": "Gramm", "tage": "Tage"})
FELDER.update({
    "element_nr": ("text", "", "Bestellnummer des Herstellers eines Tasterelements (Schlüssel des Katalogs taster_elemente)"),
    "elementart": ("text", "", "Art eines Tasterelements: wechselteller, verlaengerung, wuerfel, taststift, schraube"),
    "hersteller": ("text", "", "Hersteller eines Bauteils (Standard Zeiss)"),
    "material": ("text", "", "Werkstoff eines Tasterelements (z. B. Titan, Kohlefaser)"),
    "form": ("text", "", "Bauform eines Taststifts (gerade, Zylinder …)"),
    "gewicht_g": ("zahl", "g", "Gewicht in Gramm"),
    "hoechstgewicht_g": ("zahl", "g", "Höchstgewicht, das ein Wechselteller tragen darf (Summe aller Elemente)"),
    "gewinde_ein": ("text", "", "Gewinde-Anschluss zur Maschine hin; passt nur an das Gewinde nach außen (gewinde_aus) des vorigen Gliedes"),
    "gewinde_aus": ("text", "", "Gewinde-Anschluss nach außen, vom Sensor weg"),
    "anschluesse": ("liste", "", "Anschlüsse eines Würfels je Richtung (antastrichtung, gewinde)"),
    "gewinde": ("text", "", "Gewinde eines Würfel-Anschlusses (z. B. M2)"),
    "antastrichtung": ("text", "", "Richtung eines Antastelements bzw. Würfel-Anschlusses: -Z, +Y, +X, -Y, -X"),
    "kugel_durchmesser_mm": ("zahl", "mm", "Durchmesser der Tastkugel (Nennwert)"),
    "messlaenge_mm": ("zahl", "mm", "Messlänge eines Taststifts"),
    "schaft_durchmesser_mm": ("zahl", "mm", "Durchmesser des Schafts eines Taststifts"),
    "system_nr": ("text", "", "Nummer eines Tastersystems (z. B. Zeiss QT42001 oder FINDUS TS-00001)"),
    "schluessel": ("text", "", "Kurzschlüssel einer Konfiguration: gleiche Elemente in gleicher Richtung = gleicher Schlüssel"),
    "konfiguration": ("objekt", "", "Aufbau eines Tasters: wechselteller, verlaengerungen, wuerfel, staebe, schrauben"),
    "wechselteller": ("text", "", "Element_nr des Wechseltellers einer Konfiguration"),
    "verlaengerungen": ("liste", "", "Element_nr der Verlängerungen, von der Maschine weg"),
    "wuerfel": ("text", "", "Element_nr des Würfels (leer = Einzeltaster)"),
    "staebe": ("liste", "", "Taststifte einer Konfiguration (antastrichtung, element_nr)"),
    "schrauben": ("liste", "", "Schrauben einer Konfiguration; mit antastrichtung verschließen sie einen freien Würfelanschluss"),
    "stueckliste": ("liste", "", "Stückliste eines Tasters: position, elementart, element_nr, bezeichnung, antastrichtung"),
    "antastelemente": ("liste", "", "Antastelemente (Taststifte) eines Tastersystems mit Nummer, Name (1_-Z), Richtung, Kugel-Ø"),
    "antastelement_nr": ("ganzzahl", "", "Nummer eines Antastelements innerhalb eines Tasters (1, 2, 3 …)"),
    "exemplar_nr": ("text", "", "Nummer eines Messtaster-Exemplars (TE-00001)"),
    "kalibrierintervall_tage": ("ganzzahl", "tage", "Nach wie vielen Tagen eine Kalibrierung fällig wird (leer = nie fällig)"),
    "kalibrierungen": ("liste", "", "Kalibrierhistorie eines Messtasters, ein Eintrag je Antastelement und Lauf"),
    "kalibriert_am": ("zeitpunkt", "", "Zeitpunkt einer Kalibrierung"),
    "messmaschine_nr": ("text", "", "Messmaschine (Kostenstellen-Nummer), an der kalibriert wurde"),
    "durchmesser_effektiv_mm": ("zahl", "mm", "Effektiver Kugeldurchmesser aus der Kalibrierung"),
    "formabweichung_mm": ("zahl", "mm", "Formabweichung der Kugel aus der Kalibrierung"),
    "wechsel": ("liste", "", "Wechselhistorie eines Messtasters (getauschte Elemente mit Grund)"),
    "wechsel_am": ("zeitpunkt", "", "Zeitpunkt eines Elementwechsels"),
    "element_nr_alt": ("text", "", "Element_nr vor dem Wechsel"),
    "element_nr_neu": ("text", "", "Element_nr nach dem Wechsel"),
    "betrifft": ("text", "", "Welche Kalibrierung ein Wechsel ungültig macht: alle oder der Name eines Antastelements (z. B. 3_+X)"),
    "messprogramm_nr": ("text", "", "Name bzw. Nummer eines Zeiss-Messprogramms (Schlüssel von taster_bedarf)"),
    "systeme": ("liste", "", "Tastersysteme, die ein Messprogramm braucht (system_nr, bemerkung)"),
})
_TEL = ["element_nr", "elementart", "bezeichnung", "hersteller", "material", "form", "ist_aktiv", "laenge_mm", "gewicht_g", "notiz",
        "gewinde_ein", "gewinde_aus", "hoechstgewicht_g", "kugel_durchmesser_mm", "messlaenge_mm", "schaft_durchmesser_mm",
        "anschluesse", "anschluesse[].antastrichtung", "anschluesse[].gewinde", "angelegt_am", "geaendert_am"]
_KONF = ["konfiguration", "konfiguration.wechselteller", "konfiguration.verlaengerungen", "konfiguration.wuerfel",
         "konfiguration.staebe", "konfiguration.schrauben"]
_TSY = ["system_nr", "bezeichnung", "schluessel", *_KONF, "stueckliste", "stueckliste[].position", "stueckliste[].elementart",
        "stueckliste[].element_nr", "stueckliste[].bezeichnung", "stueckliste[].antastrichtung", "antastelemente",
        "antastelemente[].antastelement_nr", "antastelemente[].name", "antastelemente[].antastrichtung", "antastelemente[].element_nr",
        "antastelemente[].kugel_durchmesser_mm", "antastelemente[].messlaenge_mm", "gewicht_g", "ist_aktiv", "notiz",
        "angelegt_am", "geaendert_am"]
_TEX = ["exemplar_nr", "system_nr", *_KONF, "ort", "status", "ist_aktiv", "kalibrierintervall_tage", "notiz", "kalibrierungen",
        "kalibrierungen[].kalibriert_am", "kalibrierungen[].antastelement_nr", "kalibrierungen[].durchmesser_effektiv_mm",
        "kalibrierungen[].formabweichung_mm", "kalibrierungen[].messmaschine_nr", "wechsel", "wechsel[].wechsel_am",
        "wechsel[].position", "wechsel[].elementart", "wechsel[].element_nr_alt", "wechsel[].element_nr_neu", "wechsel[].grund",
        "wechsel[].betrifft", "wechsel[].notiz", "angelegt_am", "geaendert_am"]
_TBE = ["messprogramm_nr", "bezeichnung", "maschine_nr", "systeme", "systeme[].system_nr", "systeme[].bemerkung", "angelegt_am", "geaendert_am"]
for _c, _p in (("taster_elemente", _TEL), ("taster_systeme", _TSY), ("taster_exemplare", _TEX), ("taster_bedarf", _TBE)):
    DOKUMENTFELDER[_c] = {p: p for p in _p}
ENTITAETEN.update({
    "taster_elemente": ("element_nr", "Tasterelement (Wechselteller, Verlängerung, Würfel, Taststift, Schraube) mit Hersteller-Bestellnummer und Gewinde-Anschlüssen"),
    "taster_systeme": ("system_nr", "Tastersystem (Rezept wie ein KPW): Stückliste der Elemente und Antastelemente (1_-Z …)"),
    "taster_exemplare": ("exemplar_nr", "Vorhandener Messtaster mit Ort, Status, Kalibrierhistorie je Antastelement und Wechselhistorie (ohne RFID)"),
    "taster_bedarf": ("messprogramm_nr", "Welche Tastersysteme ein Zeiss-Messprogramm braucht"),
})
EXTERNE_SCHLUESSEL["antastelement_nr"] = ""
ER_BEREICHE["Messtaster"] = ["taster_elemente", "taster_systeme", "taster_exemplare", "taster_bedarf"]
BEZIEHUNGEN += [
    ("taster_systeme", "stueckliste[].element_nr", "taster_elemente", "n:1", True, True, "Dieses Element steckt im Tastersystem"),
    ("taster_systeme", "antastelemente[].element_nr", "taster_elemente", "n:1", True, True, "Taststift des Antastelements"),
    ("taster_systeme", "konfiguration.wechselteller", "taster_elemente", "n:1", True, True, "Wechselteller des Systems"),
    ("taster_systeme", "konfiguration.wuerfel", "taster_elemente", "n:1", False, True, "Würfel des Systems (leer bei Einzeltaster)"),
    ("taster_exemplare", "system_nr", "taster_systeme", "n:1", True, True, "Exemplar dieses Tastersystems"),
    ("taster_exemplare", "konfiguration.wechselteller", "taster_elemente", "n:1", True, True, "Aktueller Wechselteller (nach Wechseln)"),
    ("taster_exemplare", "kalibrierungen[].messmaschine_nr", "prodat_maschine", "n:1", False, False, "Kalibriert an dieser Messmaschine"),
    ("taster_bedarf", "systeme[].system_nr", "taster_systeme", "n:1", True, True, "Das Messprogramm braucht dieses Tastersystem"),
    ("taster_bedarf", "maschine_nr", "prodat_maschine", "n:1", False, False, "Messmaschine des Messprogramms"),
]

C("Tastersystem", "Tastersystem (Messtaster-Rezept)", None, "findus",
  "Aufbau eines Zeiss-Messtasters aus Tasterelementen: Wechselteller, Verlängerungen, Würfel mit Taststiften je Richtung (Sterntaster) oder ein einzelner "
  "Taststift. Hat Antastelemente mit Nummer und Richtungsname (1_-Z, 2_+Y, 3_+X, 4_-Y, 5_-X). Gleiche Elemente in gleicher Richtung ergeben dasselbe System. "
  "Sammlung taster_systeme (messtaster.py), angelegt über den Konfigurator.",
  synonyme=["Taster-Konfiguration", "Sterntaster (wenn mit Würfel)"], verwechsle=["Komplettwerkzeug"], status="Vorschlag")
C("Messtaster", "Messtaster (Exemplar)", None, "findus",
  "Ein vorhandener Taster eines Tastersystems, ohne RFID über seine Nummer (TE-00001) geführt: Ort (Lagerort oder Messmaschine), Status (frei, im Einsatz, "
  "gesperrt, ausgemustert), Kalibrierhistorie je Antastelement, Wechselhistorie. Sammlung taster_exemplare.", synonyme=["Taster-Exemplar"], status="Vorschlag")
I("Regel_TasterPasspruefung", "Plausibilitaetspruefung", "Messtaster: Passprüfung im Konfigurator",
  [("regel", "Aufbau von der Maschine weg: Wechselteller → Verlängerungen → Würfel mit Taststiften je Richtung, oder ein Taststift. Das Gewinde nach außen eines Gliedes "
             "muss zum Gewinde nach innen des nächsten passen (Groß-/Kleinschreibung und Leerzeichen zählen nicht); ein Würfel hat je Richtung einen eigenen Anschluss, "
             "jede Richtung höchstens einmal; das Gesamtgewicht darf das Höchstgewicht des Wechseltellers nicht übersteigen (nur geprüft, wenn dort eingetragen). "
             "Ein Wechsel im Betrieb muss ebenso passen und dieselbe Art haben.")],
  status="Vorschlag", notiz="Umgesetzt 18.12.2026 in messtaster.pruefen(); der Katalog (Gewinde je Element) kommt aus dem Zeiss-Konfigurator-Export, Anwender pflegt ihn.")
I("Regel_TasterKalibrierung", "Plausibilitaetspruefung", "Messtaster: Kalibrierstand je Antastelement",
  [("regel", "Je Antastelement zählt die letzte Kalibrierung. Status: ok; fällig (Intervall in Tagen abgelaufen, nur wenn ein Intervall eingetragen ist); "
             "nach_wechsel (seit einem Wechsel nicht neu kalibriert – bei einem Taststift nur dieses Antastelement, bei Wechselteller, Verlängerung, Würfel und Schraube alle); "
             "nie. Ein Messtaster ist für ein Messprogramm verfügbar, wenn er frei ist (oder an der Messmaschine des Programms im Einsatz) und alle Antastelemente ok sind. "
             "Ein Ø effektiv, der um mehr als 5 % (mindestens 0,05 mm) vom Kugel-Ø abweicht, wird als Tippfehler abgelehnt, außer bewusst bestätigt.")],
  status="Vorschlag", notiz="Umgesetzt 18.12.2026 in messtaster.kalibrierstatus(); Kalibrierintervall und Plausibilitätsgrenze mit dem Messraum abstimmen.")
I("Regel_TasterOhneRFID", "Plausibilitaetspruefung", "Messtaster ohne Chip: Nummer eintippen oder aus der Liste wählen",
  [("regel", "Messtaster tragen keinen RFID-Chip und kein QR-Etikett (Entscheidung Anwender 18.12.2026). Gefunden werden sie über die Nummer (TE-00001) in der Liste; "
             "Systemnummern sind die Zeiss-Nummer (z. B. QT42001) oder TS-00001 fortlaufend. Nicht gespeichert wird, wer kalibriert oder gewechselt hat (Journal nur mit Kürzel).")],
  status="bestätigt", notiz="Anwender 18.12.2026.")
OFFEN += [
    "Messtaster: Katalog der Tasterelemente aus dem Zeiss-Konfigurator-Export (Tasterelemente.xlsx) einlesen – bisher legt der Messraum Elemente von Hand an; Gewinde je Element und Höchstgewicht je Wechselteller aus dem Zeiss-Katalog bestätigen.",
    "Messtaster: Zuordnung der alten Tasternamen (probe_mapping.csv, 43 Systeme) zu neuen Systemnummern QT42xxx einlesen; sind die QT42xxx feste Stammnummern?",
    "Messtaster: Kalibrierintervall je Taster (heute leer = nie fällig) und Plausibilitätsgrenze für Ø effektiv mit dem Messraum festlegen; Rechte (heute nur QS und Admin) → Bereich 16.",
    "Messtaster: Kalibrierergebnisse aus der Zeiss-Software (Calypso?) automatisch übernehmen statt von Hand eintragen; Liste der Messmaschinen (KST).",
]
