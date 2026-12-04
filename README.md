<div align="center">

<img src="DOS/images_authentic/01_real_arm_hero_v3.png" alt="Robot-i SO-101 Embodied AI Robotic Arm & Control Suite" width="860"/>

# 🦾 Robot-i | SO-101 Embodied AI Robotic Arm & RoboStudio V9

**Full-Stack 6-DOF / 5-DOF Imitation Learning Manipulator, Remote Raspberry Pi GPU Cluster, Kinesthetic Posing & Custom Magnetic Telemetry Suite**

[![Studio](https://img.shields.io/badge/Studio-RoboStudio%20V9-10B981?style=for-the-badge&logo=python&logoColor=white)](RoboStudio_V9/RoboStudio_V9.py)
[![LeRobot](https://img.shields.io/badge/HuggingFace-LeRobot%200.7.0-FFD21E?style=for-the-badge&logo=huggingface&logoColor=black)](https://github.com/huggingface/lerobot)
[![PyTorch](https://img.shields.io/badge/PyTorch-RTX%20CUDA%20Server-EE4C2C?style=for-the-badge&logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Edge](https://img.shields.io/badge/Cluster-Raspberry%20Pi%20SSH%2FSFTP-C51A4A?style=for-the-badge&logo=raspberrypi&logoColor=white)](RoboStudio_V9/core/pi_remote.py)
[![MCU](https://img.shields.io/badge/Leader-ESP32--C3%20%2B%20AS5600-E7352C?style=for-the-badge&logo=espressif&logoColor=white)](RoboStudio_V9/firmware/esp32_as5600_leader/main.cpp)
[![CAD](https://img.shields.io/badge/CAD-Printable%20Cam%20Mount%20STL-0EA5E9?style=for-the-badge&logo=autodesk&logoColor=white)](RoboStudio_V9/cad/generate_wrist_cam_stand.py)

[Overview](#-overview) • [Visual Gallery](#-visual-showcase) • [Architecture](#-system-architecture) • [RoboStudio V9](#-robostudio-v9-capabilities) • [Posing Recording](#-kinesthetic-posing-recording) • [Wrist Cam CAD](#-3d-printable-wrist-camera-mount) • [Quick Start](#-quick-start) • [Repo Map](#-repository-structure)

</div>

---

## 🌟 Overview

**Robot-i** is a complete hardware + software robotics platform built around the **SO-101** manipulator and powered by **RoboStudio V9**.  
Instead of writing brittle hardcoded scripts for every pose, the system unifies **four workflows** in one desktop cockpit:

1. **1:1 High-Speed Teleoperation** — Custom **ESP32-C3 + AS5600** 12-bit contactless magnetic encoder leader arm (`100 Hz`, adaptive 1€ filtering) driving **Feetech STS3215** servos (`1,000,000 baud`) with live current, load, voltage, and temperature telemetry.
2. **Embodied AI (ACT Policy / LeRobot 0.7.0)** — Dataset verification, local/CUDA training, and smooth autonomous closed-loop execution (`lerobot-rollout` with chunk blending & Temporal Ensemble support).
3. **Remote Raspberry Pi Cluster + PC RTX GPU Inference** — Manage multiple Raspberry Pi 4 nodes (`P1-ropoi`, `P2-roboi`) over SSH/SFTP, lock CPU governor to `performance @ 1800 MHz`, tune USB cameras live, and stream camera frames to a PC NVIDIA RTX GPU policy server (`ports 7447 / 7448`).
4. **Kinesthetic Posing Recording (`تقليد الحركات`)** — Standalone EEPROM-calibrated motion mimicry engine that lets you hand-guide a 5-DOF or 6-DOF arm from any pose, record trajectories, and replay loops with smooth soft-start bridging.

---

## 📸 Visual Showcase

<table>
  <tr>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/v9_ui_main.png" alt="RoboStudio V9 Main Cockpit" width="100%"/>
      <br/><b>RoboStudio V9 — Teleoperation, Telemetry & Calibration</b>
    </td>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/v9_ui_pi_cluster.png" alt="Raspberry Pi Cluster Control Tab" width="100%"/>
      <br/><b>Dual Raspberry Pi Cluster & PC RTX GPU Policy Offload</b>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/Robo_I_Arm_3D_Clean.png" alt="SO-101 Clean 3D Hardware View" width="100%"/>
      <br/><b>SO-101 Manipulator 3D Assembly</b>
    </td>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/Robo_I_Arm_3D_Exploded_Clean.png" alt="Exploded Mechanical View" width="100%"/>
      <br/><b>Exploded Mechanical & Wiring Architecture</b>
    </td>
  </tr>
  <tr>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/03_leader_encoder_macro.png" alt="AS5600 Magnetic Encoder Joint" width="100%"/>
      <br/><b>12-Bit Contactless AS5600 Magnetic Leader Joint</b>
    </td>
    <td align="center" width="50%">
      <img src="DOS/images_authentic/04_power_pcb_architecture.png" alt="Power & Serial Bus Architecture" width="100%"/>
      <br/><b>12V / 5V Power Distribution & Half-Duplex Bus</b>
    </td>
  </tr>
</table>

---

## 🧠 System Architecture

```mermaid
flowchart LR
    subgraph Leader["🎮 Input & Demonstration"]
        L1["ESP32-C3 + 6x AS5600<br/>(115200 baud | COM41)"]
        L2["Kinesthetic Hand-Guiding<br/>(Torque OFF | Posing Tab)"]
    end

    subgraph PC["💻 Desktop Workstation (RoboStudio V9)"]
        UI["CustomTkinter 7-Tab Studio"]
        GPU["PC NVIDIA RTX CUDA<br/>Policy Server (:7447 / :7448)"]
        CAL["Isolated JSON Configs<br/>+ Servo EEPROM Injector"]
    end

    subgraph Edge["🍓 Raspberry Pi Cluster & Followers"]
        P1["Pi 1 (P1-ropoi)<br/>1800MHz | Dual MJPG Cams"]
        P2["Pi 2 (P2-roboi)<br/>1800MHz | Dual MJPG Cams"]
        ARM["SO-101 Follower Servos<br/>Feetech STS3215 @ 1 Mbps"]
    end

    L1 -->|100 Hz Angles + Mag Diag| UI
    L2 -->|30 Hz Live Encoder Poll| CAL
    UI -->|Safe Port Handoff| GPU
    UI -->|SSH / SFTP + Camera Presets| P1
    UI -->|SSH / SFTP + Camera Presets| P2
    P1 <-->|TCP Action Chunks + Frames| GPU
    P2 <-->|TCP Action Chunks + Frames| GPU
    P1 --> ARM
    P2 --> ARM
    CAL -->|Sync Write 0x83| ARM
```

---

## 🚀 RoboStudio V9 Capabilities

| Tab | Module | What It Does |
| :--- | :--- | :--- |
| **1. Arms & Calibration** | [RoboStudio_V9.py](RoboStudio_V9/RoboStudio_V9.py) | One-click zero matching, 12-bit Min/Max scan into servo EEPROM, EMA smoothing, 1-to-N follower sync |
| **2. Live Telemetry** | [feetech_bus.py](RoboStudio_V9/core/feetech_bus.py) | `~20 Hz` live position, angle, load %, current (mA), voltage (V), and temperature (°C) per joint |
| **3. ID Programmer** | [servo_programmer.py](RoboStudio_V9/core/servo_programmer.py) | Scan, re-ID (`1..6`), and configure baud/limits on STS3215 servos cleanly |
| **4. LeRobot AI Studio** | [lerobot_runner.py](RoboStudio_V9/core/lerobot_runner.py) | Calibrate, verify datasets, record episodes, train ACT models (`train_act_wrapper.py`), and run local rollout |
| **5. Raspberry Pi Control** | [pi_control_tab.py](RoboStudio_V9/core/pi_control_tab.py) | Probe Pi hardware, boost CPU to `1800 MHz`, deploy models/calibrations via SFTP, preview cams, run PC GPU server + remote rollout |
| **6. Posing Recording** | [posing_tab.py](RoboStudio_V9/core/posing_tab.py) | Hand-guided trajectory mimicry with direct servo EEPROM calibration (`Homing_Offset` + `Min/Max`) |
| **7. ESP32 Firmware** | [main.cpp](RoboStudio_V9/firmware/esp32_as5600_leader/main.cpp) | One-click compile/flash for the ESP32-C3 magnetic encoder leader + AS5600 health readout |

<details>
<summary><b>⚡ Click to expand V9 Remote GPU & Rollout Stability Engineering Details</b></summary>

- **Chunk & Blend Stability:** `Auto` mode preserves the checkpoint's trained `n_action_steps` (`100`) instead of truncating action horizons, using `refill_seconds=0.60`, `blend_steps=6`, and `blend_weight=0.50`.
- **LeRobot 0.7.0 Compatibility:** Automatically emits `--inference.blend_components` (`shoulder_pan.pos` .. `gripper.pos`) whenever `blend_steps > 0`.
- **Temporal Ensemble Safety Guard:** Local rollout only forces `n_action_steps=1` when `Temporal Ensemble` is enabled **and** the model config is `ACTConfig`.
- **Half-Duplex Bus Resilience:** `FeetechBus.set_torque()` drains servo status replies cleanly, and `ping()` / `read_registers()` retry once to prevent `1 Mbps` half-duplex frame collisions.

</details>

---

## 🎭 Kinesthetic Posing Recording

Built cleanly in [posing_recorder.py](RoboStudio_V9/core/posing_recorder.py) and [posing_tab.py](RoboStudio_V9/core/posing_tab.py) — **100% isolated** from LeRobot's training calibration:

- **Direct Servo EEPROM Calibration (2 Clear Steps):**
  1. **Center = 2048 (`Homing_Offset 0x1F`):** Moves every online joint's midpoint to `~2047/2048` in servo EEPROM so joints never cross the `0 <-> 4095` circular seam during lifts or waves.
  2. **Safe Min/Max Injection (`0x09..0x0C`):** Records physical limits and injects them into EEPROM **only** for joints actually swept (`>= 120` ticks); unmoved joints stay open `(0..4095)` so wrist/auxiliary axes never lock up.
- **5-DOF & 6-DOF Automatic Detection:** Discovers online servo IDs dynamically (e.g., `[1, 2, 3, 4, 5]` on custom 5-motor human-hand builds without faulting on missing ID 6).
- **Smooth Motion Replay:** Pre-writes the current physical pose before enabling torque (eliminating startup snaps), ramps via smoothstep `Soft-Start`, and smoothly bridges `end_pose -> start_pose` during loop playback even when hand positioning varies slightly.

---

## 🛠️ 3D-Printable Wrist Camera Mount

Designed for bare USB camera PCBs (`54.5 × 19.15 mm` board, `14.5 mm` lens barrel, `3× M3` mounting holes) in [generate_wrist_cam_stand.py](RoboStudio_V9/cad/generate_wrist_cam_stand.py) to eliminate plastic shell weight (~50 g saved on wrist payload):

| STL File | Purpose | Fasteners |
| :--- | :--- | :--- |
| [01_SO101_Wrist_Base_Plate.stl](RoboStudio_V9/cad/wrist_cam_stand/01_SO101_Wrist_Base_Plate.stl) | Mounts onto the flat SO-101 wrist top wall (`8.16 mm` hole pitch) | `2x M3 x 8-10mm` + nuts |
| [02_SO101_Pan_Tilt_Riser.stl](RoboStudio_V9/cad/wrist_cam_stand/02_SO101_Pan_Tilt_Riser.stl) | Dual-axis `360°` Pan & Tilt riser arm | `1x M3 x 10-12mm` + `1x M3 x 18-20mm` + nuts |
| [03_CamPCB_Tilt_Cradle.stl](RoboStudio_V9/cad/wrist_cam_stand/03_CamPCB_Tilt_Cradle.stl) | `3.5 mm` standoff cradle for the bare camera PCB | `3x M3 x 8mm` + nuts |
| [ALL_IN_ONE_Print_Plate.stl](RoboStudio_V9/cad/wrist_cam_stand/ALL_IN_ONE_Print_Plate.stl) | Combined ready-to-slice print plate | — |

---

## ⚙️ Hardware Specifications

| Subsystem | Specification | Details |
| :--- | :--- | :--- |
| **Manipulator** | **SO-101 (5-DOF / 6-DOF)** | PETG / Carbon-composite structure, modular wrist & gripper/hand support |
| **Servos** | **Feetech STS3215** | `12V DC`, `1,000,000 baud` half-duplex serial bus, real-time current/temp/load telemetry |
| **Leader Arm** | **ESP32-C3 + 6× AS5600** | Magnetic contactless 12-bit (`0..4095`) absolute angle sensing (`115200 baud`) |
| **Vision** | **Dual UVC MJPG Cameras** | Workspace (`top`/`front`) + Eye-in-Hand (`wrist`) @ `640×480, 30 FPS` |
| **AI Policy** | **ACT (HuggingFace LeRobot)** | Trained on 50+ demos; supports local CUDA & remote TCP chunk streaming (`30 Hz` control) |

---

## ⚡ Quick Start

### 1. Launch RoboStudio V9 (Windows)
Double-click [`RoboStudio_V9/start_v9.bat`](RoboStudio_V9/start_v9.bat) or run from PowerShell:

```powershell
cd RoboStudio_V9
.\start_v9.bat
```

> `start_v9.bat` automatically detects an existing `.venv` (including `..\V2\.venv`) or creates one, installs missing dependencies from [`requirements.txt`](RoboStudio_V9/requirements.txt), and launches `RoboStudio_V9.py`.

### 2. Custom LeRobot Teleoperator Plugin (`ESP32-C3 AS5600 Leader`)
If setting up a fresh Python environment manually:

```bash
pip install -e RoboStudio_V9/lerobot_teleoperator_esp32_leader
```

---

## 📂 Repository Structure

```text
robot-i/
├── README.md                              # Project documentation & architecture overview
├── RoboStudio_V9/                         # ⭐ Latest Production Suite (V9)
│   ├── RoboStudio_V9.py                   # Main 7-tab CustomTkinter cockpit
│   ├── start_v9.bat                       # Smart one-click launcher
│   ├── core/                              # Hardware bus, Pi SSH/SFTP, live cams, posing engine, LeRobot runner
│   ├── cad/                               # Parametric wrist camera PCB mount script + printable STLs
│   ├── config/                            # Cluster nodes, LeRobot profile, posing calib & recordings
│   ├── firmware/esp32_as5600_leader/      # ESP32-C3 AS5600 fast streamer sketch
│   └── lerobot_teleoperator_esp32_leader/ # LeRobot CLI plugin (--teleop.type=esp32_as5600_leader)
├── DOS/                                   # Presentations (AR/EN/RU), VIK dossier, Press Wall & 3D renders
├── Robo_I_Studio_V8/                      # Previous V8 release archive
├── Robo_I_Studio_V7 .. V7.3/              # V7 generation archives
├── v4/, v5/, V1..V3, so101_mvp/           # Historical prototypes & evolution milestones
└── incoder arm/                           # Early ESP32 + AS5600 encoder testbed
```

---

<div align="center">

Built with ❤️ for Embodied AI & accessible robotics — **Robot-i | SO-101**

</div>
