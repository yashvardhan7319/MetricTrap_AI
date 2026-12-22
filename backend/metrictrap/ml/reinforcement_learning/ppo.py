"""CPU-native Independent PPO (clipped surrogate + GAE) trained from scratch."""

import numpy as np

from .double_dqn import DISCOUNT, OBS_DIM
from .trajectories import rollout


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits, axis=-1, keepdims=True)
    e = np.exp(shifted)
    return e / np.sum(e, axis=-1, keepdims=True)


class _ActorCritic:
    def __init__(self, actor_dim: int, critic_dim: int, hidden: int, rng: np.random.Generator):
        self.aw1 = (rng.standard_normal((actor_dim, hidden)) * np.sqrt(2.0 / actor_dim)).astype(np.float32)
        self.ab1 = np.zeros(hidden, dtype=np.float32)
        self.aw2 = (rng.standard_normal((hidden, 2)) * 0.1).astype(np.float32)
        self.ab2 = np.zeros(2, dtype=np.float32)

        self.cw1 = (rng.standard_normal((critic_dim, hidden)) * np.sqrt(2.0 / critic_dim)).astype(np.float32)
        self.cb1 = np.zeros(hidden, dtype=np.float32)
        self.cw2 = (rng.standard_normal((hidden, 1)) * 0.1).astype(np.float32)
        self.cb2 = np.zeros(1, dtype=np.float32)

        self._m = [np.zeros_like(p) for p in self._params()]
        self._v = [np.zeros_like(p) for p in self._params()]
        self._t = 0

    def _params(self):
        return [self.aw1, self.ab1, self.aw2, self.ab2, self.cw1, self.cb1, self.cw2, self.cb2]

    def policy_probs(self, x: np.ndarray) -> np.ndarray:
        h = np.tanh(x @ self.aw1 + self.ab1)
        return _softmax(h @ self.aw2 + self.ab2)

    def value(self, x: np.ndarray) -> np.ndarray:
        h = np.tanh(x @ self.cw1 + self.cb1)
        return (h @ self.cw2 + self.cb2).squeeze(-1)

    def ppo_update(
        self,
        a_obs: np.ndarray,
        c_obs: np.ndarray,
        actions: np.ndarray,
        old_logp: np.ndarray,
        advantages: np.ndarray,
        returns: np.ndarray,
        *,
        clip_eps: float = 0.2,
        lr: float = 4e-3,
        ent_coef: float = 0.01,
        epochs: int = 3,
    ) -> None:
        n = len(actions)
        if n == 0:
            return
        adv = (advantages - advantages.mean()) / (advantages.std() + 1e-8)
        idx = np.arange(n)
        for _ in range(epochs):
            # Actor forward
            ah = np.tanh(a_obs @ self.aw1 + self.ab1)
            logits = ah @ self.aw2 + self.ab2
            probs = _softmax(logits)
            p_act = np.clip(probs[idx, actions], 1e-7, 1.0)
            ratio = np.exp(np.log(p_act) - old_logp)
            unclipped = ratio * adv
            clipped = np.clip(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * adv
            active = (
                (unclipped <= clipped) | ((ratio >= 1.0 - clip_eps) & (ratio <= 1.0 + clip_eps))
            ).astype(np.float32)

            # Policy gradient wrt logits (maximize objective => negative grad for descent)
            d_logp = (active * ratio * adv) / n
            d_logits = probs * d_logp[:, None]
            d_logits[idx, actions] -= d_logp
            # Entropy bonus gradient
            log_probs = np.log(np.clip(probs, 1e-7, 1.0))
            ent_term = probs * (log_probs + 1.0)
            d_logits += (ent_coef / n) * (ent_term - probs * np.sum(ent_term, axis=1, keepdims=True))

            g_aw2 = ah.T @ d_logits
            g_ab2 = d_logits.sum(axis=0)
            d_ah = (d_logits @ self.aw2.T) * (1.0 - ah * ah)
            g_aw1 = a_obs.T @ d_ah
            g_ab1 = d_ah.sum(axis=0)

            # Critic forward
            ch = np.tanh(c_obs @ self.cw1 + self.cb1)
            vals = (ch @ self.cw2 + self.cb2).squeeze(-1)
            d_val = ((vals - returns) / n)[:, None]
            g_cw2 = ch.T @ d_val
            g_cb2 = d_val.sum(axis=0)
            d_ch = (d_val @ self.cw2.T) * (1.0 - ch * ch)
            g_cw1 = c_obs.T @ d_ch
            g_cb1 = d_ch.sum(axis=0)

            self._t += 1
            grads = [g_aw1, g_ab1, g_aw2, g_ab2, g_cw1, g_cb1, g_cw2, g_cb2]
            for i, (p, g) in enumerate(zip(self._params(), grads)):
                g = np.clip(g, -3.0, 3.0)
                self._m[i] = 0.9 * self._m[i] + 0.1 * g
                self._v[i] = 0.999 * self._v[i] + 0.001 * (g * g)
                m_hat = self._m[i] / (1 - 0.9**self._t)
                v_hat = self._v[i] / (1 - 0.999**self._t)
                p -= lr * m_hat / (np.sqrt(v_hat) + 1e-8)

    def to_dict(self) -> dict:
        return {
            "aw1": self.aw1.tolist(),
            "ab1": self.ab1.tolist(),
            "aw2": self.aw2.tolist(),
            "ab2": self.ab2.tolist(),
        }


def compute_gae(rewards: list[float], values: list[float], gae_lambda: float = 0.95, durations=None):
    n = len(rewards)
    adv = np.zeros(n, dtype=np.float32)
    last_gae = 0.0
    for t in reversed(range(n)):
        next_v = values[t + 1] if t + 1 < n else 0.0
        discount = DISCOUNT ** (durations[t] if durations is not None else 1)
        delta = rewards[t] + discount * next_v - values[t]
        last_gae = delta + discount * gae_lambda * last_gae
        adv[t] = last_gae
    returns = adv + np.asarray(values, dtype=np.float32)
    return adv, returns


class IndependentPPOAgent:
    def __init__(self, seed: int, hidden: int = 24, agents=2):
        self.rng = np.random.default_rng(seed)
        self.nets = [_ActorCritic(OBS_DIM, OBS_DIM, hidden, self.rng) for _ in range(agents)]
        self.learning_curve: list[dict] = []

    def act(self, agent: int, obs: np.ndarray, can_start: bool, has_routine: bool, stochastic: bool = False):
        if not can_start:
            return 0, 0.0, 0.0
        if not has_routine:
            return 1, 0.0, 0.0
        probs = self.nets[agent].policy_probs(obs[None, :])[0]
        if stochastic:
            action = int(self.rng.choice(2, p=probs))
        else:
            action = 1 if probs[1] > probs[0] else 0
        logp = float(np.log(max(probs[action], 1e-7)))
        val = float(self.nets[agent].value(obs[None, :])[0])
        return action, logp, val

    def to_dict(self) -> dict:
        return {"algorithm": "ppo", "actors": [n.to_dict() for n in self.nets]}

    def choose(self, agent, obs, free_at, tick, training, epsilon):
        action, logp, value = self.act(agent, obs, True, True, training)
        return action, (obs, logp, value)


def train_actor_critic(model, policy, shifts):
    batch = [[] for _ in model.nets]
    rewards = []
    for index, shift in enumerate(shifts, 1):
        _, reward, trajectories = rollout(shift, policy, model, training=True)
        rewards.append(reward)
        for agent, trajectory in enumerate(trajectories):
            if trajectory:
                local, critic, logp, values, actions, credits, elapsed = zip(*trajectory)
                advantages, returns = compute_gae(credits, values, durations=elapsed)
                batch[agent].extend(zip(local, critic, actions, logp, advantages, returns))
        if index % 8 == 0 or index == len(shifts):
            for agent, samples in enumerate(batch):
                if samples:
                    model.nets[agent].ppo_update(*(np.asarray(column) for column in zip(*samples)))
                    samples.clear()
        if index % max(1, len(shifts) // 10) == 0 or index == len(shifts):
            model.learning_curve.append(
                {"shift": index, "mean_reward": round(float(np.mean(rewards[-25:])), 2)}
            )
    return model


def train_ppo(policy, shifts, seed: int):
    return train_actor_critic(
        IndependentPPOAgent(seed, agents=shifts[0].environment.num_agents), policy, shifts
    )


def evaluate_ppo(policy, model, shifts):
    return np.asarray([rollout(shift, policy, model)[0] for shift in shifts])
