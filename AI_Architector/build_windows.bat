@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set "PYTHON=%~dp0.venv\Scripts\python.exe"
if not exist "%PYTHON%" (
  echo [AI Architector] Creating Python virtual environment...
  where py >nul 2>&1
  if not errorlevel 1 (
    py -3 -m venv "%~dp0.venv"
    if not errorlevel 1 goto :venv_ready
  )
  where python >nul 2>&1
  if errorlevel 1 (
    echo [ERROR] Python 3.11+ is required. Install Python and try again.
    pause
    exit /b 1
  )
  python -m venv "%~dp0.venv"
  if errorlevel 1 exit /b 1
)

:venv_ready

echo [1/4] Installing build dependencies...
"%PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt pyinstaller
if errorlevel 1 goto :error

echo [2/4] Cleaning previous build...
if exist "%~dp0build" rmdir /s /q "%~dp0build"
if exist "%~dp0dist" rmdir /s /q "%~dp0dist"

echo [3/4] Building AI_Architector.exe...
"%PYTHON%" -m PyInstaller --clean --noconfirm AI_Architector.spec
if errorlevel 1 goto :error

echo [4/4] Creating downloadable ZIP...
if not exist "%~dp0..\downloads" mkdir "%~dp0..\downloads"
copy /Y "%~dp0create_shortcuts.ps1" "%~dp0dist\AI_Architector\create_shortcuts.ps1" >nul
"%PYTHON%" "%~dp0build_system\package_windows.py" "%~dp0dist\AI_Architector" "%~dp0..\downloads\AI_Architector_Windows.zip"
if errorlevel 1 goto :error

echo.
echo [SUCCESS] Windows build: %~dp0..\downloads\AI_Architector_Windows.zip
echo.
echo To create Start Menu / Desktop shortcuts after extracting:
echo   1. Extract the ZIP
echo   2. Right-click create_shortcuts.ps1 -> "Run with PowerShell"
echo   3. Or run in PowerShell: .\create_shortcuts.ps1
echo.
echo (Add -AllUsers for all-users install, -NoDesktop to skip desktop icon)
pause
exit /b 0

:error
echo.
echo [ERROR] Windows build failed. Review the messages above.
pause
exit /b 1
