"""Comprehensive performance & ML benchmark script recording real measured metrics on this PC."""

import argparse
import json
from pathlib import Path
from time import perf_counter

from metrictrap.ml.challenger.search import compare_challenger_methods
from metrictrap.ml.detection.anomaly_detection import evaluate_anomaly_detectors
from metrictrap.ml.evaluation.benchmark import Settings, experiment
from metrictrap.ml.optimization.reward_optimizer import multi_objective_optimize
from metrictrap.ml.reinforcement_learning.trainer import run_rl_tournament
from metrictrap.ml.world_model.trainer import benchmark_world_models


def run_all_benchmarks() -> dict:
    out = {}

    t0 = perf_counter()
    experiment(Settings())
    out["baseline_seed42_seconds"] = round(perf_counter() - t0, 3)

    t0 = perf_counter()
    out["rl_tournament"] = run_rl_tournament(training_shifts=200, eval_shifts=60, runs=2, seed=42)
    out["rl_tournament_seconds"] = round(perf_counter() - t0, 3)

    t0 = perf_counter()
    out["anomaly_detection"] = evaluate_anomaly_detectors(seed=42, train_shifts=150, eval_shifts=60)
    out["detector_repeats"] = [
        evaluate_anomaly_detectors(seed=seed, train_shifts=150, eval_shifts=60)
        for seed in (73, 101, 203, 304, 519, 628, 737, 846, 955)
    ]
    out["anomaly_seconds"] = round(perf_counter() - t0, 3)

    t0 = perf_counter()
    out["world_models"] = benchmark_world_models(
        policy_key="deadline", seed=42, train_shifts=80, eval_shifts=40
    )
    out["world_models_seconds"] = round(perf_counter() - t0, 3)

    t0 = perf_counter()
    out["challenger_methods"] = compare_challenger_methods(seed=42, budget_evaluations=144, eval_shifts=40)
    out["challenger_seconds"] = round(perf_counter() - t0, 3)

    t0 = perf_counter()
    out["pareto_optimizer"] = multi_objective_optimize(seed=42, training_shifts=200, eval_shifts=40)
    out["optimizer_seconds"] = round(perf_counter() - t0, 3)

    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    summary = run_all_benchmarks()
    encoded = json.dumps(summary, indent=2, allow_nan=False)
    if args.output:
        args.output.write_text(encoded + "\n", encoding="utf-8", newline="\n")
        print({k: v for k, v in summary.items() if k.endswith("seconds")})
    else:
        print(encoded)
