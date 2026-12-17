@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "JACK_RADICE=%CD%"
set "PEZZI=scripts"
if exist "scripts\scripts\configura.py" set "PEZZI=scripts\scripts"
title Jack

echo ============================================================
echo  Jack - avvio
echo ============================================================
echo.

rem --- 1) Trova Python ---------------------------------------------------
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
  where python >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python non e' installato.
  echo.
  echo 1. Scaricalo da https://www.python.org/downloads/
  echo 2. Nell'installer metti la spunta su "Add python.exe to PATH"
  echo 3. Finita l'installazione, fai di nuovo doppio clic su questo file.
  echo.
  pause
  exit /b 1
)

rem --- 2) Ambiente e dipendenze (la prima volta ci vogliono un paio di minuti)
if not exist ".venv\Scripts\python.exe" (
  echo Preparo l'ambiente, solo la prima volta...
  %PY% -m venv .venv
  if errorlevel 1 (
    echo Non sono riuscito a creare l'ambiente Python.
    pause
    exit /b 1
  )
)
call ".venv\Scripts\activate.bat"
echo Controllo i componenti...
python -m pip install --quiet --disable-pip-version-check -r requirements.txt
if errorlevel 1 (
  echo.
  echo Installazione dei componenti non riuscita: controlla la connessione a Internet e riprova.
  pause
  exit /b 1
)

rem --- 3) Prima configurazione ---------------------------------------------
if not exist ".env" (
  python "%PEZZI%\configura.py"
  if not exist ".env" (
    echo.
    echo Configurazione non completata.
    pause
    exit /b 1
  )
)

rem --- 4) Avvio -------------------------------------------------------------
echo.
echo Jack si apre nel browser tra pochi secondi: http://127.0.0.1:8000
echo Per spegnerlo chiudi questa finestra (o premi Ctrl+C).
echo.
start "" /min cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8000"
set JACK_PORTA=8000
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

echo.
echo Jack si e' fermato. Se vedi un errore qui sopra, la porta 8000 potrebbe essere gia' occupata
echo (Jack gia' aperto in un'altra finestra?).
pause
