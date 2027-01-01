@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Run setup-workbench.cmd first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -X utf8 workbench.py
if errorlevel 1 pause
