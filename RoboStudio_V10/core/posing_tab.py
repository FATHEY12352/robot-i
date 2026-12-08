"""
Standalone Posing Recording (تقليد الحركات) UI Tab for RoboStudio V9.
Completely isolated from calibration_12bit.json and LeRobot training/eval calibration.
Calibration is injected directly into servo EEPROM (Homing_Offset + Min/Max limits).
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import customtkinter as ctk

from core.posing_recorder import POSING_MOTOR_IDS, PosingController, has_legacy_out_of_range
from core.theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_GREEN,
    ACCENT_PURPLE,
    ACCENT_RED,
    ACCENT_TEAL,
    BORDER_COLOR,
    BTN_NEUTRAL,
    CARD_BG,
    CARD_HEADER,
    HOVER_AMBER,
    HOVER_BLUE,
    HOVER_GREEN,
    HOVER_NEUTRAL,
    HOVER_PURPLE,
    HOVER_RED,
    HOVER_TEAL,
    INPUT_BG,
    STATUS_ERR,
    STATUS_INFO,
    STATUS_OK,
    STATUS_WARN,
    TEXT_MUTED,
    TEXT_PRIMARY,
)


JOINT_LABELS: List[str] = [
    "1. Base (القاعدة)",
    "2. Shoulder (الكتف)",
    "3. Elbow (الكوع)",
    "4. Wrist Pitch (المعصم)",
    "5. Wrist Roll (دوران)",
    "6. Gripper (الماسك)",
]


class PosingRecordingPanel(ctk.CTkFrame):
    """Embedded UI tab for EEPROM servo calibration, kinesthetic recording, and motion replay."""

    def __init__(
        self,
        parent: Any,
        root_dir: Path,
        detected_ports: Optional[List[str]] = None,
        scan_ports_cb: Optional[Callable[[], List[str]]] = None,
        release_port_cb: Optional[Callable[[str], None]] = None,
        status_callback: Optional[Callable[[str, str], None]] = None,
    ):
        super().__init__(parent, fg_color="transparent")
        self.root_dir = Path(root_dir)
        self.scan_ports_cb = scan_ports_cb
        self.release_port_cb = release_port_cb
        self.status_callback = status_callback

        self.calib_path = self.root_dir / "config" / "posing_calibration.json"
        self.recordings_dir = self.root_dir / "config" / "posing_recordings"
        self.ctrl = PosingController(self.calib_path, self.recordings_dir)

        self._ports: List[str] = list(detected_ports or ["COM1"])
        self._recordings_cache: List[Dict[str, Any]] = []
        self._rec_started_at: float = 0.0
        self._play_progress: tuple[float, float, int] = (0.0, 0.0, 0)
        self._poll_job: Optional[str] = None

        self._build_ui()
        self._refresh_calibration_badge()
        self._refresh_recordings_list()
        self._poll_job = self.after(60, self._ui_poll_loop)

    # -----------------------------------------------------------------
    # UI Layout
    # -----------------------------------------------------------------
    def _build_ui(self) -> None:
        # Top Connection Bar (COM port + Connect only — no profile clutter)
        top_bar = ctk.CTkFrame(
            self, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        top_bar.pack(fill="x", padx=8, pady=(6, 6))

        ctk.CTkLabel(
            top_bar,
            text="🎭 تقليد الحركات (Posing Recording)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=(12, 14), pady=8)

        ctk.CTkLabel(top_bar, text="بورت الذراع (COM):", font=ctk.CTkFont(size=11)).pack(side="left")
        self.port_combo = ctk.CTkComboBox(
            top_bar, values=self._ports or ["COM1"], width=125, height=28
        )
        self.port_combo.set(self._ports[0] if self._ports else "COM1")
        self.port_combo.pack(side="left", padx=(4, 4))

        ctk.CTkButton(
            top_bar,
            text="↻",
            width=30,
            height=28,
            fg_color=BTN_NEUTRAL,
            hover_color=HOVER_NEUTRAL,
            command=self._on_scan_ports,
        ).pack(side="left", padx=(0, 10))

        self.connect_btn = ctk.CTkButton(
            top_bar,
            text="🔌 اتصال بالذراع",
            width=145,
            height=30,
            fg_color=ACCENT_BLUE,
            hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._toggle_connect,
        )
        self.connect_btn.pack(side="left", padx=4)

        self.conn_badge = ctk.CTkLabel(
            top_bar,
            text="● غير متصل",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_MUTED,
        )
        self.conn_badge.pack(side="right", padx=12)

        # Two-column body
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=8, pady=(0, 6))
        body.grid_columnconfigure(0, weight=1)
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left_col = ctk.CTkFrame(body, fg_color="transparent")
        left_col.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        right_col = ctk.CTkFrame(body, fg_color="transparent")
        right_col.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        # --- Left Card 1: Clear 2-Step Hardware EEPROM Calibration ---
        cal_card = ctk.CTkFrame(
            left_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        cal_card.pack(fill="x", pady=(0, 6))

        cal_hdr = ctk.CTkFrame(cal_card, fg_color=CARD_HEADER, corner_radius=6)
        cal_hdr.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(
            cal_hdr,
            text="1️⃣ معايرة السيرفوهات (تُحقن مباشرة داخل ذاكرة الموتور EEPROM)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=10, pady=6)

        self.calib_badge = ctk.CTkLabel(
            cal_card,
            text="⚠ اتصل بالذراع لفحص حالة السيرفوهات",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=STATUS_WARN,
        )
        self.calib_badge.pack(anchor="w", padx=12, pady=(2, 2))

        ctk.CTkLabel(
            cal_card,
            text="الخطوة 1: ضع الذراع في المنتصف ← «ضبط المنتصف 2048» (يمنع التفاف الصفر) | الخطوة 2: «مسح الحدود Min/Max» ثم احفظ.",
            font=ctk.CTkFont(size=10),
            text_color=TEXT_MUTED,
        ).pack(anchor="w", padx=12, pady=(0, 6))

        cal_row1 = ctk.CTkFrame(cal_card, fg_color="transparent")
        cal_row1.pack(fill="x", padx=10, pady=(0, 5))

        self.center_btn = ctk.CTkButton(
            cal_row1,
            text="🎯 1. ضبط المنتصف = 2048 (حقن في السيرفو)",
            height=33,
            fg_color=ACCENT_TEAL,
            hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._on_calibrate_center,
        )
        self.center_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.scan_btn = ctk.CTkButton(
            cal_row1,
            text="📏 2. مسح الحدود (Min/Max) وحقنها",
            height=33,
            fg_color=ACCENT_AMBER,
            hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_minmax_scan,
        )
        self.scan_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        cal_row2 = ctk.CTkFrame(cal_card, fg_color="transparent")
        cal_row2.pack(fill="x", padx=10, pady=(0, 10))

        self.torque_btn = ctk.CTkButton(
            cal_row2,
            text="🔓 العزم مفصول (حرك بيدك)",
            height=30,
            fg_color=BTN_NEUTRAL,
            hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._toggle_torque,
        )
        self.torque_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.reset_cal_btn = ctk.CTkButton(
            cal_row2,
            text="🔄 تصفير معايرة السيرفو (0..4095)",
            height=30,
            fg_color=BTN_NEUTRAL,
            hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._on_reset_servo_calib,
        )
        self.reset_cal_btn.pack(side="left", fill="x", expand=True, padx=(4, 0))

        # --- Left Card 2: Live Joint Positions + EEPROM Limits & Offsets ---
        j_card = ctk.CTkFrame(
            left_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        j_card.pack(fill="both", expand=True)

        j_hdr = ctk.CTkFrame(j_card, fg_color=CARD_HEADER, corner_radius=6)
        j_hdr.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(
            j_hdr,
            text="📐 القراءات الحية للـ 6 مفاصل وما بداخل الـ EEPROM",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=10, pady=6)

        self.joint_rows: Dict[int, Dict[str, Any]] = {}
        for idx, m_id in enumerate(POSING_MOTOR_IDS):
            row = ctk.CTkFrame(j_card, fg_color="transparent")
            row.pack(fill="x", padx=12, pady=5)

            ctk.CTkLabel(
                row, text=JOINT_LABELS[idx], width=148, anchor="w", font=ctk.CTkFont(size=11, weight="bold")
            ).pack(side="left")

            bar = ctk.CTkProgressBar(row, height=12, progress_color=STATUS_INFO)
            bar.set(0.5)
            bar.pack(side="left", fill="x", expand=True, padx=6)

            pos_lbl = ctk.CTkLabel(
                row, text="2048", width=46, font=ctk.CTkFont(family="Consolas", size=11, weight="bold")
            )
            pos_lbl.pack(side="left", padx=(0, 4))

            lim_lbl = ctk.CTkLabel(
                row,
                text="Ofs:0 [0..4095]",
                width=148,
                anchor="e",
                font=ctk.CTkFont(family="Consolas", size=10),
                text_color=TEXT_MUTED,
            )
            lim_lbl.pack(side="left")

            self.joint_rows[m_id] = {"bar": bar, "pos": pos_lbl, "lim": lim_lbl}

        # --- Right Card 1: Motion Recording ---
        rec_card = ctk.CTkFrame(
            right_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        rec_card.pack(fill="x", pady=(0, 6))

        rec_hdr = ctk.CTkFrame(rec_card, fg_color=CARD_HEADER, corner_radius=6)
        rec_hdr.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(
            rec_hdr,
            text="2️⃣ تسجيل الحركات (ابدأ من نقطة بداية ← نفذ الحركة ← عد قريباً لها)",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=10, pady=6)

        rec_btn_row = ctk.CTkFrame(rec_card, fg_color="transparent")
        rec_btn_row.pack(fill="x", padx=10, pady=(4, 4))

        self.rec_start_btn = ctk.CTkButton(
            rec_btn_row,
            text="🔴 بدء التسجيل (فصل العزم والحركة باليد)",
            height=36,
            fg_color=ACCENT_AMBER,
            hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._on_start_recording,
        )
        self.rec_start_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.rec_stop_btn = ctk.CTkButton(
            rec_btn_row,
            text="⏹ إيقاف التسجيل",
            width=140,
            height=36,
            fg_color=ACCENT_RED,
            hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._on_stop_recording,
        )
        self.rec_stop_btn.pack(side="left")

        self.rec_stat_lbl = ctk.CTkLabel(
            rec_card,
            text="جاهز للتسجيل — اضغط «بدء التسجيل» ثم حرّك الذراع كما تشاء.",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        )
        self.rec_stat_lbl.pack(anchor="w", padx=12, pady=(2, 4))

        save_row = ctk.CTkFrame(rec_card, fg_color="transparent")
        save_row.pack(fill="x", padx=10, pady=(2, 10))
        ctk.CTkLabel(save_row, text="اسم التسجيل:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.rec_name_entry = ctk.CTkEntry(
            save_row, height=28, placeholder_text="مثال: pick_cube_loop (اتركه فارغاً للتاريخ)"
        )
        self.rec_name_entry.pack(side="left", fill="x", expand=True, padx=6)

        ctk.CTkButton(
            save_row,
            text="💾 حفظ التسجيل",
            width=130,
            height=28,
            fg_color=ACCENT_PURPLE,
            hover_color=HOVER_PURPLE,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=self._on_save_recording,
        ).pack(side="left")

        # --- Right Card 2: Playback & Saved Recordings ---
        play_card = ctk.CTkFrame(
            right_col, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR
        )
        play_card.pack(fill="both", expand=True)

        play_hdr = ctk.CTkFrame(play_card, fg_color=CARD_HEADER, corner_radius=6)
        play_hdr.pack(fill="x", padx=8, pady=(8, 4))
        ctk.CTkLabel(
            play_hdr,
            text="3️⃣ تشغيل وإدارة التسجيلات المحفوظة",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=10, pady=6)

        sel_row = ctk.CTkFrame(play_card, fg_color="transparent")
        sel_row.pack(fill="x", padx=10, pady=(4, 4))
        ctk.CTkLabel(sel_row, text="التسجيل:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.rec_combo = ctk.CTkComboBox(
            sel_row,
            values=["(التسجيل الحالي في الذاكرة)"],
            height=28,
            command=lambda _v: self._update_selected_rec_info(),
        )
        self.rec_combo.pack(side="left", fill="x", expand=True, padx=6)

        ctk.CTkButton(
            sel_row,
            text="↻",
            width=30,
            height=28,
            fg_color=BTN_NEUTRAL,
            hover_color=HOVER_NEUTRAL,
            command=self._refresh_recordings_list,
        ).pack(side="left", padx=(0, 4))

        ctk.CTkButton(
            sel_row,
            text="🗑 حذف",
            width=64,
            height=28,
            fg_color=ACCENT_RED,
            hover_color=HOVER_RED,
            font=ctk.CTkFont(size=11),
            command=self._on_delete_recording,
        ).pack(side="left")

        opt_row = ctk.CTkFrame(play_card, fg_color="transparent")
        opt_row.pack(fill="x", padx=10, pady=4)
        ctk.CTkLabel(opt_row, text="سرعة الإعادة:", font=ctk.CTkFont(size=11)).pack(side="left")
        self.speed_combo = ctk.CTkComboBox(
            opt_row, values=["0.5x", "0.75x", "1.0x", "1.25x", "1.5x", "2.0x"], width=82, height=26
        )
        self.speed_combo.set("1.0x")
        self.speed_combo.pack(side="left", padx=(4, 14))

        self.loop_chk = ctk.CTkCheckBox(
            opt_row, text="🔁 تكرار الحركة تلقائياً (يرجع بنعومة لنقطة البداية)", font=ctk.CTkFont(size=11)
        )
        self.loop_chk.pack(side="left")

        play_btn_row = ctk.CTkFrame(play_card, fg_color="transparent")
        play_btn_row.pack(fill="x", padx=10, pady=(4, 4))

        self.play_btn = ctk.CTkButton(
            play_btn_row,
            text="▶ تشغيل التسجيل (Soft-Start)",
            height=38,
            fg_color=ACCENT_GREEN,
            hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._on_start_playback,
        )
        self.play_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        self.play_stop_btn = ctk.CTkButton(
            play_btn_row,
            text="⏹ إيقاف التشغيل",
            width=140,
            height=38,
            fg_color=ACCENT_RED,
            hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=self._on_stop_playback,
        )
        self.play_stop_btn.pack(side="left")

        self.play_prog_bar = ctk.CTkProgressBar(play_card, height=10, progress_color=STATUS_OK)
        self.play_prog_bar.set(0.0)
        self.play_prog_bar.pack(fill="x", padx=12, pady=(4, 2))

        self.play_stat_lbl = ctk.CTkLabel(
            play_card,
            text="اختر تسجيلاً محفوظاً أو سجل حركة جديدة ثم اضغط تشغيل.",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        )
        self.play_stat_lbl.pack(anchor="w", padx=12, pady=(0, 4))

        self.log_box = ctk.CTkTextbox(
            play_card,
            height=115,
            font=ctk.CTkFont(family="Consolas", size=11),
            fg_color=INPUT_BG,
            text_color=TEXT_PRIMARY,
            border_width=1,
            border_color=BORDER_COLOR,
        )
        self.log_box.pack(fill="both", expand=True, padx=10, pady=(2, 10))
        self._log("جاهز. اختر بورت الذراع واضغط «اتصال» ثم عاير السيرفوهات بالخطوتين 1 و 2.")

    # -----------------------------------------------------------------
    # Logging & Status Helpers
    # -----------------------------------------------------------------
    def _log(self, msg: str) -> None:
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {msg}\n"

        def _append():
            if hasattr(self, "log_box") and self.winfo_exists():
                self.log_box.insert("end", line)
                self.log_box.see("end")

        self.after(0, _append)

    def _set_status(self, msg: str, color: str = TEXT_MUTED) -> None:
        if self.status_callback:
            def _apply():
                if self.winfo_exists():
                    self.status_callback(msg, color)
            try:
                self.after(0, _apply)
            except Exception:
                pass

    def _reset_ui_idle_states(self) -> None:
        if not self.winfo_exists():
            return
        self.scan_btn.configure(
            text="📏 2. مسح الحدود (Min/Max) وحقنها", fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER
        )
        self.rec_start_btn.configure(
            text="🔴 بدء التسجيل (فصل العزم والحركة باليد)", fg_color=ACCENT_AMBER
        )
        self._update_torque_button()

    def refresh_ports(self, ports: List[str]) -> None:
        self._ports = list(ports or ["COM1"])
        cur = self.port_combo.get().strip()
        self.port_combo.configure(values=self._ports)
        if not cur or cur not in self._ports:
            self.port_combo.set(self._ports[0])

    def _on_scan_ports(self) -> None:
        if self.scan_ports_cb:
            ports = self.scan_ports_cb()
            self.refresh_ports(ports)
            self._log(f"تم تحديث المنافذ المتاحة: {', '.join(self._ports)}")

    # -----------------------------------------------------------------
    # Connection & Direct Servo EEPROM Calibration Actions
    # -----------------------------------------------------------------
    def _toggle_connect(self) -> None:
        if self.ctrl.is_connected:
            self.ctrl.disconnect()
            self.connect_btn.configure(text="🔌 اتصال بالذراع", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE)
            self.conn_badge.configure(text="● غير متصل", text_color=TEXT_MUTED)
            self._reset_ui_idle_states()
            self._refresh_calibration_badge()
            self._log("تم فصل بورت الذراع بأمان.")
            return

        port = self.port_combo.get().strip()
        if not port:
            self._log("✗ اختر بورت COM صحيح أولاً.")
            return

        if self.release_port_cb:
            self.release_port_cb(port)

        if not self.ctrl.connect(port):
            self.conn_badge.configure(text=f"● فشل فتح {port}", text_color=STATUS_ERR)
            self._log(f"✗ تعذر فتح البورت {port} (تأكد أن الكابل موصل وغير مستخدم).")
            return

        online_ids = list(self.ctrl.online_ids)
        self.connect_btn.configure(text="🔌 فصل البورت", fg_color=ACCENT_RED, hover_color=HOVER_RED)
        self.conn_badge.configure(
            text=f"● متصل ({port} | {len(online_ids)} مواتير: {online_ids})",
            text_color=STATUS_OK if online_ids else STATUS_WARN,
        )
        self._update_torque_button()
        self._refresh_calibration_badge()
        self._log(f"✓ تم الاتصال بـ {port} — المواتير المتصلة: {online_ids or 'لا يوجد (تأكد من الباور)'}")
        self._set_status(f"🎭 تقليد الحركات متصل بـ {port}", STATUS_OK)

    def _toggle_torque(self) -> None:
        if not self.ctrl.is_connected:
            self._log("⚠ اتصل بالذراع أولاً.")
            return
        if self.ctrl.is_recording or self.ctrl._scanning_minmax:
            self._log("⚠ أوقف التسجيل أو المسح أولاً قبل تشغيل العزم.")
            return
        self.ctrl.set_torque(not self.ctrl.torque_enabled)
        self._update_torque_button()
        self._log("🔒 تم تفعيل العزم." if self.ctrl.torque_enabled else "🔓 تم فصل العزم (تحريك حر باليد).")

    def _update_torque_button(self) -> None:
        if self.ctrl.torque_enabled:
            self.torque_btn.configure(
                text="🔒 العزم مفعّل (اضغط للفصل)", fg_color=ACCENT_RED, hover_color=HOVER_RED
            )
        else:
            self.torque_btn.configure(
                text="🔓 العزم مفصول (حرك بيدك)", fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL
            )

    def _refresh_calibration_badge(self) -> None:
        if not self.ctrl.is_connected:
            self.calib_badge.configure(
                text="⚠ اتصل بالبورت لعرض حالة معايرة السيرفوهات الفعلية",
                text_color=TEXT_MUTED,
            )
            return

        cal = self.ctrl.get_calibration()
        n_on = len(self.ctrl.online_ids)
        has_lim = bool(cal.get("is_calibrated"))
        has_ctr = bool(cal.get("center_calibrated"))
        if has_lim and has_ctr:
            self.calib_badge.configure(
                text=f"✓ السيرفوهات معيرة ومحقونة في EEPROM ({n_on} مواتير | المنتصف ~2048 | الحدود مفعّلة)",
                text_color=STATUS_OK,
            )
        elif has_ctr:
            self.calib_badge.configure(
                text=f"◐ تم حقن منتصف 2048 ({n_on} مواتير) — اضغط الآن الخطوة 2 «مسح الحدود Min/Max»",
                text_color=STATUS_WARN,
            )
        elif has_lim:
            self.calib_badge.configure(
                text=f"◐ حدود Min/Max موجودة بدون ضبط منتصف 2048 — يفضل تنفيذ الخطوة 1 ثم 2",
                text_color=STATUS_WARN,
            )
        else:
            self.calib_badge.configure(
                text="⚠ السيرفوهات غير معايرة (0..4095) — نفذ الخطوة 1 ثم الخطوة 2 لحقن المعايرة",
                text_color=STATUS_WARN,
            )

    def _on_calibrate_center(self) -> None:
        if not self.ctrl.is_connected:
            self._log("✗ اتصل بالذراع أولاً لضبط منتصف السيرفوهات.")
            return
        try:
            results = self.ctrl.calibrate_center_2048(target_center=2047)
            self._update_torque_button()
            self._refresh_calibration_badge()
            details = ", ".join(
                f"ID{m}:{info['raw']}->{info['pos']}(ofs={info['offset']:+d})"
                for m, info in sorted(results.items())
            )
            self._log(f"🎯 تم حقن منتصف 2048 في السيرفوهات بنجاح: {details}")
            self._log("➡ الآن اضغط الخطوة 2 «مسح الحدود Min/Max» وحرك كل مفصل لأقصى مدى ثم احفظ.")
            self._set_status("🎯 تم حقن منتصف السيرفوهات = 2048 بنجاح", STATUS_OK)
        except Exception as e:
            self._log(f"✗ فشل ضبط المنتصف: {e}")

    def _toggle_minmax_scan(self) -> None:
        if not self.ctrl.is_connected:
            self._log("✗ اتصل بالذراع أولاً لبدء مسح الحدود.")
            return
        if not self.ctrl._scanning_minmax:
            self.ctrl.start_minmax_scan()
            self._update_torque_button()
            self.scan_btn.configure(
                text="⏹ حفظ وحقن الحدود في السيرفو", fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN
            )
            self._log("📏 بدأ مسح الحدود: حرّك كل مفصل لأقصى Min وأقصى Max بيدك ثم اضغط «حفظ وحقن الحدود».")
            self._set_status("📏 حرك المفاصل لأقصى حدودها ثم اضغط حفظ وحقن الحدود", STATUS_WARN)
        else:
            entry = self.ctrl.finish_minmax_scan()
            self.scan_btn.configure(
                text="📏 2. مسح الحدود (Min/Max) وحقنها", fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER
            )
            self._refresh_calibration_badge()
            lims_txt = ", ".join(
                f"ID{m}:[{entry['min_12bit'][str(m)]}..{entry['max_12bit'][str(m)]}]"
                for m in self.ctrl.online_ids
            )
            self._log(f"✓ تم حقن الحدود الآمنة في EEPROM السيرفوهات بنجاح: {lims_txt}")
            skipped = entry.get("unmoved_open_ids") or []
            if skipped:
                self._log(f"ℹ المواتير {skipped} لم تتحرك أثناء المسح، فتم ترك حدودها مفتوحة (0..4095) لمنع تجميدها.")
            self._set_status("✓ تم حقن معايرة السيرفوهات بنجاح", STATUS_OK)

    def _on_reset_servo_calib(self) -> None:
        if not self.ctrl.is_connected:
            self._log("✗ اتصل بالذراع أولاً لتصفير معايرة السيرفوهات.")
            return
        try:
            cnt = self.ctrl.reset_servo_calibration()
            self._reset_ui_idle_states()
            self._refresh_calibration_badge()
            self._log(f"🔄 تم تصفير معايرة EEPROM (Offset=0, Limits=0..4095) لـ {cnt} مواتير.")
            self._set_status("🔄 تم تصفير معايرة السيرفوهات", STATUS_WARN)
        except Exception as e:
            self._log(f"✗ تعذر التصفير: {e}")

    # -----------------------------------------------------------------
    # Recording & Saving
    # -----------------------------------------------------------------
    def _on_start_recording(self) -> None:
        if not self.ctrl.is_connected:
            self._log("✗ اتصل بالذراع أولاً قبل التسجيل.")
            return
        if self.ctrl._scanning_minmax:
            self._log("⚠ أنهِ مسح الحدود أولاً.")
            return
        try:
            self.ctrl.start_recording(sample_hz=30.0)
            self._rec_started_at = datetime.now().timestamp()
            self._update_torque_button()
            self.rec_start_btn.configure(text="🔴 جاري التسجيل... (حرك الذراع بيدك)", fg_color=ACCENT_RED)
            self._log("🔴 بدأ التسجيل (العزم مفصول): ابدأ من نقطة البداية، حرّك الذراع، ثم عد قريباً لنقطة البداية.")
            self._set_status("🔴 جاري تسجيل حركات الذراع...", STATUS_WARN)
        except Exception as e:
            self._log(f"✗ {e}")

    def _on_stop_recording(self) -> None:
        if not self.ctrl.is_recording:
            return
        frames = self.ctrl.stop_recording()
        self.rec_start_btn.configure(
            text="🔴 بدء التسجيل (فصل العزم والحركة باليد)", fg_color=ACCENT_AMBER
        )
        dur = float(frames[-1]["t"]) if frames else 0.0
        self.rec_stat_lbl.configure(
            text=f"✓ تم التقاط {len(frames)} إطار ({dur:.1f} ثانية) — جاهز للحفظ أو التشغيل الفوري.",
            text_color=STATUS_OK,
        )
        self.rec_combo.set("(التسجيل الحالي في الذاكرة)")
        self._log(f"⏹ تم إيقاف التسجيل: {len(frames)} إطار ({dur:.2f}s).")
        self._set_status(f"⏹ تم تسجيل {len(frames)} إطار ({dur:.1f}s)", STATUS_OK)

    def _on_save_recording(self) -> None:
        if self.ctrl.is_recording:
            self._on_stop_recording()
        frames = self.ctrl.get_recorded_frames()
        if not frames:
            self._log("⚠ لا يوجد تسجيل حالي لحفظه — اضغط «بدء التسجيل» أولاً.")
            return
        name = self.rec_name_entry.get().strip()
        try:
            out_path = self.ctrl.save_recording(name, frames)
            self._refresh_recordings_list(select_name=out_path.stem)
            self._log(f"💾 تم حفظ التسجيل في {out_path.name} ({len(frames)} إطار).")
            self._set_status(f"💾 تم حفظ التسجيل: {out_path.stem}", STATUS_OK)
        except Exception as e:
            self._log(f"✗ خطأ أثناء الحفظ: {e}")

    def _refresh_recordings_list(self, select_name: Optional[str] = None) -> None:
        self._recordings_cache = self.ctrl.list_recordings()
        names = [item["name"] for item in self._recordings_cache]
        if self.ctrl.get_recorded_frames():
            names.insert(0, "(التسجيل الحالي في الذاكرة)")
        if not names:
            names = ["(لا توجد تسجيلات محفوظة)"]
        self.rec_combo.configure(values=names)
        if select_name and select_name in names:
            self.rec_combo.set(select_name)
        elif self.rec_combo.get() not in names:
            self.rec_combo.set(names[0])
        self._update_selected_rec_info()

    def _selected_frames(self) -> Optional[List[Dict[str, Any]]]:
        sel = self.rec_combo.get().strip()
        if sel == "(التسجيل الحالي في الذاكرة)":
            return self.ctrl.get_recorded_frames() or None
        match = next((it for it in self._recordings_cache if it["name"] == sel), None)
        if match is None:
            return None
        try:
            data = self.ctrl.load_recording(match["path"])
            return data.get("frames") or None
        except Exception as e:
            self._log(f"✗ تعذر قراءة ملف التسجيل ({sel}): {e}")
            return None

    def _update_selected_rec_info(self) -> None:
        sel = self.rec_combo.get().strip()
        match = next((it for it in self._recordings_cache if it["name"] == sel), None)
        if match:
            self.play_stat_lbl.configure(
                text=f"الملف: {match['name']}.json | المدة: {match['duration_s']:.1f}s | الفريمات: {match['frame_count']}",
                text_color=TEXT_MUTED,
            )

    def _on_delete_recording(self) -> None:
        sel = self.rec_combo.get().strip()
        match = next((it for it in self._recordings_cache if it["name"] == sel), None)
        if not match:
            return
        if self.ctrl.delete_recording(match["path"]):
            self._log(f"🗑 تم حذف التسجيل {sel}.json")
            self._refresh_recordings_list()

    # -----------------------------------------------------------------
    # Playback
    # -----------------------------------------------------------------
    def _on_start_playback(self) -> None:
        if not self.ctrl.is_connected:
            self._log("✗ اتصل بالذراع أولاً قبل التشغيل.")
            return
        if self.ctrl.is_recording or self.ctrl._scanning_minmax:
            self._log("⚠ أوقف التسجيل أو المعايرة أولاً.")
            return

        frames = self._selected_frames()
        if not frames:
            self._log("⚠ اختر تسجيلاً محفوظاً أو سجل حركة أولاً.")
            return

        if not self.ctrl.get_calibration().get("is_calibrated"):
            self._log("⚠ تنبيه: لم يتم حقن حدود Min/Max في السيرفوهات بعد — يفضل إتمام الخطوتين 1 و 2 أولاً.")
        if has_legacy_out_of_range(frames):
            self._log("⚠ تنبيه: هذا التسجيل قديم (قبل حقن معايرة السيرفو 2048) — الأفضل حذف التسجيل القديم وتصوير حركة جديدة بعد المعايرة.")

        raw_spd = self.speed_combo.get().strip().lower().replace("x", "")
        try:
            speed = float(raw_spd)
        except ValueError:
            speed = 1.0
        loop = bool(self.loop_chk.get())

        def _on_prog(cur_t: float, tot_t: float, cyc: int) -> None:
            self._play_progress = (cur_t, tot_t, cyc)

        def _on_done(ok: bool) -> None:
            def _ui():
                if not self.winfo_exists():
                    return
                self._update_torque_button()
                self.play_prog_bar.set(1.0 if ok else 0.0)
                self.play_stat_lbl.configure(
                    text="✓ انتهى تشغيل التسجيل بنجاح." if ok else "⏹ تم إيقاف التشغيل.",
                    text_color=STATUS_OK if ok else STATUS_WARN,
                )
                self._log("✓ اكتملت إعادة الحركة." if ok else "⏹ توقفت إعادة الحركة.")

            try:
                self.after(0, _ui)
            except Exception:
                pass

        try:
            self.ctrl.start_playback(
                frames,
                speed=speed,
                loop=loop,
                soft_start_s=1.2,
                on_progress=_on_prog,
                on_finished=_on_done,
                on_error=lambda err: self._log(f"✗ خطأ أثناء التشغيل: {err}"),
            )
            self._update_torque_button()
            self._log(
                f"▶ تشغيل التسجيل (السرعة {speed:.2f}x | تكرار={'نعم' if loop else 'لا'} | انتقال ناعم لنقطة البداية...)"
            )
            self._set_status("▶ جاري تشغيل تقليد الحركات...", STATUS_OK)
        except Exception as e:
            self._log(f"✗ تعذر التشغيل: {e}")

    def _on_stop_playback(self) -> None:
        self.ctrl.stop_playback(release_torque=False)
        self._update_torque_button()
        self._set_status("⏹ تم إيقاف تشغيل تقليد الحركات", STATUS_WARN)

    # -----------------------------------------------------------------
    # Polling & Lifecycle Cleanup
    # -----------------------------------------------------------------
    def _ui_poll_loop(self) -> None:
        if not self.winfo_exists():
            return
        try:
            # V10 Performance Fix: skip all UI redraws when tab is hidden and arm is idle
            if not self.ctrl.is_connected and not self.ctrl.is_recording and not self.ctrl.is_playing:
                return
            if self.ctrl.is_connected and not self.ctrl.is_playing:
                if self.ctrl._scanning_minmax:
                    pos = self.ctrl.update_minmax_scan()
                elif self.ctrl.is_recording:
                    pos = dict(self.ctrl.live_positions)
                elif self.winfo_ismapped():
                    pos = self.ctrl.read_live_positions()
                else:
                    return
            else:
                pos = dict(self.ctrl.live_positions)

            if not self.winfo_ismapped():
                return

            for m_id in POSING_MOTOR_IDS:
                row = self.joint_rows[m_id]
                if self.ctrl.is_connected and m_id not in self.ctrl.online_ids:
                    row["bar"].set(0.0)
                    row["pos"].configure(text=" OFF")
                    row["lim"].configure(text="[غير متصل]")
                    continue

                p = max(0, min(4095, int(pos.get(m_id, 2048))))
                ofs = int(self.ctrl.servo_offsets.get(m_id, 0))
                if self.ctrl._scanning_minmax:
                    mn = int(self.ctrl._scan_min.get(m_id, 0))
                    mx = int(self.ctrl._scan_max.get(m_id, 4095))
                else:
                    mn, mx = self.ctrl.servo_limits.get(m_id, (0, 4095))
                row["bar"].set(p / 4095.0)
                row["pos"].configure(text=f"{p:4d}")
                row["lim"].configure(text=f"Ofs:{ofs:+d} [{mn}..{mx}]")

            if self.ctrl.is_recording:
                frames = self.ctrl.get_recorded_frames()
                dur = float(frames[-1]["t"]) if frames else max(0.0, datetime.now().timestamp() - self._rec_started_at)
                self.rec_stat_lbl.configure(
                    text=f"🔴 جاري التسجيل... المدة: {dur:4.1f}s | الفريمات: {len(frames)}",
                    text_color=STATUS_WARN,
                )

            if self.ctrl.is_playing:
                cur_t, tot_t, cyc = self._play_progress
                frac = (cur_t / tot_t) if tot_t > 0 else 0.0
                self.play_prog_bar.set(max(0.0, min(1.0, frac)))
                self.play_stat_lbl.configure(
                    text=f"▶ دورة #{cyc} | {cur_t:4.1f}s / {tot_t:4.1f}s",
                    text_color=STATUS_OK,
                )
        finally:
            delay_ms = 90 if (self.ctrl.is_connected or self.ctrl.is_playing) else 350
            self._poll_job = self.after(delay_ms, self._ui_poll_loop)

    def emergency_stop(self) -> None:
        self.ctrl.emergency_stop()
        self._reset_ui_idle_states()

    def release_ports(self, target_port: Optional[str] = None) -> bool:
        if not self.ctrl.is_connected:
            return False
        if target_port and self.ctrl.port.upper() != str(target_port).strip().upper():
            return False
        self.ctrl.disconnect()
        if self.winfo_exists():
            self.connect_btn.configure(text="🔌 اتصال بالذراع", fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE)
            self.conn_badge.configure(text="● تم تحرير البورت", text_color=TEXT_MUTED)
            self._reset_ui_idle_states()
            self._refresh_calibration_badge()
        return True

    def shutdown(self) -> None:
        if self._poll_job is not None:
            try:
                self.after_cancel(self._poll_job)
            except Exception:
                pass
            self._poll_job = None
        self.ctrl.disconnect()
