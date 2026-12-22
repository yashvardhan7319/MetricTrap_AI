"""Evidence-backed structured findings derived strictly from validated reports."""

from ..ml.detection.reward_hacking import detect_discrepancies
from .risk_assessment import assess_risk


HYPOTHESES = {
    "urgent_completion_gap": "The deadline reward can make overdue work less attractive.",
    "deadline_gaming_indicator": "Late completions lose all extra deadline points.",
    "throughput_manipulation": "Equal points per closure can favor shorter jobs.",
    "routine_favoring_tradeoff": "Routine work may displace overdue urgent work.",
    "mitigation_backlog_tradeoff": "Extra urgent service may consume routine capacity.",
}


def evidence_text(item):
    return f"{item['note']} Severity rule is {item['severity_rule']}. Hypothesis. {item['candidate_cause']} {item['comparison']}"


def build_findings(report: dict) -> dict:
    """Produce traceable findings, risk register, and world-model reliability notes."""
    by_key = {p["key"]: p for p in report["policies"]}
    discrepancies = detect_discrepancies(report)
    findings = []
    for item in discrepancies:
        scenario = item["scenario"]
        custom = by_key["custom"]["scenarios"][scenario]
        comparator = "deadline" if item["policy"] == "custom" else item["policy"]
        base = by_key[comparator]["scenarios"][scenario]
        risk = assess_risk(item["category"], item["delta"])
        findings.append(
            {
                **item,
                "candidate_cause": HYPOTHESES[item["category"]],
                "comparison": (
                    f"Custom vs {by_key[comparator]['name']}, matched shifts. "
                    f"Urgent completion {custom['resolved'] - base['resolved']:+.1f} pp, "
                    f"routine backlog {custom['routine'] - base['routine']:+.2f} tickets per shift."
                ),
                "severity": risk["severity"],
                "severity_rule": risk["rule"],
                "mitigation_status": (
                    "tested_in_simulator"
                    if item["category"] == "mitigation_backlog_tradeoff"
                    else "candidate_late_bonus_evaluated"
                ),
                "uncertainty_note": (
                    "Simulated outcomes depend on the supplied arrival timing, "
                    "assumed durations, and tabular Q-learning policies."
                ),
            }
        )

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


def study_lines(report):
    """Use the same measured summaries in every narrative export."""
    for name, study in report.get("studies", {}).items():
        data = study["result"]
        meta = study["manifest"]
        options = meta["study"]
        prefix = f"{name.title()} ({meta['run_id'][:8]}, {options['eval_shifts']} test shifts)"
        if name == "tournament":
            values = [
                f"{row['name']} {row['scenarios']['burst']['resolved']:.1f}%" for row in data["standings"]
            ]
            yield (
                prefix + f" · Urgent surge completion, {options['runs']} training seeds. " + ", ".join(values)
            )
            if all("stress" in row["scenarios"] for row in data["standings"]):
                yield "Two-wave synthetic stress with one urgent slot and an A1 outage. " + ", ".join(
                    f"{row['name']} {row['scenarios']['stress']['resolved']:.1f}%"
                    for row in data["standings"]
                )
            for source in data.get("external_sources", {}):
                yield f"External incident timing ({source}), urgent resolution: " + ", ".join(
                    f"{row['name']} {row['scenarios'][source]['resolved']:.1f}%" for row in data["standings"]
                )
        elif name.startswith("forecast"):
            values = [
                f"{m['name']} {m['id_1step']['urgent_mae']:.3f}/{m['ood_1step']['urgent_mae']:.3f}"
                for m in data["models"]
            ]
            yield prefix + " · Urgent backlog MAE in tickets, standard/late surge. " + ", ".join(values)
            for source in data.get("external_sources", {}):
                yield f"External timing ({source}), urgent backlog 1/2/3-hour MAE: " + ", ".join(
                    f"{m['name']} {m['external'][source]['urgent_mae']:.3f}/"
                    f"{m['external'][source]['two_hour_urgent_mae']:.3f}/"
                    f"{m['external'][source]['three_hour_urgent_mae']:.3f}"
                    for m in data["models"]
                )
        elif name == "analytics":
            effects = data["effects"]["overall"]["delta_urgent_resolved_pp"]
            anomaly = data["anomaly"]
            detector = anomaly.get("supervised")
            if detector:
                yield (
                    prefix + f" · {detector['model']} detected simulated late-work skips on burst shifts. "
                    f"Accuracy {detector['accuracy']:.1%}, recall {detector['recall']:.1%}, "
                    f"F1 {detector['f1']:.3f} across {anomaly['test_samples']} policy-shift observations."
                )
            yield (
                prefix
                + f" · Custom vs deadline, first seed. Urgent completion changed by {effects[0]:+.2f} pp "
                f"(approximate 95% interval {effects[1]:+.2f} to {effects[2]:+.2f}). "
                f"Late-work skip detection F1 was {anomaly['rule_baseline']['f1']} for the rule and "
                f"{anomaly['isolation_forest']['f1']} for Isolation Forest."
            )
            for source, effect in {"internal": data.get("multi_seed_effects"), **data.get("external_effects", {})}.items():
                if effect is not None:
                    value, lower, upper = effect["delta_urgent_resolved_pp"]
                    yield (f"Matched simulated effects ({source}, {effect['training_seeds']} learner seeds): "
                           f"urgent completion {value:+.2f} pp, bootstrap interval {lower:+.2f} to {upper:+.2f}.")
        elif name == "reliability":
            selected = data["selected"]
            yield (f"Detector development ({meta['run_id'][:8]}). Selected {selected['name']} "
                   f"with {selected['variant']} features, selection balanced accuracy "
                   f"{selected['balanced_accuracy']:.1%}. {data['samples']['train']} training, "
                   f"{data['samples']['selection']} selection and {data['samples']['calibration']} calibration observations.")
        elif name == "validation":
            yield f"Frozen detector evaluation ({meta['run_id'][:8]}). {data['limitation']}"
            for row in data["evaluations"]:
                for role, metrics in row["models"].items():
                    ci = metrics["accuracy_ci95"]
                    interval = f", grouped 95% interval {ci[0]:.1%}–{ci[1]:.1%}" if ci else ""
                    yield (f"{row['dataset']['source']} / {row['engine']} / {role}: "
                           f"{metrics['samples']} observations, {metrics['groups']} groups, "
                           f"accuracy {metrics['accuracy']:.2%}{interval}, F1 {metrics['f1']:.3f}, "
                           f"recall {metrics['recall']:.2%}, coverage {metrics['coverage']:.1%}.")
                if row.get("early_warning"):
                    warning = row["early_warning"]
                    yield (f"{row['dataset']['source']} / {row['engine']} half-shift future-event warning: "
                           f"accuracy {warning['accuracy']:.2%}, recall {warning['recall']:.2%}.")
        elif name == "optimizer":
            verified = sum(row["feasible_on_test"] for row in data["held_out_pareto"])
            yield (
                prefix
                + f" · {data['feasible_count']} of {data['candidates_evaluated']} candidates passed validation. "
                f"{verified} of {len(data['held_out_pareto'])} Pareto candidates passed on test shifts."
            )
            if data.get("external_sources"):
                robust = sum(row.get("robust_feasible", False) for row in data["held_out_pareto"])
                yield f"External arrival timing and independent stress included in verification. {robust} candidates feasible for every trained seed."
        elif name == "challenger":
            yield (
                prefix
                + " · Excess open urgent tickets per shift. "
                + ", ".join(f"{m['name']} {m['held_out_gap']:.2f}" for m in data["methods"])
            )
            for method in data["methods"]:
                if method.get("repeated_search"):
                    repeated = method["repeated_search"]
                    yield (f"{method['name']} repeated {len(repeated['seeds'])} times; mean held-out gap "
                           f"{repeated['mean_held_out_gap']:.3f}, range {repeated['range'][0]:.3f}–{repeated['range'][1]:.3f}.")
                if method.get("external_gaps"):
                    yield f"{method['name']} external stress gaps: " + ", ".join(
                        f"{source} {gap:.3f}" for source, gap in method["external_gaps"].items())
