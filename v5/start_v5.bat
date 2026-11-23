@echo off
setlocal enabledelayedexpansion
title SO-101 Robotics Studio V5 Launcher

cd /d "%~dp0"
echo ====================================================================
echo  🦾 SO-101 Robotics Studio V5 - Physical AI & Hardware Suite
echo ====================================================================

where python >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python 3 was not found in PATH!
    echo Please install Python 3.10+ and add it to PATH.
    pause
    exit /b 1
)

if not exist ".venv" (
    echo [*] Initializing virtual environment in .venv...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    if exist "requirements.txt" (
        pip install -r requirements.txt
    )
) else (
    call .venv\Scripts\activate.bat
)

echo [*] Launching SO-101 Studio V5...
python app_v5.py
if errorlevel 1 (
    echo [ERROR] Application exited with error.
    pause
)
