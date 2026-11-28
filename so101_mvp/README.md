# SO-101 Single-Arm AI Studio (v6-mvp)

Lightweight, modular Minimum Viable Prototype to test end-to-end Feetech STS3215 motor communication, teleoperation, fast dataset recording, and local PyTorch imitation learning on **ONE Leader Arm + ONE Follower Arm**.

---

## 📁 Project Structure

```text
so101_mvp/
├── requirements.txt         # Dependencies (customtkinter, pyserial, numpy, opencv-python, torch, matplotlib, Pillow)
├── test_motors.py           # Quick CLI motor diagnostics & position monitor
├── app_mvp.py               # Complete 4-Tab CustomTkinter GUI Studio with E-STOP
├── core/
│   ├── feetech_bus.py       # Thread-safe FeetechBus & MockFeetechBus (STS3215 1Mbps protocol)
│   ├── sources.py           # Pluggable LeaderSource (FeetechServoLeader + ESP32EncoderLeader stub)
│   ├── vision.py            # HSV color/contour object tracker + Blind Joint-Only test mode
│   └── recorder.py          # 30 Hz synchronized episode recorder (.npz in data/)
├── ai/
│   ├── policy.py            # Lightweight ActionChunkingPolicy (~150K params) + TemporalEnsembler
│   └── trainer.py           # Background trainer with state jitter augmentation & live loss
├── data/                    # Recorded trajectory episodes (.npz)
└── models/                  # Exported PyTorch AI policy checkpoints (.pth)
```

---

## 🚀 Quick Start Guide

### 1. Test Motors via Command Line (`test_motors.py`)

Verify physical communication with Feetech STS3215 servos before launching the GUI:

```bash
# 1. Run simulation / mock test
python test_motors.py --port MOCK --dof 6

# 2. Test physical Leader arm (Torque DISABLED, free movement by hand)
python test_motors.py --port COM3 --dof 6 --baud 1000000

# 3. Test physical Follower arm (Torque ENABLED, holds position)
python test_motors.py --port COM4 --dof 6 --baud 1000000 --torque
```

### 2. Launch the AI Studio GUI (`app_mvp.py`)

```bash
python app_mvp.py
```

---

## 🖥️ Studio Tabs & Workflow

1. **Tab 1: Connection & Motors**:
   - Select Leader COM port, Follower COM port, and active joint count (**4, 5, or 6 DOF**).
   - Click **Connect Hardware** (or leave "Mock / Sim Bus" checked to test without hardware).
   - Use **Capture Zero Offset** to calibrate resting pose to center (2048).
   - Toggle **Dir (+1/-1)** to flip motor rotation axes if needed.
   - Click **Start Teleop** to mirror Leader movements directly to Follower in real time.
   - Click **Re-Enable Follower Torque** at any time if torque drops.

2. **Tab 2: Camera & Dataset Recorder**:
   - Preview camera feed and adjust HSV threshold sliders for color tracking.
   - Check **Blind / No-Camera Mode** if testing robot joints without a physical camera.
   - Enter Skill Name (e.g. `pick_and_place`) and press **Spacebar** (or click button) to record episodes.

3. **Tab 3: Fast AI Trainer**:
   - Select recorded skill, set Epochs (default 250), and click **Train AI Brain**.
   - Watch live loss curve update in real time with Gaussian state jitter augmentation.
   - Automatically saves checkpoint into `models/{skill_name}.pth`.

4. **Tab 4: Autonomous Run**:
   - Select and load the trained `.pth` policy.
   - Click **RUN AUTONOMOUS AI** to execute closed-loop Action Chunking with temporal ensembling.
   - Press **E-STOP** (or Esc key) instantly to halt execution and disable torque.
