@echo off
rem FINDUS starten (Testbetrieb). Fenster offen lassen, solange FINDUS laufen soll.
call "%~dp0_umgebung.bat" || exit /b 1
echo === FINDUS ===
echo Auf dem Handy (gleiches WLAN) eine dieser Adressen mit :8080 eintragen:
ipconfig | findstr /c:"IPv4"
echo.
echo Beim ersten Start fragt die Windows-Firewall: "Private Netzwerke" zulassen.
echo Beenden: Fenster schliessen oder Strg+C.
echo.
python server.py --host 0.0.0.0 --port 8080
pause
