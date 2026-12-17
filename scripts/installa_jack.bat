@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "JACK_RADICE=%CD%"
set "PEZZI=scripts"
if exist "scripts\scripts\configura.py" set "PEZZI=scripts\scripts"
title Installazione di Jack

echo ============================================================
echo  Jack - installazione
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

rem Finestra nativa senza barra del browser (facoltativa: se non si installa, Jack usa Edge/Chrome)
python -m pip install --quiet --disable-pip-version-check -r requirements_finestra.txt >nul 2>nul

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

rem --- 4) Icona sul desktop e nel menu Start ----------------------------
echo.
echo Creo l'icona di Jack sul desktop...
powershell -NoProfile -ExecutionPolicy Bypass -File "%PEZZI%\crea_collegamenti.ps1" -Radice "%CD%"
if errorlevel 1 (
  echo Non sono riuscito a creare l'icona. Puoi comunque usare avvia_jack.bat.
  pause
  exit /b 1
)

echo.
echo ============================================================
echo  Fatto! Sul desktop trovi l'icona "Jack": fai doppio clic
echo  per aprirlo come app. Aprendolo parte da solo, chiudendo la
echo  finestra si spegne.
echo ============================================================
echo.
start "" "%CD%\.venv\Scripts\pythonw.exe" "%CD%\scripts\app_jack.py"
timeout /t 5 >nul
