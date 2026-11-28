import os
import sys
import json
import time
import threading
import subprocess
import glob
import numpy as np
import customtkinter as ctk
import serial.tools.list_ports
from PIL import Image
import torch

from core.feetech_bus import FeetechBus
from core.sources import ESP32EncoderLeader
from core.servo_programmer import scan_servos, program_servo_id
from core.vision import DualCameraVision
from core.recorder import EpisodeRecorder
from ai.policy import ActionChunkingPolicy, TemporalEnsembler
from ai.trainer import FastTrainer

# إعداد النمط المظلم بألوان فحمية محايدة وأنيقة (Charcoal / Zinc Studio Palette - بدون أزرق)
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")

BG_MAIN = "#121214"        # خلفية فحمية عميقة
CARD_BG = "#1b1b1f"        # بطاقات رمادية داكنة مطفأة
CARD_HEADER = "#232329"    # رأس اللوحات
TEXT_PRIMARY = "#f4f4f5"   # أبيض ناعم مريح للعين
TEXT_MUTED = "#a1a1aa"     # رمادي هادئ
ACCENT_BLUE = "#3f3f46"    # زر محايد أنيق للاتصال
ACCENT_TEAL = "#0f766e"    # أخضر زمردي هادئ للمعايرة
ACCENT_GREEN = "#15803d"   # أخضر رزين للتشغيل
ACCENT_AMBER = "#b45309"   # كهرماني هادئ للعزم
ACCENT_RED = "#b91c1c"     # أحمر رزين للطوارئ
ACCENT_PURPLE = "#6d28d9"  # بنفسجي هادئ للذكاء الاصطناعي
BORDER_COLOR = "#2e2e36"   # حدود دقيقة غير مزعجة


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
        self.bus: FeetechBus = None
        self.esp32_driver: ESP32EncoderLeader = None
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
        # الاتجاه الافتراضي يُدار من الـ Leader (J1: +1، و J2..J6: -1)، والفولوور +1
        if arm_type == "Leader":
            self.directions = {1: 1, 2: -1, 3: -1, 4: -1, 5: -1, 6: -1}
        else:
            self.directions = {i: 1 for i in range(1, 7)}
        self.joint_scales = {i: 1.0 for i in range(1, 7)}
        self.joint_speeds = {i: 1000 for i in range(1, 7)}
        self.filtered_targets = {i: 2048.0 for i in range(1, 7)}
        self.last_sent_targets = {i: 2048 for i in range(1, 7)}
        self.mapped_targets = {i: 2048 for i in range(1, 7)}


class RoboIStudioV6(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Robo_I Studio V6 | Multi-Arm Control, ESP32 Leader & Dual-Camera AI")
        self.geometry("1420x920")
        self.minsize(1240, 800)
        self.configure(fg_color=BG_MAIN)

        self.motor_ids = list(range(1, 7))
        self.detected_ports = get_available_ports()

        # قوائم الأذرع الديناميكية (الافتراضي: ESP32 Leader على COM41 + Follower على COM43)
        self.leader_arms: list[ArmSlotData] = []
        self.follower_arms: list[ArmSlotData] = []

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

        self.selected_target_arm: ArmSlotData = self.leader_arms[0]

        # وحدات الكاميرا المزدوجة (Top + Wrist) والتسجيل والذكاء الاصطناعي
        self.dual_vision = DualCameraVision(top_index=0, wrist_index=1, top_blind=False, wrist_blind=False)
        self.recorder = EpisodeRecorder(data_root="data")
        self.trainer: FastTrainer = None
        self.loaded_policy: ActionChunkingPolicy = None
        self.ensembler: TemporalEnsembler = None
        self.ai_autonomous_active = False

        self._build_top_bar()
        self._build_main_layout()
        self._load_calibration_json()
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
            title_box, text="ROBO_I STUDIO V6",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=TEXT_PRIMARY
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box, text="Multi-Arm Teleop, ESP32 Leader & Dual-Camera AI",
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_MUTED
        ).pack(anchor="w")

        self.status_lbl = ctk.CTkLabel(
            top_bar, text="● العتاد: غير متصل | التردد: 0.0 Hz | التحكم: متوقف",
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color=TEXT_MUTED
        )
        self.status_lbl.pack(side="left", expand=True)

        self.top_connect_btn = ctk.CTkButton(
            top_bar, text="🔌 اتصال بالكل (Connect All)", fg_color=ACCENT_BLUE, hover_color="#2563eb",
            font=ctk.CTkFont(size=13, weight="bold"), width=160, height=36,
            command=self.toggle_connect_all
        )
        self.top_connect_btn.pack(side="left", padx=6)

        self.top_teleop_btn = ctk.CTkButton(
            top_bar, text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN, hover_color="#166534",
            state="disabled", font=ctk.CTkFont(size=13, weight="bold"), width=170, height=36,
            command=self.toggle_teleop
        )
        self.top_teleop_btn.pack(side="left", padx=6)

        self.estop_btn = ctk.CTkButton(
            top_bar, text="🚨 إيقاف طوارئ (E-STOP)", fg_color=ACCENT_RED, hover_color="#991b1b",
            font=ctk.CTkFont(size=13, weight="bold"), width=150, height=36,
            command=self.emergency_stop
        )
        self.estop_btn.pack(side="right", padx=14)

    # =========================================================
    # الواجهة الرئيسية بالتبويبات الأربعة المتكاملة
    # =========================================================
    def _build_main_layout(self):
        self.tabs = ctk.CTkTabview(self, corner_radius=8, fg_color=CARD_BG)
        self.tabs.pack(fill="both", expand=True, padx=16, pady=6)

        self.tab_arms = self.tabs.add("🎮 إدارة الأذرع والمعايرة")
        self.tab_telemetry = self.tabs.add("📊 قراءات المواتير والإنكودرز")
        self.tab_programmer = self.tabs.add("🔧 مبرمج السيرفوهات (ID Programmer)")
        self.tab_ai = self.tabs.add("🧠 الذكاء الاصطناعي بالكاميرتين (Dual-Cam AI)")
        self.tab_esp32_fw = self.tabs.add("🔌 فيرموير ESP32 (COM41)")

        self._build_arms_management_tab()
        self._build_telemetry_tab()
        self._build_programmer_tab()
        self._build_ai_tab()
        self._build_esp32_firmware_tab()

    # =========================================================
    # التبويب 1: إدارة الأذرع والمعايرة وسرعات المفاصل (مع دعم ESP32 Leader)
    # =========================================================
    def _build_arms_management_tab(self):
        parent = self.tab_arms
        container = ctk.CTkFrame(parent, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=6, pady=6)

        # اللوحة اليسرى: شجرة الأذرع
        left_panel = ctk.CTkFrame(container, width=480, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        left_panel.pack(side="left", fill="both", padx=(0, 6), pady=0)

        hdr = ctk.CTkFrame(left_panel, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(hdr, text="قائمة الأذرع النشطة", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")
        ctk.CTkButton(hdr, text="تحديث المنافذ ↻", width=95, height=26, fg_color=BORDER_COLOR, hover_color="#475569", font=ctk.CTkFont(size=11), command=self._refresh_ports).pack(side="right")

        add_bar = ctk.CTkFrame(left_panel, fg_color="transparent")
        add_bar.pack(fill="x", padx=12, pady=(4, 10))

        ctk.CTkButton(add_bar, text="➕ إضافة Leader (Servo / ESP32)", fg_color="#334155", hover_color="#475569", font=ctk.CTkFont(size=12), width=200, height=32, command=self.add_leader_arm).pack(side="left", padx=(0, 4), expand=True, fill="x")
        ctk.CTkButton(add_bar, text="➕ إضافة ذراع Follower", fg_color="#334155", hover_color="#475569", font=ctk.CTkFont(size=12), width=180, height=32, command=self.add_follower_arm).pack(side="right", padx=(4, 0), expand=True, fill="x")

        self.arms_scroll_frame = ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        self.arms_scroll_frame.pack(fill="both", expand=True, padx=8, pady=4)
        self._refresh_arm_cards()

        # اللوحة اليمنى: معايرة وسرعات الذراع المحدد
        right_panel = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        right_panel.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=0)

        det_hdr = ctk.CTkFrame(right_panel, fg_color="transparent")
        det_hdr.pack(fill="x", padx=14, pady=(10, 6))

        self.selected_arm_title = ctk.CTkLabel(det_hdr, text="إعدادات ومعايرة: Follower Arm 1", font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color="#38bdf8")
        self.selected_arm_title.pack(side="left")

        self.arm_save_calib_btn = ctk.CTkButton(det_hdr, text="💾 حفظ الإعدادات", fg_color="#27272a", hover_color="#3f3f46", font=ctk.CTkFont(size=12, weight="bold"), width=120, height=32, command=self._save_calibration_json)
        self.arm_save_calib_btn.pack(side="right", padx=4)

        self.arm_calib_btn = ctk.CTkButton(det_hdr, text="🎯 تثبيت نقطة الصفر (Calibrate Zero)", fg_color=ACCENT_TEAL, hover_color="#115e59", font=ctk.CTkFont(size=12, weight="bold"), width=215, height=32, command=self.calibrate_selected_arm)
        self.arm_calib_btn.pack(side="right", padx=4)

        self.arm_torque_btn = ctk.CTkButton(det_hdr, text="⚡ عزم الذراع (Torque)", fg_color="#3f3f46", hover_color="#52525b", font=ctk.CTkFont(size=12, weight="bold"), width=145, height=32, command=self.toggle_selected_arm_torque)
        self.arm_torque_btn.pack(side="right", padx=4)

        # شريط معايرة حدود الـ Follower وكتابتها في EEPROM المواتير
        lim_bar = ctk.CTkFrame(right_panel, fg_color="#18181b", corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        lim_bar.pack(fill="x", padx=12, pady=(2, 4))

        ctk.CTkLabel(lim_bar, text="معايرة حدود المواتير (EEPROM):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=10, pady=6)
        self.arm_scan_btn = ctk.CTkButton(
            lim_bar, text="📏 مسح حدود الـ Follower (Min/Max)", fg_color=ACCENT_AMBER, hover_color="#92400e",
            font=ctk.CTkFont(size=12, weight="bold"), width=230, height=28, command=self.toggle_minmax_scan
        )
        self.arm_scan_btn.pack(side="left", padx=6, pady=6)

        ctk.CTkButton(
            lim_bar, text="🔓 فتح الحدود الكاملة (0..4095)", fg_color="#27272a", hover_color="#3f3f46",
            font=ctk.CTkFont(size=12), width=200, height=28, command=self.unlock_follower_eeprom_limits
        ).pack(side="left", padx=6, pady=6)

        joints_frame = ctk.CTkFrame(right_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        joints_frame.pack(fill="both", expand=True, padx=12, pady=8)

        j_hdr = ctk.CTkFrame(joints_frame, fg_color="#27272a", height=32)
        j_hdr.pack(fill="x", padx=6, pady=(6, 4))
        cols = [
            ("المفصل", 60), ("القراءة (12-bit)", 100), ("مؤشر الحركة", 120),
            ("الهدف / المغناطيس", 160), ("مقياس الحركة", 140), ("السرعة", 125), ("الاتجاه", 70)
        ]
        for t, w in cols:
            ctk.CTkLabel(j_hdr, text=t, width=w, font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=2)

        self.joint_detail_rows = []
        for j in range(1, 7):
            r = ctk.CTkFrame(joints_frame, fg_color="#16161a", height=38)
            r.pack(fill="x", padx=6, pady=3)

            lbl = ctk.CTkLabel(r, text=f"J{j}", width=60, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY)
            lbl.pack(side="left", padx=2)

            pos_lbl = ctk.CTkLabel(r, text="2048", width=100, font=ctk.CTkFont(family="Consolas", size=12))
            pos_lbl.pack(side="left", padx=2)

            bar = ctk.CTkProgressBar(r, width=120, progress_color="#10b981")
            bar.set(0.5)
            bar.pack(side="left", padx=2)

            off_lbl = ctk.CTkLabel(r, text="Target: 2048", width=160, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color="#e4e4e7")
            off_lbl.pack(side="left", padx=2)

            scale_slider = ctk.CTkSlider(r, from_=0.25, to=1.50, number_of_steps=25, width=90, button_color="#e4e4e7", progress_color="#52525b", command=lambda val, jid=j: self._on_joint_scale_change(jid, val))
            scale_slider.set(1.0)
            scale_slider.pack(side="left", padx=2)

            scale_lbl = ctk.CTkLabel(r, text="1.00x", width=42, font=ctk.CTkFont(family="Consolas", size=11), text_color="#a1a1aa")
            scale_lbl.pack(side="left", padx=1)

            spd_slider = ctk.CTkSlider(r, from_=200, to=3000, number_of_steps=28, width=80, button_color="#e4e4e7", progress_color="#52525b", command=lambda val, jid=j: self._on_joint_speed_change(jid, val))
            spd_slider.set(1000)
            spd_slider.pack(side="left", padx=2)

            spd_val_lbl = ctk.CTkLabel(r, text="1000", width=40, font=ctk.CTkFont(family="Consolas", size=11))
            spd_val_lbl.pack(side="left", padx=1)

            dir_btn = ctk.CTkButton(r, text="عادي +1", width=66, height=24, fg_color="#27272a", hover_color="#3f3f46", font=ctk.CTkFont(size=11), command=lambda jid=j: self._toggle_joint_dir(jid))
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
            tag_color = "#1e3a8a" if is_leader else "#064e3b"
            ctk.CTkLabel(top_r, text=f" {arm.arm_type} ", fg_color=tag_color, corner_radius=4, font=ctk.CTkFont(size=10, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(top_r, text=arm.name, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")

            ctk.CTkButton(top_r, text="تحديد وضبط ⚙", width=85, height=24, fg_color="#334155", hover_color="#475569", font=ctk.CTkFont(size=11), command=lambda a=arm: self._select_arm_to_configure(a)).pack(side="right")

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
            status_color = "#34d399" if arm.is_connected else TEXT_MUTED
            ctk.CTkLabel(bot_r, text=status_text, font=ctk.CTkFont(size=11), text_color=status_color).pack(side="right", padx=6)

            if len(all_arms) > 2 and ((is_leader and len(self.leader_arms) > 1) or (not is_leader and len(self.follower_arms) > 1)):
                ctk.CTkButton(bot_r, text="✕", width=24, height=24, fg_color="transparent", hover_color="#7f1d1d", text_color="#f87171", command=lambda a=arm: self._remove_arm(a)).pack(side="right", padx=2)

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
            self.arm_torque_btn.configure(text="ESP32 (بدون عزم)", fg_color="#27272a")
        elif arm.torque_enabled:
            self.arm_torque_btn.configure(text="🔒 تعطيل العزم (Torque OFF)", fg_color=ACCENT_GREEN)
        else:
            self.arm_torque_btn.configure(text="⚡ تفعيل العزم (Torque ON)", fg_color="#3f3f46")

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
                col = "#34d399" if diff_t < 60 else ("#f59e0b" if diff_t < 250 else "#ef4444")
                if arm.is_scanning_minmax:
                    row["off_lbl"].configure(text=f"[{arm.min_12bit[j]}..{arm.max_12bit[j]}]", text_color="#f59e0b")
                else:
                    row["off_lbl"].configure(text=f"T:{tgt} [{arm.min_12bit[j]}..{arm.max_12bit[j]}]", text_color=col)
            else:
                row["off_lbl"].configure(text=f"Δ: {arm.zero_offsets.get(j, 0)}", text_color="#38bdf8")

            sc = arm.joint_scales.get(j, 1.0)
            row["scale_slider"].set(sc)
            row["scale_lbl"].configure(text=f"{sc:.2f}x")

            spd = arm.joint_speeds.get(j, 1000)
            row["slider"].set(spd)
            row["spd_lbl"].configure(text=str(spd))

            d = arm.directions.get(j, 1)
            row["dir_btn"].configure(
                text="عادي +1" if d == 1 else "معكوس -1",
                fg_color="#27272a" if d == 1 else "#52525b"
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
                self.selected_target_arm.bus.set_profile(jid, speed=spd, acc=40)

    def _toggle_joint_dir(self, jid: int):
        if self.selected_target_arm:
            cur = self.selected_target_arm.directions.get(jid, 1)
            new_d = -1 if cur == 1 else 1
            self.selected_target_arm.directions[jid] = new_d
            self.joint_detail_rows[jid - 1]["dir_btn"].configure(
                text="عادي +1" if new_d == 1 else "معكوس -1",
                fg_color="#27272a" if new_d == 1 else "#52525b"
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
        """
        مسح الحد الأدنى والأقصى (Min/Max) للذراع التابع وحفظه مباشرة في EEPROM المواتير (0x09..0x0C).
        """
        # استهداف ذراع الـ Follower المحدد (أو الأول إذا كان القائد محدداً)
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="يرجى توصيل ذراع الـ Follower أولاً لمسح الحدود!", text_color="#ef4444")
            return

        if not arm.is_scanning_minmax:
            # فصل العزم أثناء المسح ليتحرك الذراع باليد بحرية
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
                text_color="#f59e0b"
            )
        else:
            arm.is_scanning_minmax = False
            arm.has_minmax_calib = True
            self.arm_scan_btn.configure(text="📏 مسح حدود الـ Follower (Min/Max)", fg_color=ACCENT_AMBER)

            # كتابة الحدود الفعلية في EEPROM كل موتور (0x09..0x0C)
            written = 0
            for m in self.motor_ids:
                mn = max(0, min(4095, arm.min_12bit[m]))
                mx = max(0, min(4095, arm.max_12bit[m]))
                if arm.bus.write_angle_limits(m, mn, mx):
                    written += 1

            self.status_lbl.configure(
                text=f"✓ تم حفظ حدود Min/Max في EEPROM لـ {written}/6 مواتير في {arm.name} بنجاح!",
                text_color="#34d399"
            )
            self._save_calibration_json()
        self._update_joint_detail_view()

    def unlock_follower_eeprom_limits(self):
        """إعادة فتح حدود المواتير في EEPROM إلى النطاق الكامل (0..4095)."""
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="يرجى توصيل ذراع الـ Follower أولاً!", text_color="#ef4444")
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
        self.status_lbl.configure(text=f"🔓 تم فتح حدود EEPROM الكاملة (0..4095) لـ {ok_cnt}/6 مواتير!", text_color="#34d399")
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
            self.status_lbl.configure(text="💾 تم حفظ معايرة الـ 12-bit في calibration_12bit.json بنجاح!", text_color="#34d399")
        except Exception as e:
            self.status_lbl.configure(text=f"خطأ في حفظ المعايرة: {e}", text_color="#ef4444")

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
            self.status_lbl.configure(text="يرجى توصيل ذراع القائد (Leader) أولاً لإجراء المعايرة!", text_color="#ef4444")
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
            text_color="#34d399"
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

        ctk.CTkButton(top_ctrl, text="فحص المواتير (Ping) ↻", width=140, height=28, fg_color="#334155", command=self._ping_active_bus).pack(side="left", padx=8)

        self.tel_info_lbl = ctk.CTkLabel(top_ctrl, text="بيانات رقمية حية من مسجلات المواتير مباشرة", text_color="#38bdf8")
        self.tel_info_lbl.pack(side="right", padx=16)

        tbl = ctk.CTkFrame(f, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        tbl.pack(fill="both", expand=True, padx=10, pady=6)

        col_hdr = ctk.CTkFrame(tbl, fg_color="#182234", height=32)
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
            r = ctk.CTkFrame(tbl, fg_color="#0f172a", height=36)
            r.pack(fill="x", padx=8, pady=3)

            c_id = ctk.CTkLabel(r, text=f"ID {m_id}", width=90, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY)
            c_id.pack(side="left", padx=4, pady=6)

            c_stat = ctk.CTkLabel(r, text="OFFLINE", width=90, text_color=TEXT_MUTED, font=ctk.CTkFont(family="Consolas"))
            c_stat.pack(side="left", padx=4)

            c_pos = ctk.CTkLabel(r, text="---- (---.-°)", width=180, font=ctk.CTkFont(family="Consolas"))
            c_pos.pack(side="left", padx=4)

            c_bar = ctk.CTkProgressBar(r, width=210, progress_color=ACCENT_BLUE)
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
            self.tel_info_lbl.configure(text=f"{sel_name} غير متصل أو يعمل بوضع ESP32", text_color="#ef4444")
            return
        online = sum(1 for m in self.motor_ids if arm.bus.ping(m))
        self.tel_info_lbl.configure(text=f"فحص {sel_name}: {online}/6 مواتير متصلة وتستجيب!", text_color="#34d399")

    # =========================================================
    # التبويب 3: مبرمج السيرفوهات المدمج (Servo ID Programmer)
    # =========================================================
    def _build_programmer_tab(self):
        f = self.tab_programmer
        container = ctk.CTkFrame(f, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=12, pady=12)

        note_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        note_card.pack(fill="x", padx=6, pady=(0, 10))

        ctk.CTkLabel(note_card, text="⚠️ إرشادات برمجة السيرفوهات:", font=ctk.CTkFont(size=14, weight="bold"), text_color="#f59e0b").pack(anchor="w", padx=14, pady=(10, 2))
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

        ctk.CTkButton(p_row, text="🔍 فحص ومسح السيرفوهات (Scan Bus)", fg_color=ACCENT_BLUE, hover_color="#2563eb", font=ctk.CTkFont(weight="bold"), width=200, height=32, command=self._prog_scan_servos).pack(side="left", padx=12)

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

        ctk.CTkButton(id_row, text="💾 برمجة وحفظ في EEPROM", fg_color=ACCENT_TEAL, hover_color="#0f766e", font=ctk.CTkFont(size=13, weight="bold"), width=210, height=34, command=self._prog_execute_id_change).pack(side="left", padx=16)

        log_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(fill="both", expand=True, padx=6, pady=6)

        ctk.CTkLabel(log_card, text="سجل الفحص والبرمجة:", font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(10, 4))
        self.prog_log_box = ctk.CTkTextbox(log_card, font=ctk.CTkFont(family="Consolas", size=12), text_color="#38bdf8")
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
    # التبويب 5: محرر ورافع فيرموير ESP32 (COM41)
    # =========================================================
    def _build_esp32_firmware_tab(self):
        f = self.tab_esp32_fw
        self.esp_pio_dir = r"D:\projekt\ARM\incoder arm\test2"
        self.esp_fw_path = os.path.join(self.esp_pio_dir, "src", "main.cpp")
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

        ctk.CTkButton(top, text="📂 تحميل الكود", width=120, fg_color="#334155", hover_color="#475569", command=self._esp_fw_load).pack(side="left", padx=6)
        ctk.CTkButton(top, text="💾 حفظ الكود", width=120, fg_color=ACCENT_TEAL, hover_color="#0f766e", command=self._esp_fw_save).pack(side="left", padx=6)
        self.esp_upload_btn = ctk.CTkButton(
            top, text="🚀 بناء ورفع للـ ESP32 (Upload)", width=210, fg_color=ACCENT_BLUE, hover_color="#2563eb",
            font=ctk.CTkFont(weight="bold"), command=self._esp_fw_upload
        )
        self.esp_upload_btn.pack(side="left", padx=10)

        self.esp_fw_status = ctk.CTkLabel(top, text="جاهز للتعديل والرفع على COM41", text_color="#38bdf8")
        self.esp_fw_status.pack(side="right", padx=14)

        # تقسيم المحرر وسجل الرفع
        body = ctk.CTkFrame(f, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=12, pady=6)

        ed_card = ctk.CTkFrame(body, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ed_card.pack(side="left", fill="both", expand=True, padx=(0, 6))
        ctk.CTkLabel(ed_card, text="كود الفيرموير (src/main.cpp - AS5600 12-bit + Magnet Diagnostics):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_editor = ctk.CTkTextbox(ed_card, font=ctk.CTkFont(family="Consolas", size=12), text_color="#e2e8f0")
        self.esp_fw_editor.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        log_card = ctk.CTkFrame(body, width=420, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(side="right", fill="both", padx=(6, 0))
        ctk.CTkLabel(log_card, text="سجل البناء والرفع (PlatformIO Output):", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_log = ctk.CTkTextbox(log_card, width=400, font=ctk.CTkFont(family="Consolas", size=11), text_color="#38bdf8")
        self.esp_fw_log.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        self._esp_fw_load()

    def _esp_fw_append_log(self, msg: str):
        self.esp_fw_log.insert("end", msg + "\n")
        self.esp_fw_log.see("end")

    def _esp_fw_load(self):
        if os.path.exists(self.esp_fw_path):
            try:
                with open(self.esp_fw_path, "r", encoding="utf-8") as fp:
                    code = fp.read()
                self.esp_fw_editor.delete("1.0", "end")
                self.esp_fw_editor.insert("1.0", code)
                self._esp_fw_append_log(f"[✓] تم تحميل الكود من: {self.esp_fw_path}")
            except Exception as e:
                self._esp_fw_append_log(f"[✗] خطأ في تحميل الملف: {e}")
        else:
            self._esp_fw_append_log(f"[!] الملف غير موجود: {self.esp_fw_path}")

    def _esp_fw_save(self):
        code = self.esp_fw_editor.get("1.0", "end-1c")
        try:
            os.makedirs(os.path.dirname(self.esp_fw_path), exist_ok=True)
            with open(self.esp_fw_path, "w", encoding="utf-8") as fp:
                fp.write(code)
            mirror_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "firmware", "esp32_as5600_leader")
            os.makedirs(mirror_dir, exist_ok=True)
            with open(os.path.join(mirror_dir, "main.cpp"), "w", encoding="utf-8") as fp:
                fp.write(code)
            self._esp_fw_append_log("[✓] تم حفظ التعديلات في المشروع والنسخة الاحتياطية بنجاح.")
            self.esp_fw_status.configure(text="تم الحفظ بنجاح ✓", text_color="#34d399")
        except Exception as e:
            self._esp_fw_append_log(f"[✗] خطأ في الحفظ: {e}")

    def _esp_fw_upload(self):
        self._esp_fw_save()
        port = self.esp_fw_port_var.get().strip() or "COM41"
        self.esp_upload_btn.configure(state="disabled")
        self.esp_fw_status.configure(text=f"جاري التحضير والرفع على {port}...", text_color="#f59e0b")

        # تحرير المنفذ تلقائياً إذا كان متصلاً كـ Leader قبل الرفع
        was_connected_arms = []
        for arm in self.leader_arms:
            if arm.is_connected and arm.port.upper() == port.upper():
                was_connected_arms.append(arm)
                if arm.esp32_driver:
                    arm.esp32_driver.close()
                    arm.esp32_driver = None
                if arm.bus:
                    arm.bus.close()
                    arm.bus = None
                arm.is_connected = False
                self._esp_fw_append_log(f"[*] تم فصل {arm.name} ({port}) مؤقتاً لإتاحة الرفع...")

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
            self.esp_fw_status.configure(text=f"تم الرفع بنجاح على {port} ✓", text_color="#34d399")
            # إعادة الاتصال تلقائياً بعد استقرار البوردة
            if was_connected_arms:
                self.after(1500, lambda: self._reconnect_esp32_arms(was_connected_arms))
        else:
            self._esp_fw_append_log(f"[✗] فشل الرفع على {port}. تأكد من عدم فتح المنفذ في برنامج آخر.")
            self.esp_fw_status.configure(text=f"فشل الرفع على {port}", text_color="#ef4444")

    def _reconnect_esp32_arms(self, arms_list: list):
        for arm in arms_list:
            if arm.source_mode == "ESP32 Encoder":
                arm.esp32_driver = ESP32EncoderLeader(arm.port, self.motor_ids, baudrate=115200)
                if arm.esp32_driver.connect():
                    arm.is_connected = True
                    self._esp_fw_append_log(f"[✓] تمت إعادة توصيل {arm.name} على {arm.port} تلقائياً.")
        self._refresh_arm_cards()

    # =========================================================
    # التبويب 4: الذكاء الاصطناعي بالكاميرتين (Top + Wrist Dual-Cam AI)
    # =========================================================
    def _build_ai_tab(self):
        f = self.tab_ai
        container = ctk.CTkFrame(f, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=10, pady=10)

        # اللوحة اليسرى: بث الكاميرتين (Top + Wrist) ومنزلقات HSV
        cam_panel = ctk.CTkFrame(container, width=640, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        cam_panel.pack(side="left", fill="both", padx=(0, 6), pady=0)

        ctk.CTkLabel(cam_panel, text="📷 الرؤية المزدوجة (Top Overhead + Wrist Close-Up)", font=ctk.CTkFont(size=14, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(10, 6))

        # صف الكاميرتين جنباً إلى جنب
        cams_row = ctk.CTkFrame(cam_panel, fg_color="transparent")
        cams_row.pack(fill="x", padx=10, pady=4)

        # --- الكاميرا العلوية (Top Camera) ---
        top_box = ctk.CTkFrame(cams_row, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        top_box.pack(side="left", fill="both", expand=True, padx=(0, 4))

        top_hdr = ctk.CTkFrame(top_box, fg_color="transparent")
        top_hdr.pack(fill="x", padx=6, pady=4)
        ctk.CTkLabel(top_hdr, text="Top Cam (Clobal):", font=ctk.CTkFont(size=11, weight="bold"), text_color="#38bdf8").pack(side="left")
        self.top_cam_idx_var = ctk.StringVar(value="0")
        ctk.CTkComboBox(top_hdr, values=["0", "1", "2", "3"], variable=self.top_cam_idx_var, width=55, height=22, command=self._on_top_cam_switch).pack(side="left", padx=4)
        self.top_blind_chk = ctk.CTkCheckBox(top_hdr, text="Blind", width=55, font=ctk.CTkFont(size=11), command=self._on_top_blind_toggle)
        self.top_blind_chk.pack(side="right")

        self.top_cam_lbl = ctk.CTkLabel(top_box, text="Top Camera", width=280, height=210, fg_color="#0f172a")
        self.top_cam_lbl.pack(padx=6, pady=4)
        self.top_state_lbl = ctk.CTkLabel(top_box, text="Top: [cx:0.50, cy:0.50, det:0]", font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED)
        self.top_state_lbl.pack(pady=(0, 4))

        # --- كاميرا المعصم (Wrist Camera) ---
        wrist_box = ctk.CTkFrame(cams_row, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        wrist_box.pack(side="right", fill="both", expand=True, padx=(4, 0))

        wrist_hdr = ctk.CTkFrame(wrist_box, fg_color="transparent")
        wrist_hdr.pack(fill="x", padx=6, pady=4)
        ctk.CTkLabel(wrist_hdr, text="Wrist Cam (Grasp):", font=ctk.CTkFont(size=11, weight="bold"), text_color="#34d399").pack(side="left")
        self.wrist_cam_idx_var = ctk.StringVar(value="1")
        ctk.CTkComboBox(wrist_hdr, values=["0", "1", "2", "3"], variable=self.wrist_cam_idx_var, width=55, height=22, command=self._on_wrist_cam_switch).pack(side="left", padx=4)
        self.wrist_blind_chk = ctk.CTkCheckBox(wrist_hdr, text="Blind", width=55, font=ctk.CTkFont(size=11), command=self._on_wrist_blind_toggle)
        self.wrist_blind_chk.pack(side="right")

        self.wrist_cam_lbl = ctk.CTkLabel(wrist_box, text="Wrist Camera", width=280, height=210, fg_color="#0f172a")
        self.wrist_cam_lbl.pack(padx=6, pady=4)
        self.wrist_state_lbl = ctk.CTkLabel(wrist_box, text="Wrist: [cx:0.50, cy:0.50, det:0]", font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED)
        self.wrist_state_lbl.pack(pady=(0, 4))

        # شريط اختيار نوع التتبع ونمط العرض (RGB / HSV Mask / Split + Motion / YOLO)
        mode_box = ctk.CTkFrame(cam_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        mode_box.pack(fill="x", padx=10, pady=(4, 2))

        m_row1 = ctk.CTkFrame(mode_box, fg_color="transparent")
        m_row1.pack(fill="x", padx=8, pady=(6, 3))
        ctk.CTkLabel(m_row1, text="طريقة التتبع:", width=90, anchor="w", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left")
        self.tracker_mode_var = ctk.StringVar(value="HSV Color")
        ctk.CTkSegmentedButton(
            m_row1, values=["HSV Color", "Motion / Contour", "YOLOv8n (AI)"],
            variable=self.tracker_mode_var, height=24, command=self._on_tracker_mode_change
        ).pack(side="right", fill="x", expand=True, padx=(4, 0))

        m_row2 = ctk.CTkFrame(mode_box, fg_color="transparent")
        m_row2.pack(fill="x", padx=8, pady=(2, 6))
        ctk.CTkLabel(m_row2, text="معاينة الصورة:", width=90, anchor="w", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left")
        self.view_mode_var = ctk.StringVar(value="Split (RGB | Mask)")
        self.dual_vision.set_view_mode("Split (RGB | Mask)")
        ctk.CTkSegmentedButton(
            m_row2, values=["RGB + Box", "HSV Mask", "Split (RGB | Mask)"],
            variable=self.view_mode_var, height=24, command=self._on_view_mode_change
        ).pack(side="right", fill="x", expand=True, padx=(4, 0))

        # منزلقات ضبط الـ HSV للكاميرا المختارة
        hsv_box = ctk.CTkFrame(cam_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        hsv_box.pack(fill="x", padx=10, pady=8)

        hsv_top = ctk.CTkFrame(hsv_box, fg_color="transparent")
        hsv_top.pack(fill="x", padx=10, pady=(6, 2))
        ctk.CTkLabel(hsv_top, text="معايرة لون الهدف (HSV):", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left")
        self.hsv_target_cam = ctk.StringVar(value="Both (معاً)")
        ctk.CTkSegmentedButton(hsv_top, values=["Top Cam", "Wrist Cam", "Both (معاً)"], variable=self.hsv_target_cam, height=24).pack(side="right")

        self.hsv_sliders = {}
        for name, def_val, max_v in [("H_MIN", 5, 179), ("H_MAX", 25, 179), ("S_MIN", 120, 255), ("S_MAX", 255, 255)]:
            row = ctk.CTkFrame(hsv_box, fg_color="transparent")
            row.pack(fill="x", padx=10, pady=2)
            lbl = ctk.CTkLabel(row, text=f"{name}: {def_val}", width=80, font=ctk.CTkFont(size=11), anchor="w")
            lbl.pack(side="left")
            s = ctk.CTkSlider(row, from_=0, to=max_v, number_of_steps=max_v, width=360, command=lambda v, l=lbl, n=name: self._on_ai_hsv_change(n, v, l))
            s.set(def_val)
            s.pack(side="right", padx=4)
            self.hsv_sliders[name] = s

        # اللوحة اليمنى: تسجيل البيانات، التدريب الذكي، وتشغيل الموديل
        ai_panel = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ai_panel.pack(side="right", fill="both", expand=True, padx=(6, 0), pady=0)

        # 1. تسجيل الحلقات
        rec_card = ctk.CTkFrame(ai_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        rec_card.pack(fill="x", padx=12, pady=(10, 6))

        ctk.CTkLabel(rec_card, text="1. تسجيل عينات الكاميرتين (30 Hz Dual-Cam Dataset)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(8, 4))
        rec_row = ctk.CTkFrame(rec_card, fg_color="transparent")
        rec_row.pack(fill="x", padx=12, pady=(2, 8))

        ctk.CTkLabel(rec_row, text="المهارة:").pack(side="left", padx=4)
        self.skill_name_entry = ctk.CTkEntry(rec_row, width=140)
        self.skill_name_entry.insert(0, "cube_pick_place")
        self.skill_name_entry.pack(side="left", padx=4)

        self.rec_btn = ctk.CTkButton(rec_row, text="🔴 تسجيل [Space]", fg_color=ACCENT_RED, hover_color="#991b1b", font=ctk.CTkFont(weight="bold"), width=140, command=self.toggle_record)
        self.rec_btn.pack(side="left", padx=8)

        self.ep_count_lbl = ctk.CTkLabel(rec_row, text="الحلقات: 0", font=ctk.CTkFont(weight="bold"), text_color="#38bdf8")
        self.ep_count_lbl.pack(side="left", padx=6)

        # 2. تدريب الموديل
        train_card = ctk.CTkFrame(ai_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        train_card.pack(fill="x", padx=12, pady=6)

        ctk.CTkLabel(train_card, text="2. التدريب الذكي المدمج (Dual-Cam Fusion + Augmentation)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(8, 4))
        train_row = ctk.CTkFrame(train_card, fg_color="transparent")
        train_row.pack(fill="x", padx=12, pady=(2, 8))

        ctk.CTkLabel(train_row, text="Epochs:").pack(side="left", padx=4)
        self.epochs_entry = ctk.CTkEntry(train_row, width=65)
        self.epochs_entry.insert(0, "250")
        self.epochs_entry.pack(side="left", padx=4)

        self.train_btn = ctk.CTkButton(train_row, text="🧠 تدريب الموديل (Train)", fg_color=ACCENT_PURPLE, hover_color="#6d28d9", font=ctk.CTkFont(weight="bold"), width=165, command=self.start_ai_training)
        self.train_btn.pack(side="left", padx=10)

        self.train_status_lbl = ctk.CTkLabel(train_card, text="حالة التدريب: جاهز (يدمج الكاميرتين + تنويع الإضاءة والموقع)", text_color=TEXT_MUTED, font=ctk.CTkFont(size=11))
        self.train_status_lbl.pack(anchor="w", padx=14, pady=(0, 8))

        # 3. التشغيل الذاتي
        run_card = ctk.CTkFrame(ai_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        run_card.pack(fill="both", expand=True, padx=12, pady=(6, 10))

        ctk.CTkLabel(run_card, text="3. التشغيل الذاتي الآمن (Autonomous Run)", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(anchor="w", padx=12, pady=(8, 4))
        run_row = ctk.CTkFrame(run_card, fg_color="transparent")
        run_row.pack(fill="x", padx=12, pady=(2, 8))

        self.model_combo = ctk.CTkComboBox(run_row, values=["(No Models)"], width=180)
        self.model_combo.pack(side="left", padx=4)
        self._refresh_models_list()

        ctk.CTkButton(run_row, text="تحميل 📂", width=85, fg_color="#334155", command=self.load_selected_policy).pack(side="left", padx=6)

        self.auto_run_btn = ctk.CTkButton(run_row, text="🚀 تشغيل ذاتي (RUN AI)", fg_color=ACCENT_GREEN, hover_color="#15803d", font=ctk.CTkFont(weight="bold"), width=160, command=self.toggle_ai_autonomous)
        self.auto_run_btn.pack(side="left", padx=8)

        self.auto_status_lbl = ctk.CTkLabel(run_card, text="حالة التشغيل الذاتي: متوقف", font=ctk.CTkFont(size=12), text_color=TEXT_MUTED)
        self.auto_status_lbl.pack(anchor="w", padx=14, pady=6)

        self.bind("<space>", lambda e: self._on_spacebar_pressed())

    def _on_spacebar_pressed(self):
        if self.tabs.get() == "🧠 الذكاء الاصطناعي بالكاميرتين (Dual-Cam AI)":
            self.toggle_record()

    def _on_top_cam_switch(self, val):
        self.dual_vision.top_tracker.switch_camera(int(val), blind=bool(self.top_blind_chk.get()))

    def _on_wrist_cam_switch(self, val):
        self.dual_vision.wrist_tracker.switch_camera(int(val), blind=bool(self.wrist_blind_chk.get()))

    def _on_top_blind_toggle(self):
        self.dual_vision.top_tracker.set_blind_mode(bool(self.top_blind_chk.get()))

    def _on_wrist_blind_toggle(self):
        self.dual_vision.wrist_tracker.set_blind_mode(bool(self.wrist_blind_chk.get()))

    def _on_tracker_mode_change(self, val):
        self.dual_vision.set_tracker_mode(val)

    def _on_view_mode_change(self, val):
        self.dual_vision.set_view_mode(val)

    def _on_ai_hsv_change(self, name, val, lbl):
        lbl.configure(text=f"{name}: {int(val)}")
        if len(self.hsv_sliders) >= 4:
            bounds = (
                self.hsv_sliders["H_MIN"].get(), self.hsv_sliders["S_MIN"].get(), 100,
                self.hsv_sliders["H_MAX"].get(), self.hsv_sliders["S_MAX"].get(), 255
            )
            tgt = self.hsv_target_cam.get()
            if tgt in ("Top Cam", "Both (معاً)"):
                self.dual_vision.top_tracker.set_hsv_bounds(*bounds)
            if tgt in ("Wrist Cam", "Both (معاً)"):
                self.dual_vision.wrist_tracker.set_hsv_bounds(*bounds)

    def toggle_record(self):
        if not self.recorder.is_recording:
            skill = self.skill_name_entry.get().strip() or "cube_pick_place"
            self.recorder.start_episode(skill)
            self.rec_btn.configure(text="⏹ حفظ [Space]", fg_color=ACCENT_GREEN)
        else:
            self.recorder.stop_and_save()
            self.rec_btn.configure(text="🔴 تسجيل [Space]", fg_color=ACCENT_RED)
            skill = self.skill_name_entry.get().strip() or "cube_pick_place"
            cnt = self.recorder.get_episode_count(skill)
            self.ep_count_lbl.configure(text=f"الحلقات: {cnt}")

    def start_ai_training(self):
        skill = self.skill_name_entry.get().strip() or "cube_pick_place"
        epochs = int(self.epochs_entry.get().strip() or "250")
        self.train_status_lbl.configure(text=f"جاري تدريب الموديل ({epochs} دورة)...", text_color="#38bdf8")
        self.train_btn.configure(state="disabled")

        self.trainer = FastTrainer(skill_name=skill, dof=6, epochs=epochs)
        self.trainer.start_training(
            on_epoch_done=lambda ep, loss: self.after(0, lambda: self.train_status_lbl.configure(text=f"دورة {ep}/{epochs} | Loss: {loss:.5f}")) if (ep % 5 == 0 or ep == 1) else None,
            on_complete=lambda pth: self.after(0, lambda: self._on_training_complete(pth))
        )

    def _on_training_complete(self, pth: str):
        self.train_btn.configure(state="normal")
        if pth:
            self.train_status_lbl.configure(text=f"✓ اكتمل التدريب! تم الحفظ في {os.path.basename(pth)}", text_color="#34d399")
            self._refresh_models_list()
        else:
            self.train_status_lbl.configure(text="فشل التدريب (لم يتم العثور على عينات مسجلة)!", text_color="#ef4444")

    def _refresh_models_list(self):
        models = [os.path.basename(f) for f in glob.glob("models/*.pth")]
        if models:
            self.model_combo.configure(values=models)
            self.model_combo.set(models[0])
        else:
            self.model_combo.configure(values=["(No Models)"])

    def load_selected_policy(self):
        name = self.model_combo.get()
        path = os.path.join("models", name)
        if not os.path.exists(path):
            return
        try:
            ckpt = torch.load(path, map_location="cpu")
            vdim = ckpt.get("vision_dim", 12)
            chunk = ckpt.get("chunk_size", 10)
            dof = ckpt.get("dof", 6)
            self.loaded_policy = ActionChunkingPolicy(dof=dof, vision_dim=vdim, chunk_size=chunk)
            self.loaded_policy.load_state_dict(ckpt["model_state_dict"])
            self.loaded_policy.eval()
            self.ensembler = TemporalEnsembler(chunk_size=chunk, dof=dof)
            self.auto_status_lbl.configure(text=f"✓ تم تحميل الموديل {name} (Vision={vdim}D)", text_color="#34d399")
        except Exception as e:
            self.auto_status_lbl.configure(text=f"خطأ في تحميل الموديل: {e}", text_color="#ef4444")

    def toggle_ai_autonomous(self):
        if not self.ai_autonomous_active:
            if not self.loaded_policy:
                self.load_selected_policy()
            if not self.loaded_policy:
                return
            # التأكد من تفعيل عزم الذراع التابع بأمان
            for f_arm in self.follower_arms:
                if f_arm.is_connected and f_arm.bus and not f_arm.torque_enabled:
                    f_arm.torque_enabled = True
                    f_arm.bus.set_torque_all(self.motor_ids, enable=True)
            if self.ensembler:
                self.ensembler.reset()
            self.teleop_active = False
            self.ai_autonomous_active = True
            self.auto_run_btn.configure(text="⏹ إيقاف الذكاء (STOP AI)", fg_color=ACCENT_RED)
            self.auto_status_lbl.configure(text="🤖 الذكاء الاصطناعي يتحكم في الذراع ذاتياً الآن...", text_color="#38bdf8")
        else:
            self.ai_autonomous_active = False
            self.auto_run_btn.configure(text="🚀 تشغيل ذاتي (RUN AI)", fg_color=ACCENT_GREEN)
            self.auto_status_lbl.configure(text="تم إيقاف التحكم الذاتي.", text_color=TEXT_MUTED)

    # =========================================================
    # المحرك المتزامن للتحكم والتسجيل والذكاء الاصطناعي
    # =========================================================
    def _refresh_ports(self):
        self.detected_ports = get_available_ports()
        self._refresh_arm_cards()
        self.prog_port_combo.configure(values=self.detected_ports)

    def toggle_connect_all(self):
        if not self.is_connected:
            all_arms = self.leader_arms + self.follower_arms
            connected_any = False

            for arm in all_arms:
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
                            arm.bus.set_profile(m, speed=arm.joint_speeds.get(m, 1200), acc=40)
                            arm.min_12bit[m] = 0
                            arm.max_12bit[m] = 4095
                        arm.bus.start_telemetry_polling(self.motor_ids, hz=20.0)
                    else:
                        arm.is_connected = False
                        arm.bus = None

            if connected_any:
                self.is_connected = True
                self.top_connect_btn.configure(text="قطع الاتصال (Disconnect All)", fg_color=ACCENT_RED)
                self.top_teleop_btn.configure(state="normal")
                self.status_lbl.configure(
                    text="● تم الاتصال بالأذرع (العزم مفصول) - اضبط الوضعيات واضغط معايرة",
                    text_color="#38bdf8"
                )
            else:
                self.status_lbl.configure(text="فشل الاتصال بأي ذراع. تحقق من الكابلات.", text_color="#ef4444")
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
            self.teleop_active = True
            self.top_teleop_btn.configure(text="⏹ إيقاف المزامنة (Stop Teleop)", fg_color=ACCENT_RED)
        else:
            self.teleop_active = False
            self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)

    def emergency_stop(self):
        self.teleop_active = False
        self.ai_autonomous_active = False
        for arm in (self.leader_arms + self.follower_arms):
            arm.torque_enabled = False
            if arm.bus and arm.bus.is_open:
                arm.bus.set_torque_all(self.motor_ids, enable=False)
        self.top_teleop_btn.configure(text="▶ بدء المزامنة (Start Teleop)", fg_color=ACCENT_GREEN)
        self.auto_run_btn.configure(text="🚀 تشغيل ذاتي (RUN AI)", fg_color=ACCENT_GREEN)
        self.status_lbl.configure(text="🚨 تم فصل عزم جميع الأذرع فوراً (E-STOP)!", text_color="#ef4444")
        self._update_joint_detail_view()

    def _start_engine_threads(self):
        self.dual_vision.start()
        threading.Thread(target=self._multi_arm_sync_loop, daemon=True).start()
        self._refresh_gui_loop()

    def _multi_arm_sync_loop(self):
        last_t = time.perf_counter()
        while not self.stop_requested:
            t0 = time.perf_counter()

            if self.is_connected:
                # 1. قراءة مواضع القادة (12-bit + مسح Min/Max إذا كان مفعلاً)
                for l_arm in self.leader_arms:
                    if not l_arm.is_connected:
                        continue
                    if l_arm.source_mode == "ESP32 Encoder" and l_arm.esp32_driver:
                        raw_esp = l_arm.esp32_driver.read_raw_positions()
                        cont_esp = l_arm.esp32_driver.read_continuous_positions()
                        for m in self.motor_ids:
                            if raw_esp.get(m) is not None:
                                l_arm.positions[m] = raw_esp[m]
                                l_arm.continuous_positions[m] = cont_esp.get(m, float(raw_esp[m]))
                            if l_arm.is_scanning_minmax:
                                l_arm.min_12bit[m] = l_arm.esp32_driver.min_12bit[m]
                                l_arm.max_12bit[m] = l_arm.esp32_driver.max_12bit[m]
                    elif l_arm.bus:
                        for m in self.motor_ids:
                            p = l_arm.bus.telemetry[m].position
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
                            # دمج اتجاه ومقياس الحركة من الـ Leader والـ Follower معاً
                            dir_val = primary_leader.directions.get(m, 1) * f_arm.directions.get(m, 1)
                            scale_val = primary_leader.joint_scales.get(m, 1.0) * f_arm.joint_scales.get(m, 1.0)
                            f_min = max(0, f_arm.min_12bit.get(m, 0))
                            f_max = min(4095, f_arm.max_12bit.get(m, 4095))
                            if f_max <= f_min + 100:
                                f_min, f_max = 0, 4095

                            l_home = primary_leader.home_12bit.get(m, 2048)
                            f_home = f_arm.home_12bit.get(m, 2048)

                            # حساب المسافة المستمرة بالـ 12-بت + قص الهدف داخل حدود الموتور لمنع تراكم الفلتر
                            delta_12bit = (l_cont - l_home) * dir_val * scale_val
                            raw_target = max(float(f_min), min(float(f_max), f_home + delta_12bit))

                            # تنعيم EMA + حد أقصى للخطوة (Safety Max Step = 45)
                            prev = f_arm.filtered_targets[m]
                            smoothed = (0.45 * raw_target) + (0.55 * prev)
                            step_diff = smoothed - prev
                            if abs(step_diff) > 45.0:
                                smoothed = prev + (45.0 if step_diff > 0 else -45.0)
                            smoothed = max(float(f_min), min(float(f_max), smoothed))
                            f_arm.filtered_targets[m] = smoothed

                            clamped = max(f_min, min(f_max, int(round(smoothed))))
                            f_arm.mapped_targets[m] = clamped

                            if abs(clamped - f_arm.last_sent_targets[m]) >= 1:
                                targets[m] = clamped
                                f_arm.last_sent_targets[m] = clamped
                            else:
                                targets[m] = f_arm.last_sent_targets[m]

                        if self.teleop_active and not self.ai_autonomous_active and f_arm.is_connected and f_arm.bus and f_arm.torque_enabled:
                            f_arm.bus.sync_write_positions(targets)

                # 3. التحكم الذاتي بالذكاء الاصطناعي (Dual-Camera Autonomous Inference)
                elif self.ai_autonomous_active and self.loaded_policy:
                    primary_foll = self.follower_arms[0] if self.follower_arms else None
                    if primary_foll and primary_foll.is_connected and primary_foll.bus:
                        curr_j = [primary_foll.positions.get(m, 2048) for m in self.motor_ids]
                        norm_j = EpisodeRecorder.norm_joints(curr_j)

                        if self.loaded_policy.vision_dim == 12:
                            vis = self.dual_vision.get_combined_state()
                        else:
                            vis = self.dual_vision.get_top_state()

                        with torch.no_grad():
                            pred = self.loaded_policy(
                                torch.tensor(norm_j, dtype=torch.float32).unsqueeze(0),
                                torch.tensor(vis, dtype=torch.float32).unsqueeze(0)
                            ).squeeze(0).cpu().numpy()

                        ens_action = self.ensembler.step_action(pred)
                        denorm_act = EpisodeRecorder.denorm_joints(ens_action)
                        targets = {m: int(denorm_act[i]) for i, m in enumerate(self.motor_ids)}
                        primary_foll.bus.sync_write_positions(targets)

                # 4. تسجيل العينات المتزامن (Dual-Camera Dataset Recording)
                if self.recorder.is_recording and primary_leader:
                    l_list = [primary_leader.positions.get(m, 2048) for m in self.motor_ids]
                    top_vis = self.dual_vision.get_top_state()
                    wrist_vis = self.dual_vision.get_wrist_state()
                    self.recorder.record_step(
                        obs_joints=l_list,
                        obs_top_vision=top_vis,
                        obs_wrist_vision=wrist_vis,
                        action_targets=l_list
                    )

                # تحديث مواضع التوابع + مسح البداية والنهاية بالـ 12-بت إذا كان مفعلاً
                for f_arm in self.follower_arms:
                    if f_arm.is_connected and f_arm.bus:
                        for m in self.motor_ids:
                            p = f_arm.bus.telemetry[m].position
                            f_arm.positions[m] = p
                            f_arm.continuous_positions[m] = float(p)
                            if f_arm.is_scanning_minmax:
                                if p < f_arm.min_12bit[m]: f_arm.min_12bit[m] = p
                                if p > f_arm.max_12bit[m]: f_arm.max_12bit[m] = p

            dt = time.perf_counter() - last_t
            last_t = time.perf_counter()
            if dt > 0:
                self.loop_hz = 0.9 * self.loop_hz + 0.1 * (1.0 / dt)

            time.sleep(max(0.001, 0.025 - (time.perf_counter() - t0)))

    def _refresh_gui_loop(self):
        if self.is_connected:
            mode = "🤖 ذكاء اصطناعي ذاتي" if self.ai_autonomous_active else ("🔴 مزامنة نشطة" if self.teleop_active else "🟢 جاهز (العزم متوقف)")
            self.status_lbl.configure(
                text=f"● متصل | التردد: {self.loop_hz:4.1f} Hz | الحالة: {mode}",
                text_color="#34d399" if (self.teleop_active or self.ai_autonomous_active) else "#38bdf8"
            )

        self._update_joint_detail_view()

        # تحديث بث الكاميرا العلوية (Top Camera)
        top_frame = self.dual_vision.get_top_frame()
        if top_frame is not None:
            img_t = Image.fromarray(top_frame[:, :, ::-1])
            ctk_t = ctk.CTkImage(light_image=img_t, dark_image=img_t, size=(280, 210))
            self.top_cam_lbl.configure(image=ctk_t, text="")
        ts = self.dual_vision.get_top_state()
        self.top_state_lbl.configure(text=f"Top: [cx:{ts[0]:.2f}, cy:{ts[1]:.2f}, det:{int(ts[5])}]")

        # تحديث بث كاميرا المعصم (Wrist Camera)
        wrist_frame = self.dual_vision.get_wrist_frame()
        if wrist_frame is not None:
            img_w = Image.fromarray(wrist_frame[:, :, ::-1])
            ctk_w = ctk.CTkImage(light_image=img_w, dark_image=img_w, size=(280, 210))
            self.wrist_cam_lbl.configure(image=ctk_w, text="")
        ws = self.dual_vision.get_wrist_state()
        self.wrist_state_lbl.configure(text=f"Wrist: [cx:{ws[0]:.2f}, cy:{ws[1]:.2f}, det:{int(ws[5])}]")

        # تحديث جدول التبويب الثاني (مواتير أو إنكودرز ESP32 مع حالة المغناطيس بالعربية)
        sel_name = self.tel_arm_var.get()
        target_arm = next((a for a in (self.leader_arms + self.follower_arms) if a.name == sel_name), None)
        if target_arm and target_arm.arm_type == "Leader" and target_arm.source_mode == "ESP32 Encoder" and target_arm.esp32_driver:
            for i, m in enumerate(self.motor_ids):
                lbl_ar, col_hex, st_b, agc_v, raw_a = target_arm.esp32_driver.get_magnet_health(m)
                pos_12 = target_arm.positions.get(m, 2048)
                row = self.tel_rows[i]
                row["stat"].configure(text="ONLINE" if raw_a >= 0 else "OFFLINE", text_color="#34d399" if raw_a >= 0 else "#ef4444")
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
                    row["stat"].configure(text="ONLINE", text_color="#34d399")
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
        self.stop_requested = True
        self.emergency_stop()
        self.dual_vision.stop()
        for arm in (self.leader_arms + self.follower_arms):
            if arm.bus:
                arm.bus.close()
            if arm.esp32_driver:
                arm.esp32_driver.close()
        self.destroy()


if __name__ == "__main__":
    app = RoboIStudioV6()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
