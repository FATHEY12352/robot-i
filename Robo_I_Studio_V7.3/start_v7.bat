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

REM 3. First-time dependency installation (skipped on future runs unless --reinstall)
set "SETUP_MARKER=.venv\.v7_setup_done"
if /i "%~1"=="--reinstall" (
    if exist "%SETUP_MARKER%" del "%SETUP_MARKER%"
)

if not exist "%SETUP_MARKER%" (
    echo.
    echo [*] First-time setup detected. Installing required packages...
    echo     This may take a few minutes depending on your internet speed.
    echo.

    echo [1/5] Upgrading pip, setuptools, and wheel...
    python -m pip install --upgrade pip setuptools wheel
    if errorlevel 1 goto :install_error

    echo.
    echo [2/5] Installing GUI ^& Hardware dependencies ^(requirements.txt^)...
    if exist "requirements.txt" (
        pip install -r requirements.txt
        if errorlevel 1 goto :install_error
    )

    echo.
    echo [3/5] Detecting GPU and installing PyTorch...
    where nvidia-smi >nul 2>&1
    if not errorlevel 1 (
        echo [GPU] NVIDIA GPU detected! Installing PyTorch with CUDA 12.4 support...
        pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
    ) else (
        echo [CPU] No NVIDIA GPU detected. Installing standard PyTorch ^(CPU^)...
        pip install torch torchvision
    )
    if errorlevel 1 goto :install_error

    echo.
    echo [4/5] Installing LeRobot ^& Feetech Servo SDK...
    pip install "lerobot[feetech]"
    if errorlevel 1 (
        echo [WARN] lerobot[feetech] failed, trying base lerobot + feetech-servo-sdk...
        pip install lerobot feetech-servo-sdk
        if errorlevel 1 goto :install_error
    )

    echo.
    echo [5/5] Installing local ESP32-C3 + AS5600 LeRobot Leader plugin...
    if exist "lerobot_teleoperator_esp32_leader\pyproject.toml" (
        pip install -e ".\lerobot_teleoperator_esp32_leader" --no-build-isolation --no-deps
        if errorlevel 1 goto :install_error
    )

    echo setup_complete > "%SETUP_MARKER%"
    echo.
    echo [OK] All dependencies installed successfully!
    echo.
) else (
    echo [OK] Environment already configured ^(.venv^). Starting Studio V7...
)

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
