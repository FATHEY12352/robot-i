import torch
import torch.nn as nn
import numpy as np
from typing import List, Deque
from collections import deque

class ActionChunkingPolicy(nn.Module):
    """
    Fast, lightweight PyTorch Action Chunking Policy (~150K parameters).
    Inputs:
      - Current robot joint states: (B, DOF)
      - Visual tracker state: (B, 6) [cx, cy, w, h, angle, detected]
    Output:
      - Predicted next action chunk: (B, chunk_size, DOF)
    """
    def __init__(self, dof: int = 6, vision_dim: int = 6, chunk_size: int = 10, hidden_dim: int = 128):
        super().__init__()
        self.dof = dof
        self.vision_dim = vision_dim
        self.chunk_size = chunk_size
        in_dim = dof + vision_dim

        self.net = nn.Sequential(
            nn.Linear(in_dim, hidden_dim),
            nn.LayerNorm(hidden_dim),
            nn.SiLU(),
            nn.Linear(hidden_dim, hidden_dim * 2),
            nn.LayerNorm(hidden_dim * 2),
            nn.SiLU(),
            nn.Linear(hidden_dim * 2, hidden_dim * 2),
            nn.LayerNorm(hidden_dim * 2),
            nn.SiLU(),
            nn.Linear(hidden_dim * 2, chunk_size * dof),
            nn.Tanh() # Targets bounded in normalized [-1.0, 1.0]
        )

    def forward(self, obs_joints: torch.Tensor, obs_vision: torch.Tensor) -> torch.Tensor:
        """
        obs_joints: (B, DOF)
        obs_vision: (B, 6)
        Returns: (B, chunk_size, DOF)
        """
        x = torch.cat([obs_joints, obs_vision], dim=-1)
        out = self.net(x)
        return out.view(-1, self.chunk_size, self.dof)


class TemporalEnsembler:
    """
    Temporal ensembling buffer for smooth closed-loop action chunk execution.
    Averages overlapping trajectory predictions weighted exponentially over past steps.
    """
    def __init__(self, chunk_size: int = 10, dof: int = 6, exp_weight: float = 0.01):
        self.chunk_size = chunk_size
        self.dof = dof
        self.exp_weight = exp_weight
        # Stores list of tuples: (prediction_chunk, start_timestep)
        self.all_predictions = deque(maxlen=chunk_size)
        self.step = 0

    def reset(self):
        self.all_predictions.clear()
        self.step = 0

    def step_action(self, new_chunk: np.ndarray) -> np.ndarray:
        """
        new_chunk: shape (chunk_size, dof)
        returns: shape (dof,) averaged smoothed target
        """
        self.all_predictions.append((new_chunk, self.step))
        
        actions = []
        weights = []

        for chunk, start_t in self.all_predictions:
            offset = self.step - start_t
            if 0 <= offset < self.chunk_size:
                weight = np.exp(-self.exp_weight * offset)
                actions.append(chunk[offset] * weight)
                weights.append(weight)

        self.step += 1
        if not actions:
            return new_chunk[0]

        total_weight = sum(weights)
        ensembled_action = np.sum(actions, axis=0) / total_weight
        return ensembled_action
