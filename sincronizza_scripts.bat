@echo off
rem Aggiorna la cartella scripts/ (app Windows installabile) con l'ultima
rem versione di app/, static/ e requirements.txt di questo progetto.
rem Da lanciare dalla cartella principale di Jack (jack/), ogni volta che si
rem vuole portare scripts/ allo stesso punto del sito online.

cd /d "%~dp0"

echo Aggiorno scripts\app ...
rmdir /s /q "scripts\app" 2>nul
xcopy "app" "scripts\app" /e /i /y /q >nul
rmdir /s /q "scripts\app\__pycache__" 2>nul

echo Aggiorno scripts\static ...
rmdir /s /q "scripts\static" 2>nul
xcopy "static" "scripts\static" /e /i /y /q >nul

echo Aggiorno scripts\requirements.txt ...
copy /y "requirements.txt" "scripts\requirements.txt" >nul

echo.
echo Fatto. scripts\app, scripts\static e scripts\requirements.txt sono ora
echo identici alle cartelle principali del progetto.
echo Nota: gli script scripts\scripts\*.py (aggiorna.py, app_jack.py, ecc.)
echo e i file .bat non vengono tocati da questo script: se li modifichi,
echo restano quelli che hai scritto.
pause
