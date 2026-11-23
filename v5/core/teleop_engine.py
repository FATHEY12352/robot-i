"""
Direct Manual Joint Control & Real-Time Teleoperation Engine.
Supports 1-to-1 (1 Leader -> 1 Follower) and 1-to-2 (1 Leader -> 2 Followers)
with either Standard Motorized Leader or Contactless AS5600 Magnetic Encoder Leader.
"""

from __future__ import annotations

import enum
import logging
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

from .bus_manager import BusManager
from .encoder_leader import EncoderLeaderStreamer

logger = logging.getLogger("V5.TeleopEngine")


class LeaderSource(enum.Enum):
    MOTORIZED = "motorized"       # Standard STS3215 serial bus
    ENCODER_AS5600 = "as5600"     # Contactless AS5600 magnetic encoder (ESP32-C3)


class TeleopMode(enum.Enum):
    ONE_TO_ONE = "1_to_1"         # 1 Leader -> 1 Follower
    ONE_TO_TWO = "1_to_2"         # 1 Leader -> 2 Followers


PRESET_POSES = {
    "Home": {1: 2048, 2: 2048, 3: 2048, 4: 2048, 5: 2048, 6: 2048},
    "Reach": {1: 2048, 2: 2600, 3: 1500, 4: 2048, 5: 2048, 6: 2500},
    "Ready": {1: 2048, 2: 2200, 3: 1800, 4: 2048, 5: 2048, 6: 1800},
    "Box Grasp": {1: 2048, 2: 2700, 3: 1350, 4: 2100, 5: 2048, 6: 3100},
    "Stow (Safe)": {1: 2048, 2: 1024, 3: 3072, 4: 2048, 5: 2048, 6: 1024},
}


class TeleopEngine:
    """Orchestrates manual joint slider commands and high-speed hardware passthrough."""

    def __init__(
        self,
        follower_1_bus: BusManager,
        follower_2_bus: Optional[BusManager] = None,
        leader_bus: Optional[BusManager] = None,
        encoder_streamer: Optional[EncoderLeaderStreamer] = None,
    ):
        self.f1_bus = follower_1_bus
        self.f2_bus = follower_2_bus
        self.leader_bus = leader_bus
        self.encoder_streamer = encoder_streamer

        self.leader_source = LeaderSource.ENCODER_AS5600
        self.teleop_mode = TeleopMode.ONE_TO_ONE

        self._passthrough_running = False
        self._passthrough_thread: Optional[threading.Thread] = None
        self._lock = threading.Lock()

        # Current commanded joint positions (1..6)
        self.current_positions: Dict[int, int] = {i: 2048 for i in range(1, 7)}
        self.is_torque_enabled = True

    def set_joint_position(self, joint_id: int, position: int):
        """Commands a single joint on the active follower arm(s)."""
        pos = max(50, min(4045, int(position)))
        with self._lock:
            self.current_positions[joint_id] = pos

        # Send to Follower 1
        if self.f1_bus and self.f1_bus.is_open():
            self.f1_bus.set_goal_position(joint_id, pos)

        # Send to Follower 2 if in 1-to-2 mode
        if self.teleop_mode == TeleopMode.ONE_TO_TWO:
            if self.f2_bus and self.f2_bus.is_open():
                self.f2_bus.set_goal_position(joint_id, pos)

    def set_all_joints(self, positions: Dict[int, int]):
        """Sync-writes all 6 joint positions simultaneously to active follower(s)."""
        with self._lock:
            self.current_positions.update(positions)

        if self.f1_bus and self.f1_bus.is_open():
            self.f1_bus.sync_write_positions(positions)

        if self.teleop_mode == TeleopMode.ONE_TO_TWO:
            if self.f2_bus and self.f2_bus.is_open():
                self.f2_bus.sync_write_positions(positions)

    def apply_preset(self, pose_name: str) -> bool:
        """Applies a preset robotic pose."""
        if pose_name not in PRESET_POSES:
            return False
        pose = PRESET_POSES[pose_name]
        self.set_all_joints(pose)
        logger.info(f"Applied preset pose: {pose_name}")
        return True

    def set_torque(self, enable: bool):
        """Toggles torque on all joints of follower arms."""
        self.is_torque_enabled = enable
        for sid in range(1, 7):
            if self.f1_bus and self.f1_bus.is_open():
                self.f1_bus.set_torque(sid, enable)
            if self.teleop_mode == TeleopMode.ONE_TO_TWO and self.f2_bus and self.f2_bus.is_open():
                self.f2_bus.set_torque(sid, enable)

    def emergency_stop(self):
        """Instant Emergency Stop: cuts torque and stops any active passthrough loop."""
        self.stop_passthrough()
        self.set_torque(False)
        logger.warning("EMERGENCY STOP TRIGGERED: Torque cut on all follower arms.")

    def start_passthrough(self, rate_hz: float = 40.0) -> bool:
        """Starts real-time leader-to-follower mirroring in background."""
        if self._passthrough_running:
            return True

        self._passthrough_running = True
        self._passthrough_thread = threading.Thread(
            target=self._passthrough_loop,
            args=(rate_hz,),
            daemon=True,
            name="TeleopPassthroughThread",
        )
        self._passthrough_thread.start()
        logger.info(f"Passthrough started ({self.leader_source.value} -> {self.teleop_mode.value}) at {rate_hz} Hz")
        return True

    def stop_passthrough(self):
        """Stops real-time mirroring."""
        self._passthrough_running = False
        if self._passthrough_thread and self._passthrough_thread.is_alive():
            self._passthrough_thread.join(timeout=0.3)
        self._passthrough_thread = None

    def is_passthrough_active(self) -> bool:
        return self._passthrough_running

    def _passthrough_loop(self, rate_hz: float):
        interval = 1.0 / max(5.0, min(100.0, rate_hz))
        while self._passthrough_running:
            t0 = time.perf_counter()
            targets: Optional[Dict[int, int]] = None

            if self.leader_source == LeaderSource.ENCODER_AS5600:
                if self.encoder_streamer:
                    pos_info = self.encoder_streamer.get_positions()
                    f_targets = pos_info["follower_targets"]
                    targets = {i + 1: f_targets[i] for i in range(6)}

            elif self.leader_source == LeaderSource.MOTORIZED:
                if self.leader_bus and self.leader_bus.is_open():
                    read_targets = {}
                    for sid in range(1, 7):
                        telem = self.leader_bus.read_telemetry(sid)
                        if telem:
                            read_targets[sid] = int(telem["position"])
                    if len(read_targets) == 6:
                        targets = read_targets

            if targets:
                self.set_all_joints(targets)

            elapsed = time.perf_counter() - t0
            sleep_time = interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)
