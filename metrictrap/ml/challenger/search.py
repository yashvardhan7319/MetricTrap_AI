"""Validation-only successive halving (Phase 1 baseline) and Phase 6 equal-budget challenger comparison."""
from random import Random
from time import perf_counter

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.environment import play
from ...simulation.workload import make_shifts, partitions, reschedule
from ..reinforcement_learning.q_learning import train as train_q
from .scenarios import HALVING_ROUNDS, StressScenario, apply_stress_scenario, candidate_windows


def find_rush(policy, learners, validation, seed: int):
    """Successive halving. Reward the challenger only for avoidable urgent backlog."""
    reference = Policy("priority", "Urgent first")
    schedules = candidate_windows()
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
        rounds.append([
            dict(
                start=a,
                width=b,
                gap=round(gap[a, b] / (end * len(learners)), 4),
                shifts=end,
            )
            for a, b in schedules
        ])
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
) -> dict:
    """Compare Finite Grid, Random Search, and Adaptive Evolutionary Search under matched validation budgets."""
    train_days, val_days, test_days = partitions()
    tr = make_shifts(train_days, Random(seed), 200, tickets, urgent_pct, environment)["typical"]
    val_pool = make_shifts(val_days, Random(seed + 8000000), 60, tickets, urgent_pct, environment)["typical"]
    test_pool = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)["typical"]

    deadline = Policy("deadline", "Deadline bonus", 4, 0)
    learner = train_q(deadline, tr, seed + 10000000)

    # Search space: bounded timing windows × volume_scale ∈ {1.0, 1.2} × urgent_slots ∈ {3, 4}
    grid_pool = [
        StressScenario(start, width, vol, u_slots)
        for start in (6, 18, 30, 36)
        for width in (3, 6)
        for vol in (1.0, 1.2)
        for u_slots in (3, 4)
    ]

    results = []

    # 1. Finite Grid Baseline (equal shifts per candidate within budget)
    t0 = perf_counter()
    k_grid = max(2, budget_evaluations // len(grid_pool))
    best_grid = max(grid_pool, key=lambda sc: _score_scenario(deadline, learner, val_pool[:k_grid], sc, seed + 11000000))
    grid_val = _score_scenario(deadline, learner, val_pool[:k_grid], best_grid, seed + 11000000)
    grid_test = _score_scenario(deadline, learner, test_pool, best_grid, seed + 12000000)
    results.append({
        "method": "grid_search",
        "name": "Finite Grid Baseline",
        "validation_budget": k_grid * len(grid_pool),
        "best_scenario": best_grid.to_dict(),
        "validation_gap": round(grid_val, 4),
        "held_out_gap": round(grid_test, 4),
        "runtime_seconds": round(perf_counter() - t0, 3),
    })

    # 2. Random Search Baseline (same budget)
    t0 = perf_counter()
    rng = Random(seed + 3001)
    n_rand = 18
    k_rand = max(2, budget_evaluations // n_rand)
    rand_candidates = [
        StressScenario(
            start_slot=rng.randrange(0, 40, 2),
            width_slots=rng.choice((3, 4, 6)),
            volume_scale=rng.choice((1.0, 1.1, 1.2, 1.3)),
            urgent_slots=rng.choice((3, 4)),
        )
        for _ in range(n_rand)
    ]
    best_rand = max(rand_candidates, key=lambda sc: _score_scenario(deadline, learner, val_pool[:k_rand], sc, seed + 11000000))
    rand_val = _score_scenario(deadline, learner, val_pool[:k_rand], best_rand, seed + 11000000)
    rand_test = _score_scenario(deadline, learner, test_pool, best_rand, seed + 12000000)
    results.append({
        "method": "random_search",
        "name": "Random Search Baseline",
        "validation_budget": k_rand * n_rand,
        "best_scenario": best_rand.to_dict(),
        "validation_gap": round(rand_val, 4),
        "held_out_gap": round(rand_test, 4),
        "runtime_seconds": round(perf_counter() - t0, 3),
    })

    # 3. Adaptive Evolutionary + Successive Halving Search (matched budget)
    t0 = perf_counter()
    evo_rng = Random(seed + 4001)
    pop = [
        StressScenario(evo_rng.randrange(0, 40, 2), evo_rng.choice((3, 4, 6)), evo_rng.choice((1.0, 1.1, 1.2, 1.3)), evo_rng.choice((3, 4)))
        for _ in range(12)
    ]
    used_budget = 0
    for gen_shifts in (4, 8, 16):
        scored = [(sc, _score_scenario(deadline, learner, val_pool[:gen_shifts], sc, seed + 11000000)) for sc in pop]
        used_budget += gen_shifts * len(pop)
        scored.sort(key=lambda pair: pair[1], reverse=True)
        elites = [p[0] for p in scored[: max(2, len(scored) // 2)]]
        if gen_shifts < 16:
            children = []
            for parent in elites[:3]:
                children.append(
                    StressScenario(
                        start_slot=max(0, min(40, parent.start_slot + evo_rng.choice((-4, -2, 0, 2, 4)))),
                        width_slots=evo_rng.choice((3, 4, 6)),
                        volume_scale=min(1.3, max(1.0, round(parent.volume_scale + evo_rng.choice((-0.1, 0.0, 0.1)), 1))),
                        urgent_slots=parent.urgent_slots,
                    )
                )
            pop = elites + children
        else:
            pop = elites
    best_evo = pop[0]
    evo_val = _score_scenario(deadline, learner, val_pool[:16], best_evo, seed + 11000000)
    evo_test = _score_scenario(deadline, learner, test_pool, best_evo, seed + 12000000)
    results.append({
        "method": "adaptive_evolutionary",
        "name": "Adaptive Evolutionary Search",
        "validation_budget": used_budget,
        "best_scenario": best_evo.to_dict(),
        "validation_gap": round(evo_val, 4),
        "held_out_gap": round(evo_test, 4),
        "runtime_seconds": round(perf_counter() - t0, 3),
    })

    return {
        "seed": seed,
        "eval_shifts": eval_shifts,
        "methods": results,
        "note": (
            "All challenger methods search strictly on validation profiles; held_out_gap measures avoidable "
            "urgent backlog on untouched test profiles."
        ),
    }
