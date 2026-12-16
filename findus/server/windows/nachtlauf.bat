@echo off
rem FINDUS - Nachtlauf jetzt: Probe-Import, Datenqualitaet, Selbsttest, Datenschutz. Laeuft sonst taeglich 03:40.
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py nachtlauf
pause
