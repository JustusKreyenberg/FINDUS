@echo off
rem FINDUS-App: festen Signierschluessel EINMALIG erzeugen (Anleitung: findus\android\README.md).
rem Der Schluessel kommt in den Passwort-Manager und als Secret zu GitHub - NIE ins Repo.
rem Ergebnis liegt ausserhalb des Repos in %USERPROFILE%\FINDUS-Schluessel.
chcp 65001 >nul
setlocal
set "ZIEL=%USERPROFILE%\FINDUS-Schluessel"

set "KEYTOOL="
if exist "%ProgramFiles%\Android\Android Studio\jbr\bin\keytool.exe" set "KEYTOOL=%ProgramFiles%\Android\Android Studio\jbr\bin\keytool.exe"
if not defined KEYTOOL if exist "%LOCALAPPDATA%\Programs\Android Studio\jbr\bin\keytool.exe" set "KEYTOOL=%LOCALAPPDATA%\Programs\Android Studio\jbr\bin\keytool.exe"
if not defined KEYTOOL (
  where keytool >nul 2>nul && set "KEYTOOL=keytool"
)
if not defined KEYTOOL (
  echo keytool wurde nicht gefunden. Es gehoert zu Android Studio ^(Ordner jbr\bin^).
  pause
  exit /b 1
)

if exist "%ZIEL%\findus-app.p12" (
  echo Es gibt schon einen Schluessel: %ZIEL%\findus-app.p12
  echo Nicht neu erzeugen - sonst lassen sich die Handys nicht mehr updaten.
  pause
  exit /b 1
)
mkdir "%ZIEL%" 2>nul

echo.
echo Passwort fuer den Schluessel: mindestens 12 Zeichen, NUR Buchstaben und Ziffern.
echo Es wird beim Tippen angezeigt. Danach im Passwort-Manager speichern.
set /p "PW=Passwort: "
if "%PW%"=="" exit /b 1

"%KEYTOOL%" -genkeypair -keystore "%ZIEL%\findus-app.p12" -storetype PKCS12 -storepass "%PW%" -keypass "%PW%" ^
  -alias findus -keyalg RSA -keysize 3072 -validity 10000 -dname "CN=FINDUS App"
if errorlevel 1 (
  echo Fehler beim Erzeugen.
  pause
  exit /b 1
)
certutil -f -encodehex "%ZIEL%\findus-app.p12" "%ZIEL%\findus-app.p12.base64.txt" 0x40000001 >nul
set "PW="

echo.
echo Fertig. Im Ordner %ZIEL%:
echo   findus-app.p12             - der Schluessel: in den Passwort-Manager ^(als Anhang^)
echo   findus-app.p12.base64.txt  - Inhalt kommt in das GitHub-Secret FINDUS_KEYSTORE_B64
echo Danach die .txt-Datei loeschen. Weiter: findus\android\README.md, Abschnitt "Fester Signierschluessel".
explorer "%ZIEL%"
pause
