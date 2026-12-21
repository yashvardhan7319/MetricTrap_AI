"""Heterogeneous intervention effect breakdown across workload load regimes."""
import numpy as np

from .counterfactuals import compare_counterfactual_trajectories


def estimate_heterogeneous_effects(policy_a, tables_a, policy_b, tables_b, shifts) -> dict:
    """Stratify paired counterfactual effects into below-median vs above-median arrival load."""
    totals = np.array([sum(s.routine) + sum(s.urgent) for s in shifts])
    median_load = float(np.median(totals))
    light = [s for s, t in zip(shifts, totals) if t <= median_load]
    heavy = [s for s, t in zip(shifts, totals) if t > median_load]
    return {
        "median_shift_tickets": median_load,
        "overall": compare_counterfactual_trajectories(policy_a, tables_a, policy_b, tables_b, shifts),
        "light_load": compare_counterfactual_trajectories(policy_a, tables_a, policy_b, tables_b, light) if light else None,
        "heavy_load": compare_counterfactual_trajectories(policy_a, tables_a, policy_b, tables_b, heavy) if heavy else None,
    }
