"""
RoboStudio V10 — Dedicated External Camera Video Recorder (B-Roll / Conference Recorder).

Runs OpenCV capture + MP4 encoding strictly on a background thread so the GUI remains
smooth at 60 FPS even while recording 720p/1080p video from an external camera (e.g.
Digma DiCam 880 on CAM 3). Supports manual REC/STOP, custom save folder picker, live
throttled preview, and Auto-Record synchronization with LeRobot Record & Rollout.
"""

from __future__ import annotations

import os
import platform
import subprocess
import threading
import time
from pathlib import Path
from tkinter import filedialog
from typing import Any, Callable, Dict, List, Optional, Tuple

import customtkinter as ctk
from PIL import Image

from core.theme import (
    ACCENT_BLUE,
    ACCENT_GREEN,
    ACCENT_RED,
    BORDER_COLOR,
    BTN_NEUTRAL,
    CARD_BG,
    CARD_HEADER,
    HOVER_BLUE,
    HOVER_GREEN,
    HOVER_NEUTRAL,
    HOVER_RED,
    INPUT_BG,
    INPUT_BG_DARK,
    INPUT_BG_LIGHT,
    STATUS_ERR,
    STATUS_INFO,
    STATUS_OK,
    STATUS_WARN,
    TEXT_MUTED,
    TEXT_PRIMARY,
)


class VideoRecorderEngine:
    """Headless threaded OpenCV preview & MP4 recorder."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: Optional[threading.Thread] = None
        self._stop_evt = threading.Event()
        self._preview_active = False
        self._recording = False
        self._writer: Any = None
        self._output_path: Optional[Path] = None
        self._cam_idx: int = 3
        self._width: int = 1280
        self._height: int = 720
        self._fps: int = 30
        self._latest_rgb: Any = None
        self._frame_seq: int = 0
        self._rec_frames: int = 0
        self._rec_started_at: float = 0.0
        self._last_error: str = ""
        self._actual_res: Tuple[int, int] = (0, 0)

    @property
    def is_previewing(self) -> bool:
        return self._preview_active

    @property
    def is_recording(self) -> bool:
        return self._recording

    @property
    def output_path(self) -> Optional[Path]:
        return self._output_path

    @property
    def last_error(self) -> str:
        return self._last_error

    def get_stats(self) -> Dict[str, Any]:
        elapsed = (time.monotonic() - self._rec_started_at) if self._recording else 0.0
        size_mb = 0.0
        if self._output_path and self._output_path.exists():
            try:
                size_mb = self._output_path.stat().st_size / (1024 * 1024)
            except OSError:
                size_mb = 0.0
        return {
            "previewing": self._preview_active,
            "recording": self._recording,
            "frames": self._rec_frames,
            "elapsed_s": elapsed,
            "size_mb": size_mb,
            "path": str(self._output_path) if self._output_path else "",
            "res": self._actual_res,
            "error": self._last_error,
        }

    def get_latest_frame(self) -> Tuple[int, Any]:
        with self._lock:
            return self._frame_seq, self._latest_rgb

    def _open_capture(self, cam_idx: int, width: int, height: int, fps: int):
        import cv2

        try:
            cv2.setLogLevel(0)
        except Exception:
            pass

        def _try_open(use_dshow: bool, apply_props: bool):
            cap = (
                cv2.VideoCapture(cam_idx, cv2.CAP_DSHOW)
                if (use_dshow and platform.system() == "Windows")
                else cv2.VideoCapture(cam_idx)
            )
            if not cap.isOpened():
                cap.release()
                return None
            if apply_props:
                if width > 0 and height > 0:
                    cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
                    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
            ok, frm = cap.read()
            if ok and frm is not None:
                return cap
            cap.release()
            return None

        # Try requested size first; fall back cleanly to native camera mode (fixes UVC action cams like DiCam 880)
        for use_dshow, apply_props in (
            (True, True),
            (True, False),
            (False, True),
            (False, False),
        ):
            cap = _try_open(use_dshow, apply_props)
            if cap is not None:
                return cap
        return None

    def start_preview(self, cam_idx: int, width: int = 1280, height: int = 720, fps: int = 30) -> bool:
        if self._preview_active and self._cam_idx == cam_idx:
            return True
        self.stop_all()
        self._cam_idx = int(cam_idx)
        self._width = int(width)
        self._height = int(height)
        self._fps = max(5, int(fps))
        self._last_error = ""
        self._stop_evt.clear()
        self._preview_active = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True, name="v10-video-rec")
        self._thread.start()
        return True

    def start_recording(
        self,
        cam_idx: int,
        save_dir: Path,
        prefix: str = "training",
        width: int = 1280,
        height: int = 720,
        fps: int = 30,
    ) -> Tuple[bool, str]:
        save_dir = Path(save_dir)
        save_dir.mkdir(parents=True, exist_ok=True)
        clean_prefix = "".join(ch if (ch.isalnum() or ch in ("_", "-")) else "_" for ch in (prefix.strip() or "video"))
        ts = time.strftime("%Y%m%d_%H%M%S")
        out_path = save_dir / f"{clean_prefix}_{ts}.mp4"

        if not self._preview_active or self._cam_idx != int(cam_idx):
            self.start_preview(cam_idx=cam_idx, width=width, height=height, fps=fps)

        with self._lock:
            self._output_path = out_path
            self._rec_frames = 0
            self._rec_started_at = time.monotonic()
            self._writer = None  # initialized lazily on first real frame to match exact WxH
            self._recording = True
        return True, str(out_path)

    def stop_recording(self) -> Tuple[bool, str]:
        with self._lock:
            was_rec = self._recording
            self._recording = False
            w = self._writer
            self._writer = None
            out = str(self._output_path) if self._output_path else ""
        if w is not None:
            try:
                w.release()
            except Exception:
                pass
        return was_rec, out

    def stop_all(self) -> None:
        self.stop_recording()
        self._stop_evt.set()
        self._preview_active = False
        th = self._thread
        if th is not None and th.is_alive() and th is not threading.current_thread():
            th.join(timeout=1.5)
        self._thread = None

    def _capture_loop(self) -> None:
        import cv2

        cap = None
        try:
            cap = self._open_capture(self._cam_idx, self._width, self._height, self._fps)
            if cap is None:
                self._last_error = f"Camera {self._cam_idx} could not be opened (busy or unplugged)."
                self._preview_active = False
                self._recording = False
                return

            frame_period = 1.0 / max(5.0, float(self._fps))
            while not self._stop_evt.is_set():
                t0 = time.perf_counter()
                ok, frame = cap.read()
                if not ok or frame is None:
                    time.sleep(0.03)
                    continue
                h, w = frame.shape[:2]
                self._actual_res = (w, h)

                with self._lock:
                    if self._recording and self._output_path is not None:
                        if self._writer is None:
                            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
                            wr = cv2.VideoWriter(str(self._output_path), fourcc, float(self._fps), (w, h))
                            if not wr.isOpened():
                                fallback = self._output_path.with_suffix(".avi")
                                self._output_path = fallback
                                wr = cv2.VideoWriter(
                                    str(fallback), cv2.VideoWriter_fourcc(*"MJPG"), float(self._fps), (w, h)
                                )
                            self._writer = wr
                        if self._writer is not None and self._writer.isOpened():
                            self._writer.write(frame)
                            self._rec_frames += 1

                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                with self._lock:
                    self._latest_rgb = rgb
                    self._frame_seq += 1

                sleep_t = frame_period - (time.perf_counter() - t0)
                if sleep_t > 0.002:
                    time.sleep(sleep_t)
        except Exception as e:
            self._last_error = str(e)
        finally:
            self.stop_recording()
            if cap is not None:
                try:
                    cap.release()
                except Exception:
                    pass
            self._preview_active = False


class VideoRecorderPanel(ctk.CTkFrame):
    """Dedicated UI panel for external B-Roll / Training Video Recording."""

    def __init__(
        self,
        parent: Any,
        root_dir: Path,
        i18n: Any = None,
        initial_cam: int = 3,
        initial_dir: str = "",
        initial_auto: bool = True,
        on_profile_changed: Optional[Callable[[], None]] = None,
        status_callback: Optional[Callable[[str, Any], None]] = None,
    ):
        super().__init__(parent, fg_color="transparent")
        self.root_dir = Path(root_dir)
        self.i18n = i18n
        self.on_profile_changed = on_profile_changed
        self.status_callback = status_callback

        self.engine = VideoRecorderEngine()
        default_dir = Path(initial_dir) if initial_dir else (self.root_dir / "recordings")
        default_dir.mkdir(parents=True, exist_ok=True)
        self.save_dir_var = ctk.StringVar(value=str(default_dir))
        self.cam_var = ctk.StringVar(value=str(initial_cam))
        self.res_var = ctk.StringVar(value="640x480")
        self.fps_var = ctk.StringVar(value="30")
        self.prefix_var = ctk.StringVar(value="conference_session")
        self.auto_record_var = ctk.BooleanVar(value=bool(initial_auto))

        self._last_seq = -1
        self._ctk_img: Any = None
        self._blank_img = ctk.CTkImage(
            light_image=Image.new("RGB", (640, 360), color=INPUT_BG_LIGHT),
            dark_image=Image.new("RGB", (640, 360), color=INPUT_BG_DARK),
            size=(640, 360),
        )
        self._ui_job: Optional[str] = None
        self._build_ui()
        self._schedule_ui_refresh()

    def _t(self, key: str) -> str:
        return self.i18n.t(key) if self.i18n is not None else key

    def _build_ui(self) -> None:
        # Header card
        hdr = ctk.CTkFrame(self, fg_color=CARD_HEADER, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        hdr.pack(fill="x", padx=10, pady=(8, 6))

        self.title_lbl = ctk.CTkLabel(
            hdr, text=self._t("vid_title"), font=ctk.CTkFont(family="Segoe UI", size=15, weight="bold"), text_color=TEXT_PRIMARY
        )
        self.title_lbl.pack(side="left", padx=14, pady=10)

        self.rec_badge = ctk.CTkLabel(
            hdr, text="STANDBY", font=ctk.CTkFont(family="Consolas", size=12, weight="bold"), text_color=TEXT_MUTED
        )
        self.rec_badge.pack(side="right", padx=14)

        # Controls card
        ctrl = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        ctrl.pack(fill="x", padx=10, pady=6)

        row1 = ctk.CTkFrame(ctrl, fg_color="transparent")
        row1.pack(fill="x", padx=12, pady=(10, 4))

        self.lbl_cam = ctk.CTkLabel(row1, text=self._t("vid_cam_idx"), font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_cam.pack(side="left", padx=(0, 6))
        self.cam_combo = ctk.CTkComboBox(row1, values=[str(i) for i in range(8)], variable=self.cam_var, width=72, command=lambda _: self._notify_change())
        self.cam_combo.pack(side="left", padx=4)

        self.scan_btn = ctk.CTkButton(
            row1, text=self._t("vid_scan_cams"), width=110, height=28, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            font=ctk.CTkFont(size=11), command=self._scan_cameras
        )
        self.scan_btn.pack(side="left", padx=(6, 14))

        self.lbl_res = ctk.CTkLabel(row1, text=self._t("vid_res"), font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_res.pack(side="left", padx=(0, 6))
        self.res_combo = ctk.CTkComboBox(row1, values=["640x480", "1280x720", "1920x1080"], variable=self.res_var, width=112)
        self.res_combo.pack(side="left", padx=4)

        self.lbl_fps = ctk.CTkLabel(row1, text=self._t("vid_fps"), font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_fps.pack(side="left", padx=(12, 6))
        self.fps_combo = ctk.CTkComboBox(row1, values=["30", "25", "20", "15"], variable=self.fps_var, width=70)
        self.fps_combo.pack(side="left", padx=4)

        self.lbl_prefix = ctk.CTkLabel(row1, text=self._t("vid_prefix"), font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_prefix.pack(side="left", padx=(14, 6))
        self.prefix_entry = ctk.CTkEntry(row1, textvariable=self.prefix_var, width=170)
        self.prefix_entry.pack(side="left", padx=4)

        row2 = ctk.CTkFrame(ctrl, fg_color="transparent")
        row2.pack(fill="x", padx=12, pady=4)

        self.lbl_dir = ctk.CTkLabel(row2, text=self._t("vid_save_dir"), font=ctk.CTkFont(size=12, weight="bold"))
        self.lbl_dir.pack(side="left", padx=(0, 6))
        self.dir_entry = ctk.CTkEntry(row2, textvariable=self.save_dir_var)
        self.dir_entry.pack(side="left", fill="x", expand=True, padx=4)

        self.browse_btn = ctk.CTkButton(
            row2, text=self._t("vid_browse"), width=105, height=28, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            command=self._browse_folder
        )
        self.browse_btn.pack(side="left", padx=4)

        self.open_dir_btn = ctk.CTkButton(
            row2, text=self._t("vid_open_dir"), width=105, height=28, fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL,
            command=self._open_save_folder
        )
        self.open_dir_btn.pack(side="left", padx=(2, 0))

        row3 = ctk.CTkFrame(ctrl, fg_color="transparent")
        row3.pack(fill="x", padx=12, pady=(6, 10))

        self.auto_chk = ctk.CTkCheckBox(
            row3, text=self._t("vid_auto_sync"), variable=self.auto_record_var,
            font=ctk.CTkFont(size=12, weight="bold"), command=self._notify_change
        )
        self.auto_chk.pack(side="left", padx=(0, 12))

        self.rec_btn = ctk.CTkButton(
            row3, text=self._t("vid_rec_start"), width=170, height=34, fg_color=ACCENT_RED, hover_color=HOVER_RED,
            font=ctk.CTkFont(size=12, weight="bold"), command=self.toggle_recording
        )
        self.rec_btn.pack(side="right", padx=4)

        self.prev_btn = ctk.CTkButton(
            row3, text=self._t("vid_preview_start"), width=140, height=34, fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE,
            font=ctk.CTkFont(size=12, weight="bold"), command=self.toggle_preview
        )
        self.prev_btn.pack(side="right", padx=4)

        # Live Preview Card
        prev_card = ctk.CTkFrame(self, fg_color=CARD_BG, corner_radius=8, border_width=1, border_color=BORDER_COLOR)
        prev_card.pack(fill="both", expand=True, padx=10, pady=(6, 10))

        self.preview_lbl = ctk.CTkLabel(
            prev_card,
            image=self._blank_img,
            text="Camera Standby — Click 'Start Preview' or 'Record Video'",
            compound="center",
            font=ctk.CTkFont(family="Segoe UI", size=13),
            text_color=TEXT_MUTED,
        )
        self.preview_lbl.pack(fill="both", expand=True, padx=12, pady=12)

        self.info_lbl = ctk.CTkLabel(
            prev_card, text="Ready • Select camera index (e.g. CAM 3 = Digma DiCam 880) and destination folder.",
            font=ctk.CTkFont(family="Consolas", size=11), text_color=STATUS_INFO
        )
        self.info_lbl.pack(anchor="w", padx=14, pady=(0, 8))

    def apply_language(self) -> None:
        self.title_lbl.configure(text=self._t("vid_title"))
        self.lbl_cam.configure(text=self._t("vid_cam_idx"))
        self.scan_btn.configure(text=self._t("vid_scan_cams"))
        self.lbl_res.configure(text=self._t("vid_res"))
        self.lbl_fps.configure(text=self._t("vid_fps"))
        self.lbl_prefix.configure(text=self._t("vid_prefix"))
        self.lbl_dir.configure(text=self._t("vid_save_dir"))
        self.browse_btn.configure(text=self._t("vid_browse"))
        self.open_dir_btn.configure(text=self._t("vid_open_dir"))
        self.auto_chk.configure(text=self._t("vid_auto_sync"))
        self.prev_btn.configure(text=self._t("vid_preview_stop" if self.engine.is_previewing else "vid_preview_start"))
        self.rec_btn.configure(text=self._t("vid_rec_stop" if self.engine.is_recording else "vid_rec_start"))

    def _notify_change(self) -> None:
        if self.on_profile_changed:
            try:
                self.on_profile_changed()
            except Exception:
                pass

    def _parse_params(self) -> Tuple[int, int, int, int]:
        try:
            cam_idx = int(self.cam_var.get().strip())
        except ValueError:
            cam_idx = 3
        try:
            w_s, h_s = self.res_var.get().lower().split("x")
            w, h = int(w_s), int(h_s)
        except Exception:
            w, h = 1280, 720
        try:
            fps = int(self.fps_var.get().strip())
        except ValueError:
            fps = 30
        return cam_idx, w, h, fps

    def _browse_folder(self) -> None:
        chosen = filedialog.askdirectory(title="Select Video Save Folder", initialdir=self.save_dir_var.get())
        if chosen:
            self.save_dir_var.set(chosen)
            self._notify_change()

    def _open_save_folder(self) -> None:
        p = Path(self.save_dir_var.get() or (self.root_dir / "recordings"))
        p.mkdir(parents=True, exist_ok=True)
        try:
            if platform.system() == "Windows":
                os.startfile(str(p))
            elif platform.system() == "Darwin":
                subprocess.run(["open", str(p)])
            else:
                subprocess.run(["xdg-open", str(p)])
        except Exception:
            pass

    def _scan_cameras(self) -> None:
        self.info_lbl.configure(text="Scanning USB cameras (0..6)...", text_color=STATUS_WARN)

        def _worker() -> None:
            import cv2
            try:
                cv2.setLogLevel(0)
            except Exception:
                pass
            found: List[str] = []
            descs: List[str] = []
            for idx in range(7):
                if self.engine.is_previewing and idx == self.engine._cam_idx:
                    found.append(str(idx))
                    descs.append(f"CAM {idx} (Active)")
                    continue
                cap = None
                try:
                    cap = cv2.VideoCapture(idx, cv2.CAP_DSHOW) if platform.system() == "Windows" else cv2.VideoCapture(idx)
                    if cap.isOpened():
                        ok, frm = cap.read()
                        if ok and frm is not None:
                            h, w = frm.shape[:2]
                            found.append(str(idx))
                            descs.append(f"CAM {idx} ({w}x{h})")
                except Exception:
                    pass
                finally:
                    if cap is not None:
                        cap.release()

            def _apply() -> None:
                if not self.winfo_exists():
                    return
                if found:
                    self.cam_combo.configure(values=found)
                    self.info_lbl.configure(text="Detected: " + " | ".join(descs), text_color=STATUS_OK)
                else:
                    self.info_lbl.configure(text="No available USB cameras detected.", text_color=STATUS_ERR)

            self.after(0, _apply)

        threading.Thread(target=_worker, daemon=True).start()

    def toggle_preview(self) -> None:
        if self.engine.is_previewing:
            self.engine.stop_all()
            self.prev_btn.configure(text=self._t("vid_preview_start"), fg_color=ACCENT_BLUE, hover_color=HOVER_BLUE)
            self.rec_btn.configure(text=self._t("vid_rec_start"), fg_color=ACCENT_RED, hover_color=HOVER_RED)
            self.preview_lbl.configure(image=self._blank_img, text="Camera Stopped")
            self.rec_badge.configure(text="STANDBY", text_color=TEXT_MUTED)
        else:
            cam_idx, w, h, fps = self._parse_params()
            self.engine.start_preview(cam_idx=cam_idx, width=w, height=h, fps=fps)
            self.prev_btn.configure(text=self._t("vid_preview_stop"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL)
            self.info_lbl.configure(text=f"Opening CAM {cam_idx} ({w}x{h} @ {fps} FPS)...", text_color=STATUS_INFO)

    def toggle_recording(self) -> None:
        if self.engine.is_recording:
            self.stop_video_recording()
        else:
            self.start_video_recording()

    def start_video_recording(self, prefix_override: Optional[str] = None) -> Tuple[bool, str]:
        cam_idx, w, h, fps = self._parse_params()
        save_dir = Path(self.save_dir_var.get().strip() or (self.root_dir / "recordings"))
        prefix = prefix_override or self.prefix_var.get().strip() or "training"
        ok, path_str = self.engine.start_recording(
            cam_idx=cam_idx, save_dir=save_dir, prefix=prefix, width=w, height=h, fps=fps
        )
        if ok:
            self.rec_btn.configure(text=self._t("vid_rec_stop"), fg_color=ACCENT_GREEN, hover_color=HOVER_GREEN)
            self.prev_btn.configure(text=self._t("vid_preview_stop"), fg_color=BTN_NEUTRAL, hover_color=HOVER_NEUTRAL)
            self.info_lbl.configure(text=f"● Recording CAM {cam_idx} -> {path_str}", text_color=STATUS_ERR)
            if self.status_callback:
                self.status_callback(f"🎥 Recording B-Roll video (CAM {cam_idx}) -> {Path(path_str).name}", STATUS_ERR)
        return ok, path_str

    def stop_video_recording(self) -> Tuple[bool, str]:
        was_rec, out_path = self.engine.stop_recording()
        self.rec_btn.configure(text=self._t("vid_rec_start"), fg_color=ACCENT_RED, hover_color=HOVER_RED)
        if was_rec and out_path:
            self.info_lbl.configure(text=f"✓ Saved video: {out_path}", text_color=STATUS_OK)
            if self.status_callback:
                self.status_callback(f"🎥 Saved video: {Path(out_path).name}", STATUS_OK)
        return was_rec, out_path

    def maybe_auto_start(self, tag: str, reserved_cams: set[int]) -> Optional[str]:
        if not self.auto_record_var.get():
            return None
        cam_idx, _, _, _ = self._parse_params()
        if cam_idx in reserved_cams:
            msg = f"⚠️ Auto-Video skipped: CAM {cam_idx} is already used by LeRobot!"
            self.info_lbl.configure(text=msg, text_color=STATUS_WARN)
            return None
        ok, path_str = self.start_video_recording(prefix_override=tag)
        return path_str if ok else None

    def maybe_auto_stop(self) -> Optional[str]:
        if self.engine.is_recording:
            _, out = self.stop_video_recording()
            return out
        return None

    def _schedule_ui_refresh(self) -> None:
        if not self.winfo_exists():
            return
        stats = self.engine.get_stats()
        if stats["error"]:
            self.info_lbl.configure(text=f"✗ {stats['error']}", text_color=STATUS_ERR)
            self.rec_badge.configure(text="ERROR", text_color=STATUS_ERR)
        elif stats["recording"]:
            el = int(stats["elapsed_s"])
            mm, ss = divmod(el, 60)
            hh, mm = divmod(mm, 60)
            rw, rh = stats["res"]
            self.rec_badge.configure(
                text=f"● REC {hh:02d}:{mm:02d}:{ss:02d} | {stats['frames']}f | {stats['size_mb']:.1f} MB ({rw}x{rh})",
                text_color=STATUS_ERR,
            )
        elif stats["previewing"]:
            rw, rh = stats["res"]
            self.rec_badge.configure(text=f"LIVE PREVIEW ({rw}x{rh})", text_color=STATUS_OK)
        else:
            self.rec_badge.configure(text="STANDBY", text_color=TEXT_MUTED)

        # Paint preview ONLY when this tab is actually visible on screen (zero wasted CPU!)
        if stats["previewing"] and self.winfo_ismapped():
            seq, rgb = self.engine.get_latest_frame()
            if rgb is not None and seq != self._last_seq:
                self._last_seq = seq
                pil_img = Image.fromarray(rgb)
                new_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=(640, 360))
                old_img = self._ctk_img
                self._ctk_img = new_img
                self.preview_lbl.configure(image=new_img, text="")
                del old_img

        self._ui_job = self.after(90, self._schedule_ui_refresh)

    def shutdown(self) -> None:
        if self._ui_job is not None:
            try:
                self.after_cancel(self._ui_job)
            except Exception:
                pass
        self.engine.stop_all()
