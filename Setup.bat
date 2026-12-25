@echo off
setlocal
cd /d "%~dp0"
py -3.12 -c "import struct,sys;sys.exit(struct.calcsize('P')!=8)" || goto missing
if not exist ".venv\Scripts\python.exe" py -3.12 -m venv .venv
if not exist ".venv\Scripts\python.exe" goto fail
".venv\Scripts\python.exe" -m pip install --prefer-binary -r requirements.txt || goto fail
".venv\Scripts\python.exe" build-tools\models.py || goto fail
echo Ready. Double-click Start.bat.
pause
exit /b 0
:missing
echo Install Python 3.12 x64 with the Windows Python launcher.
:fail
echo Setup stopped. Check the first error above.
pause
exit /b 1
