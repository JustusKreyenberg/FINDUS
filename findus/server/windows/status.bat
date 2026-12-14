@echo off
rem FINDUS - Was laeuft, welcher Programmstand, letzte Sicherung, letzte Meldungen.
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py status
pause
