import os
import sys
import json
import time
import platform
import threading
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional

import customtkinter as ctk
import serial.tools.list_ports
from PIL import Image

from core.feetech_bus import FeetechBus
from core.sources import ESP32EncoderLeader
from core.servo_programmer import scan_servos, program_servo_id
from core.lerobot_runner import LeRobotRunner
from core.dataset_verifier import verify_dataset
from core.pi_control_tab import PiControlPanel
from core.posing_tab import PosingRecordingPanel
from core.theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_GREEN,
    ACCENT_PURPLE,
    ACCENT_RED,
    ACCENT_TEAL,
    BG_MAIN,
    BORDER_COLOR,
    BTN_INFO,
    BTN_NEUTRAL,
    CARD_BG,
    CARD_HEADER,
    HOVER_AMBER,
    HOVER_BLUE,
    HOVER_GREEN,
    HOVER_INFO,
    HOVER_NEUTRAL,
    HOVER_PURPLE,
    HOVER_RED,
    HOVER_TEAL,
    INPUT_BG,
    STATUS_ERR,
    STATUS_INFO,
    STATUS_OK,
    STATUS_PURPLE,
    STATUS_WARN,
    TAB_SEG_BG,
    TAB_SEL_BG,
    TAB_SEL_HOVER,
    TAB_UNSEL_BG,
    TAB_UNSEL_HOVER,
    TEXT_MUTED,
    TEXT_PRIMARY,
)

# إعداد لوحة ألوان Nordic Slate الهادئة والمريحة للعين
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")


def get_available_ports():
    ports = [p.device for p in serial.tools.list_ports.comports()]
    return ports if ports else ["No Ports"]


class ArmSlotData:
    def __init__(self, arm_id: int, arm_type: str, port: str, source_mode: str = "Feetech Servo"):
        self.arm_id = arm_id
        self.arm_type = arm_type  # 'Leader' أو 'Follower'
        self.source_mode = source_mode  # 'Feetech Servo' أو 'ESP32 Encoder' (للـ Leader)
        self.name = f"{arm_type} Arm {arm_id}"
        self.port = port
        self.bus: Optional[FeetechBus] = None
        self.esp32_driver: Optional[ESP32EncoderLeader] = None
        self.is_connected = False
        self.torque_enabled = False

        self.positions = {i: 2048 for i in range(1, 7)}
        self.continuous_positions = {i: 2048.0 for i in range(1, 7)}
        self.zero_offsets = {i: 0 for i in range(1, 7)}
        self.home_12bit = {i: 2048 for i in range(1, 7)}
        self.min_12bit = {i: 50 for i in range(1, 7)}
        self.max_12bit = {i: 4045 for i in range(1, 7)}
        self.has_minmax_calib = False
        self.is_home_calibrated = False
        self.is_scanning_minmax = False
        # الاتجاه الافتراضي يُدار من الـ Leader (J1: +1، J2..J4: -1، J5: +1، J6: -1)، والفولوور +1
        if arm_type == "Leader":
            self.directions = {1: 1, 2: -1, 3: -1, 4: -1, 5: 1, 6: -1}
        else:
            self.directions = {i: 1 for i in range(1, 7)}
        self.joint_scales = {i: 1.0 for i in range(1, 7)}
        self.joint_speeds = {i: 0 for i in range(1, 7)}
        self.filtered_targets = {i: 2048.0 for i in range(1, 7)}
        self.last_sent_targets = {i: 2048 for i in range(1, 7)}
        self.mapped_targets = {i: 2048 for i in range(1, 7)}


class RoboStudioV9(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("RoboStudio V9 | Remote Raspberry Pi Cluster, Teleop & LeRobot Suite")

        # تكييف الحجم والقياس تلقائياً مع أي شاشة كمبيوتر أو لابتوب (1280x720 / 1366x768 / 1080p / 4K)
        sw = max(800, self.winfo_screenwidth())
        sh = max(600, self.winfo_screenheight())
        if sw < 1420 or sh < 900:
            scale = max(0.76, min(1.0, min(sw / 1440.0, sh / 920.0)))
            ctk.set_widget_scaling(scale)
        win_w = min(1420, max(820, int(sw * 0.94)))
        win_h = min(920, max(580, int(sh * 0.90)))
        pos_x = max(0, (sw - win_w) // 2)
        pos_y = max(0, (sh - win_h) // 2)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(780, 540)
        self.configure(fg_color=BG_MAIN)

        self.root_dir = Path(__file__).resolve().parent
        self.motor_ids = list(range(1, 7))
        self.detected_ports = get_available_ports()

        # قوائم الأذرع الديناميكية (الافتراضي: ESP32 Leader على COM41 + Follower على COM43)
        self.leader_arms: List[ArmSlotData] = []
        self.follower_arms: List[ArmSlotData] = []

        if "COM41" not in self.detected_ports:
            self.detected_ports.insert(0, "COM41")
        p_leader = "COM41"
        p_foll = "COM43" if "COM43" in self.detected_ports else ("COM42" if "COM42" in self.detected_ports else self.detected_ports[-1])

        self.leader_arms.append(ArmSlotData(arm_id=1, arm_type="Leader", port=p_leader, source_mode="ESP32 Encoder"))
        self.follower_arms.append(ArmSlotData(arm_id=1, arm_type="Follower", port=p_foll))

        self.is_connected = False
        self.teleop_active = False
        self.stop_requested = False
        self.loop_hz = 0.0
        self.teleop_response_mode = "Zero-Lag (Direct)"
        self._calib_check_win = None
        self._calib_check_running = False

        self.selected_target_arm: ArmSlotData = self.leader_arms[0]

        # LeRobot Runner & Profile Persistence
        self.lerobot_runner = LeRobotRunner(root_dir=self.root_dir)
        self.lerobot_profile_path = self.root_dir / "config" / "lerobot_profile.json"
        self.lerobot_profile = self._load_lerobot_profile()
        self._available_models_map: Dict[str, str] = {}
        self._lr_cam_lock = threading.Lock()
        self._lr_cam_images: Dict[str, Any] = {}
        self._lr_blank_cam_img = ctk.CTkImage(
            light_image=Image.new("RGB", (210, 120), color=INPUT_BG),
            dark_image=Image.new("RGB", (210, 120), color=INPUT_BG),
            size=(210, 120),
        )

        self._build_top_bar()
        self._build_main_layout()
        self._load_calibration_json()
        self.lerobot_runner.set_log_callback(self._lr_log)
        self._start_engine_threads()

    # =========================================================
    # الشريط العلوي
    # =========================================================
    def _build_top_bar(self):
        top_bar = ctk.CTkFrame(self, height=65, corner_radius=8, fg_color=CARD_BG, border_width=1, border_color=BORDER_COLOR)
        top_bar.pack(fill="x", padx=16, pady=(12, 6))

        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=16)

        ctk.CTkLabel(
            title_box, text="ROBOSTUDIO V9",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box, text="Remote Dual-Pi AI Cluster, Zero-Lag Teleop & LeRobot Suite",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_MUTED
        ).pack(anchor="w")

        self.status_lbl = ctk.CTkLabel(
            top_bar, text="● العتاد: غير متصل | التردد: 0.0 Hz | التحكم: متوقف",
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color=TEXT_MUTED
        )
        self.status_lbl.pack(side="left", expand=True)

        self.teleop_mode_combo = ctk.CTkComboBox(
            top_bar,
            values=["Zero-Lag (Direct)", "Fast (Light 1€)", "Smooth (EMA)"],
            width=145, height=32,
            command=self._on_teleop_response_mode_changed
        )
        self.teleop_mode_combo.set(self.teleop_response_mode)
        self.teleop_mode_combo.pack(side="left", padx=4)

        self.top_connect_btn = ctk.CTkButton(
            top_bar, text="🔌 اتصال بالكل (Connect)", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"), width=140, height=34,
            command=self.toggle_connect_all
        )
        self.top_connect_btn.pack(side="left", padx=4)

        self.top_teleop_btn = ctk.CTkButton(
            top_bar, text="▶ بدء المزامنة (Teleop)", fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            state="disabled", font=ctk.CTkFont(size=12, weight="bold"), width=150, height=34,
            command=self.toggle_teleop
        )
        self.top_teleop_btn.pack(side="left", padx=4)

        self.estop_btn = ctk.CTkButton(
            top_bar, text="🚨 إيقاف طوارئ (E-STOP)", fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"), width=135, height=34,
            command=self.emergency_stop
        )
        self.estop_btn.pack(side="right", padx=10)

    # =========================================================
    # الواجهة الرئيسية بالتبويبات الخمسة المتكاملة
    # =========================================================
    def _build_main_layout(self):
        self.tabs = ctk.CTkTabview(
            self,
            corner_radius=8,
            fg_color=CARD_BG,
            segmented_button_fg_color=TAB_SEG_BG,
            segmented_button_selected_color=TAB_SEL_BG,
            segmented_button_selected_hover_color=TAB_SEL_HOVER,
            segmented_button_unselected_color=TAB_UNSEL_BG,
            segmented_button_unselected_hover_color=TAB_UNSEL_HOVER,
            text_color=TEXT_PRIMARY,
        )
        self.tabs.pack(fill="both", expand=True, padx=16, pady=6)

        self.tab_arms = self.tabs.add("🎮 إدارة الأذرع والمعايرة")
        self.tab_telemetry = self.tabs.add("📊 قراءات المواتير والإنكودرز")
        self.tab_programmer = self.tabs.add("🔧 مبرمج السيرفوهات (ID Programmer)")
        self.tab_lerobot = self.tabs.add("🤖 LeRobot (Calibrate / Record / Train / Eval)")
        self.tab_pi = self.tabs.add("🌐 التحكم البعيد (Raspberry Pi)")
        self.tab_posing = self.tabs.add("🎭 تقليد الحركات (Posing Recording)")
        self.tab_esp32_fw = self.tabs.add("🔌 فيرموير ESP32 (COM41)")

        self._build_arms_management_tab()
        self._build_telemetry_tab()
        self._build_programmer_tab()
        self._build_lerobot_tab()
        self._build_pi_control_tab()
        self._build_posing_tab()
        self._build_esp32_firmware_tab()

    def _build_pi_control_tab(self):
        self.pi_panel = PiControlPanel(
            self.tab_pi,
            root_dir=self.root_dir,
            lerobot_runner=self.lerobot_runner,
            status_callback=lambda msg, col=TEXT_MUTED: self.status_lbl.configure(text=msg, text_color=col),
        )
        self.pi_panel.pack(fill="both", expand=True)

    def _build_posing_tab(self):
        self.posing_panel = PosingRecordingPanel(
            self.tab_posing,
            root_dir=self.root_dir,
            detected_ports=self.detected_ports,
            scan_ports_cb=self._scan_ports_for_child,
            release_port_cb=self._release_single_arm_port,
            status_callback=lambda msg, col=TEXT_MUTED: self.status_lbl.configure(text=msg, text_color=col),
        )
        self.posing_panel.pack(fill="both", expand=True)

    def _scan_ports_for_child(self) -> List[str]:
        self._refresh_ports()
        return list(self.detected_ports)

    def _release_single_arm_port(self, port: str) -> None:
        p = str(port or "").strip().upper()
        if not p:
            return
        released = False
        for arm in (self.leader_arms + self.follower_arms):
            if arm.port.strip().upper() == p and (arm.is_connected or arm.bus or arm.esp32_driver):
                if self.teleop_active:
                    self.teleop_active = False
                    self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)
                # Mark disconnected BEFORE closing serial objects so _multi_arm_sync_loop skips cleanly
                arm.is_connected = False
                arm.torque_enabled = False
                bus = arm.bus
                arm.bus = None
                esp = arm.esp32_driver
                arm.esp32_driver = None
                if bus:
                    try:
                        bus.set_torque_all(self.motor_ids, enable=False)
                    except Exception:
                        pass
                    try:
                        bus.close()
                    except Exception:
                        pass
                if esp:
                    try:
                        esp.close()
                    except Exception:
                        pass
                released = True
        if released:
            self.is_connected = any(a.is_connected for a in (self.leader_arms + self.follower_arms))
            if not self.is_connected:
                self.top_connect_btn.configure(text="🔌 اتصال بالكل (Connect All)", fg_color=ACCENT_BLUE)
                self.top_teleop_btn.configure(state="disabled")
            self._refresh_arm_cards()
            self._update_joint_detail_view()
            time.sleep(0.25)

    # =========================================================
    # التبويب 1: إدارة الأذرع والمعايرة وسرعات المفاصل (مع دعم ESP32 Leader)
    # =========================================================
    def _build_arms_management_tab(self):
        parent = self.tab_arms
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=6, pady=6)

        # اللوحة اليسرى: شجرة الأذرع (مرنة العرض حسب حجم الشاشة)
        left_panel = ctk.CTkFrame(container, width=390, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        left_panel.pack(side="left", fill="both", padx=(0, 6), pady=0)

        hdr = ctk.CTkFrame(left_panel, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(hdr, text="قائمة الأذرع النشطة", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(hdr, text="تحديث المنافذ ↻", width=95, height=26, fg_color=BORDER_COLOR, hover_color=BORDER_COLOR, font=ctk.CTkFont(size=11), command=self._refresh_ports).pack(side="right")

        add_bar = ctk.CTkFrame(left_panel, fg_color="transparent")
        add_bar.pack(fill="x", padx=12, pady=(4, 10))

        ctk.CTkButton(add_bar, text="➕ إضافة Leader (Servo / ESP32)", fg_color=BORDER_COLOR, hover_color=BORDER_COLOR, font=ctk.CTkFont(size=12), width=200, height=32, command=self.add_leader_arm).pack(side="left", padx=(0, 4), expand=True, fill="x")
        ctk.CTkButton(add_bar, text="➕ إضافة ذراع Follower", fg_color=BORDER_COLOR, hover_color=BORDER_COLOR, font=ctk.CTkFont(size=12), width=180, height=32, command=self.add_follower_arm).pack(side="right", padx=(4, 0), expand=True, fill="x")

        self.arms_scroll_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self.arms_scroll_frame.pack(fill="both", expand=True, padx=8, pady=4)
        self._refresh_arm_cards()

        # اللوحة اليمنى: معايرة وسرعات الذراع المحدد (قابلة للتمرير للشاشات الصغيرة)
        right_panel = ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        right_panel.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=0)

        det_hdr = ctk.CTkFrame(right_panel, fg_color="transparent")
        det_hdr.pack(fill="x", padx=14, pady=(10, 6))

        self.selected_arm_title = ctk.CTkLabel(det_hdr, text="إعدادات ومعايرة: Leader Arm 1 [ESP32 Encoder]", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color=STATUS_INFO)
        self.selected_arm_title.pack(side="left")

        self.arm_save_calib_btn = ctk.CTkButton(det_hdr, text="💾 حفظ الإعدادات", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=12, weight="bold"), width=120, height=32, command=self._save_calibration_json)
        self.arm_save_calib_btn.pack(side="right", padx=4)

        self.arm_calib_btn = ctk.CTkButton(det_hdr, text="🎯 تثبيت نقطة الصفر (Calibrate Zero)", fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=12, weight="bold"), width=215, height=32, command=self.calibrate_selected_arm)
        self.arm_calib_btn.pack(side="right", padx=4)

        self.arm_torque_btn = ctk.CTkButton(det_hdr, text="⚡ عزم الذراع (Torque)", fg_color=HOVER_NEUTRAL, hover_color=HOVER_BLUE, font=ctk.CTkFont(size=12, weight="bold"), width=145, height=32, command=self.toggle_selected_arm_torque)
        self.arm_torque_btn.pack(side="right", padx=4)

        # شريط معايرة حدود الـ Follower وكتابتها في EEPROM المواتير
        lim_bar = ctk.CTkFrame(right_panel, fg_color=CARD_HEADER, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        lim_bar.pack(fill="x", padx=12, pady=(2, 4))

        ctk.CTkLabel(lim_bar, text="معايرة حدود المواتير (EEPROM):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=10, pady=6)
        self.arm_scan_btn = ctk.CTkButton(
            lim_bar, text="📏 مسح حدود الـ Follower (Min/Max)", fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=12, weight="bold"), width=230, height=28, command=self.toggle_minmax_scan
        )
        self.arm_scan_btn.pack(side="left", padx=6, pady=6)

        ctk.CTkButton(
            lim_bar, text="🔓 فتح الحدود الكاملة (0..4095)", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=12), width=200, height=28, command=self.unlock_follower_eeprom_limits
        ).pack(side="left", padx=6, pady=6)

        joints_frame = ctk.CTkFrame(right_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        joints_frame.pack(fill="both", expand=True, padx=12, pady=8)

        j_hdr = ctk.CTkFrame(joints_frame, fg_color=BTN_NEUTRAL, height=32)
        j_hdr.pack(fill="x", padx=6, pady=(6, 4))
        cols = [
            ("المفصل", 60), ("القراءة (12-bit)", 100), ("مؤشر الحركة", 120),
            ("الهدف / المغناطيس", 160), ("مقياس الحركة", 140), ("السرعة", 125), ("الاتجاه", 70)
        ]
        for t, w in cols:
            ctk.CTkLabel(j_hdr, text=t, width=w, font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=2)

        self.joint_detail_rows = []
        for j in range(1, 7):
            r = ctk.CTkFrame(joints_frame, fg_color=CARD_BG, height=38)
            r.pack(fill="x", padx=6, pady=3)

            lbl = ctk.CTkLabel(r, text=f"J{j}", width=60, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY)
            lbl.pack(side="left", padx=2)

            pos_lbl = ctk.CTkLabel(r, text="2048", width=100, font=ctk.CTkFont(family="Consolas", size=12))
            pos_lbl.pack(side="left", padx=2)

            bar = ctk.CTkProgressBar(r, width=120, progress_color=STATUS_OK)
            bar.set(0.5)
            bar.pack(side="left", padx=2)

            off_lbl = ctk.CTkLabel(r, text="Target: 2048", width=160, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=TEXT_PRIMARY)
            off_lbl.pack(side="left", padx=2)

            scale_slider = ctk.CTkSlider(r, from_=0.25, to=1.50, number_of_steps=25, width=90, button_color=TEXT_PRIMARY, progress_color=HOVER_BLUE, command=lambda val, jid=j: self._on_joint_scale_change(jid, val))
            scale_slider.set(1.0)
            scale_slider.pack(side="left", padx=2)

            scale_lbl = ctk.CTkLabel(r, text="1.00x", width=42, font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED)
            scale_lbl.pack(side="left", padx=1)

            spd_slider = ctk.CTkSlider(r, from_=200, to=3000, number_of_steps=28, width=80, button_color=TEXT_PRIMARY, progress_color=HOVER_BLUE, command=lambda val, jid=j: self._on_joint_speed_change(jid, val))
            spd_slider.set(1000)
            spd_slider.pack(side="left", padx=2)

            spd_val_lbl = ctk.CTkLabel(r, text="1000", width=40, font=ctk.CTkFont(family="Consolas", size=11))
            spd_val_lbl.pack(side="left", padx=1)

            dir_btn = ctk.CTkButton(r, text="عادي +1", width=66, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=lambda jid=j: self._toggle_joint_dir(jid))
            dir_btn.pack(side="left", padx=2)

            self.joint_detail_rows.append({
                "pos_lbl": pos_lbl, "bar": bar, "off_lbl": off_lbl,
                "scale_slider": scale_slider, "scale_lbl": scale_lbl,
                "slider": spd_slider, "spd_lbl": spd_val_lbl, "dir_btn": dir_btn
            })

    def _refresh_arm_cards(self):
        for widget in self.arms_scroll_frame.winfo_children():
            widget.destroy()

        all_arms = self.leader_arms + self.follower_arms
        for arm in all_arms:
            card = ctk.CTkFrame(self.arms_scroll_frame, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
            card.pack(fill="x", padx=4, pady=5)

            top_r = ctk.CTkFrame(card, fg_color="transparent")
            top_r.pack(fill="x", padx=10, pady=(6, 2))

            is_leader = (arm.arm_type == "Leader")
            tag_color = CARD_HEADER if is_leader else CARD_HEADER
            ctk.CTkLabel(top_r, text=f" {arm.arm_type} ", fg_color=tag_color, corner_radius=4, font=ctk.CTkFont(size=10, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(top_r, text=arm.name, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")

            ctk.CTkButton(top_r, text="تحديد وضبط ⚙", width=85, height=24, fg_color=BORDER_COLOR, hover_color=BORDER_COLOR, font=ctk.CTkFont(size=11), command=lambda a=arm: self._select_arm_to_configure(a)).pack(side="right")

            bot_r = ctk.CTkFrame(card, fg_color="transparent")
            bot_r.pack(fill="x", padx=10, pady=(2, 6))

            ctk.CTkLabel(bot_r, text="المنفذ:", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(side="left", padx=(0, 4))
            port_var = ctk.StringVar(value=arm.port)
            combo = ctk.CTkComboBox(bot_r, values=self.detected_ports, variable=port_var, width=95, height=24, font=ctk.CTkFont(size=11), command=lambda p, a=arm: self._on_arm_port_change(a, p))
            combo.pack(side="left", padx=4)

            if is_leader:
                mode_var = ctk.StringVar(value=arm.source_mode)
                m_combo = ctk.CTkComboBox(
                    bot_r, values=["Feetech Servo", "ESP32 Encoder"], variable=mode_var,
                    width=118, height=24, font=ctk.CTkFont(size=11),
                    command=lambda m, a=arm: self._on_leader_mode_change(a, m)
                )
                m_combo.pack(side="left", padx=4)

            status_text = "متصل ●" if arm.is_connected else "غير متصل ○"
            status_color = STATUS_OK if arm.is_connected else TEXT_MUTED
            ctk.CTkLabel(bot_r, text=status_text, font=ctk.CTkFont(size=11), text_color=status_color).pack(side="right", padx=6)

            if len(all_arms) > 2 and ((is_leader and len(self.leader_arms) > 1) or (not is_leader and len(self.follower_arms) > 1)):
                ctk.CTkButton(bot_r, text="✕", width=24, height=24, fg_color="transparent", hover_color=HOVER_RED, text_color=STATUS_ERR, command=lambda a=arm: self._remove_arm(a)).pack(side="right", padx=2)

    def _on_leader_mode_change(self, arm: ArmSlotData, mode: str):
        arm.source_mode = mode

    def _select_arm_to_configure(self, arm: ArmSlotData):
        self.selected_target_arm = arm
        mode_hint = f" [{arm.source_mode}]" if arm.arm_type == "Leader" else ""
        self.selected_arm_title.configure(text=f"إعدادات ومعايرة: {arm.name}{mode_hint}")
        self._update_joint_detail_view()

    def _update_joint_detail_view(self):
        arm = self.selected_target_arm
        if not arm:
            return
        if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder":
            self.arm_torque_btn.configure(text="ESP32 (بدون عزم)", fg_color=BTN_NEUTRAL)
        elif arm.torque_enabled:
            self.arm_torque_btn.configure(text="🔒 تعطيل العزم (Torque OFF)", fg_color=ACCENT_GREEN)
        else:
            self.arm_torque_btn.configure(text="⚡ تفعيل العزم (Torque ON)", fg_color=HOVER_NEUTRAL)

        for j in range(1, 7):
            row = self.joint_detail_rows[j - 1]
            if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder":
                cont_val = int(round(arm.continuous_positions.get(j, arm.positions.get(j, 2048))))
                row["pos_lbl"].configure(text=f"{cont_val:5d} (cont)")
                row["bar"].set(max(0.0, min(1.0, (cont_val % 4096) / 4095.0)))
            else:
                pos = arm.positions.get(j, 2048)
                row["pos_lbl"].configure(text=f"{pos:4d} / 4095")
                row["bar"].set(max(0.0, min(1.0, pos / 4095.0)))

            if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder" and arm.esp32_driver:
                lbl_ar, col_hex, st_b, agc_v, _ = arm.esp32_driver.get_magnet_health(j)
                row["off_lbl"].configure(text=lbl_ar, text_color=col_hex)
            elif arm.arm_type == "Follower":
                pos = arm.positions.get(j, 2048)
                tgt = arm.mapped_targets.get(j, 2048)
                diff_t = abs(tgt - pos)
                col = STATUS_OK if diff_t < 60 else (STATUS_WARN if diff_t < 250 else STATUS_ERR)
                if arm.is_scanning_minmax:
                    row["off_lbl"].configure(text=f"[{arm.min_12bit[j]}..{arm.max_12bit[j]}]", text_color=STATUS_WARN)
                else:
                    row["off_lbl"].configure(text=f"T:{tgt} [{arm.min_12bit[j]}..{arm.max_12bit[j]}]", text_color=col)
            else:
                row["off_lbl"].configure(text=f"Δ: {arm.zero_offsets.get(j, 0)}", text_color=STATUS_INFO)

            sc = arm.joint_scales.get(j, 1.0)
            row["scale_slider"].set(sc)
            row["scale_lbl"].configure(text=f"{sc:.2f}x")

            spd = arm.joint_speeds.get(j, 1000)
            row["slider"].set(spd)
            row["spd_lbl"].configure(text=str(spd))

            d = arm.directions.get(j, 1)
            row["dir_btn"].configure(
                text="عادي +1" if d == 1 else "معكوس -1",
                fg_color=BTN_NEUTRAL if d == 1 else HOVER_BLUE
            )

    def _on_joint_scale_change(self, jid: int, val: float):
        if self.selected_target_arm:
            sc = round(float(val), 2)
            self.selected_target_arm.joint_scales[jid] = sc
            self.joint_detail_rows[jid - 1]["scale_lbl"].configure(text=f"{sc:.2f}x")

    def _on_joint_speed_change(self, jid: int, val: float):
        if self.selected_target_arm:
            spd = int(val)
            self.selected_target_arm.joint_speeds[jid] = spd
            self.joint_detail_rows[jid - 1]["spd_lbl"].configure(text=str(spd))
            if self.selected_target_arm.bus and self.selected_target_arm.bus.is_open:
                self.selected_target_arm.bus.set_profile(jid, speed=spd, acc=0)

    def _toggle_joint_dir(self, jid: int):
        if self.selected_target_arm:
            cur = self.selected_target_arm.directions.get(jid, 1)
            new_d = -1 if cur == 1 else 1
            self.selected_target_arm.directions[jid] = new_d
            self.joint_detail_rows[jid - 1]["dir_btn"].configure(
                text="عادي +1" if new_d == 1 else "معكوس -1",
                fg_color=BTN_NEUTRAL if new_d == 1 else HOVER_BLUE
            )
            # إعادة تثبيت نقطة الصفر اللحظية لهذا المفصل لمنع أي قفزة عند العكس المباشر
            ref_leader = self.leader_arms[0] if self.leader_arms else None
            if ref_leader and ref_leader.is_connected:
                l_c = int(round(ref_leader.continuous_positions.get(jid, ref_leader.positions.get(jid, 2048))))
                ref_leader.home_12bit[jid] = l_c
                for f_arm in self.follower_arms:
                    if f_arm.is_connected:
                        f_p = f_arm.positions.get(jid, 2048)
                        f_arm.home_12bit[jid] = f_p
                        f_arm.filtered_targets[jid] = float(f_p)
                        f_arm.last_sent_targets[jid] = int(f_p)

    def _on_arm_port_change(self, arm: ArmSlotData, new_port: str):
        arm.port = new_port

    def add_leader_arm(self):
        new_id = len(self.leader_arms) + 1
        p = self.detected_ports[0] if self.detected_ports else "COM1"
        self.leader_arms.append(ArmSlotData(arm_id=new_id, arm_type="Leader", port=p, source_mode="Feetech Servo"))
        self._refresh_arm_cards()
        self._refresh_telemetry_selector()

    def add_follower_arm(self):
        new_id = len(self.follower_arms) + 1
        p = self.detected_ports[0] if self.detected_ports else "COM1"
        self.follower_arms.append(ArmSlotData(arm_id=new_id, arm_type="Follower", port=p))
        self._refresh_arm_cards()
        self._refresh_telemetry_selector()

    def _remove_arm(self, arm: ArmSlotData):
        if arm.bus:
            arm.bus.close()
        if arm.esp32_driver:
            arm.esp32_driver.close()
        if arm.arm_type == "Leader" and len(self.leader_arms) > 1:
            self.leader_arms.remove(arm)
        elif arm.arm_type == "Follower" and len(self.follower_arms) > 1:
            self.follower_arms.remove(arm)
        self.selected_target_arm = self.follower_arms[0]
        self._refresh_arm_cards()
        self._refresh_telemetry_selector()
        self._select_arm_to_configure(self.selected_target_arm)

    def toggle_minmax_scan(self):
        """مسح الحد الأدنى والأقصى (Min/Max) للذراع التابع وحفظه مباشرة في EEPROM المواتير (0x09..0x0C)."""
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="يرجى توصيل ذراع الـ Follower أولاً لمسح الحدود!", text_color=STATUS_ERR)
            return

        if not arm.is_scanning_minmax:
            arm.torque_enabled = False
            arm.bus.set_torque_all(self.motor_ids, enable=False)
            arm.is_scanning_minmax = True
            for m in self.motor_ids:
                cur = arm.positions.get(m, 2048)
                arm.min_12bit[m] = cur
                arm.max_12bit[m] = cur
            self.arm_scan_btn.configure(text="⏹ إنهاء وكتابة الحدود في EEPROM", fg_color=ACCENT_RED)
            self.status_lbl.configure(
                text=f"📏 جاري مسح {arm.name}: حرك كل مفصل لأقصى Min وأقصى Max بيدك ثم اضغط إنهاء!",
                text_color=STATUS_WARN
            )
        else:
            arm.is_scanning_minmax = False
            arm.has_minmax_calib = True
            self.arm_scan_btn.configure(text="📏 مسح حدود الـ Follower (Min/Max)", fg_color=ACCENT_AMBER)

            written = 0
            for m in self.motor_ids:
                mn = max(0, min(4095, arm.min_12bit[m]))
                mx = max(0, min(4095, arm.max_12bit[m]))
                if arm.bus.write_angle_limits(m, mn, mx):
                    written += 1

            self.status_lbl.configure(
                text=f"✓ تم حفظ حدود Min/Max في EEPROM لـ {written}/6 مواتير في {arm.name} بنجاح!",
                text_color=STATUS_OK
            )
            self._save_calibration_json()
        self._update_joint_detail_view()

    def unlock_follower_eeprom_limits(self):
        """إعادة فتح حدود المواتير في EEPROM إلى النطاق الكامل (0..4095)."""
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="يرجى توصيل ذراع الـ Follower أولاً!", text_color=STATUS_ERR)
            return
        arm.torque_enabled = False
        arm.bus.set_torque_all(self.motor_ids, enable=False)
        ok_cnt = 0
        for m in self.motor_ids:
            arm.min_12bit[m] = 0
            arm.max_12bit[m] = 4095
            if arm.bus.write_angle_limits(m, 0, 4095):
                ok_cnt += 1
        arm.has_minmax_calib = False
        self.status_lbl.configure(text=f"🔓 تم فتح حدود EEPROM الكاملة (0..4095) لـ {ok_cnt}/6 مواتير!", text_color=STATUS_OK)
        self._update_joint_detail_view()

    def _save_calibration_json(self):
        cfg = {}
        for arm in (self.leader_arms + self.follower_arms):
            cfg[arm.name] = {
                "min_12bit": {str(k): int(v) for k, v in arm.min_12bit.items()},
                "max_12bit": {str(k): int(v) for k, v in arm.max_12bit.items()},
                "zero_offsets": {str(k): int(v) for k, v in arm.zero_offsets.items()},
                "home_12bit": {str(k): int(v) for k, v in arm.home_12bit.items()},
                "directions": {str(k): int(v) for k, v in arm.directions.items()},
                "joint_scales": {str(k): float(v) for k, v in arm.joint_scales.items()},
                "has_minmax_calib": arm.has_minmax_calib,
                "joint_speeds": {str(k): int(v) for k, v in arm.joint_speeds.items()},
            }
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration_12bit.json")
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2)
            self.status_lbl.configure(text="💾 تم حفظ معايرة الـ 12-bit في calibration_12bit.json بنجاح!", text_color=STATUS_OK)
        except Exception as e:
            self.status_lbl.configure(text=f"خطأ في حفظ المعايرة: {e}", text_color=STATUS_ERR)

    def _load_calibration_json(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "calibration_12bit.json")
        if not os.path.exists(path):
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                cfg = json.load(f)
            for arm in (self.leader_arms + self.follower_arms):
                if arm.name in cfg:
                    d = cfg[arm.name]
                    for k, v in d.get("min_12bit", {}).items(): arm.min_12bit[int(k)] = int(v)
                    for k, v in d.get("max_12bit", {}).items(): arm.max_12bit[int(k)] = int(v)
                    for k, v in d.get("zero_offsets", {}).items(): arm.zero_offsets[int(k)] = int(v)
                    for k, v in d.get("home_12bit", {}).items(): arm.home_12bit[int(k)] = int(v)
                    for k, v in d.get("directions", {}).items(): arm.directions[int(k)] = int(v)
                    for k, v in d.get("joint_scales", {}).items(): arm.joint_scales[int(k)] = float(v)
                    for k, v in d.get("joint_speeds", {}).items(): arm.joint_speeds[int(k)] = int(v)
                    arm.has_minmax_calib = bool(d.get("has_minmax_calib", False))
        except Exception:
            pass

    def calibrate_selected_arm(self):
        """تثبيت نقطة الصفر للـ Leader وجميع أذرع الـ Follower المتصلة معاً في ضغطة واحدة."""
        ref_leader = self.leader_arms[0] if self.leader_arms else None
        if not ref_leader or not ref_leader.is_connected:
            self.status_lbl.configure(text="يرجى توصيل ذراع القائد (Leader) أولاً لإجراء المعايرة!", text_color=STATUS_ERR)
            return

        # 1. حفظ موضع القائد الحالي كنقطة صفر
        if ref_leader.source_mode == "ESP32 Encoder" and ref_leader.esp32_driver:
            cont = ref_leader.esp32_driver.read_continuous_positions()
            for m in self.motor_ids:
                val = int(round(cont.get(m, 2048.0)))
                ref_leader.continuous_positions[m] = float(val)
                ref_leader.home_12bit[m] = val
                ref_leader.zero_offsets[m] = 0
        else:
            for m in self.motor_ids:
                val = ref_leader.positions.get(m, 2048)
                ref_leader.home_12bit[m] = val
                ref_leader.zero_offsets[m] = 0

        # 2. حفظ موضع كل ذراع تابع متصل ومطابقته تماماً مع القائد
        calibrated_followers = 0
        for f_arm in self.follower_arms:
            if f_arm.is_connected and f_arm.bus and f_arm.bus.is_open:
                for m in self.motor_ids:
                    l_pos = ref_leader.home_12bit[m]
                    f_pos = f_arm.bus.read_position(m)
                    if f_pos is None:
                        f_pos = f_arm.positions.get(m, 2048)
                    f_arm.positions[m] = f_pos
                    f_arm.home_12bit[m] = f_pos
                    f_arm.zero_offsets[m] = f_pos - l_pos
                    f_arm.filtered_targets[m] = float(f_pos)
                    f_arm.last_sent_targets[m] = int(f_pos)
                    f_arm.mapped_targets[m] = int(f_pos)
                f_arm.is_home_calibrated = True
                calibrated_followers += 1

        self.status_lbl.configure(
            text=f"🎯 تم تثبيت نقطة الصفر ومطابقة القائد مع {calibrated_followers} ذراع تابع بنجاح!",
            text_color=STATUS_OK
        )
        self._update_joint_detail_view()

    def toggle_selected_arm_torque(self):
        arm = self.selected_target_arm
        if not arm or not arm.bus or not arm.bus.is_open:
            return
        arm.torque_enabled = not arm.torque_enabled
        arm.bus.set_torque_all(self.motor_ids, enable=arm.torque_enabled)
        self._update_joint_detail_view()

    # =========================================================
    # التبويب 2: جدول القياسات الحية
    # =========================================================
    def _build_telemetry_tab(self):
        f = self.tab_telemetry

        top_ctrl = ctk.CTkFrame(f, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        top_ctrl.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(top_ctrl, text="اختر الذراع لعرض قياساته الحية:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=12, pady=10)

        self.tel_arm_var = ctk.StringVar(value="Follower Arm 1")
        self.tel_arm_combo = ctk.CTkComboBox(
            top_ctrl, values=["Leader Arm 1", "Follower Arm 1"], variable=self.tel_arm_var,
            width=180, font=ctk.CTkFont(size=12)
        )
        self.tel_arm_combo.pack(side="left", padx=8)

        ctk.CTkButton(top_ctrl, text="فحص المواتير (Ping) ↻", width=140, height=28, fg_color=BORDER_COLOR, command=self._ping_active_bus).pack(side="left", padx=8)

        self.tel_info_lbl = ctk.CTkLabel(top_ctrl, text="بيانات رقمية حية من مسجلات المواتير مباشرة", text_color=STATUS_INFO)
        self.tel_info_lbl.pack(side="right", padx=16)

        tbl = ctk.CTkScrollableFrame(f, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        tbl.pack(fill="both", expand=True, padx=10, pady=6)

        col_hdr = ctk.CTkFrame(tbl, fg_color=BTN_NEUTRAL, height=32)
        col_hdr.pack(fill="x", padx=8, pady=(8, 4))
        headers = [
            ("الموتور", 90), ("الحالة", 90), ("الموقع والدرجة", 180),
            ("شريط الموضع", 210), ("الحمل والعزم (%)", 140), ("استهلاك التيار", 130),
            ("جهد التغذية", 100), ("الحرارة", 90)
        ]
        for t, w in headers:
            ctk.CTkLabel(col_hdr, text=t, width=w, font=ctk.CTkFont(weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=4, pady=6)

        self.tel_rows = []
        for m_id in range(1, 7):
            r = ctk.CTkFrame(tbl, fg_color=CARD_BG, height=36)
            r.pack(fill="x", padx=8, pady=3)

            c_id = ctk.CTkLabel(r, text=f"ID {m_id}", width=90, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY)
            c_id.pack(side="left", padx=4, pady=6)

            c_stat = ctk.CTkLabel(r, text="OFFLINE", width=90, text_color=TEXT_MUTED, font=ctk.CTkFont(family="Consolas"))
            c_stat.pack(side="left", padx=4)

            c_pos = ctk.CTkLabel(r, text="---- (---.-°)", width=180, font=ctk.CTkFont(family="Consolas"))
            c_pos.pack(side="left", padx=4)

            c_bar = ctk.CTkProgressBar(r, width=210, progress_color=STATUS_OK)
            c_bar.set(0.5)
            c_bar.pack(side="left", padx=4)

            c_load = ctk.CTkLabel(r, text="  0.0 %", width=140, font=ctk.CTkFont(family="Consolas"))
            c_load.pack(side="left", padx=4)

            c_cur = ctk.CTkLabel(r, text="  0.0 mA", width=130, font=ctk.CTkFont(family="Consolas"))
            c_cur.pack(side="left", padx=4)

            c_volt = ctk.CTkLabel(r, text="--.- V", width=100, font=ctk.CTkFont(family="Consolas"))
            c_volt.pack(side="left", padx=4)

            c_temp = ctk.CTkLabel(r, text="-- °C", width=90, font=ctk.CTkFont(family="Consolas"))
            c_temp.pack(side="left", padx=4)

            self.tel_rows.append({
                "stat": c_stat, "pos": c_pos, "bar": c_bar,
                "load": c_load, "cur": c_cur, "volt": c_volt, "temp": c_temp
            })

    def _refresh_telemetry_selector(self):
        names = [a.name for a in (self.leader_arms + self.follower_arms)]
        self.tel_arm_combo.configure(values=names)

    def _ping_active_bus(self):
        sel_name = self.tel_arm_var.get()
        arm = next((a for a in (self.leader_arms + self.follower_arms) if a.name == sel_name), None)
        if not arm or not arm.bus or not arm.bus.is_open:
            self.tel_info_lbl.configure(text=f"{sel_name} غير متصل أو يعمل بوضع ESP32", text_color=STATUS_ERR)
            return
        online = sum(1 for m in self.motor_ids if arm.bus.ping(m))
        self.tel_info_lbl.configure(text=f"فحص {sel_name}: {online}/6 مواتير متصلة وتستجيب!", text_color=STATUS_OK)

    # =========================================================
    # التبويب 3: مبرمج السيرفوهات المدمج (Servo ID Programmer)
    # =========================================================
    def _build_programmer_tab(self):
        f = self.tab_programmer
        container = ctk.CTkScrollableFrame(f, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=12, pady=12)

        note_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        note_card.pack(fill="x", padx=6, pady=(0, 10))

        ctk.CTkLabel(note_card, text="⚠️ إرشادات برمجة السيرفوهات:", font=ctk.CTkFont(size=14, weight="bold"), text_color=STATUS_WARN).pack(anchor="w", padx=14, pady=(10, 2))
        ctk.CTkLabel(
            note_card,
            text="1. قم بتوصيل السيرفو المراد تغيير رقمه منفرداً بالبوردة أو تأكد من معرفة رقمه الحالي.\n"
                 "2. اختر المنفذ (COM Port) واضغط 'فحص السيرفوهات المتصلة' لاكتشاف المعرف الحالي.\n"
                 "3. أدخل المعرف القديم والمعرف الجديد المطلوب (من 1 إلى 253)، ثم اضغط 'برمجة وحفظ في EEPROM'.",
            font=ctk.CTkFont(size=12), text_color=TEXT_MUTED, justify="left"
        ).pack(anchor="w", padx=14, pady=(0, 10))

        ctrl_card = ctk.CTkFrame(container, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ctrl_card.pack(fill="x", padx=6, pady=6)

        p_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        p_row.pack(fill="x", padx=14, pady=10)

        ctk.CTkLabel(p_row, text="منفذ البوردة (COM Port):", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 6))
        self.prog_port_var = ctk.StringVar(value=self.detected_ports[0])
        self.prog_port_combo = ctk.CTkComboBox(p_row, values=self.detected_ports, variable=self.prog_port_var, width=120)
        self.prog_port_combo.pack(side="left", padx=6)

        ctk.CTkButton(p_row, text="🔍 فحص ومسح السيرفوهات (Scan Bus)", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(weight="bold"), width=200, height=32, command=self._prog_scan_servos).pack(side="left", padx=12)

        id_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        id_row.pack(fill="x", padx=14, pady=(4, 14))

        ctk.CTkLabel(id_row, text="المعرف الحالي (Old ID):", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 6))
        self.old_id_entry = ctk.CTkEntry(id_row, width=80, font=ctk.CTkFont(family="Consolas", size=13))
        self.old_id_entry.insert(0, "1")
        self.old_id_entry.pack(side="left", padx=6)

        ctk.CTkLabel(id_row, text="المعرف الجديد (New ID):", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(14, 6))
        self.new_id_entry = ctk.CTkEntry(id_row, width=80, font=ctk.CTkFont(family="Consolas", size=13))
        self.new_id_entry.insert(0, "2")
        self.new_id_entry.pack(side="left", padx=6)

        ctk.CTkButton(id_row, text="💾 برمجة وحفظ في EEPROM", fg_color=ACCENT_TEAL, hover_color=ACCENT_TEAL, font=ctk.CTkFont(size=13, weight="bold"), width=210, height=34, command=self._prog_execute_id_change).pack(side="left", padx=16)

        log_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(fill="both", expand=True, padx=6, pady=6)

        ctk.CTkLabel(log_card, text="سجل الفحص والبرمجة:", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(10, 4))
        self.prog_log_box = ctk.CTkTextbox(log_card, font=ctk.CTkFont(family="Consolas", size=12), text_color=STATUS_INFO)
        self.prog_log_box.pack(fill="both", expand=True, padx=12, pady=(0, 12))
        self._prog_log("جاهز للعمل. قم بتوصيل السيرفو واضغط على 'فحص ومسح السيرفوهات'.")

    def _prog_log(self, text: str):
        self.prog_log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
        self.prog_log_box.see("end")

    def _prog_scan_servos(self):
        port = self.prog_port_var.get()
        self._prog_log(f"بدء مسح السيرفوهات على المنفذ {port}...")
        threading.Thread(target=lambda: self.after(0, lambda res=scan_servos(port, max_id=15): self._prog_handle_scan_results(res)), daemon=True).start()

    def _prog_handle_scan_results(self, results: list):
        if not results:
            self._prog_log("لم يتم العثور على أي سيرفو يستجيب! تأكد من كابل التغذية وتوصيل خط البيانات.")
        else:
            self._prog_log(f"تم اكتشاف {len(results)} سيرفو:")
            for s in results:
                self._prog_log(f"  ● Servo ID {s['id']}: الموقع={s['position']} | الجهد={s['voltage']:.1f}V | الحرارة={s['temp']}°C")
            self.old_id_entry.delete(0, "end")
            self.old_id_entry.insert(0, str(results[0]["id"]))

    def _prog_execute_id_change(self):
        port = self.prog_port_var.get()
        try:
            old_id = int(self.old_id_entry.get().strip())
            new_id = int(self.new_id_entry.get().strip())
        except ValueError:
            self._prog_log("خطأ: يرجى إدخال أرقام صحيحة للمعرفات!")
            return
        self._prog_log(f"جاري برمجة السيرفو من ID {old_id} إلى ID {new_id}...")
        threading.Thread(target=lambda: self.after(0, lambda ok_msg=program_servo_id(port, old_id, new_id): self._prog_log(f"{'✓' if ok_msg[0] else '✗'} {ok_msg[1]}")), daemon=True).start()

    # =========================================================
    # التبويب 4: LeRobot Workflow & Automatic Terminal Launcher (Ported from V5)
    # =========================================================
    def _load_lerobot_profile(self) -> Dict[str, Any]:
        default_f = "COM42" if "COM42" in self.detected_ports else (self.follower_arms[0].port if self.follower_arms else "COM42")
        default_l = "COM41"
        defaults = {
            "follower_port": default_f,
            "leader_port": default_l,
            "follower_id": "my_follower",
            "leader_id": "my_leader",
            "arm_type": "so101 (SO-101)",
            "leader_type": "esp32_as5600_leader (ESP32 COM41)",
            "top_cam_index": 1,
            "wrist_cam_index": 0,
            "front_cam_index": 2,
            "cam_width": 640,
            "cam_height": 480,
            "fps": 30,
            "use_mjpg": True,
            "enable_top_cam": True,
            "enable_wrist_cam": True,
            "enable_front_cam": True,
            "repo_id": "voidstore/so101_pick_place",
            "single_task": "Pick the target object and place it into the box",
            "num_episodes": 30,
            "episode_time_s": 13,
            "reset_time_s": 5,
            "push_to_hub": False,
            "display_data": False,
            "policy_type": "act",
            "batch_size": 32,
            "train_steps": 25000,
            "save_freq": 5000,
            "device": "cuda",
            "rollout_interp": 1,
            "rollout_n_action_steps": "Auto",
            "rollout_fps": 30,
            "rollout_temporal_ensemble": "",
        }
        if self.lerobot_profile_path.exists():
            try:
                data = json.loads(self.lerobot_profile_path.read_text(encoding="utf-8"))
                defaults.update(data)
            except Exception:
                pass
        for r_key, base_key in (
            ("rollout_follower_port", "follower_port"),
            ("rollout_follower_id", "follower_id"),
            ("rollout_enable_top_cam", "enable_top_cam"),
            ("rollout_top_cam_index", "top_cam_index"),
            ("rollout_enable_wrist_cam", "enable_wrist_cam"),
            ("rollout_wrist_cam_index", "wrist_cam_index"),
            ("rollout_enable_front_cam", "enable_front_cam"),
            ("rollout_front_cam_index", "front_cam_index"),
        ):
            defaults.setdefault(r_key, defaults[base_key])
        return defaults

    def _save_lerobot_profile(self):
        self._sync_lerobot_profile_from_ui()
        self.lerobot_profile_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self.lerobot_profile_path.write_text(json.dumps(self.lerobot_profile, indent=2), encoding="utf-8")
            self._lr_log("[✓] تم حفظ إعدادات LeRobot بنجاح (Saved LeRobot Profile).")
            self.status_lbl.configure(text="💾 تم حفظ إعدادات LeRobot في config/lerobot_profile.json", text_color=STATUS_OK)
        except Exception as e:
            self._lr_log(f"[✗] خطأ في حفظ الإعدادات: {e}")

    @staticmethod
    def _parse_cam_index(widget: Any, fallback: int) -> int:
        try:
            return int(str(widget.get()).strip())
        except Exception:
            return fallback

    def _sync_lerobot_profile_from_ui(self):
        try:
            res_parts = self.lr_res_combo.get().lower().split("x")
            w = int(res_parts[0])
            h = int(res_parts[1])
        except Exception:
            w, h = 640, 480

        self.lerobot_profile.update({
            "follower_port": self.lr_follower_port.get().strip(),
            "leader_port": self.lr_leader_port.get().strip(),
            "follower_id": self.lr_follower_id.get().strip() or "my_follower",
            "leader_id": self.lr_leader_id.get().strip() or "my_leader",
            "arm_type": self.lr_arm_type.get(),
            "leader_type": self.lr_leader_type.get(),
            "top_cam_index": self._parse_cam_index(self.lr_top_cam, 1),
            "wrist_cam_index": self._parse_cam_index(self.lr_wrist_cam, 0),
            "front_cam_index": self._parse_cam_index(self.lr_front_cam, 2) if hasattr(self, "lr_front_cam") else 2,
            "cam_width": w,
            "cam_height": h,
            "fps": int(self.lr_fps_entry.get() or 30),
            "use_mjpg": bool(self.lr_mjpg_chk.get()),
            "enable_top_cam": bool(self.lr_top_enable_chk.get()),
            "enable_wrist_cam": bool(self.lr_wrist_enable_chk.get()),
            "enable_front_cam": bool(self.lr_front_enable_chk.get()) if hasattr(self, "lr_front_enable_chk") else True,
            "repo_id": self.lr_repo_entry.get().strip() or "voidstore/so101_pick_place",
            "single_task": self.lr_task_entry.get().strip() or "Pick the target object and place it into the box",
            "num_episodes": int(self.lr_episodes_entry.get() or 50),
            "episode_time_s": int(self.lr_ep_time_entry.get() or 20),
            "reset_time_s": int(self.lr_reset_time_entry.get() or 5),
            "push_to_hub": bool(self.lr_push_hub_chk.get()),
            "display_data": bool(self.lr_display_chk.get()),
            "policy_type": self.lr_policy_combo.get(),
            "batch_size": int(self.lr_batch_combo.get() or 32),
            "train_steps": int(self.lr_steps_entry.get() or 25000),
            "save_freq": int(self.lr_save_freq_entry.get() or 5000),
            "device": self.lr_device_combo.get(),
            "rollout_interp": int(self.lr_rollout_interp_combo.get() or 1) if hasattr(self, "lr_rollout_interp_combo") else 1,
            "rollout_n_action_steps": self.lr_rollout_nsteps_entry.get().strip() if hasattr(self, "lr_rollout_nsteps_entry") else "Auto",
            "rollout_fps": int(self.lr_rollout_fps_combo.get() or 30) if hasattr(self, "lr_rollout_fps_combo") else 30,
            "rollout_temporal_ensemble": self.lr_rollout_te_entry.get().strip() if hasattr(self, "lr_rollout_te_entry") else "",
            "rollout_follower_port": self.lr_rollout_port_combo.get().strip() if hasattr(self, "lr_rollout_port_combo") else self.lerobot_profile.get("follower_port", "COM42"),
            "rollout_follower_id": self.lr_rollout_calib_combo.get().strip() if hasattr(self, "lr_rollout_calib_combo") else self.lerobot_profile.get("follower_id", "my_follower"),
            "rollout_enable_top_cam": bool(self.lr_rollout_top_chk.get()) if hasattr(self, "lr_rollout_top_chk") else True,
            "rollout_top_cam_index": self._parse_cam_index(self.lr_rollout_top_cam, 1) if hasattr(self, "lr_rollout_top_cam") else 1,
            "rollout_enable_wrist_cam": bool(self.lr_rollout_wrist_chk.get()) if hasattr(self, "lr_rollout_wrist_chk") else True,
            "rollout_wrist_cam_index": self._parse_cam_index(self.lr_rollout_wrist_cam, 0) if hasattr(self, "lr_rollout_wrist_cam") else 0,
            "rollout_enable_front_cam": bool(self.lr_rollout_front_chk.get()) if hasattr(self, "lr_rollout_front_chk") else False,
            "rollout_front_cam_index": self._parse_cam_index(self.lr_rollout_front_cam, 2) if hasattr(self, "lr_rollout_front_cam") else 2,
        })

    def _safe_handoff_ports_for_lerobot(self, reason: str = "LeRobot CLI"):
        """
        Safe Port & Camera Handoff (Critical):
        Automatically pauses Teleop and disconnects any active GUI serial connections
        (FeetechBus / ESP32 COM ports) before launching a LeRobot terminal command that
        accesses serial ports, preventing PermissionError / Port Busy.
        """
        released_ports = []
        if self.teleop_active:
            self.teleop_active = False
            self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)

        # Close Live Calibration Check window if open
        self._calib_check_running = False
        if self._calib_check_win is not None:
            try:
                if self._calib_check_win.winfo_exists():
                    self._calib_check_win.destroy()
            except Exception:
                pass
            self._calib_check_win = None

        # Ensure any in-flight OpenCV camera preview capture or live stream window releases its camera handles
        live_win = getattr(self, "_lr_live_win", None)
        if live_win is not None:
            try:
                if live_win.winfo_exists():
                    live_win.on_close()
            except Exception:
                pass
            self._lr_live_win = None
        with self._lr_cam_lock:
            pass

        if hasattr(self, "posing_panel") and self.posing_panel.ctrl.is_connected:
            released_ports.append(f"Posing ({self.posing_panel.ctrl.port})")
            self.posing_panel.release_ports()

        if self.is_connected:
            self.is_connected = False
            self.top_connect_btn.configure(text="🔌 اتصال بالكل (Connect All)", fg_color=ACCENT_BLUE)
            self.top_teleop_btn.configure(state="disabled")

        for arm in (self.leader_arms + self.follower_arms):
            if arm.is_connected or arm.bus or arm.esp32_driver:
                released_ports.append(f"{arm.name} ({arm.port})")
                arm.is_connected = False
                arm.torque_enabled = False
                bus = arm.bus
                arm.bus = None
                esp = arm.esp32_driver
                arm.esp32_driver = None
                if bus:
                    try:
                        bus.set_torque_all(self.motor_ids, enable=False)
                    except Exception:
                        pass
                    try:
                        bus.close()
                    except Exception:
                        pass
                if esp:
                    try:
                        esp.close()
                    except Exception:
                        pass

        self._refresh_arm_cards()
        self._update_joint_detail_view()

        # Give Windows USB-CDC / CH340 driver time to fully release handles before CLI launch
        if released_ports:
            time.sleep(0.5)
            msg = f"🔓 تم تحرير المنافذ والكاميرات تلقائياً ({', '.join(released_ports)}) لصالح {reason} لمنع خطأ Port Busy"
        else:
            time.sleep(0.2)
            msg = f"🚀 المنافذ والكاميرات جاهزة ومتاحة — جاري فتح نافذة الطرفية لتشغيل {reason}..."

        self.status_lbl.configure(text=msg, text_color=STATUS_WARN)
        self._lr_log(f"[Handoff] {msg}")

    def _build_lerobot_tab(self):
        parent = self.tab_lerobot
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=8, pady=6)

        # تقسيم التبويب إلى عمودين قابلين للتمرير (Scrollable) حتى يتلاءم مع أي شاشة كمبيوتر أو لابتوب
        left_col = ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        left_col.pack(side="left", fill="both", expand=True, padx=(0, 6), pady=0)

        right_col = ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        right_col.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=0)

        # =====================================================
        # العمود الأيسر - القسم 1: منافذ الأذرع ومعايرة LeRobot
        # =====================================================
        hw_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        hw_card.pack(fill="x", padx=10, pady=(10, 6))

        hw_hdr = ctk.CTkFrame(hw_card, fg_color="transparent")
        hw_hdr.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(hw_hdr, text="1. إعدادات الأذرع ومعايرة LeRobot (Arms & Calibration)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")

        ctk.CTkButton(hw_hdr, text="💾 حفظ الإعدادات", width=110, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._save_lerobot_profile).pack(side="right", padx=2)
        ctk.CTkButton(hw_hdr, text="⇄ عكس المنافذ", width=90, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_swap_ports).pack(side="right", padx=2)
        ctk.CTkButton(hw_hdr, text="مزامنة من تبويب 1", width=115, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_sync_ports_from_tab1).pack(side="right", padx=2)

        # Follower & Leader Port / ID / Type rows
        r_f = ctk.CTkFrame(hw_card, fg_color="transparent")
        r_f.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(r_f, text="Follower Port:", width=95, anchor="w").pack(side="left")
        self.lr_follower_port = ctk.CTkComboBox(r_f, values=self.detected_ports, width=105)
        self.lr_follower_port.set(self.lerobot_profile["follower_port"])
        self.lr_follower_port.pack(side="left", padx=4)

        ctk.CTkLabel(r_f, text="Follower ID:", width=80, anchor="e").pack(side="left", padx=(6, 2))
        self.lr_follower_id = ctk.CTkEntry(r_f, width=115)
        self.lr_follower_id.insert(0, self.lerobot_profile["follower_id"])
        self.lr_follower_id.pack(side="left", padx=4)

        ctk.CTkLabel(r_f, text="Arm Type:", width=70, anchor="e").pack(side="left", padx=(6, 2))
        self.lr_arm_type = ctk.CTkComboBox(r_f, values=["so101 (SO-101)", "so100 (SO-100)"], width=130)
        self.lr_arm_type.set(self.lerobot_profile["arm_type"])
        self.lr_arm_type.pack(side="left", padx=4)

        r_l = ctk.CTkFrame(hw_card, fg_color="transparent")
        r_l.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(r_l, text="Leader Port:", width=95, anchor="w").pack(side="left")
        self.lr_leader_port = ctk.CTkComboBox(r_l, values=self.detected_ports, width=105)
        self.lr_leader_port.set(self.lerobot_profile["leader_port"])
        self.lr_leader_port.pack(side="left", padx=4)

        ctk.CTkLabel(r_l, text="Leader ID:", width=80, anchor="e").pack(side="left", padx=(6, 2))
        self.lr_leader_id = ctk.CTkEntry(r_l, width=115)
        self.lr_leader_id.insert(0, self.lerobot_profile["leader_id"])
        self.lr_leader_id.pack(side="left", padx=4)

        ctk.CTkLabel(r_l, text="Leader Type:", width=75, anchor="e").pack(side="left", padx=(6, 2))
        self.lr_leader_type = ctk.CTkComboBox(
            r_l,
            values=["esp32_as5600_leader (ESP32 COM41)", "so101_leader (Feetech Servo)", "so100_leader (Feetech Servo)"],
            width=185,
        )
        self.lr_leader_type.set(self.lerobot_profile.get("leader_type", "esp32_as5600_leader (ESP32 COM41)"))
        self.lr_leader_type.pack(side="left", padx=4)

        self.lr_calib_status_lbl = ctk.CTkLabel(hw_card, text="Cache: scanning...", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_calib_status_lbl.pack(anchor="w", padx=14, pady=(2, 0))

        # Calibration & Teleop Terminal Launch Buttons
        cal_btns = ctk.CTkFrame(hw_card, fg_color="transparent")
        cal_btns.pack(fill="x", padx=12, pady=(6, 10))

        ctk.CTkButton(
            cal_btns, text="🎯 Calibrate Follower (Terminal)", fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=12, weight="bold"), height=32, command=self._lr_launch_calibrate_follower
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            cal_btns, text="🎯 Calibrate Leader (Terminal)", fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=12, weight="bold"), height=32, command=self._lr_launch_calibrate_leader
        ).pack(side="left", fill="x", expand=True, padx=4)

        ctk.CTkButton(
            cal_btns, text="🎮 LeRobot Teleop (Terminal)", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"), height=32, command=self._lr_launch_teleop
        ).pack(side="left", fill="x", expand=True, padx=4)

        ctk.CTkButton(
            cal_btns, text="🔗 Sync Leader↔Follower Zero", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=12, weight="bold"), height=32, command=self._lr_sync_leader_zero_to_follower
        ).pack(side="left", fill="x", expand=True, padx=(4, 0))

        # Live Calibration Check + Backup / Restore Row (V9)
        cal_tools = ctk.CTkFrame(hw_card, fg_color="transparent")
        cal_tools.pack(fill="x", padx=12, pady=(0, 8))

        ctk.CTkButton(
            cal_tools, text="🔍 فحص تطابق المعايرة اللحظي (Live Check)", fg_color=BTN_INFO, hover_color=HOVER_INFO,
            font=ctk.CTkFont(size=11, weight="bold"), height=28, command=self._lr_open_live_calib_check
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            cal_tools, text="💾 نسخ احتياطي للمعايرة", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11), height=28, width=145, command=self._lr_backup_calibration
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            cal_tools, text="♻️ استعادة المعايرة", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11), height=28, width=125, command=self._lr_restore_calibration
        ).pack(side="left", padx=(3, 0))

        # =====================================================
        # العمود الأيسر - القسم 2: إعدادات الكاميرات (Top & Wrist)
        # =====================================================
        cam_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        cam_card.pack(fill="x", padx=10, pady=6)

        ctk.CTkLabel(cam_card, text="2. إعدادات الكاميرات لـ LeRobot (Cameras & Resolution / FPS / MJPG)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(8, 4))

        c_r1 = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_r1.pack(fill="x", padx=12, pady=3)

        self.lr_top_enable_chk = ctk.CTkCheckBox(c_r1, text="Top:", width=60)
        if self.lerobot_profile.get("enable_top_cam", True):
            self.lr_top_enable_chk.select()
        self.lr_top_enable_chk.pack(side="left")

        self.lr_top_cam = ctk.CTkComboBox(c_r1, values=["0", "1", "2", "3", "4"], width=55)
        self.lr_top_cam.set(str(self.lerobot_profile["top_cam_index"]))
        self.lr_top_cam.pack(side="left", padx=3)

        self.lr_wrist_enable_chk = ctk.CTkCheckBox(c_r1, text="Wrist:", width=65)
        if self.lerobot_profile.get("enable_wrist_cam", True):
            self.lr_wrist_enable_chk.select()
        self.lr_wrist_enable_chk.pack(side="left", padx=(8, 0))

        self.lr_wrist_cam = ctk.CTkComboBox(c_r1, values=["0", "1", "2", "3", "4"], width=55)
        self.lr_wrist_cam.set(str(self.lerobot_profile["wrist_cam_index"]))
        self.lr_wrist_cam.pack(side="left", padx=3)

        self.lr_front_enable_chk = ctk.CTkCheckBox(c_r1, text="Front:", width=65)
        if self.lerobot_profile.get("enable_front_cam", True):
            self.lr_front_enable_chk.select()
        self.lr_front_enable_chk.pack(side="left", padx=(8, 0))

        self.lr_front_cam = ctk.CTkComboBox(c_r1, values=["0", "1", "2", "3", "4"], width=55)
        self.lr_front_cam.set(str(self.lerobot_profile.get("front_cam_index", 2)))
        self.lr_front_cam.pack(side="left", padx=3)

        ctk.CTkButton(c_r1, text="⇄ تبديل", width=60, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_swap_cameras).pack(side="right", padx=2)
        ctk.CTkButton(c_r1, text="🔍 فحص", width=65, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_scan_cameras).pack(side="right", padx=2)

        c_r2 = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_r2.pack(fill="x", padx=12, pady=(3, 4))

        ctk.CTkLabel(c_r2, text="Resolution:").pack(side="left")
        res_default = f"{self.lerobot_profile.get('cam_width', 640)}x{self.lerobot_profile.get('cam_height', 480)}"
        self.lr_res_combo = ctk.CTkComboBox(c_r2, values=["640x480", "1280x720", "320x240"], width=105)
        self.lr_res_combo.set(res_default)
        self.lr_res_combo.pack(side="left", padx=6)

        ctk.CTkLabel(c_r2, text="FPS:").pack(side="left", padx=(10, 2))
        self.lr_fps_entry = ctk.CTkEntry(c_r2, width=55)
        self.lr_fps_entry.insert(0, str(self.lerobot_profile["fps"]))
        self.lr_fps_entry.pack(side="left", padx=4)

        self.lr_mjpg_chk = ctk.CTkCheckBox(c_r2, text="Force MJPG FourCC")
        if self.lerobot_profile.get("use_mjpg", False):
            self.lr_mjpg_chk.select()
        self.lr_mjpg_chk.pack(side="left", padx=14)

        self.lr_display_chk = ctk.CTkCheckBox(c_r2, text="Rerun Viewer (--display_data)")
        if self.lerobot_profile.get("display_data", False):
            self.lr_display_chk.select()
        self.lr_display_chk.pack(side="left", padx=6)

        # أزرار اختبار ومعاينة الكاميرات + شاشات العرض المصغرة
        c_test_row = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_test_row.pack(fill="x", padx=12, pady=(2, 4))
        ctk.CTkButton(c_test_row, text="📷 Top", width=70, height=26, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_test_top_camera).pack(side="left", padx=(0, 3))
        ctk.CTkButton(c_test_row, text="📷 Wrist", width=75, height=26, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_test_wrist_camera).pack(side="left", padx=3)
        ctk.CTkButton(c_test_row, text="📷 Front", width=75, height=26, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_test_front_camera).pack(side="left", padx=3)
        ctk.CTkButton(c_test_row, text="📷 اختبار الـ 3 كاميرات (Test All)", width=185, height=26, fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_test_both_cameras).pack(side="left", padx=3)
        ctk.CTkButton(c_test_row, text="🎥 بث حي وتوضيح", width=115, height=26, fg_color=ACCENT_PURPLE, hover_color=HOVER_PURPLE, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_open_live_cameras).pack(side="left", padx=3)
        self.lr_cam_scan_lbl = ctk.CTkLabel(c_test_row, text="اضغط للاختبار والتأكد من الكاميرات", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_cam_scan_lbl.pack(side="right", padx=4)

        c_prev_row = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_prev_row.pack(fill="x", padx=12, pady=(2, 8))

        top_prev_box = ctk.CTkFrame(c_prev_row, fg_color=INPUT_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        top_prev_box.pack(side="left", fill="both", expand=True, padx=(0, 3))
        self.lr_top_prev_lbl = ctk.CTkLabel(top_prev_box, text="[ Top Cam (1) ]", width=155, height=110, font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_top_prev_lbl.pack(padx=3, pady=3)

        wrist_prev_box = ctk.CTkFrame(c_prev_row, fg_color=INPUT_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        wrist_prev_box.pack(side="left", fill="both", expand=True, padx=3)
        self.lr_wrist_prev_lbl = ctk.CTkLabel(wrist_prev_box, text="[ Wrist Cam (0) ]", width=155, height=110, font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_wrist_prev_lbl.pack(padx=3, pady=3)

        front_prev_box = ctk.CTkFrame(c_prev_row, fg_color=INPUT_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        front_prev_box.pack(side="left", fill="both", expand=True, padx=(3, 0))
        self.lr_front_prev_lbl = ctk.CTkLabel(front_prev_box, text="[ Front Cam (2) ]", width=155, height=110, font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_front_prev_lbl.pack(padx=3, pady=3)

        # =====================================================
        # العمود الأيسر - القسم 3: تسجيل الحلقات (Dataset Recording)
        # =====================================================
        rec_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        rec_card.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        ctk.CTkLabel(rec_card, text="3. تسجيل الداتاسيت (LeRobot Dataset Recording - lerobot-record)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(8, 4))

        d_r1 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r1.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(d_r1, text="Dataset Repo ID:", width=115, anchor="w").pack(side="left")
        self.lr_repo_entry = ctk.CTkEntry(d_r1, width=250)
        self.lr_repo_entry.insert(0, self.lerobot_profile["repo_id"])
        self.lr_repo_entry.pack(side="left", padx=4)

        self.lr_push_hub_chk = ctk.CTkCheckBox(d_r1, text="Push to HF Hub")
        if self.lerobot_profile.get("push_to_hub", False):
            self.lr_push_hub_chk.select()
        self.lr_push_hub_chk.pack(side="left", padx=10)

        self.lr_resume_rec_chk = ctk.CTkCheckBox(d_r1, text="Resume")
        self.lr_resume_rec_chk.pack(side="left", padx=4)

        d_r2 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r2.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(d_r2, text="Single Task:", width=115, anchor="w").pack(side="left")
        self.lr_task_entry = ctk.CTkEntry(d_r2)
        self.lr_task_entry.insert(0, self.lerobot_profile["single_task"])
        self.lr_task_entry.pack(side="left", fill="x", expand=True, padx=4)

        d_r3 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r3.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(d_r3, text="Episodes:").pack(side="left")
        self.lr_episodes_entry = ctk.CTkEntry(d_r3, width=65)
        self.lr_episodes_entry.insert(0, str(self.lerobot_profile["num_episodes"]))
        self.lr_episodes_entry.pack(side="left", padx=4)

        ctk.CTkLabel(d_r3, text="Episode Time (s):").pack(side="left", padx=(12, 2))
        self.lr_ep_time_entry = ctk.CTkEntry(d_r3, width=60)
        self.lr_ep_time_entry.insert(0, str(self.lerobot_profile["episode_time_s"]))
        self.lr_ep_time_entry.pack(side="left", padx=4)

        ctk.CTkLabel(d_r3, text="Reset Time (s):").pack(side="left", padx=(12, 2))
        self.lr_reset_time_entry = ctk.CTkEntry(d_r3, width=60)
        self.lr_reset_time_entry.insert(0, str(self.lerobot_profile["reset_time_s"]))
        self.lr_reset_time_entry.pack(side="left", padx=4)

        self.lr_manual_step_chk = ctk.CTkCheckBox(d_r3, text="تحكم يدوي بالأسهم (بدون مؤقت سريع)")
        self.lr_manual_step_chk.select()
        self.lr_manual_step_chk.pack(side="left", padx=12)

        ctk.CTkLabel(
            rec_card,
            text="⚡ تذكير مهم قبل التسجيل: افتح الجريبر وابدأ الحركة نحو المكعب فوراً من أول لحظة (Frame 0) بدون انتظار في البداية!",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=STATUS_WARN
        ).pack(anchor="w", padx=12, pady=(2, 2))

        ctk.CTkLabel(
            rec_card,
            text="⌨️ مفاتيح التسجيل: [السهم اليمين →] حفظ والانتقال للتالي | [السهم الشمال ←] إلغاء وإعادة الحلقة | [Esc] إنهاء وحفظ الكل",
            font=ctk.CTkFont(size=11), text_color=STATUS_INFO
        ).pack(anchor="w", padx=12, pady=(0, 2))

        rec_btns = ctk.CTkFrame(rec_card, fg_color="transparent")
        rec_btns.pack(fill="x", padx=12, pady=(8, 10))

        ctk.CTkButton(
            rec_btns, text="🔴 Start Recording", fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=13, weight="bold"), height=36, command=self._lr_launch_record
        ).pack(side="left", fill="x", expand=True, padx=(0, 4))

        ctk.CTkButton(
            rec_btns, text="🔍 Verify Dataset", fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=12, weight="bold"), width=130, height=36, command=self._lr_verify_dataset
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            rec_btns, text="📦 Pack ZIP (Cloud)", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            width=130, height=36, command=self._lr_pack_cloud_zip
        ).pack(side="left", padx=2)

        ctk.CTkButton(
            rec_btns, text="📂 Datasets", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            width=95, height=36, command=lambda: self._open_folder(self.lerobot_runner.datasets_dir)
        ).pack(side="left", padx=(2, 0))

        # =====================================================
        # العمود الأيمن - القسم 4: تدريب الموديل (ACT Policy Training)
        # =====================================================
        train_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        train_card.pack(fill="x", padx=10, pady=(10, 6))

        t_hdr = ctk.CTkFrame(train_card, fg_color="transparent")
        t_hdr.pack(fill="x", padx=12, pady=(8, 4))
        ctk.CTkLabel(t_hdr, text="4. تدريب الذكاء الاصطناعي (LeRobot ACT Training - TF32 & AMP=False)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")

        # Training Presets
        p_row = ctk.CTkFrame(train_card, fg_color="transparent")
        p_row.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(p_row, text="Presets:", width=70, anchor="w", text_color=TEXT_MUTED).pack(side="left")
        ctk.CTkButton(p_row, text="Fast Test (5k)", width=105, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(5000, 8)).pack(side="left", padx=3)
        ctk.CTkButton(p_row, text="Balanced (15k)", width=110, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(15000, 16)).pack(side="left", padx=3)
        ctk.CTkButton(p_row, text="High Precision (25k)", width=130, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(25000, 32)).pack(side="left", padx=3)
        ctk.CTkButton(p_row, text="☁️ RTX 4090 Pro (Copy Cmd)", width=165, height=24, fg_color=BTN_INFO, hover_color=HOVER_INFO, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_copy_cloud_train_cmd).pack(side="right", padx=3)

        t_r1 = ctk.CTkFrame(train_card, fg_color="transparent")
        t_r1.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(t_r1, text="Policy:").pack(side="left")
        self.lr_policy_combo = ctk.CTkComboBox(t_r1, values=["act", "diffusion", "tdmpc"], width=95)
        self.lr_policy_combo.set(self.lerobot_profile["policy_type"])
        self.lr_policy_combo.pack(side="left", padx=4)

        ctk.CTkLabel(t_r1, text="Batch Size:").pack(side="left", padx=(10, 2))
        self.lr_batch_combo = ctk.CTkComboBox(t_r1, values=["4", "8", "16", "32", "64"], width=70)
        self.lr_batch_combo.set(str(self.lerobot_profile["batch_size"]))
        self.lr_batch_combo.pack(side="left", padx=4)

        ctk.CTkLabel(t_r1, text="Steps:").pack(side="left", padx=(10, 2))
        self.lr_steps_entry = ctk.CTkEntry(t_r1, width=80)
        self.lr_steps_entry.insert(0, str(self.lerobot_profile["train_steps"]))
        self.lr_steps_entry.pack(side="left", padx=4)

        ctk.CTkLabel(t_r1, text="Save Freq:").pack(side="left", padx=(10, 2))
        self.lr_save_freq_entry = ctk.CTkEntry(t_r1, width=70)
        self.lr_save_freq_entry.insert(0, str(self.lerobot_profile["save_freq"]))
        self.lr_save_freq_entry.pack(side="left", padx=4)

        t_r2 = ctk.CTkFrame(train_card, fg_color="transparent")
        t_r2.pack(fill="x", padx=12, pady=3)
        ctk.CTkLabel(t_r2, text="Device:").pack(side="left")
        self.lr_device_combo = ctk.CTkComboBox(t_r2, values=["cuda", "cpu"], width=85)
        self.lr_device_combo.set(self.lerobot_profile["device"])
        self.lr_device_combo.pack(side="left", padx=4)

        self.lr_win_loader_chk = ctk.CTkCheckBox(t_r2, text="Windows Fast DataLoader (workers=0)")
        if os.name == "nt":
            self.lr_win_loader_chk.select()
        self.lr_win_loader_chk.pack(side="left", padx=12)

        self.lr_resume_train_chk = ctk.CTkCheckBox(t_r2, text="Resume Training")
        self.lr_resume_train_chk.pack(side="left", padx=6)

        t_btns = ctk.CTkFrame(train_card, fg_color="transparent")
        t_btns.pack(fill="x", padx=12, pady=(6, 10))
        ctk.CTkButton(
            t_btns, text="🧠 Launch Local Training (Open Terminal)", fg_color=ACCENT_PURPLE, hover_color=HOVER_PURPLE,
            font=ctk.CTkFont(size=13, weight="bold"), height=36, command=self._lr_launch_train
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        ctk.CTkButton(
            t_btns, text="📂 Outputs Folder", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            width=130, height=36, command=lambda: self._open_folder(self.lerobot_runner.outputs_dir)
        ).pack(side="left")

        # =====================================================
        # العمود الأيمن - القسم 5: التشغيل الذاتي (Autonomous Rollout / Eval)
        # =====================================================
        eval_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        eval_card.pack(fill="x", padx=10, pady=6)

        e_hdr = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_hdr.pack(fill="x", padx=12, pady=(8, 2))
        ctk.CTkLabel(e_hdr, text="5. التشغيل الذاتي للموديل (Autonomous Policy Run / Rollout)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(e_hdr, text="⇄ من التسجيل", width=92, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_copy_hw_to_rollout).pack(side="right", padx=(3, 0))
        ctk.CTkButton(e_hdr, text="↻ المنافذ والمعايرة", width=112, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=self._lr_refresh_rollout_hw).pack(side="right")

        # منفذ الذراع ومعرّف المعايرة والكاميرات فوق اختيار الموديل (Rollout Target Hardware)
        e_hw = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_hw.pack(fill="x", padx=12, pady=(4, 2))

        ctk.CTkLabel(e_hw, text="Arm Port:", font=ctk.CTkFont(size=11)).pack(side="left")
        r_port_val = str(self.lerobot_profile.get("rollout_follower_port", self.lerobot_profile["follower_port"]))
        r_ports = list(self.detected_ports)
        if r_port_val and r_port_val not in r_ports:
            r_ports.insert(0, r_port_val)
        self.lr_rollout_port_combo = ctk.CTkComboBox(e_hw, values=r_ports, width=95, height=26)
        self.lr_rollout_port_combo.set(r_port_val)
        self.lr_rollout_port_combo.pack(side="left", padx=(4, 10))

        ctk.CTkLabel(e_hw, text="Calib ID:", font=ctk.CTkFont(size=11)).pack(side="left")
        r_calib_val = str(self.lerobot_profile.get("rollout_follower_id", self.lerobot_profile["follower_id"]))
        self.lr_rollout_calib_combo = ctk.CTkComboBox(e_hw, values=[r_calib_val], width=165, height=26)
        self.lr_rollout_calib_combo.set(r_calib_val)
        self.lr_rollout_calib_combo.pack(side="left", padx=(4, 0), fill="x", expand=True)

        e_cam = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_cam.pack(fill="x", padx=12, pady=2)
        rollout_cam_choices = [str(i) for i in range(8)]

        self.lr_rollout_top_chk = ctk.CTkCheckBox(e_cam, text="Top:", width=56, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_top_cam", self.lerobot_profile.get("enable_top_cam", True)):
            self.lr_rollout_top_chk.select()
        self.lr_rollout_top_chk.pack(side="left")
        self.lr_rollout_top_cam = ctk.CTkComboBox(e_cam, values=rollout_cam_choices, width=54, height=24)
        self.lr_rollout_top_cam.set(str(self.lerobot_profile.get("rollout_top_cam_index", self.lerobot_profile["top_cam_index"])))
        self.lr_rollout_top_cam.pack(side="left", padx=(2, 10))

        self.lr_rollout_wrist_chk = ctk.CTkCheckBox(e_cam, text="Wrist:", width=62, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_wrist_cam", self.lerobot_profile.get("enable_wrist_cam", True)):
            self.lr_rollout_wrist_chk.select()
        self.lr_rollout_wrist_chk.pack(side="left")
        self.lr_rollout_wrist_cam = ctk.CTkComboBox(e_cam, values=rollout_cam_choices, width=54, height=24)
        self.lr_rollout_wrist_cam.set(str(self.lerobot_profile.get("rollout_wrist_cam_index", self.lerobot_profile["wrist_cam_index"])))
        self.lr_rollout_wrist_cam.pack(side="left", padx=(2, 10))

        self.lr_rollout_front_chk = ctk.CTkCheckBox(e_cam, text="Front:", width=62, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_front_cam", self.lerobot_profile.get("enable_front_cam", False)):
            self.lr_rollout_front_chk.select()
        self.lr_rollout_front_chk.pack(side="left")
        self.lr_rollout_front_cam = ctk.CTkComboBox(e_cam, values=rollout_cam_choices, width=54, height=24)
        self.lr_rollout_front_cam.set(str(self.lerobot_profile.get("rollout_front_cam_index", self.lerobot_profile.get("front_cam_index", 2))))
        self.lr_rollout_front_cam.pack(side="left", padx=(2, 0))

        e_r1 = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_r1.pack(fill="x", padx=12, pady=4)
        ctk.CTkLabel(e_r1, text="Checkpoint:").pack(side="left")
        self.lr_model_combo = ctk.CTkComboBox(e_r1, values=["No Models Found"], width=320)
        self.lr_model_combo.pack(side="left", padx=6, fill="x", expand=True)

        ctk.CTkButton(e_r1, text="↻ تحديث", width=70, height=28, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, command=self._lr_refresh_models).pack(side="left", padx=2)
        ctk.CTkButton(e_r1, text="📂 اختيار مجلد", width=95, height=28, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, command=self._lr_browse_checkpoint).pack(side="left", padx=2)

        # Rollout Tuning Controls (V9 — V3 Stability Defaults)
        e_r2 = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_r2.pack(fill="x", padx=12, pady=3)

        ctk.CTkLabel(e_r2, text="Interp:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_interp_combo = ctk.CTkComboBox(e_r2, values=["1", "2"], width=55, height=26)
        self.lr_rollout_interp_combo.set(str(self.lerobot_profile.get("rollout_interp", 1)))
        self.lr_rollout_interp_combo.pack(side="left", padx=(3, 10))

        ctk.CTkLabel(e_r2, text="n_action_steps:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_nsteps_entry = ctk.CTkComboBox(
            e_r2, values=["Auto", "1", "30", "50", "100"], width=82, height=26
        )
        nsteps_disp = str(self.lerobot_profile.get("rollout_n_action_steps", "Auto")).strip() or "Auto"
        if nsteps_disp.lower().startswith("auto"):
            nsteps_disp = "Auto"
        self.lr_rollout_nsteps_entry.set(nsteps_disp)
        self.lr_rollout_nsteps_entry.pack(side="left", padx=(3, 10))

        ctk.CTkLabel(e_r2, text="FPS:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_fps_combo = ctk.CTkComboBox(e_r2, values=["30", "20", "15"], width=60, height=26)
        self.lr_rollout_fps_combo.set(str(self.lerobot_profile.get("rollout_fps", 30)))
        self.lr_rollout_fps_combo.pack(side="left", padx=(3, 10))

        ctk.CTkLabel(e_r2, text="Temporal Ens:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_te_entry = ctk.CTkComboBox(
            e_r2, values=["Off", "0.01", "0.02"], width=78, height=26
        )
        te_val = str(self.lerobot_profile.get("rollout_temporal_ensemble", "")).strip()
        if not te_val or te_val.lower().startswith("auto"):
            te_val = "Off"
        self.lr_rollout_te_entry.set(te_val)
        self.lr_rollout_te_entry.pack(side="left", padx=(3, 0))

        e_btns = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_btns.pack(fill="x", padx=12, pady=(6, 10))
        ctk.CTkButton(
            e_btns, text="🚀 Run Autonomous Policy (Open Terminal)", fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=13, weight="bold"), height=36, command=self._lr_launch_rollout
        ).pack(side="left", fill="x", expand=True, padx=(0, 6))

        ctk.CTkButton(
            e_btns, text="⏹ Kill CLI Terminals", fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"), width=155, height=36, command=self._lr_stop_all_processes
        ).pack(side="left")

        # =====================================================
        # العمود الأيمن - القسم 6: سجل الأوامر والطرفية (Command Preview & Log)
        # =====================================================
        log_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        l_hdr = ctk.CTkFrame(log_card, fg_color="transparent")
        l_hdr.pack(fill="x", padx=12, pady=(6, 2))
        ctk.CTkLabel(l_hdr, text="سجل أوامر LeRobot والطرفية (Terminal Launcher Log):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(side="left")
        ctk.CTkButton(l_hdr, text="مسح السجل", width=75, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11), command=lambda: self.lr_log_box.delete("1.0", "end")).pack(side="right")

        self.lr_log_box = ctk.CTkTextbox(log_card, height=190, font=ctk.CTkFont(family="Consolas", size=11), fg_color=INPUT_BG, text_color=TEXT_PRIMARY)
        self.lr_log_box.pack(fill="both", expand=True, padx=10, pady=(2, 10))

        self._lr_log("جاهز. عند الضغط على أي زر (Calibrate / Teleop / Record / Train / Run Policy) سيتم فصل منافذ الواجهة تلقائياً وفتح نافذة الطرفية (CMD/PowerShell) لتنفيذ الأمر مباشرة.")
        self._lr_refresh_calibration_cache()
        self._lr_refresh_models()

    def _lr_log(self, text: str):
        def _append():
            if hasattr(self, "lr_log_box") and self.winfo_exists():
                self.lr_log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
                self.lr_log_box.see("end")
        self.after(0, _append)

    def _lr_swap_cameras(self):
        t = self.lr_top_cam.get()
        w = self.lr_wrist_cam.get()
        self.lr_top_cam.set(w)
        self.lr_wrist_cam.set(t)
        self._lr_log(f"[Cameras] تم تبديل أرقام الكاميرات: Top={w}, Wrist={t}")

    def _lr_scan_cameras(self):
        self.lr_cam_scan_lbl.configure(text="جاري فحص الكاميرات (0..4)...", text_color=STATUS_WARN)

        def _worker():
            try:
                import cv2
                try:
                    cv2.setLogLevel(0)
                except Exception:
                    pass
                found = []
                for idx in range(5):
                    cap = None
                    try:
                        cap = cv2.VideoCapture(idx)
                        if not cap.isOpened() and platform.system() == "Windows":
                            cap.release()
                            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW)
                        if cap.isOpened():
                            ret, frame = cap.read()
                            if ret and frame is not None:
                                h, w = frame.shape[:2]
                                found.append((idx, w, h))
                    except Exception:
                        pass
                    finally:
                        if cap is not None:
                            cap.release()

                def _apply():
                    if not self.winfo_exists():
                        return
                    if found:
                        desc = ", ".join([f"Cam {i} ({w}x{h})" for i, w, h in found])
                        self.lr_cam_scan_lbl.configure(text=f"متاح: {desc}", text_color=STATUS_OK)
                        self._lr_log(f"[Cameras] الكاميرات المكتشفة: {desc}")
                        idx_strs = [str(i) for i, _, _ in found]
                        self.lr_top_cam.configure(values=idx_strs)
                        self.lr_wrist_cam.configure(values=idx_strs)
                    else:
                        self.lr_cam_scan_lbl.configure(text="لم يتم العثور على أي كاميرا متصلة!", text_color=STATUS_ERR)
                        self._lr_log("[Cameras] لم يتم العثور على أي كاميرا تعمل على المؤشرات 0..4.")

                self.after(0, _apply)
            except Exception as e:
                self.after(0, lambda err=str(e): self.lr_cam_scan_lbl.configure(text=f"خطأ OpenCV: {err}", text_color=STATUS_ERR))

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_capture_camera_preview(self, cam_idx: int, target_lbl: ctk.CTkLabel, name: str):
        target_lbl.configure(image=self._lr_blank_cam_img, text=f"جاري التقاط صورة من {name} (Cam {cam_idx})...", text_color=STATUS_WARN)

        def _worker():
            img_pil = None
            info_txt = ""
            err_txt = ""
            with self._lr_cam_lock:
                cap = None
                try:
                    import cv2
                    try:
                        cv2.setLogLevel(0)
                    except Exception:
                        pass
                    cap = cv2.VideoCapture(cam_idx)
                    if not cap.isOpened() and platform.system() == "Windows":
                        cap.release()
                        cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
                    if cap.isOpened():
                        res_parts = self.lr_res_combo.get().lower().split("x")
                        req_w = int(res_parts[0]) if len(res_parts) == 2 else 640
                        req_h = int(res_parts[1]) if len(res_parts) == 2 else 480
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, req_w)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, req_h)
                        if self.lr_mjpg_chk.get():
                            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                        for _ in range(6):
                            cap.grab()
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            h, w = frame.shape[:2]
                            info_txt = f"{name} (Cam {cam_idx}): {w}x{h} OK"
                            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                            img_pil = Image.fromarray(rgb)
                        else:
                            err_txt = f"❌ {name} (Cam {cam_idx}): فشل قراءة الإطار"
                    else:
                        err_txt = f"❌ {name} (Cam {cam_idx}): غير متصلة / مشغولة"
                except Exception as e:
                    err_txt = f"❌ {name} (Cam {cam_idx}): {e}"
                finally:
                    if cap is not None:
                        cap.release()

            def _apply():
                if not self.winfo_exists():
                    return
                if img_pil is not None:
                    ctk_img = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(210, 120))
                    # Keep old image alive until after widget configure to prevent TclError: image pyimageX does not exist
                    prev_img = self._lr_cam_images.get(name)
                    self._lr_cam_images[name] = ctk_img
                    target_lbl.configure(image=ctk_img, text="")
                    del prev_img
                    self.lr_cam_scan_lbl.configure(text=info_txt, text_color=STATUS_OK)
                    self._lr_log(f"[Camera Test ✓] {info_txt}")
                else:
                    target_lbl.configure(image=self._lr_blank_cam_img, text=err_txt, text_color=STATUS_ERR)
                    self.lr_cam_scan_lbl.configure(text=err_txt, text_color=STATUS_ERR)
                    self._lr_log(f"[Camera Test ✗] {err_txt}")

            self.after(0, _apply)

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_test_top_camera(self):
        try:
            idx = int(self.lr_top_cam.get().strip())
        except ValueError:
            idx = 0
        self._lr_capture_camera_preview(idx, self.lr_top_prev_lbl, "Top Cam")

    def _lr_test_wrist_camera(self):
        try:
            idx = int(self.lr_wrist_cam.get().strip())
        except ValueError:
            idx = 1
        self._lr_capture_camera_preview(idx, self.lr_wrist_prev_lbl, "Wrist Cam")

    def _lr_test_front_camera(self):
        try:
            idx = int(self.lr_front_cam.get().strip())
        except ValueError:
            idx = 2
        self._lr_capture_camera_preview(idx, self.lr_front_prev_lbl, "Front Cam")

    def _lr_test_both_cameras(self):
        self._lr_test_top_camera()
        self._lr_test_wrist_camera()
        if hasattr(self, "lr_front_enable_chk") and self.lr_front_enable_chk.get():
            self._lr_test_front_camera()

    def _lr_open_live_cameras(self):
        from core.pi_live_cams import LocalLiveCamerasWindow

        live_win = getattr(self, "_lr_live_win", None)
        if live_win is not None and live_win.winfo_exists():
            live_win.deiconify()
            live_win.lift()
            live_win.focus_force()
            return

        slots = []
        if self.lr_top_enable_chk.get():
            slots.append(("Top Cam", self._parse_cam_index(self.lr_top_cam, 1)))
        if self.lr_wrist_enable_chk.get():
            slots.append(("Wrist Cam", self._parse_cam_index(self.lr_wrist_cam, 0)))
        if hasattr(self, "lr_front_enable_chk") and self.lr_front_enable_chk.get():
            slots.append(("Front Cam", self._parse_cam_index(self.lr_front_cam, 2)))
        if not slots:
            slots = [("Wrist Cam", 0), ("Top Cam", 1)]

        res_parts = self.lr_res_combo.get().lower().split("x")
        req_w = int(res_parts[0]) if len(res_parts) == 2 else 640
        req_h = int(res_parts[1]) if len(res_parts) == 2 else 480
        self._lr_live_win = LocalLiveCamerasWindow(
            self,
            cam_slots=slots,
            width=req_w,
            height=req_h,
            use_mjpg=bool(self.lr_mjpg_chk.get()),
            on_closed=lambda: setattr(self, "_lr_live_win", None),
        )

    def _lr_swap_ports(self):
        fp = self.lr_follower_port.get()
        lp = self.lr_leader_port.get()
        self.lr_follower_port.set(lp)
        self.lr_leader_port.set(fp)
        self._lr_log(f"[Ports] تم عكس المنافذ: Follower={lp}, Leader={fp}")

    def _lr_sync_ports_from_tab1(self):
        if self.follower_arms:
            self.lr_follower_port.set(self.follower_arms[0].port)
        if self.leader_arms:
            l_arm = self.leader_arms[0]
            self.lr_leader_port.set(l_arm.port)
            if l_arm.source_mode == "ESP32 Encoder" or l_arm.port.upper() == "COM41":
                self.lr_leader_type.set("esp32_as5600_leader (ESP32 COM41)")
            else:
                self.lr_leader_type.set("so101_leader (Feetech Servo)")
        self._lr_log(
            f"[Sync] تمت مزامنة المنافذ من التبويب الأول: Follower={self.lr_follower_port.get()}, "
            f"Leader={self.lr_leader_port.get()} [{self.lr_leader_type.get()}]"
        )

    def _lr_set_train_preset(self, steps: int, batch: int):
        self.lr_steps_entry.delete(0, "end")
        self.lr_steps_entry.insert(0, str(steps))
        self.lr_batch_combo.set(str(batch))
        self._lr_log(f"[Preset] تم اختيار إعداد التدريب: Steps={steps}, Batch Size={batch}")

    def _lr_refresh_calibration_cache(self):
        profiles = self.lerobot_runner.scan_calibration_profiles()
        f_ids = profiles.get("follower_ids", [])
        l_ids = profiles.get("leader_ids", [])
        if hasattr(self, "pi_panel"):
            self.pi_panel.refresh_local_assets()
        self.lr_calib_status_lbl.configure(
            text=f"Calib Cache: F={len(f_ids)}, L={len(l_ids)}",
            text_color=STATUS_OK if (f_ids or l_ids) else TEXT_MUTED
        )
        if hasattr(self, "lr_rollout_calib_combo"):
            cur = self.lr_rollout_calib_combo.get().strip()
            choices = list(f_ids)
            if cur and cur not in choices:
                choices.insert(0, cur)
            if not choices:
                choices = ["my_follower"]
            self.lr_rollout_calib_combo.configure(values=choices)
            if not cur:
                self.lr_rollout_calib_combo.set(choices[0])

    def _lr_refresh_rollout_hw(self):
        self._refresh_ports()
        self._lr_refresh_calibration_cache()
        self._lr_log(
            f"[Rollout HW] تم تحديث المنافذ والمعايرة: Ports={self.detected_ports} | Calibs={list(self.lr_rollout_calib_combo.cget('values'))}"
        )

    def _lr_copy_hw_to_rollout(self):
        self.lr_rollout_port_combo.set(self.lr_follower_port.get().strip())
        self.lr_rollout_calib_combo.set(self.lr_follower_id.get().strip() or "my_follower")
        for src_chk, dst_chk in (
            (self.lr_top_enable_chk, self.lr_rollout_top_chk),
            (self.lr_wrist_enable_chk, self.lr_rollout_wrist_chk),
            (self.lr_front_enable_chk, self.lr_rollout_front_chk),
        ):
            if src_chk.get():
                dst_chk.select()
            else:
                dst_chk.deselect()
        self.lr_rollout_top_cam.set(self.lr_top_cam.get())
        self.lr_rollout_wrist_cam.set(self.lr_wrist_cam.get())
        self.lr_rollout_front_cam.set(self.lr_front_cam.get())
        self._lr_log("[Rollout HW] تم نسخ المنفذ والمعايرة والكاميرات من إعدادات التسجيل بنجاح.")

    def _lr_refresh_models(self):
        models = self.lerobot_runner.list_available_models()
        self._available_models_map.clear()
        names = []
        for m in models:
            label = f"{m['name']} ({m['path']})"
            self._available_models_map[label] = m["path"]
            names.append(label)
        if not names:
            names = ["outputs/train/act_so101_pick_place"]
            self._available_models_map[names[0]] = str(self.lerobot_runner.outputs_dir / "act_so101_pick_place")
        self.lr_model_combo.configure(values=names)
        self.lr_model_combo.set(names[0])
        if hasattr(self, "pi_panel"):
            self.pi_panel.refresh_local_assets()

    def _lr_browse_checkpoint(self):
        from tkinter import filedialog
        folder = filedialog.askdirectory(title="اختر مجلد الموديل المدرب (Select Policy Checkpoint Folder)")
        if folder:
            valid, msg, meta = self.lerobot_runner.validate_policy_directory(folder)
            resolved = meta.get("resolved_path", folder) if valid else folder
            label = f"{Path(resolved).name} ({resolved})"
            self._available_models_map[label] = resolved
            cur_vals = list(self.lr_model_combo.cget("values"))
            if label not in cur_vals:
                cur_vals.insert(0, label)
                self.lr_model_combo.configure(values=cur_vals)
            self.lr_model_combo.set(label)
            self._lr_log(f"[Checkpoint] Selected: {resolved} ({msg})")

    def _lr_sync_leader_zero_to_follower(self):
        """
        Matches the ESP32 Leader's LeRobot calibration midpoint (homing_offset) directly
        to the Follower's current physical pose so 0 movement = 0 jump and all 6 joints align.
        """
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("Sync Leader↔Follower Zero")
        l_port = self.lerobot_profile["leader_port"]
        f_port = self.lerobot_profile["follower_port"]
        l_id = self.lerobot_profile["leader_id"]
        f_id = self.lerobot_profile["follower_id"]

        def _worker():
            try:
                from lerobot.utils.import_utils import register_third_party_plugins
                from lerobot.teleoperators.utils import make_teleoperator_from_config
                from lerobot.robots.utils import make_robot_from_config
                from lerobot.robots.so_follower.config_so_follower import SOFollowerRobotConfig
                try:
                    from lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig
                except ImportError:
                    from lerobot_teleoperator_esp32_leader.lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig

                register_third_party_plugins()
                l = make_teleoperator_from_config(ESP32AS5600LeaderConfig(port=l_port, id=l_id))
                l.connect(calibrate=False)
                r = make_robot_from_config(SOFollowerRobotConfig(port=f_port, id=f_id))
                r.bus.connect()

                raw_l = {m: l._raw_12bit[m] for m in l._raw_12bit}
                obs_f = r.bus.sync_read("Present_Position")
                l.disconnect()
                r.bus.disconnect()

                cal_path = Path(l.calibration_fpath)
                if cal_path.exists():
                    cal_data = json.loads(cal_path.read_text(encoding="utf-8"))
                else:
                    cal_data = {
                        m: {"id": i, "drive_mode": 0 if i in (1, 5) else 1, "homing_offset": 0, "range_min": 0, "range_max": 4095}
                        for i, m in enumerate(["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"], start=1)
                    }

                for m in ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll"]:
                    invert = (cal_data[m]["drive_mode"] == 1)
                    f_deg = float(obs_f[m])
                    deg = -f_deg if invert else f_deg
                    mid = float(raw_l[m]) - (deg * 4095.0 / 360.0)
                    cal_data[m]["homing_offset"] = int(round(2047.0 - mid))
                    if m == "wrist_roll":
                        cal_data[m]["range_min"] = 0
                        cal_data[m]["range_max"] = 4095

                cal_path.parent.mkdir(parents=True, exist_ok=True)
                cal_path.write_text(json.dumps(cal_data, indent=4), encoding="utf-8")
                self._lr_log(f"[Sync Zero ✓] تمت مطابقة معايير LeRobot للـ Leader ({l_port}) مع Follower ({f_port}) بنجاح!")
                self.after(0, lambda: self.status_lbl.configure(
                    text="🎯 تمت مطابقة صفر الـ Leader مع الـ Follower في LeRobot بنجاح!", text_color=STATUS_OK
                ))
            except Exception as e:
                self._lr_log(f"[Sync Zero ✗] خطأ أثناء المطابقة: {e}")
                self.after(0, lambda err=str(e): self.status_lbl.configure(text=f"خطأ في المطابقة: {err}", text_color=STATUS_ERR))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_teleop_response_mode_changed(self, choice: str):
        self.teleop_response_mode = choice
        mode_map = {
            "Zero-Lag (Direct)": "direct",
            "Fast (Light 1€)": "fast",
            "Smooth (EMA)": "smooth",
        }
        esp_mode = mode_map.get(choice, "direct")
        for arm in self.leader_arms:
            if arm.esp32_driver is not None:
                arm.esp32_driver.set_filter_mode(esp_mode)
        self._lr_log(f"[Teleop Mode] تم ضبط استجابة التليوب على: {choice}")

    def _get_lerobot_calib_paths(self) -> Dict[str, Path]:
        base = Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration"
        f_id = self.lerobot_profile.get("follower_id", "my_follower")
        l_id = self.lerobot_profile.get("leader_id", "my_leader")
        return {
            "follower": base / "robots" / "so_follower" / f"{f_id}.json",
            "leader": base / "teleoperators" / "esp32_as5600_leader" / f"{l_id}.json",
        }

    def _lr_backup_calibration(self, silent: bool = False) -> Optional[Path]:
        import shutil
        self._sync_lerobot_profile_from_ui()
        paths = self._get_lerobot_calib_paths()
        ts = time.strftime("%Y%m%d_%H%M%S")
        bdir = self.root_dir / "config" / "calibration_backups" / ts
        copied = []
        for role, p in paths.items():
            if p.exists():
                bdir.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, bdir / f"{role}_{p.name}")
                copied.append(f"{role}: {p.name}")
        if copied:
            msg = f"💾 تم حفظ نسخة احتياطية للمعايرة ({', '.join(copied)}) في {bdir.name}"
            self._lr_log(f"[Calib Backup ✓] {msg}")
            if not silent:
                self.status_lbl.configure(text=msg, text_color=STATUS_OK)
            return bdir
        else:
            msg = "⚠️ لم يتم العثور على ملفات معايرة لنسخها."
            self._lr_log(f"[Calib Backup] {msg}")
            if not silent:
                self.status_lbl.configure(text=msg, text_color=STATUS_WARN)
            return None

    def _lr_restore_calibration(self):
        import shutil
        from tkinter import filedialog, messagebox
        broot = self.root_dir / "config" / "calibration_backups"
        broot.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.askdirectory(title="اختر مجلد النسخة الاحتياطية للمعايرة", initialdir=str(broot))
        if not chosen:
            return
        bdir = Path(chosen)
        paths = self._get_lerobot_calib_paths()
        restored = []
        for role, dest in paths.items():
            src = bdir / f"{role}_{dest.name}"
            if src.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, dest)
                restored.append(f"{role} ({dest.name})")
        if restored:
            msg = f"♻️ تمت استعادة المعايرة بنجاح: {', '.join(restored)}"
            self._lr_log(f"[Calib Restore ✓] {msg}")
            self.status_lbl.configure(text=msg, text_color=STATUS_OK)
            self._lr_refresh_calibration_cache()
        else:
            messagebox.showwarning("استعادة المعايرة", "لم يتم العثور على ملفات معايرة مطابقة داخل المجلد المختار.")

    def _lr_open_live_calib_check(self):
        """Live side-by-side comparison of Leader vs Follower angles & Delta (all 6 joints + gripper)."""
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("Live Calibration Check")

        if self._calib_check_win is not None:
            try:
                if self._calib_check_win.winfo_exists():
                    self._calib_check_win.focus()
                    return
            except Exception:
                pass

        win = ctk.CTkToplevel(self)
        win.title("فحص تطابق المعايرة اللحظي (Live Calibration Check - V9)")
        win.geometry("620x400")
        win.configure(fg_color=BG_MAIN)
        self._calib_check_win = win
        self._calib_check_running = True

        ctk.CTkLabel(
            win,
            text="🎯 مقارنة لحظية بين الليدر (COM41) والفولور (COM42) باستخدام ملفات LeRobot",
            font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY
        ).pack(pady=(12, 4))

        status_var = ctk.CTkLabel(win, text="جاري الاتصال بـ Leader & Follower...", font=ctk.CTkFont(size=11), text_color=STATUS_WARN)
        status_var.pack(pady=(0, 8))

        tbl = ctk.CTkFrame(win, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        tbl.pack(fill="both", expand=True, padx=16, pady=6)

        headers = ["المفصل (Joint)", "Leader (° / %)", "Follower (° / %)", "الفرق (Delta)", "الحالة"]
        for c, h in enumerate(headers):
            ctk.CTkLabel(tbl, text=h, font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).grid(row=0, column=c, padx=10, pady=8)

        joint_names = ["shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"]
        row_widgets: Dict[str, tuple] = {}
        for r, jn in enumerate(joint_names, start=1):
            ctk.CTkLabel(tbl, text=jn, font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color=TEXT_PRIMARY).grid(row=r, column=0, padx=10, pady=6, sticky="w")
            l_lbl = ctk.CTkLabel(tbl, text="--", font=ctk.CTkFont(family="Consolas", size=12), text_color=STATUS_INFO)
            f_lbl = ctk.CTkLabel(tbl, text="--", font=ctk.CTkFont(family="Consolas", size=12), text_color=STATUS_PURPLE)
            d_lbl = ctk.CTkLabel(tbl, text="--", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color=TEXT_MUTED)
            s_lbl = ctk.CTkLabel(tbl, text="...", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED)
            l_lbl.grid(row=r, column=1, padx=10, pady=6)
            f_lbl.grid(row=r, column=2, padx=10, pady=6)
            d_lbl.grid(row=r, column=3, padx=10, pady=6)
            s_lbl.grid(row=r, column=4, padx=10, pady=6)
            row_widgets[jn] = (l_lbl, f_lbl, d_lbl, s_lbl)

        def _on_close():
            self._calib_check_running = False
            self._calib_check_win = None
            try:
                win.destroy()
            except Exception:
                pass

        win.protocol("WM_DELETE_WINDOW", _on_close)
        ctk.CTkButton(win, text="إغلاق وتحرير المنافذ", fg_color=ACCENT_RED, hover_color=HOVER_RED, height=32, command=_on_close).pack(pady=(6, 12))

        l_port = self.lerobot_profile["leader_port"]
        f_port = self.lerobot_profile["follower_port"]
        l_id = self.lerobot_profile["leader_id"]
        f_id = self.lerobot_profile["follower_id"]

        def _worker():
            leader = None
            follower = None
            try:
                from lerobot.utils.import_utils import register_third_party_plugins
                from lerobot.teleoperators.utils import make_teleoperator_from_config
                from lerobot.robots.utils import make_robot_from_config
                from lerobot.robots.so_follower.config_so_follower import SO101FollowerConfig
                try:
                    from lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig
                except ImportError:
                    from lerobot_teleoperator_esp32_leader.lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig

                register_third_party_plugins()
                leader = make_teleoperator_from_config(ESP32AS5600LeaderConfig(port=l_port, id=l_id))
                leader.connect(calibrate=False)
                follower = make_robot_from_config(SO101FollowerConfig(port=f_port, id=f_id))
                follower.bus.connect()
                try:
                    follower.bus.disable_torque()
                except Exception:
                    pass

                self.after(0, lambda: status_var.configure(
                    text=f"✅ متصل: Leader ({l_port}) ↔ Follower ({f_port}) — حرّك الذراعين بنفس الوضعية وتحقق من Delta < 5°",
                    text_color=STATUS_OK
                ))

                while self._calib_check_running and win.winfo_exists():
                    l_act = leader.get_action()
                    f_obs = follower.bus.sync_read("Present_Position")
                    snapshot = []
                    for jn in joint_names:
                        lv = float(l_act.get(f"{jn}.pos", 0.0))
                        fv = float(f_obs.get(jn, 0.0))
                        diff = abs(lv - fv)
                        snapshot.append((jn, lv, fv, diff))

                    def _update_ui(snap=snapshot):
                        if not self._calib_check_running or not win.winfo_exists():
                            return
                        for jn, lv, fv, diff in snap:
                            l_lbl, f_lbl, d_lbl, s_lbl = row_widgets[jn]
                            unit = "%" if jn == "gripper" else "°"
                            l_lbl.configure(text=f"{lv:6.1f}{unit}")
                            f_lbl.configure(text=f"{fv:6.1f}{unit}")
                            d_lbl.configure(text=f"{diff:5.1f}{unit}")
                            if diff < 5.0:
                                d_lbl.configure(text_color=STATUS_OK)
                                s_lbl.configure(text="ممتاز ✓", text_color=STATUS_OK)
                            elif diff < 15.0:
                                d_lbl.configure(text_color=STATUS_WARN)
                                s_lbl.configure(text="فرق بسيط", text_color=STATUS_WARN)
                            else:
                                d_lbl.configure(text_color=STATUS_ERR)
                                s_lbl.configure(text="يحتاج معايرة!", text_color=STATUS_ERR)

                    self.after(0, _update_ui)
                    time.sleep(0.08)
            except Exception as e:
                self.after(0, lambda err=str(e): status_var.configure(text=f"❌ خطأ في الاتصال: {err}", text_color=STATUS_ERR) if win.winfo_exists() else None)
            finally:
                if leader is not None:
                    try:
                        leader.disconnect()
                    except Exception:
                        pass
                if follower is not None:
                    try:
                        follower.bus.disconnect()
                    except Exception:
                        pass

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_verify_dataset(self):
        self._sync_lerobot_profile_from_ui()
        repo_id = self.lerobot_profile["repo_id"].strip().replace(" ", "_")
        ds_name = Path(repo_id).name
        candidates = [
            self.lerobot_runner.datasets_dir / ds_name,
        ]
        # Fallback to latest modified folder inside datasets/ if exact repo_id not found
        ds_path = next((c for c in candidates if c.exists()), None)
        if ds_path is None and self.lerobot_runner.datasets_dir.exists():
            dirs = sorted(
                [d for d in self.lerobot_runner.datasets_dir.iterdir() if d.is_dir()],
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )
            if dirs:
                ds_path = dirs[0]

        if ds_path is None:
            self._lr_log("[Verify Dataset] ⚠️ لم يتم العثور على أي داتاسيت داخل مجلد datasets/.")
            return

        self._lr_log(f"[Verify Dataset] جاري فحص جودة الداتاسيت: {ds_path.name} ...")

        def _worker():
            ok, report, _meta = verify_dataset(ds_path, preview_out_dir=self.lerobot_runner.exports_dir / "dataset_preview")
            self._lr_log(report)
            self.after(0, lambda: self.status_lbl.configure(
                text=f"🔍 اكتمل فحص الداتاسيت ({ds_path.name}) — راجع السجل للتفاصيل",
                text_color=STATUS_OK if ok else STATUS_ERR
            ))

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_copy_cloud_train_cmd(self):
        self._sync_lerobot_profile_from_ui()
        cmd_str = self.lerobot_runner.build_cloud_train_command(
            repo_id=self.lerobot_profile["repo_id"],
            batch_size=32,
            steps=25000,
            save_freq=5000,
            log_freq=200,
        )
        try:
            self.clipboard_clear()
            self.clipboard_append(cmd_str)
            self.update()
        except Exception:
            pass
        self._lr_log(f"[Cloud RTX 4090 Pro - V3+ Cmd Copied ✓]\n{cmd_str}")
        self.status_lbl.configure(text="☁️ تم نسخ أمر التدريب السحابي (RTX 4090 Pro - V3+) إلى الحافظة!", text_color=STATUS_INFO)

    def _lr_launch_calibrate_follower(self):
        from tkinter import messagebox
        self._sync_lerobot_profile_from_ui()
        f_id = self.lerobot_profile["follower_id"]
        cal_file = self._get_lerobot_calib_paths()["follower"]
        if cal_file.exists():
            proceed = messagebox.askyesno(
                f"تحذير مهم قبل إعادة معايرة {f_id}",
                f"تنبيه: ملف المعايرة ({cal_file.name}) موجود مسبقاً! تغييره بعد تسجيل داتاسيت أو تدريب موديلات "
                f"خاصة بـ '{f_id}' قد يفسد دقة موديلاتها.\n\n"
                "سيتم أخذ نسخة احتياطية تلقائية من المعايرة الحالية قبل المتابعة (ولن تتأثر ملفات الأذرع الأخرى).\n"
                f"هل تريد المتابعة وإعادة معايرة '{f_id}'؟"
            )
            if not proceed:
                self._lr_log("[Calibrate Follower] تم الإلغاء بواسطة المستخدم لحماية المعايرة الحالية.")
                return
            self._lr_backup_calibration(silent=True)
        else:
            self._lr_log(f"[Calibrate Follower] إنشاء ملف معايرة جديد: {cal_file.name} (ملفات الأذرع الأخرى محمية ولن تتأثر).")
        self._safe_handoff_ports_for_lerobot("LeRobot Calibrate Follower")
        # ضمان فك عزم جميع المواتير الـ 6 قبل فتح نافذة المعايرة حتى لو لم تكن الذراع متصلة من التبويب الأول
        try:
            tmp_bus = FeetechBus(self.lerobot_profile["follower_port"], baudrate=1000000, timeout=0.05)
            if tmp_bus.connect():
                tmp_bus.set_torque_all(self.motor_ids, enable=False)
                tmp_bus.close()
                time.sleep(0.15)
        except Exception:
            pass
        cmd = self.lerobot_runner.build_calibrate_command(
            mode="follower",
            port=self.lerobot_profile["follower_port"],
            arm_id=self.lerobot_profile["follower_id"],
            arm_type=self.lerobot_profile["arm_type"],
        )
        self.lerobot_runner.run_command_in_terminal(
            cmd,
            window_title="LeRobot Calibrate Follower Arm",
            on_finished=lambda rc: self.after(0, self._lr_refresh_calibration_cache),
        )

    def _lr_launch_calibrate_leader(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("LeRobot Calibrate Leader")
        cmd = self.lerobot_runner.build_calibrate_command(
            mode="leader",
            port=self.lerobot_profile["leader_port"],
            arm_id=self.lerobot_profile["leader_id"],
            arm_type=self.lerobot_profile["arm_type"],
            leader_type=self.lerobot_profile.get("leader_type"),
        )
        self.lerobot_runner.run_command_in_terminal(
            cmd,
            window_title="LeRobot Calibrate Leader Arm",
            on_finished=lambda rc: self.after(0, self._lr_refresh_calibration_cache),
        )

    def _lr_launch_teleop(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("LeRobot Live Teleoperate")
        cmd = self.lerobot_runner.build_teleoperate_command(
            follower_port=self.lerobot_profile["follower_port"],
            leader_port=self.lerobot_profile["leader_port"],
            follower_id=self.lerobot_profile["follower_id"],
            leader_id=self.lerobot_profile["leader_id"],
            arm_type=self.lerobot_profile["arm_type"],
            leader_type=self.lerobot_profile.get("leader_type"),
            fps=max(60, self.lerobot_profile["fps"]),
            display_data=self.lerobot_profile["display_data"],
        )
        self.lerobot_runner.run_command_in_terminal(cmd, window_title="LeRobot Live Teleoperation")

    def _lr_launch_record(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("LeRobot Dataset Recording")
        manual_step = bool(self.lr_manual_step_chk.get())
        ep_time = 600 if manual_step else self.lerobot_profile["episode_time_s"]
        rst_time = 600 if manual_step else self.lerobot_profile["reset_time_s"]
        cmd = self.lerobot_runner.build_record_command(
            follower_port=self.lerobot_profile["follower_port"],
            leader_port=self.lerobot_profile["leader_port"],
            follower_id=self.lerobot_profile["follower_id"],
            leader_id=self.lerobot_profile["leader_id"],
            arm_type=self.lerobot_profile["arm_type"],
            leader_type=self.lerobot_profile.get("leader_type"),
            top_cam_idx=self.lerobot_profile["top_cam_index"],
            wrist_cam_idx=self.lerobot_profile["wrist_cam_index"],
            front_cam_idx=self.lerobot_profile.get("front_cam_index", 2),
            width=self.lerobot_profile["cam_width"],
            height=self.lerobot_profile["cam_height"],
            fps=self.lerobot_profile["fps"],
            use_mjpg=self.lerobot_profile["use_mjpg"],
            enable_top_cam=self.lerobot_profile["enable_top_cam"],
            enable_wrist_cam=self.lerobot_profile["enable_wrist_cam"],
            enable_front_cam=self.lerobot_profile.get("enable_front_cam", True),
            repo_id=self.lerobot_profile["repo_id"],
            single_task=self.lerobot_profile["single_task"],
            num_episodes=self.lerobot_profile["num_episodes"],
            episode_time_s=ep_time,
            reset_time_s=rst_time,
            push_to_hub=self.lerobot_profile["push_to_hub"],
            display_data=self.lerobot_profile["display_data"],
            resume=bool(self.lr_resume_rec_chk.get()),
        )
        self.lerobot_runner.run_command_in_terminal(cmd, window_title="LeRobot Dataset Recording")

    def _lr_launch_train(self):
        self._sync_lerobot_profile_from_ui()
        workers = 0 if (os.name == "nt" and self.lr_win_loader_chk.get()) else 4
        cmd = self.lerobot_runner.build_train_command(
            repo_id=self.lerobot_profile["repo_id"],
            policy_type=self.lerobot_profile["policy_type"],
            batch_size=self.lerobot_profile["batch_size"],
            steps=self.lerobot_profile["train_steps"],
            save_freq=self.lerobot_profile["save_freq"],
            num_workers=workers,
            device=self.lerobot_profile["device"],
            resume=bool(self.lr_resume_train_chk.get()),
        )
        self.lerobot_runner.run_command_in_terminal(
            cmd,
            window_title="LeRobot ACT Policy Training",
            on_finished=lambda rc: self.after(0, self._lr_refresh_models),
        )

    def _lr_launch_rollout(self):
        self._sync_lerobot_profile_from_ui()
        selected = self.lr_model_combo.get().strip()
        policy_path = self._available_models_map.get(selected, selected)
        if "(" in policy_path and policy_path.endswith(")"):
            policy_path = policy_path.split("(")[-1][:-1].strip()

        if not Path(policy_path).exists():
            msg = f"❌ الموديل غير موجود في المسار: {policy_path}. اختر موديل مدرب واضغط ↻ تحديث!"
            self._lr_log(msg)
            self.status_lbl.configure(text=msg, text_color=STATUS_ERR)
            return

        en_top = bool(self.lerobot_profile.get("rollout_enable_top_cam", True))
        en_wrist = bool(self.lerobot_profile.get("rollout_enable_wrist_cam", True))
        en_front = bool(self.lerobot_profile.get("rollout_enable_front_cam", False))
        if not (en_top or en_wrist or en_front):
            msg = "❌ يجب تفعيل كاميرا واحدة على الأقل في قسم التشغيل (Top / Wrist / Front)!"
            self._lr_log(msg)
            self.status_lbl.configure(text=msg, text_color=STATUS_ERR)
            return

        r_port = self.lerobot_profile.get("rollout_follower_port", self.lerobot_profile["follower_port"])
        r_calib = self.lerobot_profile.get("rollout_follower_id", self.lerobot_profile["follower_id"])
        t_idx = self.lerobot_profile.get("rollout_top_cam_index", self.lerobot_profile["top_cam_index"])
        w_idx = self.lerobot_profile.get("rollout_wrist_cam_index", self.lerobot_profile["wrist_cam_index"])
        f_idx = self.lerobot_profile.get("rollout_front_cam_index", self.lerobot_profile.get("front_cam_index", 2))

        self._safe_handoff_ports_for_lerobot("LeRobot Autonomous Policy Rollout")
        policy_type = "act"
        try:
            cfg_json = Path(policy_path) / "config.json"
            if cfg_json.exists():
                policy_type = str(json.loads(cfg_json.read_text(encoding="utf-8")).get("type", "act")).lower()
        except Exception:
            policy_type = "act"

        raw_te = str(self.lerobot_profile.get("rollout_temporal_ensemble", "")).strip()
        te_coeff: Optional[float] = None
        if raw_te and raw_te.lower() not in ("off", "none", "0", "إيقاف"):
            if raw_te.lower().startswith("auto"):
                te_coeff = 0.01 if policy_type == "act" else None
            elif policy_type == "act":
                try:
                    te_coeff = float(raw_te)
                except ValueError:
                    te_coeff = None

        raw_nsteps = str(self.lerobot_profile.get("rollout_n_action_steps", "Auto")).strip()
        if te_coeff is not None and te_coeff > 0:
            n_action_steps = 1
            self._lr_log(f"[Tuning] Temporal Ensembling={te_coeff} مفعّل -> ضبط تلقائي n_action_steps=1")
        elif raw_nsteps.isdigit() and int(raw_nsteps) > 0:
            n_action_steps = int(raw_nsteps)
        else:
            n_action_steps = None

        cmd = self.lerobot_runner.build_rollout_command(
            policy_path=policy_path,
            follower_port=r_port,
            follower_id=r_calib,
            arm_type=self.lerobot_profile["arm_type"],
            top_cam_idx=t_idx,
            wrist_cam_idx=w_idx,
            front_cam_idx=f_idx,
            width=self.lerobot_profile["cam_width"],
            height=self.lerobot_profile["cam_height"],
            fps=int(self.lerobot_profile.get("rollout_fps", 30)),
            use_mjpg=self.lerobot_profile["use_mjpg"],
            enable_top_cam=en_top,
            enable_wrist_cam=en_wrist,
            enable_front_cam=en_front,
            task=self.lerobot_profile["single_task"],
            device=self.lerobot_profile["device"],
            interpolation_multiplier=int(self.lerobot_profile.get("rollout_interp", 1)),
            n_action_steps=n_action_steps,
            temporal_ensemble_coeff=te_coeff,
            repo_id=self.lerobot_profile["repo_id"],
            num_episodes=10,
            episode_time_s=max(20, self.lerobot_profile["episode_time_s"]),
            display_data=self.lerobot_profile["display_data"],
        )
        self.lerobot_runner.run_command_in_terminal(cmd, window_title="LeRobot Autonomous Policy Rollout")

    def _lr_pack_cloud_zip(self):
        self._sync_lerobot_profile_from_ui()
        ok, msg, zip_path = self.lerobot_runner.pack_dataset_to_zip(self.lerobot_profile["repo_id"])
        self._lr_log(f"[Cloud Packager] {msg}")
        self.status_lbl.configure(text=msg, text_color=STATUS_OK if ok else STATUS_ERR)

    def _lr_stop_all_processes(self):
        cnt = self.lerobot_runner.terminate_active_processes()
        self.status_lbl.configure(text=f"⏹ تم إيقاف {cnt} عملية طرفية لـ LeRobot.", text_color=STATUS_WARN)

    def _open_folder(self, path: Path):
        path.mkdir(parents=True, exist_ok=True)
        try:
            if platform.system() == "Windows":
                os.startfile(str(path))
            elif platform.system() == "Darwin":
                subprocess.run(["open", str(path)])
            else:
                subprocess.run(["xdg-open", str(path)])
        except Exception as e:
            self._lr_log(f"[!] تعذر فتح المجلد: {e}")

    # =========================================================
    # التبويب 5: محرر ورافع فيرموير ESP32 (COM41)
    # =========================================================
    def _build_esp32_firmware_tab(self):
        f = self.tab_esp32_fw
        self.esp_pio_dir = r"D:\projekt\ARM\incoder arm\test2"
        self.esp_fw_path = os.path.join(self.esp_pio_dir, "src", "main.cpp")
        self.esp_local_mirror = os.path.join(os.path.dirname(os.path.abspath(__file__)), "firmware", "esp32_as5600_leader", "main.cpp")
        self.esp_pio_exe = os.path.join(os.environ.get("USERPROFILE", ""), ".platformio", "penv", "Scripts", "pio.exe")

        top = ctk.CTkFrame(f, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        top.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(top, text="منفذ ESP32 (COM):", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(12, 6), pady=10)
        fw_ports = list(self.detected_ports)
        if "COM41" not in fw_ports:
            fw_ports.insert(0, "COM41")
        self.esp_fw_port_var = ctk.StringVar(value="COM41")
        self.esp_fw_port_combo = ctk.CTkComboBox(top, values=fw_ports, variable=self.esp_fw_port_var, width=105)
        self.esp_fw_port_combo.pack(side="left", padx=4)

        ctk.CTkButton(top, text="📂 تحميل الكود", width=120, fg_color=BORDER_COLOR, hover_color=BORDER_COLOR, command=self._esp_fw_load).pack(side="left", padx=6)
        ctk.CTkButton(top, text="💾 حفظ الكود", width=120, fg_color=ACCENT_TEAL, hover_color=ACCENT_TEAL, command=self._esp_fw_save).pack(side="left", padx=6)
        self.esp_upload_btn = ctk.CTkButton(
            top, text="🚀 بناء ورفع للـ ESP32 (Upload)", width=210, fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(weight="bold"), command=self._esp_fw_upload
        )
        self.esp_upload_btn.pack(side="left", padx=10)

        self.esp_fw_status = ctk.CTkLabel(top, text="جاهز للتعديل والرفع على COM41", text_color=STATUS_INFO)
        self.esp_fw_status.pack(side="right", padx=14)

        # تقسيم المحرر وسجل الرفع
        body = ctk.CTkFrame(f, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=6)

        ed_card = ctk.CTkFrame(body, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ed_card.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(ed_card, text="كود الفيرموير (src/main.cpp - AS5600 12-bit + Magnet Diagnostics):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_editor = ctk.CTkTextbox(ed_card, font=ctk.CTkFont(family="Consolas", size=12), text_color=TEXT_PRIMARY)
        self.esp_fw_editor.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        log_card = ctk.CTkFrame(body, width=420, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(side="right", fill="both", padx=(6, 0))
        ctk.CTkLabel(log_card, text="سجل البناء والرفع (PlatformIO Output):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_log = ctk.CTkTextbox(log_card, width=400, font=ctk.CTkFont(family="Consolas", size=11), text_color=STATUS_INFO)
        self.esp_fw_log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self._esp_fw_load()

    def _esp_fw_append_log(self, msg: str):
        self.esp_fw_log.insert("end", msg + "\n")
        self.esp_fw_log.see("end")

    def _esp_fw_load(self):
        target_path = self.esp_fw_path if os.path.exists(self.esp_fw_path) else self.esp_local_mirror
        if os.path.exists(target_path):
            try:
                with open(target_path, "r", encoding="utf-8") as fp:
                    code = fp.read()
                self.esp_fw_editor.delete("1.0", "end")
                self.esp_fw_editor.insert("1.0", code)
                self._esp_fw_append_log(f"[✓] تم تحميل الكود من: {target_path}")
            except Exception as e:
                self._esp_fw_append_log(f"[✗] خطأ في تحميل الملف: {e}")
        else:
            self._esp_fw_append_log(f"[!] الملف غير موجود: {self.esp_fw_path}")

    def _esp_fw_save(self):
        code = self.esp_fw_editor.get("1.0", "end-1c")
        try:
            if os.path.exists(os.path.dirname(self.esp_fw_path)):
                with open(self.esp_fw_path, "w", encoding="utf-8") as fp:
                    fp.write(code)
            os.makedirs(os.path.dirname(self.esp_local_mirror), exist_ok=True)
            with open(self.esp_local_mirror, "w", encoding="utf-8") as fp:
                fp.write(code)
            self._esp_fw_append_log("[✓] تم حفظ التعديلات في المشروع والنسخة الاحتياطية بنجاح.")
            self.esp_fw_status.configure(text="تم الحفظ بنجاح ✓", text_color=STATUS_OK)
        except Exception as e:
            self._esp_fw_append_log(f"[✗] خطأ في الحفظ: {e}")

    def _esp_fw_upload(self):
        self._esp_fw_save()
        port = self.esp_fw_port_var.get().strip() or "COM41"
        self.esp_upload_btn.configure(state="disabled")
        self.esp_fw_status.configure(text=f"جاري التحضير والرفع على {port}...", text_color=STATUS_WARN)

        # تحرير المنفذ تلقائياً إذا كان متصلاً كـ Leader أو في تقليد الحركات قبل الرفع
        was_connected_arms = []
        posing_released = False
        if hasattr(self, "posing_panel"):
            posing_released = self.posing_panel.release_ports(port)
            if posing_released:
                self._esp_fw_append_log(f"[*] تم فصل تقليد الحركات ({port}) مؤقتاً لإتاحة الرفع...")
        for arm in self.leader_arms:
            if arm.is_connected and arm.port.upper() == port.upper():
                was_connected_arms.append(arm)
                arm.is_connected = False
                esp = arm.esp32_driver
                arm.esp32_driver = None
                bus = arm.bus
                arm.bus = None
                if esp:
                    esp.close()
                if bus:
                    bus.close()
                self._esp_fw_append_log(f"[*] تم فصل {arm.name} ({port}) مؤقتاً لإتاحة الرفع...")
        if posing_released or was_connected_arms:
            time.sleep(0.25)

        self._refresh_arm_cards()

        def _worker():
            pio_cmd = self.esp_pio_exe if os.path.exists(self.esp_pio_exe) else "pio"
            cmd = [pio_cmd, "run", "-d", self.esp_pio_dir, "-t", "upload", "--upload-port", port]
            self.after(0, lambda: self._esp_fw_append_log(f"[*] تشغيل: {' '.join(cmd)}"))
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in proc.stdout:
                    ln = line.rstrip()
                    if ln:
                        self.after(0, lambda s=ln: self._esp_fw_append_log(s))
                rc = proc.wait()
                if rc == 0:
                    self.after(0, lambda: self._esp_fw_on_upload_done(True, port, was_connected_arms))
                else:
                    self.after(0, lambda: self._esp_fw_on_upload_done(False, port, was_connected_arms))
            except Exception as e:
                self.after(0, lambda err=str(e): self._esp_fw_append_log(f"[✗] تعذر تشغيل PlatformIO: {err}"))
                self.after(0, lambda: self._esp_fw_on_upload_done(False, port, was_connected_arms))

        threading.Thread(target=_worker, daemon=True).start()

    def _esp_fw_on_upload_done(self, ok: bool, port: str, was_connected_arms: list):
        self.esp_upload_btn.configure(state="normal")
        if ok:
            self._esp_fw_append_log(f"[✓✓✓] تم رفع الفيرموير بنجاح على {port}!")
            self.esp_fw_status.configure(text=f"تم الرفع بنجاح على {port} ✓", text_color=STATUS_OK)
            if was_connected_arms:
                self.after(1500, lambda: self._reconnect_esp32_arms(was_connected_arms))
        else:
            self._esp_fw_append_log(f"[✗] فشل الرفع على {port}. تأكد من عدم فتح المنفذ في برنامج آخر.")
            self.esp_fw_status.configure(text=f"فشل الرفع على {port}", text_color=STATUS_ERR)

    def _reconnect_esp32_arms(self, arms_list: list):
        for arm in arms_list:
            if arm.source_mode == "ESP32 Encoder":
                arm.esp32_driver = ESP32EncoderLeader(arm.port, self.motor_ids, baudrate=115200)
                if arm.esp32_driver.connect():
                    arm.is_connected = True
                    self._esp_fw_append_log(f"[✓] تمت إعادة توصيل {arm.name} على {arm.port} تلقائياً.")
        self._refresh_arm_cards()

    # =========================================================
    # المحرك المتزامن للتحكم في الأذرع (Hardware Sync Engine)
    # =========================================================
    def _refresh_ports(self):
        self.detected_ports = get_available_ports()
        if "COM41" not in self.detected_ports:
            self.detected_ports.insert(0, "COM41")
        self._refresh_arm_cards()
        self.prog_port_combo.configure(values=self.detected_ports)
        self.lr_follower_port.configure(values=self.detected_ports)
        self.lr_leader_port.configure(values=self.detected_ports)
        if hasattr(self, "lr_rollout_port_combo"):
            cur_rp = self.lr_rollout_port_combo.get().strip()
            rp_vals = list(self.detected_ports)
            if cur_rp and cur_rp not in rp_vals:
                rp_vals.insert(0, cur_rp)
            self.lr_rollout_port_combo.configure(values=rp_vals)
        self.esp_fw_port_combo.configure(values=self.detected_ports)
        if hasattr(self, "posing_panel"):
            self.posing_panel.refresh_ports(self.detected_ports)

    def toggle_connect_all(self):
        if not self.is_connected:
            all_arms = self.leader_arms + self.follower_arms
            connected_any = False

            for arm in all_arms:
                if hasattr(self, "posing_panel") and self.posing_panel.release_ports(arm.port):
                    time.sleep(0.25)
                if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder":
                    arm.esp32_driver = ESP32EncoderLeader(arm.port, self.motor_ids, baudrate=115200)
                    if arm.esp32_driver.connect():
                        arm.is_connected = True
                        arm.torque_enabled = False
                        connected_any = True
                    else:
                        arm.is_connected = False
                        arm.esp32_driver = None
                else:
                    arm.bus = FeetechBus(arm.port, baudrate=1000000, timeout=0.02)
                    if arm.bus.connect():
                        arm.is_connected = True
                        connected_any = True
                        arm.bus.set_torque_all(self.motor_ids, enable=False)
                        arm.torque_enabled = False
                        for m in self.motor_ids:
                            arm.bus.set_profile(m, speed=0, acc=254)
                            arm.min_12bit[m] = 0
                            arm.max_12bit[m] = 4095
                        arm.bus.start_telemetry_polling(self.motor_ids, hz=10.0)
                    else:
                        arm.is_connected = False
                        arm.bus = None

            if connected_any:
                self.is_connected = True
                self.top_connect_btn.configure(text="قطع الاتصال (Disconnect All)", fg_color=ACCENT_RED)
                self.top_teleop_btn.configure(state="normal")
                self.status_lbl.configure(
                    text="● تم الاتصال بالأذرع (العزم مفصول) - اضبط الوضعيات واضغط معايرة",
                    text_color=STATUS_INFO
                )
            else:
                self.status_lbl.configure(text="فشل الاتصال بأي ذراع. تحقق من الكابلات.", text_color=STATUS_ERR)
            self._refresh_arm_cards()
            self._update_joint_detail_view()
        else:
            self.emergency_stop()
            for arm in (self.leader_arms + self.follower_arms):
                if arm.bus:
                    arm.bus.close()
                if arm.esp32_driver:
                    arm.esp32_driver.close()
                arm.bus = None
                arm.esp32_driver = None
                arm.is_connected = False
                arm.torque_enabled = False
            self.is_connected = False
            self.top_connect_btn.configure(text="🔌 اتصال بالكل (Connect All)", fg_color=ACCENT_BLUE)
            self.top_teleop_btn.configure(state="disabled")
            self.status_lbl.configure(text="● العتاد: غير متصل", text_color=TEXT_MUTED)
            self._refresh_arm_cards()
            self._update_joint_detail_view()

    def toggle_teleop(self):
        if not self.teleop_active:
            ref_leader = self.leader_arms[0] if self.leader_arms else None
            for f_arm in self.follower_arms:
                if f_arm.is_connected and f_arm.bus:
                    # أمان: لو لم يتم تصفير الذراع بعد، نصفره تلقائياً على الوضعية الحالية حتى لا يقفز فجأة!
                    if not f_arm.is_home_calibrated and ref_leader:
                        for m in self.motor_ids:
                            l_c = int(round(ref_leader.continuous_positions.get(m, ref_leader.positions.get(m, 2048))))
                            f_p = f_arm.bus.read_position(m) or f_arm.positions.get(m, 2048)
                            ref_leader.home_12bit[m] = l_c
                            f_arm.home_12bit[m] = f_p
                            f_arm.zero_offsets[m] = f_p - l_c
                            f_arm.filtered_targets[m] = float(f_p)
                            f_arm.last_sent_targets[m] = int(f_p)
                        f_arm.is_home_calibrated = True
                    if not f_arm.torque_enabled:
                        f_arm.torque_enabled = True
                        f_arm.bus.set_torque_all(self.motor_ids, enable=True)
                    # أقصى سرعة وتسارع + إيقاف مؤقت للـ Telemetry Polling أثناء التليوب لمنع تنافس السيريال على COM42
                    for m in self.motor_ids:
                        f_arm.bus.set_profile(m, speed=0, acc=254)
                    f_arm.bus.set_polling_paused(True)
            self.teleop_active = True
            self.top_teleop_btn.configure(text="⏹ إيقاف المزامنة (Stop Teleop)", fg_color=ACCENT_RED)
        else:
            self.teleop_active = False
            for f_arm in self.follower_arms:
                if f_arm.bus:
                    f_arm.bus.set_polling_paused(False)
            self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)

    def emergency_stop(self):
        self.teleop_active = False
        self.lerobot_runner.terminate_active_processes()
        if hasattr(self, "pi_panel"):
            self.pi_panel.stop_all()
        if hasattr(self, "posing_panel"):
            self.posing_panel.emergency_stop()
        for arm in (self.leader_arms + self.follower_arms):
            arm.torque_enabled = False
            if arm.bus and arm.bus.is_open:
                arm.bus.set_torque_all(self.motor_ids, enable=False)
        self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)
        self.status_lbl.configure(text="🚨 تم فصل عزم جميع الأذرع وإيقاف العمليات فوراً (E-STOP)!", text_color=STATUS_ERR)
        self._update_joint_detail_view()

    def _start_engine_threads(self):
        threading.Thread(target=self._multi_arm_sync_loop, daemon=True).start()
        self._refresh_gui_loop()

    def _multi_arm_sync_loop(self):
        last_t = time.perf_counter()
        while not self.stop_requested:
            t0 = time.perf_counter()

            if self.is_connected:
                try:
                    # 1. قراءة مواضع القادة (12-bit + مسح Min/Max إذا كان مفعلاً)
                    for l_arm in self.leader_arms:
                        if not l_arm.is_connected:
                            continue
                        esp = l_arm.esp32_driver
                        bus = l_arm.bus
                        if l_arm.source_mode == "ESP32 Encoder" and esp:
                            raw_esp = esp.read_raw_positions()
                            cont_esp = esp.read_continuous_positions()
                            for m in self.motor_ids:
                                if raw_esp.get(m) is not None:
                                    l_arm.positions[m] = raw_esp[m]
                                    l_arm.continuous_positions[m] = cont_esp.get(m, float(raw_esp[m]))
                                if l_arm.is_scanning_minmax:
                                    l_arm.min_12bit[m] = esp.min_12bit[m]
                                    l_arm.max_12bit[m] = esp.max_12bit[m]
                        elif bus:
                            for m in self.motor_ids:
                                p = bus.telemetry[m].position
                                l_arm.positions[m] = p
                                l_arm.continuous_positions[m] = float(p)
                                if l_arm.is_scanning_minmax:
                                    if p < l_arm.min_12bit[m]: l_arm.min_12bit[m] = p
                                    if p > l_arm.max_12bit[m]: l_arm.max_12bit[m] = p

                    primary_leader = self.leader_arms[0] if self.leader_arms else None

                    # 2. حساب الأهداف الـ 12-بت المستمرة (بدون حد 4000 للإنكودر + مقياس Scale + حماية سرعة قصوى)
                    if primary_leader:
                        for f_arm in self.follower_arms:
                            targets = {}
                            for m in self.motor_ids:
                                l_cont = primary_leader.continuous_positions.get(m, float(primary_leader.positions.get(m, 2048)))
                                dir_val = primary_leader.directions.get(m, 1) * f_arm.directions.get(m, 1)
                                scale_val = primary_leader.joint_scales.get(m, 1.0) * f_arm.joint_scales.get(m, 1.0)
                                f_min = max(0, f_arm.min_12bit.get(m, 0))
                                f_max = min(4095, f_arm.max_12bit.get(m, 4095))
                                if f_max <= f_min + 100:
                                    f_min, f_max = 0, 4095

                                l_home = primary_leader.home_12bit.get(m, 2048)
                                f_home = f_arm.home_12bit.get(m, 2048)

                                delta_12bit = (l_cont - l_home) * dir_val * scale_val
                                raw_target = max(float(f_min), min(float(f_max), f_home + delta_12bit))

                                # استجابة لحظية (Zero-Lag Direct) أو تنعيم اختياري حسب وضع التليوب
                                prev = f_arm.filtered_targets[m]
                                mode = self.teleop_response_mode
                                if mode == "Zero-Lag (Direct)":
                                    smoothed = raw_target
                                    max_step = 350.0
                                elif mode == "Fast (Light 1€)":
                                    smoothed = (0.80 * raw_target) + (0.20 * prev)
                                    max_step = 200.0
                                else:
                                    smoothed = (0.45 * raw_target) + (0.55 * prev)
                                    max_step = 65.0
                                step_diff = smoothed - prev
                                if abs(step_diff) > max_step:
                                    smoothed = prev + (max_step if step_diff > 0 else -max_step)
                                smoothed = max(float(f_min), min(float(f_max), smoothed))
                                f_arm.filtered_targets[m] = smoothed

                                clamped = max(f_min, min(f_max, int(round(smoothed))))
                                f_arm.mapped_targets[m] = clamped

                                if abs(clamped - f_arm.last_sent_targets[m]) >= 1:
                                    targets[m] = clamped
                                    f_arm.last_sent_targets[m] = clamped
                                else:
                                    targets[m] = f_arm.last_sent_targets[m]

                            f_bus = f_arm.bus
                            if self.teleop_active and f_arm.is_connected and f_bus and f_arm.torque_enabled:
                                f_bus.sync_write_positions(targets)

                    # 3. تحديث مواضع التوابع + مسح البداية والنهاية بالـ 12-بت إذا كان مفعلاً
                    for f_arm in self.follower_arms:
                        f_bus = f_arm.bus
                        if f_arm.is_connected and f_bus:
                            for m in self.motor_ids:
                                p = f_bus.telemetry[m].position
                                f_arm.positions[m] = p
                                f_arm.continuous_positions[m] = float(p)
                                if f_arm.is_scanning_minmax:
                                    if p < f_arm.min_12bit[m]: f_arm.min_12bit[m] = p
                                    if p > f_arm.max_12bit[m]: f_arm.max_12bit[m] = p
                except Exception:
                    pass

            dt = time.perf_counter() - last_t
            last_t = time.perf_counter()
            if dt > 0:
                self.loop_hz = 0.9 * self.loop_hz + 0.1 * (1.0 / dt)

            time.sleep(max(0.001, 0.012 - (time.perf_counter() - t0)))

    def _refresh_gui_loop(self):
        if self.is_connected:
            mode = "🔴 مزامنة نشطة" if self.teleop_active else "🟢 جاهز (العزم متوقف)"
            self.status_lbl.configure(
                text=f"● متصل | التردد: {self.loop_hz:4.1f} Hz | الحالة: {mode}",
                text_color=STATUS_OK if self.teleop_active else STATUS_INFO
            )

        self._update_joint_detail_view()

        # تحديث جدول التبويب الثاني (مواتير أو إنكودرز ESP32 مع حالة المغناطيس بالعربية)
        sel_name = self.tel_arm_var.get()
        target_arm = next((a for a in (self.leader_arms + self.follower_arms) if a.name == sel_name), None)
        if target_arm and target_arm.arm_type == "Leader" and target_arm.source_mode == "ESP32 Encoder" and target_arm.esp32_driver:
            for i, m in enumerate(self.motor_ids):
                lbl_ar, col_hex, st_b, agc_v, raw_a = target_arm.esp32_driver.get_magnet_health(m)
                pos_12 = target_arm.positions.get(m, 2048)
                row = self.tel_rows[i]
                row["stat"].configure(text="ONLINE" if raw_a >= 0 else "OFFLINE", text_color=STATUS_OK if raw_a >= 0 else STATUS_ERR)
                row["pos"].configure(text=f"Enc{i}: {pos_12:4d} (Raw:{raw_a})")
                row["bar"].set(max(0.0, min(1.0, pos_12 / 4095.0)))
                row["load"].configure(text=lbl_ar, text_color=col_hex)
                row["cur"].configure(text=f"AGC: {agc_v if agc_v >= 0 else '--'}")
                row["volt"].configure(text=f"ST: {hex(st_b) if st_b >= 0 else '--'}")
                row["temp"].configure(text="12-bit")
        elif target_arm and target_arm.bus and target_arm.bus.is_open:
            for i, m in enumerate(self.motor_ids):
                tel = target_arm.bus.telemetry[m]
                row = self.tel_rows[i]
                if tel.online:
                    row["stat"].configure(text="ONLINE", text_color=STATUS_OK)
                    row["pos"].configure(text=f"{tel.position:4d} ({tel.angle_deg:5.1f}°)")
                    row["bar"].set(tel.position / 4095.0)
                    row["load"].configure(text=f"{tel.load_pct:+6.1f} %", text_color=TEXT_PRIMARY)
                    row["cur"].configure(text=f"{tel.current_ma:6.1f} mA")
                    row["volt"].configure(text=f"{tel.voltage_v:4.1f} V")
                    row["temp"].configure(text=f"{tel.temperature_c:2d} °C")
                else:
                    row["stat"].configure(text="OFFLINE", text_color=TEXT_MUTED)

        self.after(50, self._refresh_gui_loop)

    def on_close(self):
        live_win = getattr(self, "_lr_live_win", None)
        if live_win is not None:
            try:
                if live_win.winfo_exists():
                    live_win.on_close()
            except Exception:
                pass
            self._lr_live_win = None
        if hasattr(self, "pi_panel"):
            self.pi_panel.shutdown()
        if hasattr(self, "posing_panel"):
            self.posing_panel.shutdown()
        self.stop_requested = True
        self.emergency_stop()
        for arm in (self.leader_arms + self.follower_arms):
            if arm.bus:
                arm.bus.close()
            if arm.esp32_driver:
                arm.esp32_driver.close()
        self.destroy()


if __name__ == "__main__":
    app = RoboStudioV9()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
