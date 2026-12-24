@echo off
setlocal
cd /d "%~dp0"
title Arrow - Install free local neural speech
echo Close Arrow first. This downloads Piper and a US English neural voice.
if exist ".venv\Scripts\python.exe" goto deps
py -3.12 -I -m venv .venv
if not errorlevel 1 goto deps
python -I -c "import struct,sys; sys.exit(sys.version_info[:2] != (3,12) or struct.calcsize('P') != 8)"
if errorlevel 1 goto fail
python -I -m venv .venv
if errorlevel 1 goto fail
:deps
".venv\Scripts\python.exe" -I -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -I app\live_voice.py
if errorlevel 1 goto fail
echo Done. Open Start-Arrow.bat.
pause
exit /b 0
:fail
echo Setup failed. Check your internet, 64-bit Python 3.12 and Visual C++ runtime.
echo See README.txt. You can still start Arrow with a local system voice.
pause
exit /b 1
