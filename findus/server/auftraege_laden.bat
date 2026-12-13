@echo off
rem Prodat-Auftraege einlesen: die CSV aus prodat_auftraege.sql auf diese Datei ziehen.
call "%~dp0_umgebung.bat" || exit /b 1
if "%~1"=="" (
  echo Bitte die CSV-Datei mit den Auftraegen auf auftraege_laden.bat ziehen.
  pause
  exit /b 1
)
python auftraege_import.py "%~1" auftraege.json || goto fehler
python server.py --import auftraege.json --quelle prodat_auftraege || goto fehler
echo Fertig.
pause
exit /b 0
:fehler
echo Fehler beim Einlesen (siehe Meldung oben).
pause
exit /b 1
