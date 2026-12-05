@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Jack - indirizzo per il telefono (anche fuori casa)
echo.
echo  Questo programma crea un indirizzo internet TEMPORANEO (https) per aprire Jack dal
echo  telefono anche fuori casa. Usa il servizio gratuito Cloudflare "quick tunnel".
echo.
echo  Attenzione:
echo   - L'indirizzo e' pubblico: chi lo conosce vede la pagina di accesso. Servono comunque
echo     nome utente e password (dopo 5 errori scatta un blocco di 15 minuti).
echo   - Da telefono Jack NON puo' comandare il computer, anche con questo indirizzo.
echo   - Jack deve essere gia' aperto sul computer. Chiudi questa finestra per spegnere l'indirizzo.
echo.
set "CF=%~dp0dati_locali\cloudflared.exe"
if not exist "dati_locali" mkdir "dati_locali"
if not exist "%CF%" (
  echo Scarico cloudflared (programma ufficiale Cloudflare, una volta sola^)...
  powershell -NoProfile -Command "try { Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile '%CF%' } catch { exit 1 }"
  if errorlevel 1 (
    echo Non sono riuscito a scaricarlo. Controlla la connessione e riprova.
    del "%CF%" 2>nul
    pause
    exit /b 1
  )
)
echo.
echo Tra qualche secondo qui sotto compare un indirizzo che finisce con trycloudflare.com:
echo apri quello dal telefono. Poi puoi aggiungerlo alla schermata Home come app.
echo.
"%CF%" tunnel --url http://127.0.0.1:8000 --no-autoupdate
pause
