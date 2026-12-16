@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo [AI Architector] Virtual environment is missing.
  echo Run build_windows.bat or: py -3.14 -m venv .venv
  pause
  exit /b 1
)

set "PYTHONPATH=%~dp0"
"%PYTHON%" -c "import customtkinter, PIL, requests" >nul 2>&1
if errorlevel 1 (
  echo [AI Architector] Installing missing Python dependencies...
  "%PYTHON%" -m pip install -r "%~dp0requirements.txt"
  if errorlevel 1 (
    echo [ERROR] Dependency installation failed.
    pause
    exit /b 1
  )
)

echo [AI Architector] Starting the professional workspace...
"%PYTHON%" "%~dp0desktop_main.py"
if errorlevel 1 (
  echo.
  echo [ERROR] AI Architector stopped unexpectedly. See logs\architector.log.
  pause
)
endlocal
