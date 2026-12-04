"""
Standalone Posing Recording & Motion Mimicry Engine for RoboStudio V9.
Completely isolated from calibration_12bit.json and LeRobot training/eval calibration.
Calibration is injected directly into the servo EEPROM (Homing_Offset 0x1F + Min/Max 0x09..0x0C)
and mirrored to config/posing_calibration.json; recordings live in config/posing_recordings/*.json.
"""

from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from core.feetech_bus import FeetechBus


POSING_MOTOR_IDS: List[int] = [1, 2, 3, 4, 5, 6]


def _default_calib_entry(port: str = "") -> Dict[str, Any]:
    return {
        "port": port,
        "homing_offsets": {str(m): 0 for m in POSING_MOTOR_IDS},
        "min_12bit": {str(m): 0 for m in POSING_MOTOR_IDS},
        "max_12bit": {str(m): 4095 for m in POSING_MOTOR_IDS},
        "online_ids": list(POSING_MOTOR_IDS),
        "center_calibrated": False,
        "is_calibrated": False,
        "calibrated_at": "",
    }


def _smoothstep(u: float) -> float:
    x = max(0.0, min(1.0, float(u)))
    return x * x * (3.0 - 2.0 * x)


def _safe_recording_slug(name: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|]+', "_", (name or "").strip()).strip(". ")
    if not cleaned:
        cleaned = datetime.now().strftime("motion_%Y%m%d_%H%M%S")
    return cleaned


def has_legacy_out_of_range(frames: List[Dict[str, Any]]) -> bool:
    """Return True if any recorded sample falls outside standard [0..4095] servo ticks."""
    for f in frames or []:
        for v in f.get("pos", [])[: len(POSING_MOTOR_IDS)]:
            vi = int(v)
            if vi < 0 or vi > 4095:
                return True
    return False


def normalize_frames(frames: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Ensure every frame timestamp is float and every motor tick sits within [0..4095]."""
    out: List[Dict[str, Any]] = []
    for f in frames or []:
        raw_pos = list(f.get("pos", []))[: len(POSING_MOTOR_IDS)]
        while len(raw_pos) < len(POSING_MOTOR_IDS):
            raw_pos.append(2048)
        out.append({
            "t": float(f["t"]),
            "pos": [int(v) % 4096 if (int(v) < 0 or int(v) > 4095) else int(v) for v in raw_pos],
        })
    return out


def clamp_targets(
    targets: Dict[int, int],
    calib_or_limits: Optional[Dict[str, Any]] = None,
) -> Dict[int, int]:
    """Clamp 12-bit [0..4095] motor targets against hardware EEPROM limits or saved min/max."""
    min_map: Dict[Any, Any] = {}
    max_map: Dict[Any, Any] = {}
    use_limits = False

    if isinstance(calib_or_limits, dict):
        if "min_12bit" in calib_or_limits and "max_12bit" in calib_or_limits:
            min_map = calib_or_limits.get("min_12bit", {})
            max_map = calib_or_limits.get("max_12bit", {})
            use_limits = bool(calib_or_limits.get("is_calibrated", False))
        else:
            # Direct {motor_id: (mn, mx)} map read from servo EEPROM
            use_limits = True
            for k, lim in calib_or_limits.items():
                if isinstance(lim, (tuple, list)) and len(lim) == 2:
                    min_map[int(k)] = int(lim[0])
                    max_map[int(k)] = int(lim[1])

    out: Dict[int, int] = {}
    for m_id, raw in targets.items():
        m_int = int(m_id)
        val = max(0, min(4095, int(round(raw))))
        if use_limits:
            mn = max(0, min(4095, int(min_map.get(str(m_int), min_map.get(m_int, 0)))))
            mx = max(0, min(4095, int(max_map.get(str(m_int), max_map.get(m_int, 4095)))))
            if 0 <= mn <= mx <= 4095:
                val = max(mn, min(mx, val))
        out[m_int] = val
    return out


def interpolate_pose(frames: List[Dict[str, Any]], query_t: float) -> List[int]:
    """Linearly interpolate a 6-motor pose at time query_t (seconds) across sorted frames."""
    if not frames:
        return [2048] * len(POSING_MOTOR_IDS)
    if query_t <= float(frames[0]["t"]) or len(frames) == 1:
        return [int(v) for v in frames[0]["pos"]]
    if query_t >= float(frames[-1]["t"]):
        return [int(v) for v in frames[-1]["pos"]]

    lo, hi = 0, len(frames) - 1
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if float(frames[mid]["t"]) <= query_t:
            lo = mid
        else:
            hi = mid

    f0, f1 = frames[lo], frames[hi]
    t0, t1 = float(f0["t"]), float(f1["t"])
    alpha = (query_t - t0) / (t1 - t0) if t1 > t0 else 0.0
    p0, p1 = f0["pos"], f1["pos"]
    return [int(round(p0[i] + alpha * (p1[i] - p0[i]))) for i in range(len(POSING_MOTOR_IDS))]


class PosingController:
    """Manages isolated arm connection, EEPROM calibration, kinesthetic recording, and replay."""

    def __init__(
        self,
        calib_path: Path,
        recordings_dir: Path,
        bus_factory: Optional[Callable[[str], FeetechBus]] = None,
    ):
        self.calib_path = Path(calib_path)
        self.recordings_dir = Path(recordings_dir)
        self._bus_factory = bus_factory or (lambda port: FeetechBus(port, baudrate=1000000, timeout=0.02))

        self.bus: Optional[FeetechBus] = None
        self._bus_lock = threading.RLock()
        self.port: str = ""
        self.torque_enabled: bool = False
        self.online_ids: List[int] = list(POSING_MOTOR_IDS)
        self.live_positions: Dict[int, int] = {m: 2048 for m in POSING_MOTOR_IDS}
        self.servo_offsets: Dict[int, int] = {m: 0 for m in POSING_MOTOR_IDS}
        self.servo_limits: Dict[int, Tuple[int, int]] = {m: (0, 4095) for m in POSING_MOTOR_IDS}

        self._calib_store: Dict[str, Any] = {"ports": {}}
        self._load_calib_store()

        self._scanning_minmax: bool = False
        self._scan_min: Dict[int, int] = {m: 2048 for m in POSING_MOTOR_IDS}
        self._scan_max: Dict[int, int] = {m: 2048 for m in POSING_MOTOR_IDS}

        self._rec_stop = threading.Event()
        self._rec_thread: Optional[threading.Thread] = None
        self._rec_frames: List[Dict[str, Any]] = []
        self.is_recording: bool = False

        self._play_stop = threading.Event()
        self._play_thread: Optional[threading.Thread] = None
        self.is_playing: bool = False

    @property
    def is_connected(self) -> bool:
        return bool(self.bus is not None and self.bus.is_open)

    def _port_key(self, port: Optional[str] = None) -> str:
        return (port or self.port or "default").strip() or "default"

    # -----------------------------------------------------------------
    # Serial Connection & Servo Hardware State Readback
    # -----------------------------------------------------------------
    def connect(self, port: str) -> bool:
        self.disconnect()
        bus = self._bus_factory(port.strip())
        if not bus.connect():
            return False
        self.bus = bus
        self.port = port.strip()

        probed = self.ping_motors()
        self.online_ids = probed if probed else list(POSING_MOTOR_IDS)
        self.set_torque(False)
        self.refresh_servo_calibration_state()
        return True

    def refresh_servo_calibration_state(self) -> Dict[str, Any]:
        """Read live Homing_Offset (0x1F), Min/Max Angle_Limit (0x09..0x0C), and Position from servos."""
        with self._bus_lock:
            if not self.is_connected or self.bus is None:
                return self.get_calibration()
            for m in self.online_ids:
                ofs = self.bus.read_homing_offset(m)
                if ofs is not None:
                    self.servo_offsets[m] = int(ofs)
                lim = self.bus.read_angle_limits(m)
                if lim is not None:
                    self.servo_limits[m] = (int(lim[0]), int(lim[1]))
                pos = self.bus.read_position(m)
                if pos is not None:
                    self.live_positions[m] = max(0, min(4095, int(pos)))

        has_limits = any(
            self.servo_limits.get(m, (0, 4095)) != (0, 4095)
            for m in self.online_ids
        )
        has_offsets = any(self.servo_offsets.get(m, 0) != 0 for m in self.online_ids)

        existing = self.get_calibration()
        entry = _default_calib_entry(self.port)
        entry["homing_offsets"] = {str(m): int(self.servo_offsets.get(m, 0)) for m in POSING_MOTOR_IDS}
        entry["min_12bit"] = {str(m): int(self.servo_limits.get(m, (0, 4095))[0]) for m in POSING_MOTOR_IDS}
        entry["max_12bit"] = {str(m): int(self.servo_limits.get(m, (0, 4095))[1]) for m in POSING_MOTOR_IDS}
        entry["online_ids"] = list(self.online_ids)
        entry["center_calibrated"] = bool(existing.get("center_calibrated") or has_offsets)
        entry["is_calibrated"] = bool(has_limits)
        entry["calibrated_at"] = existing.get("calibrated_at", "")
        if has_limits and not entry["calibrated_at"]:
            entry["calibrated_at"] = datetime.now().isoformat(timespec="seconds")

        self._calib_store.setdefault("ports", {})[self._port_key()] = entry
        self._save_calib_store()
        return entry

    def disconnect(self) -> None:
        self.stop_recording()
        self.stop_playback(release_torque=True)
        self._scanning_minmax = False
        with self._bus_lock:
            if self.bus is not None:
                try:
                    self.bus.set_torque_all(self.online_ids, enable=False)
                except Exception:
                    pass
                try:
                    self.bus.close()
                except Exception:
                    pass
                self.bus = None
        self.torque_enabled = False
        self.port = ""

    def set_torque(self, enable: bool) -> None:
        with self._bus_lock:
            if not self.is_connected or self.bus is None:
                return
            self.bus.set_torque_all(self.online_ids, enable=bool(enable))
            self.torque_enabled = bool(enable)

    def ping_motors(self) -> List[int]:
        with self._bus_lock:
            if not self.is_connected or self.bus is None:
                return []
            return [m for m in POSING_MOTOR_IDS if self.bus.ping(m)]

    def read_live_positions(self) -> Dict[int, int]:
        with self._bus_lock:
            if not self.is_connected or self.bus is None:
                return dict(self.live_positions)
            raw = self.bus.read_positions(self.online_ids)
        for m in self.online_ids:
            val = raw.get(m)
            if val is not None:
                self.live_positions[m] = max(0, min(4095, int(val)))
        return dict(self.live_positions)

    # -----------------------------------------------------------------
    # Isolated EEPROM Servo Calibration + config/posing_calibration.json
    # -----------------------------------------------------------------
    def _load_calib_store(self) -> None:
        if not self.calib_path.exists():
            self._calib_store = {"ports": {}}
            return
        try:
            data = json.loads(self.calib_path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("ports"), dict):
                self._calib_store = data
            else:
                self._calib_store = {"ports": {}}
        except Exception:
            self._calib_store = {"ports": {}}

    def _save_calib_store(self) -> None:
        self.calib_path.parent.mkdir(parents=True, exist_ok=True)
        self.calib_path.write_text(
            json.dumps(self._calib_store, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )

    def get_calibration(self, port: Optional[str] = None) -> Dict[str, Any]:
        key = self._port_key(port)
        ports = self._calib_store.get("ports", {})
        prof = ports.get(key)
        if not isinstance(prof, dict) and key == "default" and ports:
            prof = next(iter(ports.values()), None)
        if not isinstance(prof, dict):
            return _default_calib_entry(self.port)
        merged = _default_calib_entry(prof.get("port", self.port))
        for field in ("homing_offsets", "min_12bit", "max_12bit"):
            if isinstance(prof.get(field), dict):
                merged[field].update(prof[field])
        merged["online_ids"] = list(prof.get("online_ids", POSING_MOTOR_IDS))
        merged["center_calibrated"] = bool(prof.get("center_calibrated", False))
        merged["is_calibrated"] = bool(prof.get("is_calibrated", False))
        merged["calibrated_at"] = str(prof.get("calibrated_at", "") or "")
        return merged

    def calibrate_center_2048(self, target_center: int = 2047) -> Dict[int, Dict[str, int]]:
        """
        Step 1: Inject Homing_Offset (0x1F) into each online servo EEPROM so the
        current physical mid-pose reads ~2047..2048, eliminating 0/4095 wrap-around.
        """
        if not self.is_connected or self.bus is None:
            raise RuntimeError("يرجى توصيل الذراع أولاً قبل المعايرة.")
        self.stop_playback(release_torque=True)
        self.stop_recording()
        self._scanning_minmax = False
        self.set_torque(False)

        results: Dict[int, Dict[str, int]] = {}
        with self._bus_lock:
            for m in self.online_ids:
                res = self.bus.calibrate_servo_center(m, target_center=target_center)
                if res is not None:
                    results[m] = res
                    self.servo_offsets[m] = int(res["offset"])
                    self.servo_limits[m] = (0, 4095)
                    self.live_positions[m] = int(res["pos"])

        entry = _default_calib_entry(self.port)
        entry["homing_offsets"] = {str(m): int(self.servo_offsets.get(m, 0)) for m in POSING_MOTOR_IDS}
        entry["min_12bit"] = {str(m): 0 for m in POSING_MOTOR_IDS}
        entry["max_12bit"] = {str(m): 4095 for m in POSING_MOTOR_IDS}
        entry["online_ids"] = list(self.online_ids)
        entry["center_calibrated"] = bool(results)
        entry["is_calibrated"] = False
        entry["calibrated_at"] = datetime.now().isoformat(timespec="seconds")
        self._calib_store.setdefault("ports", {})[self._port_key()] = entry
        self._save_calib_store()
        return results

    def start_minmax_scan(self) -> None:
        if not self.is_connected or self.bus is None:
            raise RuntimeError("يرجى توصيل الذراع أولاً لبدء مسح الحدود.")
        self.stop_playback(release_torque=True)
        self.stop_recording()
        self.set_torque(False)
        # Temporarily open hardware angle limits so user can move through full physical range
        with self._bus_lock:
            for m in self.online_ids:
                self.bus.write_angle_limits(m, 0, 4095)
                self.servo_limits[m] = (0, 4095)
        pos = self.read_live_positions()
        self._scan_min = {m: int(pos[m]) for m in POSING_MOTOR_IDS}
        self._scan_max = {m: int(pos[m]) for m in POSING_MOTOR_IDS}
        self._scanning_minmax = True

    def update_minmax_scan(self) -> Dict[int, int]:
        pos = self.read_live_positions()
        if self._scanning_minmax:
            for m in self.online_ids:
                self._scan_min[m] = min(self._scan_min[m], pos[m])
                self._scan_max[m] = max(self._scan_max[m], pos[m])
        return pos

    def finish_minmax_scan(self) -> Dict[str, Any]:
        """
        Step 2: Write scanned [Min, Max] directly into each online servo EEPROM for joints
        actually swept (>= 120 ticks). Unmoved joints stay open (0, 4095) so they never lock up.
        """
        self.update_minmax_scan()
        self._scanning_minmax = False

        injected = 0
        skipped_ids: List[int] = []
        with self._bus_lock:
            for m in self.online_ids:
                mn = max(0, min(4095, int(self._scan_min[m])))
                mx = max(0, min(4095, int(self._scan_max[m])))
                if mx < mn:
                    mn, mx = mx, mn
                if (mx - mn) < 120:
                    # Joint was not swept during scan: leave hardware limits open (0..4095)
                    if self.bus:
                        self.bus.write_angle_limits(m, 0, 4095)
                    self.servo_limits[m] = (0, 4095)
                    skipped_ids.append(m)
                    continue
                if self.bus and self.bus.write_angle_limits(m, mn, mx):
                    injected += 1
                self.servo_limits[m] = (mn, mx)

        prev = self.get_calibration()
        entry = _default_calib_entry(self.port)
        entry["homing_offsets"] = {str(m): int(self.servo_offsets.get(m, 0)) for m in POSING_MOTOR_IDS}
        entry["min_12bit"] = {str(m): int(self.servo_limits.get(m, (0, 4095))[0]) for m in POSING_MOTOR_IDS}
        entry["max_12bit"] = {str(m): int(self.servo_limits.get(m, (0, 4095))[1]) for m in POSING_MOTOR_IDS}
        entry["online_ids"] = list(self.online_ids)
        entry["unmoved_open_ids"] = skipped_ids
        entry["center_calibrated"] = bool(prev.get("center_calibrated") or any(self.servo_offsets.get(m, 0) != 0 for m in self.online_ids))
        entry["is_calibrated"] = bool(injected > 0 or entry["center_calibrated"])
        entry["calibrated_at"] = datetime.now().isoformat(timespec="seconds")
        self._calib_store.setdefault("ports", {})[self._port_key()] = entry
        self._save_calib_store()
        return entry

    def reset_servo_calibration(self) -> int:
        """Reset EEPROM Homing_Offset=0 and Min/Max=(0, 4095) across all online servos."""
        if not self.is_connected or self.bus is None:
            raise RuntimeError("يرجى توصيل الذراع أولاً.")
        self.stop_playback(release_torque=True)
        self.stop_recording()
        self._scanning_minmax = False
        self.set_torque(False)

        ok_count = 0
        with self._bus_lock:
            for m in self.online_ids:
                if self.bus.reset_servo_calibration(m):
                    ok_count += 1
                self.servo_offsets[m] = 0
                self.servo_limits[m] = (0, 4095)
        self.read_live_positions()

        entry = _default_calib_entry(self.port)
        entry["online_ids"] = list(self.online_ids)
        self._calib_store.setdefault("ports", {})[self._port_key()] = entry
        self._save_calib_store()
        return ok_count

    # -----------------------------------------------------------------
    # Kinesthetic Motion Recording
    # -----------------------------------------------------------------
    def start_recording(self, sample_hz: float = 30.0) -> None:
        if not self.is_connected:
            raise RuntimeError("يرجى توصيل الذراع أولاً قبل بدء التسجيل.")
        self.stop_playback(release_torque=True)
        self.stop_recording()

        self.set_torque(False)
        self._rec_frames = []
        self._rec_stop.clear()
        self.is_recording = True

        interval_s = 1.0 / max(5.0, min(60.0, float(sample_hz)))

        def _worker():
            t_start = time.perf_counter()
            try:
                while not self._rec_stop.is_set() and self.is_connected:
                    tick0 = time.perf_counter()
                    pos = self.read_live_positions()
                    t_rel = round(tick0 - t_start, 4) if self._rec_frames else 0.0
                    self._rec_frames.append({
                        "t": t_rel,
                        "pos": [int(pos[m]) for m in POSING_MOTOR_IDS],
                    })
                    elapsed = time.perf_counter() - tick0
                    self._rec_stop.wait(max(0.002, interval_s - elapsed))
            except Exception:
                pass
            finally:
                self.is_recording = False

        self._rec_thread = threading.Thread(target=_worker, daemon=True)
        self._rec_thread.start()

    def stop_recording(self) -> List[Dict[str, Any]]:
        self._rec_stop.set()
        if self._rec_thread and self._rec_thread.is_alive():
            self._rec_thread.join(timeout=1.0)
        self._rec_thread = None
        self.is_recording = False
        return list(self._rec_frames)

    def get_recorded_frames(self) -> List[Dict[str, Any]]:
        return list(self._rec_frames)

    # -----------------------------------------------------------------
    # Recordings Storage (config/posing_recordings/*.json)
    # -----------------------------------------------------------------
    def save_recording(
        self,
        name: str,
        frames: Optional[List[Dict[str, Any]]] = None,
    ) -> Path:
        rec_frames = list(self._rec_frames if frames is None else frames)
        if not rec_frames:
            raise ValueError("لا توجد حركات مسجلة للحفظ.")

        slug = _safe_recording_slug(name)
        self.recordings_dir.mkdir(parents=True, exist_ok=True)
        out_path = self.recordings_dir / f"{slug}.json"

        t_end = float(rec_frames[-1]["t"])
        payload = {
            "name": slug,
            "created_at": datetime.now().isoformat(timespec="seconds"),
            "duration_s": round(t_end, 3),
            "frame_count": len(rec_frames),
            "sample_hz": round(len(rec_frames) / t_end, 1) if t_end > 0 else 30.0,
            "calibration_ref": self.get_calibration(),
            "frames": rec_frames,
        }
        out_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return out_path

    def list_recordings(self) -> List[Dict[str, Any]]:
        if not self.recordings_dir.exists():
            return []
        items: List[Dict[str, Any]] = []
        for f in sorted(self.recordings_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                data = json.loads(f.read_text(encoding="utf-8"))
                frames = data.get("frames", [])
                items.append({
                    "name": data.get("name", f.stem),
                    "path": f,
                    "duration_s": float(data.get("duration_s", frames[-1]["t"] if frames else 0.0)),
                    "frame_count": int(data.get("frame_count", len(frames))),
                    "created_at": str(data.get("created_at", "")),
                })
            except Exception:
                continue
        return items

    def load_recording(self, path_or_name: Any) -> Dict[str, Any]:
        p = Path(path_or_name)
        if not p.exists():
            p = self.recordings_dir / f"{_safe_recording_slug(str(path_or_name))}.json"
        return json.loads(p.read_text(encoding="utf-8"))

    def delete_recording(self, path_or_name: Any) -> bool:
        p = Path(path_or_name)
        if not p.exists():
            p = self.recordings_dir / f"{_safe_recording_slug(str(path_or_name))}.json"
        if p.exists():
            p.unlink()
            return True
        return False

    # -----------------------------------------------------------------
    # Soft-Start & Smooth Interpolated Trajectory Playback
    # -----------------------------------------------------------------
    def _ramp_between(
        self,
        start_pose: Dict[int, int],
        goal_pose: Dict[int, int],
        duration_s: float,
        limits: Dict[int, Tuple[int, int]],
        step_hz: float = 50.0,
    ) -> bool:
        """Smoothly ease-in-out from start_pose to goal_pose without snapping."""
        if duration_s <= 0.02 or self.bus is None:
            return not self._play_stop.is_set()
        steps = max(2, int(round(duration_s * step_hz)))
        dt = duration_s / steps
        active_ids = list(self.online_ids)
        for i in range(1, steps + 1):
            if self._play_stop.is_set() or not self.is_connected:
                return False
            alpha = _smoothstep(i / steps)
            targets = {
                m: int(round(start_pose[m] + alpha * (goal_pose[m] - start_pose[m])))
                for m in active_ids
            }
            with self._bus_lock:
                if not self.is_connected or self.bus is None:
                    return False
                self.bus.sync_write_positions(clamp_targets(targets, limits))
            self._play_stop.wait(dt)
        return not self._play_stop.is_set()

    def start_playback(
        self,
        frames: List[Dict[str, Any]],
        speed: float = 1.0,
        loop: bool = False,
        soft_start_s: float = 1.2,
        on_progress: Optional[Callable[[float, float, int], None]] = None,
        on_finished: Optional[Callable[[bool], None]] = None,
        on_error: Optional[Callable[[str], None]] = None,
    ) -> None:
        if not self.is_connected or self.bus is None:
            raise RuntimeError("يرجى توصيل الذراع أولاً قبل التشغيل.")
        if not frames or not all(
            isinstance(f, dict) and isinstance(f.get("pos"), list) and len(f["pos"]) >= len(POSING_MOTOR_IDS)
            for f in frames
        ):
            raise ValueError("بيانات التسجيل غير صالحة أو فارغة.")

        self.stop_recording()
        self.stop_playback(release_torque=False)

        spd = max(0.25, min(3.0, float(speed)))
        norm_frames = normalize_frames(frames)
        total_t = max(0.05, float(norm_frames[-1]["t"]))
        active_ids = list(self.online_ids)
        limits = dict(self.servo_limits)
        first_pose = {m: int(norm_frames[0]["pos"][m - 1]) for m in POSING_MOTOR_IDS}

        self._play_stop.clear()
        self.is_playing = True

        def _worker():
            completed_ok = False
            cycle = 0
            try:
                cur_pose = self.read_live_positions()

                with self._bus_lock:
                    if not self.is_connected or self.bus is None:
                        return
                    for m in active_ids:
                        self.bus.set_profile(m, speed=0, acc=120)
                    init_targets = {m: cur_pose[m] for m in active_ids}
                    # Pre-write current physical pose BEFORE enabling torque to prevent snap
                    self.bus.sync_write_positions(clamp_targets(init_targets, limits))
                    time.sleep(0.015)
                self.set_torque(True)
                time.sleep(0.03)

                if not self._ramp_between(cur_pose, first_pose, soft_start_s, limits):
                    return

                step_dt = 0.02  # 50 Hz smooth sync_write
                while not self._play_stop.is_set() and self.is_connected:
                    cycle += 1
                    t0 = time.perf_counter()
                    while not self._play_stop.is_set() and self.is_connected:
                        elapsed_play = (time.perf_counter() - t0) * spd
                        pose_vec = interpolate_pose(norm_frames, elapsed_play)
                        targets = {m: pose_vec[m - 1] for m in active_ids}
                        with self._bus_lock:
                            if not self.is_connected or self.bus is None:
                                break
                            self.bus.sync_write_positions(clamp_targets(targets, limits))
                        if on_progress:
                            on_progress(min(elapsed_play, total_t), total_t, cycle)
                        if elapsed_play >= total_t:
                            break
                        self._play_stop.wait(step_dt)

                    if not loop or self._play_stop.is_set():
                        completed_ok = not self._play_stop.is_set()
                        break

                    # Smoothly bridge end_pose back to first_pose even if hand didn't return identically
                    end_pose = {m: int(norm_frames[-1]["pos"][m - 1]) for m in active_ids}
                    max_delta = max((abs(end_pose[m] - first_pose[m]) for m in active_ids), default=0)
                    if max_delta > 10:
                        bridge_s = min(0.9, max(0.25, (max_delta / 800.0) / spd))
                        if not self._ramp_between(end_pose, first_pose, bridge_s, limits):
                            break
            except Exception as exc:
                completed_ok = False
                if on_error:
                    on_error(str(exc))
            finally:
                self.is_playing = False
                if on_finished:
                    on_finished(completed_ok)

        self._play_thread = threading.Thread(target=_worker, daemon=True)
        self._play_thread.start()

    def stop_playback(self, release_torque: bool = False) -> None:
        self._play_stop.set()
        if self._play_thread and self._play_thread.is_alive():
            self._play_thread.join(timeout=1.5)
        self._play_thread = None
        self.is_playing = False
        if release_torque and self.is_connected:
            self.set_torque(False)

    def emergency_stop(self) -> None:
        self._scanning_minmax = False
        self.stop_recording()
        self.stop_playback(release_torque=True)
