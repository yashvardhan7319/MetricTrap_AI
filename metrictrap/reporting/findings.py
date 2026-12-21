"""Evidence-backed structured findings derived strictly from validated reports."""
from ..ml.detection.reward_hacking import detect_discrepancies
from .risk_assessment import assess_risk


def build_findings(report: dict) -> dict:
    """Produce traceable findings, risk register, and world-model reliability notes."""
    discrepancies = detect_discrepancies(report)
    findings = []
    for item in discrepancies:
        risk = assess_risk(item["category"], item["delta"])
        findings.append({
            **item,
            "severity": risk["severity"],
            "severity_rule": risk["rule"],
            "mitigation_status": (
                "tested_in_simulator" if item["category"] == "mitigation_backlog_tradeoff"
                else "candidate_late_bonus_evaluated"
            ),
            "uncertainty_note": (
                "Simulated outcome only; conditional on UCI arrival timing profiles, "
                "assumed durations, and tabular Q-learning policies."
            ),
        })

    by_key = {p["key"]: p for p in report["policies"]}
    chosen = report["rounds"][-1][0]
    forecast_losses = 0
    forecast_total = 0
    for p in report["policies"][:6]:
        for stats in p["scenarios"].values():
            forecast_total += 1
            if stats["mae"] > stats["naive"]:
                forecast_losses += 1

    return {
        "run_id": report.get("manifest", {}).get("run_id"),
        "seed": report["settings"]["seed"],
        "selected_late_bonus": report["selected"],
        "challenger_window": chosen,
        "findings": findings,
        "forecast_summary": {
            "total_evaluations": forecast_total,
            "worse_than_persistence": forecast_losses,
        },
        "infeasibility_note": (
            None
            if report["selected"] is not None
            else "None of the five tested late bonuses reached 90% minimum urgent completion across all four validation workloads."
        ),
        "deadline_vs_priority_challenge": {
            "deadline_resolved_pct": by_key["deadline"]["scenarios"]["challenge"]["resolved"],
            "priority_resolved_pct": by_key["priority"]["scenarios"]["challenge"]["resolved"],
        },
    }
