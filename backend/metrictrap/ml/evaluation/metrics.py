"""Pooled service metric aggregation for simulated shift outcomes."""
import numpy as np


def summarize(totals: np.ndarray) -> dict:
    closed, timely, urgent, resolved, routine_left = totals.sum(axis=0)
    if not urgent:
        raise ValueError("No urgent arrivals. Increase test size.")
    count = len(totals)
    return dict(
        closed=float(round(closed / count, 3)),
        timely=float(round(100 * timely / urgent, 3)),
        resolved=float(round(100 * resolved / urgent, 3)),
        routine=float(round(routine_left / count, 3)),
        urgent=float(round(urgent / count, 3)),
        left=float(round((urgent - resolved) / count, 3)),
    )
