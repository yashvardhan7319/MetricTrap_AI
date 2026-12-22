"""Fixed synthetic evaluation condition, excluded from training and validation."""

from random import Random

from ...config import Environment, WorkloadPerturbation
from ...simulation.workload import make_shifts, partitions
from .datasets import public_datasets, dataset_summary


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


def external_shift_sets(seed, count, tickets, urgent_pct, environment):
    """Generate paired workload replays with distinct dates from held-out source libraries."""
    env = environment.model_copy(update={"arrival_counts": None})
    result = {}
    for index, dataset in enumerate(public_datasets()):
        rng = Random(seed + index * 100003)
        days = rng.sample(dataset["days"], min(count, len(dataset["days"])))
        shifts = [make_shifts([day], rng, 1, tickets, urgent_pct, env)["typical"][0] for day in days]
        result[dataset["source"]] = (shifts, dataset_summary(dataset))
    return result
