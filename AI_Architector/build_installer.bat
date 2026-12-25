@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

echo ================================================================
echo  AI Architector - Windows Installer Builder
echo ================================================================
echo.

echo [1/3] Building application with PyInstaller...
call build_windows.bat
if errorlevel 1 (
    echo [ERROR] Application build failed.
    pause
    exit /b 1
)

echo.
echo [2/3] Checking for NSIS (makensis)...
where makensis >nul 2>&1
if errorlevel 1 (
    echo [ERROR] NSIS (makensis) not found in PATH.
    echo Install NSIS from https://nsis.sourceforge.io/ and add to PATH.
    pause
    exit /b 1
)

echo [3/3] Building installer with NSIS...
makensis build_installer.nsi
if errorlevel 1 (
    echo [ERROR] NSIS build failed.
    pause
    exit /b 1
)

echo.
echo ================================================================
echo [SUCCESS] Installer created: ..\downloads\AI_Architector_Setup.exe
echo ================================================================
pause
exit /b 0
