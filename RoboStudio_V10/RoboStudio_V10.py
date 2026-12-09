"""
RoboStudio V10 — Embodied AI Dual-Arm Studio, Live Telemetry Graphs & Video Suite.

Key V10 Upgrades over V9:
  1. Zero-lag event loop: active-tab-only redraws + throttled repaint + non-blocking Connect.
  2. Universal smooth mouse-wheel scrolling + multi-monitor DPI/resize reflow guard.
  3. Cohesive 2-3 color industrial palette with instant Dark / Light Mode toggle.
  4. Full live Trilingual UI switcher (English EN | Russian RU | Arabic AR).
  5. Real-time zero-lag oscilloscope graphs (Position, Torque/Load %, Voltage V, Current mA)
     plus Pop-Out Live Monitor window for single-arm telemetry observation and CSV export.
  6. Dedicated External B-Roll Video Recorder tab (e.g. Digma DiCam 880 on CAM 3) with custom
     save folder picker, live preview, manual REC/STOP, and Auto-Record sync with LeRobot.
  7. Built-in Live Rerun Monitor (--display_data=true) and Conference Lighting Augmentation
     (PlanckianJitter 3000K-15000K + GammaCorrection + ColorJitter + RandomShadow) enabled.
  8. Clean conference workspace: ZERO old calibration files imported from V9.
"""

from __future__ import annotations

import json
import os
import platform
import subprocess
import threading
import time
from pathlib import Path
from tkinter import filedialog, messagebox
from typing import Any, Dict, List, Optional

import customtkinter as ctk
import serial.tools.list_ports
from PIL import Image

from core.dataset_verifier import verify_dataset
from core.feetech_bus import FeetechBus
from core.i18n import I18NManager
from core.lerobot_runner import LeRobotRunner
from core.pi_control_tab import PiControlPanel
from core.posing_tab import PosingRecordingPanel
from core.scroll_utils import ScrollAndLayoutGuard
from core.servo_programmer import program_servo_id, scan_servos
from core.sources import ESP32EncoderLeader
from core.telemetry_graphs import TelemetryGraphsPanel, TelemetryHistory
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
    INPUT_BG_DARK,
    INPUT_BG_LIGHT,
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
from core.video_recorder import VideoRecorderPanel

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("dark-blue")


def get_available_ports() -> List[str]:
    ports = [p.device for p in serial.tools.list_ports.comports()]
    return ports if ports else ["No Ports"]


class ArmSlotData:
    def __init__(self, arm_id: int, arm_type: str, port: str, source_mode: str = "Feetech Servo"):
        self.arm_id = arm_id
        self.arm_type = arm_type  # 'Leader' or 'Follower'
        self.source_mode = source_mode  # 'Feetech Servo' or 'ESP32 Encoder'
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
        if arm_type == "Leader":
            self.directions = {1: 1, 2: -1, 3: -1, 4: -1, 5: 1, 6: -1}
        else:
            self.directions = {i: 1 for i in range(1, 7)}
        self.joint_scales = {i: 1.0 for i in range(1, 7)}
        self.joint_speeds = {i: 1000 for i in range(1, 7)}
        self.filtered_targets = {i: 2048.0 for i in range(1, 7)}
        self.last_sent_targets = {i: 2048 for i in range(1, 7)}
        self.mapped_targets = {i: 2048 for i in range(1, 7)}


class RoboStudioV10(ctk.CTk):
    # Internal stable tab keys (so tab switching never breaks across EN/RU/AR)
    TAB_KEYS = (
        "tab_arms",
        "tab_telemetry",
        "tab_video",
        "tab_lerobot",
        "tab_pi",
        "tab_posing",
        "tab_programmer",
        "tab_esp32",
    )

    def __init__(self):
        super().__init__()
        self.root_dir = Path(__file__).resolve().parent
        self.lerobot_runner = LeRobotRunner(root_dir=self.root_dir)
        self.lerobot_profile_path = self.root_dir / "config" / "lerobot_profile.json"

        self.motor_ids = list(range(1, 7))
        self.detected_ports = get_available_ports()
        if "COM41" not in self.detected_ports:
            self.detected_ports.insert(0, "COM41")

        # Load profile first so language & appearance mode apply immediately
        self.lerobot_profile = self._load_lerobot_profile()
        init_lang = str(self.lerobot_profile.get("language", "en")).lower()
        init_mode = str(self.lerobot_profile.get("appearance_mode", "Dark"))
        if init_mode not in ("Dark", "Light"):
            init_mode = "Dark"
        ctk.set_appearance_mode(init_mode)

        self.i18n = I18NManager(initial_lang=init_lang)
        self.title(self.i18n.t("app_title"))

        # Multi-monitor safe geometry (NO ctk.set_widget_scaling corruption across displays!)
        sw = max(960, self.winfo_screenwidth())
        sh = max(640, self.winfo_screenheight())
        win_w = min(1480, max(960, int(sw * 0.92)))
        win_h = min(920, max(640, int(sh * 0.88)))
        pos_x = max(0, (sw - win_w) // 2)
        pos_y = max(0, (sh - win_h) // 2)
        self.geometry(f"{win_w}x{win_h}+{pos_x}+{pos_y}")
        self.minsize(900, 580)
        self.configure(fg_color=BG_MAIN)

        # Smooth universal mouse-wheel scrolling + multi-monitor reflow guard
        self.scroll_guard = ScrollAndLayoutGuard(self)

        # Dynamic Arm Slots (Default: ESP32 Leader on COM41 + Follower on COM43)
        p_leader = "COM41"
        p_foll = "COM43" if "COM43" in self.detected_ports else (
            "COM42" if "COM42" in self.detected_ports else self.detected_ports[-1]
        )
        self.leader_arms: List[ArmSlotData] = [
            ArmSlotData(arm_id=1, arm_type="Leader", port=p_leader, source_mode="ESP32 Encoder")
        ]
        self.follower_arms: List[ArmSlotData] = [
            ArmSlotData(arm_id=1, arm_type="Follower", port=p_foll)
        ]

        self.is_connected = False
        self._connecting = False
        self.teleop_active = False
        self.manual_control_active = False
        self._manual_syncing = False
        self._manual_last_send: Dict[int, float] = {}
        self.stop_requested = False
        self.loop_hz = 0.0
        self.teleop_response_mode = "Zero-Lag (Direct)"
        self._calib_check_win = None
        self._calib_check_running = False
        self._graph_popout_win = None
        self._graph_popout_panel: Optional[TelemetryGraphsPanel] = None

        self.selected_target_arm: ArmSlotData = self.follower_arms[0]
        self.telemetry_history = TelemetryHistory(max_points=180)
        self._last_hist_push = 0.0

        self._available_models_map: Dict[str, str] = {}
        self._lr_cam_lock = threading.Lock()
        self._lr_cam_images: Dict[str, Any] = {}
        self._lr_blank_cam_img = ctk.CTkImage(
            light_image=Image.new("RGB", (210, 120), color=INPUT_BG_LIGHT),
            dark_image=Image.new("RGB", (210, 120), color=INPUT_BG_DARK),
            size=(210, 120),
        )

        # Custom tab router (fast instant switching + full trilingual labels!)
        self._tab_buttons: Dict[str, ctk.CTkButton] = {}
        self._tab_frames: Dict[str, ctk.CTkFrame] = {}
        self._active_tab_key: str = "tab_arms"

        self._build_top_bar()
        self._build_main_layout()
        # Only load local V10 calibration if user saves a NEW one inside RoboStudio_V10
        self._load_calibration_json()
        self.lerobot_runner.set_log_callback(self._lr_log)
        self.i18n.subscribe(self._on_language_updated)
        self._select_tab("tab_arms")
        self._start_engine_threads()

    # =========================================================
    # Top Control Bar (Brand, Status, EN/RU/AR, Dark/Light, HW)
    # =========================================================
    def _build_top_bar(self):
        top_bar = ctk.CTkFrame(
            self, corner_radius=10, fg_color=CARD_BG, border_width=1, border_color=BORDER_COLOR
        )
        top_bar.pack(fill="x", padx=14, pady=(10, 6))

        # Left: Brand
        title_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        title_box.pack(side="left", padx=(14, 10), pady=8)

        ctk.CTkLabel(
            title_box,
            text="ROBOSTUDIO V10",
            font=ctk.CTkFont(family="Segoe UI", size=18, weight="bold"),
            text_color=ACCENT_BLUE,
        ).pack(anchor="w")

        self.brand_sub_lbl = ctk.CTkLabel(
            title_box,
            text=self.i18n.t("brand_sub"),
            font=ctk.CTkFont(family="Segoe UI", size=11),
            text_color=TEXT_MUTED,
        )
        self.brand_sub_lbl.pack(anchor="w")
        self.i18n.bind(self.brand_sub_lbl, "brand_sub")

        # Middle: Live Hardware Status Pill
        self.status_lbl = ctk.CTkLabel(
            top_bar,
            text=self.i18n.t("status_idle"),
            font=ctk.CTkFont(family="Consolas", size=12),
            text_color=TEXT_MUTED,
        )
        self.status_lbl.pack(side="left", expand=True, padx=8)

        # Right: Controls Cluster
        right_box = ctk.CTkFrame(top_bar, fg_color="transparent")
        right_box.pack(side="right", padx=(6, 12), pady=8)

        # Language Switcher (EN | RU | AR)
        self.lang_seg = ctk.CTkSegmentedButton(
            right_box,
            values=["EN", "RU", "AR"],
            width=112,
            height=30,
            fg_color=TAB_SEG_BG,
            selected_color=ACCENT_BLUE,
            selected_hover_color=HOVER_BLUE,
            unselected_color=BTN_NEUTRAL,
            unselected_hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            command=self._on_lang_selected,
        )
        self.lang_seg.set(self.i18n.lang.upper())
        self.lang_seg.pack(side="left", padx=(0, 6))

        # Theme Switcher (Dark | Light)
        self.theme_seg = ctk.CTkSegmentedButton(
            right_box,
            values=["Dark", "Light"],
            width=96,
            height=30,
            fg_color=TAB_SEG_BG,
            selected_color=ACCENT_BLUE,
            selected_hover_color=HOVER_BLUE,
            unselected_color=BTN_NEUTRAL,
            unselected_hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"),
            command=self._on_theme_selected,
        )
        self.theme_seg.set(ctk.get_appearance_mode())
        self.theme_seg.pack(side="left", padx=(0, 8))

        self.teleop_mode_combo = ctk.CTkComboBox(
            right_box,
            values=["Zero-Lag (Direct)", "Fast (Light 1€)", "Smooth (EMA)"],
            width=140,
            height=30,
            command=self._on_teleop_response_mode_changed,
        )
        self.teleop_mode_combo.set(self.teleop_response_mode)
        self.teleop_mode_combo.pack(side="left", padx=4)

        self.top_connect_btn = ctk.CTkButton(
            right_box,
            text=self.i18n.t("btn_connect"),
            fg_color=ACCENT_BLUE,
            hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"),
            width=120,
            height=32,
            command=self.toggle_connect_all,
        )
        self.top_connect_btn.pack(side="left", padx=4)

        self.top_teleop_btn = ctk.CTkButton(
            right_box,
            text=self.i18n.t("btn_teleop_start"),
            fg_color=ACCENT_GREEN,
            hover_color=HOVER_GREEN,
            state="disabled",
            font=ctk.CTkFont(size=12, weight="bold"),
            width=126,
            height=32,
            command=self.toggle_teleop,
        )
        self.top_teleop_btn.pack(side="left", padx=4)

        self.estop_btn = ctk.CTkButton(
            right_box,
            text=self.i18n.t("btn_estop"),
            fg_color=ACCENT_RED,
            hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"),
            width=102,
            height=32,
            command=self.emergency_stop,
        )
        self.estop_btn.pack(side="left", padx=(4, 0))
        self.i18n.bind(self.estop_btn, "btn_estop")

    def _on_lang_selected(self, choice: str):
        code = choice.strip().lower()
        self.lerobot_profile["language"] = code
        self.i18n.set_language(code)
        self._persist_profile_quiet()

    def _on_language_updated(self, lang: str):
        self.title(self.i18n.t("app_title"))
        for key, btn in self._tab_buttons.items():
            btn.configure(text=self.i18n.t(key))
        self.top_connect_btn.configure(
            text=self.i18n.t("btn_disconnect" if self.is_connected else "btn_connect")
        )
        self.top_teleop_btn.configure(
            text=self.i18n.t("btn_teleop_stop" if self.teleop_active else "btn_teleop_start")
        )
        if not self.is_connected:
            self.status_lbl.configure(text=self.i18n.t("status_idle"))
        if hasattr(self, "graphs_panel"):
            self.graphs_panel.apply_language()
        if self._graph_popout_panel is not None:
            try:
                self._graph_popout_panel.apply_language()
            except Exception:
                pass
        if hasattr(self, "video_panel"):
            self.video_panel.apply_language()
        if hasattr(self, "manual_ctrl_btn"):
            self.manual_ctrl_btn.configure(
                text=self.i18n.t("btn_manual_disable" if self.manual_control_active else "btn_manual_enable")
            )
        if hasattr(self, "manual_hint_lbl"):
            self.manual_hint_lbl.configure(
                text=self.i18n.t("manual_hint_on" if self.manual_control_active else "manual_hint_off")
            )

    def _on_theme_selected(self, mode: str):
        ctk.set_appearance_mode(mode)
        self.lerobot_profile["appearance_mode"] = mode
        if hasattr(self, "graphs_panel"):
            self.graphs_panel.apply_theme(mode)
        if self._graph_popout_panel is not None:
            try:
                self._graph_popout_panel.apply_theme(mode)
            except Exception:
                pass
        self._persist_profile_quiet()

    def _persist_profile_quiet(self):
        try:
            self.lerobot_profile_path.parent.mkdir(parents=True, exist_ok=True)
            self.lerobot_profile_path.write_text(json.dumps(self.lerobot_profile, indent=2), encoding="utf-8")
        except Exception:
            pass

    # =========================================================
    # Fast Custom Tab Navigation Bar (Instant Switching + i18n)
    # =========================================================
    def _build_main_layout(self):
        nav_bar = ctk.CTkFrame(
            self, fg_color=TAB_SEG_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        nav_bar.pack(fill="x", padx=14, pady=(0, 6))

        for key in self.TAB_KEYS:
            btn = ctk.CTkButton(
                nav_bar,
                text=self.i18n.t(key),
                height=32,
                corner_radius=6,
                fg_color=TAB_UNSEL_BG,
                hover_color=TAB_UNSEL_HOVER,
                text_color=TEXT_PRIMARY,
                font=ctk.CTkFont(family="Segoe UI", size=12, weight="bold"),
                command=lambda k=key: self._select_tab(k),
            )
            btn.pack(side="left", fill="x", expand=True, padx=3, pady=4)
            self._tab_buttons[key] = btn

        self.tab_stage = ctk.CTkFrame(
            self, fg_color=CARD_BG, corner_radius=10, border_width=1, border_color=BORDER_COLOR
        )
        self.tab_stage.pack(fill="both", expand=True, padx=14, pady=(0, 10))
        self.tab_stage.grid_rowconfigure(0, weight=1)
        self.tab_stage.grid_columnconfigure(0, weight=1)

        for key in self.TAB_KEYS:
            frame = ctk.CTkFrame(self.tab_stage, fg_color="transparent")
            frame.grid(row=0, column=0, sticky="nsew")
            self._tab_frames[key] = frame

        self.tab_arms = self._tab_frames["tab_arms"]
        self.tab_telemetry = self._tab_frames["tab_telemetry"]
        self.tab_video = self._tab_frames["tab_video"]
        self.tab_lerobot = self._tab_frames["tab_lerobot"]
        self.tab_pi = self._tab_frames["tab_pi"]
        self.tab_posing = self._tab_frames["tab_posing"]
        self.tab_programmer = self._tab_frames["tab_programmer"]
        self.tab_esp32_fw = self._tab_frames["tab_esp32"]

        self._build_arms_management_tab()
        self._build_telemetry_tab()
        self._build_video_recorder_tab()
        self._build_lerobot_tab()
        self._build_pi_control_tab()
        self._build_posing_tab()
        self._build_programmer_tab()
        self._build_esp32_firmware_tab()

    def _select_tab(self, key: str):
        if key not in self._tab_frames:
            return
        self._active_tab_key = key
        for k, btn in self._tab_buttons.items():
            if k == key:
                btn.configure(fg_color=TAB_SEL_BG, hover_color=TAB_SEL_HOVER, text_color="#FFFFFF")
            else:
                btn.configure(fg_color=TAB_UNSEL_BG, hover_color=TAB_UNSEL_HOVER, text_color=TEXT_PRIMARY)
        self._tab_frames[key].tkraise()
        # Reflow scroll canvases on tab raise so widgets never look clipped
        self.after(30, self.scroll_guard.reflow_all)
        if key == "tab_arms":
            self._sync_arm_detail_controls_once()
        elif key == "tab_telemetry":
            self.graphs_panel.redraw()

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

    def _build_video_recorder_tab(self):
        scroll = self.scroll_guard.register(ctk.CTkScrollableFrame(self.tab_video, fg_color="transparent"))
        scroll.pack(fill="both", expand=True, padx=4, pady=4)
        self.video_panel = VideoRecorderPanel(
            scroll,
            root_dir=self.root_dir,
            i18n=self.i18n,
            initial_cam=int(self.lerobot_profile.get("broll_cam_index", 3)),
            initial_dir=str(self.lerobot_profile.get("broll_save_dir", "")),
            initial_auto=bool(self.lerobot_profile.get("broll_auto_record", True)),
            on_profile_changed=self._sync_video_profile,
            status_callback=lambda msg, col=TEXT_MUTED: self.status_lbl.configure(text=msg, text_color=col),
        )
        self.video_panel.pack(fill="both", expand=True)

    def _sync_video_profile(self):
        if not hasattr(self, "video_panel"):
            return
        try:
            self.lerobot_profile["broll_cam_index"] = int(self.video_panel.cam_var.get())
        except ValueError:
            pass
        self.lerobot_profile["broll_save_dir"] = self.video_panel.save_dir_var.get().strip()
        self.lerobot_profile["broll_auto_record"] = bool(self.video_panel.auto_record_var.get())
        self._persist_profile_quiet()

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
                    self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_start"), fg_color=ACCENT_GREEN)
                arm.is_connected = False
                arm.torque_enabled = False
                bus, arm.bus = arm.bus, None
                esp, arm.esp32_driver = arm.esp32_driver, None
                if bus:
                    try:
                        bus.set_torque_all(self.motor_ids, enable=False)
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
                self.top_connect_btn.configure(text=self.i18n.t("btn_connect"), fg_color=ACCENT_BLUE)
                self.top_teleop_btn.configure(state="disabled")
            self._refresh_arm_cards()
            self._sync_arm_detail_controls_once()
            time.sleep(0.2)

    # =========================================================
    # TAB 1: Arms & Calibration (Responsive Grid + Scrollable)
    # =========================================================
    def _build_arms_management_tab(self):
        container = ctk.CTkFrame(self.tab_arms, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=6, pady=6)
        container.grid_columnconfigure(0, weight=0, minsize=340)
        container.grid_columnconfigure(1, weight=1)
        container.grid_rowconfigure(0, weight=1)

        # Left Panel: Active Arms
        left_panel = ctk.CTkFrame(
            container, width=360, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        left_panel.grid_propagate(False)

        hdr = ctk.CTkFrame(left_panel, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(10, 6))

        lbl_active = ctk.CTkLabel(
            hdr, text=self.i18n.t("arms_active_list"),
            font=ctk.CTkFont(family="Segoe UI", size=14, weight="bold"), text_color=TEXT_PRIMARY
        )
        lbl_active.pack(side="left")
        self.i18n.bind(lbl_active, "arms_active_list")

        btn_ref = ctk.CTkButton(
            hdr, text=self.i18n.t("btn_refresh_ports"), width=110, height=26,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY,
            font=ctk.CTkFont(size=11), command=self._refresh_ports
        )
        btn_ref.pack(side="right")
        self.i18n.bind(btn_ref, "btn_refresh_ports")

        add_bar = ctk.CTkFrame(left_panel, fg_color="transparent")
        add_bar.pack(fill="x", padx=12, pady=(2, 8))

        btn_add_l = ctk.CTkButton(
            add_bar, text=self.i18n.t("btn_add_leader"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=12), height=30, command=self.add_leader_arm
        )
        btn_add_l.pack(side="left", padx=(0, 4), expand=True, fill="x")
        self.i18n.bind(btn_add_l, "btn_add_leader")

        btn_add_f = ctk.CTkButton(
            add_bar, text=self.i18n.t("btn_add_follower"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=12), height=30, command=self.add_follower_arm
        )
        btn_add_f.pack(side="right", padx=(4, 0), expand=True, fill="x")
        self.i18n.bind(btn_add_f, "btn_add_follower")

        self.arms_scroll_frame = self.scroll_guard.register(
            ctk.CTkScrollableFrame(left_panel, fg_color="transparent")
        )
        self.arms_scroll_frame.pack(fill="both", expand=True, padx=6, pady=4)
        self._refresh_arm_cards()

        # Right Panel: Selected Arm Calibration & Speeds
        right_panel = self.scroll_guard.register(
            ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        )
        right_panel.grid(row=0, column=1, sticky="nsew", padx=(4, 0))

        det_hdr = ctk.CTkFrame(right_panel, fg_color="transparent")
        det_hdr.pack(fill="x", padx=12, pady=(10, 6))

        self.selected_arm_title = ctk.CTkLabel(
            det_hdr,
            text=f"{self.selected_target_arm.name} ({self.selected_target_arm.port})",
            font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"),
            text_color=STATUS_INFO,
        )
        self.selected_arm_title.pack(side="left")

        btn_pop = ctk.CTkButton(
            det_hdr, text=self.i18n.t("btn_open_live_graphs"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=11, weight="bold"), width=135, height=30, command=self._open_popout_graphs
        )
        btn_pop.pack(side="right", padx=3)
        self.i18n.bind(btn_pop, "btn_open_live_graphs")

        self.arm_save_calib_btn = ctk.CTkButton(
            det_hdr, text=self.i18n.t("btn_save_calib"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11, weight="bold"), width=98, height=30,
            command=self._save_calibration_json
        )
        self.arm_save_calib_btn.pack(side="right", padx=3)
        self.i18n.bind(self.arm_save_calib_btn, "btn_save_calib")

        self.arm_calib_btn = ctk.CTkButton(
            det_hdr, text=self.i18n.t("btn_zero_calib"), fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=11, weight="bold"), width=128, height=30, command=self.calibrate_selected_arm
        )
        self.arm_calib_btn.pack(side="right", padx=3)
        self.i18n.bind(self.arm_calib_btn, "btn_zero_calib")

        self.arm_torque_btn = ctk.CTkButton(
            det_hdr, text=self.i18n.t("btn_torque_on"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11, weight="bold"), width=112, height=30,
            command=self.toggle_selected_arm_torque
        )
        self.arm_torque_btn.pack(side="right", padx=3)

        # EEPROM Limits Bar
        lim_bar = ctk.CTkFrame(right_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        lim_bar.pack(fill="x", padx=12, pady=(2, 6))

        lbl_lim = ctk.CTkLabel(lim_bar, text=self.i18n.t("eeprom_limits_lbl"), font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED)
        lbl_lim.pack(side="left", padx=10, pady=6)
        self.i18n.bind(lbl_lim, "eeprom_limits_lbl")

        self.arm_scan_btn = ctk.CTkButton(
            lim_bar, text=self.i18n.t("btn_scan_minmax"), fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=12, weight="bold"), width=175, height=28, command=self.toggle_minmax_scan
        )
        self.arm_scan_btn.pack(side="left", padx=6, pady=6)
        self.i18n.bind(self.arm_scan_btn, "btn_scan_minmax")

        btn_unlock = ctk.CTkButton(
            lim_bar, text=self.i18n.t("btn_unlock_limits"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=12), width=165, height=28,
            command=self.unlock_follower_eeprom_limits
        )
        btn_unlock.pack(side="left", padx=6, pady=6)
        self.i18n.bind(btn_unlock, "btn_unlock_limits")

        # Direct Zero-Jump Manual Slider Control Bar (No Leader Arm Needed!)
        manual_bar = ctk.CTkFrame(right_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=ACCENT_BLUE)
        manual_bar.pack(fill="x", padx=12, pady=(0, 6))

        self.manual_ctrl_btn = ctk.CTkButton(
            manual_bar, text=self.i18n.t("btn_manual_enable"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"), width=265, height=30,
            command=self.toggle_manual_slider_control
        )
        self.manual_ctrl_btn.pack(side="left", padx=10, pady=6)

        self.manual_hint_lbl = ctk.CTkLabel(
            manual_bar, text=self.i18n.t("manual_hint_off"),
            font=ctk.CTkFont(size=11), text_color=TEXT_MUTED
        )
        self.manual_hint_lbl.pack(side="left", padx=6, pady=6)

        # Joint Table
        joints_frame = ctk.CTkFrame(right_panel, fg_color=CARD_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
        joints_frame.pack(fill="both", expand=True, padx=12, pady=6)

        j_hdr = ctk.CTkFrame(joints_frame, fg_color=CARD_HEADER, height=32)
        j_hdr.pack(fill="x", padx=6, pady=(6, 4))
        cols = [
            ("Joint", 55), ("Pos (12-bit)", 100), ("Indicator", 115),
            ("Target / Health", 160), ("Scale", 132), ("Speed", 120), ("Dir", 72),
        ]
        for t, w in cols:
            ctk.CTkLabel(j_hdr, text=t, width=w, font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=2)

        self.joint_detail_rows = []
        for j in range(1, 7):
            j_card = ctk.CTkFrame(joints_frame, fg_color=CARD_HEADER, corner_radius=6)
            j_card.pack(fill="x", padx=6, pady=3)

            r = ctk.CTkFrame(j_card, fg_color="transparent", height=34)
            r.pack(fill="x", padx=4, pady=(4, 2))

            ctk.CTkLabel(r, text=f"J{j}", width=55, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY).pack(side="left", padx=2)
            pos_lbl = ctk.CTkLabel(r, text="2048", width=100, font=ctk.CTkFont(family="Consolas", size=12))
            pos_lbl.pack(side="left", padx=2)
            bar = ctk.CTkProgressBar(r, width=115, progress_color=ACCENT_BLUE)
            bar.set(0.5)
            bar.pack(side="left", padx=2)
            off_lbl = ctk.CTkLabel(r, text="T: 2048", width=160, font=ctk.CTkFont(family="Segoe UI", size=11, weight="bold"), text_color=TEXT_PRIMARY)
            off_lbl.pack(side="left", padx=2)

            scale_slider = ctk.CTkSlider(
                r, from_=0.25, to=1.50, number_of_steps=25, width=86,
                button_color=ACCENT_BLUE, progress_color=ACCENT_BLUE,
                command=lambda val, jid=j: self._on_joint_scale_change(jid, val)
            )
            scale_slider.set(1.0)
            scale_slider.pack(side="left", padx=2)
            scale_lbl = ctk.CTkLabel(r, text="1.00x", width=42, font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED)
            scale_lbl.pack(side="left", padx=1)

            spd_slider = ctk.CTkSlider(
                r, from_=200, to=3000, number_of_steps=28, width=78,
                button_color=ACCENT_BLUE, progress_color=ACCENT_BLUE,
                command=lambda val, jid=j: self._on_joint_speed_change(jid, val)
            )
            spd_slider.set(1000)
            spd_slider.pack(side="left", padx=2)
            spd_val_lbl = ctk.CTkLabel(r, text="1000", width=38, font=ctk.CTkFont(family="Consolas", size=11))
            spd_val_lbl.pack(side="left", padx=1)

            dir_btn = ctk.CTkButton(
                r, text="+1", width=66, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
                text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11, weight="bold"),
                command=lambda jid=j: self._toggle_joint_dir(jid)
            )
            dir_btn.pack(side="left", padx=2)

            # Direct Manual Control Slider Row (Zero-Jump, works solo without Leader arm!)
            m_row = ctk.CTkFrame(j_card, fg_color="transparent", height=28)
            m_row.pack(fill="x", padx=6, pady=(0, 5))

            ctk.CTkLabel(m_row, text=f"Manual J{j}:", width=72, anchor="w", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=(2, 4))

            btn_minus = ctk.CTkButton(
                m_row, text="-25", width=42, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
                text_color=TEXT_PRIMARY, font=ctk.CTkFont(family="Consolas", size=11, weight="bold"),
                state="disabled", command=lambda jid=j: self._nudge_manual_joint(jid, -25)
            )
            btn_minus.pack(side="left", padx=2)

            manual_slider = ctk.CTkSlider(
                m_row, from_=0, to=4095, number_of_steps=4095,
                button_color=ACCENT_GREEN, progress_color=ACCENT_BLUE,
                state="disabled", command=lambda val, jid=j: self._on_manual_joint_slider(jid, val)
            )
            manual_slider.set(2048)
            manual_slider.pack(side="left", fill="x", expand=True, padx=6)

            btn_plus = ctk.CTkButton(
                m_row, text="+25", width=42, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
                text_color=TEXT_PRIMARY, font=ctk.CTkFont(family="Consolas", size=11, weight="bold"),
                state="disabled", command=lambda jid=j: self._nudge_manual_joint(jid, +25)
            )
            btn_plus.pack(side="left", padx=2)

            manual_val_lbl = ctk.CTkLabel(
                m_row, text="2048 (180.0°)", width=108, font=ctk.CTkFont(family="Consolas", size=11, weight="bold"),
                text_color=TEXT_MUTED
            )
            manual_val_lbl.pack(side="left", padx=(6, 2))

            self.joint_detail_rows.append({
                "pos_lbl": pos_lbl, "bar": bar, "off_lbl": off_lbl,
                "scale_slider": scale_slider, "scale_lbl": scale_lbl,
                "slider": spd_slider, "spd_lbl": spd_val_lbl, "dir_btn": dir_btn,
                "manual_row": m_row, "manual_slider": manual_slider,
                "manual_minus": btn_minus, "manual_plus": btn_plus, "manual_val": manual_val_lbl,
            })

    def _refresh_arm_cards(self):
        for widget in self.arms_scroll_frame.winfo_children():
            widget.destroy()

        all_arms = self.leader_arms + self.follower_arms
        for arm in all_arms:
            is_sel = (arm is self.selected_target_arm)
            card = ctk.CTkFrame(
                self.arms_scroll_frame, fg_color=CARD_BG, corner_radius=8,
                border_width=2 if is_sel else 1,
                border_color=ACCENT_BLUE if is_sel else BORDER_COLOR,
            )
            card.pack(fill="x", padx=4, pady=5)

            top_r = ctk.CTkFrame(card, fg_color="transparent")
            top_r.pack(fill="x", padx=10, pady=(6, 2))

            is_leader = (arm.arm_type == "Leader")
            badge_col = ACCENT_BLUE if is_leader else ACCENT_GREEN
            ctk.CTkLabel(
                top_r, text=f" {arm.arm_type.upper()} ", fg_color=badge_col, corner_radius=4,
                font=ctk.CTkFont(size=10, weight="bold"), text_color="#FFFFFF"
            ).pack(side="left", padx=(0, 6))
            ctk.CTkLabel(top_r, text=arm.name, font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left")

            ctk.CTkButton(
                top_r, text="Select ⚙", width=76, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
                text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11),
                command=lambda a=arm: self._select_arm_to_configure(a)
            ).pack(side="right")

            bot_r = ctk.CTkFrame(card, fg_color="transparent")
            bot_r.pack(fill="x", padx=10, pady=(2, 6))

            ctk.CTkLabel(bot_r, text="Port:", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED).pack(side="left", padx=(0, 4))
            port_var = ctk.StringVar(value=arm.port)
            ctk.CTkComboBox(
                bot_r, values=self.detected_ports, variable=port_var, width=88, height=24,
                font=ctk.CTkFont(size=11), command=lambda p, a=arm: self._on_arm_port_change(a, p)
            ).pack(side="left", padx=3)

            if is_leader:
                mode_var = ctk.StringVar(value=arm.source_mode)
                ctk.CTkComboBox(
                    bot_r, values=["Feetech Servo", "ESP32 Encoder"], variable=mode_var,
                    width=116, height=24, font=ctk.CTkFont(size=11),
                    command=lambda m, a=arm: self._on_leader_mode_change(a, m)
                ).pack(side="left", padx=3)

            status_text = "ONLINE ●" if arm.is_connected else "OFFLINE ○"
            status_color = STATUS_OK if arm.is_connected else TEXT_MUTED
            ctk.CTkLabel(bot_r, text=status_text, font=ctk.CTkFont(family="Consolas", size=11, weight="bold"), text_color=status_color).pack(side="right", padx=4)

            if len(all_arms) > 2 and ((is_leader and len(self.leader_arms) > 1) or (not is_leader and len(self.follower_arms) > 1)):
                ctk.CTkButton(
                    bot_r, text="✕", width=24, height=24, fg_color="transparent",
                    hover_color=HOVER_RED, text_color=STATUS_ERR,
                    command=lambda a=arm: self._remove_arm(a)
                ).pack(side="right", padx=2)

    def _on_leader_mode_change(self, arm: ArmSlotData, mode: str):
        arm.source_mode = mode

    def _select_arm_to_configure(self, arm: ArmSlotData):
        if self.manual_control_active and arm is not self.selected_target_arm:
            self._set_manual_control_state(False)
        self.selected_target_arm = arm
        mode_hint = f" [{arm.source_mode}]" if arm.arm_type == "Leader" else ""
        self.selected_arm_title.configure(text=f"{arm.name} ({arm.port}){mode_hint}")
        self._refresh_arm_cards()
        self._sync_arm_detail_controls_once()

    def _sync_arm_detail_controls_once(self):
        """Sync sliders/buttons ONLY when arm selection or user action changes (never inside 50ms loop!)."""
        arm = self.selected_target_arm
        if not arm:
            return
        if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder":
            self.arm_torque_btn.configure(text="ESP32 (No Torque)", fg_color=BTN_NEUTRAL, text_color=TEXT_MUTED)
        elif arm.torque_enabled:
            self.arm_torque_btn.configure(text=self.i18n.t("btn_torque_off"), fg_color=ACCENT_GREEN, text_color="#FFFFFF")
        else:
            self.arm_torque_btn.configure(text=self.i18n.t("btn_torque_on"), fg_color=BTN_NEUTRAL, text_color=TEXT_PRIMARY)

        for j in range(1, 7):
            row = self.joint_detail_rows[j - 1]
            sc = arm.joint_scales.get(j, 1.0)
            row["scale_slider"].set(sc)
            row["scale_lbl"].configure(text=f"{sc:.2f}x")
            spd = max(200, min(3000, arm.joint_speeds.get(j, 1000)))
            row["slider"].set(spd)
            row["spd_lbl"].configure(text=str(spd))
            d = arm.directions.get(j, 1)
            row["dir_btn"].configure(
                text="+1" if d == 1 else "-1",
                fg_color=BTN_NEUTRAL if d == 1 else ACCENT_BLUE,
                text_color=TEXT_PRIMARY if d == 1 else "#FFFFFF",
            )
            # Show manual slider controls for motor arms (Follower / Servo Leader), hide for ESP32 Encoder
            is_servo_arm = not (arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder")
            m_state = "normal" if (self.manual_control_active and is_servo_arm and arm.is_connected) else "disabled"
            row["manual_slider"].configure(state=m_state)
            row["manual_minus"].configure(state=m_state)
            row["manual_plus"].configure(state=m_state)
            if not self.manual_control_active:
                self._manual_syncing = True
                cur_p = max(0, min(4095, int(arm.positions.get(j, 2048))))
                row["manual_slider"].set(cur_p)
                row["manual_val"].configure(text=f"{cur_p:4d} ({cur_p * 360.0 / 4095.0:5.1f}°)", text_color=TEXT_MUTED)
                self._manual_syncing = False
        self._update_joint_live_readings_only()

    def _set_manual_control_state(self, active: bool):
        self.manual_control_active = active
        if hasattr(self, "manual_ctrl_btn"):
            self.manual_ctrl_btn.configure(
                text=self.i18n.t("btn_manual_disable" if active else "btn_manual_enable"),
                fg_color=ACCENT_RED if active else ACCENT_BLUE,
                hover_color=HOVER_RED if active else HOVER_BLUE,
            )
        if hasattr(self, "manual_hint_lbl"):
            self.manual_hint_lbl.configure(
                text=self.i18n.t("manual_hint_on" if active else "manual_hint_off"),
                text_color=STATUS_OK if active else TEXT_MUTED,
            )
        m_state = "normal" if active else "disabled"
        for row in self.joint_detail_rows:
            row["manual_slider"].configure(state=m_state)
            row["manual_minus"].configure(state=m_state)
            row["manual_plus"].configure(state=m_state)
            row["manual_val"].configure(text_color=STATUS_INFO if active else TEXT_MUTED)

    def toggle_manual_slider_control(self):
        """
        Zero-Jump Direct Motor Slider Control:
        1. Reads live Present_Position of all 6 motors BEFORE enabling torque.
        2. Locks every slider silently to the exact current position.
        3. Writes Goal_Position = current_position BEFORE Torque ON -> 0 mm jump!
        4. Moves ONLY when the user drags a slider or taps -25 / +25.
        """
        if not self.manual_control_active:
            arm = self.selected_target_arm
            if not arm or (arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder"):
                arm = self.follower_arms[0] if self.follower_arms else None
                if arm:
                    self._select_arm_to_configure(arm)
            if not arm or not arm.is_connected or not arm.bus or not arm.bus.is_open:
                self.status_lbl.configure(text="⚠️ Connect Follower arm first to enable Manual Sliders!", text_color=STATUS_ERR)
                return

            # Stop Leader Teleop so Leader never fights manual sliders
            if self.teleop_active:
                self.teleop_active = False
                self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_start"), fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN)
                arm.bus.set_polling_paused(False)

            self._manual_syncing = True
            try:
                cur_positions: Dict[int, int] = {}
                for m in self.motor_ids:
                    p = arm.bus.read_position(m)
                    if p is None:
                        p = arm.bus.telemetry[m].position if arm.bus.telemetry[m].online else arm.positions.get(m, 2048)
                    p = max(0, min(4095, int(p)))
                    cur_positions[m] = p
                    arm.positions[m] = p
                    arm.mapped_targets[m] = p
                    arm.last_sent_targets[m] = p
                    arm.filtered_targets[m] = float(p)
                    row = self.joint_detail_rows[m - 1]
                    row["manual_slider"].set(p)
                    row["manual_val"].configure(text=f"{p:4d} ({p * 360.0 / 4095.0:5.1f}°)", text_color=STATUS_INFO)

                # Smooth safe profile + 35% gripper protection BEFORE enabling torque
                for m in self.motor_ids:
                    spd = max(300, min(1800, int(arm.joint_speeds.get(m, 800))))
                    arm.bus.set_profile(m, speed=spd, acc=60)
                arm.bus.set_torque_limit(6, 350)

                # CRITICAL ZERO-JUMP: write Goal_Position = current pose BEFORE Torque ON!
                arm.bus.sync_write_positions(cur_positions)
                arm.torque_enabled = True
                arm.bus.set_torque_all(self.motor_ids, enable=True)
            finally:
                self._manual_syncing = False

            self._set_manual_control_state(True)
            self.arm_torque_btn.configure(text=self.i18n.t("btn_torque_off"), fg_color=ACCENT_GREEN, text_color="#FFFFFF")
            self.status_lbl.configure(
                text=f"🎚 Manual Sliders ACTIVE on {arm.name} (locked to current pose — zero jump!)",
                text_color=STATUS_OK,
            )
        else:
            self._set_manual_control_state(False)
            self.status_lbl.configure(text="⏹ Manual Sliders disabled.", text_color=STATUS_INFO)

    def _send_manual_joint_target(self, jid: int, raw_val: float, force: bool = False):
        if self._manual_syncing or not self.manual_control_active:
            return
        arm = self.selected_target_arm
        if not arm or not arm.is_connected or not arm.bus or not arm.bus.is_open:
            return
        mn = max(0, arm.min_12bit.get(jid, 0))
        mx = min(4095, arm.max_12bit.get(jid, 4095))
        if mx <= mn + 20:
            mn, mx = 0, 4095
        tgt = max(mn, min(mx, int(round(raw_val))))
        row = self.joint_detail_rows[jid - 1]
        row["manual_val"].configure(text=f"{tgt:4d} ({tgt * 360.0 / 4095.0:5.1f}°)")

        now = time.perf_counter()
        if not force and (now - self._manual_last_send.get(jid, 0.0)) < 0.025:
            return
        self._manual_last_send[jid] = now
        arm.mapped_targets[jid] = tgt
        arm.last_sent_targets[jid] = tgt
        arm.filtered_targets[jid] = float(tgt)
        arm.bus.sync_write_positions({jid: tgt})

    def _on_manual_joint_slider(self, jid: int, val: float):
        self._send_manual_joint_target(jid, val, force=False)

    def _nudge_manual_joint(self, jid: int, delta: int):
        if not self.manual_control_active:
            return
        row = self.joint_detail_rows[jid - 1]
        cur = float(row["manual_slider"].get())
        nxt = max(0.0, min(4095.0, cur + delta))
        self._manual_syncing = True
        row["manual_slider"].set(nxt)
        self._manual_syncing = False
        self._send_manual_joint_target(jid, nxt, force=True)

    def _update_joint_live_readings_only(self):
        """Lightweight live update: ONLY text & bar for Tab 1 (no slider resets!)."""
        arm = self.selected_target_arm
        if not arm:
            return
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
                # While manual mode is OFF, keep slider indicator silently aligned to live pose
                if not self.manual_control_active:
                    self._manual_syncing = True
                    row["manual_slider"].set(max(0, min(4095, int(pos))))
                    row["manual_val"].configure(text=f"{pos:4d} ({pos * 360.0 / 4095.0:5.1f}°)")
                    self._manual_syncing = False

            if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder" and arm.esp32_driver:
                lbl_ar, col_hex, _, _, _ = arm.esp32_driver.get_magnet_health(j)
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
                text="+1" if new_d == 1 else "-1",
                fg_color=BTN_NEUTRAL if new_d == 1 else ACCENT_BLUE,
                text_color=TEXT_PRIMARY if new_d == 1 else "#FFFFFF",
            )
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
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="Connect Follower arm first to scan EEPROM limits!", text_color=STATUS_ERR)
            return

        if not arm.is_scanning_minmax:
            arm.torque_enabled = False
            arm.bus.set_torque_all(self.motor_ids, enable=False)
            arm.is_scanning_minmax = True
            for m in self.motor_ids:
                cur = arm.positions.get(m, 2048)
                arm.min_12bit[m] = cur
                arm.max_12bit[m] = cur
            self.arm_scan_btn.configure(text="⏹ Finish & Write EEPROM", fg_color=ACCENT_RED)
            self.status_lbl.configure(
                text=f"Scanning {arm.name}: move every joint through Min/Max then press Finish.",
                text_color=STATUS_WARN,
            )
        else:
            arm.is_scanning_minmax = False
            arm.has_minmax_calib = True
            self.arm_scan_btn.configure(text=self.i18n.t("btn_scan_minmax"), fg_color=ACCENT_AMBER)
            written = 0
            for m in self.motor_ids:
                mn = max(0, min(4095, arm.min_12bit[m]))
                mx = max(0, min(4095, arm.max_12bit[m]))
                if arm.bus.write_angle_limits(m, mn, mx):
                    written += 1
            self.status_lbl.configure(
                text=f"✓ Saved EEPROM Min/Max limits for {written}/6 servos on {arm.name}!", text_color=STATUS_OK
            )
            self._save_calibration_json()
        self._sync_arm_detail_controls_once()

    def unlock_follower_eeprom_limits(self):
        arm = self.selected_target_arm
        if arm.arm_type != "Follower":
            arm = self.follower_arms[0] if self.follower_arms else None
        if not arm or not arm.is_connected or not arm.bus:
            self.status_lbl.configure(text="Connect Follower arm first!", text_color=STATUS_ERR)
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
        self.status_lbl.configure(text=f"🔓 Unlocked full EEPROM limits (0..4095) for {ok_cnt}/6 servos!", text_color=STATUS_OK)
        self._sync_arm_detail_controls_once()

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
        path = self.root_dir / "calibration_12bit.json"
        try:
            path.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
            self.status_lbl.configure(text="💾 Saved V10 calibration_12bit.json", text_color=STATUS_OK)
        except Exception as e:
            self.status_lbl.configure(text=f"Calibration save error: {e}", text_color=STATUS_ERR)

    def _load_calibration_json(self):
        path = self.root_dir / "calibration_12bit.json"
        if not path.exists():
            return
        try:
            cfg = json.loads(path.read_text(encoding="utf-8"))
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
        ref_leader = self.leader_arms[0] if self.leader_arms else None
        if not ref_leader or not ref_leader.is_connected:
            self.status_lbl.configure(text="Connect Leader arm first to set Zero point!", text_color=STATUS_ERR)
            return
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
            text=f"🎯 Zero point calibrated across Leader + {calibrated_followers} Follower arm(s)!",
            text_color=STATUS_OK,
        )
        self._sync_arm_detail_controls_once()

    def toggle_selected_arm_torque(self):
        arm = self.selected_target_arm
        if not arm or not arm.bus or not arm.bus.is_open:
            return
        arm.torque_enabled = not arm.torque_enabled
        if arm.torque_enabled:
            # Zero-Jump Safety: write Goal_Position = live Present_Position BEFORE Torque ON!
            cur_pos = {}
            for m in self.motor_ids:
                p = arm.bus.read_position(m)
                if p is None:
                    p = arm.bus.telemetry[m].position if arm.bus.telemetry[m].online else arm.positions.get(m, 2048)
                p = max(0, min(4095, int(p)))
                cur_pos[m] = p
                arm.positions[m] = p
                arm.filtered_targets[m] = float(p)
                arm.last_sent_targets[m] = p
                arm.mapped_targets[m] = p
            arm.bus.sync_write_positions(cur_pos)
            arm.bus.set_torque_limit(6, 350)
        arm.bus.set_torque_all(self.motor_ids, enable=arm.torque_enabled)
        self._sync_arm_detail_controls_once()

    # =========================================================
    # TAB 2: Live Telemetry Table + 2x2 Real-Time Oscilloscope
    # =========================================================
    def _build_telemetry_tab(self):
        scroll = self.scroll_guard.register(ctk.CTkScrollableFrame(self.tab_telemetry, fg_color="transparent"))
        scroll.pack(fill="both", expand=True, padx=4, pady=4)

        top_ctrl = ctk.CTkFrame(scroll, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        top_ctrl.pack(fill="x", padx=6, pady=(4, 6))

        lbl_sel = ctk.CTkLabel(top_ctrl, text=self.i18n.t("tel_select_arm"), font=ctk.CTkFont(weight="bold"))
        lbl_sel.pack(side="left", padx=12, pady=8)
        self.i18n.bind(lbl_sel, "tel_select_arm")

        self.tel_arm_var = ctk.StringVar(value="Follower Arm 1")
        self.tel_arm_combo = ctk.CTkComboBox(
            top_ctrl, values=["Follower Arm 1", "Leader Arm 1"], variable=self.tel_arm_var,
            width=170, font=ctk.CTkFont(size=12), command=lambda _: self.telemetry_history.clear()
        )
        self.tel_arm_combo.pack(side="left", padx=6)

        btn_ping = ctk.CTkButton(
            top_ctrl, text=self.i18n.t("tel_ping_btn"), width=122, height=28,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY,
            command=self._ping_active_bus
        )
        btn_ping.pack(side="left", padx=4)
        self.i18n.bind(btn_ping, "tel_ping_btn")

        btn_csv = ctk.CTkButton(
            top_ctrl, text=self.i18n.t("tel_export_csv"), width=105, height=28,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY,
            command=self._export_telemetry_csv
        )
        btn_csv.pack(side="left", padx=4)
        self.i18n.bind(btn_csv, "tel_export_csv")

        btn_pop = ctk.CTkButton(
            top_ctrl, text=self.i18n.t("btn_open_live_graphs"), width=140, height=28,
            fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(size=11, weight="bold"),
            command=self._open_popout_graphs
        )
        btn_pop.pack(side="left", padx=4)
        self.i18n.bind(btn_pop, "btn_open_live_graphs")

        self.tel_info_lbl = ctk.CTkLabel(top_ctrl, text="Live Servo Bus Telemetry & Waveforms", text_color=STATUS_INFO)
        self.tel_info_lbl.pack(side="right", padx=14)

        # Real-time 2x2 Oscilloscope Graphs (Position, Torque/Load, Voltage, Current)
        self.graphs_panel = TelemetryGraphsPanel(scroll, history=self.telemetry_history, i18n=self.i18n)
        self.graphs_panel.pack(fill="x", padx=4, pady=(2, 8))

        # Compact Digital Telemetry Table
        tbl = ctk.CTkFrame(scroll, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        tbl.pack(fill="x", padx=6, pady=(2, 8))

        col_hdr = ctk.CTkFrame(tbl, fg_color=CARD_HEADER, height=30)
        col_hdr.pack(fill="x", padx=6, pady=(6, 4))
        headers = [
            ("Servo", 78), ("Status", 82), ("Position / Deg", 155),
            ("Bar", 180), ("Torque / Load", 120), ("Current", 115),
            ("Voltage", 92), ("Temp", 82),
        ]
        for t, w in headers:
            ctk.CTkLabel(col_hdr, text=t, width=w, font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED).pack(side="left", padx=4, pady=4)

        self.tel_rows = []
        for m_id in range(1, 7):
            r = ctk.CTkFrame(tbl, fg_color="transparent", height=32)
            r.pack(fill="x", padx=6, pady=2)

            ctk.CTkLabel(r, text=f"ID {m_id}", width=78, font=ctk.CTkFont(weight="bold"), text_color=TEXT_PRIMARY).pack(side="left", padx=4)
            c_stat = ctk.CTkLabel(r, text="OFFLINE", width=82, text_color=TEXT_MUTED, font=ctk.CTkFont(family="Consolas", size=11))
            c_stat.pack(side="left", padx=4)
            c_pos = ctk.CTkLabel(r, text="---- (---.-°)", width=155, font=ctk.CTkFont(family="Consolas", size=11))
            c_pos.pack(side="left", padx=4)
            c_bar = ctk.CTkProgressBar(r, width=180, progress_color=ACCENT_BLUE)
            c_bar.set(0.5)
            c_bar.pack(side="left", padx=4)
            c_load = ctk.CTkLabel(r, text="  0.0 %", width=120, font=ctk.CTkFont(family="Consolas", size=11))
            c_load.pack(side="left", padx=4)
            c_cur = ctk.CTkLabel(r, text="  0.0 mA", width=115, font=ctk.CTkFont(family="Consolas", size=11))
            c_cur.pack(side="left", padx=4)
            c_volt = ctk.CTkLabel(r, text="--.- V", width=92, font=ctk.CTkFont(family="Consolas", size=11))
            c_volt.pack(side="left", padx=4)
            c_temp = ctk.CTkLabel(r, text="-- °C", width=82, font=ctk.CTkFont(family="Consolas", size=11))
            c_temp.pack(side="left", padx=4)

            self.tel_rows.append({
                "stat": c_stat, "pos": c_pos, "bar": c_bar,
                "load": c_load, "cur": c_cur, "volt": c_volt, "temp": c_temp,
            })

    def _open_popout_graphs(self):
        if self._graph_popout_win is not None:
            try:
                if self._graph_popout_win.winfo_exists():
                    self._graph_popout_win.deiconify()
                    self._graph_popout_win.lift()
                    self._graph_popout_win.focus_force()
                    return
            except Exception:
                pass
        win = ctk.CTkToplevel(self)
        win.title("RoboStudio V10 — Live Telemetry Oscilloscope")
        win.geometry("940x520")
        win.configure(fg_color=BG_MAIN)
        panel = TelemetryGraphsPanel(win, history=self.telemetry_history, i18n=self.i18n, compact=True)
        panel.pack(fill="both", expand=True, padx=10, pady=10)
        self._graph_popout_win = win
        self._graph_popout_panel = panel

        def _on_close():
            self._graph_popout_panel = None
            self._graph_popout_win = None
            try:
                win.destroy()
            except Exception:
                pass

        win.protocol("WM_DELETE_WINDOW", _on_close)

    def _export_telemetry_csv(self):
        out = self.root_dir / "exports" / f"telemetry_{time.strftime('%Y%m%d_%H%M%S')}.csv"
        n = self.telemetry_history.export_csv(out)
        self.tel_info_lbl.configure(text=f"✓ Exported {n} samples -> {out.name}", text_color=STATUS_OK)

    def _refresh_telemetry_selector(self):
        names = [a.name for a in (self.follower_arms + self.leader_arms)]
        self.tel_arm_combo.configure(values=names)

    def _ping_active_bus(self):
        sel_name = self.tel_arm_var.get()
        arm = next((a for a in (self.leader_arms + self.follower_arms) if a.name == sel_name), None)
        if not arm or not arm.bus or not arm.bus.is_open:
            self.tel_info_lbl.configure(text=f"{sel_name} is disconnected or in ESP32 mode.", text_color=STATUS_ERR)
            return
        online = sum(1 for m in self.motor_ids if arm.bus.ping(m))
        self.tel_info_lbl.configure(text=f"Ping {sel_name}: {online}/6 servos ONLINE", text_color=STATUS_OK)

    # =========================================================
    # TAB 7: Servo ID Programmer
    # =========================================================
    def _build_programmer_tab(self):
        container = self.scroll_guard.register(ctk.CTkScrollableFrame(self.tab_programmer, fg_color="transparent"))
        container.pack(fill="both", expand=True, padx=10, pady=8)

        note_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        note_card.pack(fill="x", padx=6, pady=(0, 8))
        ctk.CTkLabel(
            note_card,
            text="Connect ONE servo at a time, scan its bus ID, enter New ID (1..6), then save to EEPROM.",
            font=ctk.CTkFont(size=12), text_color=TEXT_MUTED, justify="left"
        ).pack(anchor="w", padx=14, pady=10)

        ctrl_card = ctk.CTkFrame(container, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ctrl_card.pack(fill="x", padx=6, pady=6)

        p_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        p_row.pack(fill="x", padx=14, pady=10)
        ctk.CTkLabel(p_row, text="COM Port:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 6))
        self.prog_port_var = ctk.StringVar(value=self.detected_ports[0])
        self.prog_port_combo = ctk.CTkComboBox(p_row, values=self.detected_ports, variable=self.prog_port_var, width=120)
        self.prog_port_combo.pack(side="left", padx=6)
        ctk.CTkButton(
            p_row, text="Scan Bus", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(weight="bold"), width=140, height=30, command=self._prog_scan_servos
        ).pack(side="left", padx=10)

        id_row = ctk.CTkFrame(ctrl_card, fg_color="transparent")
        id_row.pack(fill="x", padx=14, pady=(4, 12))
        ctk.CTkLabel(id_row, text="Old ID:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(0, 6))
        self.old_id_entry = ctk.CTkEntry(id_row, width=72, font=ctk.CTkFont(family="Consolas", size=13))
        self.old_id_entry.insert(0, "1")
        self.old_id_entry.pack(side="left", padx=6)

        ctk.CTkLabel(id_row, text="New ID:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(14, 6))
        self.new_id_entry = ctk.CTkEntry(id_row, width=72, font=ctk.CTkFont(family="Consolas", size=13))
        self.new_id_entry.insert(0, "2")
        self.new_id_entry.pack(side="left", padx=6)

        ctk.CTkButton(
            id_row, text="Program EEPROM ID", fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=12, weight="bold"), width=180, height=32, command=self._prog_execute_id_change
        ).pack(side="left", padx=14)

        log_card = ctk.CTkFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(fill="both", expand=True, padx=6, pady=6)
        self.prog_log_box = ctk.CTkTextbox(log_card, height=240, font=ctk.CTkFont(family="Consolas", size=12), fg_color=INPUT_BG, text_color=STATUS_INFO)
        self.prog_log_box.pack(fill="both", expand=True, padx=10, pady=10)
        self._prog_log("Ready. Connect servo and click Scan Bus.")

    def _prog_log(self, text: str):
        self.prog_log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
        self.prog_log_box.see("end")

    def _prog_scan_servos(self):
        port = self.prog_port_var.get()
        self._prog_log(f"Scanning {port}...")
        threading.Thread(
            target=lambda: self.after(0, lambda res=scan_servos(port, max_id=15): self._prog_handle_scan_results(res)),
            daemon=True,
        ).start()

    def _prog_handle_scan_results(self, results: list):
        if not results:
            self._prog_log("No responding servo found. Check 12V power and cable.")
        else:
            self._prog_log(f"Found {len(results)} servo(s):")
            for s in results:
                self._prog_log(f"  ● Servo ID {s['id']}: Pos={s['position']} | {s['voltage']:.1f}V | {s['temp']}°C")
            self.old_id_entry.delete(0, "end")
            self.old_id_entry.insert(0, str(results[0]["id"]))

    def _prog_execute_id_change(self):
        port = self.prog_port_var.get()
        try:
            old_id = int(self.old_id_entry.get().strip())
            new_id = int(self.new_id_entry.get().strip())
        except ValueError:
            self._prog_log("Error: enter valid integer IDs!")
            return
        self._prog_log(f"Programming ID {old_id} -> {new_id}...")
        threading.Thread(
            target=lambda: self.after(0, lambda res=program_servo_id(port, old_id, new_id): self._prog_log(f"{'✓' if res[0] else '✗'} {res[1]}")),
            daemon=True,
        ).start()

    # =========================================================
    # TAB 4: LeRobot AI Suite (Rerun + Lighting Aug + Auto B-Roll)
    # =========================================================
    def _load_lerobot_profile(self) -> Dict[str, Any]:
        default_f = "COM43" if "COM43" in self.detected_ports else ("COM42" if "COM42" in self.detected_ports else self.detected_ports[-1])
        defaults: Dict[str, Any] = {
            "follower_port": default_f,
            "leader_port": "COM41",
            "follower_id": "arm1_conference",
            "leader_id": "leader1_conference",
            "arm_type": "so101 (SO-101)",
            "leader_type": "esp32_as5600_leader (ESP32 COM41)",
            "top_cam_index": 0,
            "wrist_cam_index": 2,
            "front_cam_index": 3,
            "broll_cam_index": 3,
            "broll_save_dir": "",
            "broll_auto_record": True,
            "cam_width": 640,
            "cam_height": 480,
            "fps": 30,
            "use_mjpg": True,
            "enable_top_cam": True,
            "enable_wrist_cam": True,
            "enable_front_cam": False,
            "repo_id": "voidstore/so101_conference_cube",
            "single_task": "Pick the cyan cube and place it in the target zone",
            "num_episodes": 35,
            "episode_time_s": 15,
            "reset_time_s": 5,
            "push_to_hub": False,
            "display_data": True,
            "lighting_aug": True,
            "policy_type": "act",
            "batch_size": 16,
            "train_steps": 25000,
            "save_freq": 5000,
            "device": "cuda",
            "rollout_interp": 1,
            "rollout_n_action_steps": "Auto",
            "rollout_fps": 30,
            "rollout_temporal_ensemble": "",
            "language": "en",
            "appearance_mode": "Dark",
        }
        if self.lerobot_profile_path.exists():
            try:
                defaults.update(json.loads(self.lerobot_profile_path.read_text(encoding="utf-8")))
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
            self._lr_log("[✓] Saved V10 LeRobot Profile (config/lerobot_profile.json).")
            self.status_lbl.configure(text="💾 Saved config/lerobot_profile.json", text_color=STATUS_OK)
        except Exception as e:
            self._lr_log(f"[✗] Save profile error: {e}")

    @staticmethod
    def _parse_cam_index(widget: Any, fallback: int) -> int:
        try:
            return int(str(widget.get()).strip())
        except Exception:
            return fallback

    def _sync_lerobot_profile_from_ui(self):
        try:
            res_parts = self.lr_res_combo.get().lower().split("x")
            w, h = int(res_parts[0]), int(res_parts[1])
        except Exception:
            w, h = 640, 480

        self.lerobot_profile.update({
            "follower_port": self.lr_follower_port.get().strip(),
            "leader_port": self.lr_leader_port.get().strip(),
            "follower_id": self.lr_follower_id.get().strip() or "arm1_conference",
            "leader_id": self.lr_leader_id.get().strip() or "leader1_conference",
            "arm_type": self.lr_arm_type.get(),
            "leader_type": self.lr_leader_type.get(),
            "top_cam_index": self._parse_cam_index(self.lr_top_cam, 0),
            "wrist_cam_index": self._parse_cam_index(self.lr_wrist_cam, 2),
            "front_cam_index": self._parse_cam_index(self.lr_front_cam, 3),
            "cam_width": w,
            "cam_height": h,
            "fps": int(self.lr_fps_entry.get() or 30),
            "use_mjpg": bool(self.lr_mjpg_chk.get()),
            "enable_top_cam": bool(self.lr_top_enable_chk.get()),
            "enable_wrist_cam": bool(self.lr_wrist_enable_chk.get()),
            "enable_front_cam": bool(self.lr_front_enable_chk.get()),
            "repo_id": self.lr_repo_entry.get().strip() or "voidstore/so101_conference_cube",
            "single_task": self.lr_task_entry.get().strip() or "Pick the cyan cube and place it in the target zone",
            "num_episodes": int(self.lr_episodes_entry.get() or 35),
            "episode_time_s": int(self.lr_ep_time_entry.get() or 15),
            "reset_time_s": int(self.lr_reset_time_entry.get() or 5),
            "push_to_hub": bool(self.lr_push_hub_chk.get()),
            "display_data": bool(self.lr_display_chk.get()),
            "lighting_aug": bool(self.lr_light_aug_chk.get()),
            "policy_type": self.lr_policy_combo.get(),
            "batch_size": int(self.lr_batch_combo.get() or 16),
            "train_steps": int(self.lr_steps_entry.get() or 25000),
            "save_freq": int(self.lr_save_freq_entry.get() or 5000),
            "device": self.lr_device_combo.get(),
            "rollout_interp": int(self.lr_rollout_interp_combo.get() or 1),
            "rollout_n_action_steps": self.lr_rollout_nsteps_entry.get().strip() or "Auto",
            "rollout_fps": int(self.lr_rollout_fps_combo.get() or 30),
            "rollout_temporal_ensemble": self.lr_rollout_te_entry.get().strip(),
            "rollout_follower_port": self.lr_rollout_port_combo.get().strip(),
            "rollout_follower_id": self.lr_rollout_calib_combo.get().strip(),
            "rollout_enable_top_cam": bool(self.lr_rollout_top_chk.get()),
            "rollout_top_cam_index": self._parse_cam_index(self.lr_rollout_top_cam, 0),
            "rollout_enable_wrist_cam": bool(self.lr_rollout_wrist_chk.get()),
            "rollout_wrist_cam_index": self._parse_cam_index(self.lr_rollout_wrist_cam, 2),
            "rollout_enable_front_cam": bool(self.lr_rollout_front_chk.get()),
            "rollout_front_cam_index": self._parse_cam_index(self.lr_rollout_front_cam, 3),
        })
        self._sync_video_profile()

    def _safe_handoff_ports_for_lerobot(self, reason: str = "LeRobot CLI"):
        released_ports = []
        if self.teleop_active:
            self.teleop_active = False
            self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_start"), fg_color=ACCENT_GREEN)

        self._calib_check_running = False
        if self._calib_check_win is not None:
            try:
                if self._calib_check_win.winfo_exists():
                    self._calib_check_win.destroy()
            except Exception:
                pass
            self._calib_check_win = None

        live_win = getattr(self, "_lr_live_win", None)
        if live_win is not None:
            try:
                if live_win.winfo_exists():
                    live_win.on_close()
            except Exception:
                pass
            self._lr_live_win = None

        if hasattr(self, "posing_panel") and self.posing_panel.ctrl.is_connected:
            released_ports.append(f"Posing ({self.posing_panel.ctrl.port})")
            self.posing_panel.release_ports()

        if self.is_connected:
            self.is_connected = False
            self.top_connect_btn.configure(text=self.i18n.t("btn_connect"), fg_color=ACCENT_BLUE)
            self.top_teleop_btn.configure(state="disabled")

        for arm in (self.leader_arms + self.follower_arms):
            if arm.is_connected or arm.bus or arm.esp32_driver:
                released_ports.append(f"{arm.name} ({arm.port})")
                arm.is_connected = False
                arm.torque_enabled = False
                bus, arm.bus = arm.bus, None
                esp, arm.esp32_driver = arm.esp32_driver, None
                if bus:
                    try:
                        bus.set_torque_all(self.motor_ids, enable=False)
                        bus.close()
                    except Exception:
                        pass
                if esp:
                    try:
                        esp.close()
                    except Exception:
                        pass

        self._refresh_arm_cards()
        self._sync_arm_detail_controls_once()

        if released_ports:
            time.sleep(0.45)
            msg = f"🔓 Released {', '.join(released_ports)} for {reason}"
        else:
            time.sleep(0.15)
            msg = f"🚀 Launching {reason}..."
        self.status_lbl.configure(text=msg, text_color=STATUS_WARN)
        self._lr_log(f"[Handoff] {msg}")

    def _build_lerobot_tab(self):
        container = ctk.CTkFrame(self.tab_lerobot, fg_color="transparent")
        container.pack(fill="both", expand=True, padx=6, pady=6)
        container.grid_columnconfigure(0, weight=1, uniform="lr")
        container.grid_columnconfigure(1, weight=1, uniform="lr")
        container.grid_rowconfigure(0, weight=1)

        left_col = self.scroll_guard.register(
            ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        )
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        right_col = self.scroll_guard.register(
            ctk.CTkScrollableFrame(container, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        )
        right_col.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        # --- Section 1: Hardware & Calibration ---
        hw_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        hw_card.pack(fill="x", padx=8, pady=(8, 6))

        hw_hdr = ctk.CTkFrame(hw_card, fg_color="transparent")
        hw_hdr.pack(fill="x", padx=10, pady=(8, 4))
        lbl_s1 = ctk.CTkLabel(hw_hdr, text=self.i18n.t("lr_sec1"), font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY)
        lbl_s1.pack(side="left")
        self.i18n.bind(lbl_s1, "lr_sec1")

        ctk.CTkButton(hw_hdr, text="Save", width=62, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._save_lerobot_profile).pack(side="right", padx=2)
        ctk.CTkButton(hw_hdr, text="Swap", width=56, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_swap_ports).pack(side="right", padx=2)
        ctk.CTkButton(hw_hdr, text="Sync Tab 1", width=80, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_sync_ports_from_tab1).pack(side="right", padx=2)

        r_f = ctk.CTkFrame(hw_card, fg_color="transparent")
        r_f.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(r_f, text="Follower:", width=68, anchor="w").pack(side="left")
        self.lr_follower_port = ctk.CTkComboBox(r_f, values=self.detected_ports, width=96)
        self.lr_follower_port.set(self.lerobot_profile["follower_port"])
        self.lr_follower_port.pack(side="left", padx=3)
        ctk.CTkLabel(r_f, text="ID:").pack(side="left", padx=(6, 2))
        self.lr_follower_id = ctk.CTkEntry(r_f, width=130)
        self.lr_follower_id.insert(0, self.lerobot_profile["follower_id"])
        self.lr_follower_id.pack(side="left", padx=3)
        self.lr_arm_type = ctk.CTkComboBox(r_f, values=["so101 (SO-101)", "so100 (SO-100)"], width=128)
        self.lr_arm_type.set(self.lerobot_profile["arm_type"])
        self.lr_arm_type.pack(side="left", padx=3)

        r_l = ctk.CTkFrame(hw_card, fg_color="transparent")
        r_l.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(r_l, text="Leader:", width=68, anchor="w").pack(side="left")
        self.lr_leader_port = ctk.CTkComboBox(r_l, values=self.detected_ports, width=96)
        self.lr_leader_port.set(self.lerobot_profile["leader_port"])
        self.lr_leader_port.pack(side="left", padx=3)
        ctk.CTkLabel(r_l, text="ID:").pack(side="left", padx=(6, 2))
        self.lr_leader_id = ctk.CTkEntry(r_l, width=130)
        self.lr_leader_id.insert(0, self.lerobot_profile["leader_id"])
        self.lr_leader_id.pack(side="left", padx=3)
        self.lr_leader_type = ctk.CTkComboBox(
            r_l,
            values=["esp32_as5600_leader (ESP32 COM41)", "so101_leader (Feetech Servo)", "so100_leader (Feetech Servo)"],
            width=185,
        )
        self.lr_leader_type.set(self.lerobot_profile.get("leader_type", "esp32_as5600_leader (ESP32 COM41)"))
        self.lr_leader_type.pack(side="left", padx=3)

        self.lr_calib_status_lbl = ctk.CTkLabel(hw_card, text="Cache: scanning...", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_calib_status_lbl.pack(anchor="w", padx=12, pady=(2, 0))

        cal_btns = ctk.CTkFrame(hw_card, fg_color="transparent")
        cal_btns.pack(fill="x", padx=10, pady=(4, 4))
        ctk.CTkButton(cal_btns, text="Calibrate Follower", fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER, font=ctk.CTkFont(size=11, weight="bold"), height=30, command=self._lr_launch_calibrate_follower).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ctk.CTkButton(cal_btns, text="Calibrate Leader", fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=11, weight="bold"), height=30, command=self._lr_launch_calibrate_leader).pack(side="left", fill="x", expand=True, padx=3)
        ctk.CTkButton(cal_btns, text="LeRobot Teleop", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(size=11, weight="bold"), height=30, command=self._lr_launch_teleop).pack(side="left", fill="x", expand=True, padx=3)
        ctk.CTkButton(cal_btns, text="Sync Zero", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11, weight="bold"), height=30, command=self._lr_sync_leader_zero_to_follower).pack(side="left", fill="x", expand=True, padx=(3, 0))

        cal_tools = ctk.CTkFrame(hw_card, fg_color="transparent")
        cal_tools.pack(fill="x", padx=10, pady=(0, 8))
        ctk.CTkButton(cal_tools, text="Live Calibration Check", fg_color=BTN_INFO, hover_color=HOVER_INFO, font=ctk.CTkFont(size=11, weight="bold"), height=26, command=self._lr_open_live_calib_check).pack(side="left", fill="x", expand=True, padx=(0, 3))
        ctk.CTkButton(cal_tools, text="Backup Calib", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), height=26, width=105, command=self._lr_backup_calibration).pack(side="left", padx=3)
        ctk.CTkButton(cal_tools, text="Restore Calib", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), height=26, width=105, command=self._lr_restore_calibration).pack(side="left", padx=(3, 0))

        # --- Section 2: Cameras & Live Rerun Monitor ---
        cam_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        cam_card.pack(fill="x", padx=8, pady=6)

        lbl_s2 = ctk.CTkLabel(cam_card, text=self.i18n.t("lr_sec2"), font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY)
        lbl_s2.pack(anchor="w", padx=10, pady=(8, 4))
        self.i18n.bind(lbl_s2, "lr_sec2")

        c_r1 = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_r1.pack(fill="x", padx=10, pady=3)
        cam_vals = [str(i) for i in range(6)]
        self.lr_top_enable_chk = ctk.CTkCheckBox(c_r1, text="Top:", width=56)
        if self.lerobot_profile.get("enable_top_cam", True):
            self.lr_top_enable_chk.select()
        self.lr_top_enable_chk.pack(side="left")
        self.lr_top_cam = ctk.CTkComboBox(c_r1, values=cam_vals, width=54)
        self.lr_top_cam.set(str(self.lerobot_profile["top_cam_index"]))
        self.lr_top_cam.pack(side="left", padx=3)

        self.lr_wrist_enable_chk = ctk.CTkCheckBox(c_r1, text="Wrist:", width=62)
        if self.lerobot_profile.get("enable_wrist_cam", True):
            self.lr_wrist_enable_chk.select()
        self.lr_wrist_enable_chk.pack(side="left", padx=(6, 0))
        self.lr_wrist_cam = ctk.CTkComboBox(c_r1, values=cam_vals, width=54)
        self.lr_wrist_cam.set(str(self.lerobot_profile["wrist_cam_index"]))
        self.lr_wrist_cam.pack(side="left", padx=3)

        self.lr_front_enable_chk = ctk.CTkCheckBox(c_r1, text="Front:", width=62)
        if self.lerobot_profile.get("enable_front_cam", False):
            self.lr_front_enable_chk.select()
        self.lr_front_enable_chk.pack(side="left", padx=(6, 0))
        self.lr_front_cam = ctk.CTkComboBox(c_r1, values=cam_vals, width=54)
        self.lr_front_cam.set(str(self.lerobot_profile.get("front_cam_index", 3)))
        self.lr_front_cam.pack(side="left", padx=3)

        ctk.CTkButton(c_r1, text="Swap", width=52, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_swap_cameras).pack(side="right", padx=2)
        ctk.CTkButton(c_r1, text="Scan", width=54, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_scan_cameras).pack(side="right", padx=2)

        c_r2 = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_r2.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(c_r2, text="Res:").pack(side="left")
        self.lr_res_combo = ctk.CTkComboBox(c_r2, values=["640x480", "1280x720", "320x240"], width=100)
        self.lr_res_combo.set(f"{self.lerobot_profile.get('cam_width', 640)}x{self.lerobot_profile.get('cam_height', 480)}")
        self.lr_res_combo.pack(side="left", padx=4)
        ctk.CTkLabel(c_r2, text="FPS:").pack(side="left", padx=(8, 2))
        self.lr_fps_entry = ctk.CTkEntry(c_r2, width=48)
        self.lr_fps_entry.insert(0, str(self.lerobot_profile["fps"]))
        self.lr_fps_entry.pack(side="left", padx=3)
        self.lr_mjpg_chk = ctk.CTkCheckBox(c_r2, text="MJPG")
        if self.lerobot_profile.get("use_mjpg", True):
            self.lr_mjpg_chk.select()
        self.lr_mjpg_chk.pack(side="left", padx=8)

        # Prominent Live Rerun Visualizer Toggle (Dual Cams + Joint Waveforms!)
        rerun_row = ctk.CTkFrame(cam_card, fg_color=CARD_HEADER, corner_radius=6)
        rerun_row.pack(fill="x", padx=10, pady=(4, 4))
        self.lr_display_chk = ctk.CTkCheckBox(
            rerun_row,
            text=self.i18n.t("lr_rerun_chk"),
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=ACCENT_BLUE,
        )
        if self.lerobot_profile.get("display_data", True):
            self.lr_display_chk.select()
        self.lr_display_chk.pack(side="left", padx=10, pady=6)
        self.i18n.bind(self.lr_display_chk, "lr_rerun_chk")

        c_test_row = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_test_row.pack(fill="x", padx=10, pady=(2, 4))
        ctk.CTkButton(c_test_row, text="Test Top", width=72, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_test_top_camera).pack(side="left", padx=(0, 3))
        ctk.CTkButton(c_test_row, text="Test Wrist", width=78, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=self._lr_test_wrist_camera).pack(side="left", padx=3)
        ctk.CTkButton(c_test_row, text="Test All", width=72, height=26, fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_test_both_cameras).pack(side="left", padx=3)
        ctk.CTkButton(c_test_row, text="Live Stream", width=92, height=26, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_open_live_cameras).pack(side="left", padx=3)
        self.lr_cam_scan_lbl = ctk.CTkLabel(c_test_row, text="Ready", font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
        self.lr_cam_scan_lbl.pack(side="right", padx=4)

        c_prev_row = ctk.CTkFrame(cam_card, fg_color="transparent")
        c_prev_row.pack(fill="x", padx=10, pady=(2, 8))
        for attr, title_t in (
            ("lr_top_prev_lbl", "[ Top Cam ]"),
            ("lr_wrist_prev_lbl", "[ Wrist Cam ]"),
            ("lr_front_prev_lbl", "[ Front Cam ]"),
        ):
            box = ctk.CTkFrame(c_prev_row, fg_color=INPUT_BG, corner_radius=6, border_width=1, border_color=BORDER_COLOR)
            box.pack(side="left", fill="both", expand=True, padx=2)
            lbl = ctk.CTkLabel(box, text=title_t, width=145, height=96, font=ctk.CTkFont(size=11), text_color=TEXT_MUTED)
            lbl.pack(padx=3, pady=3)
            setattr(self, attr, lbl)

        # --- Section 3: Dataset Recording ---
        rec_card = ctk.CTkFrame(left_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        rec_card.pack(fill="x", padx=8, pady=(6, 10))

        lbl_s3 = ctk.CTkLabel(rec_card, text=self.i18n.t("lr_sec3"), font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY)
        lbl_s3.pack(anchor="w", padx=10, pady=(8, 4))
        self.i18n.bind(lbl_s3, "lr_sec3")

        d_r1 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r1.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(d_r1, text="Repo ID:", width=75, anchor="w").pack(side="left")
        self.lr_repo_entry = ctk.CTkEntry(d_r1, width=230)
        self.lr_repo_entry.insert(0, self.lerobot_profile["repo_id"])
        self.lr_repo_entry.pack(side="left", padx=4, fill="x", expand=True)
        self.lr_push_hub_chk = ctk.CTkCheckBox(d_r1, text="HF Hub", width=72)
        if self.lerobot_profile.get("push_to_hub", False):
            self.lr_push_hub_chk.select()
        self.lr_push_hub_chk.pack(side="left", padx=4)
        self.lr_resume_rec_chk = ctk.CTkCheckBox(d_r1, text="Resume", width=74)
        self.lr_resume_rec_chk.pack(side="left", padx=2)

        d_r2 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r2.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(d_r2, text="Task:", width=75, anchor="w").pack(side="left")
        self.lr_task_entry = ctk.CTkEntry(d_r2)
        self.lr_task_entry.insert(0, self.lerobot_profile["single_task"])
        self.lr_task_entry.pack(side="left", fill="x", expand=True, padx=4)

        d_r3 = ctk.CTkFrame(rec_card, fg_color="transparent")
        d_r3.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(d_r3, text="Episodes:").pack(side="left")
        self.lr_episodes_entry = ctk.CTkEntry(d_r3, width=54)
        self.lr_episodes_entry.insert(0, str(self.lerobot_profile["num_episodes"]))
        self.lr_episodes_entry.pack(side="left", padx=3)
        ctk.CTkLabel(d_r3, text="Ep(s):").pack(side="left", padx=(8, 2))
        self.lr_ep_time_entry = ctk.CTkEntry(d_r3, width=50)
        self.lr_ep_time_entry.insert(0, str(self.lerobot_profile["episode_time_s"]))
        self.lr_ep_time_entry.pack(side="left", padx=3)
        ctk.CTkLabel(d_r3, text="Reset(s):").pack(side="left", padx=(8, 2))
        self.lr_reset_time_entry = ctk.CTkEntry(d_r3, width=48)
        self.lr_reset_time_entry.insert(0, str(self.lerobot_profile["reset_time_s"]))
        self.lr_reset_time_entry.pack(side="left", padx=3)
        self.lr_manual_step_chk = ctk.CTkCheckBox(d_r3, text="Manual Arrows")
        self.lr_manual_step_chk.select()
        self.lr_manual_step_chk.pack(side="left", padx=8)

        rec_btns = ctk.CTkFrame(rec_card, fg_color="transparent")
        rec_btns.pack(fill="x", padx=10, pady=(6, 10))
        btn_rec = ctk.CTkButton(
            rec_btns, text=self.i18n.t("lr_btn_record"), fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"), height=34, command=self._lr_launch_record
        )
        btn_rec.pack(side="left", fill="x", expand=True, padx=(0, 4))
        self.i18n.bind(btn_rec, "lr_btn_record")
        ctk.CTkButton(rec_btns, text="Verify", fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, font=ctk.CTkFont(size=12, weight="bold"), width=82, height=34, command=self._lr_verify_dataset).pack(side="left", padx=2)
        ctk.CTkButton(rec_btns, text="Pack ZIP", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, width=82, height=34, command=self._lr_pack_cloud_zip).pack(side="left", padx=2)
        ctk.CTkButton(rec_btns, text="Folder", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, width=68, height=34, command=lambda: self._open_folder(self.lerobot_runner.datasets_dir)).pack(side="left", padx=(2, 0))

        # --- Section 4: ACT Policy Training (Lighting-Robust GPU) ---
        train_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        train_card.pack(fill="x", padx=8, pady=(8, 6))

        lbl_s4 = ctk.CTkLabel(train_card, text=self.i18n.t("lr_sec4"), font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY)
        lbl_s4.pack(anchor="w", padx=10, pady=(8, 4))
        self.i18n.bind(lbl_s4, "lr_sec4")

        p_row = ctk.CTkFrame(train_card, fg_color="transparent")
        p_row.pack(fill="x", padx=10, pady=3)
        ctk.CTkButton(p_row, text="Fast (5k)", width=78, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(5000, 8)).pack(side="left", padx=(0, 3))
        ctk.CTkButton(p_row, text="Balanced (15k)", width=102, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(15000, 16)).pack(side="left", padx=3)
        ctk.CTkButton(p_row, text="Pro (25k)", width=82, height=24, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=11), command=lambda: self._lr_set_train_preset(25000, 16)).pack(side="left", padx=3)
        ctk.CTkButton(p_row, text="Copy Cloud GPU Cmd", width=148, height=24, fg_color=BTN_INFO, hover_color=HOVER_INFO, font=ctk.CTkFont(size=11, weight="bold"), command=self._lr_copy_cloud_train_cmd).pack(side="right")

        t_r1 = ctk.CTkFrame(train_card, fg_color="transparent")
        t_r1.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(t_r1, text="Policy:").pack(side="left")
        self.lr_policy_combo = ctk.CTkComboBox(t_r1, values=["act", "diffusion", "tdmpc"], width=86)
        self.lr_policy_combo.set(self.lerobot_profile["policy_type"])
        self.lr_policy_combo.pack(side="left", padx=3)
        ctk.CTkLabel(t_r1, text="Batch:").pack(side="left", padx=(6, 2))
        self.lr_batch_combo = ctk.CTkComboBox(t_r1, values=["4", "8", "16", "32", "64"], width=62)
        self.lr_batch_combo.set(str(self.lerobot_profile["batch_size"]))
        self.lr_batch_combo.pack(side="left", padx=3)
        ctk.CTkLabel(t_r1, text="Steps:").pack(side="left", padx=(6, 2))
        self.lr_steps_entry = ctk.CTkEntry(t_r1, width=70)
        self.lr_steps_entry.insert(0, str(self.lerobot_profile["train_steps"]))
        self.lr_steps_entry.pack(side="left", padx=3)
        ctk.CTkLabel(t_r1, text="Save:").pack(side="left", padx=(6, 2))
        self.lr_save_freq_entry = ctk.CTkEntry(t_r1, width=62)
        self.lr_save_freq_entry.insert(0, str(self.lerobot_profile["save_freq"]))
        self.lr_save_freq_entry.pack(side="left", padx=3)

        t_r2 = ctk.CTkFrame(train_card, fg_color="transparent")
        t_r2.pack(fill="x", padx=10, pady=3)
        ctk.CTkLabel(t_r2, text="Device:").pack(side="left")
        self.lr_device_combo = ctk.CTkComboBox(t_r2, values=["cuda", "cpu"], width=76)
        self.lr_device_combo.set(self.lerobot_profile["device"])
        self.lr_device_combo.pack(side="left", padx=4)
        self.lr_win_loader_chk = ctk.CTkCheckBox(t_r2, text="Win workers=0")
        if os.name == "nt":
            self.lr_win_loader_chk.select()
        self.lr_win_loader_chk.pack(side="left", padx=8)
        self.lr_resume_train_chk = ctk.CTkCheckBox(t_r2, text="Resume")
        self.lr_resume_train_chk.pack(side="left", padx=4)

        # Conference Lighting Augmentation Toggle (ON by default!)
        aug_row = ctk.CTkFrame(train_card, fg_color=CARD_HEADER, corner_radius=6)
        aug_row.pack(fill="x", padx=10, pady=(4, 4))
        self.lr_light_aug_chk = ctk.CTkCheckBox(
            aug_row,
            text=self.i18n.t("lr_light_aug_chk"),
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=ACCENT_GREEN,
        )
        if self.lerobot_profile.get("lighting_aug", True):
            self.lr_light_aug_chk.select()
        self.lr_light_aug_chk.pack(side="left", padx=10, pady=6)
        self.i18n.bind(self.lr_light_aug_chk, "lr_light_aug_chk")

        t_btns = ctk.CTkFrame(train_card, fg_color="transparent")
        t_btns.pack(fill="x", padx=10, pady=(4, 10))
        btn_train = ctk.CTkButton(
            t_btns, text=self.i18n.t("lr_btn_train"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"), height=34, command=self._lr_launch_train
        )
        btn_train.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.i18n.bind(btn_train, "lr_btn_train")
        ctk.CTkButton(t_btns, text="Outputs", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, width=90, height=34, command=lambda: self._open_folder(self.lerobot_runner.outputs_dir)).pack(side="left")

        # --- Section 5: Autonomous Rollout ---
        eval_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        eval_card.pack(fill="x", padx=8, pady=6)

        e_hdr = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_hdr.pack(fill="x", padx=10, pady=(8, 2))
        lbl_s5 = ctk.CTkLabel(e_hdr, text=self.i18n.t("lr_sec5"), font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY)
        lbl_s5.pack(side="left")
        self.i18n.bind(lbl_s5, "lr_sec5")
        ctk.CTkButton(e_hdr, text="Copy Rec HW", width=86, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=10), command=self._lr_copy_hw_to_rollout).pack(side="right", padx=(3, 0))
        ctk.CTkButton(e_hdr, text="Refresh HW", width=78, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=10), command=self._lr_refresh_rollout_hw).pack(side="right")

        e_hw = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_hw.pack(fill="x", padx=10, pady=(4, 2))
        ctk.CTkLabel(e_hw, text="Port:", font=ctk.CTkFont(size=11)).pack(side="left")
        r_port_val = str(self.lerobot_profile.get("rollout_follower_port", self.lerobot_profile["follower_port"]))
        r_ports = list(self.detected_ports)
        if r_port_val and r_port_val not in r_ports:
            r_ports.insert(0, r_port_val)
        self.lr_rollout_port_combo = ctk.CTkComboBox(e_hw, values=r_ports, width=90, height=26)
        self.lr_rollout_port_combo.set(r_port_val)
        self.lr_rollout_port_combo.pack(side="left", padx=(4, 8))

        ctk.CTkLabel(e_hw, text="Calib ID:", font=ctk.CTkFont(size=11)).pack(side="left")
        r_calib_val = str(self.lerobot_profile.get("rollout_follower_id", self.lerobot_profile["follower_id"]))
        self.lr_rollout_calib_combo = ctk.CTkComboBox(e_hw, values=[r_calib_val], width=150, height=26)
        self.lr_rollout_calib_combo.set(r_calib_val)
        self.lr_rollout_calib_combo.pack(side="left", padx=(4, 0), fill="x", expand=True)

        e_cam = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_cam.pack(fill="x", padx=10, pady=2)
        rc_vals = [str(i) for i in range(8)]
        self.lr_rollout_top_chk = ctk.CTkCheckBox(e_cam, text="Top:", width=54, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_top_cam", True):
            self.lr_rollout_top_chk.select()
        self.lr_rollout_top_chk.pack(side="left")
        self.lr_rollout_top_cam = ctk.CTkComboBox(e_cam, values=rc_vals, width=52, height=24)
        self.lr_rollout_top_cam.set(str(self.lerobot_profile.get("rollout_top_cam_index", 0)))
        self.lr_rollout_top_cam.pack(side="left", padx=(2, 8))

        self.lr_rollout_wrist_chk = ctk.CTkCheckBox(e_cam, text="Wrist:", width=58, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_wrist_cam", True):
            self.lr_rollout_wrist_chk.select()
        self.lr_rollout_wrist_chk.pack(side="left")
        self.lr_rollout_wrist_cam = ctk.CTkComboBox(e_cam, values=rc_vals, width=52, height=24)
        self.lr_rollout_wrist_cam.set(str(self.lerobot_profile.get("rollout_wrist_cam_index", 2)))
        self.lr_rollout_wrist_cam.pack(side="left", padx=(2, 8))

        self.lr_rollout_front_chk = ctk.CTkCheckBox(e_cam, text="Front:", width=58, checkbox_width=16, checkbox_height=16, font=ctk.CTkFont(size=11))
        if self.lerobot_profile.get("rollout_enable_front_cam", False):
            self.lr_rollout_front_chk.select()
        self.lr_rollout_front_chk.pack(side="left")
        self.lr_rollout_front_cam = ctk.CTkComboBox(e_cam, values=rc_vals, width=52, height=24)
        self.lr_rollout_front_cam.set(str(self.lerobot_profile.get("rollout_front_cam_index", 3)))
        self.lr_rollout_front_cam.pack(side="left", padx=(2, 0))

        e_r1 = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_r1.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(e_r1, text="Model:").pack(side="left")
        self.lr_model_combo = ctk.CTkComboBox(e_r1, values=["No Models Found"], width=260)
        self.lr_model_combo.pack(side="left", padx=4, fill="x", expand=True)
        ctk.CTkButton(e_r1, text="↻", width=34, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, command=self._lr_refresh_models).pack(side="left", padx=2)
        ctk.CTkButton(e_r1, text="Browse", width=68, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, command=self._lr_browse_checkpoint).pack(side="left", padx=2)

        e_r2 = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_r2.pack(fill="x", padx=10, pady=2)
        ctk.CTkLabel(e_r2, text="Interp:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_interp_combo = ctk.CTkComboBox(e_r2, values=["1", "2"], width=52, height=24)
        self.lr_rollout_interp_combo.set(str(self.lerobot_profile.get("rollout_interp", 1)))
        self.lr_rollout_interp_combo.pack(side="left", padx=(2, 8))
        ctk.CTkLabel(e_r2, text="n_steps:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_nsteps_entry = ctk.CTkComboBox(e_r2, values=["Auto", "1", "30", "50", "100"], width=72, height=24)
        self.lr_rollout_nsteps_entry.set(str(self.lerobot_profile.get("rollout_n_action_steps", "Auto") or "Auto"))
        self.lr_rollout_nsteps_entry.pack(side="left", padx=(2, 8))
        ctk.CTkLabel(e_r2, text="FPS:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_fps_combo = ctk.CTkComboBox(e_r2, values=["30", "20", "15"], width=54, height=24)
        self.lr_rollout_fps_combo.set(str(self.lerobot_profile.get("rollout_fps", 30)))
        self.lr_rollout_fps_combo.pack(side="left", padx=(2, 8))
        ctk.CTkLabel(e_r2, text="TE:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.lr_rollout_te_entry = ctk.CTkComboBox(e_r2, values=["Off", "0.01", "0.02"], width=68, height=24)
        self.lr_rollout_te_entry.set(str(self.lerobot_profile.get("rollout_temporal_ensemble", "") or "Off"))
        self.lr_rollout_te_entry.pack(side="left", padx=2)

        e_btns = ctk.CTkFrame(eval_card, fg_color="transparent")
        e_btns.pack(fill="x", padx=10, pady=(6, 10))
        btn_roll = ctk.CTkButton(
            e_btns, text=self.i18n.t("lr_btn_rollout"), fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=12, weight="bold"), height=34, command=self._lr_launch_rollout
        )
        btn_roll.pack(side="left", fill="x", expand=True, padx=(0, 6))
        self.i18n.bind(btn_roll, "lr_btn_rollout")
        ctk.CTkButton(e_btns, text="Kill Terminals", fg_color=ACCENT_RED, hover_color=HOVER_RED, font=ctk.CTkFont(size=11, weight="bold"), width=116, height=34, command=self._lr_stop_all_processes).pack(side="left")

        # --- Section 6: Terminal Launcher Log ---
        log_card = ctk.CTkFrame(right_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.pack(fill="both", expand=True, padx=8, pady=(6, 10))

        l_hdr = ctk.CTkFrame(log_card, fg_color="transparent")
        l_hdr.pack(fill="x", padx=10, pady=(6, 2))
        lbl_s6 = ctk.CTkLabel(l_hdr, text=self.i18n.t("lr_sec6"), font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED)
        lbl_s6.pack(side="left")
        self.i18n.bind(lbl_s6, "lr_sec6")
        ctk.CTkButton(l_hdr, text="Clear", width=56, height=22, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, font=ctk.CTkFont(size=10), command=lambda: self.lr_log_box.delete("1.0", "end")).pack(side="right")

        self.lr_log_box = ctk.CTkTextbox(log_card, height=175, font=ctk.CTkFont(family="Consolas", size=11), fg_color=INPUT_BG, text_color=TEXT_PRIMARY)
        self.lr_log_box.pack(fill="both", expand=True, padx=10, pady=(2, 10))

        self._lr_log("RoboStudio V10 ready (clean conference workspace — zero old calibrations loaded).")
        self._lr_refresh_calibration_cache()
        self._lr_refresh_models()

    def _lr_log(self, text: str):
        def _append():
            if hasattr(self, "lr_log_box") and self.winfo_exists():
                self.lr_log_box.insert("end", f"[{time.strftime('%H:%M:%S')}] {text}\n")
                self.lr_log_box.see("end")
        self.after(0, _append)

    def _lr_swap_cameras(self):
        t, w = self.lr_top_cam.get(), self.lr_wrist_cam.get()
        self.lr_top_cam.set(w)
        self.lr_wrist_cam.set(t)
        self._lr_log(f"[Cameras] Swapped Top={w}, Wrist={t}")

    def _lr_scan_cameras(self):
        self.lr_cam_scan_lbl.configure(text="Scanning...", text_color=STATUS_WARN)

        def _worker():
            try:
                import cv2
                try:
                    cv2.setLogLevel(0)
                except Exception:
                    pass
                found = []
                for idx in range(6):
                    cap = None
                    try:
                        cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if platform.system() == "Windows" else cv2.VideoCapture(idx)
                        if not cap.isOpened():
                            cap.release()
                            cap = cv2.VideoCapture(idx)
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
                        desc = ", ".join(f"Cam {i} ({w}x{h})" for i, w, h in found)
                        self.lr_cam_scan_lbl.configure(text=desc, text_color=STATUS_OK)
                        self._lr_log(f"[Cameras] {desc}")
                        idx_strs = [str(i) for i, _, _ in found]
                        self.lr_top_cam.configure(values=idx_strs)
                        self.lr_wrist_cam.configure(values=idx_strs)
                        self.lr_front_cam.configure(values=idx_strs)
                    else:
                        self.lr_cam_scan_lbl.configure(text="No cameras found", text_color=STATUS_ERR)
                self.after(0, _apply)
            except Exception as e:
                self.after(0, lambda err=str(e): self.lr_cam_scan_lbl.configure(text=f"Error: {err}", text_color=STATUS_ERR))

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_capture_camera_preview(self, cam_idx: int, target_lbl: ctk.CTkLabel, name: str):
        target_lbl.configure(image=self._lr_blank_cam_img, text=f"Capturing {name}...", text_color=STATUS_WARN)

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
                    cap = cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW) if platform.system() == "Windows" else cv2.VideoCapture(cam_idx)
                    if not cap.isOpened():
                        cap.release()
                        cap = cv2.VideoCapture(cam_idx)
                    if cap.isOpened():
                        res_parts = self.lr_res_combo.get().lower().split("x")
                        req_w = int(res_parts[0]) if len(res_parts) == 2 else 640
                        req_h = int(res_parts[1]) if len(res_parts) == 2 else 480
                        cap.set(cv2.CAP_PROP_FRAME_WIDTH, req_w)
                        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, req_h)
                        if self.lr_mjpg_chk.get():
                            cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
                        for _ in range(5):
                            cap.grab()
                        ret, frame = cap.read()
                        if ret and frame is not None:
                            h, w = frame.shape[:2]
                            info_txt = f"{name} (Cam {cam_idx}): {w}x{h} OK"
                            img_pil = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                        else:
                            err_txt = f"{name} (Cam {cam_idx}): frame read failed"
                    else:
                        err_txt = f"{name} (Cam {cam_idx}): busy/unplugged"
                except Exception as e:
                    err_txt = f"{name} (Cam {cam_idx}): {e}"
                finally:
                    if cap is not None:
                        cap.release()

            def _apply():
                if not self.winfo_exists():
                    return
                if img_pil is not None:
                    ctk_img = ctk.CTkImage(light_image=img_pil, dark_image=img_pil, size=(190, 108))
                    prev_img = self._lr_cam_images.get(name)
                    self._lr_cam_images[name] = ctk_img
                    target_lbl.configure(image=ctk_img, text="")
                    del prev_img
                    self.lr_cam_scan_lbl.configure(text=info_txt, text_color=STATUS_OK)
                    self._lr_log(f"[Camera ✓] {info_txt}")
                else:
                    target_lbl.configure(image=self._lr_blank_cam_img, text=err_txt, text_color=STATUS_ERR)
                    self.lr_cam_scan_lbl.configure(text=err_txt, text_color=STATUS_ERR)
                    self._lr_log(f"[Camera ✗] {err_txt}")

            self.after(0, _apply)

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_test_top_camera(self):
        self._lr_capture_camera_preview(self._parse_cam_index(self.lr_top_cam, 0), self.lr_top_prev_lbl, "Top Cam")

    def _lr_test_wrist_camera(self):
        self._lr_capture_camera_preview(self._parse_cam_index(self.lr_wrist_cam, 2), self.lr_wrist_prev_lbl, "Wrist Cam")

    def _lr_test_front_camera(self):
        self._lr_capture_camera_preview(self._parse_cam_index(self.lr_front_cam, 3), self.lr_front_prev_lbl, "Front Cam")

    def _lr_test_both_cameras(self):
        self._lr_test_top_camera()
        self._lr_test_wrist_camera()
        if self.lr_front_enable_chk.get():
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
            slots.append(("Top Cam", self._parse_cam_index(self.lr_top_cam, 0)))
        if self.lr_wrist_enable_chk.get():
            slots.append(("Wrist Cam", self._parse_cam_index(self.lr_wrist_cam, 2)))
        if self.lr_front_enable_chk.get():
            slots.append(("Front Cam", self._parse_cam_index(self.lr_front_cam, 3)))
        if not slots:
            slots = [("Top Cam", 0), ("Wrist Cam", 2)]
        res_parts = self.lr_res_combo.get().lower().split("x")
        req_w = int(res_parts[0]) if len(res_parts) == 2 else 640
        req_h = int(res_parts[1]) if len(res_parts) == 2 else 480
        self._lr_live_win = LocalLiveCamerasWindow(
            self, cam_slots=slots, width=req_w, height=req_h,
            use_mjpg=bool(self.lr_mjpg_chk.get()),
            on_closed=lambda: setattr(self, "_lr_live_win", None),
        )

    def _lr_swap_ports(self):
        fp, lp = self.lr_follower_port.get(), self.lr_leader_port.get()
        self.lr_follower_port.set(lp)
        self.lr_leader_port.set(fp)
        self._lr_log(f"[Ports] Swapped: Follower={lp}, Leader={fp}")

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
        self._lr_log(f"[Sync] Follower={self.lr_follower_port.get()}, Leader={self.lr_leader_port.get()}")

    def _lr_set_train_preset(self, steps: int, batch: int):
        self.lr_steps_entry.delete(0, "end")
        self.lr_steps_entry.insert(0, str(steps))
        self.lr_batch_combo.set(str(batch))
        self._lr_log(f"[Preset] Steps={steps}, Batch={batch}")

    def _lr_refresh_calibration_cache(self):
        profiles = self.lerobot_runner.scan_calibration_profiles()
        f_ids = profiles.get("follower_ids", [])
        l_ids = profiles.get("leader_ids", [])
        if hasattr(self, "pi_panel"):
            self.pi_panel.refresh_local_assets()
        self.lr_calib_status_lbl.configure(
            text=f"LeRobot Calibration Cache: Follower={len(f_ids)}, Leader={len(l_ids)}",
            text_color=STATUS_OK if (f_ids or l_ids) else TEXT_MUTED,
        )
        if hasattr(self, "lr_rollout_calib_combo"):
            cur = self.lr_rollout_calib_combo.get().strip()
            choices = list(f_ids)
            if cur and cur not in choices:
                choices.insert(0, cur)
            if not choices:
                choices = ["arm1_conference"]
            self.lr_rollout_calib_combo.configure(values=choices)
            if not cur:
                self.lr_rollout_calib_combo.set(choices[0])

    def _lr_refresh_rollout_hw(self):
        self._refresh_ports()
        self._lr_refresh_calibration_cache()
        self._lr_log(f"[Rollout HW] Refreshed ports & calibration cache.")

    def _lr_copy_hw_to_rollout(self):
        self.lr_rollout_port_combo.set(self.lr_follower_port.get().strip())
        self.lr_rollout_calib_combo.set(self.lr_follower_id.get().strip() or "arm1_conference")
        for src, dst in (
            (self.lr_top_enable_chk, self.lr_rollout_top_chk),
            (self.lr_wrist_enable_chk, self.lr_rollout_wrist_chk),
            (self.lr_front_enable_chk, self.lr_rollout_front_chk),
        ):
            dst.select() if src.get() else dst.deselect()
        self.lr_rollout_top_cam.set(self.lr_top_cam.get())
        self.lr_rollout_wrist_cam.set(self.lr_wrist_cam.get())
        self.lr_rollout_front_cam.set(self.lr_front_cam.get())
        self._lr_log("[Rollout HW] Copied port, calib ID, and cameras from Record settings.")

    def _lr_refresh_models(self):
        models = self.lerobot_runner.list_available_models()
        self._available_models_map.clear()
        names = []
        for m in models:
            label = f"{m['name']} ({m['path']})"
            self._available_models_map[label] = m["path"]
            names.append(label)
        if not names:
            names = ["outputs/train/act_so101_conference_cube"]
            self._available_models_map[names[0]] = str(self.lerobot_runner.outputs_dir / "act_so101_conference_cube")
        self.lr_model_combo.configure(values=names)
        self.lr_model_combo.set(names[0])
        if hasattr(self, "pi_panel"):
            self.pi_panel.refresh_local_assets()

    def _lr_browse_checkpoint(self):
        folder = filedialog.askdirectory(title="Select Policy Checkpoint Folder")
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
            self._lr_log(f"[Checkpoint] {resolved} ({msg})")

    def _lr_sync_leader_zero_to_follower(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("Sync Leader↔Follower Zero")
        l_port = self.lerobot_profile["leader_port"]
        f_port = self.lerobot_profile["follower_port"]
        l_id = self.lerobot_profile["leader_id"]
        f_id = self.lerobot_profile["follower_id"]

        def _worker():
            try:
                from lerobot.robots.so_follower.config_so_follower import SO101FollowerConfig
                from lerobot.robots.utils import make_robot_from_config
                from lerobot.teleoperators.utils import make_teleoperator_from_config
                from lerobot.utils.import_utils import register_third_party_plugins
                try:
                    from lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig
                except ImportError:
                    from lerobot_teleoperator_esp32_leader.lerobot_teleoperator_esp32_leader import ESP32AS5600LeaderConfig

                register_third_party_plugins()
                l = make_teleoperator_from_config(ESP32AS5600LeaderConfig(port=l_port, id=l_id))
                l.connect(calibrate=False)
                r = make_robot_from_config(SO101FollowerConfig(port=f_port, id=f_id))
                r.bus.connect()
                # Use unwrapped continuous positions (NEVER raw 0..4095!) so cross-zero J4/J5 never wraps by 4096!
                cont_l = l.get_continuous_positions()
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
                    mid = float(cont_l[m]) - (deg * 4095.0 / 360.0)
                    # Keep mid inside the calibrated [range_min, range_max] turn so 0/4096 seam never causes a 360° jump
                    r_mid = 0.5 * (float(cal_data[m].get("range_min", 0)) + float(cal_data[m].get("range_max", 4095)))
                    k_turn = round((r_mid - mid) / 4096.0)
                    mid += k_turn * 4096.0
                    cal_data[m]["homing_offset"] = int(round(2047.0 - mid))
                    if m == "wrist_roll":
                        cal_data[m]["range_min"] = 0
                        cal_data[m]["range_max"] = 4095
                cal_path.parent.mkdir(parents=True, exist_ok=True)
                cal_path.write_text(json.dumps(cal_data, indent=4), encoding="utf-8")
                self._lr_log(f"[Sync Zero ✓] Leader ({l_port}) matched to Follower ({f_port})!")
                self.after(0, lambda: self.status_lbl.configure(text="🎯 Leader zero synced to Follower!", text_color=STATUS_OK))
            except Exception as e:
                self._lr_log(f"[Sync Zero ✗] {e}")
                self.after(0, lambda err=str(e): self.status_lbl.configure(text=f"Sync error: {err}", text_color=STATUS_ERR))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_teleop_response_mode_changed(self, choice: str):
        self.teleop_response_mode = choice
        esp_mode = {"Zero-Lag (Direct)": "direct", "Fast (Light 1€)": "fast", "Smooth (EMA)": "smooth"}.get(choice, "direct")
        for arm in self.leader_arms:
            if arm.esp32_driver is not None:
                arm.esp32_driver.set_filter_mode(esp_mode)
        self._lr_log(f"[Teleop Mode] {choice}")

    def _get_lerobot_calib_paths(self) -> Dict[str, Path]:
        base = Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration"
        f_id = self.lerobot_profile.get("follower_id", "arm1_conference")
        l_id = self.lerobot_profile.get("leader_id", "leader1_conference")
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
            msg = f"💾 Backed up ({', '.join(copied)}) -> {bdir.name}"
            self._lr_log(f"[Calib Backup ✓] {msg}")
            if not silent:
                self.status_lbl.configure(text=msg, text_color=STATUS_OK)
            return bdir
        if not silent:
            self.status_lbl.configure(text="No LeRobot calibration files found for current IDs.", text_color=STATUS_WARN)
        return None

    def _lr_restore_calibration(self):
        import shutil
        broot = self.root_dir / "config" / "calibration_backups"
        broot.mkdir(parents=True, exist_ok=True)
        chosen = filedialog.askdirectory(title="Select Calibration Backup Folder", initialdir=str(broot))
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
            msg = f"♻️ Restored: {', '.join(restored)}"
            self._lr_log(f"[Calib Restore ✓] {msg}")
            self.status_lbl.configure(text=msg, text_color=STATUS_OK)
            self._lr_refresh_calibration_cache()
        else:
            messagebox.showwarning("Restore Calibration", "No matching calibration JSON files found in selected folder.")

    def _lr_open_live_calib_check(self):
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
        win.title("Live Calibration Check — RoboStudio V10")
        win.geometry("620x400")
        win.configure(fg_color=BG_MAIN)
        self._calib_check_win = win
        self._calib_check_running = True

        ctk.CTkLabel(win, text="Leader vs Follower Real-Time Calibration Delta", font=ctk.CTkFont(size=13, weight="bold"), text_color=TEXT_PRIMARY).pack(pady=(12, 4))
        status_var = ctk.CTkLabel(win, text="Connecting...", font=ctk.CTkFont(size=11), text_color=STATUS_WARN)
        status_var.pack(pady=(0, 8))

        tbl = ctk.CTkFrame(win, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        tbl.pack(fill="both", expand=True, padx=16, pady=6)
        for c, h in enumerate(["Joint", "Leader", "Follower", "Delta", "Status"]):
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
        ctk.CTkButton(win, text="Close & Release Ports", fg_color=ACCENT_RED, hover_color=HOVER_RED, height=32, command=_on_close).pack(pady=(6, 12))

        l_port, f_port = self.lerobot_profile["leader_port"], self.lerobot_profile["follower_port"]
        l_id, f_id = self.lerobot_profile["leader_id"], self.lerobot_profile["follower_id"]

        def _worker():
            leader = follower = None
            try:
                from lerobot.robots.so_follower.config_so_follower import SO101FollowerConfig
                from lerobot.robots.utils import make_robot_from_config
                from lerobot.teleoperators.utils import make_teleoperator_from_config
                from lerobot.utils.import_utils import register_third_party_plugins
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
                self.after(0, lambda: status_var.configure(text=f"Connected: {l_port} ↔ {f_port}", text_color=STATUS_OK))
                while self._calib_check_running and win.winfo_exists():
                    l_act = leader.get_action()
                    f_obs = follower.bus.sync_read("Present_Position")
                    snap = [(jn, float(l_act.get(f"{jn}.pos", 0.0)), float(f_obs.get(jn, 0.0))) for jn in joint_names]

                    def _upd(s=snap):
                        if not self._calib_check_running or not win.winfo_exists():
                            return
                        for jn, lv, fv in s:
                            diff = abs(lv - fv)
                            ll, fl, dl, sl = row_widgets[jn]
                            u = "%" if jn == "gripper" else "°"
                            ll.configure(text=f"{lv:6.1f}{u}")
                            fl.configure(text=f"{fv:6.1f}{u}")
                            dl.configure(text=f"{diff:5.1f}{u}")
                            col = STATUS_OK if diff < 5.0 else (STATUS_WARN if diff < 15.0 else STATUS_ERR)
                            dl.configure(text_color=col)
                            sl.configure(text="OK ✓" if diff < 5.0 else ("Minor" if diff < 15.0 else "Check!"), text_color=col)
                    self.after(0, _upd)
                    time.sleep(0.09)
            except Exception as e:
                self.after(0, lambda err=str(e): status_var.configure(text=f"Error: {err}", text_color=STATUS_ERR) if win.winfo_exists() else None)
            finally:
                if leader is not None:
                    try: leader.disconnect()
                    except Exception: pass
                if follower is not None:
                    try: follower.bus.disconnect()
                    except Exception: pass

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_verify_dataset(self):
        self._sync_lerobot_profile_from_ui()
        ds_name = Path(self.lerobot_profile["repo_id"].strip().replace(" ", "_")).name
        ds_path = self.lerobot_runner.datasets_dir / ds_name
        if not ds_path.exists() and self.lerobot_runner.datasets_dir.exists():
            dirs = sorted([d for d in self.lerobot_runner.datasets_dir.iterdir() if d.is_dir()], key=lambda p: p.stat().st_mtime, reverse=True)
            ds_path = dirs[0] if dirs else None
        if ds_path is None or not ds_path.exists():
            self._lr_log("[Verify] No dataset found inside datasets/.")
            return
        self._lr_log(f"[Verify] Inspecting {ds_path.name}...")

        def _worker():
            ok, report, _ = verify_dataset(ds_path, preview_out_dir=self.lerobot_runner.exports_dir / "dataset_preview")
            self._lr_log(report)
            self.after(0, lambda: self.status_lbl.configure(text=f"Dataset verification complete ({ds_path.name})", text_color=STATUS_OK if ok else STATUS_ERR))

        threading.Thread(target=_worker, daemon=True).start()

    def _lr_copy_cloud_train_cmd(self):
        self._sync_lerobot_profile_from_ui()
        cmd_str = self.lerobot_runner.build_cloud_train_command(
            repo_id=self.lerobot_profile["repo_id"],
            batch_size=32,
            steps=25000,
            save_freq=5000,
            log_freq=200,
            enable_lighting_aug=bool(self.lerobot_profile.get("lighting_aug", True)),
        )
        try:
            self.clipboard_clear()
            self.clipboard_append(cmd_str)
            self.update()
        except Exception:
            pass
        self._lr_log(f"[Cloud GPU Cmd Copied ✓]\n{cmd_str}")
        self.status_lbl.configure(text="☁️ Copied Cloud GPU training command to clipboard!", text_color=STATUS_INFO)

    def _lr_launch_calibrate_follower(self):
        self._sync_lerobot_profile_from_ui()
        f_id = self.lerobot_profile["follower_id"]
        cal_file = self._get_lerobot_calib_paths()["follower"]
        if cal_file.exists():
            if not messagebox.askyesno(f"Recalibrate {f_id}?", f"Calibration file {cal_file.name} already exists.\nAn automatic backup will be saved before continuing. Proceed?"):
                return
            self._lr_backup_calibration(silent=True)
        self._safe_handoff_ports_for_lerobot("LeRobot Calibrate Follower")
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
            arm_id=f_id,
            arm_type=self.lerobot_profile["arm_type"],
        )
        self.lerobot_runner.run_command_in_terminal(
            cmd, window_title="LeRobot Calibrate Follower",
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
            cmd, window_title="LeRobot Calibrate Leader",
            on_finished=lambda rc: self.after(0, self._lr_refresh_calibration_cache),
        )

    def _lr_launch_teleop(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("LeRobot Live Teleop")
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
        self.lerobot_runner.run_command_in_terminal(cmd, window_title="LeRobot Teleop")

    def _lr_launch_record(self):
        self._sync_lerobot_profile_from_ui()
        self._safe_handoff_ports_for_lerobot("LeRobot Dataset Recording")
        manual_step = bool(self.lr_manual_step_chk.get())
        ep_time = 600 if manual_step else self.lerobot_profile["episode_time_s"]
        rst_time = 600 if manual_step else self.lerobot_profile["reset_time_s"]

        reserved = set()
        if self.lerobot_profile["enable_top_cam"]:
            reserved.add(int(self.lerobot_profile["top_cam_index"]))
        if self.lerobot_profile["enable_wrist_cam"]:
            reserved.add(int(self.lerobot_profile["wrist_cam_index"]))
        if self.lerobot_profile["enable_front_cam"]:
            reserved.add(int(self.lerobot_profile["front_cam_index"]))

        # Auto-start B-Roll video recording if enabled and camera is distinct
        auto_vid = None
        if hasattr(self, "video_panel"):
            tag = f"record_{Path(self.lerobot_profile['repo_id']).name}"
            auto_vid = self.video_panel.maybe_auto_start(tag=tag, reserved_cams=reserved)
            if auto_vid:
                self._lr_log(f"[Auto-Video ●] Recording external camera -> {auto_vid}")

        cmd = self.lerobot_runner.build_record_command(
            follower_port=self.lerobot_profile["follower_port"],
            leader_port=self.lerobot_profile["leader_port"],
            follower_id=self.lerobot_profile["follower_id"],
            leader_id=self.lerobot_profile["leader_id"],
            arm_type=self.lerobot_profile["arm_type"],
            leader_type=self.lerobot_profile.get("leader_type"),
            top_cam_idx=self.lerobot_profile["top_cam_index"],
            wrist_cam_idx=self.lerobot_profile["wrist_cam_index"],
            front_cam_idx=self.lerobot_profile["front_cam_index"],
            width=self.lerobot_profile["cam_width"],
            height=self.lerobot_profile["cam_height"],
            fps=self.lerobot_profile["fps"],
            use_mjpg=self.lerobot_profile["use_mjpg"],
            enable_top_cam=self.lerobot_profile["enable_top_cam"],
            enable_wrist_cam=self.lerobot_profile["enable_wrist_cam"],
            enable_front_cam=self.lerobot_profile["enable_front_cam"],
            repo_id=self.lerobot_profile["repo_id"],
            single_task=self.lerobot_profile["single_task"],
            num_episodes=self.lerobot_profile["num_episodes"],
            episode_time_s=ep_time,
            reset_time_s=rst_time,
            push_to_hub=self.lerobot_profile["push_to_hub"],
            display_data=self.lerobot_profile["display_data"],
            resume=bool(self.lr_resume_rec_chk.get()),
        )

        def _on_rec_done(_rc: int):
            if auto_vid and hasattr(self, "video_panel"):
                saved = self.video_panel.maybe_auto_stop()
                if saved:
                    self._lr_log(f"[Auto-Video ✓] Finalized MP4: {saved}")

        self.lerobot_runner.run_command_in_terminal(
            cmd, window_title="LeRobot Dataset Recording",
            on_finished=lambda rc: self.after(0, lambda: _on_rec_done(rc)),
        )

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
            enable_lighting_aug=bool(self.lerobot_profile.get("lighting_aug", True)),
        )
        self.lerobot_runner.run_command_in_terminal(
            cmd, window_title="LeRobot ACT Policy Training",
            on_finished=lambda rc: self.after(0, self._lr_refresh_models),
        )

    def _lr_launch_rollout(self):
        self._sync_lerobot_profile_from_ui()
        selected = self.lr_model_combo.get().strip()
        policy_path = self._available_models_map.get(selected, selected)
        if "(" in policy_path and policy_path.endswith(")"):
            policy_path = policy_path.split("(")[-1][:-1].strip()
        if not Path(policy_path).exists():
            msg = f"Model path not found: {policy_path}"
            self._lr_log(msg)
            self.status_lbl.configure(text=msg, text_color=STATUS_ERR)
            return

        en_top = bool(self.lerobot_profile.get("rollout_enable_top_cam", True))
        en_wrist = bool(self.lerobot_profile.get("rollout_enable_wrist_cam", True))
        en_front = bool(self.lerobot_profile.get("rollout_enable_front_cam", False))
        if not (en_top or en_wrist or en_front):
            self.status_lbl.configure(text="Enable at least one camera for rollout!", text_color=STATUS_ERR)
            return

        r_port = self.lerobot_profile.get("rollout_follower_port", self.lerobot_profile["follower_port"])
        r_calib = self.lerobot_profile.get("rollout_follower_id", self.lerobot_profile["follower_id"])
        t_idx = int(self.lerobot_profile.get("rollout_top_cam_index", 0))
        w_idx = int(self.lerobot_profile.get("rollout_wrist_cam_index", 2))
        f_idx = int(self.lerobot_profile.get("rollout_front_cam_index", 3))

        reserved = set()
        if en_top: reserved.add(t_idx)
        if en_wrist: reserved.add(w_idx)
        if en_front: reserved.add(f_idx)

        self._safe_handoff_ports_for_lerobot("LeRobot Autonomous Policy Rollout")

        auto_vid = None
        if hasattr(self, "video_panel"):
            auto_vid = self.video_panel.maybe_auto_start(tag=f"rollout_{Path(policy_path).name}", reserved_cams=reserved)
            if auto_vid:
                self._lr_log(f"[Auto-Video ●] Recording rollout video -> {auto_vid}")

        policy_type = "act"
        try:
            cfg_json = Path(policy_path) / "config.json"
            if cfg_json.exists():
                policy_type = str(json.loads(cfg_json.read_text(encoding="utf-8")).get("type", "act")).lower()
        except Exception:
            pass

        raw_te = str(self.lerobot_profile.get("rollout_temporal_ensemble", "")).strip()
        te_coeff: Optional[float] = None
        if raw_te and raw_te.lower() not in ("off", "none", "0"):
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

        def _on_roll_done(_rc: int):
            if auto_vid and hasattr(self, "video_panel"):
                saved = self.video_panel.maybe_auto_stop()
                if saved:
                    self._lr_log(f"[Auto-Video ✓] Finalized MP4: {saved}")

        self.lerobot_runner.run_command_in_terminal(
            cmd, window_title="LeRobot Autonomous Policy Rollout",
            on_finished=lambda rc: self.after(0, lambda: _on_roll_done(rc)),
        )

    def _lr_pack_cloud_zip(self):
        self._sync_lerobot_profile_from_ui()
        ok, msg, _ = self.lerobot_runner.pack_dataset_to_zip(self.lerobot_profile["repo_id"])
        self._lr_log(f"[Cloud Packager] {msg}")
        self.status_lbl.configure(text=msg, text_color=STATUS_OK if ok else STATUS_ERR)

    def _lr_stop_all_processes(self):
        cnt = self.lerobot_runner.terminate_active_processes()
        if hasattr(self, "video_panel"):
            self.video_panel.maybe_auto_stop()
        self.status_lbl.configure(text=f"⏹ Stopped {cnt} LeRobot terminal process(es).", text_color=STATUS_WARN)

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
            self._lr_log(f"[!] Could not open folder: {e}")

    # =========================================================
    # TAB 8: ESP32 Firmware Editor & Uploader
    # =========================================================
    def _build_esp32_firmware_tab(self):
        scroll = self.scroll_guard.register(ctk.CTkScrollableFrame(self.tab_esp32_fw, fg_color="transparent"))
        scroll.pack(fill="both", expand=True, padx=6, pady=6)

        self.esp_pio_dir = r"D:\projekt\ARM\incoder arm\test2"
        self.esp_fw_path = os.path.join(self.esp_pio_dir, "src", "main.cpp")
        self.esp_local_mirror = str(self.root_dir / "firmware" / "esp32_as5600_leader" / "main.cpp")
        self.esp_pio_exe = os.path.join(os.environ.get("USERPROFILE", ""), ".platformio", "penv", "Scripts", "pio.exe")

        top = ctk.CTkFrame(scroll, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        top.pack(fill="x", padx=6, pady=(4, 6))

        ctk.CTkLabel(top, text="ESP32 Port:", font=ctk.CTkFont(weight="bold")).pack(side="left", padx=(12, 6), pady=8)
        fw_ports = list(self.detected_ports)
        if "COM41" not in fw_ports:
            fw_ports.insert(0, "COM41")
        self.esp_fw_port_var = ctk.StringVar(value="COM41")
        self.esp_fw_port_combo = ctk.CTkComboBox(top, values=fw_ports, variable=self.esp_fw_port_var, width=105)
        self.esp_fw_port_combo.pack(side="left", padx=4)

        ctk.CTkButton(top, text="Load", width=86, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, text_color=TEXT_PRIMARY, command=self._esp_fw_load).pack(side="left", padx=4)
        ctk.CTkButton(top, text="Save", width=86, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL, command=self._esp_fw_save).pack(side="left", padx=4)
        self.esp_upload_btn = ctk.CTkButton(top, text="Build & Upload ESP32", width=175, fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE, font=ctk.CTkFont(weight="bold"), command=self._esp_fw_upload)
        self.esp_upload_btn.pack(side="left", padx=8)
        self.esp_fw_status = ctk.CTkLabel(top, text="Ready (COM41)", text_color=STATUS_INFO)
        self.esp_fw_status.pack(side="right", padx=12)

        body = ctk.CTkFrame(scroll, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=6, pady=4)
        body.grid_columnconfigure(0, weight=3)
        body.grid_columnconfigure(1, weight=2)

        ed_card = ctk.CTkFrame(body, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ed_card.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        ctk.CTkLabel(ed_card, text="Firmware Source (main.cpp)", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_editor = ctk.CTkTextbox(ed_card, height=440, font=ctk.CTkFont(family="Consolas", size=12), fg_color=INPUT_BG, text_color=TEXT_PRIMARY)
        self.esp_fw_editor.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        log_card = ctk.CTkFrame(body, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        log_card.grid(row=0, column=1, sticky="nsew", padx=(4, 0))
        ctk.CTkLabel(log_card, text="PlatformIO Build / Upload Output", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_MUTED).pack(anchor="w", padx=10, pady=(8, 4))
        self.esp_fw_log = ctk.CTkTextbox(log_card, height=440, font=ctk.CTkFont(family="Consolas", size=11), fg_color=INPUT_BG, text_color=STATUS_INFO)
        self.esp_fw_log.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        self._esp_fw_load()

    def _esp_fw_append_log(self, msg: str):
        self.esp_fw_log.insert("end", msg + "\n")
        self.esp_fw_log.see("end")

    def _esp_fw_load(self):
        target = self.esp_fw_path if os.path.exists(self.esp_fw_path) else self.esp_local_mirror
        if os.path.exists(target):
            try:
                code = Path(target).read_text(encoding="utf-8")
                self.esp_fw_editor.delete("1.0", "end")
                self.esp_fw_editor.insert("1.0", code)
                self._esp_fw_append_log(f"[✓] Loaded: {target}")
            except Exception as e:
                self._esp_fw_append_log(f"[✗] Load error: {e}")
        else:
            self._esp_fw_append_log(f"[!] Not found: {target}")

    def _esp_fw_save(self):
        code = self.esp_fw_editor.get("1.0", "end-1c")
        try:
            if os.path.exists(os.path.dirname(self.esp_fw_path)):
                Path(self.esp_fw_path).write_text(code, encoding="utf-8")
            Path(self.esp_local_mirror).parent.mkdir(parents=True, exist_ok=True)
            Path(self.esp_local_mirror).write_text(code, encoding="utf-8")
            self._esp_fw_append_log("[✓] Saved firmware.")
            self.esp_fw_status.configure(text="Saved ✓", text_color=STATUS_OK)
        except Exception as e:
            self._esp_fw_append_log(f"[✗] Save error: {e}")

    def _esp_fw_upload(self):
        self._esp_fw_save()
        port = self.esp_fw_port_var.get().strip() or "COM41"
        self.esp_upload_btn.configure(state="disabled")
        self.esp_fw_status.configure(text=f"Uploading to {port}...", text_color=STATUS_WARN)

        was_connected_arms = []
        if hasattr(self, "posing_panel"):
            self.posing_panel.release_ports(port)
        for arm in self.leader_arms:
            if arm.is_connected and arm.port.upper() == port.upper():
                was_connected_arms.append(arm)
                arm.is_connected = False
                esp, arm.esp32_driver = arm.esp32_driver, None
                bus, arm.bus = arm.bus, None
                if esp: esp.close()
                if bus: bus.close()
        self._refresh_arm_cards()

        def _worker():
            pio_cmd = self.esp_pio_exe if os.path.exists(self.esp_pio_exe) else "pio"
            cmd = [pio_cmd, "run", "-d", self.esp_pio_dir, "-t", "upload", "--upload-port", port]
            self.after(0, lambda: self._esp_fw_append_log(f"[*] {' '.join(cmd)}"))
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in proc.stdout:
                    ln = line.rstrip()
                    if ln:
                        self.after(0, lambda s=ln: self._esp_fw_append_log(s))
                rc = proc.wait()
                self.after(0, lambda ok=(rc == 0): self._esp_fw_on_upload_done(ok, port, was_connected_arms))
            except Exception as e:
                self.after(0, lambda err=str(e): self._esp_fw_append_log(f"[✗] PlatformIO error: {err}"))
                self.after(0, lambda: self._esp_fw_on_upload_done(False, port, was_connected_arms))

        threading.Thread(target=_worker, daemon=True).start()

    def _esp_fw_on_upload_done(self, ok: bool, port: str, was_connected_arms: list):
        self.esp_upload_btn.configure(state="normal")
        if ok:
            self._esp_fw_append_log(f"[✓] Uploaded to {port}!")
            self.esp_fw_status.configure(text=f"Uploaded ({port}) ✓", text_color=STATUS_OK)
            if was_connected_arms:
                self.after(1500, lambda: self._reconnect_esp32_arms(was_connected_arms))
        else:
            self._esp_fw_append_log(f"[✗] Upload failed on {port}.")
            self.esp_fw_status.configure(text=f"Failed ({port})", text_color=STATUS_ERR)

    def _reconnect_esp32_arms(self, arms_list: list):
        for arm in arms_list:
            if arm.source_mode == "ESP32 Encoder":
                arm.esp32_driver = ESP32EncoderLeader(arm.port, self.motor_ids, baudrate=115200)
                if arm.esp32_driver.connect():
                    arm.is_connected = True
        self._refresh_arm_cards()

    # =========================================================
    # Non-Blocking Hardware Sync Engine & Zero-Lag UI Refresh
    # =========================================================
    def _refresh_ports(self):
        self.detected_ports = get_available_ports()
        if "COM41" not in self.detected_ports:
            self.detected_ports.insert(0, "COM41")
        self._refresh_arm_cards()
        for combo in (self.prog_port_combo, self.lr_follower_port, self.lr_leader_port, self.esp_fw_port_combo):
            combo.configure(values=self.detected_ports)
        if hasattr(self, "lr_rollout_port_combo"):
            cur_rp = self.lr_rollout_port_combo.get().strip()
            rp_vals = list(self.detected_ports)
            if cur_rp and cur_rp not in rp_vals:
                rp_vals.insert(0, cur_rp)
            self.lr_rollout_port_combo.configure(values=rp_vals)
        if hasattr(self, "posing_panel"):
            self.posing_panel.refresh_ports(self.detected_ports)

    def toggle_connect_all(self):
        if self._connecting:
            return
        if not self.is_connected:
            self._connecting = True
            self.top_connect_btn.configure(state="disabled", text="Connecting...")
            self.status_lbl.configure(text="● Connecting hardware ports...", text_color=STATUS_WARN)

            def _connect_worker():
                all_arms = self.leader_arms + self.follower_arms
                connected_any = False
                for arm in all_arms:
                    if hasattr(self, "posing_panel") and self.posing_panel.ctrl.is_connected and self.posing_panel.ctrl.port.upper() == arm.port.upper():
                        self.after(0, lambda p=arm.port: self.posing_panel.release_ports(p))
                        time.sleep(0.25)
                    if arm.arm_type == "Leader" and arm.source_mode == "ESP32 Encoder":
                        drv = ESP32EncoderLeader(arm.port, self.motor_ids, baudrate=115200)
                        if drv.connect():
                            arm.esp32_driver = drv
                            arm.is_connected = True
                            arm.torque_enabled = False
                            connected_any = True
                        else:
                            arm.is_connected = False
                            arm.esp32_driver = None
                    else:
                        bus = FeetechBus(arm.port, baudrate=1000000, timeout=0.02)
                        if bus.connect():
                            arm.bus = bus
                            arm.is_connected = True
                            connected_any = True
                            bus.set_torque_all(self.motor_ids, enable=False)
                            arm.torque_enabled = False
                            for m in self.motor_ids:
                                bus.set_profile(m, speed=0, acc=254)
                                # Read actual live EEPROM limits & live position instead of wiping to 0..4095!
                                lim = bus.read_angle_limits(m)
                                if lim is not None and lim[1] > lim[0] + 40:
                                    arm.min_12bit[m], arm.max_12bit[m] = lim[0], lim[1]
                                else:
                                    arm.min_12bit[m], arm.max_12bit[m] = 0, 4095
                                p_now = bus.read_position(m)
                                if p_now is not None:
                                    arm.positions[m] = p_now
                                    arm.continuous_positions[m] = float(p_now)
                                    arm.filtered_targets[m] = float(p_now)
                                    arm.last_sent_targets[m] = p_now
                                    arm.mapped_targets[m] = p_now
                            bus.set_torque_limit(6, 350)  # Cap gripper torque to 35% to protect jaws
                            bus.start_telemetry_polling(self.motor_ids, hz=12.0)
                        else:
                            arm.is_connected = False
                            arm.bus = None

                def _done():
                    self._connecting = False
                    self.top_connect_btn.configure(state="normal")
                    if connected_any:
                        self.is_connected = True
                        self.top_connect_btn.configure(text=self.i18n.t("btn_disconnect"), fg_color=ACCENT_RED, hover_color=HOVER_RED)
                        self.top_teleop_btn.configure(state="normal")
                        self.status_lbl.configure(text="● Connected (Torque OFF) — Ready for Calibration / Telemetry", text_color=STATUS_INFO)
                    else:
                        self.top_connect_btn.configure(text=self.i18n.t("btn_connect"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE)
                        self.status_lbl.configure(text="✗ Failed to connect any arm. Check USB & 12V power.", text_color=STATUS_ERR)
                    self._refresh_arm_cards()
                    self._sync_arm_detail_controls_once()

                self.after(0, _done)

            threading.Thread(target=_connect_worker, daemon=True, name="v10-connect").start()
        else:
            self.emergency_stop()
            for arm in (self.leader_arms + self.follower_arms):
                if arm.bus: arm.bus.close()
                if arm.esp32_driver: arm.esp32_driver.close()
                arm.bus = None
                arm.esp32_driver = None
                arm.is_connected = False
                arm.torque_enabled = False
            self.is_connected = False
            self.top_connect_btn.configure(text=self.i18n.t("btn_connect"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE)
            self.top_teleop_btn.configure(state="disabled")
            self.status_lbl.configure(text=self.i18n.t("status_idle"), text_color=TEXT_MUTED)
            self._refresh_arm_cards()
            self._sync_arm_detail_controls_once()

    def toggle_teleop(self):
        if not self.teleop_active:
            if self.manual_control_active:
                self._set_manual_control_state(False)
            ref_leader = self.leader_arms[0] if self.leader_arms else None
            # Read fresh Leader positions first so home alignment has zero stale data
            if ref_leader and ref_leader.is_connected and ref_leader.source_mode == "ESP32 Encoder" and ref_leader.esp32_driver:
                cont_l = ref_leader.esp32_driver.read_continuous_positions()
                for m in self.motor_ids:
                    if m in cont_l:
                        ref_leader.continuous_positions[m] = float(cont_l[m])
                        ref_leader.positions[m] = int(round(cont_l[m])) % 4096

            for f_arm in self.follower_arms:
                if f_arm.is_connected and f_arm.bus:
                    # Pause telemetry polling first so read_position + sync_write have clean serial access
                    f_arm.bus.set_polling_paused(True)
                    cur_f_pos: Dict[int, int] = {}
                    for m in self.motor_ids:
                        f_p = f_arm.bus.read_position(m)
                        if f_p is None:
                            f_p = f_arm.positions.get(m, 2048)
                        f_p = max(0, min(4095, int(f_p)))
                        cur_f_pos[m] = f_p
                        f_arm.positions[m] = f_p

                    # Zero-Jump Safety: if not freshly zeroed in this session, lock home to current live pose!
                    # Even if already zeroed, unwrap Leader home_12bit to nearest 4096 turn so 0/4095 seam NEVER jumps!
                    if ref_leader:
                        for m in self.motor_ids:
                            l_c = int(round(ref_leader.continuous_positions.get(m, ref_leader.positions.get(m, 2048))))
                            if not f_arm.is_home_calibrated:
                                ref_leader.home_12bit[m] = l_c
                                f_arm.home_12bit[m] = cur_f_pos[m]
                                f_arm.zero_offsets[m] = cur_f_pos[m] - l_c
                            else:
                                # Align saved home_12bit to nearest 4096 wrap of current l_c
                                k_wrap = round((l_c - ref_leader.home_12bit.get(m, l_c)) / 4096.0)
                                ref_leader.home_12bit[m] = ref_leader.home_12bit.get(m, l_c) + int(k_wrap * 4096)
                            f_arm.filtered_targets[m] = float(cur_f_pos[m])
                            f_arm.last_sent_targets[m] = cur_f_pos[m]
                            f_arm.mapped_targets[m] = cur_f_pos[m]
                        f_arm.is_home_calibrated = True

                    for m in self.motor_ids:
                        f_arm.bus.set_profile(m, speed=0, acc=254)
                    f_arm.bus.set_torque_limit(6, 350)  # Gentle 35% gripper hold force
                    # CRITICAL ZERO-JUMP: write Goal_Position = live pose BEFORE enabling Torque!
                    f_arm.bus.sync_write_positions(cur_f_pos)
                    if not f_arm.torque_enabled:
                        f_arm.torque_enabled = True
                        f_arm.bus.set_torque_all(self.motor_ids, enable=True)
            self.teleop_active = True
            self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_stop"), fg_color=ACCENT_RED, hover_color=HOVER_RED)
        else:
            self.teleop_active = False
            for f_arm in self.follower_arms:
                if f_arm.bus:
                    f_arm.bus.set_polling_paused(False)
            self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_start"), fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN)

    def emergency_stop(self):
        self.teleop_active = False
        if self.manual_control_active:
            self._set_manual_control_state(False)
        self.lerobot_runner.terminate_active_processes()
        if hasattr(self, "video_panel"):
            self.video_panel.maybe_auto_stop()
        if hasattr(self, "pi_panel"):
            self.pi_panel.stop_all()
        if hasattr(self, "posing_panel"):
            self.posing_panel.emergency_stop()
        for arm in (self.leader_arms + self.follower_arms):
            arm.torque_enabled = False
            if arm.bus and arm.bus.is_open:
                arm.bus.set_torque_all(self.motor_ids, enable=False)
        self.top_teleop_btn.configure(text=self.i18n.t("btn_teleop_start"), fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN)
        self.status_lbl.configure(text="🚨 E-STOP: All torque disabled & processes halted!", text_color=STATUS_ERR)
        self._sync_arm_detail_controls_once()

    def _start_engine_threads(self):
        threading.Thread(target=self._multi_arm_sync_loop, daemon=True, name="v10-sync-loop").start()
        self._refresh_gui_loop()

    def _multi_arm_sync_loop(self):
        last_t = time.perf_counter()
        while not self.stop_requested:
            t0 = time.perf_counter()
            if self.is_connected:
                try:
                    for l_arm in self.leader_arms:
                        if not l_arm.is_connected:
                            continue
                        esp, bus = l_arm.esp32_driver, l_arm.bus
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
                                    l_arm.min_12bit[m] = min(l_arm.min_12bit[m], p)
                                    l_arm.max_12bit[m] = max(l_arm.max_12bit[m], p)

                    primary_leader = self.leader_arms[0] if self.leader_arms else None
                    if primary_leader and not self.manual_control_active:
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
                                raw_target = max(float(f_min), min(float(f_max), f_home + (l_cont - l_home) * dir_val * scale_val))

                                prev = f_arm.filtered_targets[m]
                                mode = self.teleop_response_mode
                                if mode == "Zero-Lag (Direct)":
                                    smoothed, max_step = raw_target, 350.0
                                elif mode == "Fast (Light 1€)":
                                    smoothed, max_step = (0.80 * raw_target + 0.20 * prev), 200.0
                                else:
                                    smoothed, max_step = (0.45 * raw_target + 0.55 * prev), 65.0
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

                    for f_arm in self.follower_arms:
                        f_bus = f_arm.bus
                        if f_arm.is_connected and f_bus:
                            for m in self.motor_ids:
                                p = f_bus.telemetry[m].position
                                f_arm.positions[m] = p
                                f_arm.continuous_positions[m] = float(p)
                                if f_arm.is_scanning_minmax:
                                    f_arm.min_12bit[m] = min(f_arm.min_12bit[m], p)
                                    f_arm.max_12bit[m] = max(f_arm.max_12bit[m], p)
                except Exception:
                    pass

            dt = time.perf_counter() - last_t
            last_t = time.perf_counter()
            if dt > 0:
                self.loop_hz = 0.9 * self.loop_hz + 0.1 * (1.0 / dt)
            time.sleep(max(0.002, 0.012 - (time.perf_counter() - t0)))

    def _sample_monitored_arm_telemetry(self) -> Optional[ArmSlotData]:
        sel_name = self.tel_arm_var.get()
        target_arm = next((a for a in (self.follower_arms + self.leader_arms) if a.name == sel_name), None)
        if not target_arm or not target_arm.is_connected:
            return target_arm

        now = time.perf_counter()
        if now - self._last_hist_push < 0.09:
            return target_arm
        self._last_hist_push = now

        if target_arm.bus and target_arm.bus.is_open:
            pos = {m: target_arm.bus.telemetry[m].position for m in self.motor_ids}
            load = {m: target_arm.bus.telemetry[m].load_pct for m in self.motor_ids}
            volt = {m: target_arm.bus.telemetry[m].voltage_v for m in self.motor_ids}
            curr = {m: target_arm.bus.telemetry[m].current_ma for m in self.motor_ids}
            temp = {m: target_arm.bus.telemetry[m].temperature_c for m in self.motor_ids}
            self.telemetry_history.push_sample(pos, load, volt, curr, temp)
        elif target_arm.esp32_driver is not None:
            pos = {m: target_arm.positions.get(m, 2048) for m in self.motor_ids}
            zeros = {m: 0.0 for m in self.motor_ids}
            self.telemetry_history.push_sample(pos, zeros, zeros, zeros, zeros)
        return target_arm

    def _refresh_gui_loop(self):
        if not self.winfo_exists():
            return

        if self.is_connected:
            st_key = "status_connected_teleop" if self.teleop_active else "status_connected_ready"
            self.status_lbl.configure(
                text=self.i18n.t(st_key, hz=self.loop_hz),
                text_color=STATUS_OK if self.teleop_active else STATUS_INFO,
            )

            # Always record rolling telemetry sample when connected
            target_arm = self._sample_monitored_arm_telemetry()

            # ONLY paint active tab widgets -> 10x smoother UI, zero freezing!
            if self._active_tab_key == "tab_arms":
                self._update_joint_live_readings_only()
            elif self._active_tab_key == "tab_telemetry":
                self._paint_telemetry_table(target_arm)
                self.graphs_panel.redraw()

            # Also redraw pop-out live graphs if open (for single-arm live monitoring!)
            if self._graph_popout_panel is not None:
                try:
                    if self._graph_popout_win and self._graph_popout_win.winfo_exists():
                        self._graph_popout_panel.redraw()
                except Exception:
                    pass

        delay_ms = 100 if self.is_connected else 300
        self.after(delay_ms, self._refresh_gui_loop)

    def _paint_telemetry_table(self, target_arm: Optional[ArmSlotData]):
        if not target_arm:
            return
        if target_arm.arm_type == "Leader" and target_arm.source_mode == "ESP32 Encoder" and target_arm.esp32_driver:
            for i, m in enumerate(self.motor_ids):
                lbl_ar, col_hex, st_b, agc_v, raw_a = target_arm.esp32_driver.get_magnet_health(m)
                pos_12 = target_arm.positions.get(m, 2048)
                row = self.tel_rows[i]
                row["stat"].configure(text="ONLINE" if raw_a >= 0 else "OFFLINE", text_color=STATUS_OK if raw_a >= 0 else STATUS_ERR)
                row["pos"].configure(text=f"Enc{i}: {pos_12:4d} ({raw_a})")
                row["bar"].set(max(0.0, min(1.0, pos_12 / 4095.0)))
                row["load"].configure(text=lbl_ar, text_color=col_hex)
                row["cur"].configure(text=f"AGC: {agc_v if agc_v >= 0 else '--'}")
                row["volt"].configure(text=f"ST: {hex(st_b) if st_b >= 0 else '--'}")
                row["temp"].configure(text="12-bit")
        elif target_arm.bus and target_arm.bus.is_open:
            for i, m in enumerate(self.motor_ids):
                tel = target_arm.bus.telemetry[m]
                row = self.tel_rows[i]
                if tel.online:
                    row["stat"].configure(text="ONLINE", text_color=STATUS_OK)
                    row["pos"].configure(text=f"{tel.position:4d} ({tel.angle_deg:5.1f}°)")
                    row["bar"].set(max(0.0, min(1.0, tel.position / 4095.0)))
                    row["load"].configure(text=f"{tel.load_pct:+6.1f} %", text_color=TEXT_PRIMARY)
                    row["cur"].configure(text=f"{tel.current_ma:6.1f} mA")
                    row["volt"].configure(text=f"{tel.voltage_v:4.1f} V")
                    row["temp"].configure(text=f"{tel.temperature_c:2d} °C")
                else:
                    row["stat"].configure(text="OFFLINE", text_color=TEXT_MUTED)

    def on_close(self):
        live_win = getattr(self, "_lr_live_win", None)
        if live_win is not None:
            try:
                if live_win.winfo_exists():
                    live_win.on_close()
            except Exception:
                pass
        if self._graph_popout_win is not None:
            try:
                if self._graph_popout_win.winfo_exists():
                    self._graph_popout_win.destroy()
            except Exception:
                pass
        if hasattr(self, "video_panel"):
            self.video_panel.shutdown()
        if hasattr(self, "pi_panel"):
            self.pi_panel.shutdown()
        if hasattr(self, "posing_panel"):
            self.posing_panel.shutdown()
        self.stop_requested = True
        self.emergency_stop()
        for arm in (self.leader_arms + self.follower_arms):
            if arm.bus: arm.bus.close()
            if arm.esp32_driver: arm.esp32_driver.close()
        self.destroy()


if __name__ == "__main__":
    app = RoboStudioV10()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
