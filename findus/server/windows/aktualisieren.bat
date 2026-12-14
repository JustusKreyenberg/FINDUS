@echo off
rem FINDUS - Neuen Stand von GitHub main jetzt holen und einspielen (laeuft sonst alle 15 min).
rem Nur anzeigen, was kaeme: python windows_betrieb.py aktualisieren --pruefen
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py aktualisieren --pruefen
python windows_betrieb.py aktualisieren
pause
