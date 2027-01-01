@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  where py >nul 2>nul
  if errorlevel 1 (python -m venv .venv) else (py -3 -m venv .venv)
)
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install -r workbench-requirements.txt
if errorlevel 1 goto fail
echo Ready. Run start-workbench.cmd.
pause
exit /b 0
:fail
echo Setup failed. Check Python and pip above.
pause
exit /b 1
