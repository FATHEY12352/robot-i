from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import numpy as np
from core.feetech_bus import FeetechBus, MockFeetechBus

class LeaderSource(ABC):
    """
    Abstract interface for teleoperation leader input sources.
    Allows plug-and-play switching between Feetech servo leader and future ESP32 magnetic encoder leaders.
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
        """Return raw 12-bit joint positions (0..4095)."""
        pass

    def read_processed_positions(self) -> Dict[int, Optional[int]]:
        """Return positions adjusted with directional flips and zero-offsets."""
        raw = self.read_raw_positions()
        processed = {}
        for m_id in self.motor_ids:
            val = raw.get(m_id)
            if val is not None:
                # Apply direction and offset:
                # Standard neutral is 2048
                diff = (val - 2048) * self.directions.get(m_id, 1)
                final_val = int(2048 + diff - self.offsets.get(m_id, 0))
                processed[m_id] = max(0, min(4095, final_val))
            else:
                processed[m_id] = None
        return processed

    def capture_zero_offsets(self):
        """Set current positions as relative zero offsets (calibrated to center 2048)."""
        raw = self.read_raw_positions()
        for m_id in self.motor_ids:
            val = raw.get(m_id)
            if val is not None:
                self.offsets[m_id] = val - 2048

    def toggle_direction(self, motor_id: int):
        self.directions[motor_id] = -1 if self.directions.get(motor_id, 1) == 1 else 1


class FeetechServoLeader(LeaderSource):
    """
    Leader arm made of Feetech STS3215 servos with Torque DISABLED (0x28 = 0).
    The user moves the arm physically by hand while the host reads Present Position (0x38).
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
            # Explicitly disable torque on all leader motors so they backdrive freely
            self.bus.set_torque_all(self.motor_ids, enable=False)
        return ok

    def close(self):
        self.bus.close()

    def read_raw_positions(self) -> Dict[int, Optional[int]]:
        return self.bus.read_positions(self.motor_ids)


class ESP32EncoderLeader(LeaderSource):
    """
    Stub for high-precision magnetic encoder leader (e.g. MT6701 / AS5600 over ESP32 USB-CDC).
    Ready for zero-latency upgrade without changing the GUI or AI training pipeline.
    """
    def __init__(self, port: str, motor_ids: List[int]):
        super().__init__(motor_ids)
        self.port = port
        self.ser = None

    def connect(self) -> bool:
        # Stub implementation ready for future hardware
        return False

    def close(self):
        if self.ser:
            self.ser.close()

    def read_raw_positions(self) -> Dict[int, Optional[int]]:
        return {m_id: 2048 for m_id in self.motor_ids}
