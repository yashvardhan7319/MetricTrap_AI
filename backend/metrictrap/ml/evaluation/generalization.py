"""Fixed synthetic evaluation condition, excluded from training and validation."""

from random import Random

from ...config import Environment, WorkloadPerturbation
from ...simulation.workload import make_shifts, partitions


def verify_chronological_split() -> bool:
    groups = partitions()
    dates = [day["date"] for group in groups for day in group]
    return all(groups) and dates == sorted(set(dates))


def stress_holdout(seed: int, count: int, tickets: int, urgent_pct: int, environment: Environment):
    """Two waves and an outage under a one-at-a-time urgent capacity limit."""
    slots = environment.shift_minutes // 10
    counts = [1 + 12 * (8 <= t < 12) + 20 * (34 <= t < 39) for t in range(42)]
    outage = WorkloadPerturbation(start_slot=slots * 3 // 4, width_slots=3, offline_agent=0)
    env = Environment(
        **{
            **environment.model_dump(),
            "arrival_counts": counts,
            "max_concurrent_urgent": 1,
            "perturbation": outage,
        }
    )
    return make_shifts([{"counts": counts}], Random(seed), count, tickets, urgent_pct, env)["typical"]
