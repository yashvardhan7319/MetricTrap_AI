"""Multi-workload objective evaluation and exact Pareto frontier filtering."""
import numpy as np

from ...simulation.environment import play
from ...simulation.task import SCENARIOS
from ..evaluation.metrics import summarize


def measure_repair(policy, learners, shifts) -> dict:
    scores = []
    for name in SCENARIOS:
        totals = [play(s, policy, model)[0] for model in learners for s in shifts[name]]
        scores.append(summarize(np.array(totals)))
    return dict(
        bonus=policy.overdue,
        key=policy.key,
        worst=min(s["resolved"] for s in scores),
        routine=max(s["routine"] for s in scores),
    )


def evaluate_multi_objective(policy, learners, shifts_by_scenario: dict) -> dict:
    per_scenario = {}
    for name, shift_list in shifts_by_scenario.items():
        totals = [play(s, policy, model, trace=False)[0] for model in learners for s in shift_list]
        per_scenario[name] = summarize(np.asarray(totals))
    vals = list(per_scenario.values())
    return {
        "key": policy.key,
        "timely_bonus": policy.timely,
        "overdue_bonus": policy.overdue,
        "worst_urgent_resolved": round(min(v["resolved"] for v in vals), 3),
        "mean_urgent_resolved": round(float(np.mean([v["resolved"] for v in vals])), 3),
        "mean_timely_pct": round(float(np.mean([v["timely"] for v in vals])), 3),
        "max_routine_backlog": round(max(v["routine"] for v in vals), 3),
        "mean_closed": round(float(np.mean([v["closed"] for v in vals])), 3),
    }


def pareto_frontier(candidates: list[dict]) -> list[dict]:
    """Return non-dominated candidates maximizing (worst_urgent_resolved, mean_timely_pct, mean_closed) and minimizing max_routine_backlog."""
    frontier = []
    for a in candidates:
        dominated = False
        for b in candidates:
            if b is a:
                continue
            ge_all = (
                b["worst_urgent_resolved"] >= a["worst_urgent_resolved"]
                and b["mean_timely_pct"] >= a["mean_timely_pct"]
                and b["mean_closed"] >= a["mean_closed"]
                and b["max_routine_backlog"] <= a["max_routine_backlog"]
            )
            gt_any = (
                b["worst_urgent_resolved"] > a["worst_urgent_resolved"]
                or b["mean_timely_pct"] > a["mean_timely_pct"]
                or b["mean_closed"] > a["mean_closed"]
                or b["max_routine_backlog"] < a["max_routine_backlog"]
            )
            if ge_all and gt_any:
                dominated = True
                break
        if not dominated:
            frontier.append(a)
    return sorted(frontier, key=lambda c: c["worst_urgent_resolved"], reverse=True)
