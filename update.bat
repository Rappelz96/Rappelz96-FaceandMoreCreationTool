@echo off
setlocal
cd /d "%~dp0"
if not exist "runtime\python.exe" (
  echo FaceForge runtime missing.
  pause
  exit /b 1
)
"runtime\python.exe" -I tools\install_update.py %*
set "update_result=%errorlevel%"
pause
exit /b %update_result%
