@echo off
rem FINDUS - Sicherung jetzt erstellen (laeuft sonst taeglich ueber die Aufgabenplanung).
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py sicherung
pause
