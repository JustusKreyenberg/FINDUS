@echo off
rem Verbrauchswerkzeuge einlesen.
rem   Findus-Ordner (mit Inventur\ und WinTool\) auf diese Datei ziehen: verbrauch.json wird neu gebaut und eingelesen.
rem   Doppelklick ohne Ordner: vorhandene verbrauch.json einlesen.
call "%~dp0_umgebung.bat" || exit /b 1
if not "%~1"=="" (
  python verbrauch_import.py "%~1" verbrauch.json || goto fehler
)
if not exist "verbrauch.json" (
  echo verbrauch.json fehlt. Bitte den Findus-Ordner auf verbrauch_laden.bat ziehen.
  pause
  exit /b 1
)
python server.py --import verbrauch.json --quelle verbrauch || goto fehler
echo Fertig. Die Bestaende stehen jetzt auf dem Stand der Datei.
pause
exit /b 0
:fehler
echo Fehler beim Einlesen (siehe Meldung oben).
pause
exit /b 1
