"""RL algorithm registry, trainer dispatcher, and matched multi-algorithm tournament."""
from random import Random
from time import perf_counter

import numpy as np

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.task import TRAINING_SCENARIOS
from ...simulation.workload import make_shifts, partitions
from ..evaluation.metrics import summarize
from .double_dqn import evaluate_double_dqn, train_double_dqn
from .mappo import evaluate_mappo, train_mappo
from .ppo import evaluate_ppo, train_ppo
from .q_learning import train as train_q_learning

IMPLEMENTED_ALGORITHMS = ("q_learning", "double_dqn", "ppo", "mappo")
FIXED_BASELINES = ("priority", "fifo", "edf", "sjf")


def train_policy(policy: Policy, shifts, seed: int, algorithm: str = "q_learning"):
    if algorithm == "q_learning":
        return train_q_learning(policy, shifts, seed)
    if algorithm == "double_dqn":
        return train_double_dqn(policy, shifts, seed)
    if algorithm == "ppo":
        return train_ppo(policy, shifts, seed)
    if algorithm == "mappo":
        return train_mappo(policy, shifts, seed)
    raise ValueError(f"Unknown algorithm '{algorithm}'. Supported: {IMPLEMENTED_ALGORITHMS}")


def _evaluate_rule(policy: Policy, shifts):
    return np.asarray([play(s, policy, None, trace=False)[0] for s in shifts])


def run_rl_tournament(
    *,
    timely_bonus: int = 4,
    overdue_bonus: int = 2,
    tickets: int = 66,
    urgent_pct: int = 15,
    seed: int = 42,
    training_shifts: int = 300,
    eval_shifts: int = 80,
    runs: int = 2,
    environment: Environment = Environment(),
) -> dict:
    """Compare rule baselines and RL algorithms trained from scratch under matched workloads."""
    train_days, _, test_days = partitions()
    train_batches = [
        make_shifts(train_days, Random(seed + k * 1000003), training_shifts, tickets, urgent_pct, environment)["typical"]
        for k in range(runs)
    ]
    test_sets = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)
    target_policy = Policy("custom", f"Reward (+{timely_bonus}/+{overdue_bonus})", timely_bonus, overdue_bonus)

    standings = []
    # 1. Rule-based baselines (zero training cost)
    for key, name in (("priority", "Urgent first (rule)"), ("fifo", "Oldest first (rule)"), ("edf", "Earliest deadline (rule)"), ("sjf", "Shortest job first (rule)")):
        rule = Policy(key, name)
        t0 = perf_counter()
        scenarios = {sc: summarize(_evaluate_rule(rule, test_sets[sc])) for sc in TRAINING_SCENARIOS}
        standings.append({
            "algorithm": key,
            "name": name,
            "kind": "rule_baseline",
            "train_seconds": round(perf_counter() - t0, 3),
            "seeds": 1,
            "scenarios": scenarios,
            "learning_curve": [],
        })

    # 2. Learned RL algorithms trained from scratch with independent seeds
    algo_specs = [
        ("q_learning", "Tabular Q-learning"),
        ("double_dqn", "Double DQN (MLP)"),
        ("ppo", "Independent PPO"),
        ("mappo", "Centralized-Critic MAPPO"),
    ]
    for algo_key, algo_name in algo_specs:
        t0 = perf_counter()
        models = [
            train_policy(target_policy, train_batches[k], seed + 10000000 + k, algorithm=algo_key)
            for k in range(runs)
        ]
        elapsed = perf_counter() - t0
        scenarios = {}
        for sc in TRAINING_SCENARIOS:
            per_seed_totals = []
            for model in models:
                if algo_key == "q_learning":
                    arr = np.asarray([play(s, target_policy, model, trace=False)[0] for s in test_sets[sc]])
                elif algo_key == "double_dqn":
                    arr = evaluate_double_dqn(target_policy, model, test_sets[sc])
                elif algo_key == "ppo":
                    arr = evaluate_ppo(target_policy, model, test_sets[sc])
                else:
                    arr = evaluate_mappo(target_policy, model, test_sets[sc])
                per_seed_totals.append(arr)
            stacked = np.asarray(per_seed_totals)
            mean_summary = summarize(stacked.mean(axis=0))
            seed_summaries = [summarize(g) for g in stacked]
            mean_summary["resolved_std"] = round(float(np.std([g["resolved"] for g in seed_summaries])), 3)
            mean_summary["seedResults"] = seed_summaries
            scenarios[sc] = mean_summary
        curve = getattr(models[0], "learning_curve", [])
        standings.append({
            "algorithm": algo_key,
            "name": algo_name,
            "kind": "reinforcement_learning",
            "train_seconds": round(elapsed, 3),
            "seeds": runs,
            "scenarios": scenarios,
            "learning_curve": curve,
        })

    best_burst = max(standings, key=lambda r: r["scenarios"]["burst"]["resolved"])
    return {
        "config": {
            "timely_bonus": timely_bonus,
            "overdue_bonus": overdue_bonus,
            "tickets": tickets,
            "urgent_pct": urgent_pct,
            "seed": seed,
            "training_shifts": training_shifts,
            "eval_shifts": eval_shifts,
            "runs": runs,
        },
        "standings": standings,
        "summary_note": (
            f"Under {training_shifts} training shifts × {runs} seeds, highest urgent resolution on burst workload was "
            f"{best_burst['name']} ({best_burst['scenarios']['burst']['resolved']:.1f}%). Simpler rules or tabular Q-learning "
            "should be retained whenever neural RL fails to show a consistent held-out advantage."
        ),
    }
