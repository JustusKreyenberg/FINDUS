@echo off
rem FINDUS - Dienst starten.
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py start
pause
