"""CPU-native Double DQN trained from scratch with experience replay and target network."""

import numpy as np

from ...simulation.agent import DISCOUNT
from ...simulation.task import SLOTS
from .replay_buffer import ReplayBuffer

OBS_DIM = 8


def encode_observation(
    routine, urgent, tick: int, free_at, agent: int, last_timely_age: int, can_start: bool, slots=SLOTS
) -> np.ndarray:
    age = (tick - urgent[0]) if urgent else -1
    overdue = 1.0 if age > last_timely_age else 0.0
    peer_busy = sum(max(0, t - tick) for t in free_at) / (6 * max(1, len(free_at) - 1))
    return np.array(
        [
            min(1.0, len(routine) / 10.0),
            min(1.0, len(urgent) / 10.0),
            max(0.0, min(1.0, age / 12.0)),
            overdue,
            (slots - tick) / slots,
            1.0 if can_start else 0.0,
            min(1.0, peer_busy),
            tick / slots,
        ],
        dtype=np.float32,
    )


class _QNet:
    """Two-layer ReLU MLP with Adam optimizer in pure NumPy for fast CPU training."""

    def __init__(self, in_dim: int, hidden: int, out_dim: int, rng: np.random.Generator):
        self.w1 = (rng.standard_normal((in_dim, hidden)) * np.sqrt(2.0 / in_dim)).astype(np.float32)
        self.b1 = np.zeros(hidden, dtype=np.float32)
        self.w2 = (rng.standard_normal((hidden, out_dim)) * np.sqrt(2.0 / hidden)).astype(np.float32)
        self.b2 = np.zeros(out_dim, dtype=np.float32)
        self.m = [np.zeros_like(p) for p in self.params()]
        self.v = [np.zeros_like(p) for p in self.params()]
        self.t = 0

    def params(self):
        return [self.w1, self.b1, self.w2, self.b2]

    def copy_from(self, other: "_QNet") -> None:
        self.w1 = other.w1.copy()
        self.b1 = other.b1.copy()
        self.w2 = other.w2.copy()
        self.b2 = other.b2.copy()

    def forward(self, x: np.ndarray) -> np.ndarray:
        h = np.maximum(0.0, x @ self.w1 + self.b1)
        return h @ self.w2 + self.b2

    def update(self, x: np.ndarray, actions: np.ndarray, targets: np.ndarray, lr: float = 3e-3) -> float:
        z1 = x @ self.w1 + self.b1
        h = np.maximum(0.0, z1)
        q = h @ self.w2 + self.b2
        chosen = q[np.arange(len(actions)), actions]
        diff = chosen - targets
        # Huber loss derivative (delta = 2.0)
        delta = 2.0
        abs_d = np.abs(diff)
        loss = float(np.mean(np.where(abs_d <= delta, 0.5 * diff**2, delta * (abs_d - 0.5 * delta))))
        d_chosen = np.clip(diff, -delta, delta) / len(actions)

        dq = np.zeros_like(q)
        dq[np.arange(len(actions)), actions] = d_chosen
        gw2 = h.T @ dq
        gb2 = dq.sum(axis=0)
        dh = (dq @ self.w2.T) * (z1 > 0)
        gw1 = x.T @ dh
        gb1 = dh.sum(axis=0)

        self.t += 1
        grads = [gw1, gb1, gw2, gb2]
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        for i, (p, g) in enumerate(zip(self.params(), grads)):
            g = np.clip(g, -5.0, 5.0)
            self.m[i] = beta1 * self.m[i] + (1 - beta1) * g
            self.v[i] = beta2 * self.v[i] + (1 - beta2) * (g * g)
            m_hat = self.m[i] / (1 - beta1**self.t)
            v_hat = self.v[i] / (1 - beta2**self.t)
            p -= lr * m_hat / (np.sqrt(v_hat) + eps)
        return loss

    def to_dict(self) -> dict:
        return {
            "w1": self.w1.tolist(),
            "b1": self.b1.tolist(),
            "w2": self.w2.tolist(),
            "b2": self.b2.tolist(),
        }


class DoubleDQNAgent:
    """Independent Double DQN networks sharing the service-desk queue."""

    def __init__(self, seed: int, hidden: int = 24, agents=2):
        self.rng = np.random.default_rng(seed)
        self.online = [_QNet(OBS_DIM, hidden, 2, self.rng) for _ in range(agents)]
        self.target = [_QNet(OBS_DIM, hidden, 2, self.rng) for _ in range(agents)]
        for o, t in zip(self.online, self.target):
            t.copy_from(o)
        self.buffers = [ReplayBuffer(capacity=12000, obs_dim=OBS_DIM) for _ in range(agents)]
        self.learning_curve: list[dict] = []

    def act(
        self, agent: int, obs: np.ndarray, can_start: bool, has_routine: bool, epsilon: float = 0.0
    ) -> int:
        if not can_start:
            return 0
        if not has_routine:
            return 1
        if epsilon > 0.0 and self.rng.random() < epsilon:
            return int(self.rng.integers(0, 2))
        q = self.online[agent].forward(obs[None, :])[0]
        return 1 if q[1] > q[0] else 0

    def train_step(self, agent: int, batch_size: int = 64) -> float | None:
        buf = self.buffers[agent]
        if len(buf) < batch_size:
            return None
        obs, actions, rewards, next_obs, dones, dt = buf.sample(batch_size, self.rng)
        next_actions = np.argmax(self.online[agent].forward(next_obs), axis=1)
        next_q = self.target[agent].forward(next_obs)[np.arange(batch_size), next_actions]
        targets = rewards + (1.0 - dones) * (DISCOUNT**dt) * next_q
        return self.online[agent].update(obs, actions, targets)

    def sync_targets(self) -> None:
        for o, t in zip(self.online, self.target):
            t.copy_from(o)

    def to_dict(self) -> dict:
        return {"algorithm": "double_dqn", "networks": [n.to_dict() for n in self.online]}

    def choose(self, agent, obs, free_at, tick, training, epsilon):
        return self.act(agent, obs, True, True, epsilon), None


def train_double_dqn(policy, shifts, seed: int) -> DoubleDQNAgent:
    from .trajectories import rollout

    agent_pair = DoubleDQNAgent(seed, agents=shifts[0].environment.num_agents)
    n = len(shifts)
    window_rewards = []
    for i, shift in enumerate(shifts):
        eps = max(0.05, 0.40 * (1.0 - i / max(1, n)))
        _, ep_reward, _ = rollout(shift, policy, agent_pair, epsilon=eps, training=True)
        window_rewards.append(ep_reward)
        if i >= 5 and i % 2 == 0:
            for agent in range(len(agent_pair.online)):
                agent_pair.train_step(agent)
        if (i + 1) % 25 == 0:
            agent_pair.sync_targets()
        if (i + 1) % max(1, n // 10) == 0 or i == n - 1:
            agent_pair.learning_curve.append(
                {"shift": i + 1, "mean_reward": round(float(np.mean(window_rewards[-25:])), 2)}
            )
    agent_pair.sync_targets()
    return agent_pair


def evaluate_double_dqn(policy, agent_pair: DoubleDQNAgent, shifts):
    from .trajectories import rollout

    totals = [rollout(s, policy, agent_pair, epsilon=0.0, training=False)[0] for s in shifts]
    return np.asarray(totals)
