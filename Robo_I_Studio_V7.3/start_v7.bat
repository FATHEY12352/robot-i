@echo off
setlocal enabledelayedexpansion
title Robo_I Studio V7.3 - Auto Setup & Launcher

cd /d "%~dp0"
echo ============================================================================
echo   ROBO_I STUDIO V7.3 - Factory Reset, Zero-Lag Teleop ^& LeRobot AI Suite
echo ============================================================================
echo.

REM 1. Locate Python 3.10+ (python or py -3)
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

if "%PY_CMD%"=="" (
    echo [ERROR] Python 3.10+ was not found in PATH!
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)

for /f "delims=" %%v in ('%PY_CMD% --version 2^>^&1') do set "PY_VER=%%v"
echo [OK] Found %PY_VER%

REM 2. Create virtual environment (.venv) if missing
if not exist ".venv\Scripts\python.exe" (
    echo [*] Creating isolated virtual environment in .venv ...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create .venv virtual environment.
        pause
        exit /b 1
    )
)

call ".venv\Scripts\activate.bat"

REM 3. Smart dependency check: only install what is actually missing (unless --reinstall)
set "FORCE_REINSTALL=0"
if /i "%~1"=="--reinstall" set "FORCE_REINSTALL=1"

echo [*] Checking installed libraries in .venv ...

set "NEED_REQ=0"
python -c "import customtkinter, serial, numpy, PIL, cv2, deepdiff" >nul 2>&1
if errorlevel 1 set "NEED_REQ=1"
if "%FORCE_REINSTALL%"=="1" set "NEED_REQ=1"
if "%NEED_REQ%"=="1" (
    echo [*] Installing missing GUI ^& Hardware packages ^(requirements.txt^)...
    if exist "requirements.txt" (
        pip install -r requirements.txt
        if errorlevel 1 goto :install_error
    )
) else (
    echo [OK] GUI ^& Hardware packages already installed.
)

set "NEED_TORCH=0"
python -c "import torch" >nul 2>&1
if errorlevel 1 set "NEED_TORCH=1"
if "%FORCE_REINSTALL%"=="1" set "NEED_TORCH=1"
if "%NEED_TORCH%"=="1" (
    where nvidia-smi >nul 2>&1
    if not errorlevel 1 (
        echo [GPU] Installing PyTorch with CUDA 12.4 support...
        pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
    ) else (
        echo [CPU] Installing standard PyTorch ^(CPU^)...
        pip install torch torchvision
    )
    if errorlevel 1 goto :install_error
) else (
    echo [OK] PyTorch already installed.
)

set "NEED_LEROBOT=0"
python -c "import lerobot, scservo_sdk" >nul 2>&1
if errorlevel 1 set "NEED_LEROBOT=1"
if "%FORCE_REINSTALL%"=="1" set "NEED_LEROBOT=1"
if "%NEED_LEROBOT%"=="1" (
    echo [*] Installing missing LeRobot ^& Feetech Servo SDK...
    pip install "lerobot[feetech]"
    if errorlevel 1 (
        echo [WARN] lerobot[feetech] failed, trying base lerobot + feetech-servo-sdk...
        pip install lerobot feetech-servo-sdk
        if errorlevel 1 goto :install_error
    )
) else (
    echo [OK] LeRobot ^& Feetech SDK already installed.
)

set "NEED_PLUGIN=0"
python -c "import lerobot_teleoperator_esp32_leader" >nul 2>&1
if errorlevel 1 set "NEED_PLUGIN=1"
if "%FORCE_REINSTALL%"=="1" set "NEED_PLUGIN=1"
if "%NEED_PLUGIN%"=="1" (
    if exist "lerobot_teleoperator_esp32_leader\pyproject.toml" (
        echo [*] Installing local ESP32-C3 + AS5600 LeRobot Leader plugin...
        pip install -e ".\lerobot_teleoperator_esp32_leader" --no-build-isolation --no-deps
        if errorlevel 1 goto :install_error
    )
) else (
    echo [OK] ESP32 AS5600 Leader plugin already installed.
)

echo.

REM 4. Launch Robo_I Studio V7
echo [*] Launching Robo_I Studio V7...
python Robo_I_Studio_V7.py
if errorlevel 1 (
    echo.
    echo [ERROR] Robo_I Studio V7 exited with an error.
    pause
    exit /b 1
)
exit /b 0

:install_error
echo.
echo [ERROR] Package installation failed! Check your internet connection and try again.
echo         You can retry full setup anytime by running: start_v7.bat --reinstall
pause
exit /b 1
