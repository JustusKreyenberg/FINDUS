#!/usr/bin/env python3
"""Erzeugt die Grafana-Dashboards für die FINDUS-Datenbank (Bereich 3 und 16) aus den Sichten `findus.v_*`.

    python3 findus/grafana/erzeugen.py            # schreibt die drei *.json neben dieses Skript
    python3 findus/grafana/erzeugen.py --pruefen  # nur vergleichen (Exit 1, wenn die Dateien nicht aktuell sind)

Die JSON-Dateien werden bei Grafana importiert (Dashboards → Neu → Importieren). Die Datenquelle wählt man im
Dashboard über die Variable „Datenquelle“ (PostgreSQL), im Dashboard steht keine feste Datenquelle.

Abfragen nur auf Sichten (`findus.v_*`) und nur mit den Grafana-Makros `$__timeFilter(…)`, `$__timeFrom()`,
`$__timeTo()` und der Variable `${maschine:pipe}`; so kann `findus/grafana/pruefen.py` sie in der automatischen
Prüfung gegen eine echte PostgreSQL ausführen. Ändert sich eine Sicht (Migration), ändert man hier die Abfrage
und lässt das Skript neu laufen.

Datenschutz: In den Sichten steht kein Personenbezug; die Dashboards zeigen keine Auswertungen über Personen.
"""
import argparse
import json
import os
import sys

HIER = os.path.dirname(os.path.abspath(__file__))
DS = {"type": "grafana-postgresql-datasource", "uid": "${ds}"}

GRUEN, GELB, ROT, BLAU = "green", "orange", "red", "blue"


def schwellen(*schritte):
    """schwellen(("green", None), ("orange", 24), ("red", 72)) → Grafana-Schwellenwerte."""
    return {"mode": "absolute", "steps": [{"color": c, "value": v} for c, v in schritte]}


def ziel(sql, fmt="table", ref="A"):
    return {"refId": ref, "datasource": DS, "editorMode": "code", "format": fmt, "rawQuery": True, "rawSql": sql}


def stat(pid, titel, x, y, w, sql, einheit=None, sw=None, beschreibung="", dezimal=None):
    d = {"thresholds": sw or schwellen((BLAU, None))}
    if einheit:
        d["unit"] = einheit
    if dezimal is not None:
        d["decimals"] = dezimal
    return {"id": pid, "type": "stat", "title": titel, "description": beschreibung, "datasource": DS,
            "gridPos": {"h": 4, "w": w, "x": x, "y": y}, "targets": [ziel(sql)],
            "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"reduceOptions": {"calcs": ["lastNotNull"], "fields": "", "values": False},
                        "colorMode": "background", "graphMode": "none", "textMode": "value", "justifyMode": "center"}}


def tabelle(pid, titel, x, y, w, h, sql, beschreibung="", farben=None, sortierung=None):
    """farben = {"Spaltenname": schwellen(...)} färbt die Zelle nach Schwellenwert."""
    ueber = [{"matcher": {"id": "byName", "options": n},
              "properties": [{"id": "custom.cellOptions", "value": {"type": "color-background"}},
                             {"id": "thresholds", "value": s}]} for n, s in (farben or {}).items()]
    opt = {"showHeader": True, "cellHeight": "sm", "footer": {"show": False}}
    if sortierung:
        opt["sortBy"] = [{"displayName": sortierung[0], "desc": sortierung[1]}]
    return {"id": pid, "type": "table", "title": titel, "description": beschreibung, "datasource": DS,
            "gridPos": {"h": h, "w": w, "x": x, "y": y}, "targets": [ziel(sql)],
            "fieldConfig": {"defaults": {"custom": {"align": "auto", "filterable": True}}, "overrides": ueber},
            "options": opt}


def balken(pid, titel, x, y, w, h, sql, x_feld, beschreibung="", waagerecht=True):
    return {"id": pid, "type": "barchart", "title": titel, "description": beschreibung, "datasource": DS,
            "gridPos": {"h": h, "w": w, "x": x, "y": y}, "targets": [ziel(sql)],
            "fieldConfig": {"defaults": {"custom": {"fillOpacity": 80, "lineWidth": 1}}, "overrides": []},
            "options": {"xField": x_feld, "orientation": "horizontal" if waagerecht else "vertical", "showValue": "auto",
                        "legend": {"displayMode": "list", "placement": "bottom", "showLegend": True},
                        "tooltip": {"mode": "multi", "sort": "none"}, "stacking": "none"}}


def zeitreihe(pid, titel, x, y, w, h, sql, beschreibung="", einheit=None, saeulen=True):
    d = {"custom": {"drawStyle": "bars" if saeulen else "line", "fillOpacity": 60 if saeulen else 10, "lineWidth": 1,
                    "stacking": {"mode": "normal" if saeulen else "none", "group": "A"}}}
    if einheit:
        d["unit"] = einheit
    return {"id": pid, "type": "timeseries", "title": titel, "description": beschreibung, "datasource": DS,
            "gridPos": {"h": h, "w": w, "x": x, "y": y}, "targets": [ziel(sql, "time_series")],
            "fieldConfig": {"defaults": d, "overrides": []},
            "options": {"legend": {"displayMode": "list", "placement": "bottom", "showLegend": True},
                        "tooltip": {"mode": "multi", "sort": "none"}}}


def reihe(pid, titel, y):
    return {"id": pid, "type": "row", "title": titel, "collapsed": False, "gridPos": {"h": 1, "w": 24, "x": 0, "y": y}, "panels": []}


def datenquelle():
    return {"name": "ds", "label": "Datenquelle", "type": "datasource", "query": "grafana-postgresql-datasource",
            "description": "PostgreSQL-Datenquelle mit der FINDUS-Datenbank (Schema findus)", "hide": 0,
            "current": {}, "options": [], "refresh": 1, "regex": "", "multi": False, "includeAll": False}


def maschinen_variable():
    sql = "SELECT DISTINCT maschine_nr AS __text, maschine_nr AS __value FROM findus.v_einsatz WHERE maschine_nr IS NOT NULL ORDER BY 1"
    return {"name": "maschine", "label": "Maschine", "type": "query", "datasource": DS, "query": sql, "definition": sql,
            "refresh": 2, "multi": True, "includeAll": True, "allValue": ".*", "sort": 0, "hide": 0,
            "current": {"selected": True, "text": ["All"], "value": ["$__all"]}, "options": []}


def dashboard(titel, uid, beschreibung, paneele, variablen, zeit="now-30d", refresh="5m"):
    return {"title": titel, "uid": uid, "description": beschreibung, "tags": ["findus"], "timezone": "browser",
            "weekStart": "monday", "schemaVersion": 40, "editable": True, "refresh": refresh,
            "time": {"from": zeit, "to": "now"}, "templating": {"list": variablen}, "panels": paneele,
            "links": [], "annotations": {"list": []}, "graphTooltip": 1}


# ------------------------------------------------------------------ Datenqualität
def datenqualitaet():
    p = [
        stat(1, "Offene Befunde", 0, 0, 6,
             'SELECT count(*) AS "Offene Befunde" FROM findus.v_befund_offen',
             sw=schwellen((GRUEN, None), (GELB, 1), (ROT, 50))),
        stat(2, "Davon Fehler", 6, 0, 6,
             "SELECT count(*) AS \"Fehler\" FROM findus.v_befund_offen WHERE schwere = 'fehler'",
             sw=schwellen((GRUEN, None), (ROT, 1)),
             beschreibung="Regeln mit Schwere „fehler“: Daten, mit denen der Ablauf nicht stimmen kann (z. B. Exemplar zu unbekanntem KPW)."),
        stat(3, "Davon Warnungen", 12, 0, 6,
             "SELECT count(*) AS \"Warnungen\" FROM findus.v_befund_offen WHERE schwere = 'warnung'",
             sw=schwellen((GRUEN, None), (GELB, 1))),
        stat(4, "Ältester offener Befund (Tage)", 18, 0, 6,
             'SELECT COALESCE(round(extract(epoch FROM max(offen_dauer)) / 86400.0, 1), 0) AS "Tage" FROM findus.v_befund_offen',
             sw=schwellen((GRUEN, None), (GELB, 7), (ROT, 30)), dezimal=1),
        reihe(5, "Wo liegt es, wer kümmert sich", 4),
        tabelle(6, "Offene Befunde je Regel", 0, 5, 12, 9,
                'SELECT regel AS "Regel", schwere AS "Schwere", anzahl_offen AS "Offen", aeltester_befund_am AS "Ältester seit" '
                "FROM findus.v_befund_je_regel ORDER BY (schwere = 'fehler') DESC, anzahl_offen DESC, regel",
                beschreibung="Quelle: findus.v_befund_je_regel. Regelkatalog DQ01 ff. in ontologie/quelle.py und im Server (datenqualitaet.py).",
                farben={"Offen": schwellen((GRUEN, None), (GELB, 1), (ROT, 20))}),
        tabelle(7, "Datenstand je Quelle", 12, 5, 12, 9,
                'SELECT quelle AS "Quelle", letzter_lauf_am AS "Letzter Lauf", round(extract(epoch FROM alter_dauer) / 3600.0, 1) AS "Alter (h)" '
                "FROM findus.v_import_stand ORDER BY 3 DESC",
                beschreibung="Letzter erfolgreicher Importlauf je Quelle (findus.v_import_stand). Im Pilot laufen die Importe mindestens täglich; "
                             "rot ab 72 Stunden.",
                farben={"Alter (h)": schwellen((GRUEN, None), (GELB, 24), (ROT, 72))}),
        reihe(8, "Verlauf", 14),
        zeitreihe(9, "Neue Befunde je Tag (noch offen)", 0, 15, 24, 8,
                  "SELECT date_trunc('day', erstmals_am) AS time, schwere AS metric, count(*) AS value "
                  "FROM findus.v_befund_offen WHERE $__timeFilter(erstmals_am) GROUP BY 1, 2 ORDER BY 1",
                  beschreibung="Wann die heute noch offenen Befunde zum ersten Mal aufgefallen sind."),
        reihe(10, "Einzelheiten", 23),
        tabelle(11, "Importläufe (letzte 100)", 0, 24, 24, 10,
                'SELECT importlauf_nr AS "Nr", quelle AS "Quelle", status AS "Status", beginn_am AS "Beginn", '
                'round(extract(epoch FROM ende_am - beginn_am))::int AS "Dauer (s)", anzahl_neu AS "Neu", '
                'anzahl_geaendert AS "Geändert", anzahl_entfallen AS "Entfallen", anzahl_wieder_da AS "Wieder da", '
                'anzahl_abgelehnt AS "Abgelehnt", meldung AS "Meldung" FROM findus.v_importlauf ORDER BY importlauf_nr DESC LIMIT 100',
                beschreibung="Quelle: findus.v_importlauf. „Entfallen“ = in der Quelle nicht mehr da (nicht gelöscht, nur markiert).",
                farben={"Abgelehnt": schwellen((GRUEN, None), (GELB, 1))}),
        tabelle(12, "Offene Befunde (200 neueste)", 0, 34, 24, 12,
                'SELECT regel AS "Regel", schwere AS "Schwere", sammlung AS "Sammlung", dokument_id AS "Dokument", '
                'text AS "Text", erstmals_am AS "Seit" FROM findus.v_befund_offen ORDER BY erstmals_am DESC LIMIT 200',
                beschreibung="Quelle: findus.v_befund_offen. Text und Dokument nennen, was zu korrigieren ist."),
    ]
    return dashboard("FINDUS – Datenqualität", "findus-datenqualitaet",
                     "Offene Befunde der Datenqualitätsregeln und Stand der Importe (Sichten v_befund_*, v_importlauf, v_import_stand).",
                     p, [datenquelle()], zeit="now-30d")


# ------------------------------------------------------------------ Controlling
def controlling():
    m = "maschine_nr ~ '^(${maschine:pipe})$'"
    p = [
        stat(1, "Einsätze im Zeitraum", 0, 0, 6,
             f'SELECT count(*) AS "Einsätze" FROM findus.v_einsatz WHERE NOT ist_altbestand AND $__timeFilter(beginn_am) AND {m}',
             beschreibung="Ein Einsatz beginnt mit dem Einbau-Scan an der Maschine und endet mit dem Ausbau. Altbestand aus Importen zählt nicht."),
        stat(2, "Offene Einsätze (jetzt)", 6, 0, 6,
             f'SELECT count(*) AS "Offene Einsätze" FROM findus.v_einsatz WHERE ist_offen AND NOT ist_altbestand AND {m}'),
        stat(3, "Werkzeugkosten im Zeitraum", 12, 0, 6,
             'SELECT COALESCE(sum(kosten_eur), 0) AS "Werkzeugkosten" FROM findus.v_werkzeugkosten WHERE $__timeFilter(gebucht_am)',
             einheit="currencyEUR", dezimal=2,
             beschreibung="Entnahmen (Lagerbelege) mal letzter Einkaufspreis. Testphase: Belege sind nur „vorbereitet“, Prodat führt den echten Lagerabgang."),
        stat(4, "Positionen ohne Preis", 18, 0, 6,
             'SELECT count(*) FILTER (WHERE preis_eur IS NULL) AS "Ohne Preis" FROM findus.v_werkzeugkosten WHERE $__timeFilter(gebucht_am)',
             sw=schwellen((GRUEN, None), (GELB, 1)),
             beschreibung="Artikel, zu denen kein Preis aus Prodat vorliegt (prodat_preise.sql). Sie fehlen in den Kosten."),
        reihe(5, "Standzeit und Verschleiß", 4),
        tabelle(6, "Standzeit je KPW (abgeschlossene Einsätze)", 0, 5, 14, 11,
                'SELECT kpw_nr AS "KPW", anzahl_einsaetze AS "Einsätze", mittel_dauer_min AS "Ø Dauer (min)", mittel_stueck AS "Ø Stück", '
                'mittel_standzeit_verbrauch_prozent AS "Ø Standzeit verbraucht (%)", mittel_standzeit_soll_min AS "Soll (min)", '
                'anzahl_verschlissen_oder_beschaedigt AS "Verschlissen oder beschädigt", letzter_einsatz_am AS "Letzter Einsatz" '
                "FROM findus.v_einsatz_je_kpw ORDER BY anzahl_einsaetze DESC, kpw_nr LIMIT 200",
                beschreibung="Quelle: findus.v_einsatz_je_kpw (ohne Altbestand). Grundlage, um die Soll-Standzeit im Rüstblatt zu überprüfen."),
        balken(7, "Verschlissen oder beschädigt je KPW (Top 15)", 14, 5, 10, 11,
               'SELECT kpw_nr AS "KPW", anzahl_verschlissen_oder_beschaedigt AS "Verschlissen oder beschädigt" '
               "FROM findus.v_einsatz_je_kpw WHERE anzahl_verschlissen_oder_beschaedigt > 0 "
               "ORDER BY anzahl_verschlissen_oder_beschaedigt DESC, kpw_nr LIMIT 15", "KPW"),
        reihe(8, "Kosten", 16),
        zeitreihe(9, "Werkzeugkosten je Woche", 0, 17, 12, 8,
                  "SELECT date_trunc('week', gebucht_am) AS time, sum(kosten_eur) AS \"Werkzeugkosten\" "
                  "FROM findus.v_werkzeugkosten WHERE $__timeFilter(gebucht_am) GROUP BY 1 ORDER BY 1",
                  einheit="currencyEUR"),
        balken(10, "Einsätze je Maschine im Zeitraum", 12, 17, 12, 8,
               'SELECT maschine_nr AS "Maschine", count(*) AS "Einsätze" FROM findus.v_einsatz '
               f"WHERE NOT ist_altbestand AND $__timeFilter(beginn_am) AND {m} AND maschine_nr IS NOT NULL "
               "GROUP BY maschine_nr ORDER BY 2 DESC, 1", "Maschine"),
        tabelle(11, "Werkzeugkosten je Auftrag und Teil", 0, 25, 12, 10,
                'SELECT abk AS "ABK", werkzeugkosten_eur AS "Werkzeugkosten (€)", stueck AS "Stück", '
                'werkzeugkosten_je_stueck_eur AS "je Stück (€)", anzahl_positionen_ohne_preis AS "Positionen ohne Preis" '
                "FROM findus.v_werkzeugkosten_je_abk ORDER BY werkzeugkosten_eur DESC NULLS LAST LIMIT 100",
                beschreibung="Quelle: findus.v_werkzeugkosten_je_abk. Stück aus den Prodat-Rückmeldungen der ABK.",
                farben={"Positionen ohne Preis": schwellen((GRUEN, None), (GELB, 1))}),
        tabelle(12, "Offene Einsätze", 12, 25, 12, 10,
                'SELECT maschine_nr AS "Maschine", platz AS "Platz", kpw_nr AS "KPW", abk AS "ABK", ag AS "AG", beginn_am AS "Seit", '
                'dauer_min AS "Dauer (min)", reststandzeit_beginn_prozent AS "Rest bei Einbau (%)" '
                f"FROM findus.v_einsatz WHERE ist_offen AND NOT ist_altbestand AND {m} ORDER BY beginn_am"),
    ]
    return dashboard("FINDUS – Controlling Werkzeuge", "findus-controlling",
                     "Einsätze, Standzeiten, Verschleiß und Werkzeugkosten (Sichten v_einsatz*, v_werkzeugkosten*, v_preis). Keine Auswertung über Personen.",
                     p, [datenquelle(), maschinen_variable()], zeit="now-30d")


# ------------------------------------------------------------------ Betrieb
AKTIV = "status IN ('offen', 'in_arbeit', 'bereit')"


def betrieb():
    p = [
        stat(1, "Offene Ersatzanforderungen", 0, 0, 6,
             f'SELECT count(*) AS "Offen" FROM findus.v_ersatzanforderung WHERE {AKTIV}',
             sw=schwellen((GRUEN, None), (GELB, 1), (ROT, 5))),
        stat(2, "Davon: Maschine steht", 6, 0, 6,
             f'SELECT count(*) AS "Stillstand" FROM findus.v_ersatzanforderung WHERE {AKTIV} AND ist_stillstand',
             sw=schwellen((GRUEN, None), (ROT, 1))),
        stat(3, "Ø Minuten bis bereitgestellt", 12, 0, 6,
             'SELECT COALESCE(round(avg(dauer_bis_bereit_min)), 0) AS "Minuten" FROM findus.v_ersatzanforderung '
             "WHERE status <> 'storniert' AND $__timeFilter(angefordert_am)",
             sw=schwellen((GRUEN, None), (GELB, 30), (ROT, 60)), beschreibung="Zeit von der Anforderung bis das Werkzeug bereitsteht (Zeitraum oben rechts)."),
        stat(4, "Aufnahmen: Wartung fällig", 18, 0, 6,
             "SELECT count(*) AS \"Fällig\" FROM findus.v_aufnahme_zyklen WHERE wartung_status = 'fällig'",
             sw=schwellen((GRUEN, None), (GELB, 1)),
             beschreibung="Nur Hinweis, keine Sperre beim Zusammenbauen (Entscheidung 19.12.2026)."),
        reihe(5, "Ersatzanforderungen", 4),
        tabelle(6, "Aktive Anforderungen", 0, 5, 14, 9,
                'SELECT anforderung_nr AS "Nr", status AS "Status", maschine_nr AS "Maschine", kpw_nr AS "KPW", grund AS "Grund", '
                'ist_stillstand AS "Maschine steht", angefordert_am AS "Angefordert", '
                'round(extract(epoch FROM now() - angefordert_am) / 60.0) AS "Wartet (min)" '
                f"FROM findus.v_ersatzanforderung WHERE {AKTIV} ORDER BY ist_stillstand DESC, angefordert_am",
                farben={"Wartet (min)": schwellen((GRUEN, None), (GELB, 30), (ROT, 60))}),
        zeitreihe(7, "Anforderungen je Tag", 14, 5, 10, 9,
                  "SELECT date_trunc('day', angefordert_am) AS time, "
                  "CASE WHEN ist_stillstand THEN 'Maschine steht' ELSE 'ohne Stillstand' END AS metric, count(*) AS value "
                  "FROM findus.v_ersatzanforderung WHERE status <> 'storniert' AND $__timeFilter(angefordert_am) GROUP BY 1, 2 ORDER BY 1"),
        tabelle(8, "Anforderungen je KPW und Grund", 0, 14, 24, 8,
                'SELECT kpw_nr AS "KPW", grund AS "Grund", anzahl_anforderungen AS "Anforderungen", anzahl_mit_stillstand AS "davon mit Stillstand", '
                'mittel_standmenge_stueck AS "Ø Standmenge (Stück)", mittel_dauer_bis_eingebaut_min AS "Ø bis eingebaut (min)", zuletzt_am AS "Zuletzt" '
                "FROM findus.v_ersatzanforderung_je_kpw ORDER BY anzahl_anforderungen DESC, kpw_nr LIMIT 100",
                beschreibung="Grundlage für Standzeit, Beipack und Werkzeugwahl."),
        reihe(9, "Aufnahmen (Spannzyklen und Wartung)", 22),
        tabelle(10, "Wartung fällig oder bald", 0, 23, 14, 9,
                'SELECT uid AS "Chip", bezeichnung AS "Aufnahme", typ AS "Art", anzahl_aufbauten_seit_wartung AS "Aufbauten seit Wartung", '
                'wartung_alle_aufbauten AS "Intervall", wartung_status AS "Status", letzte_wartung_am AS "Letzte Wartung" '
                "FROM findus.v_aufnahme_zyklen WHERE wartung_status IN ('fällig', 'bald') "
                "ORDER BY (wartung_status = 'fällig') DESC, anzahl_aufbauten_seit_wartung DESC",
                farben={"Aufbauten seit Wartung": schwellen((GRUEN, None), (GELB, 100), (ROT, 200))}),
        balken(11, "Ø Aufbauten je Art der Aufnahme", 14, 23, 10, 9,
               'SELECT COALESCE(bezeichnung, typ, \'?\') AS "Aufnahme", mittel_aufbauten AS "Ø Aufbauten", hoechste_aufbauten AS "höchste" '
               "FROM findus.v_aufnahme_zyklen_je_typ ORDER BY mittel_aufbauten DESC NULLS LAST LIMIT 20", "Aufnahme",
               beschreibung="Wie schnell verschleißen welche Futter (bei Schrumpffuttern = Erwärmungszyklen)."),
        reihe(12, "Übertragung zur Steuerung", 32),
        tabelle(13, "Zeilen für die Werkzeugtabelle je Status", 0, 33, 8, 7,
                'SELECT status AS "Status", count(*) AS "Zeilen", max(angelegt_am) AS "Zuletzt angelegt" FROM findus.v_uebertragung GROUP BY status ORDER BY 2 DESC',
                beschreibung="„vorbereitet“ schreibt später der Übertragungsdienst (Bereich 7, noch nicht gebaut). „altbestand“ stammt aus Importen und wird nie geschrieben."),
        tabelle(14, "Vorbereitet, noch nicht übertragen (älteste zuerst)", 8, 33, 16, 7,
                'SELECT maschine_nr AS "Maschine", platz AS "Platz", magazin AS "Magazin", kpw_nr AS "KPW", vorgang AS "Vorgang", angelegt_am AS "Angelegt", '
                'round(extract(epoch FROM now() - angelegt_am) / 60.0) AS "Wartet (min)" '
                "FROM findus.v_uebertragung WHERE status = 'vorbereitet' ORDER BY angelegt_am LIMIT 100"),
    ]
    return dashboard("FINDUS – Betrieb", "findus-betrieb",
                     "Ersatzanforderungen, Wartung der Aufnahmen (Spannzyklen) und Zeilen für die Werkzeugtabellen (Sichten v_ersatzanforderung*, v_aufnahme_zyklen*, v_uebertragung).",
                     p, [datenquelle()], zeit="now-30d")


def alle():
    """{Dateiname: Dashboard}"""
    return {"findus_datenqualitaet.json": datenqualitaet(), "findus_controlling.json": controlling(), "findus_betrieb.json": betrieb()}


def text(d):
    return json.dumps(d, ensure_ascii=False, indent=2) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pruefen", action="store_true", help="nur vergleichen, nichts schreiben")
    a = ap.parse_args()
    veraltet = []
    for name, d in alle().items():
        pfad = os.path.join(HIER, name)
        neu = text(d)
        alt = open(pfad, encoding="utf-8").read() if os.path.exists(pfad) else None
        if alt != neu:
            veraltet.append(name)
            if not a.pruefen:
                open(pfad, "w", encoding="utf-8", newline="\n").write(neu)
    if a.pruefen and veraltet:
        sys.exit("Nicht aktuell (python3 findus/grafana/erzeugen.py ausführen): " + ", ".join(veraltet))
    print("geschrieben: " + ", ".join(veraltet) if veraltet and not a.pruefen else "alle Dashboards aktuell")


if __name__ == "__main__":
    main()
