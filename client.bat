@echo off
title CampusGear Client
cd /d "%~dp0"

echo ===================================================
echo             Starting CampusGear Client
echo ===================================================
echo.

:: Try py command first, fall back to python if needed
py -3 --version >nul 2>&1
if %errorlevel% == 0 (
    py client.py 127.0.0.1 5050
) else (
    python client.py 127.0.0.1 5050
)

pause