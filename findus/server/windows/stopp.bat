@echo off
rem FINDUS - Dienst anhalten (z. B. vor einer Wiederherstellung).
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py stopp
pause
