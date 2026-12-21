"""Seeded circular experience replay buffer for off-policy RL (Double DQN)."""
import numpy as np


class ReplayBuffer:
    def __init__(self, capacity: int = 20000, obs_dim: int = 8):
        self.capacity = capacity
        self.obs = np.zeros((capacity, obs_dim), dtype=np.float32)
        self.next_obs = np.zeros((capacity, obs_dim), dtype=np.float32)
        self.actions = np.zeros(capacity, dtype=np.int64)
        self.rewards = np.zeros(capacity, dtype=np.float32)
        self.dones = np.zeros(capacity, dtype=np.float32)
        self.dt = np.ones(capacity, dtype=np.float32)
        self.ptr = 0
        self.size = 0

    def push(self, obs, action: int, reward: float, next_obs, done: bool, dt: int = 1) -> None:
        self.obs[self.ptr] = obs
        self.next_obs[self.ptr] = next_obs
        self.actions[self.ptr] = action
        self.rewards[self.ptr] = reward
        self.dones[self.ptr] = 1.0 if done else 0.0
        self.dt[self.ptr] = float(max(1, dt))
        self.ptr = (self.ptr + 1) % self.capacity
        self.size = min(self.size + 1, self.capacity)

    def sample(self, batch_size: int, rng: np.random.Generator):
        idx = rng.integers(0, self.size, size=batch_size)
        return (
            self.obs[idx],
            self.actions[idx],
            self.rewards[idx],
            self.next_obs[idx],
            self.dones[idx],
            self.dt[idx],
        )

    def __len__(self) -> int:
        return self.size
