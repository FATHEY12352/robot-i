"""
LeRobot v0.7.0+ CLI Bridge and Subprocess Supervisor for SO-101.
Orchestrates recording, ACT training, autonomous rollout, and calibration with safe E-Stop.
"""

from __future__ import annotations

import logging
import os
import platform
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger("V5.LeRobotBridge")


class LeRobotBridge:
    """Manages LeRobot CLI commands with real-time log streaming and safe termination."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.root_dir = Path(root_dir) if root_dir else Path(__file__).resolve().parents[1]
        self._active_process: Optional[subprocess.Popen] = None
        self._log_callback: Optional[Callable[[str], None]] = None
        self._lock = threading.Lock()

    def set_log_callback(self, cb: Callable[[str], None]):
        self._log_callback = cb

    def is_running(self) -> bool:
        with self._lock:
            return self._active_process is not None and self._active_process.poll() is None

    def build_record_command(
        self,
        task_name: str,
        num_episodes: int = 50,
        follower_port: str = "COM38",
        leader_port: str = "COM39",
        top_idx: int = 0,
        wrist_idx: int = 1,
        repo_id: str = "so101_pick_place",
        fps: int = 30,
        output_dir: Optional[str] = None,
    ) -> List[str]:
        """Builds standardized lerobot-record CLI command."""
        target_dir = output_dir or str(self.root_dir / "datasets" / repo_id)
        cameras_json = (
            f'{{"top":{{"type":"opencv","index_or_path":{top_idx},"width":640,"height":480,"fps":{fps}}},'
            f'"wrist":{{"type":"opencv","index_or_path":{wrist_idx},"width":640,"height":480,"fps":{fps}}}}}'
        )
        return [
            "lerobot-record",
            "--robot.type=so101_follower",
            f"--robot.port={follower_port}",
            "--robot.id=my_follower",
            f"--robot.cameras={cameras_json}",
            "--teleop.type=so101_leader",
            f"--teleop.port={leader_port}",
            "--teleop.id=my_leader",
            f"--dataset.fps={fps}",
            f"--dataset.repo_id={repo_id}",
            f"--dataset.single_task={task_name}",
            f"--dataset.root={target_dir}",
            f"--dataset.num_episodes={num_episodes}",
            "--dataset.push_to_hub=false",
            "--display_data=false",
        ]

    def build_train_command(
        self,
        dataset_path: str,
        output_dir: Optional[str] = None,
        batch_size: int = 8,
        training_steps: int = 20000,
        policy_type: str = "act",
    ) -> List[str]:
        """Builds standardized lerobot-train command enforcing TF32 and disabling AMP."""
        out_dir = output_dir or str(self.root_dir / "outputs" / "train" / "act_so101")
        return [
            "lerobot-train",
            f"--dataset.root={dataset_path}",
            f"--policy.type={policy_type}",
            f"--output_dir={out_dir}",
            f"--batch_size={batch_size}",
            f"--training_steps={training_steps}",
            "--save_freq=5000",
            "--tf32=true",
            "--policy.use_amp=false",
        ]

    def build_rollout_command(
        self,
        checkpoint_path: str,
        follower_port: str = "COM38",
        top_idx: int = 0,
        wrist_idx: int = 1,
        fps: int = 30,
        device: str = "cuda",
    ) -> List[str]:
        """Builds standardized lerobot-rollout command."""
        cameras_json = (
            f'{{"top":{{"type":"opencv","index_or_path":{top_idx},"width":640,"height":480,"fps":{fps}}},'
            f'"wrist":{{"type":"opencv","index_or_path":{wrist_idx},"width":640,"height":480,"fps":{fps}}}}}'
        )
        return [
            "lerobot-rollout",
            f"--policy.path={checkpoint_path}",
            "--robot.type=so101_follower",
            f"--robot.port={follower_port}",
            "--robot.id=my_follower",
            f"--robot.cameras={cameras_json}",
            f"--device={device}",
            f"--fps={fps}",
            "--display_data=false",
        ]

    def launch(self, cmd: List[str]) -> bool:
        """Launches command in supervised non-blocking subprocess."""
        with self._lock:
            if self._active_process is not None and self._active_process.poll() is None:
                logger.warning("Another process is already running. Please stop it first.")
                return False

            try:
                logger.info(f"Launching subprocess: {' '.join(cmd)}")
                self._active_process = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if platform.system() == "Windows" else 0,
                )
                threading.Thread(target=self._stream_logs, daemon=True, name="LeRobotLogStreamer").start()
                return True
            except Exception as e:
                logger.error(f"Failed to launch command: {e}")
                self._active_process = None
                return False

    def stop(self):
        """Terminates active subprocess tree safely."""
        with self._lock:
            if self._active_process is None:
                return
            try:
                if platform.system() == "Windows":
                    subprocess.call(["taskkill", "/F", "/T", "/PID", str(self._active_process.pid)])
                else:
                    self._active_process.terminate()
            except Exception as e:
                logger.debug(f"Process termination note: {e}")
            finally:
                self._active_process = None
                logger.info("Subprocess stopped.")

    def _stream_logs(self):
        proc = self._active_process
        if proc and proc.stdout:
            for line in iter(proc.stdout.readline, ""):
                line_clean = line.rstrip()
                if line_clean:
                    if self._log_callback:
                        self._log_callback(line_clean)
                    logger.info(f"[CLI] {line_clean}")
            proc.stdout.close()
            proc.wait()
