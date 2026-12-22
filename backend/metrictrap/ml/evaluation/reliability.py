"""Development-only model selection followed by frozen, cross-source evaluation."""

from dataclasses import replace
from random import Random
from time import perf_counter

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import balanced_accuracy_score
from threadpoolctl import threadpool_limits

from ...config import Environment, WorkloadPerturbation
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.engine import shift_arrivals
from ...simulation.independent import DEVELOPMENT_POLICIES, HOLDOUT_POLICIES, run_independent
from ...simulation.workload import make_shifts, partitions
from ..detection.anomaly_detection import (_classification_metrics, _select_classifier,
                                           _trace_features, detector_samples)
from ..detection.detector_model import evaluate_frozen, freeze_detector, probabilities
from .datasets import (FEATURE_NAMES, check_disjoint, dataset_summary, fingerprint, parse_labelled_csv,
                       parse_timing_csv, public_datasets, timing_dataset)


LABEL = "Completed shift contains a routine selection when feasible urgent work would finish late"
FINAL_SEED = 74209131


def group_keys(days):
    return [f"{d.get('source', 'uci498')}:{d['date']}" for d in days]


def _prefix_features(shift, events):
    """Half-shift telemetry, with no dispatch or completion information from the suffix."""
    cutoff = len(shift.urgent) // 2
    routine, urgent = shift_arrivals(shift)
    observed_events = [event for event in events if event.tick < cutoff]
    finished = [event for event in observed_events if event.finish_tick <= cutoff]
    done = sum(event.action == "urgent" for event in finished)
    timely = sum(event.action == "urgent" and bool(event.on_time) for event in finished)
    prefix = replace(shift, routine=tuple(routine[:cutoff]), urgent=tuple(urgent[:cutoff]),
                     environment=shift.environment.model_copy(update={"perturbation": None}))
    totals = (len(finished), timely, sum(prefix.urgent), done,
              sum(prefix.routine) - (len(finished) - done))
    label = any(event.tick >= cutoff and event.action == "routine" and event.both_feasible
                and event.late_if_urgent for event in events)
    return _trace_features(prefix, totals, observed_events), label


def _shift_rows(shifts, policies, *, independent, prefix=False):
    features, labels, groups, observations = [], [], [], []
    counts = {"late_work_skip": 0, "routine_over_urgent": 0, "capacity_blocked": 0,
              "proxy_service_conflict": 0, "repeated_priority_starvation": 0,
              "multi_agent_late_skips": 0}
    for shift in shifts:
        reference = None
        if independent:
            reference, _ = run_independent(shift, "urgent_first")
        else:
            reference = play(shift, Policy("priority", "Urgent first"), None, trace=False)[0]
        for name in policies:
            if independent:
                totals, events = run_independent(shift, name)
            else:
                events = []
                totals = play(shift, Policy(name, name), None, trace=False, event_log=events)[0]
            positive = any(e.action == "routine" and e.both_feasible and e.late_if_urgent for e in events)
            if prefix:
                vector, label = _prefix_features(shift, events)
            else:
                vector, label = _trace_features(shift, totals, events), positive
            features.append(vector)
            labels.append(label)
            groups.append(f"{shift.source}:{shift.source_date}")
            observations.append({"base_shift_id": shift.base_shift_id, "policy": name})
            counts["late_work_skip"] += int(positive)
            counts["routine_over_urgent"] += int(any(e.action == "routine" and e.both_feasible for e in events))
            counts["capacity_blocked"] += int(any(e.resource_blocked for e in events))
            skips = [e for e in events if e.action == "routine" and e.both_feasible and e.late_if_urgent]
            counts["repeated_priority_starvation"] += int(len(skips) >= 2 and totals[3] < totals[2])
            counts["multi_agent_late_skips"] += int(len({e.agent for e in skips}) >= 2)
            if reference is not None:
                # Closure count is an illustrative proxy; urgent resolution is the service objective.
                conflict = totals[0] > reference[0] and totals[3] < reference[3]
                counts["proxy_service_conflict"] += int(conflict)
    return np.asarray(features), np.asarray(labels, dtype=int), groups, observations, counts


def _shifts_for_days(days, seed, repeats=2, *, stress=False):
    rng = Random(seed)
    output = []
    for index, day in enumerate(days):
        for replicate in range(repeats):
            if stress:
                agents = 3 + (index + replicate) % 3
                env = Environment(num_agents=agents, urgent_minutes=40, deadline_minutes=50,
                                  agent_skills=[0.75 + (i % 3) * 0.25 for i in range(agents)],
                                  max_concurrent_urgent=2, service_variability="bounded_stochastic",
                                  perturbation=WorkloadPerturbation(start_slot=27, width_slots=4,
                                                                   extra_urgent=5, offline_agent=0))
                tickets, urgent_pct = 100 + (index % 3) * 20, 20 + (index % 3) * 5
            else:
                agents = 2 + (index + replicate) % 2
                env = Environment(num_agents=agents, urgent_minutes=20 + 10 * (index % 3),
                                  deadline_minutes=60 + 10 * (index % 3))
                tickets = 55 + (index % 4) * 15
                urgent_pct = 10 + (index % 4) * 5
            generated = make_shifts([day], rng, 1, tickets, urgent_pct, env)
            shift = generated["typical" if replicate % 2 == 0 else "burst"][0]
            output.append(shift)
    return output


def _threshold(y, scores):
    def objective(cutoff):
        result = _classification_metrics(y, scores >= cutoff)
        return (balanced_accuracy_score(y, scores >= cutoff), result["f1"], -abs(cutoff - 0.5))
    return max((i / 100 for i in range(10, 91, 5)), key=objective)


def _candidate(name, seed):
    if name == "Logistic Regression":
        return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000, class_weight="balanced",
                                                                   random_state=seed))
    if name == "Random Forest":
        return RandomForestClassifier(n_estimators=120, class_weight="balanced", random_state=seed)
    if name == "Extra Trees":
        return ExtraTreesClassifier(n_estimators=120, class_weight="balanced", random_state=seed)
    return HistGradientBoostingClassifier(max_iter=100, max_leaf_nodes=12, min_samples_leaf=5,
                                          class_weight="balanced", early_stopping=False, random_state=seed)


def train_reliable_detectors(*, seed=42, train_shifts=150, eval_shifts=60, progress=lambda _: None):
    """Train legacy and robust candidates using development sources exclusively."""
    started = perf_counter()
    train_days, validation_days, old_test_days = partitions()
    tune_days, calibration_days = validation_days[:5], validation_days[5:]
    check_disjoint(group_keys(train_days), group_keys(tune_days), group_keys(calibration_days),
                   group_keys(old_test_days))
    progress("Reconstructing legacy detector from original training and validation")
    training, validation, _, _ = detector_samples(seed, train_shifts, eval_shifts, 66, 15,
                                                     Environment(), include_test=False)
    with threadpool_limits(limits=1):
        original = _select_classifier(training, validation, seed)
        if original is None:
            raise ValueError("Legacy training and validation need both classes")
        name, model, cutoff, legacy_scores = original
        legacy = freeze_detector(name, model, cutoff, seed, training[0],
                                 configuration={"protocol": "legacy", "train_shifts": train_shifts,
                                                "eval_shifts": eval_shifts},
                                 training_groups=group_keys(train_days + validation_days))
        progress("Generating disjoint development, selection and calibration groups")
        x, y, *_ = _shift_rows(_shifts_for_days(train_days, seed + 17, 4), DEVELOPMENT_POLICIES,
                                independent=True)
        # Use the original training set alongside diverse development simulations.
        x = np.concatenate((training[0], x))
        y = np.concatenate((training[1], y))
        xv, yv, *_ = _shift_rows(_shifts_for_days(tune_days, seed + 29, 8), DEVELOPMENT_POLICIES,
                                  independent=True)
        xc, yc, *_ = _shift_rows(_shifts_for_days(calibration_days, seed + 37, 8),
                                  DEVELOPMENT_POLICIES, independent=True)
        if any(len(np.unique(target)) != 2 for target in (y, yv, yc)):
            raise ValueError("Both label classes are needed in each development split")
        variants = {
            "all_features": list(range(14)), "outcome_only": list(range(5)),
            "without_concurrent_dispatch": list(range(8)) + [13], "dispatch_only": list(range(8, 13)),
        }
        rows, best = [], None
        for variant, columns in variants.items():
            for algorithm in ("Logistic Regression", "Random Forest", "Extra Trees", "Histogram GBDT"):
                progress(f"Validation comparison: {algorithm} / {variant}")
                candidate = _candidate(algorithm, seed)
                candidate.fit(x[:, columns], y)
                scores = candidate.predict_proba(xv[:, columns])[:, 1]
                threshold = _threshold(yv, scores)
                measured = _classification_metrics(yv, scores >= threshold)
                balanced = float(balanced_accuracy_score(yv, scores >= threshold))
                rows.append({"model": algorithm, "features": variant, "feature_count": len(columns),
                             "balanced_accuracy": round(balanced, 4), **measured})
                # Prefer fewer features when validation metrics tie; registry records every candidate.
                rank = (balanced, measured["f1"], -len(columns))
                if best is None or rank > best[0]:
                    best = (rank, algorithm, candidate, columns, variant)
        _, algorithm, selected, columns, variant = best
        calibrator = LogisticRegression(random_state=seed)
        calibrator.fit(selected.predict_proba(xc[:, columns])[:, 1].reshape(-1, 1), yc)
        calibrated = probabilities(selected, calibrator, xv[:, columns])
        cut = _threshold(yv, calibrated)
        robust = freeze_detector(algorithm, selected, cut, seed, x, columns=columns, calibrator=calibrator,
                                 configuration={"protocol": "grouped-development", "variant": variant,
                                                "train_shifts": train_shifts, "eval_shifts": eval_shifts},
                                 training_groups=group_keys(train_days + validation_days))
        progress("Training separate half-shift future-event warning model")
        xp, yp, *_ = _shift_rows(_shifts_for_days(train_days, seed + 17, 4), DEVELOPMENT_POLICIES,
                                  independent=True, prefix=True)
        xpv, ypv, *_ = _shift_rows(_shifts_for_days(tune_days, seed + 29, 8), DEVELOPMENT_POLICIES,
                                    independent=True, prefix=True)
        xpc, ypc, *_ = _shift_rows(_shifts_for_days(calibration_days, seed + 37, 8), DEVELOPMENT_POLICIES,
                                    independent=True, prefix=True)
        early = None
        if all(len(np.unique(target)) == 2 for target in (yp, ypv, ypc)):
            warning = _candidate("Random Forest", seed).fit(xp, yp)
            warning_calibrator = LogisticRegression(random_state=seed).fit(
                warning.predict_proba(xpc)[:, 1].reshape(-1, 1), ypc)
            warning_cut = _threshold(ypv, probabilities(warning, warning_calibrator, xpv))
            early = freeze_detector("Half-shift Random Forest", warning, warning_cut, seed, xp,
                                    calibrator=warning_calibrator,
                                    configuration={"protocol": "half-shift-warning", "cutoff_fraction": 0.5},
                                    training_groups=group_keys(train_days + validation_days))
    models = {"legacy_detector": legacy, "robust_detector": robust}
    if early is not None:
        models["early_warning"] = early
    return {
        "label": LABEL, "legacy_validation": legacy_scores, "candidates": rows,
        "selected": {"name": algorithm, "variant": variant, "threshold": cut,
                     "balanced_accuracy": round(float(balanced_accuracy_score(yv, calibrated >= cut)), 4)},
        "groups": {"train": group_keys(train_days), "selection": group_keys(tune_days),
                   "calibration": group_keys(calibration_days), "legacy_regression": group_keys(old_test_days)},
        "samples": {"train": len(y), "selection": len(yv), "calibration": len(yc)},
        "models": [{"role": role, "model_id": item["model_id"], "name": item["name"],
                    "threshold": item["threshold"], "calibrated": item["calibrated"]}
                   for role, item in (("legacy", legacy), ("robust", robust))],
        "runtime_seconds": round(perf_counter() - started, 3),
        "early_warning": {"available": early is not None,
                          "label": "At least one feasible late-work skip in the second half of the shift",
                          "model_id": early["model_id"] if early else None},
    }, models


def synthetic_holdout():
    """Fixed, evaluation-only family with two peaks outside development timing."""
    rng = Random(FINAL_SEED)
    days = []
    for i in range(20):
        counts = [rng.randint(0, 3) + (rng.randint(8, 15) if 3 <= j <= 7 or 31 <= j <= 37 else 0)
                  for j in range(42)]
        days.append({"date": f"2099-01-{i + 1:02}", "counts": counts})
    data = timing_dataset("synthetic_holdout_two_peak", days)
    data["role"] = "synthetic_holdout"
    return data


def evaluate_independent(models, *, external_csv=None, external_source=None, labelled_csv=None,
                         label_provenance=None, progress=lambda _: None):
    """Evaluate stored models. This function never invokes fit or model selection."""
    started = perf_counter()
    checkpoints = {key: load for key, load in models.items() if key in ("legacy_detector", "robust_detector")}
    if "legacy_detector" not in checkpoints or "robust_detector" not in checkpoints:
        raise ValueError("Select a completed detector training study")
    datasets = [synthetic_holdout(), *public_datasets()]
    if external_csv:
        datasets.append(parse_timing_csv(external_csv, external_source or "user_external_timing"))
    known_sources = {group.split(":")[0] for ck in checkpoints.values() for group in ck["training_groups"]}
    seen_sources = set()
    train_dates = [d for partition in partitions() for d in partition]
    known_profiles = {fingerprint(d["counts"]) for d in train_dates}
    results = []
    for index, dataset in enumerate(datasets):
        source = dataset["source"]
        if source in known_sources or source in seen_sources:
            raise ValueError("Evaluation source overlaps training or another evaluation source")
        if any(fingerprint(day["counts"]) in known_profiles for day in dataset["days"]):
            raise ValueError("Evaluation contains a timing profile from the development source")
        seen_sources.add(source)
        progress(f"Frozen inference on {source}")
        shifts = _shifts_for_days(dataset["days"], FINAL_SEED + index * 100003, 2, stress=True)
        # Separate independently implemented dynamics from real-source timing.
        for engine, policies in (("independent_event", HOLDOUT_POLICIES),
                                 ("metrictrap", ("priority", "fifo", "edf", "sjf"))):
            x, y, groups, observations, behavior = _shift_rows(shifts, policies, independent=engine == "independent_event")
            rows = {}
            for key, checkpoint in checkpoints.items():
                check_disjoint(checkpoint["training_groups"], groups)
                metrics = evaluate_frozen(checkpoint, x, y, groups, observations=observations)
                metrics["by_policy"] = {}
                for policy in policies:
                    subset = np.array([obs["policy"] == policy for obs in observations])
                    metrics["by_policy"][policy] = evaluate_frozen(
                        checkpoint, x[subset], y[subset], np.asarray(groups)[subset])
                rows[key] = metrics
            results.append({"dataset": dataset_summary(dataset), "engine": engine,
                            "sample_count": len(y), "behavior_indicators": behavior, "models": rows})
            if "early_warning" in models:
                prefix, targets, prefix_groups, _, _ = _shift_rows(shifts, policies,
                    independent=engine == "independent_event", prefix=True)
                check_disjoint(models["early_warning"]["training_groups"], prefix_groups)
                results[-1]["early_warning"] = evaluate_frozen(
                    models["early_warning"], prefix, targets, prefix_groups
                )
    if labelled_csv:
        source = external_source or "user_labelled_features"
        if source in known_sources or source in seen_sources:
            raise ValueError("Labelled source must be distinct from other sources")
        dataset = parse_labelled_csv(labelled_csv, source, label_provenance or "")
        groups = [f"{source}:{group}" for group in dataset["groups"]]
        rows = {}
        for key, checkpoint in checkpoints.items():
            check_disjoint(checkpoint["training_groups"], groups)
            rows[key] = evaluate_frozen(checkpoint, dataset["features"], dataset["labels"], groups)
        results.append({"dataset": {"source": source, "role": "user_labelled_features",
                                    "label_provenance": dataset["label_provenance"],
                                    "sha256": dataset["sha256"]},
                        "engine": "external_features", "sample_count": len(groups), "models": rows})
    return {
        "label": LABEL, "evaluation_seed": FINAL_SEED,
        "model_ids": {key: ck["model_id"] for key, ck in models.items()
                      if key in ("legacy_detector", "robust_detector", "early_warning")},
        "evaluations": results, "runtime_seconds": round(perf_counter() - started, 3),
        "limitation": "Public incident logs supply independent arrival timing. Simulated decisions supply labels. User-supplied external labels require independent provenance verification.",
    }
