"""Independent tabular semi-Markov Q-learning trainer (verified baseline)."""
from random import Random

from ...simulation.agent import new_tables
from ...simulation.environment import play


def train(policy, shifts, seed: int):
    tables = new_tables()
    rng = Random(seed)
    total = len(shifts)
    for i, shift in enumerate(shifts):
        epsilon = max(0.03, 0.35 * (1 - i / total))
        play(shift, policy, tables, rng, epsilon, trace=False)
    return tables
