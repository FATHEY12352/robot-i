"""
SSH / SFTP Remote Raspberry Pi Orchestrator for RoboStudio V9.
Handles device probing (serial/USB cameras), live camera snapshot capture,
LeRobot environment setup, SFTP model & calibration deployment, and remote rollout lifecycle.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import threading
import time
from io import BytesIO
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import paramiko
from PIL import Image


SO101_JOINTS: Tuple[str, ...] = (
    "shoulder_pan.pos",
    "shoulder_lift.pos",
    "elbow_flex.pos",
    "wrist_flex.pos",
    "wrist_roll.pos",
    "gripper.pos",
)

CAMERA_PRESETS: Dict[str, Dict[str, int]] = {
    "clarity": {
        "auto_exposure": 1,
        "exposure_time_absolute": 55,
        "gain": 0,
        "brightness": -15,
        "contrast": 40,
        "saturation": 60,
        "sharpness": 14,
        "gamma": 95,
        "backlight_compensation": 0,
    },
    "balanced": {
        "auto_exposure": 1,
        "exposure_time_absolute": 100,
        "gain": 8,
        "brightness": -5,
        "contrast": 38,
        "saturation": 54,
        "sharpness": 10,
        "gamma": 105,
        "backlight_compensation": 0,
    },
    "auto": {
        "auto_exposure": 3,
        "gain": 32,
        "brightness": 5,
        "contrast": 33,
        "saturation": 48,
        "sharpness": 4,
        "gamma": 105,
        "backlight_compensation": 0,
    },
}


REMOTE_PROBE_PY = r"""
import glob, json, os, subprocess
from pathlib import Path

info = {
    "hostname": os.uname().nodename,
    "machine": os.uname().machine,
    "model": "",
    "cpu_temp_c": None,
    "cpu_gov": "",
    "cpu_mhz": None,
    "throttled": "",
    "mem_avail_mb": None,
    "disk_avail": "",
    "venv_ok": False,
    "remote_ok": False,
    "lerobot_ver": "",
    "serial_ports": [],
    "usb_cameras": [],
    "models": {},
    "calibs": [],
    "rollout_pids": {},
}

try:
    info["model"] = Path("/proc/device-tree/model").read_text(errors="ignore").replace("\x00", "").strip()
except Exception:
    pass

try:
    raw_t = Path("/sys/class/thermal/thermal_zone0/temp").read_text().strip()
    info["cpu_temp_c"] = round(int(raw_t) / 1000.0, 1)
except Exception:
    pass

try:
    info["cpu_gov"] = Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor").read_text().strip()
    info["cpu_mhz"] = int(Path("/sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq").read_text().strip()) // 1000
except Exception:
    pass

try:
    th = subprocess.check_output(["vcgencmd", "get_throttled"], stderr=subprocess.DEVNULL, text=True).strip()
    info["throttled"] = th.split("=")[-1]
except Exception:
    pass

try:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            info["mem_avail_mb"] = int(line.split()[1]) // 1024
            break
except Exception:
    pass

try:
    df_out = subprocess.check_output(["df", "-h", "/"], text=True).splitlines()
    if len(df_out) >= 2:
        parts = df_out[1].split()
        if len(parts) >= 4:
            info["disk_avail"] = parts[3]
except Exception:
    pass

home = Path.home()
venv_py = home / ".venv" / "bin" / "python"
if venv_py.exists():
    try:
        out = subprocess.check_output(
            [
                str(venv_py),
                "-c",
                "import lerobot, torch, cv2, serial; "
                "z=0\n"
                "try:\n import zenoh, msgpack; z=1\nexcept Exception: pass\n"
                "print(f'{lerobot.__version__}|{z}')",
            ],
            text=True, timeout=15
        ).strip()
        parts = out.split("|")
        info["venv_ok"] = True
        info["lerobot_ver"] = parts[0]
        info["remote_ok"] = len(parts) > 1 and parts[1] == "1"
    except Exception:
        pass

ports = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*"))
by_id = sorted(glob.glob("/dev/serial/by-id/*"))
info["serial_ports"] = ports + [p for p in by_id]

# Enumerate physical USB Web Cameras cleanly (ignore bcm2835/rpi internal codecs)
try:
    v4l_out = subprocess.check_output(["v4l2-ctl", "--list-devices"], stderr=subprocess.STDOUT, text=True)
    cur_name = ""
    cur_devs = []
    for line in v4l_out.splitlines() + [""]:
        if not line.strip():
            if cur_name and cur_devs:
                low = cur_name.lower()
                if "bcm2835" not in low and "rpi-" not in low and "unicam" not in low:
                    vid_nums = []
                    for d in cur_devs:
                        if d.startswith("/dev/video"):
                            try:
                                vid_nums.append(int(d.replace("/dev/video", "")))
                            except ValueError:
                                pass
                    if vid_nums:
                        info["usb_cameras"].append({"name": cur_name.rstrip(":"), "primary_idx": min(vid_nums), "devs": cur_devs})
            cur_name = ""
            cur_devs = []
        elif not line.startswith(("\t", " ")):
            cur_name = line.strip()
        else:
            dev = line.strip()
            if dev.startswith("/dev/video"):
                cur_devs.append(dev)
except Exception:
    pass

mdir = home / "robo_models"
if mdir.exists():
    for d in sorted(mdir.iterdir()):
        if d.is_dir() and (d / "config.json").exists() and (d / "model.safetensors").exists():
            try:
                cfg = json.loads((d / "config.json").read_text())
                cams = [k.replace("observation.images.", "") for k in cfg.get("input_features", {}) if k.startswith("observation.images.")]
            except Exception:
                cams = []
            info["models"][d.name] = {"cameras": cams}

cdir = home / ".cache" / "huggingface" / "lerobot" / "calibration" / "robots" / "so_follower"
if cdir.exists():
    info["calibs"] = sorted(p.stem for p in cdir.glob("*.json"))

ldir = home / "robo_logs"
if ldir.exists():
    for pid_f in ldir.glob("*.pid"):
        try:
            pid = int(pid_f.read_text().strip())
            os.kill(pid, 0)
            info["rollout_pids"][pid_f.stem] = pid
        except Exception:
            pass

print(json.dumps(info))
"""


def describe_throttled_flag(throt: str) -> Tuple[str, str]:
    """Classifies vcgencmd get_throttled hex flag into ('ok'|'past'|'active', message)."""
    try:
        t_val = int(str(throt).strip(), 16)
    except Exception:
        return "ok", ""
    if t_val & 0x5:
        return "active", f"⚠ هبوط كهرباء/خنق سرعة حالي ({throt})"
    if t_val & 0x50000:
        return "past", f"(مستقر الآن؛ سُجل هبوط لحظي وقت الإقلاع فقط {throt})"
    return "ok", ""


def get_local_ip_for_host(remote_host: str) -> str:
    """Finds the local LAN IPv4 address used to reach the given Raspberry Pi host."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.settimeout(1.5)
        sock.connect((str(remote_host).strip(), 22))
        return sock.getsockname()[0]
    except Exception:
        try:
            return socket.gethostbyname(socket.gethostname())
        except Exception:
            return "127.0.0.1"
    finally:
        sock.close()


def _parse_leading_int(raw: Any) -> Optional[int]:
    m = re.match(r"^\s*(\d+)", str(raw or ""))
    if not m:
        return None
    val = int(m.group(1))
    return val if val > 0 else None


def resolve_remote_inference_tuning(cfg: Dict[str, Any], chunk_size: int = 100) -> Dict[str, Any]:
    """Restores exact stable Remote GPU rollout behavior (refill=0.60s, blend=6) with safe bounds."""
    max_chunk = max(1, int(chunk_size or 100))
    fps = max(1.0, float(cfg.get("fps", 30) or 30))

    explicit_steps = _parse_leading_int(cfg.get("n_action_steps", "Auto"))
    n_action_steps = min(explicit_steps, max_chunk) if explicit_steps is not None else max_chunk

    blend_raw = str(cfg.get("temporal_blend", "Auto (6 steps)")).strip().lower()
    if any(tok in blend_raw for tok in ("إيقاف", "off", "none")) or blend_raw == "0":
        raw_blend, blend_weight = 0, 0.50
    elif "0.30" in blend_raw or "قوي" in blend_raw or "strong" in blend_raw:
        raw_blend, blend_weight = 12, 0.30
    elif "0.40" in blend_raw:
        raw_blend, blend_weight = 8, 0.40
    else:
        raw_blend, blend_weight = 6, 0.50

    horizon = n_action_steps / fps
    # Keep proven 0.60s refill by default; only scale down if user explicitly chose a very short slice
    max_refill = max(0.02, horizon - (1.0 / fps) if horizon > (1.5 / fps) else horizon * 0.85)
    refill_seconds = round(min(0.60, max_refill), 2)
    if n_action_steps <= 1 or raw_blend <= 0:
        blend_steps = 0
    else:
        blend_steps = min(raw_blend, n_action_steps)

    return {
        "n_action_steps": int(n_action_steps),
        "explicit_steps": explicit_steps,
        "refill_seconds": float(refill_seconds),
        "blend_steps": int(blend_steps),
        "blend_weight": float(blend_weight),
    }


def build_pi_rollout_cmd(
    cfg: Dict[str, Any],
    remote_home: str = "/home/fathey",
    pc_ip: Optional[str] = None,
    server_port: int = 7447,
    node_key: str = "pi1",
    chunk_size: int = 100,
) -> List[str]:
    """Builds standardized single-arm lerobot-rollout command (PC Remote GPU or Local Pi CPU)."""
    arm_type = str(cfg.get("arm_type", "so101")).lower()
    r_type = "so100_follower" if "100" in arm_type else "so101_follower"

    w = int(cfg.get("width", 640))
    h = int(cfg.get("height", 480))
    fps = int(cfg.get("fps", 30))
    use_mjpg = bool(cfg.get("use_mjpg", True))

    cams: Dict[str, Any] = {}
    cam_cfg = cfg.get("cameras", {})
    for cam_name in ("top", "wrist", "front"):
        slot = cam_cfg.get(cam_name, {})
        if slot.get("enabled"):
            entry: Dict[str, Any] = {
                "type": "opencv",
                "index_or_path": int(slot.get("index", 0)),
                "width": w,
                "height": h,
                "fps": fps,
            }
            if use_mjpg:
                entry["fourcc"] = "MJPG"
            cams[cam_name] = entry

    cmd = [
        posixpath.join(remote_home, ".venv", "bin", "lerobot-rollout"),
        f"--robot.type={r_type}",
        f"--robot.port={cfg.get('serial_port', '/dev/ttyACM0')}",
        f"--robot.id={cfg.get('calib_id', 'my_follower')}",
        f"--robot.cameras={json.dumps(cams, separators=(',', ':'))}",
        f"--fps={fps}",
        f"--task={cfg.get('task', 'Pick the target object and place it into the box')}",
        "--strategy.type=base",
        f"--interpolation_multiplier={max(1, int(cfg.get('interp', 1)))}",
        "--display_data=false",
    ]

    tuning = resolve_remote_inference_tuning(cfg, chunk_size=chunk_size)
    inference_mode = str(cfg.get("inference_mode", "remote_gpu")).strip().lower()
    if inference_mode == "remote_gpu" and pc_ip:
        cmd.extend([
            "--inference.type=remote",
            f"--inference.endpoint=tcp/{pc_ip}:{int(server_port)}",
            f"--inference.deployment=arm_{node_key}",
            "--inference.semantics=so101_deg",
            "--inference.encoding=jpeg",
            "--inference.jpeg_quality=90",
            f"--inference.refill_seconds={tuning['refill_seconds']:.2f}",
            "--inference.chunk_merge=aligned",
            f"--inference.blend_steps={tuning['blend_steps']}",
        ])
        if tuning["blend_steps"] > 0:
            cmd.extend([
                f"--inference.blend_weight={tuning['blend_weight']:.2f}",
                f"--inference.blend_components={json.dumps(list(SO101_JOINTS), separators=(',', ':'))}",
            ])
        cmd.extend([
            "--inference.startup_timeout_s=20.0",
            "--inference.handshake_timeout_s=15.0",
        ])
    else:
        model_name = Path(str(cfg.get("model_name", ""))).name
        cmd.extend([
            f"--policy.path={posixpath.join(remote_home, 'robo_models', model_name)}",
            "--device=cpu",
        ])
        if tuning["explicit_steps"] is not None:
            cmd.append(f"--policy.n_action_steps={tuning['n_action_steps']}")
    return cmd


class PolicyServerHandle:
    """Runs an isolated lerobot-policy-server subprocess on the PC RTX GPU for one Raspberry Pi."""

    def __init__(self, node_key: str, port: int):
        self.node_key = node_key
        self.port = int(port)
        self.proc: Optional[subprocess.Popen] = None
        self.cfg_path: Optional[Path] = None
        self._stop_req = threading.Event()

    def build_server_config(self, cfg: Dict[str, Any], local_model_dir: Path) -> Dict[str, Any]:
        arm_type = str(cfg.get("arm_type", "so101")).lower()
        r_type = "so100_follower" if "100" in arm_type else "so101_follower"
        w = int(cfg.get("width", 640))
        h = int(cfg.get("height", 480))
        fps = float(cfg.get("fps", 30))

        # Preserve exact model input_features camera order when available
        cam_order: List[str] = []
        chunk_size = 100
        model_cfg_path = local_model_dir / "config.json"
        if model_cfg_path.exists():
            try:
                mcfg = json.loads(model_cfg_path.read_text(encoding="utf-8"))
                chunk_size = int(mcfg.get("chunk_size", 100) or 100)
                cam_order = [
                    k.replace("observation.images.", "")
                    for k in mcfg.get("input_features", {})
                    if k.startswith("observation.images.")
                ]
            except Exception:
                cam_order = []

        cam_cfg = cfg.get("cameras", {})
        enabled_cams = [c for c in ("top", "wrist", "front") if cam_cfg.get(c, {}).get("enabled")]
        if cam_order and set(cam_order) == set(enabled_cams):
            ordered_cams = cam_order
        else:
            ordered_cams = enabled_cams

        features: List[Dict[str, Any]] = [
            {
                "name": "observation.state",
                "shape": [6],
                "dtype": "float32",
                "kind": "tensor",
                "names": list(SO101_JOINTS),
                "semantics": "so101_deg",
            }
        ]
        for cname in ordered_cams:
            features.append(
                {
                    "name": f"observation.images.{cname}",
                    "shape": [h, w, 3],
                    "dtype": "uint8",
                    "kind": "rgb",
                    "names": [],
                    "semantics": "rgb_uint8",
                }
            )

        execution: Dict[str, Any] = {
            "supported_modes": ["chunk"],
            "action_fps": fps,
            "action_deadline_s": 5.0,
            "idle_timeout_s": 20.0,
            "warmup_calls": 2,
        }
        tuning = resolve_remote_inference_tuning(cfg, chunk_size=chunk_size)
        if tuning["explicit_steps"] is not None:
            execution["n_action_steps"] = int(tuning["n_action_steps"])

        return {
            "deployment": f"arm_{self.node_key}",
            "model": {
                "repo_or_path": local_model_dir.as_posix(),
                "device": "cuda",
                "tf32": True,
            },
            "execution": execution,
            "zenoh": {
                "mode": "peer",
                "listen_endpoints": [f"tcp/0.0.0.0:{self.port}"],
            },
            "semantics": "so101_deg",
            "robot_type": r_type,
            "features": features,
            "action_feature": {
                "name": "action",
                "shape": [6],
                "dtype": "float32",
                "kind": "tensor",
                "names": list(SO101_JOINTS),
                "semantics": "so101_deg",
            },
            "log_level": "INFO",
        }

    def start(
        self,
        server_exe: str,
        cfg: Dict[str, Any],
        local_model_dir: Path,
        log_cb: Callable[[str], None],
        timeout_s: float = 45.0,
    ) -> None:
        self.stop()
        self._stop_req.clear()
        srv_cfg = self.build_server_config(cfg, local_model_dir)
        tf = tempfile.NamedTemporaryFile(
            mode="w",
            prefix=f"robostudio_{self.node_key}_",
            suffix=".json",
            delete=False,
            encoding="utf-8",
        )
        json.dump(srv_cfg, tf, indent=2)
        tf.close()
        self.cfg_path = Path(tf.name)

        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        log_cb(f"[PC GPU:{self.port}] تشغيل سيرفر CUDA ({local_model_dir.name})...")
        self.proc = subprocess.Popen(
            [server_exe, f"--config_path={self.cfg_path}"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=creation_flags,
        )

        ready_ev = threading.Event()
        err_lines: List[str] = []

        def _reader():
            assert self.proc is not None and self.proc.stdout is not None
            for raw in self.proc.stdout:
                line = raw.rstrip()
                if not line:
                    continue
                err_lines.append(line)
                if len(err_lines) > 40:
                    err_lines.pop(0)
                if not self._stop_req.is_set():
                    log_cb(f"[PC GPU:{self.port}] {line}")
                if "Policy server ready" in line:
                    ready_ev.set()

        threading.Thread(target=_reader, daemon=True).start()

        deadline = time.time() + timeout_s
        while time.time() < deadline:
            if ready_ev.is_set():
                return
            if self.proc.poll() is not None:
                tail = " | ".join(err_lines[-6:])
                self.stop()
                raise RuntimeError(f"فشل تشغيل سيرفر الـ GPU (exit {self.proc.returncode if self.proc else '?'}): {tail}")
            if self._stop_req.is_set():
                self.stop()
                raise RuntimeError("تم إيقاف التشغيل قبل جاهزية السيرفر")
            time.sleep(0.15)

        self.stop()
        raise TimeoutError(f"انتهت مهلة تجهيز سيرفر الـ GPU ({timeout_s:.0f}s)")

    def stop(self) -> None:
        self._stop_req.set()
        proc = self.proc
        self.proc = None
        if proc is not None:
            try:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=3.0)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
        if self.cfg_path is not None:
            try:
                self.cfg_path.unlink(missing_ok=True)
            except Exception:
                pass
            self.cfg_path = None


def scan_lan_ssh_hosts(extra_hosts: Optional[List[str]] = None, timeout_s: float = 1.5) -> List[Dict[str, Any]]:
    """Checks configured IPs, local mDNS names, and LAN ARP neighbors for active SSH (port 22) devices."""
    candidates: List[str] = []
    for h in (extra_hosts or []):
        h_s = h.strip()
        if h_s and h_s not in candidates:
            candidates.append(h_s)

    mdns_ips: List[str] = []
    mdns_lock = threading.Lock()

    def _resolve_mdns(name: str):
        try:
            ip = socket.gethostbyname(name)
            if ip:
                with mdns_lock:
                    mdns_ips.append(ip)
        except Exception:
            pass

    mdns_threads = [threading.Thread(target=_resolve_mdns, args=(m,), daemon=True) for m in ("P1-ropoi.local", "P2-roboi.local", "p2-ropi.local")]
    for t in mdns_threads:
        t.start()
    for t in mdns_threads:
        t.join(timeout=0.8)
    for ip in mdns_ips:
        if ip not in candidates:
            candidates.append(ip)

    try:
        arp_out = subprocess.check_output(["arp", "-a"], text=True, errors="ignore")
        for line in arp_out.splitlines():
            parts = line.split()
            if parts and parts[0].count(".") == 3 and not parts[0].endswith(".255") and not parts[0].startswith("224."):
                ip = parts[0].strip()
                if (ip.startswith("192.168.") or ip.startswith("10.")) and ip not in candidates:
                    candidates.append(ip)
    except Exception:
        pass

    found: List[Dict[str, Any]] = []
    lock = threading.Lock()

    def _check(host: str):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout_s)
        t0 = time.time()
        try:
            if sock.connect_ex((host, 22)) == 0:
                ms = round((time.time() - t0) * 1000.0, 1)
                with lock:
                    found.append({"host": host, "ssh_open": True, "rtt_ms": ms})
        except Exception:
            pass
        finally:
            sock.close()

    threads = [threading.Thread(target=_check, args=(h,), daemon=True) for h in candidates]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=timeout_s + 0.5)

    return sorted(found, key=lambda item: item["host"])


class PiRemoteClient:
    """Thread-safe SSH/SFTP operations against one Raspberry Pi node."""

    @staticmethod
    def _connect(cfg: Dict[str, Any], timeout: float = 8.0) -> paramiko.SSHClient:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect(
            hostname=str(cfg["host"]).strip(),
            port=int(cfg.get("port", 22)),
            username=str(cfg.get("username", "fathey")).strip(),
            password=str(cfg.get("password", "")),
            timeout=timeout,
            banner_timeout=timeout,
        )
        return client

    @classmethod
    def probe_node(cls, cfg: Dict[str, Any]) -> Dict[str, Any]:
        """Collects system telemetry, serial ports, USB cameras, models, and calibrations."""
        client = cls._connect(cfg, timeout=8.0)
        try:
            stdin, stdout, stderr = client.exec_command("python3 -", timeout=15)
            stdin.write(REMOTE_PROBE_PY)
            stdin.channel.shutdown_write()
            raw = stdout.read().decode("utf-8", errors="replace").strip()
            err = stderr.read().decode("utf-8", errors="replace").strip()
            if not raw:
                raise RuntimeError(err or "Empty probe response from Raspberry Pi")
            return json.loads(raw)
        finally:
            client.close()

    @classmethod
    def capture_camera_snapshot(cls, cfg: Dict[str, Any], video_idx: int, width: int = 640, height: int = 480) -> Optional[Image.Image]:
        """Captures one live MJPG frame directly via v4l2-ctl stdout without temp files."""
        client = cls._connect(cfg, timeout=8.0)
        try:
            cmd = (
                f"v4l2-ctl -d /dev/video{int(video_idx)} "
                f"--set-fmt-video=width={int(width)},height={int(height)},pixelformat=MJPG "
                f"--stream-mmap=3 --stream-count=5 --stream-to=- 2>/dev/null"
            )
            _, stdout, _ = client.exec_command(cmd, timeout=14)
            raw = stdout.read()
            last_soi = raw.rfind(b"\xff\xd8")
            if last_soi == -1:
                return None
            end_eoi = raw.find(b"\xff\xd9", last_soi)
            if end_eoi == -1:
                return None
            jpg = raw[last_soi:end_eoi + 2]
            return Image.open(BytesIO(jpg)).convert("RGB")
        finally:
            client.close()

    @classmethod
    def setup_environment(cls, cfg: Dict[str, Any], log_cb: Callable[[str], None]) -> bool:
        """Installs python3-venv, ffmpeg, uv, and lerobot[dataset,hardware,feetech]==0.7.0 idempotently."""
        pw_q = shlex.quote(str(cfg.get("password", "")))
        script = f"""set -e
export DEBIAN_FRONTEND=noninteractive
echo "[APT] Checking system packages (python3-venv, ffmpeg, libevdev-dev)..."
printf '%s\\n' {pw_q} | sudo -S -k apt-get update -qq
printf '%s\\n' {pw_q} | sudo -S -k apt-get install -y -qq python3-venv python3-dev python3-pip ffmpeg libevdev-dev v4l-utils curl

if [ ! -x "$HOME/.local/bin/uv" ]; then
    echo "[UV] Installing uv package manager..."
    curl -LsSf https://astral.sh/uv/install.sh | sh
fi
export PATH="$HOME/.local/bin:$PATH"

if [ ! -x "$HOME/.venv/bin/python" ]; then
    echo "[VENV] Creating ~/.venv..."
    uv venv "$HOME/.venv" --python python3
fi

if ! "$HOME/.venv/bin/python" -c "import lerobot, torch, cv2, serial, safetensors, zenoh, msgpack; assert lerobot.__version__ == '0.7.0'" 2>/dev/null; then
    echo "[CPU-TORCH] Installing CPU-only PyTorch + TorchVision (no CUDA bloat)..."
    uv pip install --python "$HOME/.venv/bin/python" --index-url https://download.pytorch.org/whl/cpu "torch<2.16.0,>=2.7" "torchvision<0.30.0,>=0.22.0"
    TORCH_VER=$("$HOME/.venv/bin/python" -c "import torch; print(torch.__version__)")
    echo "[PIP] Installing lerobot==0.7.0 [dataset,hardware,feetech] + zenoh..."
    uv pip install --python "$HOME/.venv/bin/python" \
        --extra-index-url https://download.pytorch.org/whl/cpu \
        --index-strategy unsafe-best-match \
        "torch==$TORCH_VER" "lerobot[dataset,hardware,feetech]==0.7.0" "feetech-servo-sdk" "eclipse-zenoh" "msgpack"
    uv cache prune || true
else
    echo "[OK] lerobot==0.7.0 + eclipse-zenoh are already installed!"
fi

"$HOME/.venv/bin/python" -c "import lerobot, torch, cv2, zenoh; print('[VERIFY] lerobot=' + lerobot.__version__ + ' torch=' + torch.__version__ + ' zenoh=ok')"
"""
        client = cls._connect(cfg, timeout=12.0)
        try:
            sftp = client.open_sftp()
            with sftp.open("/tmp/robo_pi_setup.sh", "w") as f:
                f.write(script)
            sftp.close()
            _, stdout, stderr = client.exec_command("bash /tmp/robo_pi_setup.sh && rm -f /tmp/robo_pi_setup.sh", timeout=900)
            for line in iter(stdout.readline, ""):
                txt = line.rstrip()
                if txt:
                    log_cb(txt)
            rc = stdout.channel.recv_exit_status()
            err = stderr.read().decode("utf-8", errors="replace").strip()
            if rc != 0:
                if err:
                    log_cb(f"[ERROR] {err}")
                return False
            return True
        finally:
            client.close()

    @classmethod
    def _ensure_remote_dir(cls, sftp: paramiko.SFTPClient, remote_dir: str) -> None:
        parts = [p for p in remote_dir.split("/") if p]
        cur = "/" if remote_dir.startswith("/") else ""
        for p in parts:
            cur = posixpath.join(cur, p)
            try:
                sftp.stat(cur)
            except FileNotFoundError:
                sftp.mkdir(cur)

    @classmethod
    def deploy_model_and_calib(
        cls,
        cfg: Dict[str, Any],
        local_model_dir: Path,
        local_calib_file: Path,
        log_cb: Callable[[str], None],
    ) -> Tuple[bool, str]:
        """Uploads model checkpoint folder & calibration JSON to Pi via SFTP with size verification."""
        if not local_model_dir.exists() or not (local_model_dir / "model.safetensors").exists():
            return False, f"الموديل المحلي غير مكتمل: {local_model_dir}"
        if not local_calib_file.exists():
            return False, f"ملف المعايرة غير موجود محلياً: {local_calib_file}"

        user = str(cfg.get("username", "fathey")).strip()
        remote_home = f"/home/{user}"
        model_name = local_model_dir.name
        calib_id = str(cfg.get("calib_id", local_calib_file.stem)).strip() or local_calib_file.stem

        remote_model_dir = posixpath.join(remote_home, "robo_models", model_name)
        remote_calib_dir = posixpath.join(remote_home, ".cache", "huggingface", "lerobot", "calibration", "robots", "so_follower")
        remote_calib_path = posixpath.join(remote_calib_dir, f"{calib_id}.json")

        client = cls._connect(cfg, timeout=12.0)
        try:
            sftp = client.open_sftp()
            cls._ensure_remote_dir(sftp, remote_model_dir)
            cls._ensure_remote_dir(sftp, remote_calib_dir)

            # 1. Calibration JSON
            local_calib_sz = local_calib_file.stat().st_size
            log_cb(f"[SFTP] رفع المعايرة: {local_calib_file.name} -> {remote_calib_path}")
            sftp.put(str(local_calib_file), remote_calib_path)
            if sftp.stat(remote_calib_path).st_size != local_calib_sz:
                return False, "فشل التحقق من حجم ملف المعايرة على الـ Pi"

            # 2. Model checkpoint files
            files = [f for f in sorted(local_model_dir.iterdir()) if f.is_file()]
            for f in files:
                dest = posixpath.join(remote_model_dir, f.name)
                local_sz = f.stat().st_size
                try:
                    if sftp.stat(dest).st_size == local_sz:
                        log_cb(f"[SFTP] موجود مسبقاً وبنفس الحجم (تخطي): {f.name}")
                        continue
                except FileNotFoundError:
                    pass

                last_pct = [-10]

                def _prog(sent: int, total: int, fname: str = f.name):
                    if total <= 0:
                        return
                    pct = int((sent * 100) / total)
                    if pct >= last_pct[0] + 20 or sent == total:
                        last_pct[0] = pct
                        log_cb(f"[SFTP] {fname}: {sent / (1024*1024):.1f}/{total / (1024*1024):.1f} MB ({pct}%)")

                log_cb(f"[SFTP] جاري رفع {f.name} ({local_sz / (1024*1024):.1f} MB)...")
                sftp.put(str(f), dest, callback=_prog)
                if sftp.stat(dest).st_size != local_sz:
                    return False, f"اختلاف حجم الملف بعد الرفع: {f.name}"

            sftp.close()
            return True, f"تم رفع الموديل ({model_name}) والمعايرة ({calib_id}.json) بنجاح"
        finally:
            client.close()

    @classmethod
    def _run_sudo_script(cls, client: paramiko.SSHClient, password: str, script: str, timeout: float = 25.0) -> Tuple[int, str, str]:
        """Uploads a temporary bash script and runs it via sudo without putting password in ps args."""
        tmp_path = f"/tmp/robo_sudo_{os.getpid()}_{int(time.time() * 1000)}.sh"
        sftp = client.open_sftp()
        with sftp.open(tmp_path, "w") as f:
            f.write(script)
        sftp.close()
        stdin, stdout, stderr = client.exec_command(
            f"sudo -S -p '' bash {shlex.quote(tmp_path)}; RC=$?; rm -f {shlex.quote(tmp_path)}; exit $RC",
            timeout=timeout,
        )
        if password:
            try:
                stdin.write(password + "\n")
                stdin.flush()
            except Exception:
                pass
        try:
            stdin.channel.shutdown_write()
        except Exception:
            pass
        out = stdout.read().decode("utf-8", errors="replace").strip()
        err = stderr.read().decode("utf-8", errors="replace").strip()
        rc = stdout.channel.recv_exit_status()
        return rc, out, err

    @classmethod
    def boost_pi_cpu(cls, cfg: Dict[str, Any], log_cb: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        """Locks CPU governor to performance (max frequency) persistently via systemd and checks power throttling."""
        script = r"""set -e
for g in /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor; do
    [ -w "$g" ] && echo performance > "$g"
done
cat > /etc/systemd/system/robo-cpu-perf.service <<'EOF'
[Unit]
Description=RoboStudio Performance CPU Governor Lock
After=multi-user.target

[Service]
Type=oneshot
ExecStart=/bin/sh -c 'echo performance | tee /sys/devices/system/cpu/cpu*/cpufreq/scaling_governor >/dev/null'
RemainAfterExit=yes

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now robo-cpu-perf.service >/dev/null 2>&1 || true
GOV=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null || echo "?")
FREQ_KHZ=$(cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_cur_freq 2>/dev/null || echo "0")
THROT=$(vcgencmd get_throttled 2>/dev/null | cut -d= -f2 || echo "?")
TEMP=$(vcgencmd measure_temp 2>/dev/null | cut -d= -f2 || echo "?")
VOLT=$(vcgencmd measure_volts core 2>/dev/null | cut -d= -f2 || echo "?")
echo "GOV=$GOV|FREQ_KHZ=$FREQ_KHZ|THROT=$THROT|TEMP=$TEMP|VOLT=$VOLT"
"""
        client = cls._connect(cfg, timeout=10.0)
        try:
            rc, out, err = cls._run_sudo_script(client, str(cfg.get("password", "")), script, timeout=25.0)
            if rc != 0:
                raise RuntimeError(err or out or f"sudo boost exited with code {rc}")
            parsed: Dict[str, Any] = {"raw": out}
            for item in out.splitlines()[-1].split("|"):
                if "=" in item:
                    k, v = item.split("=", 1)
                    parsed[k.strip()] = v.strip()
            try:
                parsed["cpu_mhz"] = int(parsed.get("FREQ_KHZ", "0")) // 1000
            except ValueError:
                parsed["cpu_mhz"] = 0
            throt = str(parsed.get("THROT", ""))
            state, th_note = describe_throttled_flag(throt)
            parsed["undervolt_warn"] = (state == "active")
            if log_cb:
                msg = f"[CPU Boost ✓] governor={parsed.get('GOV')} @ {parsed.get('cpu_mhz')} MHz | temp={parsed.get('TEMP')} | throttled={throt}"
                if th_note:
                    msg += f" {th_note}"
                log_cb(msg)
            return parsed
        finally:
            client.close()

    @classmethod
    def read_camera_controls(cls, cfg: Dict[str, Any], video_idx: int) -> Dict[str, int]:
        """Reads current V4L2 numeric/menu controls from /dev/video<idx>."""
        wanted = {
            "brightness",
            "contrast",
            "saturation",
            "gamma",
            "gain",
            "sharpness",
            "backlight_compensation",
            "auto_exposure",
            "exposure_time_absolute",
        }
        client = cls._connect(cfg, timeout=8.0)
        try:
            _, stdout, _ = client.exec_command(f"v4l2-ctl -d /dev/video{int(video_idx)} -l 2>/dev/null", timeout=10)
            raw = stdout.read().decode("utf-8", errors="replace")
            res: Dict[str, int] = {}
            for line in raw.splitlines():
                stripped = line.strip()
                if not stripped:
                    continue
                name = stripped.split()[0]
                if name in wanted and "value=" in stripped:
                    try:
                        val_str = stripped.split("value=")[1].split()[0]
                        res[name] = int(val_str)
                    except Exception:
                        pass
            return res
        finally:
            client.close()

    @staticmethod
    def _v4l2_commands(video_idx: int, controls: Dict[str, int]) -> List[str]:
        if not controls:
            return []
        dev = f"/dev/video{int(video_idx)}"
        ordered_cmds: List[str] = []
        if "auto_exposure" in controls:
            ordered_cmds.append(f"v4l2-ctl -d {dev} -c auto_exposure={int(controls['auto_exposure'])}")
        rest = [f"{k}={int(v)}" for k, v in controls.items() if k != "auto_exposure"]
        if rest:
            ordered_cmds.append(f"v4l2-ctl -d {dev} -c {','.join(rest)}")
        return ordered_cmds

    @classmethod
    def apply_camera_controls(
        cls,
        cfg: Dict[str, Any],
        video_idx: int,
        controls: Dict[str, int],
        log_cb: Optional[Callable[[str], None]] = None,
    ) -> bool:
        """Applies V4L2 exposure/brightness/contrast/sharpness settings cleanly on /dev/video<idx>."""
        ordered_cmds = cls._v4l2_commands(video_idx, controls)
        if not ordered_cmds:
            return True
        dev = f"/dev/video{int(video_idx)}"
        cmd = " && ".join(ordered_cmds)
        client = cls._connect(cfg, timeout=8.0)
        try:
            _, stdout, stderr = client.exec_command(cmd, timeout=10)
            rc = stdout.channel.recv_exit_status()
            err = stderr.read().decode("utf-8", errors="replace").strip()
            if rc != 0:
                if log_cb:
                    log_cb(f"[Cam {dev} ✗] {err or 'فشل ضبط الإعدادات'}")
                return False
            if log_cb:
                log_cb(f"[Cam {dev} ✓] تم تطبيق إعدادات الوضوح: {controls}")
            return True
        finally:
            client.close()

    @classmethod
    def stop_camera_streams(
        cls,
        cfg: Dict[str, Any],
        video_indices: Optional[List[int]] = None,
    ) -> None:
        """Terminates active v4l2-ctl live capture processes so /dev/video* devices are cleanly freed."""
        if video_indices:
            cmds = [f"pkill -TERM -f 'v4l2-ctl -d /dev/video{int(idx)}' 2>/dev/null || true" for idx in video_indices]
            cmd = "; ".join(cmds) + "; sleep 0.25; " + "; ".join(
                f"pkill -KILL -f 'v4l2-ctl -d /dev/video{int(idx)}' 2>/dev/null || true" for idx in video_indices
            )
        else:
            cmd = "pkill -TERM -f 'v4l2-ctl -d /dev/video' 2>/dev/null || true; sleep 0.25; pkill -KILL -f 'v4l2-ctl -d /dev/video' 2>/dev/null || true"
        try:
            client = cls._connect(cfg, timeout=5.0)
            try:
                _, stdout, _ = client.exec_command(cmd, timeout=6)
                stdout.channel.recv_exit_status()
            finally:
                client.close()
        except Exception:
            pass

    @classmethod
    def stream_camera_mjpeg(
        cls,
        cfg: Dict[str, Any],
        video_idx: int,
        stop_event: threading.Event,
        frame_cb: Callable[[Image.Image, float], None],
        err_cb: Optional[Callable[[str], None]] = None,
        width: int = 640,
        height: int = 480,
        max_ui_fps: float = 12.0,
    ) -> None:
        """Continuously streams MJPEG frames from /dev/video<idx> over SSH until stop_event is set."""
        client: Optional[paramiko.SSHClient] = None
        chan = None
        got_any_frame = False
        try:
            cls.stop_camera_streams(cfg, [video_idx])
            cmd = (
                f"v4l2-ctl -d /dev/video{int(video_idx)} "
                f"--set-fmt-video=width={int(width)},height={int(height)},pixelformat=MJPG "
                f"--stream-mmap=4 --stream-to=- 2>/dev/null"
            )
            for attempt in range(2):
                if stop_event.is_set():
                    return
                if attempt > 0:
                    time.sleep(0.35)
                client = cls._connect(cfg, timeout=8.0)
                _, stdout, _ = client.exec_command(cmd)
                chan = stdout.channel
                chan.settimeout(0.5)

                buf = bytearray()
                min_interval = 1.0 / max(1.0, float(max_ui_fps))
                last_emit = 0.0
                fps_t0 = time.monotonic()
                fps_frames = 0
                fps_val = 0.0

                while not stop_event.is_set():
                    try:
                        chunk = chan.recv(32768)
                        if not chunk:
                            break
                        buf.extend(chunk)
                    except socket.timeout:
                        if chan.exit_status_ready():
                            break
                        continue

                    # Extract latest complete JPEG frame (drop stale queued frames for near-zero lag)
                    latest_jpg: Optional[bytes] = None
                    while True:
                        soi = buf.find(b"\xff\xd8")
                        if soi == -1:
                            if len(buf) > 4:
                                del buf[:-4]
                            break
                        eoi = buf.find(b"\xff\xd9", soi + 2)
                        if eoi == -1:
                            if soi > 0:
                                del buf[:soi]
                            break
                        latest_jpg = bytes(buf[soi : eoi + 2])
                        del buf[: eoi + 2]

                    if latest_jpg is None:
                        continue

                    got_any_frame = True
                    now = time.monotonic()
                    fps_frames += 1
                    if now - fps_t0 >= 1.0:
                        fps_val = fps_frames / (now - fps_t0)
                        fps_frames = 0
                        fps_t0 = now

                    if now - last_emit >= min_interval:
                        last_emit = now
                        try:
                            img = Image.open(BytesIO(latest_jpg)).convert("RGB")
                            frame_cb(img, fps_val)
                        except Exception:
                            pass

                if got_any_frame or stop_event.is_set():
                    break
                if chan is not None:
                    try:
                        chan.close()
                    except Exception:
                        pass
                    chan = None
                if client is not None:
                    try:
                        client.close()
                    except Exception:
                        pass
                    client = None
            if not got_any_frame and not stop_event.is_set() and err_cb:
                err_cb(f"/dev/video{video_idx}: انتهى البث أو الكاميرا مشغولة")
        except Exception as e:
            if err_cb and not stop_event.is_set():
                err_cb(f"/dev/video{video_idx}: {e}")
        finally:
            if chan is not None:
                try:
                    chan.close()
                except Exception:
                    pass
            if client is not None:
                try:
                    client.close()
                except Exception:
                    pass
            cls.stop_camera_streams(cfg, [video_idx])

    @classmethod
    def stop_rollout(cls, cfg: Dict[str, Any], node_key: str, log_cb: Optional[Callable[[str], None]] = None) -> None:
        """Stops any active lerobot-rollout process for this node safely."""
        user = str(cfg.get("username", "fathey")).strip()
        remote_home = f"/home/{user}"
        pid_file = posixpath.join(remote_home, "robo_logs", f"{node_key}.pid")
        model_name = Path(str(cfg.get("model_name", ""))).name
        serial_port = str(cfg.get("serial_port", "/dev/ttyACM0")).strip()
        patterns = [f"inference.deployment=arm_{node_key}"]
        if model_name:
            patterns.append(model_name)
        if serial_port:
            patterns.append(serial_port)
        pkill_lines = "\n".join(f'pkill -TERM -f "lerobot-rollout.*{p}" 2>/dev/null || true' for p in patterns)
        pkill_kill = "\n".join(f'pkill -KILL -f "lerobot-rollout.*{p}" 2>/dev/null || true' for p in patterns)
        cmd = f"""
if [ -f {shlex.quote(pid_file)} ]; then
    PID=$(cat {shlex.quote(pid_file)})
    kill -TERM "$PID" 2>/dev/null || true
    sleep 0.6
    kill -KILL "$PID" 2>/dev/null || true
    rm -f {shlex.quote(pid_file)}
fi
{pkill_lines}
sleep 0.4
{pkill_kill}
echo "[PI] Rollout stopped."
"""
        client = cls._connect(cfg, timeout=8.0)
        try:
            _, stdout, _ = client.exec_command(cmd, timeout=12)
            out = stdout.read().decode("utf-8", errors="replace").strip()
            if log_cb and out:
                log_cb(out)
        finally:
            client.close()

    @classmethod
    def start_rollout_and_stream(
        cls,
        cfg: Dict[str, Any],
        node_key: str,
        stop_event: threading.Event,
        log_cb: Callable[[str], None],
        on_exit: Optional[Callable[[int], None]] = None,
        server_handle: Optional[PolicyServerHandle] = None,
        pc_ip: Optional[str] = None,
        server_port: int = 7447,
        chunk_size: int = 100,
    ) -> None:
        """Starts lerobot-rollout detached on Pi and streams live log lines until stop_event or exit."""
        user = str(cfg.get("username", "fathey")).strip()
        remote_home = f"/home/{user}"
        log_dir = posixpath.join(remote_home, "robo_logs")
        log_file = posixpath.join(log_dir, f"{node_key}.log")
        pid_file = posixpath.join(log_dir, f"{node_key}.pid")

        cam_indices = [
            int(v["index"])
            for v in cfg.get("cameras", {}).values()
            if isinstance(v, dict) and v.get("enabled")
        ]
        cls.stop_camera_streams(cfg, cam_indices or None)
        cls.stop_rollout(cfg, node_key)

        if pc_ip is None and str(cfg.get("inference_mode", "remote_gpu")).strip().lower() == "remote_gpu":
            pc_ip = get_local_ip_for_host(str(cfg.get("host", "")))

        cmd_list = build_pi_rollout_cmd(
            cfg,
            remote_home=remote_home,
            pc_ip=pc_ip,
            server_port=server_port,
            node_key=node_key,
            chunk_size=chunk_size,
        )
        cmd_str = " ".join(shlex.quote(a) for a in cmd_list)
        log_cb(f"[Launch] {cmd_str}")

        cam_ctrl_lines: List[str] = []
        saved_ctrls = cfg.get("cam_controls", {})
        for idx in cam_indices:
            ctrls = saved_ctrls.get(str(idx)) or CAMERA_PRESETS.get("auto")
            if isinstance(ctrls, dict) and ctrls:
                for c_cmd in cls._v4l2_commands(idx, ctrls):
                    cam_ctrl_lines.append(f"{c_cmd} || true")
        cam_setup_block = "\n".join(cam_ctrl_lines)

        launch_script = f"""set -e
mkdir -p {shlex.quote(log_dir)}
: > {shlex.quote(log_file)}
{cam_setup_block}
export OMP_NUM_THREADS=4
export OPENBLAS_NUM_THREADS=4
export MKL_NUM_THREADS=4
export PYTHONUNBUFFERED=1
nohup {cmd_str} > {shlex.quote(log_file)} 2>&1 < /dev/null &
RPID=$!
echo "$RPID" > {shlex.quote(pid_file)}
echo "STARTED_PID=$RPID"
"""
        client = cls._connect(cfg, timeout=10.0)
        rc = 0
        try:
            _, stdout, stderr = client.exec_command(launch_script, timeout=15)
            start_out = stdout.read().decode("utf-8", errors="replace").strip()
            start_err = stderr.read().decode("utf-8", errors="replace").strip()
            if start_out:
                log_cb(start_out)
            if start_err:
                log_cb(f"[STDERR] {start_err}")

            tail_cmd = (
                f"tail -n +1 -f {shlex.quote(log_file)} & TPID=$!; "
                f"RPID=$(cat {shlex.quote(pid_file)} 2>/dev/null || true); "
                f"while [ -n \"$RPID\" ] && kill -0 \"$RPID\" 2>/dev/null; do sleep 0.5; done; "
                f"sleep 0.5; kill $TPID 2>/dev/null || true"
            )
            _, t_out, _ = client.exec_command(tail_cmd)
            chan = t_out.channel
            chan.settimeout(0.6)
            buf = ""
            while not stop_event.is_set():
                try:
                    chunk = chan.recv(4096)
                    if not chunk:
                        break
                    buf += chunk.decode("utf-8", errors="replace")
                    while "\n" in buf:
                        line, buf = buf.split("\n", 1)
                        if line.strip():
                            log_cb(line.rstrip())
                except socket.timeout:
                    if chan.exit_status_ready():
                        break
                except Exception:
                    break
            if buf.strip():
                log_cb(buf.strip())
            if stop_event.is_set():
                cls.stop_rollout(cfg, node_key, log_cb=log_cb)
        except Exception as e:
            rc = 1
            log_cb(f"[SSH Error] {e}")
        finally:
            client.close()
            if server_handle is not None:
                server_handle.stop()
            if on_exit:
                on_exit(rc)
