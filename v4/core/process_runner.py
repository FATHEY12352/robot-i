"""
Process Runner and CLI Lifecycle Manager for SO-101 Robotics Studio V4.
Enforces LeRobot CLI standards, robot/teleop type invariants, and manages subprocess execution.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from .logger import get_logger


class ProcessRunner:
    """Builds and launches LeRobot CLI commands in terminals or managed background threads."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        self.logger = get_logger("ProcessRunner")
        if root_dir is None:
            self.root_dir = Path(__file__).resolve().parents[1]
        else:
            self.root_dir = Path(root_dir)

        self.venv_dir = self.root_dir / ".venv"
        self._active_processes: List[subprocess.Popen] = []
        self._proc_lock = threading.Lock()

    def get_python_exe(self) -> str:
        """Returns isolated .venv python if present, else sys.executable."""
        if platform.system() == "Windows":
            candidate = self.venv_dir / "Scripts" / "python.exe"
        else:
            candidate = self.venv_dir / "bin" / "python"
        if candidate.exists():
            return str(candidate)
        return sys.executable

    def get_cli_bin(self, tool_name: str) -> str:
        """
        Locates the CLI tool (e.g. lerobot-record), preferring the local .venv,
        then active environment PATH, then fallback to tool name.
        """
        bin_dir = self.venv_dir / ("Scripts" if platform.system() == "Windows" else "bin")
        exe_ext = ".exe" if platform.system() == "Windows" else ""
        candidate = bin_dir / f"{tool_name}{exe_ext}"
        if candidate.exists():
            return str(candidate)

        # Check system/user environment PATH via shutil.which
        resolved = shutil.which(tool_name)
        if resolved:
            return resolved

        return tool_name

    def format_cameras_json(
        self,
        top_idx: int = 0,
        wrist_idx: int = 1,
        width: int = 640,
        height: int = 480,
        fps: int = 30
    ) -> str:
        """Builds JSON camera string matching LeRobot draccus schema."""
        cams = {
            "top": {
                "type": "opencv",
                "index_or_path": int(top_idx),
                "width": int(width),
                "height": int(height),
                "fps": int(fps)
            },
            "wrist": {
                "type": "opencv",
                "index_or_path": int(wrist_idx),
                "width": int(width),
                "height": int(height),
                "fps": int(fps)
            }
        }
        # Dump as compact JSON without unnecessary whitespace
        return json.dumps(cams, separators=(",", ":"))

    # -------------------------------------------------------------------------
    # 1. Calibrate Command Builder (MANDATORY FIX 2)
    # -------------------------------------------------------------------------

    def build_calibrate_command(
        self,
        mode: str = "follower",
        port: str = "COM38",
        robot_id: str = "my_follower"
    ) -> List[str]:
        """
        Builds lerobot-calibrate command.
        MANDATORY FIX 2: ALWAYS pass --robot.type=so101_follower or --teleop.type=so101_leader.
        """
        cmd_bin = self.get_cli_bin("lerobot-calibrate")
        cmd: List[str] = [cmd_bin]

        if mode.lower() in ["follower", "robot"]:
            cmd.extend([
                "--robot.type=so101_follower",
                f"--robot.port={port}",
                f"--robot.id={robot_id}",
            ])
        else:
            cmd.extend([
                "--teleop.type=so101_leader",
                f"--teleop.port={port}",
                f"--teleop.id={robot_id}",
            ])

        return cmd

    # -------------------------------------------------------------------------
    # 2. Record Command Builder (MANDATORY FIX 2 & 3)
    # -------------------------------------------------------------------------

    def build_record_command(
        self,
        follower_port: str = "COM38",
        leader_port: str = "COM39",
        follower_id: str = "my_follower",
        leader_id: str = "my_leader",
        top_cam_idx: int = 0,
        wrist_cam_idx: int = 1,
        repo_id: str = "voidstore/so101_pick_place",
        single_task: str = "Pick the target object and place it into the container",
        dataset_root: Optional[Path | str] = None,
        num_episodes: int = 50,
        fps: int = 30,
        push_to_hub: bool = False,
        display_data: bool = False,
        resume: bool = False,
        episode_time_s: int = 20,
        reset_time_s: int = 5,
    ) -> List[str]:
        """
        Builds lerobot-record command.
        MANDATORY FIX 2: --robot.type=so101_follower and --teleop.type=so101_leader.
        MANDATORY FIX 3: includes --dataset.single_task="..." and --dataset.push_to_hub=false by default.
        """
        cmd_bin = self.get_cli_bin("lerobot-record")
        if dataset_root is None:
            dataset_root = self.root_dir / "datasets" / Path(repo_id).name
        else:
            dataset_root = Path(dataset_root)

        cams_json = self.format_cameras_json(
            top_idx=top_cam_idx,
            wrist_idx=wrist_cam_idx,
            width=640,
            height=480,
            fps=fps
        )

        cmd: List[str] = [
            cmd_bin,
            "--robot.type=so101_follower",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
            f"--robot.cameras={cams_json}",
            "--teleop.type=so101_leader",
            f"--teleop.port={leader_port}",
            f"--teleop.id={leader_id}",
            f"--dataset.fps={fps}",
            f"--dataset.repo_id={repo_id}",
            f"--dataset.single_task={single_task}",
            f"--dataset.root={Path(dataset_root).as_posix()}",
            f"--dataset.num_episodes={num_episodes}",
            f"--dataset.episode_time_s={max(1, int(episode_time_s))}",
            f"--dataset.reset_time_s={max(0, int(reset_time_s))}",
            f"--dataset.push_to_hub={'true' if push_to_hub else 'false'}",
            f"--display_data={'true' if display_data else 'false'}",
        ]

        if resume:
            cmd.append("--resume=true")

        return cmd

    # -------------------------------------------------------------------------
    # 2b. Teleoperate Command Builder (MANDATORY FIX 2)
    # -------------------------------------------------------------------------

    def build_teleoperate_command(
        self,
        follower_port: str = "COM38",
        leader_port: str = "COM39",
        follower_id: str = "my_follower",
        leader_id: str = "my_leader",
        fps: int = 60,
        display_data: bool = False,
    ) -> List[str]:
        """
        Builds lerobot-teleoperate command for live follower-leader arm control.
        MANDATORY FIX 2: ALWAYS pass --robot.type=so101_follower and --teleop.type=so101_leader.
        """
        cmd_bin = self.get_cli_bin("lerobot-teleoperate")
        cmd: List[str] = [
            cmd_bin,
            "--robot.type=so101_follower",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
            "--teleop.type=so101_leader",
            f"--teleop.port={leader_port}",
            f"--teleop.id={leader_id}",
            f"--fps={fps}",
            f"--display_data={'true' if display_data else 'false'}",
        ]
        return cmd

    # -------------------------------------------------------------------------
    # 3. Train Command Builder (TF32 Enabled, AMP Disabled for ACT)
    # -------------------------------------------------------------------------

    @staticmethod
    def recommended_training_steps(num_episodes: int) -> int:
        """Return the requested bounded step recommendation for dataset size."""
        episode_count = max(0, int(num_episodes))
        return max(8000, min(25000, episode_count * 350))

    @staticmethod
    def default_num_workers(os_name: Optional[str] = None) -> int:
        """Avoid multiprocessing spawn stalls on Windows; use four workers elsewhere."""
        return 0 if (os_name or os.name) == "nt" else 4

    def build_train_command(
        self,
        dataset_root: Optional[Path | str] = None,
        repo_id: str = "voidstore/so101_pick_place",
        output_dir: Optional[Path | str] = None,
        batch_size: int = 8,
        steps: Optional[int] = None,
        save_freq: int = 5000,
        log_freq: int = 100,
        policy_type: str = "act",
        use_amp: bool = False,
        resume: bool = False,
        num_episodes: Optional[int] = None,
        num_workers: Optional[int] = None,
    ) -> List[str]:
        """
        Build a fast, deterministic ACT command.

        When an episode count is known, use the bounded recommendation
        max(8000, min(25000, num_episodes * 350)); zero episodes resolves to the minimum.
        Windows uses zero workers to avoid spawn stalls; Linux uses four.
        """
        py_bin = self.get_python_exe()
        wrapper_path = self.root_dir / "core" / "train_act_wrapper.py"
        if steps is None:
            steps = self.recommended_training_steps(num_episodes or 0)
        workers = int(num_workers) if num_workers is not None else self.default_num_workers()
        workers = max(0, workers)
        batch_size = max(1, int(batch_size))
        steps = max(1, int(steps))
        save_freq = max(1, int(save_freq))
        log_freq = max(1, int(log_freq))

        if dataset_root is None:
            dataset_root = self.root_dir / "datasets" / Path(repo_id).name
        else:
            dataset_root = Path(dataset_root)

        if output_dir is None:
            output_dir = self.root_dir / "outputs" / "train" / f"{policy_type}_{Path(repo_id).name}"
        else:
            output_dir = Path(output_dir)

        cmd: List[str] = [
            py_bin,
            str(wrapper_path),
            f"--dataset.repo_id={repo_id}",
            f"--dataset.root={Path(dataset_root).as_posix()}",
            f"--policy.type={policy_type}",
            f"--policy.push_to_hub=false",
            f"--output_dir={Path(output_dir).as_posix()}",
            f"--job_name={policy_type}_{Path(repo_id).name}",
            f"--batch_size={batch_size}",
            f"--num_workers={workers}",
            f"--steps={steps}",
            f"--save_freq={save_freq}",
            f"--log_freq={log_freq}",
            "--save_checkpoint=true",
            "--save_checkpoint_to_hub=false",
            f"--trackio.enable=false",
            # ACT stability invariant: AMP is always disabled, regardless of caller input.
            "--policy.use_amp=false",
            "--tf32=true",
        ]

        if resume:
            cmd.append("--resume=true")

        return cmd

    # -------------------------------------------------------------------------
    # 4. Rollout Command Builder (MANDATORY FIX 2 & 3)
    # -------------------------------------------------------------------------

    def build_rollout_command(
        self,
        policy_path: Path | str,
        follower_port: str = "COM38",
        follower_id: str = "my_follower",
        top_cam_idx: int = 0,
        wrist_cam_idx: int = 1,
        task: str = "Pick the target object and place it into the container",
        device: str = "cuda",
        fps: int = 30,
        interpolation_multiplier: int = 2,
        display_data: bool = False,
    ) -> List[str]:
        """
        Builds lerobot-rollout command for autonomous deployment.
        MANDATORY FIX 2: --robot.type=so101_follower
        MANDATORY FIX 3: full robot & camera args (--robot.type=so101_follower --robot.port=...
                         --robot.id=... --robot.cameras=... --fps=30 --task="...").
        CRITICAL ARCHITECTURE RULES:
          - NEVER pass --policy.type=act when --policy.path is given!
          - Include --strategy.type=base
          - Top-level --device=cuda or cpu
          - Include --interpolation_multiplier=2
        """
        cmd_bin = self.get_cli_bin("lerobot-rollout")
        policy_path_obj = Path(policy_path)

        cams_json = self.format_cameras_json(
            top_idx=top_cam_idx,
            wrist_idx=wrist_cam_idx,
            width=640,
            height=480,
            fps=fps
        )

        cmd: List[str] = [
            cmd_bin,
            "--robot.type=so101_follower",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
            f"--robot.cameras={cams_json}",
            f"--fps={fps}",
            f"--task={task}",
            f"--policy.path={policy_path_obj.as_posix()}",
            "--strategy.type=base",
            f"--device={device}",
            f"--interpolation_multiplier={interpolation_multiplier}",
            f"--display_data={'true' if display_data else 'false'}",
        ]

        return cmd

    # -------------------------------------------------------------------------
    # 5. Process Execution & Management
    # -------------------------------------------------------------------------

    def run_command_in_terminal(
        self,
        cmd_args: List[str],
        window_title: str = "SO-101 Studio V4",
        on_finished: Optional[Callable[[int], None]] = None,
    ) -> subprocess.Popen:
        """
        Launch an interactive command and monitor it without blocking the GUI.
        The watcher polls every 300ms so completion callbacks are prompt.
        """
        self.logger.info(f"Launching in terminal: {' '.join(cmd_args)}")

        if platform.system() == "Windows":
            # Keep the console open, but publish the child exit code immediately for auto-advance.
            completion_file = Path(tempfile.gettempdir()) / f"so101-v4-{uuid.uuid4().hex}.exit"
            launcher_code = (
                "import subprocess, sys; from pathlib import Path; "
                "sentinel = Path(sys.argv[1]); result = subprocess.run(sys.argv[2:]); "
                "print('\\nProcess exited with code', result.returncode); "
                "sentinel.write_text(str(result.returncode), encoding='utf-8'); "
                "input('\\nPress Enter to close this window...')"
            )
            launcher_args = [self.get_python_exe(), "-c", launcher_code, str(completion_file), *cmd_args]
            proc = subprocess.Popen(launcher_args, creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            # Keep tracking the actual CLI child even when the terminal frontend detaches.
            completion_file = Path(tempfile.gettempdir()) / f"so101-v4-{uuid.uuid4().hex}.exit"
            terms = ["x-terminal-emulator", "gnome-terminal", "konsole", "xterm"]
            proc = None
            command_line = shlex.join(cmd_args)
            sentinel_path = shlex.quote(str(completion_file))
            terminal_script = (
                f"{command_line}; result=$?; printf '%s' \"$result\" > {sentinel_path}; exec bash"
            )
            for term in terms:
                if shutil.which(term):
                    proc = subprocess.Popen([term, "-e", "bash", "-lc", terminal_script])
                    break
            if proc is None:
                completion_file = None
                proc = subprocess.Popen(cmd_args)

        with self._proc_lock:
            self._active_processes.append(proc)
        self._watch_process(proc, on_finished, completion_file=completion_file)
        return proc

    def _watch_process(
        self,
        proc: subprocess.Popen,
        on_finished: Optional[Callable[[int], None]] = None,
        completion_file: Optional[Path] = None,
    ) -> None:
        """Poll every 300ms; report the child result before an interactive console closes."""
        def _watcher() -> None:
            callback_sent = False
            while proc.poll() is None:
                if completion_file and completion_file.exists():
                    try:
                        return_code = int(completion_file.read_text(encoding="utf-8").strip())
                    except (OSError, ValueError):
                        return_code = -1
                    try:
                        completion_file.unlink(missing_ok=True)
                    except OSError:
                        pass
                    callback_sent = True
                    if on_finished:
                        try:
                            on_finished(return_code)
                        except Exception as exc:
                            self.logger.warning(f"Process completion callback failed: {exc}")
                time.sleep(0.3)
            if not callback_sent:
                return_code = proc.returncode if proc.returncode is not None else -1
                if on_finished:
                    try:
                        on_finished(return_code)
                    except Exception as exc:
                        self.logger.warning(f"Process completion callback failed: {exc}")
            with self._proc_lock:
                if proc in self._active_processes:
                    self._active_processes.remove(proc)

        threading.Thread(target=_watcher, daemon=True, name="studio-process-watch").start()

    def run_command_async(
        self,
        cmd_args: List[str],
        on_output: Optional[Callable[[str], None]] = None,
        on_finished: Optional[Callable[[int], None]] = None
    ) -> subprocess.Popen:
        """
        Runs command asynchronously, streaming stdout and stderr line-by-line via callback.
        """
        self.logger.info(f"Running async process: {' '.join(cmd_args)}")

        proc = subprocess.Popen(
            cmd_args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            universal_newlines=True,
        )

        with self._proc_lock:
            self._active_processes.append(proc)

        def _reader_thread():
            try:
                if proc.stdout:
                    for line in iter(proc.stdout.readline, ""):
                        stripped = line.rstrip()
                        if stripped and on_output:
                            on_output(stripped)
                    proc.stdout.close()
                proc.wait()
            except Exception as e:
                self.logger.error(f"Process reader thread error: {e}")
            finally:
                with self._proc_lock:
                    if proc in self._active_processes:
                        self._active_processes.remove(proc)
                if on_finished:
                    on_finished(proc.returncode if proc.returncode is not None else -1)

        t = threading.Thread(target=_reader_thread, daemon=True)
        t.start()
        return proc

    def terminate_active_processes(self) -> int:
        """Emergency stop: terminates all spawned active processes and process trees."""
        count = 0
        with self._proc_lock:
            for p in list(self._active_processes):
                try:
                    if platform.system() == "Windows":
                        # Terminate entire process tree on Windows
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(p.pid)],
                            capture_output=True,
                            timeout=3
                        )
                    else:
                        p.terminate()
                    count += 1
                except Exception as e:
                    self.logger.warning(f"Error terminating process {getattr(p, 'pid', 'unknown')}: {e}")
            self._active_processes.clear()

        self.logger.warning(f"Terminated {count} active studio processes.")
        return count
