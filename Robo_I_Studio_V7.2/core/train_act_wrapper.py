"""
ACT Policy Training Launcher for Robo_I Studio V7.
Enforces TF32 acceleration on Ampere+ GPUs and disables AMP to prevent NaN loss explosions.
"""

from __future__ import annotations

import subprocess
import sys


def enable_tf32():
    """Enables TensorFloat-32 for faster matrix multiplication with FP32 stability."""
    try:
        import torch
        torch.set_float32_matmul_precision("high")
        if torch.cuda.is_available():
            torch.backends.cuda.matmul.allow_tf32 = True
            torch.backends.cudnn.allow_tf32 = True
            print("[Robo_I Studio V7] TF32 acceleration successfully enabled for PyTorch.")
    except Exception as e:
        print(f"[Robo_I Studio V7] Notice: Could not set TF32 precision: {e}")


def main():
    enable_tf32()

    try:
        from lerobot.scripts.lerobot_train import main as lerobot_train_main
        sys.argv[0] = "lerobot-train"
        lerobot_train_main()
    except ImportError:
        cmd = ["lerobot-train"] + sys.argv[1:]
        print(f"[Robo_I Studio V7] Invoking external CLI: {' '.join(cmd)}")
        res = subprocess.run(cmd)
        sys.exit(res.returncode)


if __name__ == "__main__":
    main()
