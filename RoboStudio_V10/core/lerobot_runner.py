"""
LeRobot CLI Bridge & Interactive Terminal Launcher for RoboStudio V9.
Builds and launches standard Hugging Face LeRobot commands (Calibrate, Teleoperate,
Dataset Record, ACT Policy Training, Autonomous Rollout, and Cloud Dataset Packager)
in a dedicated interactive terminal window (PowerShell / CMD).
"""

from __future__ import annotations

import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import zipfile
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


class LeRobotRunner:
    """Manages LeRobot CLI command building, terminal launching, calibration discovery, and checkpoints."""

    def __init__(self, root_dir: Optional[Path | str] = None, log_callback: Optional[Callable[[str], None]] = None):
        if root_dir is None:
            self.root_dir = Path(__file__).resolve().parents[1]
        else:
            self.root_dir = Path(root_dir)

        self.venv_dir = self.root_dir / ".venv"
        self.datasets_dir = self.root_dir / "datasets"
        self.models_dir = self.root_dir / "models"
        self.exports_dir = self.root_dir / "exports"
        self.outputs_dir = self.root_dir / "outputs" / "train"

        self.datasets_dir.mkdir(parents=True, exist_ok=True)
        self.models_dir.mkdir(parents=True, exist_ok=True)
        self.exports_dir.mkdir(parents=True, exist_ok=True)
        self.outputs_dir.mkdir(parents=True, exist_ok=True)

        self._active_processes: List[subprocess.Popen] = []
        self._proc_lock = threading.Lock()
        self._log_callback: Optional[Callable[[str], None]] = log_callback

    def set_log_callback(self, cb: Callable[[str], None]):
        self._log_callback = cb

    def _log(self, msg: str):
        if self._log_callback:
            try:
                self._log_callback(msg)
            except Exception:
                pass

    def get_python_exe(self) -> str:
        """Returns complete local .venv python if valid, else current sys.executable (e.g. shared V2 .venv)."""
        if platform.system() == "Windows":
            candidate = self.venv_dir / "Scripts" / "python.exe"
            cli_marker = self.venv_dir / "Scripts" / "lerobot-record.exe"
        else:
            candidate = self.venv_dir / "bin" / "python"
            cli_marker = self.venv_dir / "bin" / "lerobot-record"
        if candidate.exists() and cli_marker.exists():
            return str(candidate)
        sibling_v2 = self.root_dir.parent / "V2" / ".venv" / ("Scripts" if platform.system() == "Windows" else "bin") / ("python.exe" if platform.system() == "Windows" else "python")
        if sibling_v2.exists() and Path(sys.executable).resolve() == sibling_v2.resolve():
            return str(sibling_v2)
        return sys.executable

    def get_cli_bin(self, tool_name: str) -> str:
        """
        Locates the CLI tool (e.g. lerobot-record, lerobot-calibrate),
        checking local .venv, user roaming Scripts, and system PATH.
        """
        exe_ext = ".exe" if platform.system() == "Windows" else ""
        bin_dir = self.venv_dir / ("Scripts" if platform.system() == "Windows" else "bin")
        candidate = bin_dir / f"{tool_name}{exe_ext}"
        if candidate.exists():
            return str(candidate)

        active_bin = Path(sys.executable).resolve().parent / f"{tool_name}{exe_ext}"
        if active_bin.exists():
            return str(active_bin)

        resolved = shutil.which(tool_name)
        if resolved:
            return resolved

        if platform.system() == "Windows":
            appdata = os.environ.get("APPDATA", "")
            if appdata:
                py_ver = f"Python{sys.version_info.major}{sys.version_info.minor}"
                roaming_cand = Path(appdata) / "Python" / py_ver / "Scripts" / f"{tool_name}.exe"
                if roaming_cand.exists():
                    return str(roaming_cand)

        return tool_name

    def format_cameras_json(
        self,
        top_idx: int = 1,
        wrist_idx: int = 0,
        width: int = 640,
        height: int = 480,
        fps: int = 30,
        use_mjpg: bool = True,
        enable_top: bool = True,
        enable_wrist: bool = True,
        front_idx: int = 2,
        enable_front: bool = False,
    ) -> str:
        """Builds JSON camera string matching LeRobot draccus schema (supports 2 or 3 cameras)."""
        cams: Dict[str, Any] = {}
        if enable_top:
            top_cfg: Dict[str, Any] = {
                "type": "opencv",
                "index_or_path": int(top_idx),
                "width": int(width),
                "height": int(height),
                "fps": int(fps),
            }
            if use_mjpg:
                top_cfg["fourcc"] = "MJPG"
            cams["top"] = top_cfg

        if enable_wrist:
            wrist_cfg: Dict[str, Any] = {
                "type": "opencv",
                "index_or_path": int(wrist_idx),
                "width": int(width),
                "height": int(height),
                "fps": int(fps),
            }
            if use_mjpg:
                wrist_cfg["fourcc"] = "MJPG"
            cams["wrist"] = wrist_cfg

        if enable_front:
            front_cfg: Dict[str, Any] = {
                "type": "opencv",
                "index_or_path": int(front_idx),
                "width": int(width),
                "height": int(height),
                "fps": int(fps),
            }
            if use_mjpg:
                front_cfg["fourcc"] = "MJPG"
            cams["front"] = front_cfg

        return json.dumps(cams, separators=(",", ":"))

    # -------------------------------------------------------------------------
    # 1. Calibration Command Builder
    # -------------------------------------------------------------------------
    @staticmethod
    def resolve_teleop_type(arm_type: str, leader_type: Optional[str] = None, port: str = "") -> str:
        """
        Determines the exact --teleop.type for LeRobot CLI:
        - If leader_type indicates ESP32 / AS5600 or port is COM41 (and not explicitly Feetech),
          returns 'esp32_as5600_leader'.
        - Otherwise returns 'so101_leader' or 'so100_leader'.
        """
        lt = (leader_type or "").lower()
        if "esp32" in lt or "as5600" in lt:
            return "esp32_as5600_leader"
        if "so100" in lt:
            return "so100_leader"
        if "so101" in lt or "feetech" in lt:
            return "so101_leader"
        if port.strip().upper() == "COM41":
            return "esp32_as5600_leader"
        prefix = "so100" if "100" in arm_type.lower() else "so101"
        return f"{prefix}_leader"

    def build_calibrate_command(
        self,
        mode: str = "follower",
        port: str = "COM42",
        arm_id: str = "my_follower",
        arm_type: str = "so101",
        leader_type: Optional[str] = None,
        robot_type: Optional[str] = None,
        teleop_type: Optional[str] = None,
        robot_id: Optional[str] = None,
    ) -> List[str]:
        """Builds lerobot-calibrate command for follower or leader arm."""
        cmd_bin = self.get_cli_bin("lerobot-calibrate")
        eff_id = robot_id or arm_id
        prefix = "so100" if "100" in arm_type.lower() else "so101"
        if mode.lower() in ("follower", "robot"):
            r_type = robot_type or f"{prefix}_follower"
            return [
                cmd_bin,
                f"--robot.type={r_type}",
                f"--robot.port={port}",
                f"--robot.id={eff_id}",
            ]
        else:
            t_type = teleop_type or self.resolve_teleop_type(arm_type, leader_type, port)
            return [
                cmd_bin,
                f"--teleop.type={t_type}",
                f"--teleop.port={port}",
                f"--teleop.id={eff_id}",
            ]

    # -------------------------------------------------------------------------
    # 2. Teleoperate Command Builder
    # -------------------------------------------------------------------------
    def build_teleoperate_command(
        self,
        follower_port: str = "COM42",
        leader_port: str = "COM41",
        follower_id: str = "my_follower",
        leader_id: str = "my_leader",
        arm_type: str = "so101",
        leader_type: Optional[str] = None,
        robot_type: Optional[str] = None,
        teleop_type: Optional[str] = None,
        fps: int = 60,
        display_data: bool = False,
        include_cameras: bool = False,
        top_cam_idx: int = 0,
        wrist_cam_idx: int = 1,
        width: int = 640,
        height: int = 480,
        use_mjpg: bool = False,
    ) -> List[str]:
        """Builds lerobot-teleoperate command."""
        cmd_bin = self.get_cli_bin("lerobot-teleoperate")
        prefix = "so100" if "100" in arm_type.lower() else "so101"
        r_type = robot_type or f"{prefix}_follower"
        t_type = teleop_type or self.resolve_teleop_type(arm_type, leader_type, leader_port)
        cmd = [
            cmd_bin,
            f"--robot.type={r_type}",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
        ]
        if include_cameras:
            cams_json = self.format_cameras_json(
                top_idx=top_cam_idx,
                wrist_idx=wrist_cam_idx,
                width=width,
                height=height,
                fps=min(30, int(fps)),
                use_mjpg=use_mjpg,
            )
            cmd.append(f"--robot.cameras={cams_json}")

        cmd.extend([
            f"--teleop.type={t_type}",
            f"--teleop.port={leader_port}",
            f"--teleop.id={leader_id}",
            f"--fps={int(fps)}",
            f"--display_data={'true' if display_data else 'false'}",
        ])
        return cmd

    # -------------------------------------------------------------------------
    # 3. Record Dataset Command Builder
    # -------------------------------------------------------------------------
    def build_record_command(
        self,
        follower_port: str = "COM42",
        leader_port: str = "COM41",
        follower_id: str = "my_follower",
        leader_id: str = "my_leader",
        arm_type: str = "so101",
        leader_type: Optional[str] = None,
        robot_type: Optional[str] = None,
        teleop_type: Optional[str] = None,
        top_cam_idx: int = 1,
        wrist_cam_idx: int = 0,
        front_cam_idx: int = 2,
        width: int = 640,
        height: int = 480,
        cam_width: Optional[int] = None,
        cam_height: Optional[int] = None,
        fps: int = 30,
        use_mjpg: bool = False,
        enable_top_cam: bool = True,
        enable_wrist_cam: bool = True,
        enable_front_cam: bool = False,
        repo_id: str = "voidstore/so101_pick_place",
        single_task: str = "Pick the target object and place it into the container",
        dataset_root: Optional[Path | str] = None,
        num_episodes: int = 50,
        episode_time_s: int = 20,
        reset_time_s: int = 5,
        push_to_hub: bool = False,
        display_data: bool = False,
        resume: bool = False,
    ) -> List[str]:
        """Builds lerobot-record command."""
        cmd_bin = self.get_cli_bin("lerobot-record")
        prefix = "so100" if "100" in arm_type.lower() else "so101"
        r_type = robot_type or f"{prefix}_follower"
        t_type = teleop_type or self.resolve_teleop_type(arm_type, leader_type, leader_port)
        repo_id = repo_id.strip().replace(" ", "_")
        w = cam_width or width
        h = cam_height or height

        if dataset_root is None:
            dataset_root = self.datasets_dir / Path(repo_id).name
        else:
            dataset_root = Path(dataset_root)

        if not resume and dataset_root.exists():
            # Clean up incomplete/empty dataset folders from previous aborted runs,
            # or auto-suffix if valid episodes already exist so lerobot-record never crashes with FileExistsError.
            info_json = dataset_root / "meta" / "info.json"
            total_eps = 0
            if info_json.exists():
                try:
                    total_eps = int(json.loads(info_json.read_text(encoding="utf-8")).get("total_episodes", 0))
                except Exception:
                    total_eps = 0
            if total_eps == 0:
                shutil.rmtree(dataset_root, ignore_errors=True)
                self._log(f"[Record] تم تنظيف مجلد الداتاسيت الفارغ السابق: {dataset_root.name}")
            else:
                base_name = dataset_root.name
                idx = 2
                while (dataset_root.parent / f"{base_name}_{idx}").exists():
                    idx += 1
                new_name = f"{base_name}_{idx}"
                dataset_root = dataset_root.parent / new_name
                repo_prefix = repo_id.split("/", 1)[0] if "/" in repo_id else "voidstore"
                repo_id = f"{repo_prefix}/{new_name}"
                self._log(f"[Record] المجلد السابق يحتوي على {total_eps} حلقة؛ تم اختيار اسم جديد تلقائياً: {repo_id}")

        cams_json = self.format_cameras_json(
            top_idx=top_cam_idx,
            wrist_idx=wrist_cam_idx,
            width=w,
            height=h,
            fps=fps,
            use_mjpg=use_mjpg,
            enable_top=enable_top_cam,
            enable_wrist=enable_wrist_cam,
            front_idx=front_cam_idx,
            enable_front=enable_front_cam,
        )

        cmd: List[str] = [
            cmd_bin,
            f"--robot.type={r_type}",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
            f"--robot.cameras={cams_json}",
            f"--teleop.type={t_type}",
            f"--teleop.port={leader_port}",
            f"--teleop.id={leader_id}",
            f"--dataset.fps={int(fps)}",
            f"--dataset.repo_id={repo_id}",
            f"--dataset.single_task={single_task}",
            f"--dataset.root={Path(dataset_root).as_posix()}",
            f"--dataset.num_episodes={int(num_episodes)}",
            f"--dataset.episode_time_s={max(1, int(episode_time_s))}",
            f"--dataset.reset_time_s={max(0, int(reset_time_s))}",
            f"--dataset.push_to_hub={'true' if push_to_hub else 'false'}",
            f"--display_data={'true' if display_data else 'false'}",
        ]
        if resume:
            cmd.append("--resume=true")
        return cmd

    # -------------------------------------------------------------------------
    # 4. Train Policy Command Builder (ACT / Diffusion)
    # -------------------------------------------------------------------------
    @staticmethod
    def recommended_training_steps(num_episodes: int) -> int:
        episode_count = max(0, int(num_episodes))
        return max(8000, min(25000, episode_count * 350))

    @staticmethod
    def default_num_workers(os_name: Optional[str] = None) -> int:
        return 0 if (os_name or os.name) == "nt" else 4

    @staticmethod
    def lighting_transforms_args(gpu_compile: bool = False) -> List[str]:
        """Returns verified LeRobot GPU augmentation flags for yellow/white/dim lighting robustness."""
        tfs_json = json.dumps(
            {
                "brightness": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"brightness": [0.65, 1.40]}},
                "contrast": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"contrast": [0.70, 1.35]}},
                "saturation": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"saturation": [0.55, 1.45]}},
                "hue": {"weight": 1.0, "type": "ColorJitter", "kwargs": {"hue": [-0.06, 0.06]}},
                "planck": {"weight": 1.5, "type": "PlanckianJitter", "kwargs": {"temperature": [3000, 15000]}},
                "gamma": {"weight": 1.0, "type": "GammaCorrection", "kwargs": {"gamma": [0.65, 1.55]}},
                "shadow": {"weight": 0.7, "type": "RandomShadow", "kwargs": {}},
            },
            separators=(",", ":"),
        )
        return [
            "--dataset.image_transforms.enable=true",
            "--dataset.image_transforms.backend=gpu",
            f"--dataset.image_transforms.gpu_compile={'true' if gpu_compile else 'false'}",
            "--dataset.image_transforms.max_num_transforms=4",
            "--dataset.image_transforms.random_order=true",
            f"--dataset.image_transforms.tfs={tfs_json}",
        ]

    def build_train_command(
        self,
        repo_id: str = "voidstore/so101_pick_place",
        dataset_root: Optional[Path | str] = None,
        output_dir: Optional[Path | str] = None,
        policy_type: str = "act",
        batch_size: int = 8,
        steps: int = 20000,
        save_freq: int = 5000,
        log_freq: int = 100,
        num_workers: Optional[int] = None,
        device: str = "cuda",
        resume: bool = False,
        enable_lighting_aug: bool = True,
    ) -> List[str]:
        """Builds lerobot-train command via train_act_wrapper.py (TF32 enabled, AMP disabled, lighting-robust aug)."""
        py_bin = self.get_python_exe()
        wrapper_path = self.root_dir / "core" / "train_act_wrapper.py"

        workers = int(num_workers) if num_workers is not None else self.default_num_workers()
        workers = max(0, workers)

        if dataset_root is None:
            dataset_root = self.datasets_dir / Path(repo_id).name
        else:
            dataset_root = Path(dataset_root)

        if output_dir is None:
            output_dir = self.outputs_dir / f"{policy_type}_{Path(repo_id).name}"
        else:
            output_dir = Path(output_dir)

        cmd: List[str] = [
            py_bin,
            str(wrapper_path),
            f"--dataset.repo_id={repo_id}",
            f"--dataset.root={Path(dataset_root).as_posix()}",
            f"--policy.type={policy_type}",
            f"--policy.device={device}",
            "--policy.push_to_hub=false",
            f"--output_dir={Path(output_dir).as_posix()}",
            f"--job_name={policy_type}_{Path(repo_id).name}",
            f"--batch_size={max(1, int(batch_size))}",
            f"--num_workers={workers}",
            f"--steps={max(1, int(steps))}",
            f"--save_freq={max(1, int(save_freq))}",
            f"--log_freq={max(1, int(log_freq))}",
            "--save_checkpoint=true",
            "--policy.use_amp=false",
        ]
        if enable_lighting_aug:
            cmd.extend(self.lighting_transforms_args(gpu_compile=False))
        if resume:
            cmd.append("--resume=true")
        return cmd

    # -------------------------------------------------------------------------
    # 5. Autonomous Rollout / Evaluation Command Builder
    # -------------------------------------------------------------------------
    def build_rollout_command(
        self,
        policy_path: Path | str,
        follower_port: str = "COM43",
        follower_id: str = "my_follower",
        arm_type: str = "so101",
        robot_type: Optional[str] = None,
        top_cam_idx: int = 1,
        wrist_cam_idx: int = 0,
        front_cam_idx: int = 2,
        width: int = 640,
        height: int = 480,
        cam_width: Optional[int] = None,
        cam_height: Optional[int] = None,
        fps: int = 30,
        use_mjpg: bool = False,
        enable_top_cam: bool = True,
        enable_wrist_cam: bool = True,
        enable_front_cam: bool = False,
        task: str = "Pick the target object and place it into the container",
        device: str = "cuda",
        interpolation_multiplier: int = 1,
        n_action_steps: Optional[int] = None,
        temporal_ensemble_coeff: Optional[float] = None,
        repo_id: str = "voidstore/eval_so101",
        num_episodes: int = 10,
        episode_time_s: int = 30,
        display_data: bool = False,
    ) -> List[str]:
        """Builds standardized lerobot-rollout command for autonomous policy execution."""
        cmd_bin = self.get_cli_bin("lerobot-rollout")
        policy_path_posix = Path(policy_path).as_posix()
        prefix = "so100" if "100" in arm_type.lower() else "so101"
        r_type = robot_type or f"{prefix}_follower"
        w = cam_width or width
        h = cam_height or height

        cams_json = self.format_cameras_json(
            top_idx=top_cam_idx,
            wrist_idx=wrist_cam_idx,
            width=w,
            height=h,
            fps=fps,
            use_mjpg=use_mjpg,
            enable_top=enable_top_cam,
            enable_wrist=enable_wrist_cam,
            front_idx=front_cam_idx,
            enable_front=enable_front_cam,
        )

        cmd = [
            cmd_bin,
            f"--robot.type={r_type}",
            f"--robot.port={follower_port}",
            f"--robot.id={follower_id}",
            f"--robot.cameras={cams_json}",
            f"--fps={int(fps)}",
            f"--task={task}",
            f"--policy.path={policy_path_posix}",
            "--strategy.type=base",
            f"--device={device}",
            f"--interpolation_multiplier={max(1, int(interpolation_multiplier))}",
            f"--display_data={'true' if display_data else 'false'}",
        ]
        if temporal_ensemble_coeff is not None and float(temporal_ensemble_coeff) > 0:
            # ACTConfig requires n_action_steps=1 whenever temporal_ensemble_coeff is enabled
            cmd.append("--policy.n_action_steps=1")
            cmd.append(f"--policy.temporal_ensemble_coeff={float(temporal_ensemble_coeff)}")
        elif n_action_steps is not None and int(n_action_steps) > 0:
            cmd.append(f"--policy.n_action_steps={int(n_action_steps)}")
        return cmd

    def build_cloud_train_command(
        self,
        repo_id: str,
        batch_size: int = 32,
        steps: int = 25000,
        save_freq: int = 5000,
        log_freq: int = 200,
        enable_lighting_aug: bool = True,
    ) -> str:
        """Generates ready-to-paste RTX 4090 Pro (V3+) cloud lerobot-train command with lighting augmentation."""
        clean_repo = repo_id.strip().replace(" ", "_")
        ds_name = Path(clean_repo).name
        job_name = f"act_{ds_name}"
        base = (
            f"lerobot-train "
            f"--dataset.repo_id={clean_repo} "
            f"--dataset.root=/home/ubuntu/datasets/{ds_name} "
            f"--output_dir=/home/ubuntu/outputs/{job_name} "
            f"--job_name={job_name} "
            f"--policy.type=act "
            f"--policy.device=cuda "
            f"--policy.push_to_hub=false "
            f"--policy.repo_id=local/{job_name} "
            f"--batch_size={int(batch_size)} "
            f"--steps={int(steps)} "
            f"--save_freq={int(save_freq)} "
            f"--log_freq={int(log_freq)}"
        )
        if enable_lighting_aug:
            aug_parts = [f"'{a}'" if "--dataset.image_transforms.tfs=" in a else a for a in self.lighting_transforms_args(gpu_compile=False)]
            return base + " " + " ".join(aug_parts)
        return base

    # -------------------------------------------------------------------------
    # 6. Interactive Terminal Window Launcher
    # -------------------------------------------------------------------------
    def run_command_in_terminal(
        self,
        cmd_args: List[str],
        window_title: str = "RoboStudio V9 - LeRobot CLI",
        on_finished: Optional[Callable[[int], None]] = None,
    ) -> subprocess.Popen:
        """
        Opens a real interactive console window (PowerShell / CMD) and runs the
        exact LeRobot CLI command with live output and interactive prompts/hotkeys.
        """
        # Ensure we don't stack multiple LeRobot terminals competing for the same COM ports
        self.terminate_active_processes()
        time.sleep(0.15)

        cmd_display = " ".join(cmd_args)
        self._log(f"[Terminal] Launching: {cmd_display}")

        if platform.system() == "Windows":
            completion_file = Path(tempfile.gettempdir()) / f"roboi-v9-{uuid.uuid4().hex}.exit"
            launcher_code = (
                "import os, subprocess, sys; from pathlib import Path; "
                f"os.system('title {window_title}'); "
                "print('='*72); "
                f"print('  {window_title}'); "
                "print('  Command:', ' '.join(sys.argv[2:])); "
                "print('='*72 + '\\n'); "
                "sentinel = Path(sys.argv[1]); result = subprocess.run(sys.argv[2:]); "
                "print('\\n' + '='*72); "
                "print('Process exited with code:', result.returncode); "
                "sentinel.write_text(str(result.returncode), encoding='utf-8'); "
                "input('Press Enter to close this terminal window...')"
            )
            launcher_args = [self.get_python_exe(), "-c", launcher_code, str(completion_file), *cmd_args]
            proc = subprocess.Popen(launcher_args, creationflags=subprocess.CREATE_NEW_CONSOLE)
        else:
            completion_file = Path(tempfile.gettempdir()) / f"roboi-v9-{uuid.uuid4().hex}.exit"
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
                        except Exception:
                            pass
                time.sleep(0.3)
            if not callback_sent:
                return_code = proc.returncode if proc.returncode is not None else -1
                if on_finished:
                    try:
                        on_finished(return_code)
                    except Exception:
                        pass
            with self._proc_lock:
                if proc in self._active_processes:
                    self._active_processes.remove(proc)

        threading.Thread(target=_watcher, daemon=True, name="v9-process-watch").start()

    def terminate_active_processes(self) -> int:
        """Terminates all spawned LeRobot terminal process trees."""
        count = 0
        with self._proc_lock:
            for p in list(self._active_processes):
                try:
                    if platform.system() == "Windows":
                        subprocess.run(
                            ["taskkill", "/F", "/T", "/PID", str(p.pid)],
                            capture_output=True,
                            timeout=3,
                        )
                    else:
                        p.terminate()
                    count += 1
                except Exception:
                    pass
            self._active_processes.clear()
        self._log(f"[Terminal] Terminated {count} active LeRobot process(es).")
        return count

    # -------------------------------------------------------------------------
    # 7. Discovery Helpers (Calibration Store, Checkpoints, Cloud ZIP)
    # -------------------------------------------------------------------------
    def scan_calibration_profiles(self) -> Dict[str, List[str]]:
        """Scans local and Hugging Face LeRobot calibration cache for follower & leader IDs."""
        result: Dict[str, List[str]] = {"follower_ids": [], "leader_ids": []}
        local_calib = self.root_dir / "calibration"
        hf_cache_calib = Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration"

        for base in (local_calib, hf_cache_calib):
            if not base.exists():
                continue
            for json_file in base.rglob("*.json"):
                try:
                    rel_parts = {part.lower() for part in json_file.relative_to(base).parts[:-1]}
                except ValueError:
                    continue
                if any("follower" in p for p in rel_parts):
                    if json_file.stem not in result["follower_ids"]:
                        result["follower_ids"].append(json_file.stem)
                elif any("leader" in p for p in rel_parts):
                    if json_file.stem not in result["leader_ids"]:
                        result["leader_ids"].append(json_file.stem)

        result["follower_ids"].sort()
        result["leader_ids"].sort()
        return result

    def validate_policy_directory(self, dir_path: Path | str) -> Tuple[bool, str, Dict[str, Any]]:
        p = Path(dir_path)
        if not p.exists() or not p.is_dir():
            return False, f"Directory does not exist: {p}", {}

        target_dir = p
        if not (target_dir / "config.json").exists():
            candidates = [
                target_dir / "pretrained_model",
                target_dir / "checkpoints" / "last" / "pretrained_model",
            ]
            found = False
            for cand in candidates:
                if cand.is_dir() and (cand / "config.json").exists():
                    target_dir = cand
                    found = True
                    break
            if not found:
                for cand_file in target_dir.rglob("config.json"):
                    cand_dir = cand_file.parent
                    has_w = (
                        (cand_dir / "model.safetensors").exists()
                        or (cand_dir / "pytorch_model.bin").exists()
                        or any(cand_dir.glob("*.safetensors"))
                        or any(cand_dir.glob("*.bin"))
                    )
                    if has_w:
                        target_dir = cand_dir
                        found = True
                        break

        config_file = target_dir / "config.json"
        if not config_file.exists():
            return False, f"Missing config.json in {target_dir}", {}

        try:
            config_data = json.loads(config_file.read_text(encoding="utf-8"))
        except Exception as e:
            return False, f"Malformed config.json: {e}", {}

        weights_found = (
            (target_dir / "model.safetensors").exists()
            or (target_dir / "pytorch_model.bin").exists()
            or any(target_dir.glob("*.safetensors"))
            or any(target_dir.glob("*.bin"))
        )
        if not weights_found:
            return False, f"No model weights found in {target_dir}", config_data

        return True, "Valid LeRobot policy checkpoint", {
            "resolved_path": str(target_dir),
            "config": config_data,
            "policy_type": config_data.get("type", config_data.get("policy", {}).get("type", "act")),
        }

    def list_available_models(self) -> List[Dict[str, Any]]:
        """Scans local models/ and outputs/train/ plus sibling v4/v5 directories for trained checkpoints."""
        models: List[Dict[str, Any]] = []
        seen_paths = set()

        scan_dirs = [
            self.models_dir,
            self.outputs_dir,
            self.root_dir / "outputs",
            self.root_dir.parent / "Robo_I_Studio_V8" / "outputs",
            self.root_dir.parent / "Robo_I_Studio_V7.2" / "outputs",
            self.root_dir.parent / "v5" / "outputs" / "train",
            self.root_dir.parent / "v5" / "outputs",
            self.root_dir.parent / "v5" / "models",
            self.root_dir.parent / "v4" / "outputs" / "train",
            self.root_dir.parent / "v4" / "outputs",
            self.root_dir.parent / "v4" / "models",
        ]
        for sdir in scan_dirs:
            if not sdir.exists():
                continue
            for item in sdir.iterdir():
                if item.is_dir():
                    valid, _, meta = self.validate_policy_directory(item)
                    if valid:
                        res_p = meta.get("resolved_path", str(item))
                        if res_p not in seen_paths:
                            seen_paths.add(res_p)
                            models.append({
                                "name": item.name,
                                "path": res_p,
                                "type": meta.get("policy_type", "act"),
                            })
        return models

    def get_dataset_episode_count(self, repo_id: str) -> int:
        dataset_name = Path(repo_id).name
        candidates = [
            self.datasets_dir / dataset_name / "meta" / "info.json",
            self.root_dir.parent / "Robo_I_Studio_V8" / "datasets" / dataset_name / "meta" / "info.json",
            self.root_dir.parent / "Robo_I_Studio_V7.2" / "datasets" / dataset_name / "meta" / "info.json",
            self.root_dir.parent / "v5" / "datasets" / dataset_name / "meta" / "info.json",
            self.root_dir.parent / "v4" / "datasets" / dataset_name / "meta" / "info.json",
        ]
        for info_path in candidates:
            if info_path.exists():
                try:
                    meta = json.loads(info_path.read_text(encoding="utf-8"))
                    cnt = int(meta.get("total_episodes", 0))
                    if cnt > 0:
                        return cnt
                except Exception:
                    continue
        return 0

    def package_dataset_to_zip(self, repo_id: str) -> Tuple[bool, str, Optional[Path]]:
        return self.pack_dataset_to_zip(repo_id)

    def import_policy_archive(self, source_path: Path | str) -> Tuple[bool, str, Optional[Path]]:
        src = Path(source_path)
        if not src.exists():
            return False, f"Path does not exist: {src}", None
        if src.is_file() and src.suffix.lower() == ".zip":
            dest_name = src.stem
            extract_target = self.models_dir / dest_name
            if extract_target.exists():
                shutil.rmtree(extract_target)
            extract_target.mkdir(parents=True, exist_ok=True)
            try:
                with zipfile.ZipFile(src, "r") as zf:
                    zf.extractall(extract_target)
            except Exception as e:
                return False, f"Failed to unzip archive: {e}", None
            valid, msg, meta = self.validate_policy_directory(extract_target)
            if not valid:
                return False, f"Invalid policy archive: {msg}", None
            return True, f"Imported checkpoint: {dest_name}", Path(meta.get("resolved_path", extract_target))
        elif src.is_dir():
            valid, msg, meta = self.validate_policy_directory(src)
            if not valid:
                return False, f"Invalid policy folder: {msg}", None
            resolved_src = Path(meta.get("resolved_path", src))
            dest_name = resolved_src.name if resolved_src.name != "pretrained_model" else src.name
            target_dir = self.models_dir / dest_name
            if target_dir.exists():
                shutil.rmtree(target_dir)
            shutil.copytree(resolved_src, target_dir)
            return True, f"Imported checkpoint folder: {dest_name}", target_dir
        return False, f"Unsupported file format: {src}", None

    def pack_dataset_to_zip(self, repo_id: str) -> Tuple[bool, str, Optional[Path]]:
        """Compresses a recorded dataset folder into exports/<name>.zip for Cloud GPU training."""
        dataset_name = Path(repo_id.strip().replace(" ", "_")).name
        candidates = [
            self.datasets_dir / dataset_name,
            self.root_dir.parent / "Robo_I_Studio_V8" / "datasets" / dataset_name,
            self.root_dir.parent / "Robo_I_Studio_V7.2" / "datasets" / dataset_name,
            self.root_dir.parent / "v5" / "datasets" / dataset_name,
            self.root_dir.parent / "v4" / "datasets" / dataset_name,
        ]
        src_path = next((c for c in candidates if c.exists() and c.is_dir()), None)
        if src_path is None:
            return False, f"Dataset directory '{dataset_name}' not found in datasets/.", None

        target_zip = self.exports_dir / f"{dataset_name}.zip"
        ignored_dirs = {"__pycache__", ".git", ".pytest_cache"}
        try:
            with zipfile.ZipFile(target_zip, "w", zipfile.ZIP_DEFLATED) as zf:
                added_dirs = set()
                for root, dirs, files in os.walk(src_path):
                    dirs[:] = [d for d in dirs if d not in ignored_dirs]
                    rel_dir = Path(root).relative_to(src_path.parent).as_posix().rstrip("/") + "/"
                    if rel_dir not in added_dirs:
                        zinfo_dir = zipfile.ZipInfo(rel_dir)
                        zinfo_dir.create_system = 3  # UNIX
                        zinfo_dir.external_attr = (0o40755 << 16) | 0x10
                        zf.writestr(zinfo_dir, b"")
                        added_dirs.add(rel_dir)
                    for file in files:
                        full_p = Path(root) / file
                        rel_p = full_p.relative_to(src_path.parent).as_posix()
                        zinfo = zipfile.ZipInfo.from_file(full_p, arcname=rel_p)
                        zinfo.create_system = 3  # UNIX
                        zinfo.external_attr = (0o100644 << 16)
                        zinfo.compress_type = zipfile.ZIP_DEFLATED
                        with open(full_p, "rb") as f_in:
                            zf.writestr(zinfo, f_in.read())
            size_mb = round(target_zip.stat().st_size / (1024 * 1024), 2)
            return True, f"Packed dataset into {target_zip.name} ({size_mb} MB)", target_zip
        except Exception as e:
            return False, f"Failed to pack dataset: {e}", None
