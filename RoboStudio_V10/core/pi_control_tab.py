"""
Remote Raspberry Pi Cluster Control Tab for RoboStudio V9.
Provides SSH/SFTP control, live LAN & hardware probing, live camera snapshots,
one-click LeRobot environment provisioning, model & calibration deployment,
and single/simultaneous remote policy rollout with live terminal logs.
"""

from __future__ import annotations

import json
import threading
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import customtkinter as ctk
from PIL import Image

from core.pi_live_cams import PiLiveCamerasWindow
from core.pi_remote import (
    CAMERA_PRESETS,
    PiRemoteClient,
    PolicyServerHandle,
    describe_throttled_flag,
    get_local_ip_for_host,
    scan_lan_ssh_hosts,
)
from core.theme import (
    ACCENT_AMBER,
    ACCENT_BLUE,
    ACCENT_GREEN,
    ACCENT_PURPLE,
    ACCENT_RED,
    ACCENT_TEAL,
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
    NODE_A_BORDER,
    NODE_B_BORDER,
    P1_TAG_COLOR,
    P2_TAG_COLOR,
    STATUS_ERR,
    STATUS_INFO,
    STATUS_OK,
    STATUS_WARN,
    TEXT_MUTED,
    TEXT_PRIMARY,
)


class PiControlPanel(ctk.CTkFrame):
    """Embedded UI panel controlling P1 (Arm A) and P2 (Arm B) over SSH."""

    def __init__(
        self,
        parent: Any,
        root_dir: Path,
        lerobot_runner: Any,
        status_callback: Optional[Callable[[str, str], None]] = None,
    ):
        super().__init__(parent, fg_color="transparent")
        self.root_dir = Path(root_dir)
        self.lerobot_runner = lerobot_runner
        self.status_callback = status_callback

        self.cluster_path = self.root_dir / "config" / "pi_cluster.json"
        self.cluster_cfg = self._load_cluster_config()

        self.ui_nodes: Dict[str, Dict[str, Any]] = {}
        self.stop_events: Dict[str, threading.Event] = {
            "pi1": threading.Event(),
            "pi2": threading.Event(),
        }
        self.running_flags: Dict[str, bool] = {"pi1": False, "pi2": False}
        self.policy_servers: Dict[str, Optional[PolicyServerHandle]] = {"pi1": None, "pi2": None}
        self.server_ports: Dict[str, int] = {"pi1": 7447, "pi2": 7448}
        self.live_cam_win: Optional[PiLiveCamerasWindow] = None
        self.preview_images: Dict[str, Any] = {}
        self._blank_thumb = ctk.CTkImage(
            light_image=Image.new("RGB", (200, 125), color=INPUT_BG_LIGHT),
            dark_image=Image.new("RGB", (200, 125), color=INPUT_BG_DARK),
            size=(200, 125),
        )

        self._build_ui()
        self.refresh_local_assets()

    # -----------------------------------------------------------------
    # Config Load / Save
    # -----------------------------------------------------------------
    @staticmethod
    def _default_cluster() -> Dict[str, Any]:
        return {
            "nodes": {
                "pi1": {
                    "label": "Pi 1 — Arm A (Box Arm)",
                    "host": "192.168.1.108",
                    "hostname": "P1-ropoi",
                    "port": 22,
                    "username": "fathey",
                    "password": "197328",
                    "arm_type": "so101 (SO-101)",
                    "serial_port": "/dev/ttyACM0",
                    "calib_id": "my_follower",
                    "model_name": "act_so101_pick_place_v4_step30000",
                    "fps": 30,
                    "n_action_steps": "Auto",
                    "temporal_blend": "Auto (6 steps)",
                    "interp": 1,
                    "inference_mode": "remote_gpu",
                    "server_port": 7447,
                    "cam_controls": {
                        "0": dict(CAMERA_PRESETS["auto"]),
                        "2": dict(CAMERA_PRESETS["auto"]),
                    },
                    "task": "Pick the target object and place it into the box",
                    "cameras": {
                        "top": {"enabled": False, "index": 1},
                        "wrist": {"enabled": True, "index": 0},
                        "front": {"enabled": True, "index": 2},
                    },
                },
                "pi2": {
                    "label": "Pi 2 — Arm B (Plate Arm)",
                    "host": "192.168.1.74",
                    "hostname": "P2-roboi",
                    "port": 22,
                    "username": "fathey",
                    "password": "197328",
                    "arm_type": "so101 (SO-101)",
                    "serial_port": "/dev/ttyACM0",
                    "calib_id": "my_followerB",
                    "model_name": "act_so101_pick_place_v4_ARM_B_step20000",
                    "fps": 30,
                    "n_action_steps": "Auto",
                    "temporal_blend": "Auto (6 steps)",
                    "interp": 1,
                    "inference_mode": "remote_gpu",
                    "server_port": 7448,
                    "cam_controls": {
                        "0": dict(CAMERA_PRESETS["auto"]),
                        "2": dict(CAMERA_PRESETS["auto"]),
                    },
                    "task": "Pick the target object and place it into the box",
                    "cameras": {
                        "top": {"enabled": True, "index": 2},
                        "wrist": {"enabled": True, "index": 0},
                        "front": {"enabled": False, "index": 1},
                    },
                },
            }
        }

    def _load_cluster_config(self) -> Dict[str, Any]:
        data = self._default_cluster()
        if self.cluster_path.exists():
            try:
                loaded = json.loads(self.cluster_path.read_text(encoding="utf-8"))
                for k in ("pi1", "pi2"):
                    if k in loaded.get("nodes", {}):
                        data["nodes"][k].update(loaded["nodes"][k])
            except Exception:
                pass
        return data

    def _sync_ui_to_config(self) -> None:
        for key, w in self.ui_nodes.items():
            nc = self.cluster_cfg["nodes"][key]
            nc["host"] = w["host_entry"].get().strip()
            nc["username"] = w["user_entry"].get().strip() or "fathey"
            nc["password"] = w["pass_entry"].get()
            nc["serial_port"] = w["port_combo"].get().strip() or "/dev/ttyACM0"
            nc["calib_id"] = w["calib_combo"].get().strip() or "my_follower"
            nc["model_name"] = w["model_combo"].get().strip()
            try:
                nc["fps"] = int(w["fps_combo"].get().strip() or 30)
            except ValueError:
                nc["fps"] = 30
            nc["n_action_steps"] = w["steps_combo"].get().strip() or "Auto"
            nc["temporal_blend"] = w["blend_combo"].get().strip() or "Auto (6 steps)"
            eng_choice = w["engine_combo"].get()
            nc["inference_mode"] = "remote_gpu" if "GPU" in eng_choice else "pi_cpu"

            cams = nc.setdefault("cameras", {})
            for cname in ("top", "wrist", "front"):
                try:
                    cidx = int(w["cams"][cname]["idx"].get().strip())
                except ValueError:
                    cidx = 0
                cams[cname] = {
                    "enabled": bool(w["cams"][cname]["chk"].get()),
                    "index": cidx,
                }

    def save_cluster_config(self, silent: bool = False) -> None:
        self._sync_ui_to_config()
        self.cluster_path.parent.mkdir(parents=True, exist_ok=True)
        self.cluster_path.write_text(json.dumps(self.cluster_cfg, indent=2, ensure_ascii=False), encoding="utf-8")
        if not silent:
            self._set_top_status("💾 تم حفظ إعدادات الـ Raspberry Pi في config/pi_cluster.json", STATUS_OK)

    # -----------------------------------------------------------------
    # UI Construction
    # -----------------------------------------------------------------
    def _build_ui(self) -> None:
        # 1. Top Cluster Toolbar
        hdr = ctk.CTkFrame(self, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        hdr.pack(fill="x", padx=6, pady=(4, 6))

        title_col = ctk.CTkFrame(hdr, fg_color="transparent")
        title_col.pack(side="left", padx=12, pady=8)
        ctk.CTkLabel(
            title_col,
            text="🌐 التحكم البعيد في الـ Raspberry Pi (Remote Dual-Pi AI Cluster)",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        ctk.CTkLabel(
            title_col,
            text="تشغيل مستقل لكل ذراع عبر Wi-Fi / SSH — فحص الشبكة، معاينة الكاميرات، تهيئة البيئة، رفع الموديلات والمعايرة، والتشغيل الموحد",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        ).pack(anchor="w")

        btn_bar = ctk.CTkFrame(hdr, fg_color="transparent")
        btn_bar.pack(side="right", padx=10, pady=8)

        ctk.CTkButton(
            btn_bar, text="🎥 بث حي وتوضيح (4 Cam)", width=150, height=32,
            fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=11, weight="bold"), command=self._open_live_cameras
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="⚡ فتح سرعة المعالج", width=125, height=32,
            fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=11, weight="bold"), command=self._boost_all_cpus
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="🔍 بحث الشبكة", width=95, height=32,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11, weight="bold"), command=self._scan_network
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="🔄 فحص الكل", width=85, height=32,
            fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=11, weight="bold"), command=self._probe_all
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="📤 رفع الكل", width=85, height=32,
            fg_color=ACCENT_PURPLE, hover_color=HOVER_PURPLE,
            font=ctk.CTkFont(size=11, weight="bold"), command=self._deploy_all
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="▶ تشغيل الـ 2 معاً", width=130, height=32,
            fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=12, weight="bold"), command=self._start_all
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="⏹ إيقاف الكل", width=90, height=32,
            fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.stop_all
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btn_bar, text="💾 حفظ", width=60, height=32,
            fg_color=BTN_INFO, hover_color=HOVER_INFO,
            font=ctk.CTkFont(size=11, weight="bold"), command=lambda: self.save_cluster_config(silent=False)
        ).pack(side="left", padx=(3, 0))

        # 2. Scrollable 2-Column Container
        scroll = ctk.CTkScrollableFrame(self, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=4, pady=(0, 4))
        scroll.grid_columnconfigure(0, weight=1, uniform="pi_col")
        scroll.grid_columnconfigure(1, weight=1, uniform="pi_col")

        self._build_node_card(scroll, "pi1", col=0, border_col=NODE_A_BORDER, tag_col=P1_TAG_COLOR)
        self._build_node_card(scroll, "pi2", col=1, border_col=NODE_B_BORDER, tag_col=P2_TAG_COLOR)

    def _build_node_card(self, parent: Any, key: str, col: int, border_col: str, tag_col: str) -> None:
        nc = self.cluster_cfg["nodes"][key]
        card = ctk.CTkFrame(parent, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=border_col)
        card.grid(row=0, column=col, sticky="nsew", padx=5, pady=4)

        # Card Header
        top = ctk.CTkFrame(card, fg_color=CARD_HEADER, corner_radius=6)
        top.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkLabel(
            top, text=nc.get("label", key.upper()),
            font=ctk.CTkFont(size=13, weight="bold"), text_color=tag_col
        ).pack(side="left", padx=10, pady=6)

        status_badge = ctk.CTkLabel(
            top, text="● غير مفحوص",
            font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED
        )
        status_badge.pack(side="right", padx=10, pady=6)

        telem_lbl = ctk.CTkLabel(
            card, text="العتاد: بانتظار الفحص... | البيئة: غير مفحوصة",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=TEXT_MUTED
        )
        telem_lbl.pack(anchor="w", padx=12, pady=(2, 4))

        # Row 1: SSH Connection
        r_conn = ctk.CTkFrame(card, fg_color="transparent")
        r_conn.pack(fill="x", padx=10, pady=3)

        ctk.CTkLabel(r_conn, text="IP/Host:", font=ctk.CTkFont(size=11)).pack(side="left")
        host_entry = ctk.CTkEntry(r_conn, width=128, height=26, fg_color=INPUT_BG, border_color=BORDER_COLOR)
        host_entry.insert(0, str(nc.get("host", "")))
        host_entry.pack(side="left", padx=(3, 8))

        ctk.CTkLabel(r_conn, text="User:", font=ctk.CTkFont(size=11)).pack(side="left")
        user_entry = ctk.CTkEntry(r_conn, width=78, height=26, fg_color=INPUT_BG, border_color=BORDER_COLOR)
        user_entry.insert(0, str(nc.get("username", "fathey")))
        user_entry.pack(side="left", padx=(3, 8))

        ctk.CTkLabel(r_conn, text="Pass:", font=ctk.CTkFont(size=11)).pack(side="left")
        pass_entry = ctk.CTkEntry(r_conn, width=85, height=26, show="•", fg_color=INPUT_BG, border_color=BORDER_COLOR)
        pass_entry.insert(0, str(nc.get("password", "")))
        pass_entry.pack(side="left", padx=(3, 3))

        def _toggle_pw(entry: ctk.CTkEntry = pass_entry):
            entry.configure(show="" if entry.cget("show") else "•")

        ctk.CTkButton(
            r_conn, text="👁", width=28, height=26, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            command=_toggle_pw
        ).pack(side="left")

        # Row 2: Serial Port + Calibration ID
        r_hw = ctk.CTkFrame(card, fg_color="transparent")
        r_hw.pack(fill="x", padx=10, pady=3)

        ctk.CTkLabel(r_hw, text="Arm Port:", font=ctk.CTkFont(size=11)).pack(side="left")
        port_combo = ctk.CTkComboBox(
            r_hw, values=["/dev/ttyACM0", "/dev/ttyACM1", "/dev/ttyUSB0"], width=155, height=26
        )
        port_combo.set(str(nc.get("serial_port", "/dev/ttyACM0")))
        port_combo.pack(side="left", padx=(4, 10), fill="x", expand=True)

        ctk.CTkLabel(r_hw, text="Calib ID:", font=ctk.CTkFont(size=11)).pack(side="left")
        calib_combo = ctk.CTkComboBox(r_hw, values=[str(nc.get("calib_id", "my_follower"))], width=135, height=26)
        calib_combo.set(str(nc.get("calib_id", "my_follower")))
        calib_combo.pack(side="left", padx=(4, 0))

        # Row 3: Model + FPS + Steps
        r_mod = ctk.CTkFrame(card, fg_color="transparent")
        r_mod.pack(fill="x", padx=10, pady=3)

        ctk.CTkLabel(r_mod, text="Model:", font=ctk.CTkFont(size=11)).pack(side="left")
        model_combo = ctk.CTkComboBox(
            r_mod, values=[str(nc.get("model_name", ""))], width=195, height=26,
            command=lambda _v, k=key: self._update_expected_cam_badge(k)
        )
        model_combo.set(str(nc.get("model_name", "")))
        model_combo.pack(side="left", padx=(4, 8), fill="x", expand=True)

        ctk.CTkLabel(r_mod, text="FPS:", font=ctk.CTkFont(size=11)).pack(side="left")
        fps_combo = ctk.CTkComboBox(r_mod, values=["30", "25", "20", "15"], width=54, height=26)
        fps_combo.set(str(nc.get("fps", 30)))
        fps_combo.pack(side="left", padx=(3, 6))

        ctk.CTkLabel(r_mod, text="Steps:", font=ctk.CTkFont(size=11)).pack(side="left")
        steps_combo = ctk.CTkComboBox(
            r_mod,
            values=["Auto", "100", "75", "50", "30"],
            width=74,
            height=26,
        )
        raw_step_disp = str(nc.get("n_action_steps", "Auto")).strip()
        if raw_step_disp.lower().startswith("auto"):
            raw_step_disp = "Auto"
        steps_combo.set(raw_step_disp)
        steps_combo.pack(side="left", padx=(3, 0))

        # Row 3b: Inference Compute Engine + Chunk Blending
        r_eng = ctk.CTkFrame(card, fg_color="transparent")
        r_eng.pack(fill="x", padx=10, pady=2)

        ctk.CTkLabel(r_eng, text="AI Engine:", font=ctk.CTkFont(size=11, weight="bold"), text_color=STATUS_INFO).pack(side="left")
        engine_choices = [
            "🚀 PC RTX GPU (Wi-Fi — 30Hz بدون تقطيع)",
            "🍓 Pi CPU محلي (بدون كمبيوتر)",
        ]
        engine_combo = ctk.CTkComboBox(r_eng, values=engine_choices, width=220, height=26)
        inf_mode = str(nc.get("inference_mode", "remote_gpu")).strip().lower()
        engine_combo.set(engine_choices[0] if inf_mode == "remote_gpu" else engine_choices[1])
        engine_combo.pack(side="left", padx=(4, 6), fill="x", expand=True)

        ctk.CTkLabel(r_eng, text="Blend:", font=ctk.CTkFont(size=11)).pack(side="left")
        blend_combo = ctk.CTkComboBox(
            r_eng,
            values=["Auto (6 steps)", "إيقاف"],
            width=115,
            height=26,
        )
        blend_disp = str(nc.get("temporal_blend", "Auto (6 steps)")).strip()
        if "0.40" in blend_disp or "0.30" in blend_disp or "0.50" in blend_disp or blend_disp.lower() == "auto":
            blend_disp = "Auto (6 steps)"
        blend_combo.set(blend_disp)
        blend_combo.pack(side="left", padx=(3, 6))

        ctk.CTkButton(
            r_eng, text="⚡ سرعة Pi", width=78, height=26,
            fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=10, weight="bold"),
            command=lambda k=key: self._boost_node_cpu(k)
        ).pack(side="right")

        # Row 4: Cameras + Expected Badge
        r_cam = ctk.CTkFrame(card, fg_color="transparent")
        r_cam.pack(fill="x", padx=10, pady=3)

        cam_choices = [str(i) for i in range(8)]
        cam_widgets: Dict[str, Dict[str, Any]] = {}
        cams_cfg = nc.get("cameras", {})
        for cname, label_txt, def_idx in (("top", "Top", 1), ("wrist", "Wrist", 0), ("front", "Front", 2)):
            slot = cams_cfg.get(cname, {})
            chk = ctk.CTkCheckBox(
                r_cam, text=f"{label_txt}:", width=54, checkbox_width=16, checkbox_height=16,
                font=ctk.CTkFont(size=11),
                command=lambda k=key: self._update_expected_cam_badge(k)
            )
            if slot.get("enabled"):
                chk.select()
            chk.pack(side="left")
            idx_cb = ctk.CTkComboBox(r_cam, values=cam_choices, width=50, height=24)
            idx_cb.set(str(slot.get("index", def_idx)))
            idx_cb.pack(side="left", padx=(2, 8))
            cam_widgets[cname] = {"chk": chk, "idx": idx_cb}

        ctk.CTkButton(
            r_cam, text="مطابقة", width=52, height=22,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=10, weight="bold"),
            command=lambda k=key: self._match_model_cameras(k)
        ).pack(side="right", padx=(4, 0))

        cam_badge = ctk.CTkLabel(r_cam, text="", font=ctk.CTkFont(size=10), text_color=TEXT_MUTED)
        cam_badge.pack(side="right", padx=4)

        # Row 5: Live Camera Snapshots Strip
        prev_row = ctk.CTkFrame(card, fg_color="transparent")
        prev_row.pack(fill="x", padx=10, pady=4)
        prev_row.grid_columnconfigure(0, weight=1)
        prev_row.grid_columnconfigure(1, weight=1)

        thumb_a = ctk.CTkLabel(
            prev_row, image=self._blank_thumb, text="كاميرا 1 (اضغط معاينة)",
            compound="top", font=ctk.CTkFont(size=10), text_color=TEXT_MUTED,
            fg_color=INPUT_BG, corner_radius=6, height=145
        )
        thumb_a.grid(row=0, column=0, padx=(0, 4), sticky="ew")

        thumb_b = ctk.CTkLabel(
            prev_row, image=self._blank_thumb, text="كاميرا 2 (اضغط معاينة)",
            compound="top", font=ctk.CTkFont(size=10), text_color=TEXT_MUTED,
            fg_color=INPUT_BG, corner_radius=6, height=145
        )
        thumb_b.grid(row=0, column=1, padx=(4, 0), sticky="ew")

        # Row 6: Setup / Deploy Actions
        r_ops1 = ctk.CTkFrame(card, fg_color="transparent")
        r_ops1.pack(fill="x", padx=10, pady=(4, 2))

        ctk.CTkButton(
            r_ops1, text="🔍 فحص العتاد", height=29,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL, font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda k=key: self._probe_node(k)
        ).pack(side="left", fill="x", expand=True, padx=(0, 3))

        ctk.CTkButton(
            r_ops1, text="📷 معاينة الكاميرات", height=29,
            fg_color=BTN_INFO, hover_color=HOVER_INFO, font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda k=key: self._capture_previews(k)
        ).pack(side="left", fill="x", expand=True, padx=3)

        ctk.CTkButton(
            r_ops1, text="⚙️ تهيئة LeRobot", height=29,
            fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER, font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda k=key: self._setup_node(k)
        ).pack(side="left", fill="x", expand=True, padx=3)

        ctk.CTkButton(
            r_ops1, text="📤 رفع الموديل والمعايرة", height=29,
            fg_color=ACCENT_PURPLE, hover_color=HOVER_PURPLE, font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda k=key: self._deploy_node(k)
        ).pack(side="left", fill="x", expand=True, padx=(3, 0))

        # Row 7: Run / Stop Actions
        r_ops2 = ctk.CTkFrame(card, fg_color="transparent")
        r_ops2.pack(fill="x", padx=10, pady=(2, 4))

        run_btn = ctk.CTkButton(
            r_ops2, text=f"▶ تشغيل الموديل على {key.upper()}", height=34,
            fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda k=key: self._start_node(k)
        )
        run_btn.pack(side="left", fill="x", expand=True, padx=(0, 4))

        stop_btn = ctk.CTkButton(
            r_ops2, text=f"⏹ إيقاف {key.upper()}", width=110, height=34,
            fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"),
            command=lambda k=key: self._stop_node(k)
        )
        stop_btn.pack(side="left")

        # Row 8: Node Log Box
        log_box = ctk.CTkTextbox(
            card, height=170, font=ctk.CTkFont(family="Consolas", size=11),
            fg_color=INPUT_BG, text_color=TEXT_PRIMARY, border_width=1, border_color=BORDER_COLOR
        )
        log_box.pack(fill="both", expand=True, padx=10, pady=(2, 10))

        self.ui_nodes[key] = {
            "status_badge": status_badge,
            "telem_lbl": telem_lbl,
            "host_entry": host_entry,
            "user_entry": user_entry,
            "pass_entry": pass_entry,
            "port_combo": port_combo,
            "calib_combo": calib_combo,
            "model_combo": model_combo,
            "fps_combo": fps_combo,
            "steps_combo": steps_combo,
            "blend_combo": blend_combo,
            "engine_combo": engine_combo,
            "cams": cam_widgets,
            "cam_badge": cam_badge,
            "thumbs": [thumb_a, thumb_b],
            "run_btn": run_btn,
            "stop_btn": stop_btn,
            "log_box": log_box,
        }
        self._node_log(key, f"جاهز للإدارة البعيدة ({nc.get('hostname', key)} @ {nc.get('host', '')}).")

    # -----------------------------------------------------------------
    # Asset & Badge Helpers
    # -----------------------------------------------------------------
    def refresh_local_assets(self) -> None:
        models = self.lerobot_runner.list_available_models()
        model_names = [m["name"] for m in models]
        profiles = self.lerobot_runner.scan_calibration_profiles()
        calib_ids = profiles.get("follower_ids", [])

        for key, w in self.ui_nodes.items():
            cur_m = w["model_combo"].get().strip()
            m_vals = list(model_names)
            if cur_m and cur_m not in m_vals:
                m_vals.insert(0, cur_m)
            if m_vals:
                w["model_combo"].configure(values=m_vals)

            cur_c = w["calib_combo"].get().strip()
            c_vals = list(calib_ids)
            if cur_c and cur_c not in c_vals:
                c_vals.insert(0, cur_c)
            if c_vals:
                w["calib_combo"].configure(values=c_vals)

            self._update_expected_cam_badge(key)

    def _resolve_local_model_dir(self, model_name: str) -> Optional[Path]:
        if not model_name:
            return None
        as_path = Path(model_name)
        if as_path.is_dir():
            ok, _, meta = self.lerobot_runner.validate_policy_directory(as_path)
            if ok:
                return Path(meta["resolved_path"])

        search_roots = (
            self.lerobot_runner.root_dir / "outputs",
            self.lerobot_runner.outputs_dir,
            self.lerobot_runner.models_dir,
            self.root_dir.parent / "Robo_I_Studio_V8" / "outputs",
            self.root_dir.parent / "Robo_I_Studio_V7.2" / "outputs",
        )
        for base in search_roots:
            cand = base / model_name
            if cand.exists():
                ok, _, meta = self.lerobot_runner.validate_policy_directory(cand)
                if ok:
                    return Path(meta["resolved_path"])

        for m in self.lerobot_runner.list_available_models():
            if m.get("name") == model_name and m.get("path"):
                return Path(m["path"])
        return None

    def _get_model_expected_cameras(self, model_name: str) -> List[str]:
        mdir = self._resolve_local_model_dir(model_name)
        if mdir is None or not (mdir / "config.json").exists():
            return []
        try:
            cfg = json.loads((mdir / "config.json").read_text(encoding="utf-8"))
            feats = cfg.get("input_features", {})
            return [k.replace("observation.images.", "") for k in feats if k.startswith("observation.images.")]
        except Exception:
            return []

    def _update_expected_cam_badge(self, key: str) -> None:
        w = self.ui_nodes[key]
        expected = self._get_model_expected_cameras(w["model_combo"].get().strip())
        enabled = [c for c in ("top", "wrist", "front") if w["cams"][c]["chk"].get()]
        if not expected:
            w["cam_badge"].configure(text="", text_color=TEXT_MUTED)
            return
        exp_txt = "+".join(c.capitalize() for c in expected)
        if set(enabled) == set(expected):
            w["cam_badge"].configure(text=f"✓ {exp_txt}", text_color=STATUS_OK)
        else:
            w["cam_badge"].configure(text=f"⚠ يحتاج: {exp_txt}", text_color=STATUS_WARN)

    def _match_model_cameras(self, key: str) -> None:
        w = self.ui_nodes[key]
        expected = self._get_model_expected_cameras(w["model_combo"].get().strip())
        if not expected:
            return
        for c in ("top", "wrist", "front"):
            if c in expected:
                w["cams"][c]["chk"].select()
            else:
                w["cams"][c]["chk"].deselect()
        self._update_expected_cam_badge(key)

    # -----------------------------------------------------------------
    # Logging & Status
    # -----------------------------------------------------------------
    def _set_top_status(self, msg: str, color: str = TEXT_MUTED) -> None:
        if self.status_callback:
            self.status_callback(msg, color)

    def _node_log(self, key: str, msg: str) -> None:
        def _append():
            if not self.winfo_exists():
                return
            box = self.ui_nodes[key]["log_box"]
            box.insert("end", f"[{time.strftime('%H:%M:%S')}] {msg}\n")
            box.see("end")

        self.after(0, _append)

    def _set_node_badge(self, key: str, text: str, color: str) -> None:
        def _apply():
            if self.winfo_exists():
                self.ui_nodes[key]["status_badge"].configure(text=text, text_color=color)

        self.after(0, _apply)

    # -----------------------------------------------------------------
    # Remote Actions
    # -----------------------------------------------------------------
    def _scan_network(self) -> None:
        self._sync_ui_to_config()
        extra = [self.cluster_cfg["nodes"][k]["host"] for k in ("pi1", "pi2")]
        self._set_top_status("🔍 جاري فحص الشبكة المحلية (SSH port 22) عن أجهزة Raspberry Pi...", STATUS_WARN)

        def _worker():
            hosts = scan_lan_ssh_hosts(extra_hosts=extra)
            if not hosts:
                self._node_log("pi1", "[Scan] لم يتم العثور على أجهزة SSH نشطة على الشبكة.")
                self.after(0, lambda: self._set_top_status("⚠ لم يتم العثور على أي جهاز SSH نشط.", STATUS_ERR))
                return
            summary = ", ".join(f"{h['host']} ({h['rtt_ms']}ms)" for h in hosts)
            for k in ("pi1", "pi2"):
                self._node_log(k, f"[LAN Scan] أجهزة SSH المتاحة: {summary}")
            self.after(0, lambda: self._set_top_status(f"✓ أجهزة SSH المكتشفة: {summary}", STATUS_OK))

        threading.Thread(target=_worker, daemon=True).start()

    def _probe_all(self) -> None:
        self._probe_node("pi1")
        self._probe_node("pi2")

    def _probe_node(self, key: str) -> None:
        self._sync_ui_to_config()
        cfg = dict(self.cluster_cfg["nodes"][key])
        self._set_node_badge(key, "● جاري الفحص...", STATUS_WARN)
        self._node_log(key, f"فحص {cfg['host']} عبر SSH...")

        def _worker():
            try:
                info = PiRemoteClient.probe_node(cfg)
                host_n = info.get("hostname", "?")
                temp = info.get("cpu_temp_c")
                gov = info.get("cpu_gov", "")
                mhz = info.get("cpu_mhz")
                throt = info.get("throttled", "")
                ram = info.get("mem_avail_mb")
                disk = info.get("disk_avail", "?")
                venv_ok = info.get("venv_ok", False)
                ver = info.get("lerobot_ver", "")
                ports = info.get("serial_ports", [])
                usb_cams = info.get("usb_cameras", [])
                models = info.get("models", {})
                calibs = info.get("calibs", [])
                pids = info.get("rollout_pids", {})

                cam_txt = ", ".join(f"video{c['primary_idx']}" for c in usb_cams) or "لا يوجد"
                port_txt = ports[0] if ports else "غير متصل"
                env_txt = f"LeRobot {ver}" if venv_ok else "غير مهيأ (اضغط تهيئة)"
                t_str = f"{temp}°C" if temp is not None else "?"
                cpu_str = f"{mhz}MHz({gov})" if mhz else ""
                th_state, th_msg = describe_throttled_flag(throt)
                th_warn = f" | {th_msg}" if th_state == "active" else ""
                telem = f"{host_n} | {cpu_str} {t_str}{th_warn} | RAM {ram}MB | {env_txt} | {port_txt} | {cam_txt}"

                self._node_log(
                    key,
                    f"[Probe ✓] {host_n} ({info.get('model', '')}) | CPU={cpu_str} throttled={throt or '?'} | Cams={cam_txt} | Serial={ports} | "
                    f"RemoteModels={list(models.keys())} | RemoteCalibs={calibs}"
                )

                def _apply():
                    if not self.winfo_exists():
                        return
                    w = self.ui_nodes[key]
                    w["telem_lbl"].configure(text=telem, text_color=STATUS_OK if venv_ok else STATUS_WARN)
                    if ports:
                        cur_p = w["port_combo"].get().strip()
                        p_vals = list(ports)
                        if cur_p and cur_p not in p_vals:
                            p_vals.append(cur_p)
                        w["port_combo"].configure(values=p_vals)
                    if pids:
                        w["status_badge"].configure(text=f"● يعمل الآن (PID {list(pids.values())[0]})", text_color=STATUS_INFO)
                    elif venv_ok and cfg.get("model_name") in models and cfg.get("calib_id") in calibs:
                        w["status_badge"].configure(text="● جاهز للتشغيل", text_color=STATUS_OK)
                    elif venv_ok:
                        w["status_badge"].configure(text="● متصل (ارفع الموديل/المعايرة)", text_color=STATUS_WARN)
                    else:
                        w["status_badge"].configure(text="● متصل (يحتاج تهيئة)", text_color=STATUS_WARN)

                self.after(0, _apply)
            except Exception as e:
                self._node_log(key, f"[Probe ✗] تعذر الاتصال بـ {cfg['host']}: {e}")
                self._set_node_badge(key, "● غير متصل", STATUS_ERR)

        threading.Thread(target=_worker, daemon=True).start()

    def _release_live_streams_if_open(self) -> None:
        if self.live_cam_win is not None and self.live_cam_win.winfo_exists():
            self.live_cam_win.stop_all_streams()

    def _open_live_cameras(self) -> None:
        self.save_cluster_config(silent=True)
        if self.live_cam_win is not None and self.live_cam_win.winfo_exists():
            self.live_cam_win.deiconify()
            self.live_cam_win.lift()
            self.live_cam_win.focus_force()
            return
        self.live_cam_win = PiLiveCamerasWindow(
            self.winfo_toplevel(),
            cluster_cfg=self.cluster_cfg,
            on_save_config=lambda: self.save_cluster_config(silent=True),
            on_log=self._node_log,
            on_closed=lambda: setattr(self, "live_cam_win", None),
        )

    def _boost_all_cpus(self) -> None:
        self._boost_node_cpu("pi1")
        self._boost_node_cpu("pi2")

    def _boost_node_cpu(self, key: str) -> None:
        self.save_cluster_config(silent=True)
        cfg = dict(self.cluster_cfg["nodes"][key])
        self._node_log(key, "[CPU Boost] جاري ضبط أقصى سرعة للمعالج (performance @ 1800MHz)...")

        def _worker():
            try:
                PiRemoteClient.boost_pi_cpu(cfg, log_cb=lambda m: self._node_log(key, m))
                self._probe_node(key)
            except Exception as e:
                self._node_log(key, f"[CPU Boost ✗] {e}")

        threading.Thread(target=_worker, daemon=True).start()

    def _capture_previews(self, key: str) -> None:
        self._release_live_streams_if_open()
        self._sync_ui_to_config()
        cfg = dict(self.cluster_cfg["nodes"][key])
        cams = cfg.get("cameras", {})
        slots: List[tuple[str, int]] = [
            (c.capitalize(), int(cams[c]["index"]))
            for c in ("top", "wrist", "front")
            if cams.get(c, {}).get("enabled")
        ]
        if not slots:
            slots = [("Video 0", 0), ("Video 2", 2)]
        slots = slots[:2]
        self._node_log(key, f"[Cameras] جاري سحب معاينة حية من {slots}...")

        def _worker():
            for slot_i, (cname, idx) in enumerate(slots):
                try:
                    img = PiRemoteClient.capture_camera_snapshot(cfg, idx)

                    def _apply(si: int = slot_i, title: str = cname, vidx: int = idx, pil_img: Optional[Image.Image] = img):
                        if not self.winfo_exists():
                            return
                        lbl = self.ui_nodes[key]["thumbs"][si]
                        if pil_img is not None:
                            ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(200, 125))
                            self.preview_images[f"{key}_{si}"] = ctk_img
                            lbl.configure(image=ctk_img, text=f"{title} (/dev/video{vidx}) ✓", text_color=STATUS_OK)
                        else:
                            lbl.configure(image=self._blank_thumb, text=f"{title} (/dev/video{vidx}) ✗ لا توجد صورة", text_color=STATUS_ERR)

                    self.after(0, _apply)
                except Exception as e:
                    self._node_log(key, f"[Camera {cname} /dev/video{idx} ✗] {e}")

        threading.Thread(target=_worker, daemon=True).start()

    def _setup_node(self, key: str) -> None:
        self.save_cluster_config(silent=True)
        cfg = dict(self.cluster_cfg["nodes"][key])
        self._set_node_badge(key, "● جاري التهيئة...", STATUS_WARN)
        self._node_log(key, f"[Setup] بدء تهيئة LeRobot 0.7.0 على {cfg['host']}...")

        def _worker():
            try:
                ok = PiRemoteClient.setup_environment(cfg, lambda m: self._node_log(key, m))
                if ok:
                    self._node_log(key, "[Setup ✓] تم تجهيز بيئة LeRobot بنجاح!")
                    self._probe_node(key)
                else:
                    self._set_node_badge(key, "● فشلت التهيئة", STATUS_ERR)
            except Exception as e:
                self._node_log(key, f"[Setup ✗] {e}")
                self._set_node_badge(key, "● خطأ تهيئة", STATUS_ERR)

        threading.Thread(target=_worker, daemon=True).start()

    def _deploy_all(self) -> None:
        self._deploy_node("pi1")
        self._deploy_node("pi2")

    def _deploy_node(self, key: str) -> None:
        self.save_cluster_config(silent=True)
        cfg = dict(self.cluster_cfg["nodes"][key])
        model_name = cfg.get("model_name", "").strip()
        calib_id = cfg.get("calib_id", "").strip()
        local_model = self._resolve_local_model_dir(model_name)
        local_calib = (
            Path.home() / ".cache" / "huggingface" / "lerobot" / "calibration"
            / "robots" / "so_follower" / f"{calib_id}.json"
        )

        if local_model is None:
            self._node_log(key, f"[Deploy ✗] لم يتم العثور محلياً على الموديل: {model_name}")
            self._set_node_badge(key, "● موديل مفقود محلياً", STATUS_ERR)
            return
        if not local_calib.exists():
            self._node_log(key, f"[Deploy ✗] ملف المعايرة غير موجود محلياً: {local_calib}")
            self._set_node_badge(key, "● معايرة مفقودة", STATUS_ERR)
            return

        self._set_node_badge(key, "● جاري الرفع...", STATUS_INFO)

        def _worker():
            try:
                ok, msg = PiRemoteClient.deploy_model_and_calib(
                    cfg, local_model, local_calib, lambda m: self._node_log(key, m)
                )
                self._node_log(key, f"[Deploy {'✓' if ok else '✗'}] {msg}")
                if ok:
                    self._probe_node(key)
                else:
                    self._set_node_badge(key, "● فشل الرفع", STATUS_ERR)
            except Exception as e:
                self._node_log(key, f"[Deploy ✗] {e}")
                self._set_node_badge(key, "● خطأ رفع", STATUS_ERR)

        threading.Thread(target=_worker, daemon=True).start()

    def _start_all(self) -> None:
        self._start_node("pi1")
        self._start_node("pi2")

    def _start_node(self, key: str) -> None:
        if self.running_flags.get(key):
            self._node_log(key, "[Notice] الموديل يعمل بالفعل على هذا الـ Pi.")
            return
        self._release_live_streams_if_open()
        self.save_cluster_config(silent=True)
        cfg = dict(self.cluster_cfg["nodes"][key])
        enabled_cams = [c for c, v in cfg.get("cameras", {}).items() if v.get("enabled")]
        if not enabled_cams:
            self._node_log(key, "[Error ✗] يجب تفعيل كاميرا واحدة على الأقل قبل التشغيل.")
            self._set_node_badge(key, "● لا توجد كاميرا مفعلة", STATUS_ERR)
            return

        inf_mode = str(cfg.get("inference_mode", "remote_gpu")).strip().lower()
        srv_port = int(cfg.get("server_port", self.server_ports.get(key, 7447)))
        local_model: Optional[Path] = None
        server_exe = ""

        if inf_mode == "remote_gpu":
            model_name = cfg.get("model_name", "").strip()
            local_model = self._resolve_local_model_dir(model_name)
            if local_model is None:
                self._node_log(key, f"[Error ✗] لتشغيل PC RTX GPU يجب وجود الموديل محلياً: {model_name}")
                self._set_node_badge(key, "● موديل مفقود محلياً", STATUS_ERR)
                return
            server_exe = self.lerobot_runner.get_cli_bin("lerobot-policy-server")

        self.stop_events[key].clear()
        self.running_flags[key] = True
        self._set_node_badge(
            key,
            "● تجهيز PC GPU..." if inf_mode == "remote_gpu" else "● يعمل الآن (Pi CPU)",
            STATUS_INFO,
        )

        def _on_exit(rc: int):
            self.running_flags[key] = False
            self.policy_servers[key] = None
            self._set_node_badge(key, "● متوقف" if rc == 0 else "● انتهى بخطأ", STATUS_OK if rc == 0 else STATUS_ERR)

        def _worker():
            srv_handle: Optional[PolicyServerHandle] = None
            pc_ip: Optional[str] = None
            chunk_size = 100
            if local_model is not None and (local_model / "config.json").exists():
                try:
                    mcfg = json.loads((local_model / "config.json").read_text(encoding="utf-8"))
                    chunk_size = int(mcfg.get("chunk_size", 100) or 100)
                except Exception:
                    chunk_size = 100
            try:
                if inf_mode == "remote_gpu" and local_model is not None:
                    srv_handle = PolicyServerHandle(key, port=srv_port)
                    self.policy_servers[key] = srv_handle
                    pc_ip = get_local_ip_for_host(cfg["host"])
                    srv_handle.start(server_exe, cfg, local_model, lambda m: self._node_log(key, m))
                    if self.stop_events[key].is_set():
                        srv_handle.stop()
                        _on_exit(0)
                        return
                    self._set_node_badge(key, f"● يعمل الآن (GPU:{srv_port})", STATUS_OK)

                PiRemoteClient.start_rollout_and_stream(
                    cfg=cfg,
                    node_key=key,
                    stop_event=self.stop_events[key],
                    log_cb=lambda m: self._node_log(key, m),
                    on_exit=_on_exit,
                    server_handle=srv_handle,
                    pc_ip=pc_ip,
                    server_port=srv_port,
                    chunk_size=chunk_size,
                )
            except Exception as e:
                if srv_handle is not None:
                    srv_handle.stop()
                self._node_log(key, f"[Start ✗] {e}")
                _on_exit(1)

        threading.Thread(target=_worker, daemon=True).start()

    def _stop_node(self, key: str) -> None:
        self._sync_ui_to_config()
        cfg = dict(self.cluster_cfg["nodes"][key])
        self.stop_events[key].set()
        self.running_flags[key] = False
        srv = self.policy_servers.get(key)
        self.policy_servers[key] = None
        self._set_node_badge(key, "● جاري الإيقاف...", STATUS_WARN)

        def _worker():
            try:
                PiRemoteClient.stop_rollout(cfg, key, log_cb=lambda m: self._node_log(key, m))
            except Exception as e:
                self._node_log(key, f"[Stop ✗] {e}")
            if srv is not None:
                srv.stop()
            self._set_node_badge(key, "● متوقف", TEXT_MUTED)

        threading.Thread(target=_worker, daemon=True).start()

    def stop_all(self) -> None:
        self._release_live_streams_if_open()
        self._stop_node("pi1")
        self._stop_node("pi2")
        self._set_top_status("⏹ تم إرسال أمر الإيقاف إلى جهازي Raspberry Pi.", STATUS_WARN)

    def shutdown(self) -> None:
        """Synchronously releases camera streams and stops local GPU servers on app exit."""
        self.save_cluster_config(silent=True)
        self._release_live_streams_if_open()
        for key in ("pi1", "pi2"):
            self.stop_events[key].set()
            srv = self.policy_servers.get(key)
            self.policy_servers[key] = None
            if srv is not None:
                srv.stop()
