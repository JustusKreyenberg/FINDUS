@echo off
rem FINDUS - Python-Pakete fuer FINDUS installieren (psycopg, openpyxl, pyLSV2). Als Administrator ausfuehren.
call "%~dp0..\_umgebung.bat" || exit /b 1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
pause
