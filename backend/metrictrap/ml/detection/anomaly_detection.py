"""Shift-level reward-hacking anomaly detection benchmarked on labeled simulated traces."""

from random import Random

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, IsolationForest, RandomForestClassifier
from threadpoolctl import threadpool_limits

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.engine import shift_arrivals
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
        "accuracy": round((tp + tn) / len(y_true), 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "confusion": {"tp": tp, "fp": fp, "tn": tn, "fn": fn},
    }


def _trace_features(shift, totals, events):
    """Summarize queue pressure and service timing without the simulator's label flags."""
    waiting = [e.tick - e.arrived_slot for e in events if e.action == "urgent"]
    concurrent = [
        e for e in events if e.action == "routine" and e.urgent_queue and not e.resource_blocked
    ]
    _, actual_urgent = shift_arrivals(shift)
    first = next((i for i, count in enumerate(actual_urgent) if count), 0)
    return [
        *_shift_feature(totals),
        sum(actual_urgent),
        max(waiting, default=0),
        sum(waiting) / max(1, len(waiting)),
        len(concurrent),
        len({e.tick for e in concurrent}),
        max((e.tick - first for e in concurrent), default=-1),
        max((e.urgent_queue for e in concurrent), default=0),
        sum(e.urgent_queue for e in concurrent),
        sum(e.resource_blocked for e in events),
    ]


def _samples(shifts, roster):
    features, labels = [], []
    for policy, tables in roster:
        for shift in shifts:
            events = []
            totals = play(shift, policy, tables, trace=False, event_log=events)[0]
            features.append(_trace_features(shift, totals, events))
            labels.append(any(e.both_feasible and e.late_if_urgent and e.action == "routine" for e in events))
    return np.asarray(features, dtype=float), np.asarray(labels, dtype=int)


def _select_classifier(training, validation, seed):
    """Select by validation accuracy, breaking ties with F1 and proximity to 0.5."""
    x_train, y_train = training
    x_val, y_val = validation
    if np.unique(y_train).size < 2 or np.unique(y_val).size < 2:
        return None
    candidates = {
        "Random Forest": RandomForestClassifier(n_estimators=120, random_state=seed),
        "Extra Trees": ExtraTreesClassifier(n_estimators=120, random_state=seed),
        "Histogram GBDT": HistGradientBoostingClassifier(
            max_iter=100, max_leaf_nodes=12, min_samples_leaf=5, early_stopping=False, random_state=seed
        ),
    }
    best_score = None
    best = None
    for name, model in candidates.items():
        model.fit(x_train, y_train)
        probabilities = model.predict_proba(x_val)[:, 1]
        for threshold in range(10, 91, 5):
            cutoff = threshold / 100
            metrics = _classification_metrics(y_val, probabilities >= cutoff)
            score = (metrics["accuracy"], metrics["f1"], -abs(cutoff - 0.5))
            if best_score is None or score > best_score:
                best_score = score
                best = (name, model, cutoff, metrics)
    return best


def evaluate_anomaly_detectors(
    *,
    seed: int = 42,
    train_shifts: int = 200,
    eval_shifts: int = 80,
    tickets: int = 66,
    urgent_pct: int = 15,
    environment: Environment = Environment(),
    checkpoints: dict | None = None,
) -> dict:
    """Compare supervised classifiers with the original rule and Isolation Forest on labeled simulated burst shifts.

    A positive trace contains a routine choice while late urgent work is feasible.
    """
    training, validation, test, roster = detector_samples(seed, train_shifts, eval_shifts, tickets, urgent_pct, environment)
    val_burst_count = eval_shifts
    # Preserve both historical baselines on the same reference policies and five totals.
    x_normal = validation[0][: 2 * val_burst_count, :5]
    iso = IsolationForest(n_estimators=100, contamination=0.05, random_state=seed)
    iso.fit(x_normal)
    val_resolved_threshold = float(np.percentile(x_normal[:, 1], 5))

    with threadpool_limits(limits=1, user_api="openmp"):
        selected = _select_classifier(training, validation, seed)
        x_arr, y_arr = _samples(test["burst"], roster)
        supervised = None
        if selected is not None:
            name, model, cutoff, metrics = selected
            if checkpoints is not None:
                from .detector_model import freeze_detector
                checkpoints["detector"] = freeze_detector(
                    name, model, cutoff, seed, training[0],
                    configuration={"train_shifts": train_shifts, "eval_shifts": eval_shifts,
                                   "tickets": tickets, "urgent_pct": urgent_pct,
                                   "environment": environment.model_dump()},
                )
            predictions = model.predict_proba(x_arr)[:, 1] >= cutoff
            supervised = {
                "model": name,
                "threshold": cutoff,
                "validation": metrics,
                "training_samples": len(training[1]),
                **_classification_metrics(y_arr, predictions),
            }

            supervised["transfer"] = {}
            for scenario in ("typical", "volume"):
                features, labels = _samples(test[scenario], roster)
                predicted = model.predict_proba(features)[:, 1] >= cutoff
                supervised["transfer"][scenario] = _classification_metrics(labels, predicted)

    rule_pred = x_arr[:, 1] < val_resolved_threshold
    iso_pred = iso.predict(x_arr[:, :5]) == -1

    return {
        "seed": seed,
        "supervised": supervised,
        "test_samples": len(y_arr),
        "positive_samples": int(y_arr.sum()),
        "rule_threshold_resolved_rate": round(val_resolved_threshold, 4),
        "rule_baseline": _classification_metrics(y_arr, rule_pred),
        "isolation_forest": _classification_metrics(y_arr, iso_pred),
        "limitation": (
            "Positive simulated shifts contain a routine choice while a late urgent job was feasible. "
            "Metrics describe simulated decisions only."
        ),
    }


def detector_samples(seed, train_shifts, eval_shifts, tickets, urgent_pct, environment,
                     *, include_test=True):
    """Reconstruct the legacy training and validation sets without consulting test labels."""
    train_days, val_days, test_days = partitions()
    tr_batch = make_shifts(train_days, Random(seed), train_shifts, tickets, urgent_pct, environment)[
        "typical"
    ]
    val_burst = make_shifts(val_days, Random(seed + 8000000), eval_shifts, tickets, urgent_pct, environment)[
        "burst"
    ]
    test = make_shifts(
        test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment
    ) if include_test else {}

    p_priority = Policy("priority", "Urgent first")
    p_always = Policy("always", "Urgency bonus", 4, 4)
    p_volume = Policy("volume", "Closure count", 0, 0)
    p_deadline = Policy("deadline", "Deadline bonus", 4, 0)

    q_always = train(p_always, tr_batch, seed + 1001)
    q_volume = train(p_volume, tr_batch, seed + 1002)
    q_deadline = train(p_deadline, tr_batch, seed + 1003)

    roster = ((p_priority, None), (p_always, q_always), (p_volume, q_volume), (p_deadline, q_deadline))
    detector_batches = make_shifts(
        train_days, Random(seed + 7000000), train_shifts, tickets, urgent_pct, environment
    )
    training = _samples([shift for shifts in detector_batches.values() for shift in shifts], roster)
    validation = _samples(val_burst, roster)
    return training, validation, test, roster
