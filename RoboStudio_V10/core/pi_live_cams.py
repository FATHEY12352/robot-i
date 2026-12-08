"""
Live Multi-Camera MJPEG Streamer & V4L2 Clarity Tuner Windows for RoboStudio V9.
Provides real-time continuous previews with exposure/brightness/contrast/sharpness
controls and clean device release before autonomous rollout.
"""

from __future__ import annotations

import platform
import threading
import time
from typing import Any, Callable, Dict, List, Optional, Tuple

import customtkinter as ctk
from PIL import Image

from core.pi_remote import CAMERA_PRESETS, PiRemoteClient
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


def _clamp_int(val: Any, lo: int, hi: int, default: int) -> int:
    try:
        v = int(round(float(val)))
        return max(lo, min(hi, v))
    except Exception:
        return default


class PiLiveCamerasWindow(ctk.CTkToplevel):
    """2x2 Live continuous MJPEG viewer & V4L2 clarity tuner for all Raspberry Pi cameras."""

    SLIDER_SPECS: Tuple[Tuple[str, str, int, int, int], ...] = (
        ("exposure_time_absolute", "Exposure", 5, 450, 55),
        ("gain", "Gain", 0, 63, 0),
        ("brightness", "Brightness", -64, 64, -15),
        ("contrast", "Contrast", 10, 63, 40),
        ("sharpness", "Sharpness", 0, 31, 14),
        ("saturation", "Saturation", 0, 128, 60),
    )

    def __init__(
        self,
        parent: Any,
        cluster_cfg: Dict[str, Any],
        on_save_config: Optional[Callable[[], None]] = None,
        on_log: Optional[Callable[[str, str], None]] = None,
        on_closed: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent)
        self.title("🎥 بث حي وتوضيح كاميرات الـ Raspberry Pi (Live Stream & V4L2 Clarity)")
        self.geometry("1120x820")
        self.minsize(920, 680)
        self.configure(fg_color=BG_MAIN)

        self.cluster_cfg = cluster_cfg
        self.on_save_config = on_save_config
        self.on_log = on_log
        self.on_closed = on_closed

        self._slots: List[Dict[str, Any]] = self._collect_slots()
        self._panes: Dict[str, Dict[str, Any]] = {}
        self._stop_events: Dict[str, threading.Event] = {}
        self._threads: Dict[str, threading.Thread] = {}
        self._img_refs: Dict[str, ctk.CTkImage] = {}
        self._debounce_ids: Dict[str, Any] = {}
        self._blank_img = ctk.CTkImage(
            light_image=Image.new("RGB", (400, 235), color=INPUT_BG_LIGHT),
            dark_image=Image.new("RGB", (400, 235), color=INPUT_BG_DARK),
            size=(400, 235),
        )

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        try:
            self.after(150, self.focus_force)
        except Exception:
            pass

    def _collect_slots(self) -> List[Dict[str, Any]]:
        slots: List[Dict[str, Any]] = []
        nodes = self.cluster_cfg.get("nodes", {})
        for key, tag_txt, b_col, t_col in (
            ("pi1", "Pi 1 (Arm A)", NODE_A_BORDER, P1_TAG_COLOR),
            ("pi2", "Pi 2 (Arm B)", NODE_B_BORDER, P2_TAG_COLOR),
        ):
            nc = nodes.get(key, {})
            cams = nc.get("cameras", {})
            enabled = [
                (cname, int(cams[cname].get("index", 0)))
                for cname in ("top", "wrist", "front")
                if cams.get(cname, {}).get("enabled")
            ]
            if not enabled:
                enabled = [("cam0", 0), ("cam2", 2)]
            for cname, vidx in enabled[:2]:
                slots.append({
                    "slot_id": f"{key}_{cname}_{vidx}",
                    "node_key": key,
                    "tag": f"{tag_txt} — {cname.capitalize()} (/dev/video{vidx})",
                    "video_idx": vidx,
                    "border_col": b_col,
                    "tag_col": t_col,
                })
        return slots

    def _get_saved_ctrls(self, node_key: str, video_idx: int) -> Dict[str, int]:
        nc = self.cluster_cfg.get("nodes", {}).get(node_key, {})
        saved = nc.get("cam_controls", {}).get(str(video_idx), {})
        base = dict(CAMERA_PRESETS["clarity"])
        if isinstance(saved, dict):
            for k, v in saved.items():
                try:
                    base[k] = int(v)
                except Exception:
                    pass
        return base

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        hdr.pack(fill="x", padx=10, pady=(10, 6))

        left = ctk.CTkFrame(hdr, fg_color="transparent")
        left.pack(side="left", padx=12, pady=8)
        ctk.CTkLabel(
            left,
            text="🎥 بث حي مستمر لجميع كاميرات الـ Raspberry Pi + ضبط الوضوح ومنع الوهج",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(anchor="w")
        self.global_status_lbl = ctk.CTkLabel(
            left,
            text="ملاحظة: أوقف البث أو أغلق النافذة لتحرير الكاميرات قبل تشغيل الـ Rollout",
            font=ctk.CTkFont(size=11),
            text_color=TEXT_MUTED,
        )
        self.global_status_lbl.pack(anchor="w")

        btns = ctk.CTkFrame(hdr, fg_color="transparent")
        btns.pack(side="right", padx=10, pady=8)

        ctk.CTkButton(
            btns, text="▶ تشغيل البث للكل", width=130, height=30,
            fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.start_all_streams,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btns, text="⏹ إيقاف البث (تحرير)", width=135, height=30,
            fg_color=ACCENT_AMBER, hover_color=HOVER_AMBER,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.stop_all_streams,
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btns, text="✨ توضيح الكل (مضاد الوهج)", width=155, height=30,
            fg_color=ACCENT_PURPLE, hover_color=HOVER_PURPLE,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda: self.apply_preset_all("clarity"),
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btns, text="↺ افتراضي", width=80, height=30,
            fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11),
            command=lambda: self.apply_preset_all("auto"),
        ).pack(side="left", padx=3)

        ctk.CTkButton(
            btns, text="✖ إغلاق", width=75, height=30,
            fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.on_close,
        ).pack(side="left", padx=(6, 0))

        grid = ctk.CTkScrollableFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True, padx=8, pady=(0, 8))
        grid.grid_columnconfigure(0, weight=1, uniform="live_cam")
        grid.grid_columnconfigure(1, weight=1, uniform="live_cam")

        for i, slot in enumerate(self._slots):
            self._build_pane(grid, slot, row=i // 2, col=i % 2)

    def _build_pane(self, parent: Any, slot: Dict[str, Any], row: int, col: int) -> None:
        sid = slot["slot_id"]
        nkey = slot["node_key"]
        vidx = slot["video_idx"]
        saved = self._get_saved_ctrls(nkey, vidx)

        card = ctk.CTkFrame(
            parent, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=slot["border_col"]
        )
        card.grid(row=row, column=col, sticky="nsew", padx=5, pady=5)

        top = ctk.CTkFrame(card, fg_color=CARD_HEADER, corner_radius=6)
        top.pack(fill="x", padx=8, pady=(8, 4))

        ctk.CTkLabel(
            top, text=slot["tag"], font=ctk.CTkFont(size=12, weight="bold"), text_color=slot["tag_col"]
        ).pack(side="left", padx=8, pady=5)

        fps_lbl = ctk.CTkLabel(top, text="● متوقف", font=ctk.CTkFont(size=11, weight="bold"), text_color=TEXT_MUTED)
        fps_lbl.pack(side="left", padx=6)

        ctk.CTkButton(
            top, text="⏹", width=30, height=24, fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=11, weight="bold"), command=lambda s=sid: self.stop_stream(s),
        ).pack(side="right", padx=(2, 6), pady=4)

        ctk.CTkButton(
            top, text="▶ بث", width=48, height=24, fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN,
            font=ctk.CTkFont(size=11, weight="bold"), command=lambda s=sid: self.start_stream(s),
        ).pack(side="right", padx=2, pady=4)

        ctk.CTkButton(
            top, text="✨ توضيح", width=68, height=24, fg_color=ACCENT_TEAL, hover_color=HOVER_TEAL,
            font=ctk.CTkFont(size=11, weight="bold"),
            command=lambda s=sid: self.apply_preset_slot(s, "clarity"),
        ).pack(side="right", padx=2, pady=4)

        video_lbl = ctk.CTkLabel(
            card, image=self._blank_img, text="اضغط ▶ بث للمشاهدة الحية",
            compound="top", fg_color=INPUT_BG, corner_radius=6, text_color=TEXT_MUTED, height=240,
        )
        video_lbl.pack(fill="x", padx=8, pady=(2, 6))

        ctrls_box = ctk.CTkFrame(card, fg_color=INPUT_BG, corner_radius=6)
        ctrls_box.pack(fill="x", padx=8, pady=(0, 8))

        r_mode = ctk.CTkFrame(ctrls_box, fg_color="transparent")
        r_mode.pack(fill="x", padx=8, pady=(6, 2))
        manual_var = ctk.BooleanVar(value=saved.get("auto_exposure", 1) == 1)
        chk = ctk.CTkCheckBox(
            r_mode,
            text="Manual Exposure (ضبط يدوي لمنع الوهج الأبيض)",
            variable=manual_var,
            checkbox_width=16,
            checkbox_height=16,
            font=ctk.CTkFont(size=11),
            command=lambda s=sid: self._schedule_apply(s, delay_ms=50),
        )
        chk.pack(side="left")

        ctk.CTkButton(
            r_mode, text="تطبيق الآن", width=75, height=22, fg_color=BTN_INFO, hover_color=HOVER_INFO,
            font=ctk.CTkFont(size=10, weight="bold"), command=lambda s=sid: self._apply_slot_controls_now(s),
        ).pack(side="right")

        sliders: Dict[str, Dict[str, Any]] = {}
        for cname, label_txt, lo, hi, default_v in self.SLIDER_SPECS:
            row_f = ctk.CTkFrame(ctrls_box, fg_color="transparent")
            row_f.pack(fill="x", padx=8, pady=1)

            ctk.CTkLabel(row_f, text=f"{label_txt}:", width=76, anchor="w", font=ctk.CTkFont(size=10)).pack(side="left")
            init_val = _clamp_int(saved.get(cname, default_v), lo, hi, default_v)
            val_lbl = ctk.CTkLabel(
                row_f, text=str(init_val), width=36, anchor="e",
                font=ctk.CTkFont(family="Consolas", size=10), text_color=TEXT_PRIMARY,
            )
            val_lbl.pack(side="right")

            slider = ctk.CTkSlider(
                row_f,
                from_=lo,
                to=hi,
                number_of_steps=max(1, hi - lo),
                height=14,
                command=lambda val, s=sid, v_lbl=val_lbl: self._on_slider_move(s, v_lbl, val),
            )
            slider.set(init_val)
            slider.pack(side="left", fill="x", expand=True, padx=4)
            sliders[cname] = {"slider": slider, "val_lbl": val_lbl, "lo": lo, "hi": hi}

        self._panes[sid] = {
            "slot": slot,
            "fps_lbl": fps_lbl,
            "video_lbl": video_lbl,
            "manual_exp": manual_var,
            "sliders": sliders,
        }

    def _on_slider_move(self, slot_id: str, val_lbl: ctk.CTkLabel, value: float) -> None:
        val_lbl.configure(text=str(int(round(value))))
        self._schedule_apply(slot_id, delay_ms=220)

    def _schedule_apply(self, slot_id: str, delay_ms: int = 200) -> None:
        prev = self._debounce_ids.get(slot_id)
        if prev is not None:
            try:
                self.after_cancel(prev)
            except Exception:
                pass
        self._debounce_ids[slot_id] = self.after(delay_ms, lambda s=slot_id: self._apply_slot_controls_now(s))

    def _gather_slot_controls(self, slot_id: str) -> Dict[str, int]:
        pane = self._panes[slot_id]
        manual = bool(pane["manual_exp"].get())
        ctrls: Dict[str, int] = {"auto_exposure": 1 if manual else 3}
        for cname, item in pane["sliders"].items():
            if cname == "exposure_time_absolute" and not manual:
                continue
            ctrls[cname] = int(round(item["slider"].get()))
        ctrls["gamma"] = 95 if manual else 105
        ctrls["backlight_compensation"] = 0
        return ctrls

    def _apply_slot_controls_now(self, slot_id: str) -> None:
        if not self.winfo_exists() or slot_id not in self._panes:
            return
        pane = self._panes[slot_id]
        slot = pane["slot"]
        nkey = slot["node_key"]
        vidx = slot["video_idx"]
        cfg = dict(self.cluster_cfg["nodes"][nkey])
        ctrls = self._gather_slot_controls(slot_id)

        nc = self.cluster_cfg["nodes"][nkey]
        nc.setdefault("cam_controls", {})[str(vidx)] = dict(ctrls)
        if self.on_save_config:
            self.on_save_config()

        def _worker():
            ok = PiRemoteClient.apply_camera_controls(
                cfg,
                vidx,
                ctrls,
                log_cb=(lambda m: self.on_log(nkey, m)) if self.on_log else None,
            )
            if self.winfo_exists():
                self.after(
                    0,
                    lambda: self.global_status_lbl.configure(
                        text=f"{'✓ تم ضبط الكاميرا' if ok else '⚠ تعذر ضبط الكاميرا'}: {slot['tag']}",
                        text_color=STATUS_OK if ok else STATUS_ERR,
                    ),
                )

        threading.Thread(target=_worker, daemon=True).start()

    def apply_preset_slot(self, slot_id: str, preset_name: str) -> None:
        preset = CAMERA_PRESETS.get(preset_name, CAMERA_PRESETS["clarity"])
        pane = self._panes[slot_id]
        pane["manual_exp"].set(preset.get("auto_exposure", 1) == 1)
        for cname, item in pane["sliders"].items():
            if cname in preset:
                v = _clamp_int(preset[cname], item["lo"], item["hi"], preset[cname])
                item["slider"].set(v)
                item["val_lbl"].configure(text=str(v))
        self._apply_slot_controls_now(slot_id)

    def apply_preset_all(self, preset_name: str) -> None:
        for sid in self._panes:
            self.apply_preset_slot(sid, preset_name)

    def start_stream(self, slot_id: str) -> None:
        if slot_id not in self._panes:
            return
        prev_ev = self._stop_events.get(slot_id)
        if prev_ev is not None and not prev_ev.is_set():
            return

        pane = self._panes[slot_id]
        slot = pane["slot"]
        nkey = slot["node_key"]
        vidx = slot["video_idx"]
        cfg = dict(self.cluster_cfg["nodes"][nkey])
        ctrls = self._gather_slot_controls(slot_id)

        ev = threading.Event()
        self._stop_events[slot_id] = ev
        pane["fps_lbl"].configure(text="● جاري الاتصال...", text_color=STATUS_WARN)

        def _on_frame(pil_img: Image.Image, fps_val: float):
            if ev.is_set() or not self.winfo_exists():
                return

            def _apply():
                if ev.is_set() or not self.winfo_exists():
                    return
                ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(400, 235))
                old = self._img_refs.get(slot_id)
                self._img_refs[slot_id] = ctk_img
                pane["video_lbl"].configure(image=ctk_img, text="")
                del old
                pane["fps_lbl"].configure(text=f"● LIVE {fps_val:.1f} FPS", text_color=STATUS_OK)

            self.after(0, _apply)

        def _on_err(msg: str):
            if self.on_log:
                self.on_log(nkey, f"[LiveStream ✗] {msg}")
            if self.winfo_exists():
                self.after(
                    0,
                    lambda: pane["fps_lbl"].configure(text="● خطأ / متوقف", text_color=STATUS_ERR),
                )

        def _worker():
            PiRemoteClient.apply_camera_controls(cfg, vidx, ctrls)
            PiRemoteClient.stream_camera_mjpeg(
                cfg=cfg,
                video_idx=vidx,
                stop_event=ev,
                frame_cb=_on_frame,
                err_cb=_on_err,
            )

        t = threading.Thread(target=_worker, daemon=True)
        self._threads[slot_id] = t
        t.start()
        self.global_status_lbl.configure(
            text="🔴 البث الحي نشط — اضغط 'إيقاف البث (تحرير)' قبل تشغيل الذكاء الاصطناعي",
            text_color=STATUS_INFO,
        )

    def stop_stream(self, slot_id: str) -> None:
        ev = self._stop_events.get(slot_id)
        if ev is not None:
            ev.set()
        if slot_id in self._panes and self.winfo_exists():
            pane = self._panes[slot_id]
            pane["fps_lbl"].configure(text="● متوقف", text_color=TEXT_MUTED)
            pane["video_lbl"].configure(image=self._blank_img, text="متوقف — الكاميرا محررة")

    def start_all_streams(self) -> None:
        for sid in self._panes:
            self.start_stream(sid)

    def stop_all_streams(self) -> None:
        for sid in list(self._panes):
            self.stop_stream(sid)

        nodes = self.cluster_cfg.get("nodes", {})

        def _cleanup():
            for nkey in ("pi1", "pi2"):
                nc = nodes.get(nkey)
                if nc:
                    PiRemoteClient.stop_camera_streams(dict(nc))

        threading.Thread(target=_cleanup, daemon=True).start()
        if self.winfo_exists():
            self.global_status_lbl.configure(
                text="✓ تم إيقاف البث وتحرير كل الكاميرات — جاهز للتشغيل",
                text_color=STATUS_OK,
            )

    def on_close(self) -> None:
        self.stop_all_streams()
        if self.on_closed:
            try:
                self.on_closed()
            except Exception:
                pass
        self.destroy()


class LocalLiveCamerasWindow(ctk.CTkToplevel):
    """Live continuous multi-camera preview & clarity tuner for local PC OpenCV cameras (Tab 4)."""

    def __init__(
        self,
        parent: Any,
        cam_slots: List[Tuple[str, int]],
        width: int = 640,
        height: int = 480,
        use_mjpg: bool = True,
        on_closed: Optional[Callable[[], None]] = None,
    ):
        super().__init__(parent)
        self.title("🎥 بث حي للكاميرات المحلية (Local PC Live Cameras)")
        self.geometry("980x620")
        self.configure(fg_color=BG_MAIN)

        self.cam_slots = cam_slots
        self.req_w = int(width)
        self.req_h = int(height)
        self.use_mjpg = bool(use_mjpg)
        self.on_closed = on_closed

        self._stop_ev = threading.Event()
        self._caps: Dict[int, Any] = {}
        self._img_refs: Dict[str, ctk.CTkImage] = {}
        self._panes: Dict[str, Dict[str, Any]] = {}
        self._blank_img = ctk.CTkImage(
            light_image=Image.new("RGB", (300, 210), color=INPUT_BG_LIGHT),
            dark_image=Image.new("RGB", (300, 210), color=INPUT_BG_DARK),
            size=(300, 210),
        )

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(120, self._start_streams)

    def _build_ui(self) -> None:
        hdr = ctk.CTkFrame(self, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        hdr.pack(fill="x", padx=10, pady=(10, 6))
        ctk.CTkLabel(
            hdr,
            text="🎥 بث حي للكاميرات المتصلة بالكمبيوتر (يتم تحريرها تلقائياً عند الإيقاف أو الإغلاق)",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=TEXT_PRIMARY,
        ).pack(side="left", padx=12, pady=8)

        ctk.CTkButton(
            hdr, text="✖ إيقاف وتحرير الكاميرات", width=165, height=30,
            fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=11, weight="bold"), command=self.on_close,
        ).pack(side="right", padx=10, pady=8)

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.pack(fill="both", expand=True, padx=8, pady=(0, 8))

        for col_i, (cname, idx) in enumerate(self.cam_slots):
            row.grid_columnconfigure(col_i, weight=1, uniform="loc_cam")
            card = ctk.CTkFrame(row, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
            card.grid(row=0, column=col_i, sticky="nsew", padx=4, pady=4)

            top = ctk.CTkFrame(card, fg_color=CARD_HEADER, corner_radius=6)
            top.pack(fill="x", padx=6, pady=(6, 4))
            ctk.CTkLabel(top, text=f"{cname} (Cam {idx})", font=ctk.CTkFont(size=12, weight="bold"), text_color=TEXT_PRIMARY).pack(side="left", padx=8, pady=4)
            fps_lbl = ctk.CTkLabel(top, text="● فتح...", font=ctk.CTkFont(size=11), text_color=STATUS_WARN)
            fps_lbl.pack(side="right", padx=8)

            v_lbl = ctk.CTkLabel(card, image=self._blank_img, text="جاري التشغيل...", compound="top", fg_color=INPUT_BG, height=220)
            v_lbl.pack(fill="both", expand=True, padx=6, pady=6)

            sl_box = ctk.CTkFrame(card, fg_color=INPUT_BG, corner_radius=6)
            sl_box.pack(fill="x", padx=6, pady=(0, 6))
            exp_s = ctk.CTkSlider(sl_box, from_=-11, to=-1, number_of_steps=10, height=14, command=lambda v, i=idx: self._set_prop(i, "exp", v))
            exp_s.set(-5)
            ctk.CTkLabel(sl_box, text="Exposure:", font=ctk.CTkFont(size=10)).pack(anchor="w", padx=6, pady=(4, 0))
            exp_s.pack(fill="x", padx=6, pady=2)

            bri_s = ctk.CTkSlider(sl_box, from_=-64, to=64, number_of_steps=64, height=14, command=lambda v, i=idx: self._set_prop(i, "bri", v))
            bri_s.set(0)
            ctk.CTkLabel(sl_box, text="Brightness:", font=ctk.CTkFont(size=10)).pack(anchor="w", padx=6)
            bri_s.pack(fill="x", padx=6, pady=(2, 6))

            self._panes[cname] = {"idx": idx, "fps_lbl": fps_lbl, "video_lbl": v_lbl}

    def _set_prop(self, idx: int, kind: str, val: float) -> None:
        cap = self._caps.get(idx)
        if cap is None:
            return
        try:
            import cv2
            if kind == "exp":
                cap.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
                cap.set(cv2.CAP_PROP_EXPOSURE, float(val))
            elif kind == "bri":
                cap.set(cv2.CAP_PROP_BRIGHTNESS, float(val))
        except Exception:
            pass

    def _start_streams(self) -> None:
        for cname, item in self._panes.items():
            threading.Thread(target=self._cam_loop, args=(cname, item["idx"]), daemon=True).start()

    def _cam_loop(self, cname: str, idx: int) -> None:
        cap = None
        try:
            import cv2
            try:
                cv2.setLogLevel(0)
            except Exception:
                pass
            cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if platform.system() == "Windows" else cv2.VideoCapture(idx)
            if not cap.isOpened():
                cap.release()
                cap = cv2.VideoCapture(idx)
            if not cap.isOpened():
                if self.winfo_exists():
                    self.after(0, lambda c=cname: self._panes[c]["fps_lbl"].configure(text="✗ مشغولة", text_color=STATUS_ERR))
                return
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.req_w)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.req_h)
            if self.use_mjpg:
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
            self._caps[idx] = cap

            fps_t0 = time.monotonic()
            frames = 0
            fps_val = 0.0
            last_ui = 0.0
            while not self._stop_ev.is_set():
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.03)
                    continue
                frames += 1
                now = time.monotonic()
                if now - fps_t0 >= 1.0:
                    fps_val = frames / (now - fps_t0)
                    frames = 0
                    fps_t0 = now
                if now - last_ui >= 0.066:
                    last_ui = now
                    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                    pil_img = Image.fromarray(rgb)
                    if self.winfo_exists() and not self._stop_ev.is_set():
                        self.after(0, lambda c=cname, p=pil_img, f=fps_val: self._update_frame(c, p, f))
        except Exception:
            pass
        finally:
            self._caps.pop(idx, None)
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass

    def _update_frame(self, cname: str, pil_img: Image.Image, fps_val: float) -> None:
        if self._stop_ev.is_set() or not self.winfo_exists():
            return
        pane = self._panes[cname]
        ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(300, 210))
        old = self._img_refs.get(cname)
        self._img_refs[cname] = ctk_img
        pane["video_lbl"].configure(image=ctk_img, text="")
        del old
        pane["fps_lbl"].configure(text=f"● LIVE {fps_val:.1f} FPS", text_color=STATUS_OK)

    def on_close(self) -> None:
        self._stop_ev.set()
        for cap in list(self._caps.values()):
            try:
                cap.release()
            except Exception:
                pass
        self._caps.clear()
        if self.on_closed:
            try:
                self.on_closed()
            except Exception:
                pass
        self.destroy()
