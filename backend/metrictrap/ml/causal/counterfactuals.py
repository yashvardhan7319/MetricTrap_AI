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


def compare_seed_pairs(policy_a, learners_a, policy_b, learners_b, shifts, seed=42):
    """Compare matched shifts across learner pairs, resampling whole historical dates."""
    if len(learners_a) != len(learners_b) or not learners_a or not shifts:
        raise ValueError("Matched learners and shifts are required")
    differences = []
    for a, b in zip(learners_a, learners_b):
        before = np.asarray([play(s, policy_a, a, trace=False)[0] for s in shifts], dtype=float)
        after = np.asarray([play(s, policy_b, b, trace=False)[0] for s in shifts], dtype=float)
        denom = np.maximum(1.0, before[:, 2])
        differences.append(np.column_stack(((after[:, 3] - before[:, 3]) * 100 / denom,
                                             after[:, 4] - before[:, 4], after[:, 0] - before[:, 0])))
    values = np.asarray(differences)
    groups = [s.source_date or s.base_shift_id or str(i) for i, s in enumerate(shifts)]
    dates = np.unique(groups)
    by_date = [np.flatnonzero(np.asarray(groups) == day) for day in dates]
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(400):
        indices = np.concatenate([by_date[k] for k in rng.integers(len(dates), size=len(dates))])
        seeds = rng.integers(len(learners_a), size=len(learners_a))
        draws.append(values[seeds][:, indices].mean(axis=(0, 1)))
    limits = np.quantile(draws, [0.025, 0.975], axis=0)
    means = values.mean(axis=(0, 1))
    return {
        "training_seeds": len(learners_a), "matched_shifts": len(shifts), "groups": len(dates),
        "delta_urgent_resolved_pp": np.array([means[0], *limits[:, 0]]).round(3).tolist(),
        "delta_routine_left": np.array([means[1], *limits[:, 1]]).round(3).tolist(),
        "delta_closed": np.array([means[2], *limits[:, 2]]).round(3).tolist(),
        "note": "Paired shift/date and learner bootstrap; effects are conditional on the simulator.",
    }
