import os
import sys
import time
import glob
import threading
import numpy as np
import customtkinter as ctk
from PIL import Image, ImageTk
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import torch

from core.feetech_bus import FeetechBus, MockFeetechBus
from core.sources import FeetechServoLeader
from core.vision import ObjectTracker
from core.recorder import EpisodeRecorder
from ai.policy import ActionChunkingPolicy, TemporalEnsembler
from ai.trainer import FastTrainer

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class SO101App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("SO-101 Single-Arm AI Studio (v6-mvp)")
        self.geometry("1100x820")
        self.minsize(980, 750)

        # Config / State
        self.dof_var = ctk.IntVar(value=6)
        self.mock_mode_var = ctk.BooleanVar(value=True) # Default to mock mode for instant safety
        self.leader_port_var = ctk.StringVar(value="MOCK")
        self.follower_port_var = ctk.StringVar(value="MOCK")
        self.skill_name_var = ctk.StringVar(value="box_pick_place")
        self.epochs_var = ctk.IntVar(value=250)

        # Hardware Objects
        self.leader_source = None
        self.follower_bus = None
        self.vision_tracker = ObjectTracker(camera_index=0, no_camera_mode=True)
        self.recorder = EpisodeRecorder(data_root="data")
        
        # Runtime Flags
        self.is_connected = False
        self.teleop_active = False
        self.autonomous_active = False
        self.stop_requested = False

        # Telemetry
        self.loop_hz = 0.0
        self.tx_bytes = 0
        self.rx_bytes = 0
        self.last_leader_positions = {}
        self.last_follower_positions = {}

        # AI Runtime
        self.loaded_policy = None
        self.ensembler = None
        self.trainer = None

        self._setup_ui()
        self._start_threads()

    def _setup_ui(self):
        # Top Bar: Header, E-STOP & Telemetry
        top_frame = ctk.CTkFrame(self, height=60, corner_radius=6, fg_color="#181a1f")
        top_frame.pack(fill="x", padx=10, pady=(10, 5))

        title_lbl = ctk.CTkLabel(
            top_frame,
            text="⚡ SO-101 AI STUDIO",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#38bdf8"
        )
        title_lbl.pack(side="left", padx=15)

        sub_lbl = ctk.CTkLabel(
            top_frame,
            text="(v6-mvp | Feetech STS3215 STS Bus)",
            font=ctk.CTkFont(size=12),
            text_color="#94a3b8"
        )
        sub_lbl.pack(side="left", padx=5)

        # Telemetry Label
        self.telemetry_lbl = ctk.CTkLabel(
            top_frame,
            text="Hz: 0.0 | TX: 0 B | RX: 0 B | Teleop: OFF",
            font=ctk.CTkFont(family="Consolas", size=13),
            text_color="#e2e8f0"
        )
        self.telemetry_lbl.pack(side="left", expand=True)

        # Big Red E-STOP Button
        self.estop_btn = ctk.CTkButton(
            top_frame,
            text="🚨 E-STOP",
            fg_color="#dc2626",
            hover_color="#b91c1c",
            font=ctk.CTkFont(size=16, weight="bold"),
            width=130,
            height=40,
            command=self.emergency_stop
        )
        self.estop_btn.pack(side="right", padx=15, pady=8)

        # Main Tabview
        self.tabview = ctk.CTkTabview(self)
        self.tabview.pack(fill="both", expand=True, padx=10, pady=5)

        self.tab_conn = self.tabview.add("1. Connection & Motors")
        self.tab_cam = self.tabview.add("2. Camera & Dataset Recorder")
        self.tab_train = self.tabview.add("3. Fast AI Trainer")
        self.tab_auto = self.tabview.add("4. Autonomous Run")

        self._build_tab_conn()
        self._build_tab_cam()
        self._build_tab_train()
        self._build_tab_auto()

        # Keyboard shortcuts
        self.bind("<space>", lambda event: self._toggle_record_spacebar())
        self.bind("<Escape>", lambda event: self.emergency_stop())

    # ---------------- TAB 1: CONNECTION & MOTORS ----------------
    def _build_tab_conn(self):
        f = self.tab_conn
        
        # Settings Row
        settings_frame = ctk.CTkFrame(f)
        settings_frame.pack(fill="x", padx=10, pady=10)

        # COM Port detection
        import serial.tools.list_ports
        available_ports = [p.device for p in serial.tools.list_ports.comports()] or ["COM3", "COM4"]
        available_ports.append("MOCK")

        ctk.CTkLabel(settings_frame, text="Leader Port:").grid(row=0, column=0, padx=6, pady=6, sticky="e")
        self.leader_port_combo = ctk.CTkComboBox(settings_frame, values=available_ports, variable=self.leader_port_var, width=110)
        self.leader_port_combo.grid(row=0, column=1, padx=6, pady=6)

        ctk.CTkLabel(settings_frame, text="Follower Port:").grid(row=0, column=2, padx=6, pady=6, sticky="e")
        self.follower_port_combo = ctk.CTkComboBox(settings_frame, values=available_ports, variable=self.follower_port_var, width=110)
        self.follower_port_combo.grid(row=0, column=3, padx=6, pady=6)

        ctk.CTkLabel(settings_frame, text="DOF Joints:").grid(row=0, column=4, padx=6, pady=6, sticky="e")
        dof_combo = ctk.CTkSegmentedButton(settings_frame, values=["4 DOF", "5 DOF", "6 DOF"],
                                           command=self._on_dof_change)
        dof_combo.set("6 DOF")
        dof_combo.grid(row=0, column=5, padx=6, pady=6)

        mock_chk = ctk.CTkCheckBox(settings_frame, text="Mock / Sim Bus", variable=self.mock_mode_var,
                                   command=self._on_mock_toggle)
        mock_chk.grid(row=0, column=6, padx=15, pady=6)

        # Connection Action Row
        btn_frame = ctk.CTkFrame(f)
        btn_frame.pack(fill="x", padx=10, pady=5)

        self.connect_btn = ctk.CTkButton(btn_frame, text="Connect Hardware", fg_color="#2563eb", command=self.toggle_connect)
        self.connect_btn.pack(side="left", padx=10, pady=10)

        self.teleop_btn = ctk.CTkButton(btn_frame, text="Start Teleop", fg_color="#16a34a", state="disabled", command=self.toggle_teleop)
        self.teleop_btn.pack(side="left", padx=10, pady=10)

        self.re_torque_btn = ctk.CTkButton(btn_frame, text="Re-Enable Follower Torque", fg_color="#0891b2", state="disabled", command=self.reenable_follower_torque)
        self.re_torque_btn.pack(side="left", padx=10, pady=10)

        self.zero_btn = ctk.CTkButton(btn_frame, text="Capture Zero Offset", fg_color="#475569", state="disabled", command=self.capture_zero_offsets)
        self.zero_btn.pack(side="left", padx=10, pady=10)

        # Live Joint Position Monitors & Direction Flips
        self.joints_container = ctk.CTkFrame(f)
        self.joints_container.pack(fill="both", expand=True, padx=10, pady=10)

        ctk.CTkLabel(self.joints_container, text="Active Joints Monitor (Leader -> Follower)", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=10, pady=5)

        self.joint_rows = []
        for j_id in range(1, 7):
            row_frame = ctk.CTkFrame(self.joints_container, fg_color="#1e293b")
            row_frame.pack(fill="x", padx=10, pady=4)

            lbl = ctk.CTkLabel(row_frame, text=f"Joint {j_id} (ID {j_id}):", width=100, anchor="w", font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=8)

            leader_val_lbl = ctk.CTkLabel(row_frame, text="L: ----", width=90, font=ctk.CTkFont(family="Consolas"))
            leader_val_lbl.pack(side="left", padx=4)

            bar = ctk.CTkProgressBar(row_frame, width=320)
            bar.set(0.5)
            bar.pack(side="left", padx=10)

            foll_val_lbl = ctk.CTkLabel(row_frame, text="F: ----", width=90, font=ctk.CTkFont(family="Consolas"))
            foll_val_lbl.pack(side="left", padx=4)

            dir_btn = ctk.CTkButton(row_frame, text="Dir (+1)", width=75, fg_color="#334155",
                                    command=lambda i=j_id: self._toggle_joint_dir(i))
            dir_btn.pack(side="left", padx=8)

            self.joint_rows.append({
                "frame": row_frame,
                "leader_lbl": leader_val_lbl,
                "bar": bar,
                "foll_lbl": foll_val_lbl,
                "dir_btn": dir_btn
            })

    def _on_dof_change(self, val):
        count = int(val.split()[0])
        self.dof_var.set(count)
        for i, row in enumerate(self.joint_rows):
            if i < count:
                row["frame"].pack(fill="x", padx=10, pady=4)
            else:
                row["frame"].pack_forget()

    def _on_mock_toggle(self):
        if self.mock_mode_var.get():
            self.leader_port_var.set("MOCK")
            self.follower_port_var.set("MOCK")

    def _toggle_joint_dir(self, joint_id: int):
        if self.leader_source:
            self.leader_source.toggle_direction(joint_id)
            current_dir = self.leader_source.directions.get(joint_id, 1)
            btn = self.joint_rows[joint_id - 1]["dir_btn"]
            btn.configure(text=f"Dir ({'+1' if current_dir == 1 else '-1'})")

    # ---------------- TAB 2: CAMERA & RECORDER ----------------
    def _build_tab_cam(self):
        f = self.tab_cam
        top_row = ctk.CTkFrame(f)
        top_row.pack(fill="both", expand=True, padx=10, pady=10)

        # Left Column: Video Preview
        left_col = ctk.CTkFrame(top_row)
        left_col.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        self.cam_preview_lbl = ctk.CTkLabel(left_col, text="Camera Preview (Starting...)", width=320, height=240, fg_color="#0f172a")
        self.cam_preview_lbl.pack(padx=10, pady=10)

        self.cam_state_lbl = ctk.CTkLabel(left_col, text="Tracker State: [cx: 0.50, cy: 0.50, detected: 0]", font=ctk.CTkFont(family="Consolas", size=12))
        self.cam_state_lbl.pack(padx=10, pady=5)

        cam_toggle_row = ctk.CTkFrame(left_col)
        cam_toggle_row.pack(fill="x", padx=10, pady=5)
        
        self.blind_mode_chk = ctk.CTkCheckBox(cam_toggle_row, text="Blind / No-Camera Mode", command=self._toggle_blind_mode)
        self.blind_mode_chk.select()
        self.blind_mode_chk.pack(side="left", padx=10, pady=5)

        # Right Column: HSV Sliders
        right_col = ctk.CTkFrame(top_row)
        right_col.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        ctk.CTkLabel(right_col, text="HSV Color Tracker Tuner", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=10, pady=5)
        
        self.hsv_sliders = {}
        for name, default_val, max_val in [
            ("H_MIN", 5, 179), ("H_MAX", 25, 179),
            ("S_MIN", 120, 255), ("S_MAX", 255, 255),
            ("V_MIN", 100, 255), ("V_MAX", 255, 255)
        ]:
            s_row = ctk.CTkFrame(right_col, fg_color="transparent")
            s_row.pack(fill="x", padx=10, pady=2)
            lbl = ctk.CTkLabel(s_row, text=f"{name}: {default_val}", width=90, anchor="w")
            lbl.pack(side="left")
            slider = ctk.CTkSlider(s_row, from_=0, to=max_val, number_of_steps=max_val,
                                  command=lambda val, l=lbl, n=name: self._on_hsv_slider(n, val, l))
            slider.set(default_val)
            slider.pack(side="right", fill="x", expand=True, padx=5)
            self.hsv_sliders[name] = slider

        # Bottom Recorder Bar
        rec_frame = ctk.CTkFrame(f, fg_color="#1e293b")
        rec_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(rec_frame, text="Skill Name:").pack(side="left", padx=10, pady=10)
        self.skill_entry = ctk.CTkEntry(rec_frame, textvariable=self.skill_name_var, width=180)
        self.skill_entry.pack(side="left", padx=5, pady=10)

        self.record_btn = ctk.CTkButton(
            rec_frame,
            text="🔴 RECORD EPISODE [SPACE]",
            fg_color="#ef4444",
            hover_color="#dc2626",
            font=ctk.CTkFont(weight="bold"),
            command=self.toggle_record
        )
        self.record_btn.pack(side="left", padx=15, pady=10)

        self.ep_counter_lbl = ctk.CTkLabel(rec_frame, text="Saved Episodes: 0", font=ctk.CTkFont(size=14, weight="bold"), text_color="#38bdf8")
        self.ep_counter_lbl.pack(side="left", padx=15, pady=10)

        self._refresh_ep_counter()

    def _toggle_blind_mode(self):
        is_blind = self.blind_mode_chk.get()
        self.vision_tracker.no_camera_mode = bool(is_blind)

    def _on_hsv_slider(self, name, val, lbl):
        lbl.configure(text=f"{name}: {int(val)}")
        if hasattr(self, "hsv_sliders") and len(self.hsv_sliders) == 6:
            self.vision_tracker.set_hsv_bounds(
                self.hsv_sliders["H_MIN"].get(), self.hsv_sliders["S_MIN"].get(), self.hsv_sliders["V_MIN"].get(),
                self.hsv_sliders["H_MAX"].get(), self.hsv_sliders["S_MAX"].get(), self.hsv_sliders["V_MAX"].get()
            )

    def _refresh_ep_counter(self):
        skill = self.skill_name_var.get().strip() or "box_pick_place"
        count = self.recorder.get_episode_count(skill)
        self.ep_counter_lbl.configure(text=f"Saved Episodes ({skill}): {count}")

    def _toggle_record_spacebar(self):
        # Trigger record toggle from spacebar
        self.toggle_record()

    def toggle_record(self):
        if not self.recorder.is_recording:
            skill = self.skill_name_var.get().strip() or "box_pick_place"
            self.recorder.start_episode(skill)
            self.record_btn.configure(text="⏹ STOP & SAVE [SPACE]", fg_color="#10b981", hover_color="#059669")
        else:
            saved_path = self.recorder.stop_and_save()
            self.record_btn.configure(text="🔴 RECORD EPISODE [SPACE]", fg_color="#ef4444", hover_color="#dc2626")
            self._refresh_ep_counter()

    # ---------------- TAB 3: FAST AI TRAINER ----------------
    def _build_tab_train(self):
        f = self.tab_train
        ctrl_frame = ctk.CTkFrame(f)
        ctrl_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(ctrl_frame, text="Select Skill:").pack(side="left", padx=8, pady=8)
        self.train_skill_combo = ctk.CTkComboBox(ctrl_frame, values=["box_pick_place"], variable=self.skill_name_var)
        self.train_skill_combo.pack(side="left", padx=8, pady=8)

        ctk.CTkLabel(ctrl_frame, text="Epochs:").pack(side="left", padx=8, pady=8)
        self.epochs_entry = ctk.CTkEntry(ctrl_frame, textvariable=self.epochs_var, width=80)
        self.epochs_entry.pack(side="left", padx=8, pady=8)

        self.start_train_btn = ctk.CTkButton(ctrl_frame, text="🧠 TRAIN AI BRAIN", fg_color="#7c3aed", hover_color="#6d28d9", command=self.start_training)
        self.start_train_btn.pack(side="left", padx=15, pady=8)

        self.train_status_lbl = ctk.CTkLabel(ctrl_frame, text="Ready to train.", font=ctk.CTkFont(size=12))
        self.train_status_lbl.pack(side="left", padx=10, pady=8)

        # Matplotlib Live Loss Figure
        plot_frame = ctk.CTkFrame(f)
        plot_frame.pack(fill="both", expand=True, padx=10, pady=5)

        self.fig, self.ax = plt.subplots(figsize=(6, 3.5), facecolor="#0f172a")
        self.ax.set_facecolor("#1e293b")
        self.ax.set_title("Live Training Loss Curve", color="#38bdf8")
        self.ax.tick_params(colors="#94a3b8")
        self.ax.grid(True, color="#334155")
        for spine in self.ax.spines.values():
            spine.set_color("#334155")

        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)

    def start_training(self):
        skill = self.skill_name_var.get().strip()
        epochs = self.epochs_var.get()
        dof = self.dof_var.get()

        self.train_status_lbl.configure(text=f"Training {skill} ({epochs} epochs)...")
        self.start_train_btn.configure(state="disabled")

        self.trainer = FastTrainer(skill_name=skill, dof=dof, epochs=epochs, lr=1e-3)
        self.trainer.start_training(
            on_epoch_done=self._on_epoch_done,
            on_complete=self._on_train_complete
        )

    def _on_epoch_done(self, epoch, loss):
        if epoch % 5 == 0 or epoch == 1:
            self.after(0, lambda: self._update_plot(epoch, loss))

    def _update_plot(self, epoch, loss):
        if not self.trainer:
            return
        self.train_status_lbl.configure(text=f"Epoch {epoch}/{self.epochs_var.get()} | Loss: {loss:.5f}")
        self.ax.clear()
        self.ax.set_facecolor("#1e293b")
        self.ax.set_title(f"Live Training Loss ({self.skill_name_var.get()})", color="#38bdf8")
        self.ax.tick_params(colors="#94a3b8")
        self.ax.grid(True, color="#334155")
        for spine in self.ax.spines.values():
            spine.set_color("#334155")

        losses = self.trainer.loss_history
        self.ax.plot(range(1, len(losses) + 1), losses, color="#38bdf8", linewidth=2)
        self.canvas.draw_idle()

    def _on_train_complete(self, model_path):
        def _cb():
            self.start_train_btn.configure(state="normal")
            if model_path:
                self.train_status_lbl.configure(text=f"Training Complete! Saved to {os.path.basename(model_path)}")
                self._refresh_models_list()
            else:
                self.train_status_lbl.configure(text="Training Failed or Canceled (no data).")
        self.after(0, _cb)

    # ---------------- TAB 4: AUTONOMOUS AI RUN ----------------
    def _build_tab_auto(self):
        f = self.tab_auto
        ctrl_frame = ctk.CTkFrame(f)
        ctrl_frame.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(ctrl_frame, text="Trained Model:").pack(side="left", padx=8, pady=8)
        self.model_combo = ctk.CTkComboBox(ctrl_frame, values=["(No models yet)"], width=200)
        self.model_combo.pack(side="left", padx=8, pady=8)

        load_btn = ctk.CTkButton(ctrl_frame, text="Load Policy", width=100, command=self.load_selected_policy)
        load_btn.pack(side="left", padx=8, pady=8)

        self.auto_btn = ctk.CTkButton(
            ctrl_frame,
            text="🚀 RUN AUTONOMOUS AI",
            fg_color="#059669",
            hover_color="#047857",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self.toggle_autonomous
        )
        self.auto_btn.pack(side="left", padx=20, pady=8)

        self._refresh_models_list()

        # Autonomous predicted joint bars
        bars_container = ctk.CTkFrame(f)
        bars_container.pack(fill="both", expand=True, padx=10, pady=10)
        ctk.CTkLabel(bars_container, text="Autonomous Target Prediction vs Actual Execution", font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=10, pady=5)

        self.auto_bars = []
        for j_id in range(1, 7):
            row = ctk.CTkFrame(bars_container, fg_color="#1e293b")
            row.pack(fill="x", padx=10, pady=4)

            lbl = ctk.CTkLabel(row, text=f"Joint {j_id}:", width=90, anchor="w", font=ctk.CTkFont(weight="bold"))
            lbl.pack(side="left", padx=8)

            bar = ctk.CTkProgressBar(row, width=400)
            bar.set(0.5)
            bar.pack(side="left", padx=15)

            val_lbl = ctk.CTkLabel(row, text="Target: 2048", width=120, font=ctk.CTkFont(family="Consolas"))
            val_lbl.pack(side="left", padx=8)

            self.auto_bars.append({"frame": row, "bar": bar, "lbl": val_lbl})

    def _refresh_models_list(self):
        models = [os.path.basename(f) for f in glob.glob("models/*.pth")]
        if models:
            self.model_combo.configure(values=models)
            self.model_combo.set(models[0])
        else:
            self.model_combo.configure(values=["(No models yet)"])

    def load_selected_policy(self):
        model_name = self.model_combo.get()
        model_path = os.path.join("models", model_name)
        if not os.path.exists(model_path):
            return

        try:
            checkpoint = torch.load(model_path, map_location="cpu")
            dof = checkpoint.get("dof", self.dof_var.get())
            chunk_size = checkpoint.get("chunk_size", 10)
            vision_dim = checkpoint.get("vision_dim", 6)

            self.loaded_policy = ActionChunkingPolicy(dof=dof, vision_dim=vision_dim, chunk_size=chunk_size)
            self.loaded_policy.load_state_dict(checkpoint["model_state_dict"])
            self.loaded_policy.eval()

            self.ensembler = TemporalEnsembler(chunk_size=chunk_size, dof=dof)
            print(f"[Policy] Successfully loaded {model_name} (DOF={dof}, chunk={chunk_size})")
        except Exception as e:
            print(f"[Policy] Error loading policy {model_path}: {e}")

    def toggle_autonomous(self):
        if not self.autonomous_active:
            if not self.loaded_policy:
                self.load_selected_policy()
            if not self.loaded_policy:
                print("[Autonomous] No policy loaded!")
                return
            if not self.is_connected:
                self.toggle_connect()
            
            self.autonomous_active = True
            self.auto_btn.configure(text="⏹ STOP AUTONOMOUS AI", fg_color="#dc2626", hover_color="#b91c1c")
        else:
            self.autonomous_active = False
            self.auto_btn.configure(text="🚀 RUN AUTONOMOUS AI", fg_color="#059669", hover_color="#047857")

    # ---------------- HARDWARE / TELEOP LOGIC ----------------
    def toggle_connect(self):
        if not self.is_connected:
            dof = self.dof_var.get()
            motor_ids = list(range(1, dof + 1))
            leader_p = self.leader_port_var.get()
            foll_p = self.follower_port_var.get()
            is_mock = self.mock_mode_var.get()

            # Connect Leader
            self.leader_source = FeetechServoLeader(leader_p, motor_ids, is_mock=is_mock)
            if not self.leader_source.connect():
                print(f"[Hardware] Leader connect failed on {leader_p}")
                return

            # Connect Follower
            if is_mock or foll_p.upper() == "MOCK":
                self.follower_bus = MockFeetechBus(foll_p)
            else:
                self.follower_bus = FeetechBus(foll_p)

            if not self.follower_bus.connect():
                print(f"[Hardware] Follower connect failed on {foll_p}")
                self.leader_source.close()
                return

            # Enable torque on follower
            self.follower_bus.set_torque_all(motor_ids, enable=True)

            self.is_connected = True
            self.connect_btn.configure(text="Disconnect Hardware", fg_color="#dc2626")
            self.teleop_btn.configure(state="normal")
            self.re_torque_btn.configure(state="normal")
            self.zero_btn.configure(state="normal")
        else:
            self.emergency_stop()
            if self.leader_source:
                self.leader_source.close()
            if self.follower_bus:
                self.follower_bus.close()
            self.is_connected = False
            self.connect_btn.configure(text="Connect Hardware", fg_color="#2563eb")
            self.teleop_btn.configure(state="disabled")
            self.re_torque_btn.configure(state="disabled")
            self.zero_btn.configure(state="disabled")

    def toggle_teleop(self):
        if not self.teleop_active:
            self.teleop_active = True
            self.teleop_btn.configure(text="Stop Teleop", fg_color="#dc2626")
        else:
            self.teleop_active = False
            self.teleop_btn.configure(text="Start Teleop", fg_color="#16a34a")

    def reenable_follower_torque(self):
        if self.follower_bus and self.is_connected:
            dof = self.dof_var.get()
            motor_ids = list(range(1, dof + 1))
            self.follower_bus.set_torque_all(motor_ids, enable=True)
            print("[Hardware] Follower torque re-enabled.")

    def capture_zero_offsets(self):
        if self.leader_source:
            self.leader_source.capture_zero_offsets()
            print("[Hardware] Leader zero offsets captured.")

    def emergency_stop(self):
        """Instant Hardware E-STOP."""
        self.teleop_active = False
        self.autonomous_active = False
        if self.recorder.is_recording:
            self.recorder.stop_and_save()
            self.record_btn.configure(text="🔴 RECORD EPISODE [SPACE]", fg_color="#ef4444")
        if self.follower_bus and self.follower_bus.is_open:
            dof = self.dof_var.get()
            # Disable torque immediately to prevent arm damage
            self.follower_bus.set_torque_all(list(range(1, dof + 1)), enable=False)
        self.teleop_btn.configure(text="Start Teleop", fg_color="#16a34a")
        self.auto_btn.configure(text="🚀 RUN AUTONOMOUS AI", fg_color="#059669")
        print("[E-STOP] Emergency stop executed. All torque disabled.")

    # ---------------- BACKGROUND MAIN LOOP ----------------
    def _start_threads(self):
        self.vision_tracker.start()
        self.main_loop_thread = threading.Thread(target=self._run_main_control_loop, daemon=True)
        self.main_loop_thread.start()
        self._schedule_gui_refresh()

    def _run_main_control_loop(self):
        """Synchronous 30..50 Hz Hardware Control & Telemetry Loop"""
        last_t = time.perf_counter()
        while not self.stop_requested:
            loop_start = time.perf_counter()
            dof = self.dof_var.get()
            motor_ids = list(range(1, dof + 1))

            if self.is_connected and self.leader_source:
                # 1. Read Leader positions
                leader_pos = self.leader_source.read_processed_positions()
                self.last_leader_positions = leader_pos

                # 2. Teleoperation Mode: Mirror Leader -> Follower
                if self.teleop_active and not self.autonomous_active and self.follower_bus:
                    targets = {m: leader_pos[m] for m in motor_ids if leader_pos.get(m) is not None}
                    self.follower_bus.sync_write_positions(targets)

                # 3. Read Follower positions
                if self.follower_bus:
                    self.last_follower_positions = self.follower_bus.read_positions(motor_ids)

                # 4. Autonomous Policy Inference Loop
                if self.autonomous_active and self.loaded_policy and self.follower_bus:
                    curr_follower = [self.last_follower_positions.get(m, 2048) or 2048 for m in motor_ids]
                    norm_joints = EpisodeRecorder.norm_joints(curr_follower)
                    vis_state = self.vision_tracker.get_state()

                    t_joints = torch.tensor(norm_joints, dtype=torch.float32).unsqueeze(0)
                    t_vis = torch.tensor(vis_state, dtype=torch.float32).unsqueeze(0)

                    with torch.no_grad():
                        pred_chunk = self.loaded_policy(t_joints, t_vis).squeeze(0).cpu().numpy()

                    # Ensembled step
                    ensembled_target_norm = self.ensembler.step_action(pred_chunk)
                    denorm_target = EpisodeRecorder.denorm_joints(ensembled_target_norm)
                    
                    targets = {m_id: int(denorm_target[idx]) for idx, m_id in enumerate(motor_ids)}
                    self.follower_bus.sync_write_positions(targets)

                # 5. Dataset Recording Step
                if self.recorder.is_recording:
                    valid = all(leader_pos.get(m) is not None for m in motor_ids)
                    if valid:
                        l_list = [leader_pos[m] for m in motor_ids]
                        v_state = self.vision_tracker.get_state()
                        # In teleop, leader positions are the action targets
                        self.recorder.record_step(obs_joints=l_list, obs_vision=v_state, action_targets=l_list)

            # Telemetry rate calculation
            now = time.perf_counter()
            dt = now - last_t
            last_t = now
            if dt > 0:
                self.loop_hz = 0.9 * self.loop_hz + 0.1 * (1.0 / dt)

            # Sleep to maintain ~30-40 Hz cycle
            elapsed = time.perf_counter() - loop_start
            sleep_time = max(0.001, (1.0 / 35.0) - elapsed)
            time.sleep(sleep_time)

    def _schedule_gui_refresh(self):
        """Periodic 15 Hz GUI updates"""
        self._refresh_gui_state()
        self.after(66, self._schedule_gui_refresh)

    def _refresh_gui_state(self):
        # Update Telemetry header
        tx = (self.follower_bus.tx_count if self.follower_bus else 0) + (self.leader_source.bus.tx_count if self.leader_source else 0)
        rx = (self.follower_bus.rx_count if self.follower_bus else 0) + (self.leader_source.bus.rx_count if self.leader_source else 0)
        mode_str = "AUTONOMOUS AI" if self.autonomous_active else ("TELEOP ON" if self.teleop_active else "IDLE")
        self.telemetry_lbl.configure(text=f"Hz: {self.loop_hz:4.1f} | TX: {tx} B | RX: {rx} B | Mode: {mode_str}")

        # Update Tab 1 Joint Bars
        dof = self.dof_var.get()
        for idx in range(dof):
            j_id = idx + 1
            row = self.joint_rows[idx]
            l_val = self.last_leader_positions.get(j_id)
            f_val = self.last_follower_positions.get(j_id)

            if l_val is not None:
                row["leader_lbl"].configure(text=f"L: {l_val:4d}")
                row["bar"].set(l_val / 4095.0)
            else:
                row["leader_lbl"].configure(text="L: ----")

            if f_val is not None:
                row["foll_lbl"].configure(text=f"F: {f_val:4d}")
            else:
                row["foll_lbl"].configure(text="F: ----")

        # Update Tab 2 Camera Preview
        frame = self.vision_tracker.get_latest_frame()
        if frame is not None:
            # Convert BGR to RGB for PIL
            rgb_frame = frame[:, :, ::-1]
            img = Image.fromarray(rgb_frame)
            ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(320, 240))
            self.cam_preview_lbl.configure(image=ctk_img, text="")

        v_state = self.vision_tracker.get_state()
        self.cam_state_lbl.configure(
            text=f"Tracker State: [cx: {v_state[0]:.2f}, cy: {v_state[1]:.2f}, w: {v_state[2]:.2f}, detected: {int(v_state[5])}]"
        )

        # Update Tab 4 Autonomous Bars if active
        if self.autonomous_active:
            for idx in range(dof):
                j_id = idx + 1
                f_val = self.last_follower_positions.get(j_id, 2048) or 2048
                self.auto_bars[idx]["bar"].set(f_val / 4095.0)
                self.auto_bars[idx]["lbl"].configure(text=f"Executed: {f_val}")

    def on_close(self):
        self.stop_requested = True
        self.emergency_stop()
        self.vision_tracker.stop()
        if self.leader_source:
            self.leader_source.close()
        if self.follower_bus:
            self.follower_bus.close()
        self.destroy()

if __name__ == "__main__":
    app = SO101App()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
