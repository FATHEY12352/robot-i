#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "===================================================================="
echo " 🦾 SO-101 Robotics Studio V5 - Physical AI & Hardware Suite"
echo "===================================================================="

if ! command -v python3 &> /dev/null; then
    echo "[ERROR] python3 not found! Please install python3, python3-venv, and python3-pip."
    exit 1
fi

if [ ! -d ".venv" ]; then
    echo "[*] Creating .venv virtual environment..."
    python3 -m venv .venv
    source .venv/bin/activate
    pip install --upgrade pip
    if [ -f "requirements.txt" ]; then
        pip install -r requirements.txt
    fi
else
    source .venv/bin/activate
fi

echo "[*] Launching SO-101 Studio V5..."
python3 app_v5.py
