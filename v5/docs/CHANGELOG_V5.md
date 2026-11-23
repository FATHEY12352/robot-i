# سجل التغييرات — SO-101 Studio V5
# CHANGELOG — SO-101 Studio V5

All notable changes in this release are documented in this file.

## [5.0.0] - 2026-11-23

### Added
- **Feetech FD Diagnostic & Telemetry Dashboard**: Complete real-time hardware telemetry monitor equivalent to the official Feetech FD tool, showing per-servo angle, position ticks, load/torque percentage, voltage, current in mA, temperature in °C, and status fault flags.
- **Integrated Servo ID Programmer**: In-GUI 3-step EEPROM unlock/write/verify sequence to scan and re-program Feetech STS3215 servo IDs safely.
- **Contactless AS5600 Magnetic Encoder Leader (`incoder arm`)**:
  - Full native streaming engine for ESP32-C3 SuperMini + I2C MUX telemetry at ~100 Hz.
  - Smart adaptive 1€ low-pass filtering (`OneEuroFilter`) and 12-bit continuous angle tracking (`ContinuousAngleTracker`).
  - In-GUI toggle to switch between standard motorized STS3215 leader and magnetic encoder leader.
- **Multi-Arm Coordination Modes**:
  - 1-to-1 mode (1 Leader driving 1 Follower).
  - 1-to-2 mode (1 Leader driving 2 Followers simultaneously via synchronized sync-write packets).
- **Direct Manual 6-DOF Slider Control**: Real-time slider controls for all 6 joints (Base, Shoulder, Elbow, Wrist Pitch, Wrist Roll, Gripper) with preset poses (Home, Reach, Ready, Box Grasp, Stow) and instant torque toggles.
- **Zero-Copy High-Speed Protocol Engine (`fast_protocol.py`)**: Low-level binary C-struct packing and memory-efficient streaming codecs for 1 Mbps UART.
- **Non-blocking Dual-Camera Streamer**: Reuses frame buffers to eliminate OpenCV GUI deadlocks and UI stutter.
- **One-Click Launchers**: `start_v5.bat` for Windows and `start_v5.sh` for Linux/Raspberry Pi.

### Fixed & Improved
- **Fixed Servo 6 Dropout Issue**: Built dynamic packet framing verification and auto-retry loops in `bus_manager.py` to prevent intermittent telemetry loss.
- **Resource Footprint**: Minimized memory usage to <65 MB and idle CPU to <0.5%, preserving 100% of GPU and system RAM for PyTorch and ACT training.
- **LeRobot CLI Stability**: Enforced TF32 acceleration and disabled AMP across all training configurations to eliminate NaN gradient anomalies.
