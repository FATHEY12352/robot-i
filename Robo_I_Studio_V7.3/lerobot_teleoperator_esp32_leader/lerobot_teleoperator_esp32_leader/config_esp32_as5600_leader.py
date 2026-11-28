from dataclasses import dataclass, field
from lerobot.teleoperators.config import TeleoperatorConfig


@TeleoperatorConfig.register_subclass("esp32_as5600_leader")
@dataclass
class ESP32AS5600LeaderConfig(TeleoperatorConfig):
    """Configuration for ESP32-C3 + AS5600 6-DOF Magnetic Encoder Leader Arm."""
    port: str = "COM41"
    baudrate: int = 115200
    use_degrees: bool = True
    # Zero-lag default: AS5600 already reads hardware-filtered ANGLE_FILT_REG (0x0E) on ESP32.
    # Enable filter_enabled=True only if magnetic noise is visible.
    filter_enabled: bool = False
    filter_min_cutoff: float = 8.0
    filter_beta: float = 0.5
    filter_d_cutoff: float = 2.0
    # Default joint directions matching Robo_I Studio V6/V7/V7.2 (J1=+1, J2..J4=-1, J5=+1, J6=-1)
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
