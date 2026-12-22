"""Validation-only successive halving (Phase 1 baseline) and Phase 6 equal-budget challenger comparison."""

from random import Random
from itertools import product
from time import perf_counter
import numpy as np

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.workload import make_shifts, partitions, reschedule
from ..reinforcement_learning.q_learning import train as train_q
from .scenarios import HALVING_ROUNDS, StressScenario, apply_stress_scenario, candidate_windows
from ..evaluation.generalization import external_shift_sets


def find_rush(policy, learners, validation, seed: int):
    """Successive halving. Reward the challenger only for avoidable urgent backlog."""
    reference = Policy("priority", "Urgent first")
    length = len(validation[0].routine)
    schedules = [(start * length // 48, width) for start, width in candidate_windows()]
    gap = dict.fromkeys(schedules, 0)
    rounds = []
    offset = 0
    for end in HALVING_ROUNDS:
        for window in schedules:
            for i in range(offset, end):
                shift = reschedule(validation[i], *window, seed + i)
                priority_done = play(shift, reference, None)[0][3]
                for learner in learners:
                    gap[window] += priority_done - play(shift, policy, learner)[0][3]
        schedules.sort(key=lambda w: gap[w], reverse=True)
        rounds.append(
            [
                dict(
                    start=a,
                    width=b,
                    gap=round(gap[a, b] / (end * len(learners)), 4),
                    shifts=end,
                )
                for a, b in schedules
            ]
        )
        schedules = schedules[: (len(schedules) + 1) // 2]
        offset = end
    return rounds


def _score_scenario(policy, learner, shifts, scenario: StressScenario, seed_base: int) -> float:
    reference = Policy("priority", "Urgent first")
    total_gap = 0
    for i, s in enumerate(shifts):
        stressed = apply_stress_scenario(s, scenario, seed_base + i)
        pri_done = play(stressed, reference, None, trace=False)[0][3]
        pol_done = play(stressed, policy, learner, trace=False)[0][3]
        total_gap += pri_done - pol_done
    return total_gap / max(1, len(shifts))


def compare_challenger_methods(
    *,
    seed: int = 42,
    budget_evaluations: int = 180,
    eval_shifts: int = 40,
    tickets: int = 66,
    urgent_pct: int = 15,
    environment: Environment = Environment(),
    search_runs: int = 1,
    cross_source: bool = False,
) -> dict:
    """Compare Finite Grid, Random Search, and Adaptive Evolutionary Search under matched validation budgets."""
    if not 1 <= search_runs <= 5:
        raise ValueError("Search repetitions must be between one and five")
    if search_runs > 1:
        repeats = [
            compare_challenger_methods(seed=seed + index * 1000003, budget_evaluations=budget_evaluations,
                                       eval_shifts=eval_shifts, tickets=tickets, urgent_pct=urgent_pct,
                                       environment=environment, cross_source=cross_source)
            for index in range(search_runs)
        ]
        primary = repeats[0]
        for index, method in enumerate(primary["methods"]):
            trials = [item["methods"][index] for item in repeats]
            gaps = np.asarray([t["held_out_gap"] for t in trials])
            method["repeated_search"] = {
                "seeds": [r["seed"] for r in repeats], "mean_held_out_gap": round(float(gaps.mean()), 4),
                "range": [round(float(gaps.min()), 4), round(float(gaps.max()), 4)],
                "trials": [{"selected": t["best_scenario"], "held_out_gap": t["held_out_gap"],
                            "external_gaps": t.get("external_gaps", {})} for t in trials],
            }
        primary["search_runs"] = search_runs
        return primary
    train_days, val_days, test_days = partitions()
    tr = make_shifts(train_days, Random(seed), 200, tickets, urgent_pct, environment)["typical"]
    test_pool = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)[
        "typical"
    ]

    deadline = Policy("deadline", "Deadline bonus", 4, 0)
    learner = train_q(deadline, tr, seed + 10000000)
    external = external_shift_sets(seed + 14000000, eval_shifts, tickets, urgent_pct, environment) if cross_source else {}

    if not 36 <= budget_evaluations <= 600:
        raise ValueError("Search budget must be between 36 and 600")
    length = environment.shift_minutes // 10
    duration = environment.urgent_minutes // 10
    candidates = [
        StressScenario(start, width, volume, service, absence, cap)
        for start, width, volume, service, absence, cap in product(
            range(0, length - 5, 2),
            (3, 6),
            (1.0, 1.3),
            sorted({duration, min(6, duration + 1)}),
            (False, True) if environment.num_agents > 1 and not environment.perturbation else (False,),
            (None, 1) if environment.num_agents > 1 and environment.max_concurrent_urgent != 1 else (None,),
        )
    ]
    results = []
    # Each comparison uses twelve candidates. Remainder evaluations further
    # validate the winner on fresh shifts, with no duplicate scoring.
    size = 12
    shifts_per_candidate, remainder = divmod(budget_evaluations, size)
    val_pool = make_shifts(
        val_days, Random(seed + 8000000), shifts_per_candidate + remainder, tickets, urgent_pct, environment
    )["typical"]
    for method, name in (
        ("grid_search", "Finite Grid Baseline"),
        ("random_search", "Random Search Baseline"),
        ("adaptive_evolutionary", "Adaptive Evolutionary Search"),
    ):
        start_time = perf_counter()
        search_rng = Random(seed + 3001)
        sample = search_rng.sample(candidates, size)
        if method == "grid_search":
            sample = [candidates[round(i * (len(candidates) - 1) / (size - 1))] for i in range(size)]
        scored = {}
        for index, scenario in enumerate(sample):
            if method == "adaptive_evolutionary" and index >= size // 2:
                elite = max(scored, key=scored.get)
                neighbors = [
                    other
                    for other in candidates
                    if other not in scored
                    and sum(a != b for a, b in zip(vars(elite).values(), vars(other).values())) == 1
                ]
                scenario = search_rng.choice(neighbors or [c for c in candidates if c not in scored])
            scored[scenario] = _score_scenario(
                deadline, learner, val_pool[:shifts_per_candidate], scenario, seed + 11000000
            )
        best = max(scored, key=scored.get)
        score = scored[best]
        if remainder:
            extra = _score_scenario(
                deadline,
                learner,
                val_pool[shifts_per_candidate:],
                best,
                seed + 11000000 + shifts_per_candidate,
            )
            score = (score * shifts_per_candidate + extra * remainder) / (shifts_per_candidate + remainder)
        test = _score_scenario(deadline, learner, test_pool, best, seed + 12000000)
        results.append(
            dict(
                method=method,
                name=name,
                validation_budget=len(scored) * shifts_per_candidate + remainder,
                best_scenario=best.to_dict(),
                validation_gap=round(score, 4),
                held_out_gap=round(test, 4),
                runtime_seconds=round(perf_counter() - start_time, 3),
            )
        )
        if cross_source:
            results[-1]["external_gaps"] = {
                source: round(_score_scenario(deadline, learner, shifts, best, seed + 12000000), 4)
                for source, (shifts, _) in external.items()
            }
    return dict(
        seed=seed,
        eval_shifts=eval_shifts,
        methods=results,
        search_runs=1,
        external_sources={key: item[1] for key, item in external.items()},
        note="Each method uses the same number of paired validation shifts. Held-out gap is excess urgent backlog per shift.",
    )
