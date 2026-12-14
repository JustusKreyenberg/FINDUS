@echo off
rem FINDUS - Eingangsordner jetzt verarbeiten (WinTool-CSV, Prodat-Auftraege-CSV). Laeuft sonst alle 15 min.
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py importieren
pause
