@echo off
rem LSV2-Lesetest Heidenhain (nur lesend). Die IP-Adresse wird nur eingegeben, nirgends gespeichert.
rem Ohne Netzwerk: die per TNCremo geholte TOOL.T auf diese Datei ziehen.
call "%~dp0_umgebung.bat" || exit /b 1
set /p KST=Kostenstelle der Maschine: 
if not "%~1"=="" (
  python lsv2_test.py --datei "%~1" "%KST%"
) else (
  set /p IP=IP-Adresse der Steuerung: 
  call python lsv2_test.py %%IP%% "%KST%"
)
echo.
echo Ergebnis im Ordner lsv2_%KST%
pause
