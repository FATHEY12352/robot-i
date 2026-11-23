"""
Contactless AS5600 Magnetic Encoder Leader Engine (incoder arm).
Integrates ESP32-C3 SuperMini + I2C MUX telemetry with 1€ adaptive filtering
and 12-bit continuous angle tracking.
"""

from __future__ import annotations

import logging
import math
import os
import threading
import time
from typing import Callable, Dict, List, Optional, Tuple, Union

try:
    import serial
except ImportError:
    serial = None

logger = logging.getLogger("V5.EncoderLeader")

NUM_JOINTS = 6
ADC_MAX = 4095
MIN_LIMIT = 50
MAX_LIMIT = 4045


class OneEuroFilter:
    """1€ Adaptive Low-Pass Filter for jitter-free 12-bit magnetic tracking."""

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

    def reset(self, val: Optional[float] = None):
        self.x_prev = float(val) if val is not None else None
        self.dx_prev = 0.0
        self.t_prev = time.perf_counter()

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


class ContinuousAngleTracker:
    """Tracks continuous angle across 0..4095 rollover for multi-turn tracking."""

    def __init__(self, n_joints: int = 6):
        self.n = n_joints
        self.last_raw: List[Optional[int]] = [None] * n_joints
        self.accumulated: List[float] = [0.0] * n_joints
        self.zero_offsets: List[float] = [0.0] * n_joints

    def update(self, raw_vals: List[int]) -> List[float]:
        for i in range(min(self.n, len(raw_vals))):
            r = raw_vals[i]
            if r is None or r < 0:
                continue
            r = int(r)
            if self.last_raw[i] is None:
                self.last_raw[i] = r
                self.accumulated[i] = float(r)
            else:
                diff = r - self.last_raw[i]
                if diff > 2048:
                    diff -= 4096
                elif diff < -2048:
                    diff += 4096
                self.accumulated[i] += diff
                self.last_raw[i] = r
        return list(self.accumulated)

    def set_zero(self, index: int, val: Optional[float] = None):
        if val is None:
            val = self.accumulated[index]
        self.zero_offsets[index] = float(val)

    def get_relative(self) -> List[float]:
        return [self.accumulated[i] - self.zero_offsets[i] for i in range(self.n)]


class EncoderLeaderStreamer:
    """
    High-frequency background reader for ESP32-C3 SuperMini + AS5600 stream.
    Parses 'S:s0,s1,s2,s3,s4,s5\n' at ~100 Hz with filtering and mapping.
    """

    def __init__(self, port: Optional[str] = None, baudrate: int = 115200, simulate: bool = False):
        self.port = port
        self.baudrate = baudrate
        self.simulate = simulate
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()
        self._ser: Optional[serial.Serial] = None

        self.filters = [OneEuroFilter(min_cutoff=1.8, beta=0.08) for _ in range(NUM_JOINTS)]
        self.tracker = ContinuousAngleTracker(NUM_JOINTS)

        # Current state
        self.latest_raw: List[int] = [2048] * NUM_JOINTS
        self.latest_filtered: List[float] = [2048.0] * NUM_JOINTS
        self.latest_follower_targets: List[int] = [2048] * NUM_JOINTS
        self.packet_count: int = 0
        self.last_packet_time: float = 0.0

        # Mapping configuration: joint signs & zero calibration
        self.joint_signs: List[int] = [1, 1, 1, 1, 1, 1]
        self.joint_zero_pts: List[int] = [2048, 2048, 2048, 2048, 2048, 2048]

    def start(self) -> bool:
        """Starts background streaming thread."""
        if self._running:
            return True

        if not self.simulate:
            if serial is None:
                logger.error("pyserial is not installed.")
                return False
            try:
                self._ser = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=0.05,
                )
                self._ser.reset_input_buffer()
            except Exception as e:
                logger.error(f"Cannot open encoder leader port {self.port}: {e}")
                self._ser = None
                return False

        self._running = True
        self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="EncoderLeaderStreamer")
        self._thread.start()
        logger.info(f"Encoder leader streamer started on {self.port} (sim={self.simulate})")
        return True

    def stop(self):
        """Stops background streaming thread."""
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        self._thread = None

        if self._ser:
            try:
                self._ser.close()
            except Exception:
                pass
            self._ser = None

    def is_alive(self) -> bool:
        return self._running and (self.simulate or (self._ser is not None and self._ser.is_open))

    def get_positions(self) -> Dict[str, Any]:
        """Returns snapshot of current filtered positions and mapped targets."""
        with self._lock:
            return {
                "raw": list(self.latest_raw),
                "filtered": [round(v, 1) for v in self.latest_filtered],
                "follower_targets": list(self.latest_follower_targets),
                "packet_count": self.packet_count,
                "is_receiving": (time.perf_counter() - self.last_packet_time) < 0.25,
            }

    def _worker_loop(self):
        line_buf = bytearray()
        while self._running:
            if self.simulate:
                time.sleep(0.01)  # 100 Hz
                sim_raw = [
                    int(2048 + 500 * math.sin(time.perf_counter() * 2.0 + i))
                    for i in range(NUM_JOINTS)
                ]
                self._process_packet(sim_raw)
                continue

            try:
                if self._ser and self._ser.in_waiting:
                    chunk = self._ser.read(self._ser.in_waiting)
                    line_buf.extend(chunk)

                    while b"\n" in line_buf:
                        line_bytes, _, remaining = line_buf.partition(b"\n")
                        line_buf = bytearray(remaining)
                        line_str = line_bytes.decode("utf-8", errors="ignore").strip()

                        if line_str.startswith("S:"):
                            parts = line_str[2:].split(",")
                            if len(parts) == NUM_JOINTS:
                                try:
                                    raw_vals = [int(p.strip()) for p in parts]
                                    self._process_packet(raw_vals)
                                except ValueError:
                                    pass
                else:
                    time.sleep(0.002)
            except Exception as e:
                logger.debug(f"Encoder streamer loop error: {e}")
                time.sleep(0.01)

    def _process_packet(self, raw_vals: List[int]):
        t_now = time.perf_counter()
        filtered = []
        targets = []

        for i in range(NUM_JOINTS):
            r = raw_vals[i]
            if r < 0:
                # Sensor error, fallback to last known
                f = self.latest_filtered[i]
            else:
                f = self.filters[i].filter(r, t=t_now)
            filtered.append(f)

            # Map to follower joint with sign and zero point
            delta = (f - self.joint_zero_pts[i]) * self.joint_signs[i]
            target_pos = int(2048 + delta)
            clamped = max(MIN_LIMIT, min(MAX_LIMIT, target_pos))
            targets.append(clamped)

        with self._lock:
            self.latest_raw = raw_vals
            self.latest_filtered = filtered
            self.latest_follower_targets = targets
            self.packet_count += 1
            self.last_packet_time = t_now
            self.tracker.update(raw_vals)
