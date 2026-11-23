import json
import math
import os
import threading
import time
import tkinter as tk
from tkinter import messagebox
import customtkinter as ctk
import serial
import serial.tools.list_ports

# ==============================================================================
# CONFIGURATION (6-DOF Dual Follower Arms | 12-bit resolution: 0..4095)
# ==============================================================================
NUM_JOINTS = 6
MOTOR_IDS = [1, 2, 3, 4, 5, 6]
JOINT_NAMES = [
    "Joint 1 (Base)",
    "Joint 2 (Shoulder)",
    "Joint 3 (Elbow)",
    "Joint 4 (Wrist Pitch)",
    "Joint 5 (Wrist Roll)",
    "Joint 6 (Gripper)",
]

CONFIG_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "arm_calibration.json")
ADC_MAX = 4095
MIN_LIMIT = 50
MAX_LIMIT = 4045


# ==============================================================================
# 1. SMART ADAPTIVE FILTER (1€ Filter - Full 12-bit precision)
# ==============================================================================
class OneEuroFilter:
    def __init__(self, min_cutoff=1.8, beta=0.08, d_cutoff=1.0):
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.x_prev = None
        self.dx_prev = 0.0
        self.t_prev = None

    @staticmethod
    def _alpha(cutoff, dt):
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def reset(self, val=None):
        self.x_prev = float(val) if val is not None else None
        self.dx_prev = 0.0
        self.t_prev = time.perf_counter()

    def filter(self, x, t=None):
        if t is None:
            t = time.perf_counter()
        x = float(x)
        if self.x_prev is None:
            self.x_prev = x
            self.t_prev = t
            return x

        dt = max(1e-4, t - self.t_prev)
        self.t_prev = t

        dx = (x - self.x_prev) / dt
        a_d = self._alpha(self.d_cutoff, dt)
        dx_hat = a_d * dx + (1.0 - a_d) * self.dx_prev
        self.dx_prev = dx_hat

        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._alpha(cutoff, dt)
        x_hat = a * x + (1.0 - a) * self.x_prev
        self.x_prev = x_hat
        return x_hat


# ==============================================================================
# 2. 12-BIT MULTI-TURN ANGLE UNWRAPPER (0..4095 per turn)
# ==============================================================================
class ContinuousAngleTracker:
    def __init__(self, n_joints):
        self.n = n_joints
        self.last_raw = [None] * n_joints
        self.accumulated = [0.0] * n_joints
        self.zero_offset = [0.0] * n_joints

    def update(self, raw_vals):
        for i in range(self.n):
            r = raw_vals[i]
            if r is None or r < 0:
                continue
            r = int(r)
            if self.last_raw[i] is None:
                self.last_raw[i] = r
                self.accumulated[i] = float(r)
            else:
                diff = r - self.last_raw[i]
                if diff > 2048:
                    diff -= 4096
                elif diff < -2048:
                    diff += 4096
                self.accumulated[i] += diff
                self.last_raw[i] = r
        return list(self.accumulated)

    def capture_zero(self):
        self.zero_offset = list(self.accumulated)

    def get_deltas(self):
        return [self.accumulated[i] - self.zero_offset[i] for i in range(self.n)]


# ==============================================================================
# 3. FEETECH STS3215 SERIAL BUS DRIVER (12-bit positions 0..4095)
# ==============================================================================
class FeetechBus:
    def __init__(self, port, baudrate=1000000):
        self.ser = serial.Serial(port, baudrate=baudrate, timeout=0.04)
        self.lock = threading.Lock()

    @staticmethod
    def _checksum(data):
        return (~sum(data)) & 0xFF

    def write_reg(self, mid, reg, params):
        length = len(params) + 3
        body = [mid, length, 0x03, reg] + list(params)
        pkt = bytes([0xFF, 0xFF] + body + [self._checksum(body)])
        with self.lock:
            self.ser.write(pkt)

    def set_profile(self, mid, speed=4000, acc=180):
        self.write_reg(mid, 0x29, [acc])
        self.write_reg(mid, 0x2E, [speed & 0xFF, (speed >> 8) & 0xFF])

    def sync_write_positions(self, ids, positions):
        param_len = 2
        length = (param_len + 1) * len(ids) + 4
        body = [0xFE, length, 0x83, 0x2A, param_len]
        for mid, pos in zip(ids, positions):
            p = max(MIN_LIMIT, min(MAX_LIMIT, int(round(pos))))
            body.extend([mid, p & 0xFF, (p >> 8) & 0xFF])
        pkt = bytes([0xFF, 0xFF] + body + [self._checksum(body)])
        with self.lock:
            self.ser.write(pkt)

    def read_position(self, mid, retries=5):
        for _ in range(retries):
            with self.lock:
                self.ser.reset_input_buffer()
                body = [mid, 0x04, 0x02, 0x38, 0x02]
                self.ser.write(bytes([0xFF, 0xFF] + body + [self._checksum(body)]))
                resp = self.ser.read(8)
            if len(resp) == 8 and resp[0] == 0xFF and resp[1] == 0xFF:
                pos = resp[5] | (resp[6] << 8)
                if 0 <= pos <= ADC_MAX:
                    return pos
            time.sleep(0.005)
        return None

    def close(self):
        try:
            for mid in MOTOR_IDS:
                self.write_reg(mid, 0x28, [0])
                time.sleep(0.004)
            self.ser.close()
        except Exception:
            pass


# ==============================================================================
# 4. DUAL FOLLOWER ARM 12-BIT TELEOPERATION STUDIO GUI
# ==============================================================================
class DualTeleopStudioGUI(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("SO-101 Dual-Arm 12-Bit Teleoperation Studio")
        self.geometry("1160x760")
        self.minsize(1040, 640)

        self.esp_ser = None
        self.arm_a_bus = None
        self.arm_b_bus = None
        self.running = False
        self.teleop_active = False

        self.tracker = ContinuousAngleTracker(NUM_JOINTS)
        self.filters_a = [OneEuroFilter(min_cutoff=1.8, beta=0.08) for _ in range(NUM_JOINTS)]
        self.filters_b = [OneEuroFilter(min_cutoff=1.8, beta=0.08) for _ in range(NUM_JOINTS)]

        self.sensor_map = list(range(NUM_JOINTS))
        self.dir_a = [1] * NUM_JOINTS
        self.dir_b = [1] * NUM_JOINTS
        self.zero_a = [2048] * NUM_JOINTS
        self.zero_b = [2048] * NUM_JOINTS

        self.latest_raw = [-1] * NUM_JOINTS
        self.latest_targets_a = [2048.0] * NUM_JOINTS
        self.latest_targets_b = [2048.0] * NUM_JOINTS

        self.rx_hz = 0.0
        self.tx_hz = 0.0
        self.loop_hz = 0.0

        self._load_config()
        self._build_ui()
        self._refresh_ports()
        self._start_ui_updater()

    def _load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if len(cfg.get("sensor_map", [])) == NUM_JOINTS:
                    self.sensor_map = cfg["sensor_map"]
                if len(cfg.get("dir_a", cfg.get("directions", []))) == NUM_JOINTS:
                    self.dir_a = cfg.get("dir_a", cfg.get("directions"))
                if len(cfg.get("dir_b", [])) == NUM_JOINTS:
                    self.dir_b = cfg["dir_b"]
                if len(cfg.get("zero_a", cfg.get("motor_zero", []))) == NUM_JOINTS:
                    self.zero_a = cfg.get("zero_a", cfg.get("motor_zero"))
                if len(cfg.get("zero_b", [])) == NUM_JOINTS:
                    self.zero_b = cfg["zero_b"]
            except Exception:
                pass

    def _save_config(self):
        cfg = {
            "esp32_port": self.esp_port_var.get(),
            "arm_a_port": self.arm_a_port_var.get(),
            "arm_b_port": self.arm_b_port_var.get(),
            "arm_a_enabled": bool(self.arm_a_enabled_var.get()),
            "arm_b_enabled": bool(self.arm_b_enabled_var.get()),
            "sensor_map": self.sensor_map,
            "dir_a": self.dir_a,
            "dir_b": self.dir_b,
            "zero_a": self.zero_a,
            "zero_b": self.zero_b,
            "scale": round(self.scale_var.get(), 3),
            "responsiveness": round(self.resp_var.get(), 2),
        }
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        self.status_label.configure(
            text=f"Saved Dual-Arm profile -> {os.path.basename(CONFIG_FILE)}",
            text_color="#4ADE80"
        )

    def _build_ui(self):
        # --- TOP BAR: ESP32 + Arm A Port + Arm B Port ---
        top = ctk.CTkFrame(self, corner_radius=10)
        top.pack(fill="x", padx=14, pady=(12, 6))

        ctk.CTkLabel(top, text="ESP32:", font=("Segoe UI", 12, "bold")).pack(side="left", padx=(10, 3), pady=10)
        self.esp_port_var = ctk.StringVar(value="COM41")
        self.esp_combo = ctk.CTkComboBox(top, variable=self.esp_port_var, width=92, values=["COM41"])
        self.esp_combo.pack(side="left", padx=3)

        self.arm_a_enabled_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(top, text="Arm A:", variable=self.arm_a_enabled_var, width=70, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(10, 2))
        self.arm_a_port_var = ctk.StringVar(value="COM38")
        self.arm_a_combo = ctk.CTkComboBox(top, variable=self.arm_a_port_var, width=92, values=["COM38"])
        self.arm_a_combo.pack(side="left", padx=3)

        self.arm_b_enabled_var = tk.BooleanVar(value=True)
        ctk.CTkCheckBox(top, text="Arm B:", variable=self.arm_b_enabled_var, width=70, font=("Segoe UI", 12, "bold")).pack(side="left", padx=(10, 2))
        self.arm_b_port_var = ctk.StringVar(value="COM39")
        self.arm_b_combo = ctk.CTkComboBox(top, variable=self.arm_b_port_var, width=92, values=["COM39"])
        self.arm_b_combo.pack(side="left", padx=3)

        ctk.CTkButton(top, text="Refresh", width=68, command=self._refresh_ports).pack(side="left", padx=6)

        self.connect_btn = ctk.CTkButton(
            top, text="Connect Arms", width=140, fg_color="#2563EB", hover_color="#1D4ED8",
            font=("Segoe UI", 12, "bold"), command=self._toggle_connection
        )
        self.connect_btn.pack(side="right", padx=10)

        # --- CONTROL BAR ---
        ctrl = ctk.CTkFrame(self, corner_radius=10)
        ctrl.pack(fill="x", padx=14, pady=6)

        self.zero_btn = ctk.CTkButton(
            ctrl, text="1. Capture Home Zero (Both)", width=195, state="disabled",
            fg_color="#0D9488", hover_color="#0F766E", font=("Segoe UI", 12, "bold"),
            command=lambda: self._capture_zero_pose(show_alert=True)
        )
        self.zero_btn.pack(side="left", padx=(12, 6), pady=10)

        self.teleop_btn = ctk.CTkButton(
            ctrl, text="2. START DUAL TELEOP", width=205, state="disabled",
            fg_color="#16A34A", hover_color="#15803D", font=("Segoe UI", 13, "bold"),
            command=self._toggle_teleop
        )
        self.teleop_btn.pack(side="left", padx=6)

        self.torque_btn = ctk.CTkButton(
            ctrl, text="Re-Enable Torque", width=145, state="disabled",
            fg_color="#D97706", hover_color="#B45309", font=("Segoe UI", 12, "bold"),
            command=self._force_enable_torque
        )
        self.torque_btn.pack(side="left", padx=6)

        self.save_btn = ctk.CTkButton(
            ctrl, text="Save Profile (JSON)", width=145, fg_color="#475569", hover_color="#334155",
            command=self._save_config
        )
        self.save_btn.pack(side="right", padx=12)

        # --- TUNING & TELEMETRY RATES BAR ---
        tune = ctk.CTkFrame(self, corner_radius=10)
        tune.pack(fill="x", padx=14, pady=6)

        ctk.CTkLabel(tune, text="1€ Filter:", font=("Segoe UI", 12)).pack(side="left", padx=(12, 4), pady=8)
        self.resp_var = ctk.DoubleVar(value=0.80)
        self.resp_label = ctk.CTkLabel(tune, text="80%", width=40, font=("Segoe UI", 12, "bold"))
        self.resp_label.pack(side="left")
        ctk.CTkSlider(
            tune, from_=0.1, to=1.0, variable=self.resp_var, width=125,
            command=self._on_tuning_change
        ).pack(side="left", padx=(4, 14))

        ctk.CTkLabel(tune, text="Motion Scale:", font=("Segoe UI", 12)).pack(side="left", padx=(6, 4))
        self.scale_var = ctk.DoubleVar(value=1.0)
        self.scale_label = ctk.CTkLabel(tune, text="1.00x", width=48, font=("Segoe UI", 12, "bold"))
        self.scale_label.pack(side="left")
        ctk.CTkSlider(
            tune, from_=0.5, to=1.5, variable=self.scale_var, width=125,
            command=self._on_tuning_change
        ).pack(side="left", padx=(4, 12))

        self.speed_label = ctk.CTkLabel(
            tune,
            text="RX: 0 Hz | TX: 0 Hz | Loop: 0 Hz",
            font=("Consolas", 11, "bold"),
            text_color="#38BDF8"
        )
        self.speed_label.pack(side="right", padx=12)

        # --- 6-JOINT DUAL-ARM MONITOR CARDS ---
        self.joints_frame = ctk.CTkScrollableFrame(
            self, label_text="Dual-Arm 12-Bit Telemetry & Per-Arm Direction Controls (0..4095)", corner_radius=10
        )
        self.joints_frame.pack(fill="both", expand=True, padx=14, pady=6)

        self.joint_widgets = []
        for i in range(NUM_JOINTS):
            row = ctk.CTkFrame(self.joints_frame, corner_radius=8)
            row.pack(fill="x", padx=6, pady=4)

            lbl_name = ctk.CTkLabel(
                row, text=f"{JOINT_NAMES[i]} [ID{MOTOR_IDS[i]}]",
                width=185, anchor="w", font=("Segoe UI", 12, "bold")
            )
            lbl_name.pack(side="left", padx=(10, 4), pady=8)

            lbl_val = ctk.CTkLabel(
                row, text="12b: ---- | ---.--°",
                width=155, anchor="w", font=("Consolas", 11)
            )
            lbl_val.pack(side="left", padx=4)

            bar = ctk.CTkProgressBar(row, width=115, height=11)
            bar.set(0.5)
            bar.pack(side="left", padx=6)

            lbl_tgt_a = ctk.CTkLabel(
                row, text="A: ----",
                width=92, anchor="w", font=("Consolas", 11), text_color="#38BDF8"
            )
            lbl_tgt_a.pack(side="left", padx=3)

            lbl_tgt_b = ctk.CTkLabel(
                row, text="B: ----",
                width=92, anchor="w", font=("Consolas", 11), text_color="#FBBF24"
            )
            lbl_tgt_b.pack(side="left", padx=3)

            dir_b_pos = self.dir_b[i] == 1
            btn_dir_b = ctk.CTkButton(
                row,
                text="B: +1" if dir_b_pos else "B: -1",
                width=72,
                fg_color="#D97706" if dir_b_pos else "#9F1239",
                command=lambda idx=i: self._toggle_dir_b(idx)
            )
            btn_dir_b.pack(side="right", padx=(3, 8))

            dir_a_pos = self.dir_a[i] == 1
            btn_dir_a = ctk.CTkButton(
                row,
                text="A: +1" if dir_a_pos else "A: -1",
                width=72,
                fg_color="#2563EB" if dir_a_pos else "#E11D48",
                command=lambda idx=i: self._toggle_dir_a(idx)
            )
            btn_dir_a.pack(side="right", padx=3)

            self.joint_widgets.append({
                "val": lbl_val,
                "bar": bar,
                "tgt_a": lbl_tgt_a,
                "tgt_b": lbl_tgt_b,
                "dir_a_btn": btn_dir_a,
                "dir_b_btn": btn_dir_b,
            })

        bottom = ctk.CTkFrame(self, height=34, corner_radius=8)
        bottom.pack(fill="x", padx=14, pady=(4, 10))
        self.status_label = ctk.CTkLabel(
            bottom,
            text="Select ESP32 port and ports for Arm A / Arm B, click 'Connect Arms', capture Zero, then start.",
            font=("Segoe UI", 12), text_color="#94A3B8"
        )
        self.status_label.pack(side="left", padx=12, pady=5)

    def _refresh_ports(self):
        ports = [p.device for p in serial.tools.list_ports.comports()]
        if not ports:
            ports = ["COM3", "COM38", "COM39", "COM41"]
        self.esp_combo.configure(values=ports)
        self.arm_a_combo.configure(values=ports)
        self.arm_b_combo.configure(values=ports)

        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                if cfg.get("esp32_port") in ports:
                    self.esp_port_var.set(cfg["esp32_port"])
                if cfg.get("arm_a_port") in ports:
                    self.arm_a_port_var.set(cfg["arm_a_port"])
                if cfg.get("arm_b_port") in ports:
                    self.arm_b_port_var.set(cfg["arm_b_port"])
            except Exception:
                pass

    def _on_tuning_change(self, _=None):
        r = self.resp_var.get()
        s = self.scale_var.get()
        self.resp_label.configure(text=f"{int(round(r * 100))}%")
        self.scale_label.configure(text=f"{s:.2f}x")
        min_cut = 0.6 + r * 4.0
        beta = 0.01 + r * 0.16
        for f in self.filters_a + self.filters_b:
            f.min_cutoff = min_cut
            f.beta = beta

    def _toggle_dir_a(self, idx):
        self.dir_a[idx] *= -1
        is_pos = self.dir_a[idx] == 1
        self.joint_widgets[idx]["dir_a_btn"].configure(
            text="A: +1" if is_pos else "A: -1",
            fg_color="#2563EB" if is_pos else "#E11D48"
        )

    def _toggle_dir_b(self, idx):
        self.dir_b[idx] *= -1
        is_pos = self.dir_b[idx] == 1
        self.joint_widgets[idx]["dir_b_btn"].configure(
            text="B: +1" if is_pos else "B: -1",
            fg_color="#D97706" if is_pos else "#9F1239"
        )

    def _enable_bus_torque(self, bus: FeetechBus, enable: bool):
        if not bus:
            return
        val = 1 if enable else 0
        for mid in MOTOR_IDS:
            if enable:
                bus.set_profile(mid, speed=4000, acc=180)
                time.sleep(0.005)
            bus.write_reg(mid, 0x28, [val])
            time.sleep(0.008)
            bus.write_reg(mid, 0x28, [val])
            time.sleep(0.008)

    def _enable_all_torque(self, enable: bool):
        threads = []
        if self.arm_a_bus:
            t_a = threading.Thread(target=self._enable_bus_torque, args=(self.arm_a_bus, enable), daemon=True)
            t_a.start()
            threads.append(t_a)
        if self.arm_b_bus:
            t_b = threading.Thread(target=self._enable_bus_torque, args=(self.arm_b_bus, enable), daemon=True)
            t_b.start()
            threads.append(t_b)
        for t in threads:
            t.join(timeout=1.5)

    def _force_enable_torque(self):
        if not self.running:
            return
        self._enable_all_torque(True)
        self.status_label.configure(text="Re-enabled torque on active arms.", text_color="#FBBF24")

    def _toggle_connection(self):
        if self.running:
            self._disconnect_hardware()
        else:
            self._connect_hardware()

    def _connect_hardware(self):
        esp_p = self.esp_port_var.get().strip()
        a_on = bool(self.arm_a_enabled_var.get())
        b_on = bool(self.arm_b_enabled_var.get())
        a_p = self.arm_a_port_var.get().strip()
        b_p = self.arm_b_port_var.get().strip()

        if not a_on and not b_on:
            messagebox.showwarning("Selection Warning", "Enable at least one Follower arm (Arm A or Arm B).")
            return
        if a_on and b_on and a_p == b_p:
            messagebox.showwarning("Port Conflict", "Arm A and Arm B cannot use the same COM port.")
            return

        try:
            self.esp_ser = serial.Serial(esp_p, 115200, timeout=0.02)
            if a_on:
                self.arm_a_bus = FeetechBus(a_p, 1000000)
            if b_on:
                self.arm_b_bus = FeetechBus(b_p, 1000000)
            time.sleep(0.25)

            self._enable_all_torque(False)

            self.running = True
            self.teleop_active = False
            threading.Thread(target=self._control_loop, daemon=True).start()

            self.connect_btn.configure(text="Disconnect", fg_color="#DC2626", hover_color="#B91C1C")
            self.zero_btn.configure(state="normal")
            self.teleop_btn.configure(state="normal", text="2. START DUAL TELEOP", fg_color="#16A34A")
            self.torque_btn.configure(state="normal")
            self.status_label.configure(
                text=f"Connected (ESP32={esp_p} | ArmA={a_p if a_on else 'OFF'} | ArmB={b_p if b_on else 'OFF'}).",
                text_color="#38BDF8"
            )
        except Exception as e:
            self._disconnect_hardware()
            messagebox.showerror("Connection Error", f"Failed to open ports:\n{e}")

    def _disconnect_hardware(self):
        self.teleop_active = False
        self.running = False
        time.sleep(0.05)

        if self.arm_a_bus:
            self.arm_a_bus.close()
            self.arm_a_bus = None
        if self.arm_b_bus:
            self.arm_b_bus.close()
            self.arm_b_bus = None
        if self.esp_ser:
            try:
                self.esp_ser.close()
            except Exception:
                pass
            self.esp_ser = None

        self.connect_btn.configure(text="Connect Arms", fg_color="#2563EB", hover_color="#1D4ED8")
        self.zero_btn.configure(state="disabled")
        self.teleop_btn.configure(state="disabled", text="2. START DUAL TELEOP", fg_color="#16A34A")
        self.torque_btn.configure(state="disabled")
        self.status_label.configure(text="Disconnected safely. Torque disabled on both arms.", text_color="#94A3B8")

    def _capture_zero_pose(self, show_alert=False):
        if not self.running:
            return False
        self.tracker.capture_zero()

        if self.arm_a_bus:
            new_a = []
            for idx, mid in enumerate(MOTOR_IDS):
                pos = self.arm_a_bus.read_position(mid, retries=4)
                val = pos if pos is not None else self.zero_a[idx]
                new_a.append(val)
                self.filters_a[idx].reset(float(val))
            self.zero_a = new_a

        if self.arm_b_bus:
            new_b = []
            for idx, mid in enumerate(MOTOR_IDS):
                pos = self.arm_b_bus.read_position(mid, retries=4)
                val = pos if pos is not None else self.zero_b[idx]
                new_b.append(val)
                self.filters_b[idx].reset(float(val))
            self.zero_b = new_b

        self.status_label.configure(
            text=f"Zero Captured -> Arm A: {self.zero_a} | Arm B: {self.zero_b}",
            text_color="#4ADE80"
        )
        return True

    def _toggle_teleop(self):
        if not self.running:
            return
        if not self.teleop_active:
            self._capture_zero_pose(show_alert=False)
            self._enable_all_torque(True)

            self.latest_targets_a = [float(p) for p in self.zero_a]
            self.latest_targets_b = [float(p) for p in self.zero_b]
            if self.arm_a_bus:
                self.arm_a_bus.sync_write_positions(MOTOR_IDS, self.latest_targets_a)
            if self.arm_b_bus:
                self.arm_b_bus.sync_write_positions(MOTOR_IDS, self.latest_targets_b)

            self.teleop_active = True
            self.teleop_btn.configure(text="STOP DUAL TELEOP", fg_color="#DC2626", hover_color="#B91C1C")
            self.status_label.configure(
                text="LIVE DUAL-ARM TELEOPERATION ACTIVE — Both arms following in parallel.",
                text_color="#4ADE80"
            )
        else:
            self.teleop_active = False
            self._enable_all_torque(False)
            self.teleop_btn.configure(text="2. START DUAL TELEOP", fg_color="#16A34A", hover_color="#15803D")
            self.status_label.configure(text="Teleoperation paused. Torque disabled.", text_color="#FBBF24")

    def _send_both_arms(self, targets_a, targets_b):
        threads = []
        if self.arm_a_bus:
            ta = threading.Thread(target=self.arm_a_bus.sync_write_positions, args=(MOTOR_IDS, targets_a), daemon=True)
            ta.start()
            threads.append(ta)
        if self.arm_b_bus:
            tb = threading.Thread(target=self.arm_b_bus.sync_write_positions, args=(MOTOR_IDS, targets_b), daemon=True)
            tb.start()
            threads.append(tb)
        for t in threads:
            t.join(timeout=0.02)

    def _control_loop(self):
        last_loop_t = time.perf_counter()
        last_rx_t = None
        last_tx_t = None

        while self.running and self.esp_ser:
            try:
                latest_vals = None
                rx_packets = 0
                while self.esp_ser.in_waiting:
                    line = self.esp_ser.readline().decode("utf-8", errors="ignore").strip()
                    if line.startswith("S:"):
                        parts = line[2:].split(",")
                        if len(parts) >= NUM_JOINTS:
                            parsed = []
                            ok = True
                            for i in range(NUM_JOINTS):
                                ch_idx = self.sensor_map[i]
                                v = int(parts[ch_idx])
                                if v < -1 or v > ADC_MAX:
                                    ok = False
                                    break
                                parsed.append(v)
                            if ok:
                                latest_vals = parsed
                                rx_packets += 1

                if latest_vals is not None:
                    now = time.perf_counter()
                    if last_rx_t is not None and rx_packets > 0:
                        inst_rx = rx_packets / max(1e-4, now - last_rx_t)
                        self.rx_hz = 0.85 * self.rx_hz + 0.15 * inst_rx
                    last_rx_t = now

                    self.latest_raw = latest_vals
                    self.tracker.update(latest_vals)
                    deltas = self.tracker.get_deltas()
                    scale = self.scale_var.get()

                    t_a = list(self.latest_targets_a)
                    t_b = list(self.latest_targets_b)

                    for i in range(NUM_JOINTS):
                        if latest_vals[i] < 0:
                            continue
                        raw_a = self.zero_a[i] + (self.dir_a[i] * deltas[i] * scale)
                        raw_a = max(float(MIN_LIMIT), min(float(MAX_LIMIT), raw_a))
                        t_a[i] = self.filters_a[i].filter(raw_a, now)

                        raw_b = self.zero_b[i] + (self.dir_b[i] * deltas[i] * scale)
                        raw_b = max(float(MIN_LIMIT), min(float(MAX_LIMIT), raw_b))
                        t_b[i] = self.filters_b[i].filter(raw_b, now)

                    self.latest_targets_a = t_a
                    self.latest_targets_b = t_b

                    if self.teleop_active:
                        self._send_both_arms(t_a, t_b)
                        if last_tx_t is not None:
                            inst_tx = 1.0 / max(1e-4, now - last_tx_t)
                            self.tx_hz = 0.85 * self.tx_hz + 0.15 * inst_tx
                        last_tx_t = now
                    else:
                        self.tx_hz *= 0.8

                    dt_loop = max(1e-4, now - last_loop_t)
                    self.loop_hz = 0.85 * self.loop_hz + 0.15 * (1.0 / dt_loop)
                    last_loop_t = now

                time.sleep(0.004)
            except Exception:
                time.sleep(0.02)

    def _start_ui_updater(self):
        if self.running:
            self.speed_label.configure(
                text=f"RX: {int(round(self.rx_hz))} Hz | TX: {int(round(self.tx_hz))} Hz | Loop: {int(round(self.loop_hz))} Hz"
            )
            for i in range(NUM_JOINTS):
                raw_12b = self.latest_raw[i]
                tgt_a = int(round(self.latest_targets_a[i]))
                tgt_b = int(round(self.latest_targets_b[i]))
                if raw_12b < 0:
                    self.joint_widgets[i]["val"].configure(text="12b: [NC] | ---.--°")
                    self.joint_widgets[i]["bar"].set(0.0)
                else:
                    deg = (raw_12b * 360.0) / 4096.0
                    self.joint_widgets[i]["val"].configure(text=f"12b: {raw_12b:4d} | {deg:6.2f}°")
                    self.joint_widgets[i]["bar"].set(raw_12b / float(ADC_MAX))
                self.joint_widgets[i]["tgt_a"].configure(text=f"A: {tgt_a:4d}")
                self.joint_widgets[i]["tgt_b"].configure(text=f"B: {tgt_b:4d}")
        self.after(25, self._start_ui_updater)

    def on_closing(self):
        self._disconnect_hardware()
        self.destroy()


if __name__ == "__main__":
    app = DualTeleopStudioGUI()
    app.protocol("WM_DELETE_WINDOW", app.on_closing)
    app.mainloop()