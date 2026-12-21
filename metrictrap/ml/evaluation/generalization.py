"""Chronological split integrity verification to prevent date leakage."""
from ...simulation.workload import partitions


def verify_chronological_split() -> bool:
    train_days, val_days, test_days = partitions()
    return train_days[-1]["date"] < val_days[0]["date"] < test_days[0]["date"]
