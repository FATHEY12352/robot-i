import math
import struct
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional

# Feetech STS3215 Protocol Constants
SMS_STS_TORQUE_ENABLE = 0x28      # 1 Byte (0=Disable, 1=Enable)
SMS_STS_MIN_ANGLE_LIMIT = 0x09    # 2 Bytes LE (0..4095) in EEPROM
SMS_STS_MAX_ANGLE_LIMIT = 0x0B    # 2 Bytes LE (0..4095) in EEPROM
SMS_STS_PHASE = 0x12              # 1 Byte (bit 4 controls multi-turn position overflow)
SMS_STS_HOMING_OFFSET = 0x1F      # 2 Bytes LE (sign-magnitude bit 11 = 0x0800, range -2047..+2047)
SMS_STS_LOCK = 0x37               # 1 Byte (0=Unlocked, 1=Locked EEPROM)
SMS_STS_ACC = 0x29                # 1 Byte (0..255)
SMS_STS_GOAL_POSITION = 0x2A      # 2 Bytes LE (0..4095)
SMS_STS_GOAL_SPEED = 0x2E         # 2 Bytes LE (0..3400)
SMS_STS_PRESENT_POSITION = 0x38   # 2 Bytes LE (0..4095)
SMS_STS_PRESENT_LOAD = 0x3A       # 2 Bytes LE (Signed 10-bit: bit 10=dir, bits 0..9=0..1000)
SMS_STS_PRESENT_VOLTAGE = 0x3E    # 1 Byte (0.1V units)
SMS_STS_PRESENT_TEMP = 0x3F       # 1 Byte (°C)
SMS_STS_PRESENT_CURRENT = 0x45    # 2 Bytes LE (mA, 6.5mA/unit or raw mA depending on FW)

INST_PING = 0x01
INST_READ = 0x02
INST_WRITE = 0x03
INST_SYNC_WRITE = 0x83


def compute_checksum(packet_bytes: bytes) -> int:
    """Checksum = (~sum(ID..Params)) & 0xFF"""
    return (~sum(packet_bytes)) & 0xFF


def decode_signed_10bit(raw_val: int) -> float:
    """Decode signed 10-bit Feetech register (bit 10 is sign, bits 0..9 magnitude 0..1000 -> -100.0..+100.0%)."""
    mag = raw_val & 0x03FF
    pct = min(100.0, (mag / 1000.0) * 100.0)
    if raw_val & 0x0400:
        return -pct
    return pct


def encode_signed_position(pos: int) -> int:
    """Encode signed multi-turn position (-30000..+30000) using STS3215 bit-15 sign-magnitude."""
    clamped = max(-30000, min(30000, int(round(pos))))
    return (0x8000 | (-clamped)) if clamped < 0 else clamped


def decode_signed_position(raw_val: int) -> int:
    """Decode STS3215 16-bit sign-magnitude position (bit 15 = negative sign)."""
    mag = raw_val & 0x7FFF
    return -mag if (raw_val & 0x8000) else mag


def encode_homing_offset(offset: int) -> int:
    """Encode STS3215 Homing_Offset (-2047..+2047) using bit-11 (0x0800) sign-magnitude."""
    clamped = max(-2047, min(2047, int(round(offset))))
    return (0x0800 | (-clamped)) if clamped < 0 else clamped


def decode_homing_offset(raw_val: int) -> int:
    """Decode STS3215 16-bit Homing_Offset (bit 11 = negative sign)."""
    mag = raw_val & 0x07FF
    return -mag if (raw_val & 0x0800) else mag


@dataclass
class MotorTelemetry:
    motor_id: int
    online: bool = False
    position: int = 2048          # 0..4095
    angle_deg: float = 180.0      # 0..360 deg
    load_pct: float = 0.0         # -100.0..+100.0 %
    current_ma: float = 0.0       # mA
    voltage_v: float = 0.0        # V
    temperature_c: int = 0        # °C
    timestamp: float = 0.0


class FeetechBus:
    """
    Thread-safe Feetech STS3215 Serial Bus Driver (1,000,000 baud).
    Supports real-time Sync Write (0x83) and background telemetry polling (~20 Hz).
    """
    def __init__(self, port: str, baudrate: int = 1000000, timeout: float = 0.015):
        self.port_name = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
        self.lock = threading.Lock()
        self.is_open = False
        self.tx_count = 0
        self.rx_count = 0

        self.telemetry: Dict[int, MotorTelemetry] = {i: MotorTelemetry(motor_id=i) for i in range(1, 7)}
        self._poll_thread: Optional[threading.Thread] = None
        self._poll_running = False
        self._poll_paused = False
        self._poll_ids: List[int] = []
        self._poll_hz: float = 20.0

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
            except Exception:
                self.is_open = False
                self.ser = None
                return False

    def close(self):
        self.stop_telemetry_polling()
        with self.lock:
            if self.ser and self.ser.is_open:
                try:
                    self.ser.close()
                except Exception:
                    pass
            self.is_open = False
            self.ser = None

    def _write_packet(self, servo_id: int, instruction: int, params: bytes = b""):
        length = len(params) + 2
        body = bytes([servo_id, length, instruction]) + params
        checksum = compute_checksum(body)
        packet = b"\xFF\xFF" + body + bytes([checksum])
        self.ser.write(packet)
        self.tx_count += len(packet)

    def _read_response(self) -> Optional[bytes]:
        start = time.perf_counter()
        ff_count = 0
        while time.perf_counter() - start < self.timeout:
            b = self.ser.read(1)
            if not b:
                continue
            if b == b"\xFF":
                ff_count += 1
                if ff_count >= 2:
                    break
            else:
                ff_count = 0

        if ff_count < 2:
            return None

        hdr_rest = self.ser.read(2)  # ID, Length
        if len(hdr_rest) < 2:
            return None

        resp_id, length = hdr_rest[0], hdr_rest[1]
        if length < 2:
            return None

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
        for attempt in range(2):
            with self.lock:
                try:
                    self.ser.reset_input_buffer()
                    self._write_packet(servo_id, INST_PING)
                    resp = self._read_response()
                    if resp is not None:
                        self.telemetry[servo_id].online = True
                        return True
                except Exception:
                    pass
            if attempt == 0:
                time.sleep(0.005)
        self.telemetry[servo_id].online = False
        return False

    def set_torque(self, servo_id: int, enable: bool):
        if not self.is_open:
            return
        val = 1 if enable else 0
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_TORQUE_ENABLE, val]))
                self._read_response()
            except Exception:
                pass

    def set_torque_all(self, motor_ids: List[int], enable: bool):
        """Send Torque Enable (0x28) twice per motor with clean half-duplex spacing."""
        for _ in range(2):
            for m_id in motor_ids:
                self.set_torque(m_id, enable)
                time.sleep(0.004)

    def set_torque_limit(self, servo_id: int, limit_0_1000: int = 350) -> bool:
        """Cap RAM Torque_Limit (0x30, 0..1000) so the gripper holds cubes gently without snapping jaws."""
        if not self.is_open:
            return False
        lim = max(50, min(1000, int(limit_0_1000)))
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([0x30]) + struct.pack("<H", lim))
                self._read_response()
                return True
            except Exception:
                return False

    def set_profile(self, servo_id: int, speed: int = 0, acc: int = 254):
        """ضبط تسارع وسرعة الموتور (0x29 Acc, 0x2E Speed) مع انتظار رد نصف-مزدوج لمنع تصادم الحزم."""
        if not self.is_open:
            return
        with self.lock:
            try:
                # 1. مسجل التسارع: SMS_STS_ACC = 0x29 (1 Byte)
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_ACC, acc & 0xFF]))
                self._read_response()
                # 2. مسجل السرعة: SMS_STS_GOAL_SPEED = 0x2E (2 Bytes LE)
                spd = max(0, min(3400, int(speed)))
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_GOAL_SPEED]) + struct.pack("<H", spd))
                self._read_response()
            except Exception:
                pass

    def _write_eeprom_register(self, servo_id: int, start_addr: int, payload: bytes) -> bool:
        """Disable torque, unlock EEPROM (0x37=0), write register bytes, and re-lock EEPROM (0x37=1)."""
        if not self.is_open:
            return False
        with self.lock:
            try:
                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_TORQUE_ENABLE, 0]))
                self._read_response()
                time.sleep(0.012)

                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_LOCK, 0]))
                self._read_response()
                time.sleep(0.015)

                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([start_addr]) + payload)
                self._read_response()
                time.sleep(0.035)

                self.ser.reset_input_buffer()
                self._write_packet(servo_id, INST_WRITE, bytes([SMS_STS_LOCK, 1]))
                self._read_response()
                time.sleep(0.020)
                return True
            except Exception:
                return False

    def write_angle_limits(self, servo_id: int, min_pos: int, max_pos: int) -> bool:
        """
        فك قفل الـ EEPROM وكتابة الحد الأدنى والأقصى (0x09..0x0C) في ذاكرة الموتور الداخلية ثم إعادة القفل والتحقق.
        """
        mn = max(0, min(4095, int(min_pos)))
        mx = max(0, min(4095, int(max_pos)))
        if mx < mn:
            mn, mx = mx, mn
        ok = self._write_eeprom_register(servo_id, SMS_STS_MIN_ANGLE_LIMIT, struct.pack("<HH", mn, mx))
        if not ok:
            return False
        rb = self.read_angle_limits(servo_id)
        return rb == (mn, mx) if rb is not None else True

    def read_homing_offset(self, servo_id: int) -> Optional[int]:
        data = self.read_registers(servo_id, SMS_STS_HOMING_OFFSET, 2)
        if data and len(data) == 2:
            return decode_homing_offset(struct.unpack("<H", data)[0])
        return None

    def write_homing_offset(self, servo_id: int, offset: int) -> bool:
        clamped = max(-2047, min(2047, int(round(offset))))
        encoded = encode_homing_offset(clamped)
        ok = self._write_eeprom_register(servo_id, SMS_STS_HOMING_OFFSET, struct.pack("<H", encoded))
        if not ok:
            return False
        rb = self.read_homing_offset(servo_id)
        return rb == clamped if rb is not None else True

    def reset_servo_calibration(self, servo_id: int) -> bool:
        """Reset EEPROM Homing_Offset=0, Min/Max=(0, 4095), and clear STS3215 multi-turn Phase bit 4."""
        if not self.is_open:
            return False
        ph = self.read_registers(servo_id, SMS_STS_PHASE, 1)
        if ph and (ph[0] & 0x10):
            self._write_eeprom_register(servo_id, SMS_STS_PHASE, bytes([ph[0] & ~0x10]))
        ok1 = self.write_homing_offset(servo_id, 0)
        ok2 = self.write_angle_limits(servo_id, 0, 4095)
        return bool(ok1 and ok2)

    def calibrate_servo_center(self, servo_id: int, target_center: int = 2047) -> Optional[Dict[str, int]]:
        """
        Reset servo EEPROM offset/limits, read raw physical position, and inject Homing_Offset (0x1F)
        so the current physical joint pose reads ~2047..2048 inside the servo EEPROM.
        """
        if not self.reset_servo_calibration(servo_id):
            return None
        time.sleep(0.02)
        raw_pos = self.read_position(servo_id)
        if raw_pos is None:
            return None
        offset = max(-2047, min(2047, int(raw_pos) - int(target_center)))
        if not self.write_homing_offset(servo_id, offset):
            return None
        time.sleep(0.02)
        new_pos = self.read_position(servo_id)
        if new_pos is None:
            new_pos = (int(raw_pos) - offset) % 4096
        return {"raw": int(raw_pos), "offset": int(offset), "pos": int(new_pos)}

    def read_registers(self, servo_id: int, start_addr: int, length: int) -> Optional[bytes]:
        if not self.is_open:
            return None
        for attempt in range(2):
            with self.lock:
                try:
                    self.ser.reset_input_buffer()
                    self._write_packet(servo_id, INST_READ, bytes([start_addr, length]))
                    resp = self._read_response()
                    if resp and len(resp) >= length:
                        return resp[:length]
                except Exception:
                    pass
            if attempt == 0:
                time.sleep(0.003)
        return None

    def read_position(self, servo_id: int) -> Optional[int]:
        data = self.read_registers(servo_id, SMS_STS_PRESENT_POSITION, 2)
        if data:
            pos = struct.unpack("<H", data)[0] & 0x0FFF
            self.telemetry[servo_id].position = pos
            self.telemetry[servo_id].angle_deg = pos * 360.0 / 4096.0
            self.telemetry[servo_id].online = True
            return pos
        return None

    def read_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        return {m_id: self.read_position(m_id) for m_id in motor_ids}

    def read_angle_limits(self, servo_id: int) -> Optional[tuple[int, int]]:
        data = self.read_registers(servo_id, SMS_STS_MIN_ANGLE_LIMIT, 4)
        if data and len(data) == 4:
            mn, mx = struct.unpack("<HH", data)
            return int(mn), int(mx)
        return None

    def read_signed_position(self, servo_id: int) -> Optional[int]:
        data = self.read_registers(servo_id, SMS_STS_PRESENT_POSITION, 2)
        if data:
            pos = decode_signed_position(struct.unpack("<H", data)[0])
            self.telemetry[servo_id].position = pos
            self.telemetry[servo_id].angle_deg = pos * 360.0 / 4096.0
            self.telemetry[servo_id].online = True
            return pos
        return None

    def read_signed_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        return {m_id: self.read_signed_position(m_id) for m_id in motor_ids}

    def read_motor_telemetry(self, servo_id: int) -> MotorTelemetry:
        """
        Read full telemetry for a single motor:
        - 0x38..0x3F (8 bytes): Pos(2B), Load/Torque(2B at 0x3A), Temp/Volt(0x3E, 0x3F)
        - 0x45 (2 bytes): Current (mA) with safe fallback if firmware differs
        """
        tel = self.telemetry.get(servo_id, MotorTelemetry(motor_id=servo_id))
        block = self.read_registers(servo_id, SMS_STS_PRESENT_POSITION, 8)
        if block and len(block) == 8:
            pos_raw = struct.unpack("<H", block[0:2])[0] & 0x0FFF
            load_raw = struct.unpack("<H", block[2:4])[0]
            volt_raw = block[6]  # 0x3E
            temp_raw = block[7]  # 0x3F

            tel.online = True
            tel.position = pos_raw
            tel.angle_deg = round(pos_raw * 360.0 / 4096.0, 1)
            tel.load_pct = round(decode_signed_10bit(load_raw), 1)
            tel.voltage_v = round(volt_raw * 0.1, 1)
            tel.temperature_c = int(temp_raw)
            tel.timestamp = time.time()

            # Read current register 0x45 (2B LE) safely
            cur_block = self.read_registers(servo_id, SMS_STS_PRESENT_CURRENT, 2)
            if cur_block and len(cur_block) == 2:
                cur_raw = struct.unpack("<H", cur_block)[0]
                if cur_raw & 0x8000:
                    cur_raw = -(cur_raw & 0x7FFF)
                tel.current_ma = round(cur_raw * 6.5, 1)
            else:
                tel.current_ma = round(abs(tel.load_pct) * 15.0, 1)
        else:
            tel.online = False

        self.telemetry[servo_id] = tel
        return tel

    def sync_write_positions(self, targets: Dict[int, int]):
        """Real-time Sync Write (0x83) Goal Position (0x2A, 2B LE) to multiple motors."""
        if not self.is_open or not targets:
            return
        with self.lock:
            try:
                params = bytearray([SMS_STS_GOAL_POSITION, 2])
                for m_id, pos in targets.items():
                    clamped = max(0, min(4095, int(pos)))
                    params.append(m_id)
                    params.extend(struct.pack("<H", clamped))

                length = len(params) + 2
                body = bytes([0xFE, length, INST_SYNC_WRITE]) + bytes(params)
                checksum = compute_checksum(body)
                packet = b"\xFF\xFF" + body + bytes([checksum])
                self.ser.write(packet)
                self.tx_count += len(packet)
            except Exception:
                pass

    def sync_write_signed_positions(self, targets: Dict[int, int]):
        """Real-time Sync Write (0x83) signed multi-turn Goal Position (bit 15 = sign)."""
        if not self.is_open or not targets:
            return
        with self.lock:
            try:
                params = bytearray([SMS_STS_GOAL_POSITION, 2])
                for m_id, pos in targets.items():
                    encoded = encode_signed_position(int(pos))
                    params.append(m_id)
                    params.extend(struct.pack("<H", encoded))

                length = len(params) + 2
                body = bytes([0xFE, length, INST_SYNC_WRITE]) + bytes(params)
                checksum = compute_checksum(body)
                packet = b"\xFF\xFF" + body + bytes([checksum])
                self.ser.write(packet)
                self.tx_count += len(packet)
            except Exception:
                pass

    def start_telemetry_polling(self, motor_ids: List[int], hz: float = 20.0):
        self._poll_ids = list(motor_ids)
        self._poll_hz = max(1.0, min(30.0, hz))
        if self._poll_running:
            return
        self._poll_running = True
        self._poll_thread = threading.Thread(target=self._poll_worker, daemon=True)
        self._poll_thread.start()

    def stop_telemetry_polling(self):
        self._poll_running = False
        if self._poll_thread and self._poll_thread.is_alive():
            self._poll_thread.join(timeout=0.5)

    def set_polling_paused(self, paused: bool):
        """Pause background telemetry polling during active teleop to eliminate serial bus lock contention."""
        self._poll_paused = bool(paused)

    def _poll_worker(self):
        while self._poll_running and self.is_open:
            if self._poll_paused:
                time.sleep(0.05)
                continue
            t0 = time.perf_counter()
            for m_id in list(self._poll_ids):
                if not self._poll_running or not self.is_open or self._poll_paused:
                    break
                self.read_motor_telemetry(m_id)
                time.sleep(0.002)
            elapsed = time.perf_counter() - t0
            sleep_s = max(0.005, (1.0 / self._poll_hz) - elapsed)
            time.sleep(sleep_s)


class MockFeetechBus(FeetechBus):
    """
    Simulated STS3215 bus for offline testing without physical hardware.
    Produces realistic position tracking, load %, current (mA), voltage, and temperature.
    """
    def __init__(self, port: str = "MOCK", baudrate: int = 1000000):
        super().__init__(port, baudrate)
        self.positions = {i: 2048 for i in range(1, 7)}
        self.goal_positions = {i: 2048 for i in range(1, 7)}
        self.torque_state = {i: False for i in range(1, 7)}
        self.angle_limits = {i: (0, 4095) for i in range(1, 7)}
        self.homing_offsets = {i: 0 for i in range(1, 7)}
        self._sim_thread: Optional[threading.Thread] = None
        self._running = False

    def connect(self) -> bool:
        self.is_open = True
        self._running = True
        for i in range(1, 7):
            self.telemetry[i].online = True
            self.telemetry[i].voltage_v = 12.1
            self.telemetry[i].temperature_c = 34
        self._sim_thread = threading.Thread(target=self._sim_loop, daemon=True)
        self._sim_thread.start()
        return True

    def close(self):
        self._running = False
        self.stop_telemetry_polling()
        self.is_open = False

    def _sim_loop(self):
        t = 0.0
        while self._running:
            t += 0.02
            for m_id in range(1, 7):
                if m_id not in self.positions:
                    continue
                if self.torque_state.get(m_id, False):
                    goal = self.goal_positions.get(m_id, self.positions[m_id])
                    diff = goal - self.positions[m_id]
                    step = int(diff * 0.35)
                    self.positions[m_id] += step
                    load = max(-100.0, min(100.0, diff * 0.15))
                else:
                    load = 0.0

                pos = self.positions[m_id]
                tel = self.telemetry[m_id]
                tel.online = True
                tel.position = pos
                tel.angle_deg = round(pos * 360.0 / 4096.0, 1)
                tel.load_pct = round(load + 1.2 * math.sin(t + m_id), 1)
                tel.current_ma = round(abs(tel.load_pct) * 14.5 + 35.0, 1)
                tel.voltage_v = round(12.1 + 0.05 * math.sin(t * 0.5), 1)
                tel.temperature_c = 34 + (1 if abs(tel.load_pct) > 20 else 0)
                tel.timestamp = time.time()
            time.sleep(0.02)

    def ping(self, servo_id: int) -> bool:
        ok = 1 <= servo_id <= 6
        if ok:
            self.telemetry[servo_id].online = True
        return ok

    def set_torque(self, servo_id: int, enable: bool):
        self.torque_state[servo_id] = enable

    def set_torque_all(self, motor_ids: List[int], enable: bool):
        for m_id in motor_ids:
            self.torque_state[m_id] = enable

    def set_profile(self, servo_id: int, speed: int = 0, acc: int = 40):
        pass

    def read_position(self, servo_id: int) -> Optional[int]:
        self.tx_count += 6
        self.rx_count += 8
        return self.positions.get(servo_id, 2048)

    def read_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        return {m_id: self.read_position(m_id) for m_id in motor_ids}

    def read_motor_telemetry(self, servo_id: int) -> MotorTelemetry:
        self.tx_count += 8
        self.rx_count += 14
        return self.telemetry.get(servo_id, MotorTelemetry(motor_id=servo_id))

    def read_angle_limits(self, servo_id: int) -> Optional[tuple[int, int]]:
        return self.angle_limits.get(servo_id, (0, 4095))

    def write_angle_limits(self, servo_id: int, min_pos: int, max_pos: int) -> bool:
        mn = max(0, min(4095, int(min_pos)))
        mx = max(0, min(4095, int(max_pos)))
        if mx < mn:
            mn, mx = mx, mn
        self.angle_limits[servo_id] = (mn, mx)
        return True

    def read_homing_offset(self, servo_id: int) -> Optional[int]:
        return self.homing_offsets.get(servo_id, 0)

    def write_homing_offset(self, servo_id: int, offset: int) -> bool:
        old_ofs = self.homing_offsets.get(servo_id, 0)
        new_ofs = max(-2047, min(2047, int(round(offset))))
        # Recompute displayed position using raw_pos = (pos + old_ofs) % 4096 -> (raw - new_ofs) % 4096
        if servo_id in self.positions:
            raw_pos = (self.positions[servo_id] + old_ofs) % 4096
            self.positions[servo_id] = (raw_pos - new_ofs) % 4096
        self.homing_offsets[servo_id] = new_ofs
        return True

    def reset_servo_calibration(self, servo_id: int) -> bool:
        ok1 = self.write_homing_offset(servo_id, 0)
        ok2 = self.write_angle_limits(servo_id, 0, 4095)
        return bool(ok1 and ok2)

    def calibrate_servo_center(self, servo_id: int, target_center: int = 2047) -> Optional[Dict[str, int]]:
        if not self.reset_servo_calibration(servo_id):
            return None
        raw_pos = self.read_position(servo_id)
        if raw_pos is None:
            return None
        offset = max(-2047, min(2047, int(raw_pos) - int(target_center)))
        self.write_homing_offset(servo_id, offset)
        new_pos = self.read_position(servo_id)
        return {"raw": int(raw_pos), "offset": int(offset), "pos": int(new_pos if new_pos is not None else 2047)}

    def read_signed_position(self, servo_id: int) -> Optional[int]:
        return self.read_position(servo_id)

    def read_signed_positions(self, motor_ids: List[int]) -> Dict[int, Optional[int]]:
        return {m_id: self.read_signed_position(m_id) for m_id in motor_ids}

    def sync_write_positions(self, targets: Dict[int, int]):
        self.tx_count += (4 + len(targets) * 3)
        for m_id, pos in targets.items():
            self.goal_positions[m_id] = max(0, min(4095, int(pos)))

    def sync_write_signed_positions(self, targets: Dict[int, int]):
        self.tx_count += (4 + len(targets) * 3)
        for m_id, pos in targets.items():
            self.goal_positions[m_id] = max(-30000, min(30000, int(round(pos))))

    def start_telemetry_polling(self, motor_ids: List[int], hz: float = 20.0):
        self._poll_ids = list(motor_ids)
