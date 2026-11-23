"""
Environment and Hardware Discovery Manager for SO-101 Studio V5.
Enumerates serial ports, checks CUDA GPU acceleration, and verifies PyTorch/LeRobot.
"""

from __future__ import annotations

import logging
import platform
import shutil
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import serial.tools.list_ports
except ImportError:
    serial = None

logger = logging.getLogger("V5.EnvManager")


class EnvManager:
    """Provides system diagnostics and hardware port enumeration."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path(__file__).resolve().parents[1]

    def list_serial_ports(self) -> List[Dict[str, str]]:
        """Scans all available COM / ttyUSB ports."""
        ports = []
        if serial is None:
            return ports
        try:
            for p in serial.tools.list_ports.comports():
                ports.append({
                    "port": p.device,
                    "desc": p.description or p.device,
                    "hwid": p.hwid or "",
                })
        except Exception as e:
            logger.debug(f"Port listing error: {e}")
        return sorted(ports, key=lambda x: x["port"])

    def get_system_summary(self) -> Dict[str, Any]:
        """Returns hardware and environment capabilities."""
        has_cuda = False
        cuda_device_name = "N/A"
        try:
            import torch
            has_cuda = torch.cuda.is_available()
            if has_cuda:
                cuda_device_name = torch.cuda.get_device_name(0)
        except Exception:
            pass

        has_lerobot = shutil.which("lerobot-record") is not None

        return {
            "platform": platform.platform(),
            "python_version": platform.python_version(),
            "has_cuda": has_cuda,
            "cuda_device": cuda_device_name,
            "has_lerobot": has_lerobot,
            "serial_available": serial is not None,
        }
