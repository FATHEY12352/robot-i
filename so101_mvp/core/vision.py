import cv2
import numpy as np
import threading
import time
from typing import Tuple, Optional

class ObjectTracker:
    """
    Lightweight, robust HSV color and contour tracker with live thresholds.
    Outputs normalized vector: [x, y, w, h, angle, detected].
    Includes simulated fallback for blind / no-camera joint-only testing.
    """
    def __init__(self, camera_index: int = 0, no_camera_mode: bool = False):
        self.camera_index = camera_index
        self.no_camera_mode = no_camera_mode
        self.cap = None
        self.running = False
        self.lock = threading.Lock()
        
        # HSV default bounds (e.g. vibrant orange / red cube)
        self.h_min, self.s_min, self.v_min = 5, 120, 100
        self.h_max, self.s_max, self.v_max = 25, 255, 255
        
        # Normalized state: [cx, cy, w, h, angle, detected]
        # Coordinates in [0.0..1.0], angle in [-1.0..1.0] (normalized -90 to +90 deg)
        self.state = np.array([0.5, 0.5, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.latest_frame = None
        self._thread = None

    def start(self):
        if self.running:
            return
        self.running = True
        if not self.no_camera_mode:
            try:
                self.cap = cv2.VideoCapture(self.camera_index)
                if not self.cap.isOpened():
                    print(f"[Vision] Camera index {self.camera_index} could not be opened. Fallback to blind mode.")
                    self.no_camera_mode = True
            except Exception as e:
                print(f"[Vision] OpenCV video capture error: {e}. Fallback to blind mode.")
                self.no_camera_mode = True

        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()

    def stop(self):
        self.running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
            self.cap = None

    def set_hsv_bounds(self, h_min, s_min, v_min, h_max, s_max, v_max):
        with self.lock:
            self.h_min, self.s_min, self.v_min = int(h_min), int(s_min), int(v_min)
            self.h_max, self.s_max, self.v_max = int(h_max), int(s_max), int(s_max)

    def get_state(self) -> np.ndarray:
        with self.lock:
            return self.state.copy()

    def get_latest_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            if self.latest_frame is not None:
                return self.latest_frame.copy()
            return None

    def _process_loop(self):
        while self.running:
            if self.no_camera_mode:
                # Blind / Simulated mode: dummy test target
                t = time.time()
                cx = 0.5 + 0.15 * np.sin(t * 0.8)
                cy = 0.5 + 0.15 * np.cos(t * 0.8)
                with self.lock:
                    self.state = np.array([cx, cy, 0.08, 0.08, 0.0, 1.0], dtype=np.float32)
                    
                    # Create clean synthetic visual canvas
                    sim_frame = np.zeros((320, 320, 3), dtype=np.uint8)
                    cv2.putText(sim_frame, "BLIND / NO-CAM MODE", (20, 40),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 200, 255), 2)
                    cv2.putText(sim_frame, "Joints & AI active", (20, 70),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (180, 180, 180), 1)
                    px, py = int(cx * 320), int(cy * 320)
                    cv2.circle(sim_frame, (px, py), 16, (0, 255, 100), -1)
                    cv2.circle(sim_frame, (px, py), 22, (255, 255, 255), 2)
                    self.latest_frame = sim_frame
                time.sleep(0.033)
                continue

            ret, frame = self.cap.read()
            if not ret or frame is None:
                time.sleep(0.01)
                continue

            # Process frame
            h, w = frame.shape[:2]
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            
            with self.lock:
                lower = np.array([self.h_min, self.s_min, self.v_min], dtype=np.uint8)
                upper = np.array([self.h_max, self.s_max, self.v_max], dtype=np.uint8)

            mask = cv2.inRange(hsv, lower, upper)
            mask = cv2.erode(mask, None, iterations=2)
            mask = cv2.dilate(mask, None, iterations=2)

            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            detected = False
            best_cx, best_cy, best_w, best_h, best_angle = 0.5, 0.5, 0.0, 0.0, 0.0

            if contours:
                c = max(contours, key=cv2.contourArea)
                area = cv2.contourArea(c)
                if area > 150: # Minimum size threshold
                    rect = cv2.minAreaRect(c)
                    (rx, ry), (rw, rh), angle = rect
                    best_cx = np.clip(rx / w, 0.0, 1.0)
                    best_cy = np.clip(ry / h, 0.0, 1.0)
                    best_w = np.clip(rw / w, 0.0, 1.0)
                    best_h = np.clip(rh / h, 0.0, 1.0)
                    best_angle = np.clip(angle / 90.0, -1.0, 1.0)
                    detected = True

                    # Draw visualization on frame
                    box = cv2.boxPoints(rect)
                    box = np.int0(box)
                    cv2.drawContours(frame, [box], 0, (0, 255, 0), 2)
                    cv2.circle(frame, (int(rx), int(ry)), 5, (0, 0, 255), -1)

            with self.lock:
                self.state = np.array([best_cx, best_cy, best_w, best_h, best_angle, 1.0 if detected else 0.0], dtype=np.float32)
                # Downsample preview frame for smooth GUI performance
                small_frame = cv2.resize(frame, (320, 240))
                self.latest_frame = small_frame

            time.sleep(0.02)
