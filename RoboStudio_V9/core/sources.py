from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import math
import threading
import time
import serial
from core.feetech_bus import FeetechBus, MockFeetechBus
from core.theme import STATUS_ERR, STATUS_INFO, STATUS_OK, STATUS_WARN
from core.theme import STATUS_ERR, STATUS_INFO, STATUS_OK, STATUS_WARN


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


class LeaderSource(ABC):
    """
    Pluggable interface for Teleoperation Leader input sources.
    Supports FeetechServoLeader and ESP32EncoderLeader.
    """
    def __init__(self, motor_ids: List[int]):
        self.motor_ids = motor_ids
        self.offsets = {m_id: 0 for m_id in motor_ids}
        self.directions = {m_id: 1 for m_id in motor_ids}

    @abstractmethod
    def connect(self) -> bool:
        pass

    @abstractmethod
    def close(self):
        pass

    @abstractmethod
    def read_raw_positions(self) -> Dict[int, Optional[int]]:
        pass

    def read_processed_positions(self) -> Dict[int, Optional[int]]:
        raw = self.read_raw_positions()
        processed = {}
        for m_id in self.motor_ids:
            val = raw.get(m_id)
            if val is not None:
                diff = (val - 2048) * self.directions.get(m_id, 1)
                final_val = int(2048 + diff - self.offsets.get(m_id, 0))
                processed[m_id] = max(0, min(4095, final_val))
            else:
                processed[m_id] = None
        return processed

    def capture_zero_offsets(self):
        raw = self.read_raw_positions()
        for m_id in self.motor_ids:
            val = raw.get(m_id)
            if val is not None:
                self.offsets[m_id] = val - 2048

    def toggle_direction(self, motor_id: int) -> int:
        new_dir = -1 if self.directions.get(motor_id, 1) == 1 else 1
        self.directions[motor_id] = new_dir
        return new_dir


class FeetechServoLeader(LeaderSource):
    """
    Leader arm using Feetech STS3215 servos with Torque DISABLED (0x28 = 0).
    """
    def __init__(self, port: str, motor_ids: List[int], is_mock: bool = False):
        super().__init__(motor_ids)
        self.port = port
        self.is_mock = is_mock
        if is_mock or port.upper() == "MOCK":
            self.bus = MockFeetechBus(port)
        else:
            self.bus = FeetechBus(port)

    def connect(self) -> bool:
        ok = self.bus.connect()
        if ok:
            self.bus.set_torque_all(self.motor_ids, enable=False)
        return ok

    def close(self):
        self.bus.close()

    def read_raw_positions(self) -> Dict[int, Optional[int]]:
        return self.bus.read_positions(self.motor_ids)


class ESP32EncoderLeader(LeaderSource):
    """
    ESP32-C3 + AS5600 / MT6701 Magnetic Encoder Leader Arm over USB-CDC.
    Parses 'S:s0,s1,s2,s3,s4,s5\\n' or 's0,s1,s2,s3,s4,s5\\n' at 115200 baud
    with rollover tracking and 1€ adaptive filtering.
    """
    def __init__(self, port: str, motor_ids: List[int], baudrate: int = 115200):
        super().__init__(motor_ids)
        self.port = port
        self.baudrate = baudrate
        self.ser: Optional[serial.Serial] = None
        self.is_open = False
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        self.filter_mode = "direct"  # "direct" (Zero-Lag), "fast", "smooth"
        self.filters = {m_id: OneEuroFilter(min_cutoff=8.0, beta=0.5, d_cutoff=2.0) for m_id in motor_ids}
        self._last_raw = {m_id: None for m_id in motor_ids}
        self._accumulated = {m_id: 2048.0 for m_id in motor_ids}
        self.latest_positions: Dict[int, int] = {m_id: 2048 for m_id in motor_ids}
        self.raw_angles: Dict[int, int] = {m_id: -1 for m_id in motor_ids}
        self.continuous_positions: Dict[int, float] = {m_id: 2048.0 for m_id in motor_ids}
        self.min_12bit: Dict[int, int] = {m_id: 0 for m_id in motor_ids}
        self.max_12bit: Dict[int, int] = {m_id: 4095 for m_id in motor_ids}
        self.magnet_status: Dict[int, int] = {m_id: -1 for m_id in motor_ids}
        self.magnet_agc: Dict[int, int] = {m_id: -1 for m_id in motor_ids}
        self.has_diag_stream = False
        self.is_scanning_minmax = False
        self.packet_count = 0

    def connect(self) -> bool:
        try:
            self.ser = serial.Serial(self.port, self.baudrate, timeout=0.05)
            self.ser.reset_input_buffer()
            self.is_open = True
            self._running = True
            self._thread = threading.Thread(target=self._read_loop, daemon=True)
            self._thread.start()
            return True
        except Exception as e:
            print(f"[ESP32Leader] Connection failed on {self.port}: {e}")
            self.ser = None
            self.is_open = False
            return False

    def close(self):
        self._running = False
        self.is_open = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
            self.ser = None

    def set_filter_mode(self, mode: str):
        """Switch live between 'direct' (Zero-Lag), 'fast' (Light 1€), and 'smooth' (Soft 1€)."""
        mode = mode.lower().strip()
        with self._lock:
            self.filter_mode = mode
            if mode == "smooth":
                mc, bt, dc = 3.0, 0.15, 1.5
            else:
                mc, bt, dc = 8.0, 0.5, 2.0
            for m_id in self.motor_ids:
                self.filters[m_id].min_cutoff = mc
                self.filters[m_id].beta = bt
                self.filters[m_id].d_cutoff = dc
                self.filters[m_id].reset(self._accumulated[m_id])

    def _read_loop(self):
        buf = ""
        while self._running and self.ser and self.ser.is_open:
            try:
                waiting = self.ser.in_waiting
                if waiting:
                    chunk = self.ser.read(waiting).decode("ascii", errors="ignore")
                    buf += chunk
                    if len(buf) > 4096:
                        buf = buf[-2048:]
                        nl = buf.find("\n")
                        if nl != -1:
                            buf = buf[nl + 1:]
                    updated = False
                    while "\n" in buf:
                        line, buf = buf.split("\n", 1)
                        if self._parse_line(line.strip()):
                            updated = True
                    if updated:
                        self._commit_latest_output()
                else:
                    time.sleep(0.0005)
            except Exception:
                time.sleep(0.005)

    def _parse_line(self, line: str) -> bool:
        if not line:
            return False
        if line.startswith("M:"):
            self._parse_magnet_diag(line[2:])
            return False
        if line.startswith("S:"):
            line = line[2:]
        parts = line.split(",")
        if len(parts) < len(self.motor_ids):
            return False
        try:
            vals = [int(float(p.strip())) for p in parts[:len(self.motor_ids)]]
        except ValueError:
            return False

        with self._lock:
            for idx, m_id in enumerate(self.motor_ids):
                raw = vals[idx]
                self.raw_angles[m_id] = raw
                if raw < 0 or raw > 4095:
                    continue
                if self._last_raw[m_id] is None:
                    self._last_raw[m_id] = raw
                    self._accumulated[m_id] = float(raw)
                else:
                    diff = raw - self._last_raw[m_id]
                    if diff > 2048:
                        diff -= 4096
                    elif diff < -2048:
                        diff += 4096
                    self._accumulated[m_id] += diff
                    self._last_raw[m_id] = raw
            self.packet_count += 1
        return True

    def _commit_latest_output(self):
        now = time.perf_counter()
        with self._lock:
            mode = self.filter_mode
            for m_id in self.motor_ids:
                acc = self._accumulated[m_id]
                if mode == "direct":
                    filtered = acc
                else:
                    filtered = self.filters[m_id].filter(acc, now)
                pos_int = int(round(filtered))
                self.continuous_positions[m_id] = filtered
                self.latest_positions[m_id] = max(0, min(4095, pos_int))

                if self.is_scanning_minmax:
                    if pos_int < self.min_12bit[m_id]:
                        self.min_12bit[m_id] = pos_int
                    if pos_int > self.max_12bit[m_id]:
                        self.max_12bit[m_id] = pos_int

    def _parse_magnet_diag(self, payload: str):
        """Parse 'st0:agc0,st1:agc1,...' from AS5600 STATUS (0x0B) & AGC (0x1A)."""
        parts = payload.split(",")
        if len(parts) < len(self.motor_ids):
            return
        with self._lock:
            self.has_diag_stream = True
            for idx, m_id in enumerate(self.motor_ids):
                item = parts[idx].strip()
                if ":" in item:
                    try:
                        st_s, agc_s = item.split(":", 1)
                        self.magnet_status[m_id] = int(st_s)
                        self.magnet_agc[m_id] = int(agc_s)
                    except ValueError:
                        pass

    def get_magnet_health(self, m_id: int) -> tuple:
        """
        Return (arabic_label, hex_color, status_byte, agc_val, raw_angle) for Encoder m_id.
        AS5600 STATUS (0x0B): Bit5(0x20)=MD, Bit4(0x10)=ML(Too Weak), Bit3(0x08)=MH(Too Strong)
        """
        with self._lock:
            raw = self.raw_angles.get(m_id, -1)
            st = self.magnet_status.get(m_id, -1)
            agc = self.magnet_agc.get(m_id, -1)
            has_diag = self.has_diag_stream

        if raw < 0:
            return ("غير متصل / مفيش مغناطيس", STATUS_ERR, st, agc, raw)

        if not has_diag or st < 0:
            return ("متصل (حدّث الفيرموير للتشخيص)", STATUS_INFO, st, agc, raw)

        md = (st & 0x20) != 0
        ml = (st & 0x10) != 0
        mh = (st & 0x08) != 0

        if not md:
            return ("غير متصل / مفيش مغناطيس", STATUS_ERR, st, agc, raw)
        if mh or (0 <= agc < 35):
            return ("قريب زيادة", STATUS_WARN, st, agc, raw)
        if ml:
            return ("بعيد جداً", STATUS_ERR, st, agc, raw)
        if agc > 210:
            return ("محتاج يتقرب شوية", STATUS_WARN, st, agc, raw)
        return ("ممتازة (مظبوط)", STATUS_OK, st, agc, raw)

    def start_minmax_scan(self):
        """بدء مسح البداية والنهاية (12-bit Min/Max) من الموضع الحالي."""
        with self._lock:
            for m_id in self.motor_ids:
                cur = int(round(self.continuous_positions.get(m_id, 2048.0)))
                self.min_12bit[m_id] = cur
                self.max_12bit[m_id] = cur
            self.is_scanning_minmax = True

    def stop_minmax_scan(self):
        """إيقاف مسح البداية والنهاية وتثبيت النطاق الـ 12-بت."""
        with self._lock:
            self.is_scanning_minmax = False

    def read_continuous_positions(self) -> Dict[int, float]:
        with self._lock:
            return dict(self.continuous_positions)

    def read_raw_positions(self) -> Dict[int, Optional[int]]:
        with self._lock:
            return dict(self.latest_positions)
