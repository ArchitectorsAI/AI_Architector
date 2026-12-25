@echo off
cd /d "%~dp0"
title AI Architector - AI Server

set "PY_EXE=python"
if exist ".venv\Scripts\python.exe" set "PY_EXE=.venv\Scripts\python.exe"
if exist "venv\Scripts\python.exe" set "PY_EXE=venv\Scripts\python.exe"
if exist "AI_Architector\.venv\Scripts\python.exe" set "PY_EXE=AI_Architector\.venv\Scripts\python.exe"

if "%PY_EXE%"=="python" (
    where py >nul 2>nul && set "PY_EXE=py"
)

echo ========================================
echo  AI Architector - Starting AI Server
echo  Using Python: %PY_EXE%
echo ========================================
echo.

start "AI_Architector_Server" cmd /k ""%PY_EXE%" server.py --port 8080"

timeout /t 2 /nobreak >nul
start "" "http://localhost:8080/index.html"

echo Server is running. Close the server window to stop.
pause
