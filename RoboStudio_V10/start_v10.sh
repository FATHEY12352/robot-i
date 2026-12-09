#!/usr/bin/env bash
set -euo pipefail

# ============================================================================
#   ROBOSTUDIO V10 - Linux Auto-Setup & Launcher
#   Usage:
#     ./start_v10.sh               # Auto-reuse or install missing deps, then launch GUI
#     ./start_v10.sh --reinstall   # Force fresh .venv + full training/GUI setup
#     ./start_v10.sh --install-only# Install everything for training without opening GUI
# ============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

echo "============================================================================"
echo "  ROBOSTUDIO V10 - Embodied AI Dual-Arm Studio, Telemetry & Video Suite"
echo "============================================================================"
echo ""

FORCE_REINSTALL=0
INSTALL_ONLY=0
for arg in "$@"; do
    case "$arg" in
        --reinstall) FORCE_REINSTALL=1 ;;
        --install-only) INSTALL_ONLY=1 ;;
    esac
done

check_all_imports() {
    local py_bin="$1"
    "$py_bin" -c "import lerobot, customtkinter, torch, torchvision, paramiko, cv2, PIL, serial, rerun, lerobot_teleoperator_esp32_leader" >/dev/null 2>&1
}

RUN_PY=""

# 1. Reuse existing local .venv if complete
if [[ "$FORCE_REINSTALL" -eq 0 && -x ".venv/bin/python" ]]; then
    if check_all_imports ".venv/bin/python"; then
        RUN_PY=".venv/bin/python"
        echo "[OK] Using local .venv (all packages already installed)."
    fi
fi

# 2. Reuse sibling ../V2/.venv if complete
if [[ -z "$RUN_PY" && "$FORCE_REINSTALL" -eq 0 && -x "../V2/.venv/bin/python" ]]; then
    if check_all_imports "../V2/.venv/bin/python"; then
        RUN_PY="../V2/.venv/bin/python"
        echo "[OK] Using existing ../V2/.venv (skipping downloads)."
    fi
fi

# 3. Find python3 (3.10+)
PY_CMD=""
if command -v python3 >/dev/null 2>&1; then
    PY_CMD="python3"
elif command -v python >/dev/null 2>&1; then
    PY_CMD="python"
fi

if [[ -z "$PY_CMD" ]]; then
    echo "[ERROR] Python 3.10+ not found! Install it first (e.g. sudo apt update && sudo apt install -y python3 python3-venv python3-tk python3-pip)"
    exit 1
fi

if [[ -z "$RUN_PY" && "$FORCE_REINSTALL" -eq 0 ]]; then
    if check_all_imports "$PY_CMD"; then
        RUN_PY="$PY_CMD"
        echo "[OK] Using system Python (all packages already installed)."
    fi
fi

# 4. Install missing packages into .venv
if [[ -z "$RUN_PY" ]]; then
    # Check tkinter on Linux (needed for CustomTkinter GUI)
    if [[ "$INSTALL_ONLY" -eq 0 ]] && ! "$PY_CMD" -c "import tkinter" >/dev/null 2>&1; then
        echo "[WARN] python3-tk is missing (required for RoboStudio V10 GUI)."
        if command -v apt-get >/dev/null 2>&1; then
            echo "[*] Installing python3-tk and python3-venv via apt-get..."
            sudo apt-get update && sudo apt-get install -y python3-tk python3-venv python3-dev build-essential libgl1
        else
            echo "[ERROR] Please install tkinter for Python 3 (e.g. python3-tk / tk) and re-run."
            exit 1
        fi
    fi

    if [[ "$FORCE_REINSTALL" -eq 1 && -d ".venv" ]]; then
        echo "[*] Removing existing .venv for clean --reinstall..."
        rm -rf .venv
    fi

    if [[ ! -x ".venv/bin/python" ]]; then
        echo "[*] Creating .venv..."
        if ! "$PY_CMD" -m venv --system-site-packages .venv 2>/dev/null; then
            if command -v apt-get >/dev/null 2>&1; then
                sudo apt-get update && sudo apt-get install -y python3-venv
                "$PY_CMD" -m venv --system-site-packages .venv
            else
                echo "[ERROR] Failed to create .venv. Install python3-venv and retry."
                exit 1
            fi
        fi
    fi

    # shellcheck disable=SC1091
    source ".venv/bin/activate"
    python -m pip install --upgrade pip wheel setuptools

    echo "[*] Checking and installing missing dependencies..."

    if [[ -f "requirements.txt" ]]; then
        if ! python -c "import customtkinter, serial, cv2, PIL, paramiko, deepdiff" >/dev/null 2>&1; then
            echo "[1/5] Installing GUI, OpenCV, Serial & SSH dependencies..."
            pip install -r requirements.txt
        else
            echo "[1/5] GUI, OpenCV, Serial & SSH packages already installed."
        fi
    fi

    if ! python -c "import torch, torchvision" >/dev/null 2>&1; then
        echo "[2/5] Installing PyTorch..."
        if command -v nvidia-smi >/dev/null 2>&1; then
            echo "      NVIDIA GPU detected — installing CUDA PyTorch (cu124)..."
            pip install torch torchvision --index-url https://download.pytorch.org/whl/cu124
        else
            echo "      No NVIDIA GPU detected — installing standard PyTorch..."
            pip install torch torchvision
        fi
    else
        echo "[2/5] PyTorch already installed."
    fi

    if ! python -c "import lerobot, scservo_sdk" >/dev/null 2>&1; then
        echo "[3/5] Installing LeRobot + Feetech Servo SDK..."
        if ! pip install "lerobot[feetech]"; then
            pip install lerobot feetech-servo-sdk
        fi
    else
        echo "[3/5] LeRobot & Feetech SDK already installed."
    fi

    if ! python -c "import rerun" >/dev/null 2>&1; then
        echo "[4/5] Installing Rerun SDK (live dual-cam + waveform monitor)..."
        pip install rerun-sdk
    else
        echo "[4/5] Rerun SDK already installed."
    fi

    if ! python -c "import lerobot_teleoperator_esp32_leader" >/dev/null 2>&1; then
        if [[ -f "lerobot_teleoperator_esp32_leader/pyproject.toml" ]]; then
            echo "[5/5] Installing local ESP32-C3 Leader plugin..."
            pip install -e "./lerobot_teleoperator_esp32_leader" --no-build-isolation --no-deps
        fi
    else
        echo "[5/5] ESP32-C3 Leader plugin already installed."
    fi

    RUN_PY=".venv/bin/python"
fi

# 5. Linux serial port permission check (/dev/ttyACM* & /dev/ttyUSB*)
if ! id -nG "$USER" | grep -qw "dialout"; then
    echo ""
    echo "[NOTE] User '$USER' is not in 'dialout' group (needed for /dev/ttyACM* and /dev/ttyUSB*)."
    echo "       Run once if serial ports give PermissionError: sudo usermod -aG dialout $USER && newgrp dialout"
fi

if [[ "$INSTALL_ONLY" -eq 1 ]]; then
    echo ""
    echo "[OK] Setup complete (--install-only). Ready for training!"
    exit 0
fi

echo ""
echo "[*] Launching RoboStudio V10..."
exec "$RUN_PY" RoboStudio_V10.py
