"""Independent tabular semi-Markov Q-learning trainer (verified baseline)."""

from random import Random

from ...simulation.agent import new_tables
from ...simulation.environment import play


def train(policy, shifts, seed: int, curve=None):
    tables = new_tables(shifts[0].environment.num_agents)
    rng = Random(seed)
    total = len(shifts)
    rewards = []
    for i, shift in enumerate(shifts):
        epsilon = max(0.03, 0.35 * (1 - i / total))
        events = [] if curve is not None else None
        play(shift, policy, tables, rng, epsilon, trace=False, event_log=events)
        if curve is not None:
            rewards.append(sum(e.reward for e in events))
            if (i + 1) % max(1, total // 10) == 0 or i + 1 == total:
                recent = rewards[-25:]
                curve.append(dict(shift=i + 1, mean_reward=round(sum(recent) / len(recent), 2)))
    return tables
