"""
SO-101 Robotics Studio V5 — All-in-One Desktop GUI Application.
Ultra-lightweight CustomTkinter architecture for Feetech STS3215 Diagnostics,
AS5600 Magnetic Encoder Leader, 1-to-1 & 1-to-2 Teleop, and Physical AI (ACT).
"""

from __future__ import annotations

import json
import logging
import os
import platform
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
except ImportError as e:
    print(f"[ERROR] Required GUI packages not found: {e}")
    sys.exit(1)

from core.bus_manager import BusManager
from core.encoder_leader import EncoderLeaderStreamer
from core.servo_diagnostics import ServoDiagnostics
from core.servo_programmer import ServoProgrammer
from core.teleop_engine import TeleopEngine, TeleopMode, LeaderSource, PRESET_POSES
from core.camera_streamer import DualCameraStreamer
from core.lerobot_bridge import LeRobotBridge
from core.cloud_packager import CloudPackager
from core.env_manager import EnvManager

# Setup logger
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("V5Studio")


class StudioV5App(ctk.CTk):
    """Main V5 desktop application window."""

    def __init__(self, root_dir: Optional[Path | str] = None):
        super().__init__()

        self.root_dir = Path(root_dir) if root_dir else Path(__file__).resolve().parent
        self.config_file = self.root_dir / "config" / "v5_profile.json"
        self.profile = self.load_profile()

        # Core Subsystems
        self.env_mgr = EnvManager(self.root_dir)
        self.f1_bus = BusManager(self.profile.get("follower_1_port", "COM38"), simulate=self.profile.get("simulate", False))
        self.f2_bus = BusManager(self.profile.get("follower_2_port", "COM40"), simulate=self.profile.get("simulate", False))
        self.leader_bus = BusManager(self.profile.get("leader_port", "COM39"), simulate=self.profile.get("simulate", False))
        self.encoder_streamer = EncoderLeaderStreamer(self.profile.get("encoder_port", "COM42"), simulate=self.profile.get("simulate", False))

        self.diagnostics = ServoDiagnostics(self.f1_bus)
        self.programmer = ServoProgrammer(self.f1_bus)
        self.teleop = TeleopEngine(self.f1_bus, self.f2_bus, self.leader_bus, self.encoder_streamer)
        self.cam_streamer = DualCameraStreamer(self.profile.get("top_cam_index", 0), self.profile.get("wrist_cam_index", 1))
        self.lerobot_bridge = LeRobotBridge(self.root_dir)
        self.packager = CloudPackager(self.root_dir)

        # GUI Appearance
        ctk.set_appearance_mode("Dark")
        ctk.set_default_color_theme("blue")
        self.title("SO-101 Robotics Studio V5 — High-Performance Physical AI Suite")
        self.geometry("1220x860")
        self.minsize(1050, 750)

        # GUI State references
        self._slider_vars: Dict[int, ctk.IntVar] = {}
        self._diag_labels: Dict[int, Dict[str, ctk.CTkLabel]] = {}
        self._active_images: Dict[str, Any] = {}

        # Build UI
        self._build_header()
        self._build_tabs()
        self._build_console()

        # Connect logger callback to UI console
        self.lerobot_bridge.set_log_callback(self.log_message)

        # Start periodic GUI telemetry refresh (~5 Hz for UI meters)
        self.after(300, self._periodic_ui_update)

    def load_profile(self) -> Dict[str, Any]:
        defaults = {
            "follower_1_port": "COM38",
            "follower_2_port": "COM40",
            "leader_port": "COM39",
            "encoder_port": "COM42",
            "leader_type": "as5600",
            "teleop_mode": "1_to_1",
            "top_cam_index": 0,
            "wrist_cam_index": 1,
            "simulate": False,
        }
        if self.config_file.exists():
            try:
                with open(self.config_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    defaults.update(data)
            except Exception:
                pass
        return defaults

    def save_profile(self):
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            with open(self.config_file, "w", encoding="utf-8") as f:
                json.dump(self.profile, f, indent=2)
            self.log_message("[OK] Saved V5 Hardware Profile.")
        except Exception as e:
            self.log_message(f"[ERROR] Failed to save profile: {e}")

    # -------------------------------------------------------------------------
    # Layout Builders
    # -------------------------------------------------------------------------

    def _build_header(self):
        hdr = ctk.CTkFrame(self, height=52, corner_radius=0, fg_color="#0f172a")
        hdr.pack(fill="x", side="top")

        lbl_title = ctk.CTkLabel(
            hdr,
            text="🦾 SO-101 Studio V5 | Physical AI & Hardware Suite",
            font=ctk.CTkFont(size=17, weight="bold"),
            text_color="#38bdf8",
        )
        lbl_title.pack(side="left", padx=18, pady=10)

        # Hardware health badges
        self.lbl_bus_status = ctk.CTkLabel(
            hdr, text="BUS: OFFLINE", font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#334155", text_color="#94a3b8", corner_radius=6, padx=10, pady=4
        )
        self.lbl_bus_status.pack(side="right", padx=12, pady=10)

        self.lbl_env_status = ctk.CTkLabel(
            hdr, text="CUDA: DETECTING...", font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#334155", text_color="#cbd5e1", corner_radius=6, padx=10, pady=4
        )
        self.lbl_env_status.pack(side="right", padx=8, pady=10)

    def _build_tabs(self):
        self.tabview = ctk.CTkTabview(self, corner_radius=8)
        self.tabview.pack(fill="both", expand=True, padx=12, pady=(6, 4))

        self.tab_hw = self.tabview.add("🔌 Hardware & Setup")
        self.tab_diag = self.tabview.add("📊 Feetech FD Diagnostics")
        self.tab_teleop = self.tabview.add("🎮 Direct Teleop & Testing")
        self.tab_record = self.tabview.add("📹 Dataset Recording")
        self.tab_train = self.tabview.add("🧠 ACT AI Training")
        self.tab_rollout = self.tabview.add("🚀 Autonomous Rollout")

        self._setup_hw_tab()
        self._setup_diag_tab()
        self._setup_teleop_tab()
        self._setup_record_tab()
        self._setup_train_tab()
        self._setup_rollout_tab()

    def _build_console(self):
        c_frame = ctk.CTkFrame(self, height=120, corner_radius=6, fg_color="#090d16")
        c_frame.pack(fill="x", side="bottom", padx=12, pady=(0, 10))

        bar = ctk.CTkFrame(c_frame, height=24, fg_color="transparent")
        bar.pack(fill="x", padx=8, pady=(4, 0))
        ctk.CTkLabel(bar, text="Console Output & Hardware Events", font=ctk.CTkFont(size=11, weight="bold"), text_color="#64748b").pack(side="left")
        ctk.CTkButton(bar, text="Clear", width=50, height=20, font=ctk.CTkFont(size=10), command=self._clear_console).pack(side="right")

        self.txt_console = ctk.CTkTextbox(c_frame, height=90, font=ctk.CTkFont(family="Consolas", size=11), fg_color="#090d16", text_color="#e2e8f0")
        self.txt_console.pack(fill="both", expand=True, padx=8, pady=4)

    # -------------------------------------------------------------------------
    # Tab 1: Hardware & Setup
    # -------------------------------------------------------------------------

    def _setup_hw_tab(self):
        grid = ctk.CTkFrame(self.tab_hw, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=12, pady=12)

        # Left Column: Serial Ports & Leaders
        col_left = ctk.CTkFrame(grid, fg_color="#1e293b", corner_radius=8)
        col_left.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=4)

        ctk.CTkLabel(col_left, text="Serial Ports & Arms Configuration", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=14, pady=10)

        # Port selectors
        self.opt_f1 = self._create_port_row(col_left, "Follower 1 (Primary Arm):", self.profile["follower_1_port"])
        self.opt_f2 = self._create_port_row(col_left, "Follower 2 (Secondary / 1-to-2):", self.profile["follower_2_port"])
        self.opt_leader = self._create_port_row(col_left, "Motorized Leader (STS3215):", self.profile["leader_port"])
        self.opt_encoder = self._create_port_row(col_left, "AS5600 Magnetic Leader (ESP32-C3):", self.profile["encoder_port"])

        # Leader Source Radio
        ctk.CTkLabel(col_left, text="Active Leader Arm Technology:", font=ctk.CTkFont(size=13, weight="bold"), text_color="#cbd5e1").pack(anchor="w", padx=14, pady=(12, 4))
        self.var_leader_type = ctk.StringVar(value=self.profile["leader_type"])
        ctk.CTkRadioButton(col_left, text="Contactless AS5600 Magnetic Leader (incoder arm - ESP32-C3)", variable=self.var_leader_type, value="as5600", command=self._on_leader_type_changed).pack(anchor="w", padx=20, pady=3)
        ctk.CTkRadioButton(col_left, text="Standard Motorized STS3215 Leader (so101_leader)", variable=self.var_leader_type, value="motorized", command=self._on_leader_type_changed).pack(anchor="w", padx=20, pady=3)

        btn_row = ctk.CTkFrame(col_left, fg_color="transparent")
        btn_row.pack(fill="x", padx=14, pady=14)
        ctk.CTkButton(btn_row, text="🔄 Refresh Ports", command=self._refresh_ports, width=120).pack(side="left", padx=(0, 8))
        ctk.CTkButton(btn_row, text="💾 Save Profile", command=self._save_hw_profile, width=120, fg_color="#059669", hover_color="#047857").pack(side="left")

        # Right Column: Cameras
        col_right = ctk.CTkFrame(grid, fg_color="#1e293b", corner_radius=8)
        col_right.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=4)

        ctk.CTkLabel(col_right, text="Dual-Camera Workstation Feeds", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=14, pady=10)

        c_row = ctk.CTkFrame(col_right, fg_color="transparent")
        c_row.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(c_row, text="Top Cam Index:").pack(side="left", padx=4)
        self.ent_top_cam = ctk.CTkEntry(c_row, width=50)
        self.ent_top_cam.insert(0, str(self.profile["top_cam_index"]))
        self.ent_top_cam.pack(side="left", padx=4)

        ctk.CTkLabel(c_row, text="Wrist Cam Index:").pack(side="left", padx=(14, 4))
        self.ent_wrist_cam = ctk.CTkEntry(c_row, width=50)
        self.ent_wrist_cam.insert(0, str(self.profile["wrist_cam_index"]))
        self.ent_wrist_cam.pack(side="left", padx=4)

        ctk.CTkButton(c_row, text="▶ Preview Feeds", command=self._toggle_cam_preview, width=110, fg_color="#2563eb").pack(side="right", padx=4)

        # Camera Display Boxes
        cam_boxes = ctk.CTkFrame(col_right, fg_color="transparent")
        cam_boxes.pack(fill="both", expand=True, padx=14, pady=8)

        self.box_top = ctk.CTkLabel(cam_boxes, text="[Top Camera Feed]", width=240, height=180, fg_color="#0f172a", corner_radius=6)
        self.box_top.pack(side="left", fill="both", expand=True, padx=(0, 4))

        self.box_wrist = ctk.CTkLabel(cam_boxes, text="[Wrist Camera Feed]", width=240, height=180, fg_color="#0f172a", corner_radius=6)
        self.box_wrist.pack(side="right", fill="both", expand=True, padx=(4, 0))

    def _create_port_row(self, parent, label_text: str, default_val: str) -> ctk.CTkComboBox:
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=4)
        ctk.CTkLabel(row, text=label_text, width=220, anchor="w").pack(side="left")
        combo = ctk.CTkComboBox(row, values=[default_val, "COM1", "COM2", "COM38", "COM39", "COM40", "COM42", "COM43"], width=130)
        combo.set(default_val)
        combo.pack(side="right")
        return combo

    # -------------------------------------------------------------------------
    # Tab 2: Feetech FD Diagnostics & Programmer
    # -------------------------------------------------------------------------

    def _setup_diag_tab(self):
        top_bar = ctk.CTkFrame(self.tab_diag, fg_color="#1e293b", corner_radius=8)
        top_bar.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkButton(top_bar, text="🔍 Connect & Scan Bus (1..15)", command=self._scan_and_connect_bus, fg_color="#0284c7", width=190).pack(side="left", padx=12, pady=10)
        self.lbl_bus_metrics = ctk.CTkLabel(
            top_bar,
            text="Online: 0/6 | Total Current: 0.00 A | Avg Volt: 0.0 V | Max Temp: 0 °C",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#38bdf8",
        )
        self.lbl_bus_metrics.pack(side="left", padx=18)

        # ID Programmer Mini-Box
        prog_box = ctk.CTkFrame(top_bar, fg_color="#0f172a", corner_radius=6)
        prog_box.pack(side="right", padx=12, pady=8)

        ctk.CTkLabel(prog_box, text="ID Prog:", font=ctk.CTkFont(size=11, weight="bold")).pack(side="left", padx=4)
        self.ent_curr_id = ctk.CTkEntry(prog_box, width=40)
        self.ent_curr_id.insert(0, "1")
        self.ent_curr_id.pack(side="left", padx=2)
        ctk.CTkLabel(prog_box, text="→").pack(side="left", padx=2)
        self.ent_new_id = ctk.CTkEntry(prog_box, width=40)
        self.ent_new_id.insert(0, "2")
        self.ent_new_id.pack(side="left", padx=2)
        ctk.CTkButton(prog_box, text="Program", width=65, height=24, command=self._do_program_id, fg_color="#ea580c").pack(side="left", padx=4)

        # 6-Servo Diagnostics Grid
        self.grid_diag = ctk.CTkScrollableFrame(self.tab_diag, fg_color="#1e293b", corner_radius=8)
        self.grid_diag.pack(fill="both", expand=True, padx=12, pady=6)

        # Headers
        h_row = ctk.CTkFrame(self.grid_diag, fg_color="#334155", corner_radius=4)
        h_row.pack(fill="x", padx=4, pady=3)
        cols = ["Servo ID", "Status", "Angle (°)", "Position", "Torque / Load", "Voltage (V)", "Current (mA)", "Temp (°C)", "Fault Flags"]
        widths = [80, 80, 90, 80, 110, 95, 100, 85, 150]
        for c, w in zip(cols, widths):
            ctk.CTkLabel(h_row, text=c, width=w, font=ctk.CTkFont(size=11, weight="bold"), text_color="#cbd5e1").pack(side="left", padx=2)

        # Rows for Servos 1 to 6
        for sid in range(1, 7):
            r = ctk.CTkFrame(self.grid_diag, fg_color="#0f172a", corner_radius=4)
            r.pack(fill="x", padx=4, pady=2)
            self._diag_labels[sid] = {}

            lbl_id = ctk.CTkLabel(r, text=f"Joint {sid}", width=80, font=ctk.CTkFont(size=11, weight="bold"))
            lbl_id.pack(side="left", padx=2)

            lbl_st = ctk.CTkLabel(r, text="OFFLINE", width=80, text_color="#ef4444")
            lbl_st.pack(side="left", padx=2)
            self._diag_labels[sid]["status"] = lbl_st

            lbl_ang = ctk.CTkLabel(r, text="180.0°", width=90)
            lbl_ang.pack(side="left", padx=2)
            self._diag_labels[sid]["angle"] = lbl_ang

            lbl_pos = ctk.CTkLabel(r, text="2048", width=80)
            lbl_pos.pack(side="left", padx=2)
            self._diag_labels[sid]["position"] = lbl_pos

            lbl_load = ctk.CTkLabel(r, text="0.0 %", width=110)
            lbl_load.pack(side="left", padx=2)
            self._diag_labels[sid]["load"] = lbl_load

            lbl_volt = ctk.CTkLabel(r, text="12.0 V", width=95)
            lbl_volt.pack(side="left", padx=2)
            self._diag_labels[sid]["voltage"] = lbl_volt

            lbl_curr = ctk.CTkLabel(r, text="0 mA", width=100)
            lbl_curr.pack(side="left", padx=2)
            self._diag_labels[sid]["current"] = lbl_curr

            lbl_temp = ctk.CTkLabel(r, text="30 °C", width=85)
            lbl_temp.pack(side="left", padx=2)
            self._diag_labels[sid]["temp"] = lbl_temp

            lbl_flags = ctk.CTkLabel(r, text="OK", width=150, text_color="#22c55e")
            lbl_flags.pack(side="left", padx=2)
            self._diag_labels[sid]["flags"] = lbl_flags

    # -------------------------------------------------------------------------
    # Tab 3: Direct Teleop & Testing
    # -------------------------------------------------------------------------

    def _setup_teleop_tab(self):
        container = ctk.CTkFrame(self.tab_teleop, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=12, pady=10)

        # Left: Sliders
        col_sliders = ctk.CTkFrame(container, fg_color="#1e293b", corner_radius=8)
        col_sliders.pack(side="left", fill="both", expand=True, padx=(0, 6))

        ctk.CTkLabel(col_sliders, text="Direct 6-DOF Manual Joint Control", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=14, pady=10)

        joint_names = ["1. Base (Yaw)", "2. Shoulder (Pitch)", "3. Elbow (Pitch)", "4. Wrist Pitch", "5. Wrist Roll", "6. Gripper"]
        for i, name in enumerate(joint_names, start=1):
            s_row = ctk.CTkFrame(col_sliders, fg_color="transparent")
            s_row.pack(fill="x", padx=14, pady=4)

            ctk.CTkLabel(s_row, text=name, width=140, anchor="w").pack(side="left")
            val_var = ctk.IntVar(value=2048)
            self._slider_vars[i] = val_var

            val_lbl = ctk.CTkLabel(s_row, text="2048", width=45)
            val_lbl.pack(side="right", padx=4)

            slider = ctk.CTkSlider(
                s_row, from_=50, to=4045, number_of_steps=400,
                variable=val_var,
                command=lambda val, j_idx=i, lbl=val_lbl: self._on_joint_slider(j_idx, val, lbl),
            )
            slider.pack(side="left", fill="x", expand=True, padx=6)

        # Right: Modes & Poses
        col_ctrl = ctk.CTkFrame(container, width=320, fg_color="#1e293b", corner_radius=8)
        col_ctrl.pack(side="right", fill="y", padx=(6, 0))

        ctk.CTkLabel(col_ctrl, text="Arm Coordination Modes", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=14, pady=10)

        self.var_teleop_mode = ctk.StringVar(value="1_to_1")
        ctk.CTkRadioButton(col_ctrl, text="1-to-1 Mode (1 Leader -> 1 Follower)", variable=self.var_teleop_mode, value="1_to_1", command=self._on_teleop_mode_changed).pack(anchor="w", padx=16, pady=4)
        ctk.CTkRadioButton(col_ctrl, text="1-to-2 Mode (1 Leader -> 2 Followers Simultaneous)", variable=self.var_teleop_mode, value="1_to_2", command=self._on_teleop_mode_changed).pack(anchor="w", padx=16, pady=4)

        ctk.CTkLabel(col_ctrl, text="Hardware Passthrough (Live Mirror):", font=ctk.CTkFont(size=13, weight="bold"), text_color="#cbd5e1").pack(anchor="w", padx=14, pady=(14, 4))
        self.btn_passthrough = ctk.CTkButton(col_ctrl, text="▶ Start Hardware Passthrough", command=self._toggle_passthrough, fg_color="#2563eb", height=32)
        self.btn_passthrough.pack(fill="x", padx=14, pady=4)

        ctk.CTkLabel(col_ctrl, text="Preset Robotics Poses:", font=ctk.CTkFont(size=13, weight="bold"), text_color="#cbd5e1").pack(anchor="w", padx=14, pady=(14, 4))
        p_frame = ctk.CTkFrame(col_ctrl, fg_color="transparent")
        p_frame.pack(fill="x", padx=10, pady=2)
        for pose in PRESET_POSES.keys():
            ctk.CTkButton(p_frame, text=pose, width=90, height=26, command=lambda p=pose: self._apply_pose(p)).pack(side="left", padx=2, pady=2)

        # Big Red E-Stop
        ctk.CTkButton(col_ctrl, text="🛑 EMERGENCY STOP (E-STOP)", fg_color="#dc2626", hover_color="#b91c1c", font=ctk.CTkFont(size=13, weight="bold"), height=42, command=self._do_estop).pack(fill="x", padx=14, pady=(24, 10))

    # -------------------------------------------------------------------------
    # Tab 4: Dataset Recording
    # -------------------------------------------------------------------------

    def _setup_record_tab(self):
        f = ctk.CTkFrame(self.tab_record, fg_color="#1e293b", corner_radius=8)
        f.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(f, text="LeRobot / ACT Dataset Recording Studio", font=ctk.CTkFont(size=15, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=16, pady=12)

        row1 = ctk.CTkFrame(f, fg_color="transparent")
        row1.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(row1, text="Single Task Name:", width=150, anchor="w").pack(side="left")
        self.ent_task_name = ctk.CTkEntry(row1, width=380)
        self.ent_task_name.insert(0, "Pick the target object and place it into the box")
        self.ent_task_name.pack(side="left", padx=6)

        row2 = ctk.CTkFrame(f, fg_color="transparent")
        row2.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(row2, text="Number of Episodes:", width=150, anchor="w").pack(side="left")
        self.ent_episodes = ctk.CTkEntry(row2, width=80)
        self.ent_episodes.insert(0, "50")
        self.ent_episodes.pack(side="left", padx=6)

        ctk.CTkLabel(row2, text="FPS:").pack(side="left", padx=(20, 6))
        self.ent_fps = ctk.CTkEntry(row2, width=60)
        self.ent_fps.insert(0, "30")
        self.ent_fps.pack(side="left", padx=6)

        row_btn = ctk.CTkFrame(f, fg_color="transparent")
        row_btn.pack(fill="x", padx=16, pady=16)
        self.btn_record = ctk.CTkButton(row_btn, text="🔴 Start Episode Recording", fg_color="#dc2626", hover_color="#b91c1c", font=ctk.CTkFont(size=13, weight="bold"), height=36, command=self._do_record)
        self.btn_record.pack(side="left", padx=(0, 10))
        ctk.CTkButton(row_btn, text="⏹ Stop Recording", command=self._stop_cli, width=120, height=36).pack(side="left")

    # -------------------------------------------------------------------------
    # Tab 5: ACT AI Training
    # -------------------------------------------------------------------------

    def _setup_train_tab(self):
        f = ctk.CTkFrame(self.tab_train, fg_color="#1e293b", corner_radius=8)
        f.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(f, text="Action Chunking with Transformers (ACT) Training & Cloud Packager", font=ctk.CTkFont(size=15, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=16, pady=12)

        r1 = ctk.CTkFrame(f, fg_color="transparent")
        r1.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(r1, text="Batch Size:").pack(side="left", padx=4)
        self.ent_batch = ctk.CTkEntry(r1, width=60)
        self.ent_batch.insert(0, "8")
        self.ent_batch.pack(side="left", padx=6)

        ctk.CTkLabel(r1, text="Training Steps:").pack(side="left", padx=(20, 4))
        self.ent_steps = ctk.CTkEntry(r1, width=80)
        self.ent_steps.insert(0, "20000")
        self.ent_steps.pack(side="left", padx=6)

        r_btn = ctk.CTkFrame(f, fg_color="transparent")
        r_btn.pack(fill="x", padx=16, pady=14)
        self.btn_train = ctk.CTkButton(r_btn, text="⚡ Launch Local ACT Training (TF32 Enabled)", fg_color="#059669", hover_color="#047857", height=36, command=self._do_train)
        self.btn_train.pack(side="left", padx=(0, 10))
        ctk.CTkButton(r_btn, text="⏹ Stop Training", command=self._stop_cli, width=120, height=36).pack(side="left", padx=(0, 10))

        # Cloud Packager Box
        box_cloud = ctk.CTkFrame(f, fg_color="#0f172a", corner_radius=6)
        box_cloud.pack(fill="x", padx=16, pady=16)
        ctk.CTkLabel(box_cloud, text="Remote Cloud GPU Training (RTX 4090 / A100):", font=ctk.CTkFont(size=13, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=12, pady=8)
        ctk.CTkButton(box_cloud, text="📦 Compress Dataset to ZIP for Cloud GPU", command=self._pack_cloud_zip, fg_color="#2563eb").pack(side="left", padx=12, pady=(0, 12))

    # -------------------------------------------------------------------------
    # Tab 6: Autonomous Rollout
    # -------------------------------------------------------------------------

    def _setup_rollout_tab(self):
        f = ctk.CTkFrame(self.tab_rollout, fg_color="#1e293b", corner_radius=8)
        f.pack(fill="both", expand=True, padx=12, pady=12)

        ctk.CTkLabel(f, text="Autonomous Physical Policy Execution", font=ctk.CTkFont(size=15, weight="bold"), text_color="#38bdf8").pack(anchor="w", padx=16, pady=12)

        r1 = ctk.CTkFrame(f, fg_color="transparent")
        r1.pack(fill="x", padx=16, pady=6)
        ctk.CTkLabel(r1, text="Model Checkpoint:").pack(side="left", padx=4)
        self.opt_models = ctk.CTkComboBox(r1, values=["outputs/train/act_4090", "outputs/train/act_so101_pick_place"], width=320)
        self.opt_models.pack(side="left", padx=6)

        r_btn = ctk.CTkFrame(f, fg_color="transparent")
        r_btn.pack(fill="x", padx=16, pady=14)
        self.btn_rollout = ctk.CTkButton(r_btn, text="🚀 Start Autonomous Robot Rollout", fg_color="#7c3aed", hover_color="#6d28d9", height=38, font=ctk.CTkFont(size=13, weight="bold"), command=self._do_rollout)
        self.btn_rollout.pack(side="left", padx=(0, 10))
        ctk.CTkButton(r_btn, text="🛑 Emergency Stop", command=self._do_estop, fg_color="#dc2626", hover_color="#b91c1c", width=140, height=38).pack(side="left")

    # -------------------------------------------------------------------------
    # Event Handlers & Callbacks
    # -------------------------------------------------------------------------

    def log_message(self, msg: str):
        self.txt_console.insert("end", f"{msg}\n")
        self.txt_console.see("end")

    def _clear_console(self):
        self.txt_console.delete("1.0", "end")

    def _refresh_ports(self):
        ports = [p["port"] for p in self.env_mgr.list_serial_ports()]
        if not ports:
            ports = ["No Ports Found"]
        self.opt_f1.configure(values=ports)
        self.opt_f2.configure(values=ports)
        self.opt_leader.configure(values=ports)
        self.opt_encoder.configure(values=ports)
        self.log_message(f"[INFO] Discovered serial ports: {ports}")

    def _save_hw_profile(self):
        self.profile["follower_1_port"] = self.opt_f1.get()
        self.profile["follower_2_port"] = self.opt_f2.get()
        self.profile["leader_port"] = self.opt_leader.get()
        self.profile["encoder_port"] = self.opt_encoder.get()
        self.profile["leader_type"] = self.var_leader_type.get()
        self.profile["top_cam_index"] = int(self.ent_top_cam.get())
        self.profile["wrist_cam_index"] = int(self.ent_wrist_cam.get())
        self.save_profile()

    def _on_leader_type_changed(self):
        l_type = self.var_leader_type.get()
        self.teleop.leader_source = LeaderSource.ENCODER_AS5600 if l_type == "as5600" else LeaderSource.MOTORIZED
        self.log_message(f"[INFO] Active Leader arm set to: {self.teleop.leader_source.value}")

    def _on_teleop_mode_changed(self):
        m = self.var_teleop_mode.get()
        self.teleop.teleop_mode = TeleopMode.ONE_TO_TWO if m == "1_to_2" else TeleopMode.ONE_TO_ONE
        self.log_message(f"[INFO] Teleoperation coordination mode set to: {self.teleop.teleop_mode.value}")

    def _toggle_passthrough(self):
        if self.teleop.is_passthrough_active():
            self.teleop.stop_passthrough()
            self.btn_passthrough.configure(text="▶ Start Hardware Passthrough", fg_color="#2563eb")
            self.log_message("[INFO] Hardware passthrough stopped.")
        else:
            # Ensure bus/streamer started
            if self.teleop.leader_source == LeaderSource.ENCODER_AS5600:
                self.encoder_streamer.port = self.opt_encoder.get()
                self.encoder_streamer.start()
            self.f1_bus.port = self.opt_f1.get()
            self.f1_bus.open()
            if self.teleop.teleop_mode == TeleopMode.ONE_TO_TWO:
                self.f2_bus.port = self.opt_f2.get()
                self.f2_bus.open()

            self.teleop.start_passthrough(rate_hz=40.0)
            self.btn_passthrough.configure(text="⏹ Stop Hardware Passthrough", fg_color="#dc2626")
            self.log_message("[OK] Hardware passthrough running at 40 Hz.")

    def _on_joint_slider(self, joint_idx: int, value: float, lbl: ctk.CTkLabel):
        pos = int(value)
        lbl.configure(text=str(pos))
        self.teleop.set_joint_position(joint_idx, pos)

    def _apply_pose(self, pose_name: str):
        if pose_name in PRESET_POSES:
            pose = PRESET_POSES[pose_name]
            for sid, val in pose.items():
                if sid in self._slider_vars:
                    self._slider_vars[sid].set(val)
            self.teleop.apply_preset(pose_name)
            self.log_message(f"[POSE] Moved to: {pose_name}")

    def _do_estop(self):
        self.teleop.emergency_stop()
        self.lerobot_bridge.stop()
        self.btn_passthrough.configure(text="▶ Start Hardware Passthrough", fg_color="#2563eb")
        self.log_message("[E-STOP] Emergency Stop triggered. All arm torques cut.")

    def _toggle_cam_preview(self):
        res = self.cam_streamer.start_both()
        self.log_message(f"[CAMERA] Started camera workers: Top={res['top']}, Wrist={res['wrist']}")

    def _scan_and_connect_bus(self):
        self.f1_bus.port = self.opt_f1.get()
        if self.f1_bus.open():
            found = self.f1_bus.scan_bus(max_id=15)
            self.log_message(f"[BUS] Responding Servo IDs on {self.f1_bus.port}: {found}")
            self.diagnostics.servo_ids = found if found else [1, 2, 3, 4, 5, 6]
            self.diagnostics.start_polling(interval=0.08)
            self.lbl_bus_status.configure(text=f"BUS: {self.f1_bus.port} OK", fg_color="#059669", text_color="#ffffff")
        else:
            self.log_message(f"[ERROR] Could not open {self.f1_bus.port}")

    def _do_program_id(self):
        try:
            curr_id = int(self.ent_curr_id.get())
            new_id = int(self.ent_new_id.get())
            ok, msg = self.programmer.program_id(curr_id, new_id)
            if ok:
                self.log_message(f"[PROGRAMMER OK] {msg}")
            else:
                self.log_message(f"[PROGRAMMER FAIL] {msg}")
        except Exception as e:
            self.log_message(f"[PROGRAMMER ERROR] {e}")

    def _do_record(self):
        cmd = self.lerobot_bridge.build_record_command(
            task_name=self.ent_task_name.get(),
            num_episodes=int(self.ent_episodes.get()),
            follower_port=self.opt_f1.get(),
            leader_port=self.opt_leader.get(),
            top_idx=int(self.ent_top_cam.get()),
            wrist_idx=int(self.ent_wrist_cam.get()),
            fps=int(self.ent_fps.get()),
        )
        self.lerobot_bridge.launch(cmd)

    def _do_train(self):
        cmd = self.lerobot_bridge.build_train_command(
            dataset_path=str(self.root_dir / "datasets" / "so101_pick_place"),
            batch_size=int(self.ent_batch.get()),
            training_steps=int(self.ent_steps.get()),
        )
        self.lerobot_bridge.launch(cmd)

    def _do_rollout(self):
        ckpt = self.opt_models.get()
        cmd = self.lerobot_bridge.build_rollout_command(
            checkpoint_path=ckpt,
            follower_port=self.opt_f1.get(),
            top_idx=int(self.ent_top_cam.get()),
            wrist_idx=int(self.ent_wrist_cam.get()),
        )
        self.lerobot_bridge.launch(cmd)

    def _stop_cli(self):
        self.lerobot_bridge.stop()
        self.log_message("[CLI] Subprocess terminated.")

    def _pack_cloud_zip(self):
        d_dir = self.root_dir / "datasets" / "so101_pick_place"
        ok, msg = self.packager.pack_dataset(d_dir)
        self.log_message(f"[CLOUD PACKAGER] {msg}")

    # -------------------------------------------------------------------------
    # Periodic Telemetry UI Refresh
    # -------------------------------------------------------------------------

    def _periodic_ui_update(self):
        try:
            # Update Diagnostics Grid
            snap = self.diagnostics.get_snapshot()
            servos = snap["servos"]
            self.lbl_bus_metrics.configure(
                text=f"Online: {snap['online_count']}/{snap['total_count']} | Current: {snap['total_current_a']} A | Avg Volt: {snap['avg_voltage']} V | Max Temp: {snap['max_temp_c']} °C"
            )

            for sid, sdata in servos.items():
                if sid in self._diag_labels:
                    row_labels = self._diag_labels[sid]
                    if sdata["online"]:
                        row_labels["status"].configure(text="ONLINE", text_color="#22c55e")
                        row_labels["angle"].configure(text=f"{sdata['angle_deg']}°")
                        row_labels["position"].configure(text=str(sdata["position"]))
                        row_labels["load"].configure(text=f"{sdata['torque_pct']} %")
                        row_labels["voltage"].configure(text=f"{sdata['voltage']} V")
                        row_labels["current"].configure(text=f"{sdata['current_ma']} mA")
                        row_labels["temp"].configure(text=f"{sdata['temp_c']} °C")

                        flags = []
                        if sdata["is_overheat"]: flags.append("OVERHEAT")
                        if sdata["is_overload"]: flags.append("OVERLOAD")
                        if sdata["is_voltage_err"]: flags.append("VOLT_ERR")
                        row_labels["flags"].configure(text=" / ".join(flags) if flags else "OK", text_color="#ef4444" if flags else "#22c55e")
                    else:
                        row_labels["status"].configure(text="OFFLINE", text_color="#ef4444")

            # Update System Status
            sys_info = self.env_mgr.get_system_summary()
            if sys_info["has_cuda"]:
                self.lbl_env_status.configure(text=f"CUDA: {sys_info['cuda_device'][:14]}", fg_color="#059669")
            else:
                self.lbl_env_status.configure(text="CPU ONLY", fg_color="#b45309")

        except Exception as e:
            logger.debug(f"UI update tick note: {e}")

        # Reschedule next tick (200 ms = 5 Hz)
        self.after(200, self._periodic_ui_update)


def main():
    app = StudioV5App()
    app.mainloop()


if __name__ == "__main__":
    main()
