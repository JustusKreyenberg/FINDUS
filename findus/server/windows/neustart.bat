@echo off
rem FINDUS - FINDUS-Server neu starten (der Dienst startet ihn sofort wieder).
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py neustart
pause
