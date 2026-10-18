@echo off
title CampusGear Server
cd /d "%~dp0"

echo ===================================================
echo             Starting CampusGear Server
echo ===================================================
echo.

:: Try py command first, fall back to python if needed
py -3 --version >nul 2>&1
if %errorlevel% == 0 (
    py server.py 127.0.0.1 5050
) else (
    python server.py 127.0.0.1 5050
)

pause