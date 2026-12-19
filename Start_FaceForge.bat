@echo off
setlocal
cd /d "%~dp0"
title Rappelz96 FaceandMoreCreationTool v0.50.0b6
if exist ".faceforge-update/pending.json" (
  if exist "runtime/pythonw.exe" (
    start "" "runtime/pythonw.exe" -I -X utf8 tools/install_update.py --recover --gui --restart
    exit /b 0
  )
  if exist ".venv/Scripts/pythonw.exe" (
    start "" ".venv/Scripts/pythonw.exe" -I -X utf8 tools/install_update.py --recover --gui --restart
    exit /b 0
  )
)

rem 1) Mitgeliefertes Python (runtime\) - nichts zu installieren / bundled Python, nothing to install
if exist "runtime\pythonw.exe" (
  start "" "runtime\pythonw.exe" -I FaceForge.pyw
  exit /b 0
)

rem 2) Eigene Umgebung schon vorhanden / own environment already set up
if exist ".venv\Scripts\pythonw.exe" goto run

rem 3) Python suchen / look for Python
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY goto nopython
%PY% -c "import sys" >nul 2>nul || goto nopython
%PY% -c "import sys; sys.exit(0 if sys.version_info[:2] == (3, 12) else 1)" >nul 2>nul || echo Hinweis: getestet mit Python 3.12 / note: tested with Python 3.12

echo Erstelle virtuelle Umgebung .venv / creating virtual environment .venv ...
%PY% -m venv .venv || goto fail
echo Installiere Pakete aus requirements.txt / installing packages from requirements.txt ...
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto fail

:run
start "" ".venv\Scripts\pythonw.exe" -I FaceForge.pyw
exit /b 0

:nopython
echo Python wurde nicht gefunden / Python was not found.
echo Bitte Python 3.12 installieren (Haken bei "Add python.exe to PATH"):
echo Please install Python 3.12 (tick "Add python.exe to PATH"):
echo https://www.python.org/downloads/
pause
exit /b 1

:fail
echo Einrichtung fehlgeschlagen / setup failed. Ordner .venv loeschen und erneut starten.
echo Delete the .venv folder and start again.
pause
exit /b 1
