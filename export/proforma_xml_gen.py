#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LUNA – Lösung für Ursprung, Nachweise und Ausfuhr
=================================================
Zoll-/Export-Werkzeug von Kreyenberg (Schwester zu FINDUS).
Erzeugt Proforma-Rechnungen (Nachweise) und ATLAS-Ausfuhranmeldungen (Ausfuhr).
Die dritte Säule – Ursprung / Langzeitlieferantenerklärungen – ist als Ausbau
vorgesehen (siehe claude/export/export-generator-konzept.md).

Erzeugt aus EINER Lieferschein-/Sendungs-JSON beide Ausgaben:
  1. Proforma-Rechnung als PDF (Kreyenberg-Layout)
  2. ATLAS-Ausfuhranmeldung als DEXPDF-XML (AES 3.0, IAA-Plus-Upload)

Beide Ausgaben stammen aus derselben Positionsliste. Die Proforma listet
jede Position einzeln; die XML aggregiert die Positionen je Artikel zu
GoodsItems (Summe aus Wert, Netto-/Rohmasse, Packstücken).

Datenfluss (Zielbild):
  Prodat  --SQL(Lieferschein)-->  JSON  --dieses Skript-->  Proforma.pdf + Ausfuhr.xml
Netto-Gewichte werden aus dem Artikelgewicht × Menge berechnet; manuell
bleiben nur Verpackungsmaße und Rohgewicht (sowie Gestellungszeiten).

Aufruf:
  python3 proforma_xml_gen.py sendung.json --out-dir ./ausgabe
Optionen:
  --nummer PR26-00060   feste Proforma-Nummer (sonst: aus Zähler, s. --counter)
  --counter pr_zaehler.json   Zählerdatei für fortlaufende Nummern
  --no-pdf / --no-xml   einzelne Ausgabe unterdrücken
"""

import argparse
import datetime as _dt
import json
import os
import re
from decimal import Decimal, ROUND_HALF_UP

# ----------------------------------------------------------------------------
# Konstanten – bei jeder Schweiz-Ausfuhr gleich (einmal pflegen)
# ----------------------------------------------------------------------------
ABSENDER = {
    "name": "Kreyenberg GmbH",
    "strasse": "Oststraße 51-53",
    "plz": "22844",
    "ort": "Norderstedt",
    "land": "DE",
    "eori": "DE6922635",
    "subsidiary": "0000",
    "zeile_oben": "Kreyenberg GmbH – Oststr. 51-53 – 22844 Norderstedt",
    "mail": "info@kreyenberg.eu",
    "tel": "+49 40 521 96 70",
}

ZOLLSTELLE_AUSFUHR = "DE006156"   # CustomsOfficeOfExport / MessageRecipient
ZOLLSTELLE_AUSGANG = "DE004055"   # CustomsOfficeOfExitDeclared

# Fußzeile (rechtlich) – erscheint auf jeder Proforma-Seite
FOOT_LEGAL = ("Sitz: Norderstedt     Amtsgericht: Kiel HRB 1241 NO     "
              "USt-IdNr.: DE814921738     St.-Nr.: 11/290/16462     "
              "Geschäftsführung: Clemens Kreyenberg, Jöran Kreyenberg, Justus Kreyenberg")
FOOT_BANK = ("Wir haben unsere Forderungen im Rahmen eines laufenden Factoringverfahrens an die "
             "CommerzFactoring GmbH abgetreten und verkauft. Informationen zum Datenschutz finden "
             "Sie unter: www.commerzfactoring.de/datenschutz\n"
             "Schuldbefreiende Zahlungen sind zu leisten per Überweisung auf folgendes Konto:\n"
             "Kontoinhaber: CommerzFactoring GmbH/ wg. Kreyenberg GmbH\n"
             "IBAN: DE26 2004 0000 0898 7596 00     BIC: COBADEHHXXX")

# Standard-Schlusstexte (überschreibbar per JSON unter "texte")
TEXT_LEISTUNGSDATUM = "Das Lieferscheindatum entspricht dem Leistungsdatum"
TEXT_STEUER = "Es handelt sich um eine steuerfreie Ausfuhrlieferung nach §4 Nr. 1a i.V.m. §6 UStG."
TEXT_REKLAM = ("Mängel an der gelieferten Ware sind binnen einer Woche nach Lieferung anzuzeigen. "
               "Bitte beachten Sie, dass Reklamationen nur unter Angabe der Lieferschein- und "
               "Positionsnummer bearbeitet werden können. Die Ware bleibt bis zur vollständige "
               "Bezahlung unser Eigentum. Erfüllungsort und Gerichtsstand: Norderstedt. Es gelten "
               "unsere allgemeinen Geschäftsbedingungen.")
TEXT_OHNE_UNTERSCHRIFT = "Dieses Dokument wurde elektronisch erstellt und ist ohne Unterschrift gültig."

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
LOGO_DEFAULT = os.path.join(ASSETS, "kreyenberg_logo.png")


# ----------------------------------------------------------------------------
# Hilfsfunktionen
# ----------------------------------------------------------------------------
def d(x):
    """nach Decimal, robust gegen Strings mit Komma."""
    if isinstance(x, str):
        x = x.replace(".", "").replace(",", ".") if re.search(r",\d", x) else x
    return Decimal(str(x))


def eur(betrag, dezimal=2):
    """1234.5 -> '1.234,50' (deutsches Format)."""
    q = Decimal(10) ** -dezimal
    v = d(betrag).quantize(q, rounding=ROUND_HALF_UP)
    s = f"{v:,.{dezimal}f}"                      # 1,234.50
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def iso_date(s):
    """'2026-11-23' -> date; akzeptiert auch date/datetime."""
    if isinstance(s, (_dt.date, _dt.datetime)):
        return s if isinstance(s, _dt.date) else s.date()
    return _dt.date.fromisoformat(str(s)[:10])


def de_date(s):
    return iso_date(s).strftime("%d.%m.%Y")


# ----------------------------------------------------------------------------
# Fortlaufende Proforma-Nummer
# ----------------------------------------------------------------------------
def naechste_nummer(counter_path, jahr=None, praefix="PR", stellen=5):
    """
    Liest/erhöht einen jahresbezogenen Zähler in einer JSON-Datei.
    Format der Nummer: PR<jj>-<00000>, z. B. PR26-00060.
    HINWEIS: nur verlässlich, wenn das Skript an EINER Stelle läuft
    (Webserver/Arbeitsplatz). Für echte Eindeutigkeit besser die
    fortlaufende Nummer aus Prodat übernehmen (Feld 'nummer' der JSON).
    """
    jahr = jahr or _dt.date.today().year
    jj = f"{jahr % 100:02d}"
    stand = {}
    if os.path.exists(counter_path):
        with open(counter_path, "r", encoding="utf-8") as fh:
            stand = json.load(fh)
    letzter = int(stand.get(jj, 0)) + 1
    stand[jj] = letzter
    with open(counter_path, "w", encoding="utf-8") as fh:
        json.dump(stand, fh, indent=2)
    return f"{praefix}{jj}-{letzter:0{stellen}d}"


# ----------------------------------------------------------------------------
# Berechnung je Position / Aggregation je Artikel
# ----------------------------------------------------------------------------
def position_wert(p):
    """G-Preis = Menge × E-Preis."""
    return (d(p["menge"]) * d(p["e_preis"])).quantize(Decimal("0.01"), ROUND_HALF_UP)


def netto_kg(p):
    """Netto-Gewicht der Position = Menge × Artikelgewicht (kg/Stk)."""
    g = p.get("gewicht_stk")
    if g in (None, "", 0):
        return Decimal("0")
    return (d(p["menge"]) * d(g)).quantize(Decimal("0.001"), ROUND_HALF_UP)


def warenbeschreibung(p):
    """
    Baut die descriptionOfGoods für die XML.
    Nutzt 'xml_beschreibung', falls gesetzt, sonst Bausteine.
    """
    if p.get("xml_beschreibung"):
        return p["xml_beschreibung"]
    teile = [f'{p["artikel"]};', p["bezeichnung"] + ",",
             f'Zeichnungsnummer {p.get("zeichnung", "")}'.strip()]
    klammer = f'Warentarifnummer {p["warennummer"]}'
    if p.get("zusatz"):
        klammer += f', {p["zusatz"]}'
    text = " ".join(teile) + f" ({klammer})"
    if p.get("dual_use_hinweis", True):
        text += " Insofern kein DUAL-USE"
    return text


def artikel_gruppen(positionen):
    """
    Gruppiert Positionen je (warennummer, hs6, kn) für die XML-GoodsItems.
    Summiert Wert (statistischer Wert), Netto- und Rohmasse, Packstücke.
    Rohmasse/Packstücke kommen aus den Positionsangaben (manuell gepflegt).
    """
    reihenfolge = []
    gruppen = {}
    for p in positionen:
        wn = str(p["warennummer"]).replace(" ", "")
        schluessel = (wn, p.get("artikel"))
        if schluessel not in gruppen:
            gruppen[schluessel] = {
                "warennummer": wn,
                "hs6": wn[:6],
                "kn": wn[6:8] or "00",
                "ursprung": p.get("ursprung", "DE"),
                "region": p.get("region", "01"),
                "req_proc": p.get("verfahren", "10"),
                "prev_proc": p.get("vorverfahren", "00"),
                "beschreibung": warenbeschreibung(p),
                "wert": Decimal("0"),
                "netto": Decimal("0"),
                "roh": Decimal("0"),
                "packstuecke": 0,
                "packmittel": p.get("packmittel", "DH"),
                "marks": p.get("masse", ""),
            }
            reihenfolge.append(schluessel)
        g = gruppen[schluessel]
        g["wert"] += position_wert(p)
        g["netto"] += netto_kg(p)
        g["roh"] += d(p.get("rohmasse", 0))
        g["packstuecke"] += int(p.get("anzahl_packstuecke", 0) or 0)
    return [gruppen[s] for s in reihenfolge]


# ----------------------------------------------------------------------------
# DEXPDF-XML erzeugen (AES 3.0)
# ----------------------------------------------------------------------------
def _esc(s):
    return (str("" if s is None else s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def build_xml(data):
    ex = data.get("export", {})
    emp = data["empfaenger"]
    lb = data.get("lieferbedingungen", {})
    kontakt = ex.get("kontakt", {})
    jetzt = _dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    decl_type = ex.get("declaration_type", "00000100")
    lrn = ex.get("lrn") or (_dt.date.today().strftime("%Y%m%d") + "_01")

    gruppen = artikel_gruppen(data["positionen"])
    gesamt_wert = sum((g["wert"] for g in gruppen), Decimal("0"))
    rohmasse_gesamt = ex.get("grossmasse_gesamt")
    if rohmasse_gesamt in (None, "", 0):
        rohmasse_gesamt = sum((g["roh"] for g in gruppen), Decimal("0"))

    x = ['<?xml version="1.0" encoding="UTF-8"?>', "<DEXPDF>"]
    x.append(f"<preparationDateAndTime>{jetzt}</preparationDateAndTime>")
    x.append(f'<messageIdentification>{_esc(ex.get("message_id", ""))}</messageIdentification>')
    x.append("<messageGroup>EXP</messageGroup>")
    x.append("<messageType>DEXPDF</messageType>")
    x.append("<messageVersion>F.1.0</messageVersion>")
    x.append(f'<MessageSender><identificationNumber>{ABSENDER["eori"]}</identificationNumber>'
             f'<subsidiaryNumber>{ABSENDER["subsidiary"]}</subsidiaryNumber>'
             f"<authenticationNumber>{'0'*25}</authenticationNumber></MessageSender>")
    x.append(f"<MessageRecipient><referenceNumber>{ZOLLSTELLE_AUSFUHR}</referenceNumber></MessageRecipient>")

    x.append("<ExportOperation>")
    x.append(f"<LRN>{_esc(lrn)}</LRN>")
    x.append("<declarationType>EX</declarationType>")
    x.append(f"<exportDeclarationType>{decl_type}</exportDeclarationType>")
    x.append("<partyConstellation>0000</partyConstellation>")
    x.append(f"<declarationSubmissionDateAndTime>{jetzt}</declarationSubmissionDateAndTime>")
    # Gestellung außerhalb (00000200): Zeitfenster
    if ex.get("gestellung_start"):
        x.append(f'<presentationStartDateAndTime>{_esc(ex["gestellung_start"])}</presentationStartDateAndTime>')
    if ex.get("beladung_ende"):
        x.append(f'<loadingEndDateAndTime>{_esc(ex["beladung_ende"])}</loadingEndDateAndTime>')
    x.append(f'<security>{ex.get("security", "0")}</security>')
    x.append(f"<totalAmountInvoiced>{gesamt_wert.quantize(Decimal('0.1'))}</totalAmountInvoiced>")
    x.append(f'<invoiceCurrency>{_esc(data.get("waehrung", "EUR"))}</invoiceCurrency>')
    x.append("</ExportOperation>")

    x.append(f"<CustomsOfficeOfExport><referenceNumber>{ZOLLSTELLE_AUSFUHR}</referenceNumber></CustomsOfficeOfExport>")
    x.append(f"<CustomsOfficeOfExitDeclared><referenceNumber>{ZOLLSTELLE_AUSGANG}</referenceNumber></CustomsOfficeOfExitDeclared>")

    x.append(f'<Declarant><identificationNumber>{ABSENDER["eori"]}</identificationNumber>'
             f'<subsidiaryNumber>{ABSENDER["subsidiary"]}</subsidiaryNumber>'
             f'<ContactPerson><name>{_esc(kontakt.get("name"))}</name>'
             f'<phoneNumber>{_esc(kontakt.get("tel"))}</phoneNumber>'
             f'<eMailAddress>{_esc(kontakt.get("mail"))}</eMailAddress></ContactPerson></Declarant>')

    x.append("<GoodsShipment>")
    x.append(f'<natureOfTransaction>{data.get("geschaeftsart", "11")}</natureOfTransaction>')
    x.append(f'<countryOfExport>{data.get("ausfuhrland", "DE")}</countryOfExport>')
    x.append(f'<countryOfDestination>{emp.get("land_code", "CH")}</countryOfDestination>')

    x.append("<DeliveryTerms>")
    x.append(f'<incotermCode>{_esc(lb.get("incoterm", "EXW"))}</incotermCode>')
    if lb.get("unlocode"):
        x.append(f'<UNLocode>{_esc(lb["unlocode"])}</UNLocode>')
    x.append(f'<location>{_esc(lb.get("incoterm_ort", "Norderstedt, Oststraße 51"))}</location>')
    x.append(f'<country>{lb.get("incoterm_land", "DE")}</country>')
    x.append("</DeliveryTerms>")

    x.append("<Consignment>")
    x.append("<containerIndicator>0</containerIndicator>")
    x.append(f'<inlandModeOfTransport>{ex.get("verkehr_inland", "3")}</inlandModeOfTransport>')
    x.append(f'<modeOfTransportAtTheBorder>{ex.get("verkehr_grenze", "3")}</modeOfTransportAtTheBorder>')
    x.append(f"<grossMass>{d(rohmasse_gesamt).quantize(Decimal('0.1'))}</grossMass>")
    x.append(f'<Consignee><name>{_esc(emp["name"])}</name><Address>'
             f'<streetAndNumber>{_esc(emp.get("strasse"))}</streetAndNumber>'
             f'<postcode>{_esc(emp.get("plz"))}</postcode>'
             f'<city>{_esc(emp.get("ort"))}</city>'
             f'<country>{emp.get("land_code", "CH")}</country></Address></Consignee>')

    # Warenort: bei Gestellung außerhalb (00000200) mit Adresse + Kontakt
    if decl_type.startswith("0000020") or ex.get("warenort_adresse"):
        x.append("<LocationOfGoods><typeOfLocation>D</typeOfLocation>"
                 "<qualifierOfIdentification>Z</qualifierOfIdentification>"
                 f'<Address><streetAndNumber>{ABSENDER["strasse"].split("-")[0].strip()}</streetAndNumber>'
                 f'<postcode>{ABSENDER["plz"]}</postcode><city>{ABSENDER["ort"]}</city>'
                 f'<country>{ABSENDER["land"]}</country></Address>'
                 f'<ContactPerson><name>{_esc(kontakt.get("name"))}</name>'
                 f'<phoneNumber>{_esc(kontakt.get("tel"))}</phoneNumber>'
                 f'<eMailAddress>{_esc(kontakt.get("mail"))}</eMailAddress></ContactPerson></LocationOfGoods>')
    else:
        x.append("<LocationOfGoods><typeOfLocation>A</typeOfLocation>"
                 "<qualifierOfIdentification>V</qualifierOfIdentification></LocationOfGoods>")

    x.append("<DepartureTransportMeans><sequenceNumber>1</sequenceNumber>"
             "<typeOfIdentification>30</typeOfIdentification>"
             "<identificationNumber>UNBEKANNT</identificationNumber><nationality>QU</nationality></DepartureTransportMeans>")
    x.append(f'<CountryOfRoutingOfConsignment><sequenceNumber>1</sequenceNumber>'
             f'<country>{data.get("ausfuhrland", "DE")}</country></CountryOfRoutingOfConsignment>')
    x.append(f'<CountryOfRoutingOfConsignment><sequenceNumber>2</sequenceNumber>'
             f'<country>{emp.get("land_code", "CH")}</country></CountryOfRoutingOfConsignment>')
    x.append("<ActiveBorderTransportMeans><typeOfIdentification>30</typeOfIdentification>"
             "<identificationNumber>UNBEKANNT</identificationNumber><nationality>QU</nationality></ActiveBorderTransportMeans>")
    x.append("</Consignment>")

    for i, g in enumerate(gruppen, 1):
        x.append("<GoodsItem>")
        x.append(f"<sequenceNumber>{i}</sequenceNumber>")
        x.append(f"<declarationGoodsItemNumber>{i}</declarationGoodsItemNumber>")
        x.append(f"<statisticalValue>{int(g['wert'].quantize(Decimal('1'), ROUND_HALF_UP))}</statisticalValue>")
        x.append(f"<Procedure><requestedProcedure>{g['req_proc']}</requestedProcedure>"
                 f"<previousProcedure>{g['prev_proc']}</previousProcedure></Procedure>")
        x.append(f"<Origin><countryOfOrigin>{g['ursprung']}</countryOfOrigin>"
                 f"<regionOfDispatch>{g['region']}</regionOfDispatch></Origin>")
        x.append(f"<Commodity><descriptionOfGoods>{_esc(g['beschreibung'])}</descriptionOfGoods>"
                 f"<CommodityCode><harmonizedSystemSubHeadingCode>{g['hs6']}</harmonizedSystemSubHeadingCode>"
                 f"<combinedNomenclatureCode>{g['kn']}</combinedNomenclatureCode></CommodityCode>"
                 f"<GoodsMeasure><grossMass>{g['roh'].quantize(Decimal('0.01'))}</grossMass>"
                 f"<netMass>{g['netto'].quantize(Decimal('0.1'))}</netMass></GoodsMeasure></Commodity>")
        x.append(f"<Packaging><sequenceNumber>1</sequenceNumber>"
                 f"<typeOfPackages>{g['packmittel']}</typeOfPackages>"
                 f"<numberOfPackages>{g['packstuecke']}</numberOfPackages>"
                 f"<shippingMarks>{_esc(g['marks'])}</shippingMarks></Packaging>")
        x.append("</GoodsItem>")

    x.append("</GoodsShipment></DEXPDF>")
    return "".join(x)


# ----------------------------------------------------------------------------
# Proforma-PDF erzeugen (reportlab)
# ----------------------------------------------------------------------------
def build_proforma_pdf(data, pdf_path, logo_path=LOGO_DEFAULT):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    from reportlab.lib import colors
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph,
                                    Table, TableStyle, Spacer, KeepTogether)
    from reportlab.pdfgen import canvas as _canvas
    from reportlab.lib.enums import TA_RIGHT, TA_LEFT

    W, H = A4
    LM, RM = 18 * mm, 18 * mm
    BLUE = colors.Color(43/255, 57/255, 144/255)
    GREY = colors.Color(0.35, 0.35, 0.35)

    pf = data.get("proforma", {})
    emp = data["empfaenger"]
    waehrung = data.get("waehrung", "EUR")
    texte = data.get("texte", {})

    # Styles
    st_small = ParagraphStyle("small", fontName="Helvetica", fontSize=7.5, leading=9, textColor=GREY)
    st_emp = ParagraphStyle("emp", fontName="Helvetica", fontSize=10, leading=12.5)
    st_lbl = ParagraphStyle("lbl", fontName="Helvetica", fontSize=8.5, leading=11)
    st_val = ParagraphStyle("val", fontName="Helvetica", fontSize=8.5, leading=11)
    st_title = ParagraphStyle("title", fontName="Helvetica-Bold", fontSize=12, leading=15, spaceBefore=6, spaceAfter=10)
    st_group = ParagraphStyle("group", fontName="Helvetica", fontSize=8.5, leading=11)
    st_art = ParagraphStyle("art", fontName="Helvetica-Bold", fontSize=9.5, leading=12)
    st_bez = ParagraphStyle("bez", fontName="Helvetica", fontSize=9, leading=11.5)
    st_det = ParagraphStyle("det", fontName="Helvetica", fontSize=8.5, leading=11)
    st_note = ParagraphStyle("note", fontName="Helvetica", fontSize=9, leading=12)
    st_noteb = ParagraphStyle("noteb", fontName="Helvetica-Bold", fontSize=9, leading=12)
    st_foot = ParagraphStyle("foot", fontName="Helvetica", fontSize=6.3, leading=8, textColor=GREY)
    st_footl = ParagraphStyle("footl", fontName="Helvetica", fontSize=6.0, leading=7.5, textColor=GREY)

    nummer = pf.get("nummer", "PR??-?????")
    datum = de_date(pf.get("datum", _dt.date.today()))

    # ---- Kopf/Fuß-Geometrie -------------------------------------------------
    INFO_X_LBL = W - RM - 72 * mm
    INFO_X_VAL = W - RM - 26 * mm
    INFO_Y_TOP = H - 52 * mm               # erste Infozeile
    ROW = 4.4 * mm

    def info_zeilen(seite1):
        z = [("Proforma-Rechnung:", nummer), ("Datum:", datum), ("Seite:", "__SEITE__")]
        if seite1:
            z += [("EORI-Nr.:", ABSENDER["eori"]),
                  ("Unsere Lieferanten-Nr.:", str(pf.get("lieferanten_nr", ""))),
                  ("Kunden-Nr:", str(pf.get("kunden_nr", "")))]
        return z

    def zeichne_kopf(c, seite, gesamt):
        # Logo oben rechts
        if logo_path and os.path.exists(logo_path):
            from reportlab.lib.utils import ImageReader
            img = ImageReader(logo_path)
            iw, ih = img.getSize()
            breite = 78 * mm
            hoehe = breite * ih / iw
            c.drawImage(img, W - RM - breite, H - 14 * mm - hoehe, breite, hoehe,
                        mask="auto", preserveAspectRatio=True)
        # Absenderzeile klein
        c.setFont("Helvetica", 7.5)
        c.setFillColor(GREY)
        c.drawString(LM, H - 34 * mm, ABSENDER["zeile_oben"])
        # Empfänger (nur Seite 1)
        if seite == 1:
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 10)
            ey = H - 46 * mm
            for zeile in [emp["name"], emp.get("strasse", ""),
                          f'{emp.get("plz","")} {emp.get("ort","")}'.strip(),
                          emp.get("land", "SCHWEIZ")]:
                if zeile:
                    c.drawString(LM, ey, zeile)
                    ey -= 4.6 * mm
        # Infoblock rechts
        c.setFillColor(colors.black)
        y = INFO_Y_TOP
        for lbl, val in info_zeilen(seite == 1):
            c.setFont("Helvetica", 8.5)
            c.drawString(INFO_X_LBL, y, lbl)
            if val == "__SEITE__":
                val = f"{seite} von {gesamt}"
            c.drawString(INFO_X_VAL, y, val)
            y -= ROW

    def zeichne_fuss(c):
        c.saveState()
        c.setFont("Helvetica", 6.3)
        c.setFillColor(GREY)
        # Trennlinie
        c.setStrokeColor(colors.Color(0.7, 0.7, 0.7))
        c.setLineWidth(0.4)
        c.line(LM, 26 * mm, W - RM, 26 * mm)
        c.drawString(LM, 23.5 * mm, FOOT_LEGAL)
        # linke Spalte Adresse
        adr = ["Kreyenberg GmbH", "Oststraße 51-53", "22844 Norderstedt",
               f'E-Mail: {ABSENDER["mail"]}', f'Tel.:   {ABSENDER["tel"]}']
        ay = 21 * mm
        for z in adr:
            c.drawString(LM, ay, z)
            ay -= 2.7 * mm
        # rechte Spalte Factoring/Bank (kleiner, damit es rechts nicht überläuft)
        c.setFont("Helvetica", 5.6)
        bx = LM + 70 * mm
        by = 21 * mm
        for z in FOOT_BANK.split("\n"):
            c.drawString(bx, by, z)
            by -= 2.5 * mm
        c.restoreState()

    # NumberedCanvas: zeichnet Kopf/Fuß erst beim Speichern (Seitenzahl bekannt)
    class NumberedCanvas(_canvas.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._saved = []

        def showPage(self):
            self._saved.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._saved)
            for i, state in enumerate(self._saved, 1):
                self.__dict__.update(state)
                zeichne_kopf(self, i, total)
                zeichne_fuss(self)
                super().showPage()
            super().save()

    # ---- Positions-Tabelle --------------------------------------------------
    # Spalten: Pos | Pos2 | Artikel | Menge | ME | E-Preis | G-Preis
    col = [10*mm, 10*mm, None, 16*mm, 10*mm, 22*mm, 24*mm]
    innen = W - LM - RM
    col[2] = innen - sum(c for c in col if c is not None)

    kopfzeile = ["Pos.", "", "Artikel", "Menge", "ME", "E-Preis", "G-Preis"]
    rows = [kopfzeile]
    stil = [
        ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
        ("LINEABOVE", (0, 0), (-1, 0), 0.8, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 0.8, colors.black),
        ("ALIGN", (3, 0), (4, 0), "LEFT"),
        ("ALIGN", (5, 0), (6, 0), "RIGHT"),
        ("SPAN", (0, 0), (1, 0)),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 4),
        ("TOPPADDING", (0, 0), (-1, 0), 2),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 2),
        ("RIGHTPADDING", (0, 0), (-1, -1), 2),
    ]

    r = 1
    for idx, p in enumerate(data["positionen"], 1):
        # Gruppen-Kopf (Bestellung / Lieferschein ∘ Auftrag)
        best = f'Ihre Bestellung: <b>{p.get("bestellung","")}</b>'
        if p.get("bestellung_datum"):
            best += f' vom {de_date(p["bestellung_datum"])}'
        ls = f'Unser Lieferschein: {p.get("lieferschein","")}'
        if p.get("lieferschein_datum"):
            ls += f' vom {de_date(p["lieferschein_datum"])}'
        if p.get("auftrag"):
            ls += f'  &#183;  Unser Auftrag: {p["auftrag"]}'
        rows.append([Paragraph(best + "<br/>" + ls, st_group), "", "", "", "", "", ""])
        stil += [("SPAN", (0, r), (-1, r)), ("TOPPADDING", (0, r), (-1, r), 7),
                 ("BOTTOMPADDING", (0, r), (-1, r), 2)]
        r += 1

        # Positionszeile
        rows.append([str(idx), str(idx), Paragraph(p["artikel"], st_art),
                     eur(p["menge"], 0), p.get("einheit", "Stk"),
                     eur(p["e_preis"], 2), eur(position_wert(p), 2)])
        stil += [("ALIGN", (5, r), (6, r), "RIGHT"), ("ALIGN", (3, r), (3, r), "LEFT"),
                 ("TOPPADDING", (0, r), (-1, r), 2), ("BOTTOMPADDING", (0, r), (-1, r), 0)]
        r += 1

        # Bezeichnung
        rows.append(["", "", Paragraph(p["bezeichnung"], st_bez), "", "", "", ""])
        stil += [("SPAN", (2, r), (-1, r)), ("TOPPADDING", (0, r), (-1, r), 0),
                 ("BOTTOMPADDING", (0, r), (-1, r), 3)]
        r += 1

        # Detailblock (Zg-Nr / Zg-Index / Warentarifnummer)
        det = []
        if p.get("zeichnung"):
            det.append(f'Zg-Nr: {p["zeichnung"]}')
        if p.get("zg_index"):
            det.append(f'Zg-Index: {p["zg_index"]}')
        det.append(f'Warentarifnummer: {p["warennummer"]}')
        rows.append(["", "", Paragraph("<br/>".join(det), st_det), "", "", "", ""])
        stil += [("SPAN", (2, r), (-1, r)), ("TOPPADDING", (0, r), (-1, r), 2),
                 ("BOTTOMPADDING", (0, r), (-1, r), 6),
                 ("LINEBELOW", (0, r), (-1, r), 0.6, colors.black)]
        r += 1

    tabelle = Table(rows, colWidths=col, repeatRows=1)
    tabelle.setStyle(TableStyle(stil))

    # ---- Summen + Schlusstexte ---------------------------------------------
    gesamt = sum((position_wert(p) for p in data["positionen"]), Decimal("0"))
    sum_rows = [
        ["", f"Total netto {waehrung}", eur(gesamt, 2)],
        ["", f"Umsatzsteuerfrei nicht EU 0 %", eur(0, 2)],
        ["", f"Endbetrag brutto {waehrung}", eur(gesamt, 2)],
    ]
    sum_tab = Table(sum_rows, colWidths=[innen - 70*mm, 46*mm, 24*mm])
    sum_tab.setStyle(TableStyle([
        ("FONT", (1, 0), (2, 1), "Helvetica", 9),
        ("FONT", (1, 2), (2, 2), "Helvetica-Bold", 9.5),
        ("ALIGN", (1, 0), (2, -1), "RIGHT"),
        ("LINEABOVE", (1, 0), (2, 0), 0.6, colors.black),
        ("LINEABOVE", (1, 2), (2, 2), 0.8, colors.black),
        ("LINEBELOW", (1, 2), (2, 2), 0.8, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))

    liefer = f'{emp["name"]}; {emp.get("strasse","")}; {emp.get("plz","")} {emp.get("ort","")}'
    lb = data.get("lieferbedingungen", {})
    schluss = [
        Spacer(1, 4),
        Paragraph(texte.get("leistungsdatum", TEXT_LEISTUNGSDATUM), st_foot),
        Spacer(1, 6),
        Paragraph(f'<b>Lieferadresse:</b> {liefer}', st_note),
        Paragraph(emp.get("land", "SCHWEIZ"), st_note),
        Spacer(1, 6),
        Paragraph("<b>Liefer- und Zahlungsbedingungen</b>", st_note),
        Table([["Lieferung:", lb.get("incoterm_text", "Ab Werk exkl. Verpackung")],
               ["Zahlungsbedingungen:", lb.get("zahlung", "60 Tage netto")]],
              colWidths=[38*mm, innen-38*mm],
              style=TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 9),
                                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                ("TOPPADDING", (0, 0), (-1, -1), 1),
                                ("BOTTOMPADDING", (0, 0), (-1, -1), 1)])),
        Spacer(1, 6),
        Paragraph(texte.get("steuer", TEXT_STEUER), st_note),
        Spacer(1, 10),
        Paragraph(texte.get("reklam", TEXT_REKLAM), st_foot),
        Spacer(1, 6),
        Paragraph(texte.get("ohne_unterschrift", TEXT_OHNE_UNTERSCHRIFT), st_note),
    ]

    # ---- Dokument zusammenbauen --------------------------------------------
    frame = Frame(LM, 29 * mm, W - LM - RM, (H - 82 * mm) - 29 * mm,
                  leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
    doc = BaseDocTemplate(pdf_path, pagesize=A4, leftMargin=LM, rightMargin=RM,
                          topMargin=10 * mm, bottomMargin=29 * mm,
                          title=f"Proforma-Rechnung {nummer}", author="Kreyenberg GmbH",
                          creator="LUNA – Lösung für Ursprung, Nachweise und Ausfuhr",
                          subject=f"Proforma-Rechnung {nummer} / Ausfuhr Schweiz")
    doc.addPageTemplates([PageTemplate(id="alle", frames=[frame])])

    story = [Paragraph(f"Proforma-Rechnung: {nummer}", st_title), tabelle,
             Spacer(1, 2), sum_tab, KeepTogether(schluss)]
    doc.build(story, canvasmaker=NumberedCanvas)
    return pdf_path


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Kreyenberg Export-Generator (Proforma + DEXPDF)")
    ap.add_argument("json", help="Sendungs-JSON (ein Lieferschein bzw. eine Ausfuhrsendung)")
    ap.add_argument("--out-dir", default=".", help="Ausgabeverzeichnis")
    ap.add_argument("--nummer", help="feste Proforma-Nummer (sonst aus Zähler)")
    ap.add_argument("--counter", help="Zählerdatei für fortlaufende Nummern")
    ap.add_argument("--logo", default=LOGO_DEFAULT)
    ap.add_argument("--no-pdf", action="store_true")
    ap.add_argument("--no-xml", action="store_true")
    args = ap.parse_args()

    with open(args.json, "r", encoding="utf-8") as fh:
        data = json.load(fh)

    data.setdefault("proforma", {})
    if args.nummer:
        data["proforma"]["nummer"] = args.nummer
    elif not data["proforma"].get("nummer") and args.counter:
        jahr = iso_date(data["proforma"].get("datum", _dt.date.today())).year
        data["proforma"]["nummer"] = naechste_nummer(args.counter, jahr)
    data["proforma"].setdefault("nummer", "PR??-?????")

    os.makedirs(args.out_dir, exist_ok=True)
    stamm = data["proforma"]["nummer"].replace("/", "_")

    if not args.no_xml:
        xml = build_xml(data)
        xp = os.path.join(args.out_dir, f"Ausfuhranmeldung_{stamm}.xml")
        with open(xp, "w", encoding="utf-8") as fh:
            fh.write(xml)
        print("XML :", xp)

    if not args.no_pdf:
        pp = os.path.join(args.out_dir, f"Proforma_{stamm}.pdf")
        build_proforma_pdf(data, pp, args.logo)
        print("PDF :", pp)


if __name__ == "__main__":
    main()
