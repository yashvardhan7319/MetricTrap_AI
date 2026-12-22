"""Centralized critics see the remaining work of every agent."""

import numpy as np
from .double_dqn import OBS_DIM
from .ppo import _ActorCritic, train_actor_critic, evaluate_ppo


class MAPPOAgent:
    """Decentralized per-agent actors paired with a centralized joint-state critic."""

    def __init__(self, seed: int, hidden: int = 24, agents=2):
        self.rng = np.random.default_rng(seed)
        self.nets = [_ActorCritic(OBS_DIM, OBS_DIM + agents, hidden, self.rng) for _ in range(agents)]
        self.learning_curve: list[dict] = []

    def act(
        self,
        agent: int,
        local_obs: np.ndarray,
        global_obs: np.ndarray,
        can_start: bool,
        has_routine: bool,
        stochastic: bool = False,
    ):
        if not can_start:
            return 0, 0.0, 0.0
        if not has_routine:
            return 1, 0.0, 0.0
        probs = self.nets[agent].policy_probs(local_obs[None, :])[0]
        if stochastic:
            action = int(self.rng.choice(2, p=probs))
        else:
            action = 1 if probs[1] > probs[0] else 0
        logp = float(np.log(max(probs[action], 1e-7)))
        val = float(self.nets[agent].value(global_obs[None, :])[0])
        return action, logp, val

    def to_dict(self) -> dict:
        return {"algorithm": "mappo", "actors": [n.to_dict() for n in self.nets]}

    def choose(self, agent, obs, free_at, tick, training, epsilon):
        busy = np.clip((np.asarray(free_at) - tick) / 6, 0, 1)
        critic = np.concatenate((obs, busy)).astype(np.float32)
        action, logp, value = self.act(agent, obs, critic, True, True, training)
        return action, (critic, logp, value)


def train_mappo(policy, shifts, seed: int):
    return train_actor_critic(MAPPOAgent(seed, agents=shifts[0].environment.num_agents), policy, shifts)


def evaluate_mappo(policy, model, shifts):
    return evaluate_ppo(policy, model, shifts)
