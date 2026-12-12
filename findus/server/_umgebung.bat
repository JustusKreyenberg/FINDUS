@echo off
rem FINDUS – gemeinsame Einstellungen fuer alle .bat-Dateien (wird mit "call" eingebunden).
rem Liegt neben server.py eine Datei .env (Vorlage: .env.example im Repo), werden ihre Werte gesetzt,
rem z. B. FINDUS_DB=postgresql://findus:PASSWORT@server/findus. Ohne .env: Testbetrieb mit findus.db.
chcp 65001 >nul
cd /d "%~dp0"
if exist ".env" (
  for /f "usebackq eol=# tokens=1,* delims==" %%a in (".env") do if not "%%b"=="" set "%%a=%%b"
)
where python >nul 2>nul
if errorlevel 1 (
  echo Python wurde nicht gefunden. Bitte Python 3.10+ von python.org installieren
  echo und dabei "Add python.exe to PATH" anhaken.
  pause
  exit /b 1
)
exit /b 0
