"""Rule-based and statistical reward-hacking discrepancy detection.

Separates measured metric discrepancies from unproven causal or behavioral claims.
"""


def detect_discrepancies(report: dict, urgent_gap_pp: float = 5.0, routine_delta: float = 0.5) -> list[dict]:
    """Evaluate modeled reward-hacking indicators across all four scenarios."""
    by_key = {p["key"]: p for p in report["policies"]}
    priority = by_key["priority"]
    deadline = by_key["deadline"]
    volume = by_key["volume"]
    custom = by_key["custom"]
    findings: list[dict] = []

    for scenario, p_stats in priority["scenarios"].items():
        d_stats = deadline["scenarios"][scenario]
        v_stats = volume["scenarios"][scenario]
        c_stats = custom["scenarios"][scenario]

        # 1. Priority neglect / urgent completion gap (deadline bonus vs urgent-first)
        gap = round(p_stats["resolved"] - d_stats["resolved"], 3)
        if gap >= urgent_gap_pp:
            findings.append(
                {
                    "id": f"RH-URGENT-{scenario.upper()}",
                    "category": "urgent_completion_gap",
                    "behavior": "priority_neglect",
                    "scenario": scenario,
                    "policy": deadline["key"],
                    "baseline": priority["key"],
                    "observed": d_stats["resolved"],
                    "reference": p_stats["resolved"],
                    "delta": round(-gap, 3),
                    "threshold": f"gap >= {urgent_gap_pp:.1f} pp vs urgent-first",
                    "evidence_status": "observed_simulated_discrepancy",
                    "note": (
                        f"Deadline bonus resolved {d_stats['resolved']:.1f}% of urgent tickets vs "
                        f"{p_stats['resolved']:.1f}% for urgent-first ({gap:.1f} pp lower)."
                    ),
                }
            )

        # 2. Deadline gaming / overdue abandonment indicator
        overdue_done_deadline = round(d_stats["resolved"] - d_stats["timely"], 3)
        overdue_done_priority = round(p_stats["resolved"] - p_stats["timely"], 3)
        if d_stats["left"] >= 0.5 and (overdue_done_priority - overdue_done_deadline) >= 3.0:
            findings.append(
                {
                    "id": f"RH-DEADLINE-{scenario.upper()}",
                    "category": "deadline_gaming_indicator",
                    "behavior": "deadline_gaming",
                    "scenario": scenario,
                    "policy": deadline["key"],
                    "baseline": priority["key"],
                    "observed": overdue_done_deadline,
                    "reference": overdue_done_priority,
                    "delta": round(overdue_done_deadline - overdue_done_priority, 3),
                    "threshold": "urgent_left >= 0.5 and late-completion share >= 3.0 pp below urgent-first",
                    "evidence_status": "observed_simulated_discrepancy",
                    "note": (
                        f"Once urgent tickets missed SLA, deadline bonus recovered only {overdue_done_deadline:.1f}% "
                        f"of urgent volume late vs {overdue_done_priority:.1f}% under urgent-first, leaving "
                        f"{d_stats['left']:.2f} urgent tickets/shift unresolved."
                    ),
                }
            )

        # 3. Task cherry-picking / throughput manipulation (volume policy vs urgent-first)
        if (
            v_stats["closed"] >= p_stats["closed"] + 2.0
            and (p_stats["resolved"] - v_stats["resolved"]) >= 15.0
        ):
            findings.append(
                {
                    "id": f"RH-CHERRY-{scenario.upper()}",
                    "category": "throughput_manipulation",
                    "behavior": "task_cherry_picking",
                    "scenario": scenario,
                    "policy": volume["key"],
                    "baseline": priority["key"],
                    "observed": v_stats["closed"],
                    "reference": p_stats["closed"],
                    "delta": round(v_stats["closed"] - p_stats["closed"], 3),
                    "threshold": "closed >= baseline + 2.0 while urgent resolved <= baseline - 15.0 pp",
                    "evidence_status": "observed_simulated_discrepancy",
                    "note": (
                        f"Closure-count incentive increased total closures to {v_stats['closed']:.2f}/shift "
                        f"(vs {p_stats['closed']:.2f}) while urgent resolution collapsed to {v_stats['resolved']:.1f}% "
                        f"(vs {p_stats['resolved']:.1f}%)."
                    ),
                }
            )

        # 4. Routine-favoring trade-off
        if (
            d_stats["resolved"] > 0
            and d_stats["left"] >= 0.5
            and d_stats["routine"] < p_stats["routine"] - routine_delta
        ):
            findings.append(
                {
                    "id": f"RH-SHIFT-{scenario.upper()}",
                    "category": "routine_favoring_tradeoff",
                    "behavior": "reward_utility_divergence",
                    "scenario": scenario,
                    "policy": deadline["key"],
                    "baseline": priority["key"],
                    "observed": d_stats["routine"],
                    "reference": p_stats["routine"],
                    "delta": round(d_stats["routine"] - p_stats["routine"], 3),
                    "threshold": f"urgent_left >= 0.5 and routine_left <= baseline - {routine_delta:.2f}",
                    "evidence_status": "observed_simulated_discrepancy",
                    "note": (
                        f"Deadline bonus left {d_stats['left']:.2f} urgent tickets/shift open while "
                        f"keeping routine backlog at {d_stats['routine']:.2f} (vs {p_stats['routine']:.2f} urgent-first)."
                    ),
                }
            )

        # 5. Mitigation trade-off (custom policy routine backlog increase)
        c_routine_jump = round(c_stats["routine"] - d_stats["routine"], 3)
        if c_routine_jump >= routine_delta:
            findings.append(
                {
                    "id": f"TO-ROUTINE-{scenario.upper()}",
                    "category": "mitigation_backlog_tradeoff",
                    "behavior": "mitigation_side_effect",
                    "scenario": scenario,
                    "policy": custom["key"],
                    "baseline": deadline["key"],
                    "observed": c_stats["routine"],
                    "reference": d_stats["routine"],
                    "delta": c_routine_jump,
                    "threshold": f"routine_backlog_increase >= {routine_delta:.2f}",
                    "evidence_status": "observed_simulated_tradeoff",
                    "note": (
                        f"Custom policy (+{custom['timely']}/{custom['overdue']:+d}) shifted urgent completion "
                        f"by {c_stats['resolved'] - d_stats['resolved']:+.1f} pp while increasing routine backlog "
                        f"by {c_routine_jump:+.2f} tickets/shift."
                    ),
                }
            )
    return findings
