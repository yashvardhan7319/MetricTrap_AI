"""CPU-native MAPPO (Centralized Critic, Decentralized Actors) trained from scratch."""
from collections import deque

import numpy as np

from ...simulation.rewards import compute_reward
from ...simulation.task import SLOTS
from .double_dqn import DISCOUNT, OBS_DIM, encode_observation
from .ppo import _ActorCritic, compute_gae

GLOBAL_OBS_DIM = OBS_DIM + 2


def encode_global_state(local_obs: np.ndarray, routine, urgent, free_at, tick: int) -> np.ndarray:
    both_busy = np.array(
        [
            min(1.0, max(0, free_at[0] - tick) / 6.0),
            min(1.0, max(0, free_at[1] - tick) / 6.0),
        ],
        dtype=np.float32,
    )
    return np.concatenate([local_obs, both_busy])


class MAPPOAgent:
    """Decentralized per-agent actors paired with a centralized joint-state critic."""

    def __init__(self, seed: int, hidden: int = 24):
        self.rng = np.random.default_rng(seed)
        self.nets = [_ActorCritic(OBS_DIM, GLOBAL_OBS_DIM, hidden, self.rng) for _ in range(2)]
        self.learning_curve: list[dict] = []

    def act(self, agent: int, local_obs: np.ndarray, global_obs: np.ndarray, can_start: bool, has_routine: bool, stochastic: bool = False):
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


def _run_shift_mappo(shift, policy, mappo: MAPPOAgent, training: bool = False):
    routine, urgent = deque(), deque()
    free_at = [0, 0]
    traj = [[], []]
    closed = timely = urgent_done = 0
    total_reward = 0.0
    last_timely_age = shift.deadline_slots - shift.urgent_slots
    for tick in range(SLOTS):
        routine.extend([tick] * shift.routine[tick])
        urgent.extend([tick] * shift.urgent[tick])
        first = shift.first[tick]
        for ag in (first, 1 - first):
            if free_at[ag] > tick:
                continue
            can_start = bool(urgent) and tick + shift.urgent_slots <= SLOTS
            if not routine and not can_start:
                continue
            has_choice = can_start and bool(routine)
            l_obs = encode_observation(routine, urgent, tick, free_at, ag, last_timely_age, can_start)
            g_obs = encode_global_state(l_obs, routine, urgent, free_at, tick)
            action, logp, val = mappo.act(ag, l_obs, g_obs, can_start, bool(routine), stochastic=training)
            take_urgent = action == 1
            duration = shift.urgent_slots if take_urgent else 1
            end = tick + duration
            if take_urgent:
                on_time = end - urgent.popleft() <= shift.deadline_slots
                reward = compute_reward(True, on_time, policy)
                timely += int(on_time)
                urgent_done += 1
            else:
                routine.popleft()
                reward = compute_reward(False, False, policy)
            free_at[ag] = end
            closed += 1
            total_reward += reward
            if training and has_choice:
                disc_rew = (DISCOUNT ** (duration - 1)) * reward
                traj[ag].append((l_obs, g_obs, action, logp, val, float(disc_rew)))
    return (closed, timely, sum(shift.urgent), urgent_done, len(routine)), total_reward, traj


def train_mappo(policy, shifts, seed: int) -> MAPPOAgent:
    mappo = MAPPOAgent(seed)
    n = len(shifts)
    batch = [([], [], [], [], [], []) for _ in range(2)]
    window_rewards = []
    for i, shift in enumerate(shifts):
        _, ep_reward, traj = _run_shift_mappo(shift, policy, mappo, training=True)
        window_rewards.append(ep_reward)
        for ag in range(2):
            if not traj[ag]:
                continue
            l_l, g_l, act_l, logp_l, val_l, rew_l = zip(*traj[ag])
            adv, ret = compute_gae(list(rew_l), list(val_l))
            batch[ag][0].extend(l_l)
            batch[ag][1].extend(g_l)
            batch[ag][2].extend(act_l)
            batch[ag][3].extend(logp_l)
            batch[ag][4].extend(adv.tolist())
            batch[ag][5].extend(ret.tolist())
        if (i + 1) % 8 == 0 or i == n - 1:
            for ag in range(2):
                if batch[ag][0]:
                    mappo.nets[ag].ppo_update(
                        np.asarray(batch[ag][0], dtype=np.float32),
                        np.asarray(batch[ag][1], dtype=np.float32),
                        np.asarray(batch[ag][2], dtype=np.int64),
                        np.asarray(batch[ag][3], dtype=np.float32),
                        np.asarray(batch[ag][4], dtype=np.float32),
                        np.asarray(batch[ag][5], dtype=np.float32),
                    )
                    batch[ag] = ([], [], [], [], [], [])
        if (i + 1) % max(1, n // 10) == 0 or i == n - 1:
            mappo.learning_curve.append({"shift": i + 1, "mean_reward": round(float(np.mean(window_rewards[-25:])), 2)})
    return mappo


def evaluate_mappo(policy, mappo: MAPPOAgent, shifts):
    totals = [_run_shift_mappo(s, policy, mappo, training=False)[0] for s in shifts]
    return np.asarray(totals)
