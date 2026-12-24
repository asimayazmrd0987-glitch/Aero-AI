@echo off
setlocal
cd /d "%~dp0"
title Arrow Desktop
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -E -s app\server.py
  goto end
)
where py >nul 2>&1
if not errorlevel 1 (
  py -3 -I -c "import sys;sys.exit(sys.version_info[:2] < (3,10))"
  if not errorlevel 1 (
    py -3 -E -s app\server.py
    goto end
  )
)
python -I -c "import sys;sys.exit(sys.version_info[:2] < (3,10))"
if errorlevel 1 (
  echo Install Python 3.12 for Windows and check Add Python to PATH.
  echo See README.txt for the download link.
  pause
  exit /b 1
)
python -E -s app\server.py
:end
if errorlevel 1 pause
