"""
Fast Binary Protocol Codec for Feetech STS3215 & ESP32-C3 AS5600 Streamer.
Optimized with struct packing, bytearrays, and low-level zero-copy buffers.
"""

from __future__ import annotations

import struct
from typing import Dict, List, Optional, Tuple, Union

# Demarcation
PREAMBLE = b"\xFF\xFF"
BROADCAST_ID = 0xFE

# Opcodes
INST_PING = 0x01
INST_READ = 0x02
INST_WRITE = 0x03
INST_REG_WRITE = 0x04
INST_ACTION = 0x05
INST_RESET = 0x06
INST_SYNC_READ = 0x82
INST_SYNC_WRITE = 0x83

# STS3215 Register Addresses
REG_ID = 0x05
REG_BAUD = 0x06
REG_MIN_ANGLE_LIMIT = 0x09      # 2 bytes
REG_MAX_ANGLE_LIMIT = 0x0B      # 2 bytes
REG_MAX_TEMP_LIMIT = 0x0D       # 1 byte
REG_MAX_VOLT_LIMIT = 0x0E       # 1 byte
REG_MIN_VOLT_LIMIT = 0x0F       # 1 byte
REG_MAX_TORQUE = 0x10           # 2 bytes
REG_PID_P = 0x15                # 1 byte
REG_PID_D = 0x16                # 1 byte
REG_PID_I = 0x17                # 1 byte
REG_TORQUE_ENABLE = 0x28        # 1 byte (0=off, 1=on)
REG_ACC = 0x29                  # 1 byte
REG_GOAL_POSITION = 0x2A        # 2 bytes (0..4095)
REG_GOAL_TIME = 0x2C            # 2 bytes
REG_GOAL_SPEED = 0x2E           # 2 bytes
REG_LOCK = 0x37                 # 1 byte (0=unlocked, 1=locked)
REG_PRESENT_POS = 0x38          # 2 bytes (0..4095)
REG_PRESENT_SPEED = 0x3A        # 2 bytes
REG_PRESENT_LOAD = 0x3C         # 2 bytes (0..1000 torque)
REG_PRESENT_VOLT = 0x3E         # 1 byte (0.1V units, e.g. 120 = 12.0V)
REG_PRESENT_TEMP = 0x3F         # 1 byte (°C)
REG_ERROR_STATUS = 0x41         # 1 byte error bitfield
REG_PRESENT_CURRENT = 0x45      # 2 bytes (mA units, little endian)


def compute_checksum(body: Union[bytes, bytearray, List[int]]) -> int:
    """Calculates STS inverted checksum: (~sum(body)) & 0xFF."""
    return (~sum(body)) & 0xFF


def build_ping_packet(servo_id: int) -> bytes:
    """Builds Ping packet: FF FF ID 02 01 CHK."""
    body = bytearray([servo_id & 0xFF, 0x02, INST_PING])
    body.append(compute_checksum(body))
    return PREAMBLE + bytes(body)


def build_read_packet(servo_id: int, addr: int, length: int) -> bytes:
    """Builds Read register packet: FF FF ID 04 02 ADDR LEN CHK."""
    body = bytearray([servo_id & 0xFF, 0x04, INST_READ, addr & 0xFF, length & 0xFF])
    body.append(compute_checksum(body))
    return PREAMBLE + bytes(body)


def build_write_packet(servo_id: int, addr: int, values: Union[bytes, bytearray, List[int]]) -> bytes:
    """Builds Write register packet: FF FF ID LEN 03 ADDR [VALS] CHK."""
    length = len(values) + 3
    body = bytearray([servo_id & 0xFF, length & 0xFF, INST_WRITE, addr & 0xFF])
    body.extend(values)
    body.append(compute_checksum(body))
    return PREAMBLE + bytes(body)


def build_sync_write_positions(servo_positions: Dict[int, int], speed: int = 0, acc: int = 0) -> bytes:
    """
    Builds high-frequency Sync Write packet to update multiple servos in a single transmission.
    Target register: REG_GOAL_POSITION (0x2A), data len per servo: 6 bytes (pos_L, pos_H, time_L, time_H, spd_L, spd_H)
    or 2 bytes (pos_L, pos_H).
    Here using 2 bytes per servo for lowest bus latency.
    """
    data_len = 2
    param_bytes = bytearray()
    for sid, pos in sorted(servo_positions.items()):
        clamped_pos = max(0, min(4095, int(pos)))
        param_bytes.append(sid & 0xFF)
        param_bytes.append(clamped_pos & 0xFF)
        param_bytes.append((clamped_pos >> 8) & 0xFF)

    total_len = len(param_bytes) + 4  # INST(1) + ADDR(1) + DATA_LEN(1) + PARAMS(N) + CHK(1)
    body = bytearray([BROADCAST_ID, total_len & 0xFF, INST_SYNC_WRITE, REG_GOAL_POSITION, data_len])
    body.extend(param_bytes)
    body.append(compute_checksum(body))
    return PREAMBLE + bytes(body)


def parse_response_packet(raw_buffer: bytes, expected_id: int) -> Tuple[Optional[bytes], Optional[int], bytes]:
    """
    Zero-copy scanner for response frame in stream buffer.
    Returns: (payload_bytes, error_code, remaining_buffer)
    """
    idx = raw_buffer.find(PREAMBLE)
    if idx == -1:
        # Keep last byte in case FF is split
        return None, None, raw_buffer[-1:] if raw_buffer.endswith(b"\xFF") else b""

    # Trim junk before preamble
    buf = raw_buffer[idx:]
    if len(buf) < 6:
        # Need at least: FF FF ID LEN ERR [DATA...] CHK
        return None, None, buf

    pkt_id = buf[2]
    pkt_len = buf[3]
    total_frame_len = pkt_len + 4  # 2 header bytes + ID(1) + LEN(1) + pkt_len

    if len(buf) < total_frame_len:
        # Full packet not yet arrived
        return None, None, buf

    cand = buf[2:total_frame_len]
    chk = cand[-1]
    calculated_chk = compute_checksum(cand[:-1])

    if chk != calculated_chk:
        # Checksum mismatch, discard corrupted frame and resume search
        return None, None, buf[2:]

    if expected_id != BROADCAST_ID and pkt_id != expected_id:
        # Wrong ID, slide window
        return None, None, buf[2:]

    err_code = cand[2]
    payload = bytes(cand[3:-1])
    remaining = buf[total_frame_len:]
    return payload, err_code, remaining


def decode_telemetry_chunk(data: bytes) -> Dict[str, Union[int, float]]:
    """
    Decodes full telemetry packet from REG_PRESENT_POS (0x38) of length 15 bytes:
    0x38: Pos (2B)
    0x3A: Speed (2B)
    0x3C: Load (2B)
    0x3E: Volt (1B)
    0x3F: Temp (1B)
    0x40: Registered (1B)
    0x41: Status (1B)
    0x42: Mobile (1B)
    0x43: Current (2B)
    """
    if len(data) < 8:
        # Basic position, speed, load, volt, temp
        pos = int.from_bytes(data[0:2], "little") if len(data) >= 2 else 0
        return {"position": pos, "angle_deg": round((pos / 4095.0) * 360.0, 1)}

    pos = int.from_bytes(data[0:2], "little")
    spd = int.from_bytes(data[2:4], "little", signed=True)
    load = int.from_bytes(data[4:6], "little", signed=True)
    volt = data[6] / 10.0
    temp = data[7]
    status = data[9] if len(data) > 9 else 0
    current_ma = int.from_bytes(data[11:13], "little", signed=True) if len(data) >= 13 else 0

    return {
        "position": pos,
        "angle_deg": round((pos / 4095.0) * 360.0, 1),
        "speed": spd,
        "load": load,
        "torque_pct": round((abs(load) / 1000.0) * 100.0, 1),
        "voltage": round(volt, 1),
        "temp_c": temp,
        "current_ma": current_ma,
        "status": status,
        "is_overheat": bool(status & 0x04),
        "is_overload": bool(status & 0x20),
        "is_voltage_err": bool(status & 0x01),
    }
