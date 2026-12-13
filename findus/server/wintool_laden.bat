@echo off
rem WinTool-Daten aktualisieren: Ordner mit den CSV-Dateien aus dem Export-Makro auf diese Datei ziehen.
rem In FINDUS gesetzte Kennzeichen (z. B. "Standardwerkzeug") bleiben erhalten.
call "%~dp0_umgebung.bat" || exit /b 1
set "WINTOOL=%~1"
if "%WINTOOL%"=="" set /p WINTOOL=WinTool-Ordner hier hineinziehen und Enter druecken: 
if "%WINTOOL%"=="" exit /b 1
python wintool_import.py %WINTOOL% wintool.json || goto fehler
python server.py --import wintool.json --quelle wintool || goto fehler
echo Fertig.
pause
exit /b 0
:fehler
echo Fehler beim Einlesen (siehe Meldung oben).
pause
exit /b 1
