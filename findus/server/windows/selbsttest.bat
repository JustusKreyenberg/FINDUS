@echo off
rem FINDUS - Server gegen die Testdatenbank (FINDUS_TEST_DB) pruefen. Die echten Daten bleiben unberuehrt.
call "%~dp0..\_umgebung.bat" || exit /b 1
python selbsttest.py
pause
