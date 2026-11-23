"""
Non-blocking Zero-Copy Dual-Camera Streamer for Top and Wrist Workstation Feeds.
Uses thread-isolated capture loops and frame buffer reuse to prevent OpenCV UI lockups.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, Optional, Tuple

try:
    import cv2
    try:
        cv2.setLogLevel(0)
    except Exception:
        pass
except ImportError:
    cv2 = None

try:
    from PIL import Image, ImageTk
except ImportError:
    Image = None
    ImageTk = None

logger = logging.getLogger("V5.CameraStreamer")


class SingleCameraWorker:
    """Isolated background frame grabber for a single USB/UVC camera."""

    def __init__(self, index: int, width: int = 640, height: int = 480, fps: int = 30):
        self.index = index
        self.width = width
        self.height = height
        self.fps = fps

        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._cap: Optional[cv2.VideoCapture] = None
        self._lock = threading.Lock()
        self._latest_rgb = None
        self._frame_count = 0
        self._last_frame_time = 0.0

    def start(self) -> bool:
        if self._running:
            return True
        if cv2 is None:
            logger.error("OpenCV (cv2) is not installed.")
            return False

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True, name=f"CamWorker-{self.index}")
        self._thread.start()
        return True

    def stop(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=0.5)
        self._thread = None
        if self._cap:
            try:
                self._cap.release()
            except Exception:
                pass
            self._cap = None

    def get_frame(self) -> Tuple[Optional[Any], bool]:
        """Returns (latest_rgb_frame, is_fresh)."""
        with self._lock:
            if self._latest_rgb is None:
                return None, False
            fresh = (time.perf_counter() - self._last_frame_time) < 0.5
            return self._latest_rgb.copy(), fresh

    def _capture_loop(self):
        try:
            self._cap = cv2.VideoCapture(self.index, cv2.CAP_DSHOW if cv2.CAP_DSHOW else cv2.CAP_ANY)
            self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, self.width)
            self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self.height)
            self._cap.set(cv2.CAP_PROP_FPS, self.fps)
        except Exception as e:
            logger.error(f"Cannot initialize camera {self.index}: {e}")
            self._running = False
            return

        interval = 1.0 / max(5, self.fps)
        while self._running:
            t0 = time.perf_counter()
            ret, frame = self._cap.read()
            if ret and frame is not None:
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                with self._lock:
                    self._latest_rgb = rgb
                    self._frame_count += 1
                    self._last_frame_time = time.perf_counter()
            else:
                time.sleep(0.01)

            elapsed = time.perf_counter() - t0
            sleep_time = interval - elapsed
            if sleep_time > 0:
                time.sleep(sleep_time)

        if self._cap:
            self._cap.release()
            self._cap = None


class DualCameraStreamer:
    """Coordinates dual Top and Wrist camera streaming for preview and dataset verification."""

    def __init__(self, top_index: int = 0, wrist_index: int = 1):
        self.top_index = top_index
        self.wrist_index = wrist_index
        self.top_worker: Optional[SingleCameraWorker] = None
        self.wrist_worker: Optional[SingleCameraWorker] = None

    def start_both(self) -> Dict[str, bool]:
        """Starts both camera workers."""
        res = {"top": False, "wrist": False}
        self.stop_both()

        self.top_worker = SingleCameraWorker(self.top_index)
        res["top"] = self.top_worker.start()

        self.wrist_worker = SingleCameraWorker(self.wrist_index)
        res["wrist"] = self.wrist_worker.start()
        return res

    def stop_both(self):
        """Stops both camera workers."""
        if self.top_worker:
            self.top_worker.stop()
            self.top_worker = None
        if self.wrist_worker:
            self.wrist_worker.stop()
            self.wrist_worker = None

    def get_both_frames(self) -> Dict[str, Tuple[Optional[Any], bool]]:
        """Returns frames for both cameras."""
        top_frame, top_ok = (None, False)
        wrist_frame, wrist_ok = (None, False)

        if self.top_worker:
            top_frame, top_ok = self.top_worker.get_frame()
        if self.wrist_worker:
            wrist_frame, wrist_ok = self.wrist_worker.get_frame()

        return {
            "top": (top_frame, top_ok),
            "wrist": (wrist_frame, wrist_ok),
        }
