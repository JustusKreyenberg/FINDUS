@echo off
rem FINDUS – einmalig einrichten (Testbetrieb auf einem Windows-Rechner)
call "%~dp0_umgebung.bat" || exit /b 1
echo === FINDUS einrichten ===
echo.
set /p PAKETE=Python-Pakete installieren (openpyxl, pyLSV2, psycopg)? [j/n]: 
if /i "%PAKETE%"=="j" python -m pip install --user -r requirements.txt

python server.py --init || goto fehler

echo.
echo --- Ersten Benutzer anlegen (Rolle admin) ---
set /p KUERZEL=Kuerzel: 
set /p NAME=Name: 
python server.py --benutzer-anlegen "%KUERZEL%" "%NAME%" admin || goto fehler

if exist "daten.json" (
  echo.
  echo daten.json aus dem Prototyp gefunden - wird eingelesen.
  python server.py --import daten.json || goto fehler
)

echo.
echo --- WinTool-Daten (optional) ---
echo Ordner mit den CSV-Dateien aus dem WinTool-Export-Makro in dieses Fenster ziehen
set /p WINTOOL=und Enter druecken (leer = ueberspringen): 
if not "%WINTOOL%"=="" (
  python wintool_import.py %WINTOOL% wintool.json || goto fehler
  python server.py --import wintool.json --quelle wintool || goto fehler
)

echo.
echo Fertig. Jetzt starten.bat doppelklicken.
pause
exit /b 0

:fehler
echo.
echo Es ist ein Fehler aufgetreten (siehe Meldung oben).
pause
exit /b 1
