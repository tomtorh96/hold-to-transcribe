@echo off
setlocal EnableExtensions
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
set "VENV_PYW=%~dp0.venv\Scripts\pythonw.exe"

where py >nul 2>&1
if %ERRORLEVEL%==0 (
  set "PY_BOOT=py -3"
) else (
  set "PY_BOOT=python"
)

if not exist "%VENV_PY%" (
  echo Creating virtual environment...
  %PY_BOOT% -m venv .venv
  if errorlevel 1 (
    echo.
    echo ERROR: Could not create .venv. Install Python 3.10+ from python.org
    pause
    exit /b 1
  )
)

echo Using: %VENV_PY%
echo.
echo Checking dependencies (first run downloads faster-whisper model files)...
"%VENV_PY%" -m pip install --upgrade pip
if errorlevel 1 goto :pip_failed

"%VENV_PY%" -m pip install -r requirements.txt
if errorlevel 1 goto :pip_failed

echo.
echo Starting in system tray (no console). Use Settings ^> Development mode for logs.
start "" "%VENV_PYW%" "%~dp0main.py"
exit /b 0

:pip_failed
echo.
echo ERROR: pip install failed.
pause
exit /b 1
