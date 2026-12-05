@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Jack - aggiornamenti automatici
if not exist ".venv\Scripts\python.exe" (
  echo Prima esegui installa_jack.bat.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" scripts\aggiorna.py --imposta-token
echo.
pause
