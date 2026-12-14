@echo off
rem FINDUS - FINDUS-Datenbank und Testdatenbank in der lokalen PostgreSQL anlegen, .env schreiben,
rem Migrationen einspielen, ersten Administrator anlegen. Als Administrator ausfuehren.
call "%~dp0..\_umgebung.bat" || exit /b 1
set /p KUERZEL=Kuerzel des ersten Administrators (z. B. abcd): 
set /p NAME=Name des ersten Administrators: 
python windows_betrieb.py postgres --admin "%KUERZEL%" "%NAME%"
pause
