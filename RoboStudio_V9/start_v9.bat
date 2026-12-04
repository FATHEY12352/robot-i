@echo off
setlocal enabledelayedexpansion
title RoboStudio V9 - Launcher

cd /d "%~dp0"
echo ============================================================================
echo   ROBOSTUDIO V9 - Remote Raspberry Pi AI Cluster ^& LeRobot Suite
echo ============================================================================
echo.

set "RUN_PY="
set "FORCE_REINSTALL=0"
if /i "%~1"=="--reinstall" set "FORCE_REINSTALL=1"

REM 1. Reuse existing complete .venv if present (zero downloads)
if "%FORCE_REINSTALL%"=="0" (
    if exist ".venv\Scripts\python.exe" (
        ".venv\Scripts\python.exe" -c "import lerobot, customtkinter, torch, paramiko" >nul 2>&1
        if not errorlevel 1 (
            set "RUN_PY=.venv\Scripts\python.exe"
            echo [OK] Using local .venv ^(already installed, skipping downloads^).
        )
    )
)

REM 2. Reuse existing ..\V2\.venv if available (zero downloads)
if "%RUN_PY%"=="" if "%FORCE_REINSTALL%"=="0" (
    if exist "..\V2\.venv\Scripts\python.exe" (
        "..\V2\.venv\Scripts\python.exe" -c "import lerobot, customtkinter, torch, paramiko" >nul 2>&1
        if not errorlevel 1 (
            set "RUN_PY=..\V2\.venv\Scripts\python.exe"
            echo [OK] Using existing ..\V2\.venv ^(skipping all downloads^).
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
        echo [OK] Using system Python ^(packages already installed, zero downloads^).
    )
)

if not "%RUN_PY%"=="" goto :launch_v9

REM 4. Only if nothing worked (or --reinstall passed): create venv and install ONLY missing packages
if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found in PATH!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo [*] Creating .venv ^(sharing existing system site-packages so installed packages are reused^)...
    %PY_CMD% -m venv --system-site-packages .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"
echo [*] Checking packages ^(only missing packages will be installed^)...

if exist "requirements.txt" (
    python -c "import customtkinter, serial, cv2, PIL, paramiko" >nul 2>&1
    if errorlevel 1 (
        echo [1/4] Installing missing GUI/Hardware/SSH dependencies...
        pip install -r requirements.txt
        if errorlevel 1 goto :install_error
    ) else (
        echo [1/4] GUI, Hardware ^& SSH packages already installed. Skipping.
    )
)

python -c "import torch, torchvision" >nul 2>&1
if errorlevel 1 (
    echo [2/4] Installing missing PyTorch...
    where nvidia-smi >nul 2>&1
    if not errorlevel 1 (
        pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
    ) else (
        pip install torch torchvision
    )
    if errorlevel 1 goto :install_error
) else (
    echo [2/4] PyTorch already installed. Skipping.
)

python -c "import lerobot, scservo_sdk" >nul 2>&1
if errorlevel 1 (
    echo [3/4] Installing missing LeRobot ^& Feetech SDK...
    pip install "lerobot[feetech]"
    if errorlevel 1 (
        pip install lerobot feetech-servo-sdk
        if errorlevel 1 goto :install_error
    )
) else (
    echo [3/4] LeRobot ^& Feetech SDK already installed. Skipping.
)

python -c "import lerobot_teleoperator_esp32_leader" >nul 2>&1
if errorlevel 1 (
    if exist "lerobot_teleoperator_esp32_leader\pyproject.toml" (
        echo [4/4] Installing local ESP32-C3 Leader plugin...
        pip install -e ".\lerobot_teleoperator_esp32_leader" --no-build-isolation --no-deps
        if errorlevel 1 goto :install_error
    )
) else (
    echo [4/4] ESP32-C3 Leader plugin already installed. Skipping.
)

set "RUN_PY=python"

:launch_v9
echo [*] Launching RoboStudio V9...
%RUN_PY% RoboStudio_V9.py
if errorlevel 1 (
    echo.
    echo [ERROR] RoboStudio V9 exited with an error.
    pause
    exit /b 1
)
exit /b 0

:install_error
echo.
echo [ERROR] Package installation failed! Check your internet connection and try again.
echo         Retry anytime with: start_v9.bat --reinstall
pause
exit /b 1
