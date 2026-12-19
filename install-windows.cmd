@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  py -3.12 -m venv .venv
  if errorlevel 1 goto failure
)
".venv\Scripts\python.exe" -m pip install -r requirements-windows.txt
if errorlevel 1 goto failure
echo Installation complete. Run launch-windows.cmd.
pause
exit /b 0
:failure
echo Installation failed. Check that Python 3.12 x64 with Tcl/Tk is installed.
pause
exit /b 1
