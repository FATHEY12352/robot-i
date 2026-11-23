"""
Feetech STS3215 Servo ID Programmer & EEPROM Management Tool.
Handles safe ID programming, bus scanning, EEPROM locking/unlocking,
and calibration limit programming.
"""

from __future__ import annotations

import logging
import time
from typing import Dict, List, Optional, Tuple

from .bus_manager import BusManager
from .fast_protocol import (
    REG_ID,
    REG_LOCK,
    REG_MAX_ANGLE_LIMIT,
    REG_MAX_TORQUE,
    REG_MIN_ANGLE_LIMIT,
    REG_PID_D,
    REG_PID_I,
    REG_PID_P,
    REG_TORQUE_ENABLE,
    build_read_packet,
    build_write_packet,
)

logger = logging.getLogger("V5.ServoProgrammer")


class ServoProgrammer:
    """Manages low-level configuration and EEPROM programming for STS3215 servos."""

    def __init__(self, bus: BusManager):
        self.bus = bus

    def unlock_eeprom(self, servo_id: int) -> bool:
        """Unlocks EEPROM (Register 0x37 = 0) so parameters can be permanently written."""
        pkt = build_write_packet(servo_id, REG_LOCK, [0x00])
        self.bus.send_raw(pkt)
        time.sleep(0.015)
        return True

    def lock_eeprom(self, servo_id: int) -> bool:
        """Locks EEPROM (Register 0x37 = 1) to protect settings against accidental corruption."""
        pkt = build_write_packet(servo_id, REG_LOCK, [0x01])
        self.bus.send_raw(pkt)
        time.sleep(0.015)
        return True

    def program_id(self, current_id: int, target_id: int) -> Tuple[bool, str]:
        """
        Safely changes servo ID with full verification:
        1. Ping current_id to verify presence.
        2. Verify target_id is not already occupied on the bus.
        3. Disable torque.
        4. Unlock EEPROM.
        5. Write new ID to Register 0x05.
        6. Verify response on new ID.
        7. Lock EEPROM.
        """
        if target_id < 1 or target_id > 250:
            return False, f"Invalid target ID {target_id}. Must be between 1 and 250."

        if current_id == target_id:
            return True, f"Servo is already ID {target_id}."

        if not self.bus.ping(current_id):
            return False, f"Servo ID {current_id} did not respond on bus {self.bus.port}."

        # Check if target ID is already taken
        if self.bus.ping(target_id):
            return False, f"Target ID {target_id} is already taken by another servo on the bus!"

        logger.info(f"Programming Servo ID: {current_id} -> {target_id}")

        # 1. Disable torque
        self.bus.set_torque(current_id, False)
        time.sleep(0.02)

        # 2. Unlock EEPROM
        self.unlock_eeprom(current_id)
        time.sleep(0.02)

        # 3. Write target ID to REG_ID (0x05)
        pkt = build_write_packet(current_id, REG_ID, [target_id & 0xFF])
        self.bus.send_raw(pkt)
        time.sleep(0.05)

        # 4. Verify new ID responds
        if not self.bus.ping(target_id):
            return False, f"ID change to {target_id} was transmitted but servo did not respond on new ID."

        # 5. Lock EEPROM on new ID
        self.lock_eeprom(target_id)
        time.sleep(0.02)

        logger.info(f"Successfully programmed Servo ID {target_id}!")
        return True, f"Successfully changed Servo ID from {current_id} to {target_id}."

    def set_pid_parameters(self, servo_id: int, p: int, d: int, i: int) -> bool:
        """Configures PID coefficients in non-volatile EEPROM."""
        self.unlock_eeprom(servo_id)
        pkt = build_write_packet(servo_id, REG_PID_P, [p & 0xFF, d & 0xFF, i & 0xFF])
        self.bus.send_raw(pkt)
        time.sleep(0.02)
        self.lock_eeprom(servo_id)
        return True

    def set_angle_limits(self, servo_id: int, min_angle: int, max_angle: int) -> bool:
        """Sets hard minimum and maximum angle limits in ticks (0..4095)."""
        min_clamped = max(0, min(4095, int(min_angle)))
        max_clamped = max(0, min(4095, int(max_angle)))
        val_bytes = [
            min_clamped & 0xFF, (min_clamped >> 8) & 0xFF,
            max_clamped & 0xFF, (max_clamped >> 8) & 0xFF,
        ]
        self.unlock_eeprom(servo_id)
        pkt = build_write_packet(servo_id, REG_MIN_ANGLE_LIMIT, val_bytes)
        self.bus.send_raw(pkt)
        time.sleep(0.02)
        self.lock_eeprom(servo_id)
        return True
