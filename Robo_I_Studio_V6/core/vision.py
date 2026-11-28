import cv2
import numpy as np
import threading
import time
from typing import Optional


class ObjectTracker:
    """
    Multi-mode OpenCV / AI Object Tracker.
    Supports:
      - tracker_mode: "HSV Color" | "Motion / Contour" | "YOLOv8n (AI)"
      - view_mode:    "RGB + Box" | "HSV Mask" | "Split (RGB | Mask)"
    Outputs normalized [cx, cy, w, h, angle, detected].
    """
    def __init__(self, camera_index: int = 0, no_camera_mode: bool = False, label: str = "CAM"):
        self.camera_index = camera_index
        self.no_camera_mode = no_camera_mode
        self.label = label
        self.cap = None
        self.running = False
        self.camera_available = False
        self.lock = threading.Lock()

        self.h_min, self.s_min, self.v_min = 5, 120, 100
        self.h_max, self.s_max, self.v_max = 25, 255, 255

        self.tracker_mode = "HSV Color"   # "HSV Color", "Motion / Contour", "YOLOv8n (AI)"
        self.view_mode = "RGB + Box"      # "RGB + Box", "HSV Mask", "Split (RGB | Mask)"

        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=250, varThreshold=36, detectShadows=False
        )
        self._yolo_model = None
        self._yolo_checked = False
        self._yolo_available = False

        self.state = np.array([0.5, 0.5, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        self.latest_frame: Optional[np.ndarray] = None
        self._thread: Optional[threading.Thread] = None

    def start(self):
        if self.running:
            return
        self.running = True
        if not self.no_camera_mode:
            self._open_camera()
        self._thread = threading.Thread(target=self._process_loop, daemon=True)
        self._thread.start()

    def _open_camera(self):
        try:
            self.cap = cv2.VideoCapture(self.camera_index)
            if not self.cap.isOpened():
                self.camera_available = False
                self.no_camera_mode = True
                try:
                    self.cap.release()
                except Exception:
                    pass
                self.cap = None
            else:
                self.camera_available = True
        except Exception:
            self.camera_available = False
            self.no_camera_mode = True
            self.cap = None

    def switch_camera(self, new_index: int, blind: bool = False):
        self.stop()
        self.camera_index = new_index
        self.no_camera_mode = blind
        self.start()

    def set_blind_mode(self, blind: bool):
        self.no_camera_mode = blind
        if not blind and self.cap is None and self.running:
            self._open_camera()

    def set_tracker_mode(self, mode: str):
        with self.lock:
            self.tracker_mode = mode

    def set_view_mode(self, mode: str):
        with self.lock:
            self.view_mode = mode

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
        self.camera_available = False

    def set_hsv_bounds(self, h_min, s_min, v_min, h_max, s_max, v_max):
        with self.lock:
            self.h_min, self.s_min, self.v_min = int(h_min), int(s_min), int(v_min)
            self.h_max, self.s_max, self.v_max = int(h_max), int(s_max), int(v_max)

    def get_state(self) -> np.ndarray:
        with self.lock:
            return self.state.copy()

    def get_latest_frame(self) -> Optional[np.ndarray]:
        with self.lock:
            return self.latest_frame.copy() if self.latest_frame is not None else None

    def _ensure_yolo(self) -> bool:
        if self._yolo_checked:
            return self._yolo_available
        self._yolo_checked = True
        try:
            from ultralytics import YOLO
            self._yolo_model = YOLO("yolov8n.pt")
            self._yolo_available = True
        except Exception:
            self._yolo_available = False
        return self._yolo_available

    def _detect_hsv_or_motion(self, frame: np.ndarray, use_motion: bool):
        h, w = frame.shape[:2]
        if use_motion:
            mask = self.bg_subtractor.apply(frame)
        else:
            hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
            with self.lock:
                lower = np.array([self.h_min, self.s_min, self.v_min], dtype=np.uint8)
                upper = np.array([self.h_max, self.s_max, self.v_max], dtype=np.uint8)
            mask = cv2.inRange(hsv, lower, upper)

        mask = cv2.erode(mask, None, iterations=2)
        mask = cv2.dilate(mask, None, iterations=2)

        contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        detected = False
        bx, by, bw, bh, bang = 0.5, 0.5, 0.0, 0.0, 0.0
        box_pts = None

        if contours:
            c = max(contours, key=cv2.contourArea)
            if cv2.contourArea(c) > 150:
                rect = cv2.minAreaRect(c)
                (rx, ry), (rw, rh), angle = rect
                bx = float(np.clip(rx / w, 0.0, 1.0))
                by = float(np.clip(ry / h, 0.0, 1.0))
                bw = float(np.clip(rw / w, 0.0, 1.0))
                bh = float(np.clip(rh / h, 0.0, 1.0))
                bang = float(np.clip(angle / 90.0, -1.0, 1.0))
                detected = True
                box_pts = np.intp(cv2.boxPoints(rect))

        return mask, detected, bx, by, bw, bh, bang, box_pts

    def _detect_yolo(self, frame: np.ndarray):
        h, w = frame.shape[:2]
        results = self._yolo_model(frame, verbose=False, conf=0.35)
        detected = False
        bx, by, bw, bh = 0.5, 0.5, 0.0, 0.0
        best_label = ""
        best_xyxy = None
        best_area = 0.0

        for r in results:
            if r.boxes is None:
                continue
            for box in r.boxes:
                cls_id = int(box.cls[0])
                cls_name = r.names.get(cls_id, str(cls_id))
                if cls_name == "person":
                    continue
                x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                area = (x2 - x1) * (y2 - y1)
                if area > best_area:
                    best_area = area
                    best_xyxy = (int(x1), int(y1), int(x2), int(y2))
                    conf = float(box.conf[0])
                    best_label = f"{cls_name} {conf:.2f}"
                    bx = float(np.clip(((x1 + x2) * 0.5) / w, 0.0, 1.0))
                    by = float(np.clip(((y1 + y2) * 0.5) / h, 0.0, 1.0))
                    bw = float(np.clip((x2 - x1) / w, 0.0, 1.0))
                    bh = float(np.clip((y2 - y1) / h, 0.0, 1.0))
                    detected = True

        return detected, bx, by, bw, bh, best_xyxy, best_label

    def _process_loop(self):
        while self.running:
            if self.no_camera_mode or self.cap is None:
                sim_frame = np.zeros((240, 320, 3), dtype=np.uint8)
                cv2.putText(sim_frame, f"{self.label}: OFFLINE / BLIND", (18, 35),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.55, (148, 163, 184), 2)
                cv2.putText(sim_frame, f"Cam Index: {self.camera_index}", (18, 65),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (100, 116, 139), 1)
                with self.lock:
                    self.state = np.array([0.5, 0.5, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
                    self.latest_frame = sim_frame
                time.sleep(0.05)
                continue

            try:
                ret, frame = self.cap.read()
            except Exception:
                ret, frame = False, None

            if not ret or frame is None:
                time.sleep(0.02)
                continue

            with self.lock:
                t_mode = self.tracker_mode
                v_mode = self.view_mode

            h, w = frame.shape[:2]
            mask = None
            detected = False
            bx, by, bw, bh, bang = 0.5, 0.5, 0.0, 0.0, 0.0
            yolo_fallback_note = ""

            if t_mode == "YOLOv8n (AI)":
                if self._ensure_yolo():
                    detected, bx, by, bw, bh, xyxy, y_lbl = self._detect_yolo(frame)
                    if detected and xyxy is not None:
                        x1, y1, x2, y2 = xyxy
                        cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 128), 2)
                        cv2.circle(frame, (int(bx * w), int(by * h)), 5, (0, 0, 255), -1)
                        cv2.putText(frame, y_lbl, (x1, max(18, y1 - 6)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 255, 128), 2)
                else:
                    yolo_fallback_note = "YOLO N/A -> Motion"
                    t_mode = "Motion / Contour"

            if t_mode in ("HSV Color", "Motion / Contour"):
                use_motion = (t_mode == "Motion / Contour")
                mask, detected, bx, by, bw, bh, bang, box_pts = self._detect_hsv_or_motion(frame, use_motion)
                if detected and box_pts is not None:
                    cv2.drawContours(frame, [box_pts], 0, (0, 255, 0), 2)
                    cv2.circle(frame, (int(bx * w), int(by * h)), 5, (0, 0, 255), -1)

            # Compose display frame based on view_mode
            if mask is not None:
                mask_bgr = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
                if detected and box_pts is not None:
                    cv2.drawContours(mask_bgr, [box_pts], 0, (0, 255, 0), 2)
                    cv2.circle(mask_bgr, (int(bx * w), int(by * h)), 5, (0, 0, 255), -1)
            else:
                mask_bgr = np.zeros_like(frame)
                cv2.putText(mask_bgr, "Mask N/A in YOLO", (30, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (180, 180, 180), 1)

            if v_mode == "HSV Mask":
                disp = mask_bgr
            elif v_mode == "Split (RGB | Mask)":
                half_rgb = cv2.resize(frame, (160, 240))
                half_msk = cv2.resize(mask_bgr, (160, 240))
                disp = np.hstack([half_rgb, half_msk])
            else:
                disp = cv2.resize(frame, (320, 240))

            if disp.shape[:2] != (240, 320):
                disp = cv2.resize(disp, (320, 240))

            tag = f"{self.label} [{yolo_fallback_note or t_mode}]"
            cv2.putText(disp, tag, (8, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (56, 189, 248), 2)

            with self.lock:
                self.state = np.array([bx, by, bw, bh, bang, 1.0 if detected else 0.0], dtype=np.float32)
                self.latest_frame = disp
            time.sleep(0.02)


class DualCameraVision:
    """
    Synchronized Dual-Camera Vision System:
      - Top Camera (Overhead global scene context)
      - Wrist Camera (Close-up grasp & alignment context)
    """
    def __init__(self, top_index: int = 0, wrist_index: int = 1,
                 top_blind: bool = False, wrist_blind: bool = False):
        self.top_tracker = ObjectTracker(camera_index=top_index, no_camera_mode=top_blind, label="TOP")
        self.wrist_tracker = ObjectTracker(camera_index=wrist_index, no_camera_mode=wrist_blind, label="WRIST")

    def start(self):
        self.top_tracker.start()
        self.wrist_tracker.start()

    def stop(self):
        self.top_tracker.stop()
        self.wrist_tracker.stop()

    def set_tracker_mode(self, mode: str):
        self.top_tracker.set_tracker_mode(mode)
        self.wrist_tracker.set_tracker_mode(mode)

    def set_view_mode(self, mode: str):
        self.top_tracker.set_view_mode(mode)
        self.wrist_tracker.set_view_mode(mode)

    def get_top_state(self) -> np.ndarray:
        return self.top_tracker.get_state()

    def get_wrist_state(self) -> np.ndarray:
        return self.wrist_tracker.get_state()

    def get_combined_state(self) -> np.ndarray:
        return np.concatenate([self.top_tracker.get_state(), self.wrist_tracker.get_state()], axis=0)

    def get_top_frame(self) -> Optional[np.ndarray]:
        return self.top_tracker.get_latest_frame()

    def get_wrist_frame(self) -> Optional[np.ndarray]:
        return self.wrist_tracker.get_latest_frame()
