@echo off
setlocal enabledelayedexpansion
title RoboStudio V10 - Launcher

cd /d "%~dp0"
echo ============================================================================
echo   ROBOSTUDIO V10 - Embodied AI Dual-Arm Studio, Telemetry & Video Suite
echo ============================================================================
echo.

set "RUN_PY="
set "FORCE_REINSTALL=0"
if /i "%~1"=="--reinstall" set "FORCE_REINSTALL=1"

REM 1. Reuse existing local .venv if present
if "%FORCE_REINSTALL%"=="0" (
    if exist ".venv\Scripts\python.exe" (
        ".venv\Scripts\python.exe" -c "import lerobot, customtkinter, torch, paramiko" >nul 2>&1
        if not errorlevel 1 (
            set "RUN_PY=.venv\Scripts\python.exe"
            echo [OK] Using local .venv ^(skipping downloads^).
        )
    )
)

REM 2. Reuse existing ..\V2\.venv if available
if "%RUN_PY%"=="" if "%FORCE_REINSTALL%"=="0" (
    if exist "..\V2\.venv\Scripts\python.exe" (
        "..\V2\.venv\Scripts\python.exe" -c "import lerobot, customtkinter, torch, paramiko" >nul 2>&1
        if not errorlevel 1 (
            set "RUN_PY=..\V2\.venv\Scripts\python.exe"
            echo [OK] Using existing ..\V2\.venv ^(skipping downloads^).
        )
    )
)

REM 3. Reuse global Python if dependencies are already installed
set "PY_CMD="
where python >nul 2>&1
if not errorlevel 1 (
    set "PY_CMD=python"
) else (
    where py >nul 2>&1
    if not errorlevel 1 (
        set "PY_CMD=py -3"
    )
)

if "%RUN_PY%"=="" if "%FORCE_REINSTALL%"=="0" if not "%PY_CMD%"=="" (
    %PY_CMD% -c "import lerobot, customtkinter, torch, paramiko" >nul 2>&1
    if not errorlevel 1 (
        set "RUN_PY=%PY_CMD%"
        echo [OK] Using system Python ^(packages already installed^).
    )
)

if not "%RUN_PY%"=="" goto :launch_v10

REM 4. Create venv only if needed
if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found in PATH!
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [*] Creating .venv...
    %PY_CMD% -m venv --system-site-packages .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
if exist "requirements.txt" (
    python -c "import customtkinter, serial, cv2, PIL, paramiko" >nul 2>&1
    if errorlevel 1 (
        pip install -r requirements.txt
        if errorlevel 1 goto :install_error
    )
)

python -c "import lerobot, scservo_sdk" >nul 2>&1
if errorlevel 1 (
    pip install "lerobot[feetech]"
    if errorlevel 1 goto :install_error
)

python -c "import lerobot_teleoperator_esp32_leader" >nul 2>&1
if errorlevel 1 (
    if exist "lerobot_teleoperator_esp32_leader\pyproject.toml" (
        pip install -e ".\lerobot_teleoperator_esp32_leader" --no-build-isolation --no-deps
        if errorlevel 1 goto :install_error
    )
)

set "RUN_PY=python"

:launch_v10
echo [*] Launching RoboStudio V10...
%RUN_PY% RoboStudio_V10.py
if errorlevel 1 (
    echo.
    echo [ERROR] RoboStudio V10 exited with an error.
    pause
    exit /b 1
)
exit /b 0

:install_error
echo.
echo [ERROR] Package installation failed! Retry with: start_v10.bat --reinstall
pause
exit /b 1
