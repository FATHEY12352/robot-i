import logging
import math
import sys
import threading
import time
from typing import Any, Optional

import serial
from lerobot.motors.motors_bus import MotorCalibration
from lerobot.teleoperators.teleoperator import Teleoperator
from lerobot.utils.decorators import check_if_already_connected, check_if_not_connected
from lerobot.utils.utils import enter_pressed, move_cursor_up

from .config_esp32_as5600_leader import ESP32AS5600LeaderConfig

logger = logging.getLogger(__name__)

MOTOR_NAMES = [
    "shoulder_pan",
    "shoulder_lift",
    "elbow_flex",
    "wrist_flex",
    "wrist_roll",
    "gripper",
]


class OneEuroFilter:
    """1€ Adaptive Low-Pass Filter for jitter-free 12-bit magnetic encoder tracking."""

    def __init__(self, min_cutoff: float = 1.8, beta: float = 0.08, d_cutoff: float = 1.0):
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.x_prev: Optional[float] = None
        self.dx_prev: float = 0.0
        self.t_prev: Optional[float] = None

    @staticmethod
    def _alpha(cutoff: float, dt: float) -> float:
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def filter(self, x: float, t: Optional[float] = None) -> float:
        if t is None:
            t = time.perf_counter()
        x = float(x)
        if self.x_prev is None:
            self.x_prev = x
            self.t_prev = t
            return x
        dt = max(1e-4, t - self.t_prev)
        self.t_prev = t
        dx = (x - self.x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self.dx_prev
        self.dx_prev = dx_hat
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self.x_prev
        self.x_prev = x_hat
        return x_hat


class ESP32AS5600Leader(Teleoperator):
    """
    LeRobot Teleoperator for ESP32-C3 + 6x AS5600 Magnetic Encoders over USB-CDC (115200 baud).
    Parses 'S:s0,s1,s2,s3,s4,s5\\n' (~100 Hz) and 'M:st0:agc0,...\\n' (~10 Hz).
    Works seamlessly with lerobot-calibrate, lerobot-teleoperate, and lerobot-record.
    """

    config_class = ESP32AS5600LeaderConfig
    name = "esp32_as5600_leader"

    def __init__(self, config: ESP32AS5600LeaderConfig):
        super().__init__(config)
        self.config = config
        self._ser: Optional[serial.Serial] = None
        self._connected = False
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self._filters = {
            m: OneEuroFilter(
                min_cutoff=config.filter_min_cutoff,
                beta=config.filter_beta,
                d_cutoff=config.filter_d_cutoff,
            )
            for m in MOTOR_NAMES
        }
        self._last_raw: dict[str, Optional[int]] = {m: None for m in MOTOR_NAMES}
        self._accumulated: dict[str, float] = {m: 2048.0 for m in MOTOR_NAMES}
        self._continuous: dict[str, float] = {m: 2048.0 for m in MOTOR_NAMES}
        self._raw_12bit: dict[str, int] = {m: 2048 for m in MOTOR_NAMES}
        self._packet_count = 0

    @property
    def action_features(self) -> dict[str, type]:
        return {f"{motor}.pos": float for motor in MOTOR_NAMES}

    @property
    def feedback_features(self) -> dict[str, type]:
        return self.action_features

    @property
    def is_connected(self) -> bool:
        return self._connected

    @property
    def is_calibrated(self) -> bool:
        return len(self.calibration) == len(MOTOR_NAMES)

    @check_if_already_connected
    def connect(self, calibrate: bool = True) -> None:
        try:
            self._ser = serial.Serial(self.config.port, self.config.baudrate, timeout=0.01)
            self._ser.reset_input_buffer()
        except Exception as e:
            raise ConnectionError(
                f"Failed to open ESP32 AS5600 Leader on {self.config.port} @ {self.config.baudrate} baud: {e}"
            ) from e

        self._connected = True
        self._running = True
        self._thread = threading.Thread(target=self._read_loop, daemon=True, name="ESP32LeaderReader")
        self._thread.start()

        # Wait up to 1.5s for first valid angle packet from ESP32
        t0 = time.perf_counter()
        while self._packet_count == 0 and (time.perf_counter() - t0) < 1.5:
            time.sleep(0.02)

        if self._packet_count == 0:
            logger.warning(f"Connected to {self.config.port}, waiting for S:s0..s5 stream...")

        if not self.is_calibrated and calibrate:
            logger.info("No calibration file found for ESP32 AS5600 Leader. Starting interactive calibration...")
            self.calibrate()

        self.configure()
        logger.info(f"{self} connected on {self.config.port} ({self.config.baudrate} baud).")

    def _read_loop(self) -> None:
        buf = ""
        while self._running and self._ser and self._ser.is_open:
            try:
                waiting = self._ser.in_waiting
                if waiting:
                    chunk = self._ser.read(waiting).decode("ascii", errors="ignore")
                    buf += chunk
                    # Cap stale buffer to avoid backlog lag if host stalled
                    if len(buf) > 4096:
                        buf = buf[-2048:]
                        nl = buf.find("\n")
                        if nl != -1:
                            buf = buf[nl + 1 :]
                    updated = False
                    while "\n" in buf:
                        line, buf = buf.split("\n", 1)
                        if self._parse_line_unwrap(line.strip()):
                            updated = True
                    # Apply filter ONCE per serial burst on the latest packet (prevents burst dt collapse!)
                    if updated:
                        self._commit_latest_output()
                else:
                    time.sleep(0.0005)
            except Exception:
                time.sleep(0.005)

    def _parse_line_unwrap(self, line: str) -> bool:
        if not line or line.startswith("M:"):
            return False
        if line.startswith("S:"):
            line = line[2:]
        parts = line.split(",")
        if len(parts) < len(MOTOR_NAMES):
            return False
        try:
            vals = [int(float(p.strip())) for p in parts[: len(MOTOR_NAMES)]]
        except ValueError:
            return False

        with self._lock:
            for idx, m_name in enumerate(MOTOR_NAMES):
                raw = vals[idx]
                if raw < 0 or raw > 4095:
                    continue
                self._raw_12bit[m_name] = raw
                if self._last_raw[m_name] is None:
                    self._last_raw[m_name] = raw
                    # Align initial turn (k * 4096) with calibrated midpoint so cross-zero calibration never jumps by 4096
                    cal = self.calibration.get(m_name)
                    if cal is not None:
                        mid = 2047.0 - float(cal.homing_offset)
                        k = round((mid - float(raw)) / 4096.0)
                        self._accumulated[m_name] = float(raw) + (k * 4096.0)
                    else:
                        self._accumulated[m_name] = float(raw)
                else:
                    diff = raw - self._last_raw[m_name]
                    if diff > 2048:
                        diff -= 4096
                    elif diff < -2048:
                        diff += 4096
                    self._accumulated[m_name] += diff
                    self._last_raw[m_name] = raw
            self._packet_count += 1
        return True

    def _commit_latest_output(self) -> None:
        now = time.perf_counter()
        use_filter = bool(getattr(self.config, "filter_enabled", False))
        with self._lock:
            for m_name in MOTOR_NAMES:
                acc = self._accumulated[m_name]
                if use_filter:
                    self._continuous[m_name] = self._filters[m_name].filter(acc, now)
                else:
                    self._continuous[m_name] = acc

    def get_continuous_positions(self) -> dict[str, int]:
        with self._lock:
            return {m: int(round(self._continuous[m])) for m in MOTOR_NAMES}

    def calibrate(self) -> None:
        if self.calibration:
            user_input = input(
                f"Press ENTER to use existing calibration file for '{self.id}' ({self.calibration_fpath}), "
                f"or type 'c' and press ENTER to run new ESP32 AS5600 calibration: "
            )
            if user_input.strip().lower() != "c":
                return

        print("\n" + "=" * 72)
        print(f"  ESP32-C3 + AS5600 Magnetic Encoder Leader Calibration ({self.config.port})")
        print("=" * 72)
        input("\n[Step 1/2] Place the ESP32 Leader arm in the MIDDLE of its range of motion and press ENTER...")

        # Reset accumulated turns to raw [0..4095] RIGHT AFTER Step 1 ENTER so homing_offset is never shifted by a prior 4096 wrap
        with self._lock:
            for m_name in MOTOR_NAMES:
                raw_v = self._raw_12bit.get(m_name, 2048)
                self._last_raw[m_name] = raw_v
                self._accumulated[m_name] = float(raw_v)
                self._continuous[m_name] = float(raw_v)
                self._filters[m_name].x_prev = float(raw_v)

        mid_positions = self.get_continuous_positions()

        print(
            "\n[Step 2/2] Move ALL 6 joints (including Gripper) through their FULL range of motion (Min to Max).\n"
            "Recording live 12-bit unwrapped encoder positions. Press ENTER when done...\n"
        )

        mins = mid_positions.copy()
        maxes = mid_positions.copy()

        user_pressed_enter = False
        while not user_pressed_enter:
            pos = self.get_continuous_positions()
            for m in MOTOR_NAMES:
                if pos[m] < mins[m]:
                    mins[m] = pos[m]
                if pos[m] > maxes[m]:
                    maxes[m] = pos[m]

            print("-------------------------------------------------------")
            print(f"{'JOINT NAME':<15} | {'MIN':>7} | {'CURRENT':>7} | {'MAX':>7}")
            for m in MOTOR_NAMES:
                print(f"{m:<15} | {mins[m]:>7} | {pos[m]:>7} | {maxes[m]:>7}")

            if enter_pressed():
                user_pressed_enter = True
            if not user_pressed_enter:
                move_cursor_up(len(MOTOR_NAMES) + 2)
                time.sleep(0.03)

        self.calibration = {}
        for idx, m in enumerate(MOTOR_NAMES, start=1):
            r_min = int(mins[m])
            r_max = int(maxes[m])
            # Ensure non-zero span so normalization never divides by zero
            if abs(r_max - r_min) < 40:
                r_min = int(mid_positions[m]) - 1024
                r_max = int(mid_positions[m]) + 1024

            d_sign = self.config.directions.get(m, 1)
            drive_mode = 1 if d_sign < 0 else 0
            homing_offset = 2047 - int(mid_positions[m])

            self.calibration[m] = MotorCalibration(
                id=idx,
                drive_mode=drive_mode,
                homing_offset=homing_offset,
                range_min=r_min,
                range_max=r_max,
            )

        self._save_calibration()
        print(f"\n[OK] ESP32 AS5600 Leader calibration saved to: {self.calibration_fpath}")

    def configure(self) -> None:
        pass

    @check_if_not_connected
    def get_action(self) -> dict[str, float]:
        pos_map = self.get_continuous_positions()
        actions: dict[str, float] = {}

        for m in MOTOR_NAMES:
            val = float(pos_map[m])
            cal = self.calibration.get(m)
            if cal is not None:
                r_min = float(cal.range_min)
                r_max = float(cal.range_max)
                span = max(1.0, r_max - r_min)
                invert = cal.drive_mode == 1
                mid = 2047.0 - float(cal.homing_offset)
            else:
                r_min, r_max, span = 0.0, 4095.0, 4095.0
                invert = self.config.directions.get(m, 1) < 0
                mid = 2048.0

            if m == "gripper":
                bounded = min(r_max, max(r_min, val))
                norm = ((bounded - r_min) / span) * 100.0
                actions[f"{m}.pos"] = (100.0 - norm) if invert else norm
            elif self.config.use_degrees:
                deg = ((val - mid) * 360.0) / 4095.0
                deg = -deg if invert else deg
                # Clamp to [-179.5, +179.5] so Follower Feetech STS3215 target stays safely inside [0..4095]
                actions[f"{m}.pos"] = max(-179.5, min(179.5, deg))
            else:
                bounded = min(r_max, max(r_min, val))
                norm = (((bounded - r_min) / span) * 200.0) - 100.0
                actions[f"{m}.pos"] = -norm if invert else norm

        return actions

    @check_if_not_connected
    def send_feedback(self, feedback: dict[str, Any]) -> None:
        pass

    @check_if_not_connected
    def disconnect(self) -> None:
        self._running = False
        self._connected = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        if self._ser:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None
        logger.info(f"{self} disconnected.")
