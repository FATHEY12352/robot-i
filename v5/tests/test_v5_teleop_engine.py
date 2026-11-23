import pytest
from core.bus_manager import BusManager
from core.teleop_engine import TeleopEngine, TeleopMode, LeaderSource, PRESET_POSES


def test_teleop_slider_commands():
    f1_bus = BusManager(simulate=True)
    f2_bus = BusManager(simulate=True)
    engine = TeleopEngine(follower_1_bus=f1_bus, follower_2_bus=f2_bus)

    # 1-to-1 mode single joint
    engine.teleop_mode = TeleopMode.ONE_TO_ONE
    engine.set_joint_position(1, 2500)
    assert engine.current_positions[1] == 2500
    assert f1_bus._sim_servos[1]["position"] == 2500

    # 1-to-2 mode single joint commands both
    engine.teleop_mode = TeleopMode.ONE_TO_TWO
    engine.set_joint_position(2, 1800)
    assert engine.current_positions[2] == 1800
    assert f1_bus._sim_servos[2]["position"] == 1800
    assert f2_bus._sim_servos[2]["position"] == 1800


def test_teleop_presets_and_estop():
    f1_bus = BusManager(simulate=True)
    engine = TeleopEngine(follower_1_bus=f1_bus)

    # Apply Home
    assert engine.apply_preset("Home") is True
    for sid in range(1, 7):
        assert f1_bus._sim_servos[sid]["position"] == 2048

    # Apply Reach
    assert engine.apply_preset("Reach") is True
    assert f1_bus._sim_servos[2]["position"] == 2600

    # Emergency stop cuts torque
    engine.emergency_stop()
    assert engine.is_torque_enabled is False
    for sid in range(1, 7):
        assert f1_bus._sim_servos[sid]["torque"] == 0
