"""RL algorithm registry, trainer dispatcher, and matched multi-algorithm tournament."""

from random import Random
from time import perf_counter

import numpy as np

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ..evaluation.generalization import stress_holdout, external_shift_sets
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
    checkpoints=None,
    progress=None,
    algorithms=IMPLEMENTED_ALGORITHMS,
    cross_source=False,
) -> dict:
    """Compare rule baselines and RL algorithms trained from scratch under matched workloads."""
    train_days, _, test_days = partitions()
    train_batches = [
        make_shifts(
            train_days, Random(seed + k * 1000003), training_shifts, tickets, urgent_pct, environment
        )["typical"]
        for k in range(runs)
    ]
    test_sets = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)
    test_sets["stress"] = stress_holdout(seed + 13000000, eval_shifts, tickets, urgent_pct, environment)
    external = external_shift_sets(seed + 14000000, eval_shifts, tickets, urgent_pct, environment) if cross_source else {}
    test_sets.update({key: item[0] for key, item in external.items()})
    target_policy = Policy(
        "custom", f"Reward (+{timely_bonus}/{overdue_bonus:+d})", timely_bonus, overdue_bonus
    )

    standings = []
    reference_totals = {sc: _evaluate_rule(Policy("priority", "Urgent first"), batch)
                        for sc, batch in test_sets.items()}

    def paired_interval(samples, baseline):
        # Resample learner seeds and common shifts separately, preserving matched policies.
        generator = np.random.default_rng(seed + 15000000)
        draws = []
        for _ in range(250):
            indices = generator.integers(samples.shape[1], size=samples.shape[1])
            learners = generator.integers(samples.shape[0], size=samples.shape[0])
            actual = samples[learners][:, indices, :].mean(axis=0)
            reference = baseline[indices]
            denom = max(1.0, float(reference[:, 2].sum()))
            draws.append(100 * (actual[:, 3].sum() - reference[:, 3].sum()) / denom)
        return np.quantile(draws, [0.025, 0.975]).round(3).tolist()
    # 1. Rule-based baselines (zero training cost)
    for key, name in (
        ("priority", "Urgent first (rule)"),
        ("fifo", "Oldest first (rule)"),
        ("edf", "Earliest deadline (rule)"),
        ("sjf", "Shortest job first (rule)"),
    ):
        rule = Policy(key, name)
        t0 = perf_counter()
        scenarios = {sc: summarize(_evaluate_rule(rule, test_sets[sc])) for sc in test_sets}
        standings.append(
            {
                "algorithm": key,
                "name": name,
                "kind": "rule_baseline",
                "train_seconds": 0.0,
                "evaluation_seconds": round(perf_counter() - t0, 3),
                "seeds": 1,
                "scenarios": scenarios,
                "learning_curve": [],
            }
        )

    # 2. Learned RL algorithms trained from scratch with independent seeds
    algo_specs = [
        ("q_learning", "Tabular Q-learning"),
        ("double_dqn", "Double DQN (MLP)"),
        ("ppo", "Independent PPO"),
        ("mappo", "Centralized-Critic MAPPO"),
    ]
    for algo_key, algo_name in algo_specs:
        if algo_key not in algorithms:
            continue
        t0 = perf_counter()
        models, curves = [], []
        for k in range(runs):
            if progress:
                progress(f"Training {algo_name}, seed {k + 1}/{runs}")
            learner_seed = seed + 10000000 + k
            if algo_key == "q_learning":
                curve = []
                model = train_q_learning(target_policy, train_batches[k], learner_seed, curve)
            else:
                model = train_policy(target_policy, train_batches[k], learner_seed, algorithm=algo_key)
                curve = model.learning_curve
            models.append(model)
            curves.append(curve)
        if checkpoints is not None:
            checkpoints[algo_key] = [m if algo_key == "q_learning" else m.to_dict() for m in models]
        elapsed = perf_counter() - t0
        scenarios = {}
        for sc in test_sets:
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
            if cross_source:
                mean_summary["urgent_gap_vs_priority_ci95"] = paired_interval(stacked, reference_totals[sc])
            scenarios[sc] = mean_summary
        curve = [
            {
                "shift": points[0]["shift"],
                "mean_reward": round(float(np.mean([p["mean_reward"] for p in points])), 3),
            }
            for points in zip(*curves)
        ]
        standings.append(
            {
                "algorithm": algo_key,
                "name": algo_name,
                "kind": "reinforcement_learning",
                "train_seconds": round(elapsed, 3),
                "seeds": runs,
                "scenarios": scenarios,
                "learning_curve": curve,
                "seed_curves": curves,
            }
        )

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
            "stress_seed": seed + 13000000,
            "stress_environment": test_sets["stress"][0].environment.model_dump(),
        },
        "standings": standings,
        "external_sources": {key: item[1] for key, item in external.items()},
        "interval_note": "Paired seed/shift bootstrap, conditional on sampled workload dates." if cross_source else None,
        "summary_note": (
            f"Under {training_shifts} training shifts × {runs} seeds, highest urgent resolution on burst workload was "
            f"{best_burst['name']} ({best_burst['scenarios']['burst']['resolved']:.1f}%). Simpler rules or tabular Q-learning "
            "should be retained whenever neural RL fails to show a consistent held-out advantage."
        ),
    }


def checkpoint_decision(data):
    """Restore inference weights from plain numeric JSON without executing serialized code."""
    from .double_dqn import encode_observation

    networks = data.get("networks", data.get("actors"))
    is_dqn = data["algorithm"] == "double_dqn"
    names = ("w1", "b1", "w2", "b2") if is_dqn else ("aw1", "ab1", "aw2", "ab2")
    weights = [[np.asarray(net[name], dtype=np.float32) for name in names] for net in networks]

    def decide(agent, routine, urgent, tick, free_at, slots, last_age):
        obs = encode_observation(routine, urgent, tick, free_at, agent, last_age, True, slots)
        w1, b1, w2, b2 = weights[agent]
        hidden = obs @ w1 + b1
        activation = np.maximum(0, hidden) if is_dqn else np.tanh(hidden)
        scores = activation @ w2 + b2
        return bool(scores[1] > scores[0])

    return decide
