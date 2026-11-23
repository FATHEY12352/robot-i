"""
Cloud Dataset Packager and AI Checkpoint Importer for Remote GPU Training.
Prepares compressed ZIP packages for cloud training (RTX 4090 / A100)
and validates downloaded trained models.
"""

from __future__ import annotations

import json
import logging
import os
import shutil
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger("V5.CloudPackager")


class CloudPackager:
    """Handles dataset compression for cloud training and model checkpoint verification."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path(__file__).resolve().parents[1]

    def pack_dataset(self, dataset_dir: Path | str, output_zip_path: Optional[Path | str] = None) -> Tuple[bool, str]:
        """Compresses dataset folder into clean uploadable ZIP."""
        d_path = Path(dataset_dir)
        if not d_path.exists() or not d_path.is_dir():
            return False, f"Dataset directory {d_path} does not exist."

        out_zip = Path(output_zip_path) if output_zip_path else (self.root_dir / "exports" / f"{d_path.name}.zip")
        out_zip.parent.mkdir(parents=True, exist_ok=True)

        try:
            with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
                for root, _, files in os.walk(d_path):
                    for file in files:
                        full_p = Path(root) / file
                        arc_p = full_p.relative_to(d_path.parent)
                        zf.write(full_p, arc_p)
            size_mb = round(out_zip.stat().st_size / (1024 * 1024), 2)
            return True, f"Packed dataset successfully into {out_zip.name} ({size_mb} MB)."
        except Exception as e:
            return False, f"Error packing dataset: {e}"

    def inspect_checkpoint(self, checkpoint_dir: Path | str) -> Dict[str, Any]:
        """Inspects directory for valid PyTorch/LeRobot ACT model weights and config."""
        c_path = Path(checkpoint_dir)
        info = {
            "valid": False,
            "path": str(c_path),
            "has_config": False,
            "has_weights": False,
            "weights_size_mb": 0.0,
            "policy_type": "unknown",
        }

        if not c_path.exists():
            return info

        config_f = c_path / "config.json"
        if config_f.exists():
            info["has_config"] = True
            try:
                with open(config_f, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    info["policy_type"] = cfg.get("policy", {}).get("type", "act")
            except Exception:
                pass

        for w_name in ["model.safetensors", "pytorch_model.bin", "model.pt"]:
            wf = c_path / w_name
            if wf.exists():
                info["has_weights"] = True
                info["weights_size_mb"] = round(wf.stat().st_size / (1024 * 1024), 2)
                break

        info["valid"] = info["has_config"] and info["has_weights"]
        return info
