@echo off
setlocal
cd /d "%~dp0"
title Aero AI - Windows setup
echo Close any older copy of Aero first. This sets up the microphone and voice.
if exist ".aero-env\Scripts\python.exe" goto packages
py -3.12 -I -c "import struct,sys;sys.exit(struct.calcsize('P') != 8)"
if errorlevel 1 goto fallback
py -3.12 -I -m venv .aero-env
if errorlevel 1 goto fail
goto packages
:fallback
python -I -c "import struct,sys;sys.exit(sys.version_info[:2] != (3,12) or struct.calcsize('P') != 8)"
if errorlevel 1 goto missing
python -I -m venv .aero-env
if errorlevel 1 goto fail
:packages
".aero-env\Scripts\python.exe" -I -m pip install --prefer-binary -r requirements.txt
if errorlevel 1 goto fail
".aero-env\Scripts\python.exe" -E -s app\setup_mic.py
if errorlevel 1 goto fail
".aero-env\Scripts\python.exe" -I app\live_voice.py
if errorlevel 1 goto fail
echo Ready. Open Start-Aero.bat, then Settings and Test microphone.
pause
exit /b 0
:missing
echo Please install Python 3.12 x64 with the launcher, then run setup again.
echo https://www.python.org/downloads/release/python-31210/
echo Or use this command in PowerShell: winget install -e --id Python.Python.3.12
pause
exit /b 1
:fail
echo Setup failed. Check the first error above and see README.txt.
echo Install the Visual C++ x64 runtime for missing DLL errors.
pause
exit /b 1
