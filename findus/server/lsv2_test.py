"""FINDUS – LSV2-Lesetest für Heidenhain iTNC 530 (und andere TNC mit LSV2).

NUR LESEN: Die Verbindung läuft im „safe mode“ – das Programm kann nichts in die Maschine schreiben.

    python lsv2_test.py <IP-Adresse> <KST>        z. B. python lsv2_test.py <IP-der-Steuerung> 7044
    python lsv2_test.py --datei TOOL.T <KST>      Werkzeugtabelle auswerten, die per TNCremo geholt wurde

Braucht das Paket pyLSV2 (pip install pyLSV2) – nur für den Netzwerk-Modus.
Ergebnis im Ordner lsv2_<KST>/:
    info.txt          Steuerung, Software, Status, gefundene Tabellen (ohne IP-Adresse)
    TOOL.T            Werkzeugtabelle, unverändert
    TOOL_P.TCH        Platztabelle (Magazin), falls vorhanden
    werkzeuge.csv     Werkzeugtabelle als Tabelle (für FINDUS / Excel)
    plaetze.csv       Platztabelle als Tabelle
Die IP-Adresse wird nirgends gespeichert.
"""
import csv
import os
import sys
import traceback

KANDIDATEN_WZ = ["TNC:\\TOOL.T", "TNC:\\table\\tool.t", "TNC:\\TABLE\\TOOL.T"]
KANDIDATEN_PL = ["TNC:\\TOOL_P.TCH", "TNC:\\table\\tool_p.tch", "TNC:\\TABLE\\TOOL_P.TCH"]


# ------------------------------------------------------------------ Tabellen lesen (ohne Maschine testbar)
def tabelle_lesen(pfad):
    """Heidenhain-Tabelle (.T / .TCH, feste Spaltenbreiten) -> (Kopfzeile, Spalten, Zeilen als dict)."""
    roh = open(pfad, "rb").read()
    for enc in ("utf-8", "cp1252", "latin-1"):
        try:
            text = roh.decode(enc)
            break
        except UnicodeDecodeError:
            pass
    zeilen = [z.rstrip("\r\n") for z in text.splitlines()]
    zeilen = [z for z in zeilen if z.strip()]
    if not zeilen or not zeilen[0].upper().startswith("BEGIN"):
        raise ValueError(f"{pfad}: keine Heidenhain-Tabelle (erste Zeile beginnt nicht mit BEGIN)")
    kopf, titel = zeilen[0], zeilen[1]
    # Spaltenanfänge = Stellen, an denen in der Titelzeile ein Wort beginnt
    starts = [i for i, ch in enumerate(titel) if ch != " " and (i == 0 or titel[i - 1] == " ")]
    namen = [titel[s:e].strip() for s, e in zip(starts, starts[1:] + [None])]
    daten = []
    for z in zeilen[2:]:
        if z.strip().upper().startswith("[END]"):
            break
        werte = [z[s:e].strip() if s < len(z) else "" for s, e in zip(starts, starts[1:] + [None])]
        daten.append(dict(zip(namen, werte)))
    return kopf, namen, daten


def csv_schreiben(pfad, namen, daten):
    with open(pfad, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=namen, delimiter=";")
        w.writeheader()
        w.writerows(daten)


def auswerten(ordner, info):
    for datei, ziel, art in (("TOOL.T", "werkzeuge.csv", "Werkzeugtabelle"), ("TOOL_P.TCH", "plaetze.csv", "Platztabelle")):
        p = os.path.join(ordner, datei)
        if not os.path.exists(p):
            continue
        try:
            kopf, namen, daten = tabelle_lesen(p)
            csv_schreiben(os.path.join(ordner, ziel), namen, daten)
            belegt = [d for d in daten if any(d.get(k) for k in ("NAME", "T") if d.get(k) not in ("", "0"))]
            info.append(f"{art}: {kopf.strip()} – {len(daten)} Zeilen, Spalten: {', '.join(namen)}")
            if art == "Werkzeugtabelle":
                mit_name = [d for d in daten if d.get("NAME")]
                info.append(f"  Werkzeuge mit Namen: {len(mit_name)}; Beispiele: " +
                            ", ".join(f"T{d.get('T')}={d.get('NAME')}" for d in mit_name[:8]))
            else:
                info.append(f"  belegte Plätze: {len(belegt)}")
        except Exception as e:
            info.append(f"{art}: konnte nicht gelesen werden – {e}")


# ------------------------------------------------------------------ Maschine (LSV2)
def versuch(info, titel, f):
    try:
        r = f()
        info.append(f"{titel}: {r}")
        return r
    except Exception as e:
        info.append(f"{titel}: nicht möglich ({type(e).__name__}: {e})")
        return None


def holen(con, remote, lokal):
    """Datei lesen – die Methode heißt in pyLSV2 je nach Version recive_file/receive_file."""
    f = getattr(con, "recive_file", None) or getattr(con, "receive_file")
    try:
        return f(remote_path=remote, local_path=lokal, override_file=True, binary_mode=False)
    except TypeError:
        return f(remote, lokal, override_file=True, binary_mode=False)


def maschine(ip, ordner, info):
    try:
        import pyLSV2
    except ImportError:
        sys.exit("Das Paket pyLSV2 fehlt. Einmal installieren mit:  python -m pip install pyLSV2")
    info.append(f"pyLSV2 Version: {getattr(pyLSV2, '__version__', '?')}")
    con = pyLSV2.LSV2(ip, port=19000, timeout=10, safe_mode=True)   # safe_mode = nur lesen
    con.connect()
    info.append("Verbindung: ok (LSV2, Port 19000, nur lesen)")
    try:
        v = getattr(con, "versions", None)
        if v is not None:
            info.append(f"Steuerung: {getattr(v, 'control', v)}  NC-Software: {getattr(v, 'nc_sw', '')}  "
                        f"PLC: {getattr(v, 'plc', '')}  Optionen: {getattr(v, 'option_bits', '')}")
        elif hasattr(con, "get_versions"):
            info.append(f"Versionen: {con.get_versions()}")
        for name in ("get_execution_status", "get_program_status", "get_tool_information", "get_spindle_tool_status"):
            if hasattr(con, name):
                versuch(info, name, getattr(con, name))
        for art, kand, datei in (("Werkzeugtabelle", KANDIDATEN_WZ, "TOOL.T"), ("Platztabelle", KANDIDATEN_PL, "TOOL_P.TCH")):
            ok = False
            for remote in kand:
                try:
                    if holen(con, remote, os.path.join(ordner, datei)) is not False and os.path.exists(os.path.join(ordner, datei)):
                        info.append(f"{art} gelesen: {remote}")
                        ok = True
                        break
                except Exception as e:
                    info.append(f"{art} unter {remote}: {type(e).__name__}: {e}")
            if not ok:
                info.append(f"{art}: nicht gefunden")
    finally:
        try:
            con.disconnect()
        except Exception:
            pass


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    if sys.argv[1] == "--datei":
        quelle, kst = sys.argv[2], (sys.argv[3] if len(sys.argv) > 3 else "datei")
        ordner = f"lsv2_{kst}"
        os.makedirs(ordner, exist_ok=True)
        import shutil
        ziel = os.path.join(ordner, "TOOL_P.TCH" if quelle.upper().endswith(".TCH") else "TOOL.T")
        if os.path.abspath(quelle) != os.path.abspath(ziel):
            shutil.copyfile(quelle, ziel)
        info = [f"KST {kst} – Datei {os.path.basename(quelle)}"]
    else:
        ip, kst = sys.argv[1], sys.argv[2]
        ordner = f"lsv2_{kst}"
        os.makedirs(ordner, exist_ok=True)
        info = [f"KST {kst} – LSV2-Lesetest"]
        try:
            maschine(ip, ordner, info)
        except SystemExit:
            raise
        except Exception as e:
            info.append(f"FEHLER: {type(e).__name__}: {e}")
            info.append(traceback.format_exc().replace(ip, "<IP>"))
    auswerten(ordner, info)
    text = "\n".join(info)
    if sys.argv[1] != "--datei":
        text = text.replace(sys.argv[1], "<IP>")   # IP-Adresse nie in die Ausgabe
    open(os.path.join(ordner, "info.txt"), "w", encoding="utf-8").write(text + "\n")
    print(text)
    print(f"\nErgebnis im Ordner {ordner}\\  (info.txt, werkzeuge.csv, plaetze.csv)")


if __name__ == "__main__":
    main()
