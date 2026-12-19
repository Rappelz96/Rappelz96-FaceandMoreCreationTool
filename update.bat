@echo off
setlocal
cd /d "%~dp0"
set "FF_UPDATE_PY=runtime\python.exe"
if not exist "%FF_UPDATE_PY%" set "FF_UPDATE_PY=.venv\Scripts\python.exe"
if not exist "%FF_UPDATE_PY%" (
  echo FaceForge runtime missing.
  pause
  exit /b 1
)
"%FF_UPDATE_PY%" -I -X utf8 tools\install_update.py --restart %*
set "update_result=%errorlevel%"
if not "%update_result%"=="0" pause
exit /b %update_result%
