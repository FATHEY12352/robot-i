import os
import time
import numpy as np
from typing import List, Optional


class EpisodeRecorder:
    """
    30 Hz synchronized episode recorder saving:
      - obs_joints: (T, DOF) normalized [-1, 1]
      - obs_top_vision: (T, 6) [cx, cy, w, h, angle, detected]
      - obs_wrist_vision: (T, 6) [cx, cy, w, h, angle, detected]
      - obs_vision: (T, 12) combined [top, wrist]
      - action_targets: (T, DOF) normalized [-1, 1]
    into compressed .npz files under data/{skill_name}/.
    """
    def __init__(self, data_root: str = "data"):
        self.data_root = data_root
        self.is_recording = False
        self.current_skill = "cube_pick_place"
        self.obs_joints_buffer: List[np.ndarray] = []
        self.obs_top_buffer: List[np.ndarray] = []
        self.obs_wrist_buffer: List[np.ndarray] = []
        self.action_targets_buffer: List[np.ndarray] = []
        self.record_hz = 30.0
        self.last_step_time = 0.0

    @staticmethod
    def norm_joints(positions: List[int]) -> np.ndarray:
        arr = np.array(positions, dtype=np.float32)
        return (arr - 2048.0) / 2048.0

    @staticmethod
    def denorm_joints(norm_positions: np.ndarray) -> np.ndarray:
        raw = norm_positions * 2048.0 + 2048.0
        return np.clip(np.round(raw), 0, 4095).astype(np.int32)

    def start_episode(self, skill_name: str):
        self.current_skill = skill_name.strip() or "default_skill"
        self.obs_joints_buffer.clear()
        self.obs_top_buffer.clear()
        self.obs_wrist_buffer.clear()
        self.action_targets_buffer.clear()
        self.is_recording = True
        self.last_step_time = time.perf_counter()

    def record_step(
        self,
        obs_joints: List[int],
        obs_top_vision: np.ndarray,
        obs_wrist_vision: Optional[np.ndarray] = None,
        action_targets: Optional[List[int]] = None,
    ):
        if not self.is_recording:
            return
        now = time.perf_counter()
        if now - self.last_step_time < (1.0 / self.record_hz) * 0.85:
            return
        self.last_step_time = now

        if obs_wrist_vision is None:
            obs_wrist_vision = np.array([0.5, 0.5, 0.0, 0.0, 0.0, 0.0], dtype=np.float32)
        if action_targets is None:
            action_targets = obs_joints

        self.obs_joints_buffer.append(self.norm_joints(obs_joints))
        self.obs_top_buffer.append(np.array(obs_top_vision, dtype=np.float32))
        self.obs_wrist_buffer.append(np.array(obs_wrist_vision, dtype=np.float32))
        self.action_targets_buffer.append(self.norm_joints(action_targets))

    def stop_and_save(self) -> Optional[str]:
        if not self.is_recording:
            return None
        self.is_recording = False

        if len(self.obs_joints_buffer) < 15:
            return None

        save_dir = os.path.join(self.data_root, self.current_skill)
        os.makedirs(save_dir, exist_ok=True)
        existing = [f for f in os.listdir(save_dir) if f.startswith("episode_") and f.endswith(".npz")]
        idx = len(existing) + 1
        filepath = os.path.join(save_dir, f"episode_{idx:04d}.npz")

        obs_top = np.stack(self.obs_top_buffer, axis=0)
        obs_wrist = np.stack(self.obs_wrist_buffer, axis=0)
        obs_vis = np.concatenate([obs_top, obs_wrist], axis=-1)  # (T, 12)

        np.savez_compressed(
            filepath,
            obs_joints=np.stack(self.obs_joints_buffer, axis=0),
            obs_top_vision=obs_top,
            obs_wrist_vision=obs_wrist,
            obs_vision=obs_vis,
            action_targets=np.stack(self.action_targets_buffer, axis=0),
            hz=self.record_hz,
            dual_cam=True
        )
        return filepath

    def get_episode_count(self, skill_name: str) -> int:
        save_dir = os.path.join(self.data_root, skill_name)
        if not os.path.exists(save_dir):
            return 0
        return len([f for f in os.listdir(save_dir) if f.startswith("episode_") and f.endswith(".npz")])

    def list_skills(self) -> List[str]:
        if not os.path.exists(self.data_root):
            return []
        return [d for d in os.listdir(self.data_root) if os.path.isdir(os.path.join(self.data_root, d))]
