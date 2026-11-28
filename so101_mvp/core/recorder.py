import os
import time
import numpy as np
from typing import List, Dict, Optional

class EpisodeRecorder:
    """
    30 Hz synchronized episode recorder.
    Stores aligned trajectories of:
      - obs_joints: shape (T, DOF) in normalized [-1.0..1.0] (where 0.0 corresponds to center 2048)
      - obs_vision: shape (T, 6) [cx, cy, w, h, angle, detected]
      - action_targets: shape (T, DOF) in normalized [-1.0..1.0]
    Saves clean .npz files into data/{skill_name}/episode_{idx:04d}.npz
    """
    def __init__(self, data_root: str = "data"):
        self.data_root = data_root
        self.is_recording = False
        self.current_skill = "pick_and_place"
        self.obs_joints_buffer = []
        self.obs_vision_buffer = []
        self.action_targets_buffer = []
        self.record_hz = 30.0
        self.last_step_time = 0.0

    @staticmethod
    def norm_joints(positions: List[int]) -> np.ndarray:
        """Normalize raw Feetech 12-bit positions (0..4095) to [-1.0, 1.0]."""
        arr = np.array(positions, dtype=np.float32)
        return (arr - 2048.0) / 2048.0

    @staticmethod
    def denorm_joints(norm_positions: np.ndarray) -> np.ndarray:
        """Denormalize [-1.0, 1.0] back to 0..4095 integers."""
        raw = norm_positions * 2048.0 + 2048.0
        return np.clip(np.round(raw), 0, 4095).astype(np.int32)

    def start_episode(self, skill_name: str):
        self.current_skill = skill_name.strip() or "default_skill"
        self.obs_joints_buffer.clear()
        self.obs_vision_buffer.clear()
        self.action_targets_buffer.clear()
        self.is_recording = True
        self.last_step_time = time.perf_counter()

    def record_step(self, obs_joints: List[int], obs_vision: np.ndarray, action_targets: List[int]):
        if not self.is_recording:
            return
        
        now = time.perf_counter()
        if now - self.last_step_time < (1.0 / self.record_hz) * 0.85:
            return
        self.last_step_time = now

        self.obs_joints_buffer.append(self.norm_joints(obs_joints))
        self.obs_vision_buffer.append(np.array(obs_vision, dtype=np.float32))
        self.action_targets_buffer.append(self.norm_joints(action_targets))

    def stop_and_save(self) -> Optional[str]:
        if not self.is_recording:
            return None
        self.is_recording = False
        
        if len(self.obs_joints_buffer) < 15: # Less than 0.5s recording
            print("[Recorder] Episode too short (<15 steps), discarding.")
            return None

        save_dir = os.path.join(self.data_root, self.current_skill)
        os.makedirs(save_dir, exist_ok=True)

        existing_eps = [f for f in os.listdir(save_dir) if f.startswith("episode_") and f.endswith(".npz")]
        idx = len(existing_eps) + 1
        filepath = os.path.join(save_dir, f"episode_{idx:04d}.npz")

        obs_j = np.stack(self.obs_joints_buffer, axis=0) # (T, DOF)
        obs_v = np.stack(self.obs_vision_buffer, axis=0) # (T, 6)
        act_t = np.stack(self.action_targets_buffer, axis=0) # (T, DOF)

        np.savez_compressed(
            filepath,
            obs_joints=obs_j,
            obs_vision=obs_v,
            action_targets=act_t,
            hz=self.record_hz
        )
        print(f"[Recorder] Saved episode with {len(obs_j)} steps to {filepath}")
        return filepath

    def get_episode_count(self, skill_name: str) -> int:
        save_dir = os.path.join(self.data_root, skill_name)
        if not os.path.exists(save_dir):
            return 0
        return len([f for f in os.listdir(save_dir) if f.startswith("episode_") and f.endswith(".npz")])
