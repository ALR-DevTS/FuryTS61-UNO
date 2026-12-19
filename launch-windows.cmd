@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run install-windows.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" furyrgb.py %*
if errorlevel 1 (
  pause
  exit /b 1
)
