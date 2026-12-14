@echo off
rem FINDUS - Python-Pakete fuer FINDUS fuer alle Benutzer installieren und pruefen. Als Administrator ausfuehren.
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py pakete
pause
