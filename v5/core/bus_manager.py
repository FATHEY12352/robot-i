"""
High-Speed Serial Bus Manager for Feetech STS3215.
Features thread-safe reentrant locking, retry resilience for Servo 6 dropout prevention,
and optional loopback simulation for automated testing and CI.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Dict, List, Optional, Tuple, Union

try:
    import serial
except ImportError:
    serial = None

from .fast_protocol import (
    BROADCAST_ID,
    PREAMBLE,
    REG_LOCK,
    REG_PRESENT_POS,
    REG_TORQUE_ENABLE,
    build_ping_packet,
    build_read_packet,
    build_sync_write_positions,
    build_write_packet,
    decode_telemetry_chunk,
    parse_response_packet,
)

logger = logging.getLogger("V5.BusManager")


class BusManager:
    """Manages high-speed 1 Mbps UART communication with STS3215 servos."""

    def __init__(self, port: Optional[str] = None, baudrate: int = 1000000, timeout: float = 0.035, simulate: bool = False):
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.simulate = simulate
        self._lock = threading.RLock()
        self._ser: Optional[serial.Serial] = None
        self._rx_buffer = bytearray()

        # Simulated memory table if in simulate mode
        self._sim_servos: Dict[int, Dict[str, Union[int, float]]] = {}
        if simulate:
            for sid in range(1, 7):
                self._sim_servos[sid] = {
                    "position": 2048,
                    "speed": 0,
                    "load": 50,
                    "voltage": 12.1,
                    "temp_c": 36,
                    "current_ma": 140,
                    "status": 0,
                    "torque": 1,
                    "lock": 1,
                }

    def open(self) -> bool:
        """Opens serial port with strict error checking."""
        if self.simulate:
            return True

        if serial is None:
            logger.error("pyserial is not installed.")
            return False

        with self._lock:
            try:
                self.close()
                self._ser = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    timeout=self.timeout,
                    write_timeout=0.05,
                )
                self._ser.reset_input_buffer()
                self._ser.reset_output_buffer()
                self._rx_buffer.clear()
                return True
            except Exception as e:
                logger.error(f"Failed to open port {self.port}: {e}")
                self._ser = None
                return False

    def is_open(self) -> bool:
        if self.simulate:
            return True
        return self._ser is not None and self._ser.is_open

    def close(self):
        with self._lock:
            if self._ser is not None:
                try:
                    self._ser.close()
                except Exception:
                    pass
                self._ser = None
            self._rx_buffer.clear()

    def send_raw(self, data: bytes):
        """Transmits raw bytes over bus with zero-copy buffer flush."""
        if self.simulate:
            return
        with self._lock:
            if not self.is_open():
                raise ConnectionError(f"Serial port {self.port} is closed.")
            self._ser.reset_input_buffer()
            self._ser.write(data)
            self._ser.flush()

    def query(self, req: bytes, expected_id: int, timeout: Optional[float] = None, max_retries: int = 2) -> Optional[bytes]:
        """
        Transmits request and awaits STS3215 response packet with auto-retry.
        Addresses intermittent packet loss (e.g. Servo 6).
        """
        deadline = timeout or self.timeout
        if self.simulate:
            return self._simulated_query(req, expected_id)

        with self._lock:
            for attempt in range(max_retries + 1):
                try:
                    self._ser.reset_input_buffer()
                    self._rx_buffer.clear()
                    self._ser.write(req)
                    self._ser.flush()

                    t0 = time.perf_counter()
                    while time.perf_counter() - t0 < deadline:
                        in_wait = self._ser.in_waiting
                        if in_wait > 0:
                            chunk = self._ser.read(in_wait)
                            self._rx_buffer.extend(chunk)

                            payload, err, remaining = parse_response_packet(bytes(self._rx_buffer), expected_id)
                            if payload is not None:
                                self._rx_buffer = bytearray(remaining)
                                return payload
                        time.sleep(0.001)

                    # Retry on timeout
                    if attempt < max_retries:
                        time.sleep(0.003)
                except Exception as e:
                    logger.debug(f"Query attempt {attempt} failed: {e}")
                    if attempt == max_retries:
                        return None
        return None

    def ping(self, servo_id: int) -> bool:
        """Pings a servo to verify presence."""
        if self.simulate:
            return servo_id in self._sim_servos
        pkt = build_ping_packet(servo_id)
        res = self.query(pkt, servo_id, timeout=0.02, max_retries=1)
        return res is not None

    def scan_bus(self, max_id: int = 15) -> List[int]:
        """Scans bus from ID 1 to max_id, returning responding servo IDs."""
        found: List[int] = []
        with self._lock:
            for sid in range(1, max_id + 1):
                if self.ping(sid):
                    found.append(sid)
        return found

    def read_telemetry(self, servo_id: int) -> Optional[Dict[str, Union[int, float]]]:
        """Reads complete telemetry block (position, speed, load, volt, temp, current)."""
        if self.simulate:
            s = self._sim_servos.get(servo_id)
            if s:
                return dict(s)
            return None

        # Read 15 bytes starting at REG_PRESENT_POS (0x38)
        pkt = build_read_packet(servo_id, REG_PRESENT_POS, 15)
        raw = self.query(pkt, servo_id, timeout=0.035, max_retries=2)
        if raw and len(raw) >= 8:
            return decode_telemetry_chunk(raw)
        return None

    def set_goal_position(self, servo_id: int, position: int):
        """Sets single servo goal position (0..4095)."""
        pos = max(0, min(4095, int(position)))
        if self.simulate:
            if servo_id in self._sim_servos:
                self._sim_servos[servo_id]["position"] = pos
            return

        pkt = build_write_packet(servo_id, 0x2A, [(pos & 0xFF), ((pos >> 8) & 0xFF)])
        self.send_raw(pkt)

    def sync_write_positions(self, positions: Dict[int, int]):
        """Transmits single broadcast Sync-Write packet to move all servos simultaneously."""
        if self.simulate:
            for sid, pos in positions.items():
                if sid in self._sim_servos:
                    self._sim_servos[sid]["position"] = max(0, min(4095, int(pos)))
            return

        pkt = build_sync_write_positions(positions)
        self.send_raw(pkt)

    def set_torque(self, servo_id: int, enable: bool):
        """Enables or disables motor torque."""
        val = 1 if enable else 0
        if self.simulate:
            if servo_id in self._sim_servos:
                self._sim_servos[servo_id]["torque"] = val
            return
        pkt = build_write_packet(servo_id, REG_TORQUE_ENABLE, [val])
        self.send_raw(pkt)

    def _simulated_query(self, req: bytes, expected_id: int) -> Optional[bytes]:
        """Simulates STS response for tests."""
        if expected_id not in self._sim_servos:
            return None
        s = self._sim_servos[expected_id]
        pos = int(s["position"])
        spd = int(s["speed"])
        load = int(s["load"])
        volt = int(s["voltage"] * 10)
        temp = int(s["temp_c"])
        curr = int(s["current_ma"])
        status = int(s["status"])

        # Construct 15-byte payload
        payload = bytearray()
        payload.extend(pos.to_bytes(2, "little"))
        payload.extend(spd.to_bytes(2, "little", signed=True))
        payload.extend(load.to_bytes(2, "little", signed=True))
        payload.append(volt & 0xFF)
        payload.append(temp & 0xFF)
        payload.append(0)  # registered
        payload.append(status & 0xFF)
        payload.append(0)  # mobile
        payload.extend(curr.to_bytes(2, "little", signed=True))
        return bytes(payload)
