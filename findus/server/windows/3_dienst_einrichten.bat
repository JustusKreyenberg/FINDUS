@echo off
rem FINDUS - FINDUS als Dauerbetrieb einrichten: startet mit Windows, Sicherung taeglich 02:30,
rem Aktualisieren von GitHub alle 15 min, Firewall Port 8080. Als Administrator ausfuehren.
rem Ohne automatische Updates: python windows_betrieb.py dienst-einrichten --ohne-aktualisieren
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py dienst-einrichten
pause
