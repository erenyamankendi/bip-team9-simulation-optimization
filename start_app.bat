@echo off
rem Team 9 optimizer: double-click to start. The first start installs the Python packages (several minutes).
cd /d "%~dp0"
set PY=.venv\Scripts\python.exe
if not exist %PY% (
  py -3.13 -m venv .venv 2>nul || python -m venv .venv
)
if not exist %PY% (
  echo Python 3.13 was not found. Install it from python.org, then start this file again.
  pause
  exit /b 1
)
%PY% -c "import sklearn, stable_baselines3, win32com" 2>nul || %PY% -m pip install -r requirements-simopt.txt
%PY% -m optimizer_app
if errorlevel 1 pause
