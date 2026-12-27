@echo off
title Secure File Sharing Application
cd /d "%~dp0"

echo ========================================
echo    Secure File Sharing Application
echo ========================================
echo.

set "PY_CMD=python"
python --version >nul 2>&1
if errorlevel 1 (
    py -3 --version >nul 2>&1
    if errorlevel 1 (
        echo ERROR: Python is not installed or not in PATH.
        echo Please install Python 3.9+ from https://www.python.org/downloads/
        pause
        exit /b 1
    )
    set "PY_CMD=py -3"
)

%PY_CMD% -c "import cryptography, tkinter" >nul 2>&1
if errorlevel 1 (
    echo Installing required packages...
    %PY_CMD% -m pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies.
        pause
        exit /b 1
    )
)

echo Starting application...
%PY_CMD% main.py
if errorlevel 1 (
    echo.
    echo Application exited with an error.
    pause
)
