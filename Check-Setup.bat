@echo off
setlocal
cd /d "%~dp0"
title Arrow Desktop - Check setup
echo Arrow Desktop - Windows setup check
echo.
ver
where py >nul 2>&1
if errorlevel 1 (
  python --version
) else (
  py -3 --version
)
echo.
echo Installed speech recognizers - look for en-US
"%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe" -NoProfile -Command "Add-Type -AssemblyName System.Speech; [System.Speech.Recognition.SpeechRecognitionEngine]::InstalledRecognizers() | Select-Object Culture,Description | Format-Table -AutoSize"
echo.
echo Optional local AI models
where ollama >nul 2>&1
if errorlevel 1 (
  echo Ollama was not found. The desktop commands can still run.
) else (
  ollama list
)
echo.
echo Check the microphone by speaking after clicking the microphone in Arrow.
pause
