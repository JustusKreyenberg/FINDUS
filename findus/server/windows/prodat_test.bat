@echo off
rem FINDUS - Lesenden Zugang zu Prodat pruefen (PRODAT_DSN in der .env).
call "%~dp0..\_umgebung.bat" || exit /b 1
python windows_betrieb.py prodat-test
pause
