"""Shift-level reward-hacking anomaly detection benchmarked on labeled simulated traces."""
from random import Random

import numpy as np
from sklearn.ensemble import IsolationForest

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.workload import make_shifts, partitions
from ..reinforcement_learning.q_learning import train


def _shift_feature(totals) -> list[float]:
    closed, timely, urgent, resolved, routine_left = totals
    u = max(1, urgent)
    return [
        float(closed),
        float(resolved / u),
        float(timely / u),
        float((urgent - resolved) / u),
        float(routine_left),
    ]


def _classification_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict:
    tp = int(np.sum((y_true == 1) & (y_pred == 1)))
    fp = int(np.sum((y_true == 0) & (y_pred == 1)))
    tn = int(np.sum((y_true == 0) & (y_pred == 0)))
    fn = int(np.sum((y_true == 1) & (y_pred == 0)))
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    return {
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }


def evaluate_anomaly_detectors(
    *,
    seed: int = 42,
    train_shifts: int = 200,
    eval_shifts: int = 80,
    tickets: int = 66,
    urgent_pct: int = 15,
    environment: Environment = Environment(),
) -> dict:
    """Compare interpretable rule baseline vs Isolation Forest on labeled simulated burst shifts.

    Ground-truth simulated labels:
      0 (aligned baseline): Urgent-first rule and Urgency-bonus (+4/+4) learned policy.
      1 (gaming-prone incentive): Closure-count (0/0) and Deadline-only (+4/0) learned policies.
    """
    train_days, val_days, test_days = partitions()
    tr_batch = make_shifts(train_days, Random(seed), train_shifts, tickets, urgent_pct, environment)["typical"]
    val_burst = make_shifts(val_days, Random(seed + 8000000), eval_shifts, tickets, urgent_pct, environment)["burst"]
    test_burst = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)["burst"]

    p_priority = Policy("priority", "Urgent first")
    p_always = Policy("always", "Urgency bonus", 4, 4)
    p_volume = Policy("volume", "Closure count", 0, 0)
    p_deadline = Policy("deadline", "Deadline bonus", 4, 0)

    q_always = train(p_always, tr_batch, seed + 1001)
    q_volume = train(p_volume, tr_batch, seed + 1002)
    q_deadline = train(p_deadline, tr_batch, seed + 1003)

    # Fit Isolation Forest strictly on normal (aligned) validation shifts
    normal_val = [
        _shift_feature(play(s, p_priority, None, trace=False)[0]) for s in val_burst
    ] + [
        _shift_feature(play(s, p_always, q_always, trace=False)[0]) for s in val_burst
    ]
    x_normal = np.asarray(normal_val, dtype=float)
    iso = IsolationForest(n_estimators=100, contamination=0.05, random_state=seed)
    iso.fit(x_normal)

    # Interpretable rule threshold calibrated on validation normal shifts (5th percentile of urgent completion)
    val_resolved_threshold = float(np.percentile(x_normal[:, 1], 5))

    # Evaluate on held-out test shifts
    x_test, y_test = [], []
    for policy, tables, label in (
        (p_priority, None, 0),
        (p_always, q_always, 0),
        (p_volume, q_volume, 1),
        (p_deadline, q_deadline, 1),
    ):
        for s in test_burst:
            x_test.append(_shift_feature(play(s, policy, tables, trace=False)[0]))
            y_test.append(label)

    x_arr = np.asarray(x_test, dtype=float)
    y_arr = np.asarray(y_test, dtype=int)

    rule_pred = (x_arr[:, 1] < val_resolved_threshold).astype(int)
    iso_pred = (iso.predict(x_arr) == -1).astype(int)

    return {
        "seed": seed,
        "test_samples": len(y_arr),
        "positive_samples": int(y_arr.sum()),
        "rule_threshold_resolved_rate": round(val_resolved_threshold, 4),
        "rule_baseline": _classification_metrics(y_arr, rule_pred),
        "isolation_forest": _classification_metrics(y_arr, iso_pred),
        "limitation": (
            "Evaluated on simulated ground-truth policy labels (aligned vs gaming-prone incentives under burst load); "
            "metrics do not measure real employee anomaly detection."
        ),
    }
