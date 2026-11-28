import torch
import torch.nn as nn
import numpy as np
from collections import deque


class ActionChunkingPolicy(nn.Module):
    """
    Lightweight Dual-Camera PyTorch Action-Chunking Policy (~165K params).
    Fuses:
      - Joint states: (B, DOF)
      - Vision features: (B, vision_dim) where vision_dim=12 [Top(6) + Wrist(6)]
        (also supports legacy vision_dim=6 seamlessly).
    Output:
      - Next K=10 joint target steps: (B, chunk_size, DOF)
    """
    def __init__(self, dof: int = 6, vision_dim: int = 12, chunk_size: int = 10, hidden_dim: int = 128):
        super().__init__()
        self.dof = dof
        self.vision_dim = vision_dim
        self.chunk_size = chunk_size

        self.joint_encoder = nn.Sequential(
            nn.Linear(dof, hidden_dim // 2),
            nn.LayerNorm(hidden_dim // 2),
            nn.SiLU()
        )

        if vision_dim == 12:
            # Separate encoders for Global Top Camera & Close-Up Wrist Camera
            self.top_encoder = nn.Sequential(
                nn.Linear(6, hidden_dim // 2),
                nn.LayerNorm(hidden_dim // 2),
                nn.SiLU()
            )
            self.wrist_encoder = nn.Sequential(
                nn.Linear(6, hidden_dim // 2),
                nn.LayerNorm(hidden_dim // 2),
                nn.SiLU()
            )
            fused_dim = (hidden_dim // 2) * 3
        else:
            self.vis_encoder = nn.Sequential(
                nn.Linear(vision_dim, hidden_dim // 2),
                nn.LayerNorm(hidden_dim // 2),
                nn.SiLU()
            )
            fused_dim = hidden_dim

        self.backbone = nn.Sequential(
            nn.Linear(fused_dim, hidden_dim * 2),
            nn.LayerNorm(hidden_dim * 2),
            nn.SiLU(),
            nn.Linear(hidden_dim * 2, hidden_dim * 2),
            nn.LayerNorm(hidden_dim * 2),
            nn.SiLU(),
            nn.Linear(hidden_dim * 2, chunk_size * dof),
            nn.Tanh()
        )

    def forward(self, obs_joints: torch.Tensor, obs_vision: torch.Tensor) -> torch.Tensor:
        j_feat = self.joint_encoder(obs_joints)
        if self.vision_dim == 12:
            top_feat = self.top_encoder(obs_vision[:, :6])
            wrist_feat = self.wrist_encoder(obs_vision[:, 6:12])
            x = torch.cat([j_feat, top_feat, wrist_feat], dim=-1)
        else:
            v_feat = self.vis_encoder(obs_vision)
            x = torch.cat([j_feat, v_feat], dim=-1)

        out = self.backbone(x)
        return out.view(-1, self.chunk_size, self.dof)


class TemporalEnsembler:
    """
    Exponentially-weighted temporal ensembler for smooth closed-loop execution.
    """
    def __init__(self, chunk_size: int = 10, dof: int = 6, exp_weight: float = 0.01):
        self.chunk_size = chunk_size
        self.dof = dof
        self.exp_weight = exp_weight
        self.all_predictions = deque(maxlen=chunk_size)
        self.step = 0

    def reset(self):
        self.all_predictions.clear()
        self.step = 0

    def step_action(self, new_chunk: np.ndarray) -> np.ndarray:
        self.all_predictions.append((new_chunk, self.step))
        actions = []
        weights = []

        for chunk, start_t in self.all_predictions:
            offset = self.step - start_t
            if 0 <= offset < self.chunk_size:
                w = np.exp(-self.exp_weight * offset)
                actions.append(chunk[offset] * w)
                weights.append(w)

        self.step += 1
        if not actions:
            return new_chunk[0]
        return np.sum(actions, axis=0) / sum(weights)
