from dataclasses import dataclass, field
from lerobot.teleoperators.config import TeleoperatorConfig


@TeleoperatorConfig.register_subclass("esp32_as5600_leader")
@dataclass
class ESP32AS5600LeaderConfig(TeleoperatorConfig):
    """Configuration for ESP32-C3 + AS5600 6-DOF Magnetic Encoder Leader Arm."""
    port: str = "COM41"
    baudrate: int = 115200
    use_degrees: bool = True
    # Default joint directions matching Robo_I Studio V6/V7 (J1=+1, J2..J4=-1, J5=+1, J6=-1)
    directions: dict[str, int] = field(
        default_factory=lambda: {
            "shoulder_pan": 1,
            "shoulder_lift": -1,
            "elbow_flex": -1,
            "wrist_flex": -1,
            "wrist_roll": 1,
            "gripper": -1,
        }
    )
