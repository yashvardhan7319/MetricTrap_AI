"""Single-objective late-bonus selector (Phase 1) and multi-objective Pareto optimizer (Phase 6)."""
from random import Random
from time import perf_counter

from ...config import Environment
from ...simulation.agent import Policy
from ...simulation.workload import make_shifts, partitions
from ..challenger.stress_testing import apply_challenge
from ..reinforcement_learning.q_learning import train as train_q
from .constraints import MIN_URGENT_RESOLVED_PCT, ConstraintSet
from .objectives import evaluate_multi_objective, pareto_frontier


def select_late_bonus(trials: list[dict], target_pct: float = MIN_URGENT_RESOLVED_PCT) -> str | None:
    return next((t["key"] for t in trials if t["worst"] >= target_pct), None)


def multi_objective_optimize(
    *,
    seed: int = 42,
    min_urgent_resolved_pct: float = 90.0,
    max_routine_backlog: float = 3.0,
    min_timely_pct: float = 50.0,
    training_shifts: int = 250,
    eval_shifts: int = 50,
    tickets: int = 66,
    urgent_pct: int = 15,
    environment: Environment = Environment(),
) -> dict:
    """Search candidate (timely, overdue) bonuses on validation data, compute Pareto set, verify on held-out test."""
    t0 = perf_counter()
    train_days, val_days, test_days = partitions()
    tr_shifts = make_shifts(train_days, Random(seed), training_shifts, tickets, urgent_pct, environment)["typical"]
    val_sets = make_shifts(val_days, Random(seed + 8000000), eval_shifts, tickets, urgent_pct, environment)
    test_sets = make_shifts(test_days, Random(seed + 9000000), eval_shifts, tickets, urgent_pct, environment)
    chosen_win = {"start": 36, "width": 3}
    val_sets["challenge"] = apply_challenge(val_sets["typical"], chosen_win, seed + 11000000)
    test_sets["challenge"] = apply_challenge(test_sets["typical"], chosen_win, seed + 12000000)

    constraints = ConstraintSet(
        min_urgent_resolved_pct=min_urgent_resolved_pct,
        max_routine_backlog=max_routine_backlog,
        min_timely_pct=min_timely_pct,
    )

    candidate_pairs = [(0, 0), (2, 0), (2, 1), (4, 0), (4, 1), (4, 2), (4, 3), (4, 4), (6, 2), (6, 4)]
    val_candidates = []
    trained_map = {}
    for timely_b, overdue_b in candidate_pairs:
        p = Policy(f"opt_{timely_b}_{overdue_b}", f"+{timely_b}/+{overdue_b}", timely_b, overdue_b)
        learner = train_q(p, tr_shifts, seed + 10000000)
        trained_map[p.key] = (p, [learner])
        row = evaluate_multi_objective(p, [learner], val_sets)
        row["feasible"] = constraints.is_feasible(row)
        val_candidates.append(row)

    pareto = pareto_frontier(val_candidates)
    feasible = [c for c in val_candidates if c["feasible"]]
    recommended = max(feasible, key=lambda c: c["worst_urgent_resolved"]) if feasible else None

    # Held-out test verification for Pareto candidates only (no test leakage during selection!)
    held_out = []
    for item in pareto:
        p, learners = trained_map[item["key"]]
        test_row = evaluate_multi_objective(p, learners, test_sets)
        test_row["feasible_on_test"] = constraints.is_feasible(test_row)
        held_out.append(test_row)

    return {
        "seed": seed,
        "constraints": {
            "min_urgent_resolved_pct": min_urgent_resolved_pct,
            "max_routine_backlog": max_routine_backlog,
            "min_timely_pct": min_timely_pct,
        },
        "candidates_evaluated": len(val_candidates),
        "validation_candidates": val_candidates,
        "pareto_frontier": pareto,
        "held_out_pareto": held_out,
        "feasible_count": len(feasible),
        "recommended": recommended,
        "infeasibility_note": (
            None
            if recommended is not None
            else (
                f"No candidate bonus pair satisfied all constraints on validation workloads "
                f"(best worst-case urgent resolved: {max(c['worst_urgent_resolved'] for c in val_candidates):.2f}%)."
            )
        ),
        "runtime_seconds": round(perf_counter() - t0, 3),
    }
