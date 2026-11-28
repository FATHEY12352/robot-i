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
    Dataset loader for action chunking trajectories with jitter augmentation.
    """
    def __init__(self, data_dir: str, dof: int = 6, chunk_size: int = 10, jitter_std: float = 0.015):
        self.dof = dof
        self.chunk_size = chunk_size
        self.jitter_std = jitter_std
        self.samples = []

        files = glob.glob(os.path.join(data_dir, "*.npz"))
        for f in files:
            try:
                data = np.load(f)
                obs_j = data["obs_joints"][:, :dof] # (T, DOF)
                obs_v = data["obs_vision"]          # (T, 6)
                act_t = data["action_targets"][:, :dof] # (T, DOF)

                T = len(obs_j)
                for t in range(T - chunk_size):
                    self.samples.append({
                        "joint": obs_j[t],
                        "vision": obs_v[t],
                        "target_chunk": act_t[t:t + chunk_size]
                    })
            except Exception as e:
                print(f"[Trainer] Warning reading {f}: {e}")

    def __len__(self):
        return len(self.samples)

    def __getitem__(self, idx):
        sample = self.samples[idx]
        joint = sample["joint"].copy()
        vision = sample["vision"].copy()
        target_chunk = sample["target_chunk"].copy()

        # Gaussian state/coordinate jitter augmentation during training
        if self.jitter_std > 0:
            joint += np.random.normal(0, self.jitter_std, size=joint.shape).astype(np.float32)
            vision[:2] += np.random.normal(0, self.jitter_std, size=2).astype(np.float32)

        return (
            torch.tensor(joint, dtype=torch.float32),
            torch.tensor(vision, dtype=torch.float32),
            torch.tensor(target_chunk, dtype=torch.float32)
        )


class FastTrainer:
    """
    Background asynchronous trainer with live loss callback and checkpoint saving.
    """
    def __init__(self, skill_name: str, dof: int = 6, epochs: int = 250, lr: float = 1e-3, data_root: str = "data", models_root: str = "models"):
        self.skill_name = skill_name
        self.dof = dof
        self.epochs = epochs
        self.lr = lr
        self.data_dir = os.path.join(data_root, skill_name)
        self.models_dir = models_root
        self.is_training = False
        self._thread = None
        self.loss_history = []

    def start_training(self, on_epoch_done: Optional[Callable[[int, float], None]] = None, on_complete: Optional[Callable[[str], None]] = None):
        if self.is_training:
            return
        self.is_training = True
        self.loss_history.clear()
        self._thread = threading.Thread(
            target=self._train_worker,
            args=(on_epoch_done, on_complete),
            daemon=True
        )
        self._thread.start()

    def stop_training(self):
        self.is_training = False

    def _train_worker(self, on_epoch_done, on_complete):
        dataset = TrajectoryDataset(self.data_dir, dof=self.dof, chunk_size=10, jitter_std=0.015)
        if len(dataset) == 0:
            print("[Trainer] No data samples found in dataset directory!")
            self.is_training = False
            if on_complete:
                on_complete("")
            return

        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        print(f"[Trainer] Training on device: {device} with {len(dataset)} slice samples.")

        dataloader = DataLoader(dataset, batch_size=32, shuffle=True, drop_last=False)
        policy = ActionChunkingPolicy(dof=self.dof, vision_dim=6, chunk_size=10, hidden_dim=128).to(device)
        optimizer = torch.optim.AdamW(policy.parameters(), lr=self.lr, weight_decay=1e-4)
        criterion = nn.SmoothL1Loss() # Robust Huber loss for smooth motor commands

        for epoch in range(1, self.epochs + 1):
            if not self.is_training:
                print("[Trainer] Training interrupted by user.")
                break

            policy.train()
            epoch_loss = 0.0
            steps = 0

            for joints, visions, target_chunks in dataloader:
                joints = joints.to(device)
                visions = visions.to(device)
                target_chunks = target_chunks.to(device)

                optimizer.zero_grad()
                pred_chunks = policy(joints, visions)
                loss = criterion(pred_chunks, target_chunks)
                loss.backward()
                optimizer.step()

                epoch_loss += loss.item()
                steps += 1

            avg_loss = epoch_loss / max(1, steps)
            self.loss_history.append(avg_loss)

            if on_epoch_done:
                on_epoch_done(epoch, avg_loss)

        # Save trained policy
        os.makedirs(self.models_dir, exist_ok=True)
        model_path = os.path.join(self.models_dir, f"{self.skill_name}.pth")
        torch.save({
            "model_state_dict": policy.state_dict(),
            "dof": self.dof,
            "chunk_size": 10,
            "vision_dim": 6,
            "skill_name": self.skill_name
        }, model_path)

        print(f"[Trainer] Finished. Model saved to {model_path}")
        self.is_training = False
        if on_complete:
            on_complete(model_path)
