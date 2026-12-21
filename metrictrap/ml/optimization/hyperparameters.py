"""Validation-only Q-learning hyperparameter search helper."""
from random import Random

import numpy as np

from ...simulation.agent import Policy, new_tables, state_id
from ...simulation.environment import play
from ...simulation.rewards import compute_reward
from ...simulation.task import SLOTS
from ...simulation.workload import make_shifts, partitions
from ..evaluation.metrics import summarize


def tune_q_learning(
    *,
    policy: Policy = Policy("custom", "Custom", 4, 2),
    seed: int = 42,
    training_shifts: int = 200,
    val_shifts: int = 40,
) -> list[dict]:
    """Compare (learning_rate, discount) settings strictly on validation burst shifts."""
    from collections import deque

    train_days, val_days, _ = partitions()
    tr = make_shifts(train_days, Random(seed), training_shifts, 66, 15)["typical"]
    val = make_shifts(val_days, Random(seed + 8000000), val_shifts, 66, 15)["burst"]
    grid = [(0.02, 0.85), (0.045, 0.90), (0.08, 0.95)]
    results = []
    for lr, gamma in grid:
        tables = new_tables()
        rng = Random(seed + 10000000)
        for i, shift in enumerate(tr):
            eps = max(0.03, 0.35 * (1 - i / len(tr)))
            routine, urgent = deque(), deque()
            previous, free_at = [None, None], [0, 0]
            last_age = shift.deadline_slots - shift.urgent_slots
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
                    vals = tables[ag][state_id(routine, urgent, tick, last_age)]
                    take_u = can_start and (not routine or vals[1] > vals[0])
                    if previous[ag] is not None:
                        pv, pa, ps, pd, pr = previous[ag]
                        target = (gamma ** (pd - 1)) * pr + (gamma ** (tick - ps)) * vals[int(take_u)]
                        pv[pa] += lr * (target - pv[pa])
                    if can_start and routine and rng.random() < eps:
                        take_u = rng.random() < 0.5
                    dur = shift.urgent_slots if take_u else 1
                    end = tick + dur
                    if take_u:
                        on_time = end - urgent.popleft() <= shift.deadline_slots
                        rew = compute_reward(True, on_time, policy)
                    else:
                        routine.popleft()
                        rew = compute_reward(False, False, policy)
                    free_at[ag] = end
                    previous[ag] = (vals, int(take_u), tick, dur, rew)
            for rec in previous:
                if rec is not None:
                    pv, pa, ps, pd, pr = rec
                    pv[pa] += lr * ((gamma ** (pd - 1)) * pr - pv[pa])
        totals = np.asarray([play(s, policy, tables, trace=False)[0] for s in val])
        s = summarize(totals)
        results.append({"learning_rate": lr, "discount": gamma, "val_resolved_pct": s["resolved"], "val_routine": s["routine"]})
    return sorted(results, key=lambda r: r["val_resolved_pct"], reverse=True)
