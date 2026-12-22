"""Multi-sheet Excel (.xlsx) workbook exporter via openpyxl preserving exact numeric fidelity."""

import io

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from ..simulation.task import clock_label
from .findings import build_findings, study_lines

HEADER_FILL = PatternFill(start_color="16243D", end_color="16243D", fill_type="solid")
HEADER_FONT = Font(color="FFFFFF", bold=True, size=10)


def _style_header(ws) -> None:
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
    for col in ws.columns:
        max_len = max((len(str(c.value or "")) for c in col), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(48, max(12, max_len + 3))


def render_xlsx(report: dict, run_label: str | None = None) -> bytes:
    wb = Workbook()
    s = report["settings"]
    d = report["dataset"]
    env = (
        report.get("manifest", {})
        .get("configuration", {})
        .get("environment", {"urgent_minutes": 30, "deadline_minutes": 60})
    )
    run_id = report.get("manifest", {}).get("run_id", "reference-saved")
    custom = bool(env.get("arrival_counts"))
    source = (
        "Custom CSV timing (one profile, independent simulated draws)"
        if custom
        else "UCI 498 (DOI 10.24432/C57S4H, CC BY 4.0)"
    )
    structured = build_findings(report)

    # Sheet 1: Summary
    ws1 = wb.active
    ws1.title = "Summary"
    ws1.append(["MetricTrap Field", "Value"])
    ws1.append(["Experiment Label", run_label or str(run_id)])
    ws1["B2"].data_type = "s"
    ws1.append(["Agents", env.get("num_agents", 2)])
    ws1.append(["Shift minutes", env.get("shift_minutes", 480)])
    ws1.append(["Routine service minutes", env.get("routine_minutes", 10)])
    ws1.append(["Run ID", str(run_id)])
    ws1.append(["Seed", s["seed"]])
    ws1.append(["Training Shifts x Seeds", f"{s['training']} x {s['runs']}"])
    ws1.append(["Evaluation Shifts / Workload", s["evaluation"]])
    ws1.append(["Tickets / Shift", s["tickets"]])
    ws1.append(["Urgent Share (%)", s["urgent_pct"]])
    ws1.append(
        [
            "Urgent Minutes / SLA Minutes",
            f"{env.get('urgent_minutes', 30)} / {env.get('deadline_minutes', 60)}",
        ]
    )
    ws1.append(["Selected Late Bonus (>=90%)", structured["selected_late_bonus"] or "INFEASIBLE"])
    ws1.append(["Dataset Source", source])
    ws1.append(
        ["Eligible Days (Train/Val/Test)", "Custom profile" if custom else " / ".join(map(str, d["split"]))]
    )
    _style_header(ws1)

    # Sheet 2: Policy_Scenarios
    ws2 = wb.create_sheet("Policy_Scenarios")
    ws2.append(
        [
            "policy_key",
            "policy_name",
            "timely_bonus",
            "overdue_bonus",
            "scenario",
            "closed",
            "timely_pct",
            "resolved_pct",
            "urgent_left",
            "routine_left",
            "ridge_mae",
            "persistence_mae",
            "delta_closed",
            "ci_low",
            "ci_high",
        ]
    )
    for p in report["policies"]:
        for sc, m in p["scenarios"].items():
            ws2.append(
                [
                    p["key"],
                    p["name"],
                    p["timely"],
                    p["overdue"],
                    sc,
                    m["closed"],
                    m["timely"],
                    m["resolved"],
                    m["left"],
                    m["routine"],
                    m["mae"],
                    m["naive"],
                    m["paired"][0],
                    m["paired"][1],
                    m["paired"][2],
                ]
            )
    _style_header(ws2)

    # Sheet 3: Validation_Search
    ws3 = wb.create_sheet("Validation_Search")
    ws3.append(["policy_key", "late_bonus", "worst_resolved_pct", "max_routine_backlog", "selected"])
    for t in report["validation"]:
        ws3.append([t["key"], t["bonus"], t["worst"], t["routine"], t["key"] == report["selected"]])
    _style_header(ws3)

    # Sheet 4: Challenger_Rounds
    ws4 = wb.create_sheet("Challenger_Rounds")
    ws4.append(["round", "window", "start_slot", "width_slots", "shifts_tested", "extra_urgent_left_gap"])
    for r_idx, rnd in enumerate(report["rounds"], start=1):
        for cand in rnd:
            win = f"{clock_label(cand['start'])}-{clock_label(cand['start'] + cand['width'])}"
            ws4.append([r_idx, win, cand["start"], cand["width"], cand["shifts"], cand["gap"]])
    _style_header(ws4)

    # Sheet 5: Findings_Risks
    ws5 = wb.create_sheet("Findings_Risks")
    ws5.append(
        [
            "id",
            "severity",
            "category",
            "scenario",
            "policy",
            "baseline",
            "observed",
            "reference",
            "delta",
            "note",
            "threshold",
            "severity_rule",
            "candidate_cause",
            "comparison",
            "mitigation_status",
            "uncertainty_note",
        ]
    )
    for f in structured["findings"]:
        ws5.append(
            [
                f["id"],
                f["severity"],
                f["category"],
                f["scenario"],
                f["policy"],
                f["baseline"],
                f["observed"],
                f["reference"],
                f["delta"],
                f["note"],
                f["threshold"],
                f["severity_rule"],
                f["candidate_cause"],
                f["comparison"],
                f["mitigation_status"],
                f["uncertainty_note"],
            ]
        )
    _style_header(ws5)

    if report.get("studies"):
        sheet = wb.create_sheet("Analyses")
        sheet.append(["Latest completed studies"])
        for line in study_lines(report):
            sheet.append([line])
        _style_header(sheet)
        sheet.column_dimensions["A"].width = 115
        from openpyxl.styles import Alignment

        for row in sheet.iter_rows(min_row=2):
            row[0].alignment = Alignment(wrap_text=True)
            sheet.row_dimensions[row[0].row].height = 65
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
