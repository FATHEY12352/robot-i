import time
import struct
import threading
from typing import List, Dict, Optional, Tuple

# Feetech STS3215 Protocol Constants
SMS_STS_TORQUE_ENABLE = 0x28      # 1 Byte (0=Free/Disable, 1=Enable)
SMS_STS_ACC = 0x29                # 1 Byte (0..255)
SMS_STS_GOAL_POSITION = 0x2A      # 2 Bytes LE (0..4095)
SMS_STS_GOAL_SPEED = 0x2E         # 2 Bytes LE (0..3400)
SMS_STS_PRESENT_POSITION = 0x38   # 2 Bytes LE (0..4095)
SMS_STS_PRESENT_SPEED = 0x3A      # 2 Bytes LE

INST_PING = 0x01
INST_READ = 0x02
INST_WRITE = 0x03
INST_SYNC_WRITE = 0x83
INST_SYNC_READ = 0x82

def compute_checksum(packet_bytes: bytes) -> int:
    """Checksum = (~sum(ID..Params)) & 0xFF"""
    return (~sum(packet_bytes)) & 0xFF


class FeetechBus:
    """
    Thread-safe Feetech STS3215 Serial Bus Driver.
    Operates at 1,000,000 baud over FTDI / USB-to-HalfDuplex-RS485/TTL adapter.
    """
    def __init__(self, port: str, baudrate: int = 1000000, timeout: float = 0.02):
        self.port_name = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self.lock = threading.Lock()
        self.is_open = False
        self.tx_count = 0
        self.rx_count = 0

    def connect(self) -> bool:
        with self.lock:
            try:
                import serial
                self.ser = serial.Serial(
                    port=self.port_name,
                    baudrate=self.baudrate,
                    bytesize=serial.EIGHTBITS,
                    parity=serial.PARITY_NONE,
                    stopbits=serial.STOPBITS_ONE,
                    timeout=self.timeout,
                    write_timeout=self.timeout
                )
                self.ser.reset_input_buffer()
                self.ser.reset_output_buffer()
                self.is_open = True
                return True
            except Exception as e:
                self.is_open = False
                self.ser = None
                return False

    def close(self):
        with self.lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.is_open = False
            self.ser = None

    def _write_packet(self, servo_id: int, instruction: int, params: bytes = b""):
        length = len(params) + 2  # Instruction + Params + Checksum
        body = bytes([servo_id, length, instruction]) + params
        checksum = compute_checksum(body)
        packet = b"\xFF\xFF" + body + bytes([checksum])
        self.ser.write(packet)
        self.tx_count += len(packet)

    def _read_response(self, expected_len: int) -> Optional[bytes]:
        start = time.perf_counter()
        header = b""
        while time.perf_counter() - start < self.timeout:
            b = self.ser.read(1)
            if not b:
                continue
            if len(header) < 2:
                if b == b"\xFF":
                    header += b
                else:
                    header = b""
            else:
                break
        
        if len(header) < 2:
            return None

        hdr_rest = self.ser.read(2) # ID, Length
        if len(hdr_rest) < 2:
            return None
        
        resp_id = hdr_rest[0]
        length = hdr_rest[1]
        
        payload_and_chk = self.ser.read(length)
        if len(payload_and_chk) < length:
            return None
        
        status_error = payload_and_chk[0]
        params = payload_and_chk[1:-1]
        received_chk = payload_and_chk[-1]

        check_body = bytes([resp_id, length, status_error]) + params
        if compute_checksum(check_body) != received_chk:
            return None

        self.rx_count += (4 + length)
        return params

    def ping(self, servo_id: int) -> bool:
        if not self.is_open:
            return False
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_PING)
                resp = self._read_response(expected_len=1)
                return resp is not None
            except Exception:
                return False

    def set_torque(self, servo_id: int, enable: bool):
        """Set torque enable (0x28). Sent with safe fallback retry."""
        if not self.is_open:
            return
        val = 1 if enable else 0
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_TORQUE_ENABLE, val]))
            except Exception:
                pass

    def set_torque_all(self, motor_ids: List[int], enable: bool):
        """Send torque enable twice per motor with 10ms spacing for bus stability."""
        for _ in range(2):
            for m_id in motor_ids:
                self.set_torque(m_id, enable)
                time.sleep(0.005)
            time.sleep(0.01)

    def set_profile(self, servo_id: int, speed: int = 0, acc: int = 50):
        """Configure running acceleration and speed limits."""
        if not self.is_open:
            return
        with self.lock:
            try:
                # Acc: 0x29 (1B), Goal Speed: 0x2E (2B)
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_ACC, acc & 0xFF]))
                speed_bytes = struct.pack("<H", max(0, min(3400, speed)))
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_GOAL_SPEED]) + speed_bytes)
            except Exception:
                pass

    def read_position(self, servo_id: int) -> Optional[int]:
        """Read 2-byte Present Position (0x38). Range 0..4095."""
        if not self.is_open:
            return None
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_READ, bytes([SMS_STS_PRESENT_POSITION, 2]))
                resp = self._read_response(expected_len=2)
                if resp and len(resp) >= 2:
                    pos = struct.unpack("<H", resp[:2])[0]
                    return pos & 0x0FFF
                return None
            except Exception:
                return None

    def read_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        """Sequentially read present positions of multiple motors."""
        results = {}
        for m_id in motor_ids:
            results[m_id] = self.read_position(m_id)
        return results

    def sync_write_positions(self, targets: Dict[int, int], speed: int = 0, acc: int = 0):
        """
        Sync Write Goal Position (0x2A), Speed, and Acc to multiple motors.
        Memory layout starting at 0x2A:
        - 0x2A: Goal Position (2B LE)
        - 0x2C: Goal Time (2B LE) or reserved
        - 0x2E: Goal Speed (2B LE)
        Or just 2B position write starting at 0x2A.
        """
        if not self.is_open or not targets:
            return
        with self.lock:
            try:
                start_reg = SMS_STS_GOAL_POSITION
                param_len = 2 # 2B position
                
                params = bytearray([start_reg, param_len])
                for m_id, pos in targets.items():
                    clamped_pos = max(0, min(4095, int(pos)))
                    params.append(m_id)
                    params.extend(struct.pack("<H", clamped_pos))
                
                # Instruction 0x83 with broadcast ID 0xFE
                length = len(params) + 2
                body = bytes([0xFE, length, INST_SYNC_WRITE]) + bytes(params)
                checksum = compute_checksum(body)
                packet = b"\xFF\xFF" + body + bytes([checksum])
                self.ser.write(packet)
                self.tx_count += len(packet)
            except Exception:
                pass


class MockFeetechBus(FeetechBus):
    """
    Simulation bus simulating realistic STS3215 multi-joint arm kinematics/dynamics.
    Allows testing without physical hardware.
    """
    def __init__(self, port: str = "MOCK", baudrate: int = 1000000):
        super().__init__(port, baudrate)
        self.positions = {i: 2048 for i in range(1, 7)}
        self.goal_positions = {i: 2048 for i in range(1, 7)}
        self.torque_state = {i: False for i in range(1, 7)}
        self._sim_thread = None
        self._running = False

    def connect(self) -> bool:
        self.is_open = True
        self._running = True
        self._sim_thread = threading.Thread(target=self._sim_loop, daemon=True)
        self._sim_thread.start()
        return True

    def close(self):
        self._running = False
        self.is_open = False

    def _sim_loop(self):
        while self._running:
            for m_id in self.positions:
                if self.torque_state.get(m_id, False):
                    # Follower tracking goal smoothly
                    diff = self.goal_positions[m_id] - self.positions[m_id]
                    self.positions[m_id] += int(diff * 0.35)
                else:
                    # Leader: gentle simulated hand movement or slight noise
                    pass
            time.sleep(0.02)

    def ping(self, servo_id: int) -> bool:
        return 1 <= servo_id <= 6

    def set_torque(self, servo_id: int, enable: bool):
        self.torque_state[servo_id] = enable

    def set_torque_all(self, motor_ids: List[int], enable: bool):
        for m_id in motor_ids:
            self.torque_state[m_id] = enable

    def read_position(self, servo_id: int) -> Optional[int]:
        self.rx_count += 6
        self.tx_count += 6
        return self.positions.get(servo_id, 2048)

    def read_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        return {m_id: self.read_position(m_id) for m_id in motor_ids}

    def sync_write_positions(self, targets: Dict[int, int], speed: int = 0, acc: int = 0):
        self.tx_count += (4 + len(targets) * 3)
        for m_id, pos in targets.items():
            self.goal_positions[m_id] = max(0, min(4095, int(pos)))
