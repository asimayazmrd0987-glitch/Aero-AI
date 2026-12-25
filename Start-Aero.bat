@echo off
setlocal
cd /d "%~dp0"
title Aero AI
rem Start the installed local AI service if it is not ready yet.
"%SystemRoot%\System32\curl.exe" -fsS --max-time 1 http://127.0.0.1:11434/api/tags >nul 2>&1
if not errorlevel 1 goto ai_ready
if not exist "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe" goto ai_ready
tasklist /FI "IMAGENAME eq ollama app.exe" /NH | find /I "ollama app.exe" >nul
if errorlevel 1 start "" "%LOCALAPPDATA%\Programs\Ollama\ollama app.exe"
:ai_ready

if exist ".aero-env\Scripts\python.exe" (
  ".aero-env\Scripts\python.exe" -E -s app\server.py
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
