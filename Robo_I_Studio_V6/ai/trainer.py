import os
import glob
import threading
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import Dataset, DataLoader
from typing import Callable, Optional
from ai.policy import ActionChunkingPolicy


class TrajectoryDataset(Dataset):
    """
    Dual-camera trajectory dataset with smart generalization augmentations:
      - Joint state Gaussian jitter
      - Target coordinate shift jitter (Top + Wrist)
      - Bounding-box lighting/scale jitter
      - Occasional single-camera dropout (p=0.05) for robustness
    """
    def __init__(
        self,
        data_dir: str,
        dof: int = 6,
        chunk_size: int = 10,
        jitter_std: float = 0.015,
        vis_jitter_std: float = 0.025,
    ):
        self.dof = dof
        self.chunk_size = chunk_size
        self.jitter_std = jitter_std
        self.vis_jitter_std = vis_jitter_std
        self.samples = []

        for f in glob.glob(os.path.join(data_dir, "*.npz")):
            try:
                data = np.load(f)
                obs_j = data["obs_joints"][:, :dof]
                act_t = data["action_targets"][:, :dof]

                if "obs_top_vision" in data and "obs_wrist_vision" in data:
                    obs_v = np.concatenate([data["obs_top_vision"], data["obs_wrist_vision"]], axis=-1)
                else:
                    raw_v = data["obs_vision"]
                    if raw_v.shape[-1] == 6:
                        pad = np.zeros((len(raw_v), 6), dtype=np.float32)
                        pad[:, 0:2] = 0.5
                        obs_v = np.concatenate([raw_v, pad], axis=-1)
                    else:
                        obs_v = raw_v[:, :12]

                for t in range(len(obs_j) - chunk_size):
                    self.samples.append({
                        "joint": obs_j[t],
                        "vision": obs_v[t],
                        "target_chunk": act_t[t:t + chunk_size]
                    })
            except Exception:
                pass

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        s = self.samples[idx]
        joint = s["joint"].copy()
        vision = s["vision"].copy()
        target_chunk = s["target_chunk"].copy()

        # 1. Joint state jitter
        if self.jitter_std > 0:
            joint += np.random.normal(0, self.jitter_std, size=joint.shape).astype(np.float32)

        # 2. Target coordinate & lighting/scale jitter on both Top (0..5) and Wrist (6..11)
        if self.vis_jitter_std > 0:
            # Shift cx, cy
            vision[0:2] += np.random.normal(0, self.vis_jitter_std, size=2).astype(np.float32)
            vision[6:8] += np.random.normal(0, self.vis_jitter_std, size=2).astype(np.float32)
            # Lighting/contour size jitter on w, h
            scale_top = np.random.uniform(0.90, 1.10)
            scale_wrist = np.random.uniform(0.90, 1.10)
            vision[2:4] *= scale_top
            vision[8:10] *= scale_wrist
            # Occasional single-camera occlusion dropout (5%)
            if np.random.rand() < 0.05:
                vision[5] = 0.0
            elif np.random.rand() < 0.05:
                vision[11] = 0.0

        return (
            torch.tensor(joint, dtype=torch.float32),
            torch.tensor(vision, dtype=torch.float32),
            torch.tensor(target_chunk, dtype=torch.float32)
        )


class FastTrainer:
    def __init__(self, skill_name: str, dof: int = 6, epochs: int = 250, lr: float = 1e-3,
                 data_root: str = "data", models_root: str = "models"):
        self.skill_name = skill_name
        self.dof = dof
        self.epochs = epochs
        self.lr = lr
        self.data_dir = os.path.join(data_root, skill_name)
        self.models_dir = models_root
        self.is_training = False
        self._thread: Optional[threading.Thread] = None
        self.loss_history = []

    def start_training(self, on_epoch_done: Optional[Callable[[int, float], None]] = None,
                       on_complete: Optional[Callable[[str], None]] = None):
        if self.is_training:
            return
        self.is_training = True
        self.loss_history.clear()
        self._thread = threading.Thread(target=self._train_worker, args=(on_epoch_done, on_complete), daemon=True)
        self._thread.start()

    def stop_training(self):
        self.is_training = False

    def _train_worker(self, on_epoch_done, on_complete):
        dataset = TrajectoryDataset(self.data_dir, dof=self.dof, chunk_size=10, jitter_std=0.015, vis_jitter_std=0.025)
        if len(dataset) == 0:
            self.is_training = False
            if on_complete:
                on_complete("")
            return

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        dataloader = DataLoader(dataset, batch_size=32, shuffle=True, drop_last=False)
        policy = ActionChunkingPolicy(dof=self.dof, vision_dim=12, chunk_size=10, hidden_dim=128).to(device)
        optimizer = torch.optim.AdamW(policy.parameters(), lr=self.lr, weight_decay=1e-4)
        criterion = nn.SmoothL1Loss()

        for epoch in range(1, self.epochs + 1):
            if not self.is_training:
                break
            policy.train()
            epoch_loss = 0.0
            steps = 0
            for joints, visions, target_chunks in dataloader:
                joints, visions, target_chunks = joints.to(device), visions.to(device), target_chunks.to(device)
                optimizer.zero_grad()
                loss = criterion(policy(joints, visions), target_chunks)
                loss.backward()
                optimizer.step()
                epoch_loss += loss.item()
                steps += 1

            avg_loss = epoch_loss / max(1, steps)
            self.loss_history.append(avg_loss)
            if on_epoch_done:
                on_epoch_done(epoch, avg_loss)

        os.makedirs(self.models_dir, exist_ok=True)
        model_path = os.path.join(self.models_dir, f"{self.skill_name}.pth")
        torch.save({
            "model_state_dict": policy.state_dict(),
            "dof": self.dof,
            "chunk_size": 10,
            "vision_dim": 12,
            "skill_name": self.skill_name
        }, model_path)

        self.is_training = False
        if on_complete:
            on_complete(model_path)
