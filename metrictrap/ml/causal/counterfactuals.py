"""Matched counterfactual trajectory comparisons under identical shift randomness."""
import numpy as np

from ...simulation.environment import play


def compare_counterfactual_trajectories(policy_a, tables_a, policy_b, tables_b, shifts) -> dict:
    """Run two policies on identical shifts and quantify paired per-shift intervention effects."""
    a_totals, b_totals = [], []
    a_curves, b_curves = [], []
    for s in shifts:
        ta, ca, _ = play(s, policy_a, tables_a, trace=True)
        tb, cb, _ = play(s, policy_b, tables_b, trace=True)
        a_totals.append(ta)
        b_totals.append(tb)
        a_curves.append(ca)
        b_curves.append(cb)

    arr_a = np.asarray(a_totals, dtype=float)
    arr_b = np.asarray(b_totals, dtype=float)
    u_denom = np.maximum(1.0, arr_a[:, 2])

    def _ci(diff: np.ndarray) -> list[float]:
        mean = float(diff.mean())
        half = float(1.96 * diff.std(ddof=1) / np.sqrt(len(diff))) if len(diff) > 1 else 0.0
        return [round(mean, 3), round(mean - half, 3), round(mean + half, 3)]

    return {
        "policy_a": policy_a.key,
        "policy_b": policy_b.key,
        "matched_shifts": len(shifts),
        "delta_closed": _ci(arr_b[:, 0] - arr_a[:, 0]),
        "delta_urgent_resolved_pp": _ci(100.0 * (arr_b[:, 3] - arr_a[:, 3]) / u_denom),
        "delta_timely_pp": _ci(100.0 * (arr_b[:, 1] - arr_a[:, 1]) / u_denom),
        "delta_routine_left": _ci(arr_b[:, 4] - arr_a[:, 4]),
        "mean_backlog_diff_curve": (np.asarray(b_curves).mean(axis=0) - np.asarray(a_curves).mean(axis=0)).round(3).tolist(),
        "assumption_note": (
            "Paired simulator intervention holding arrivals and agent turn order fixed; "
            "estimates causal effect strictly inside the service-desk simulator, not on real employees."
        ),
    }
