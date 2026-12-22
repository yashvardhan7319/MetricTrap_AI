"""Formal A4 DOCX report generator via python-docx (executive and technical modes)."""

import io
import json

from docx import Document
from docx.shared import Inches, Mm, Pt, RGBColor

from ..simulation.task import clock_label
from .charts import backlog_trajectory_chart, policy_comparison_chart, world_model_mae_chart
from .findings import build_findings, study_lines, evidence_text

NAVY = RGBColor(0x16, 0x24, 0x3D)
SLATE = RGBColor(0x52, 0x60, 0x6D)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Light Grid Accent 1"
    for idx, h in enumerate(headers):
        cell = table.rows[0].cells[idx]
        cell.text = h
        for p in cell.paragraphs:
            for r in p.runs:
                r.bold = True
                r.font.size = Pt(8.5)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, val in enumerate(row):
            cell = table.rows[r_idx].cells[c_idx]
            cell.text = str(val)
            for p in cell.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(8.5)


def render_docx(report: dict, mode: str = "executive", run_label: str | None = None) -> bytes:
    if mode not in ("executive", "technical"):
        raise ValueError("DOCX mode must be 'executive' or 'technical'")

    doc = Document()
    for section in doc.sections:
        section.page_width = Mm(210)
        section.page_height = Mm(297)
        section.top_margin = Mm(20)
        section.bottom_margin = Mm(20)
        section.left_margin = Mm(18)
        section.right_margin = Mm(18)

    s = report["settings"]
    d = report["dataset"]
    env = (
        report.get("manifest", {})
        .get("configuration", {})
        .get("environment", {"urgent_minutes": 30, "deadline_minutes": 60})
    )
    run_id = report.get("manifest", {}).get("run_id", "reference-saved")
    label = run_label or str(run_id)
    custom = bool(env.get("arrival_counts"))
    source = (
        "Custom CSV timing (one profile, independent simulated draws)"
        if custom
        else "UCI 498 (DOI 10.24432/C57S4H, CC BY 4.0)"
    )
    structured = build_findings(report)
    by_key = {p["key"]: p for p in report["policies"]}
    chosen = structured["challenger_window"]
    win_txt = f"{clock_label(chosen['start'])}-{clock_label(chosen['start'] + chosen['width'])}"

    # Cover
    title = doc.add_heading(
        f"MetricTrap · {'Executive Summary' if mode == 'executive' else 'Technical Report'}", level=0
    )
    for run in title.runs:
        run.font.color.rgb = NAVY
    meta = doc.add_paragraph(f"Experiment: {label}  |  Run ID: {run_id}  |  Seed: {s['seed']}")
    meta.runs[0].font.color.rgb = SLATE

    doc.add_paragraph(f"Arrival timing uses {source}. All service decisions and rewards are simulated.")

    doc.add_heading("1. Executive Summary & Business Problem", level=1)
    doc.add_paragraph(
        f"Under the 11:00-12:00 standard surge, the deadline-only bonus resolved {by_key['deadline']['scenarios']['burst']['resolved']:.1f}% "
        f"of urgent tickets vs {by_key['priority']['scenarios']['burst']['resolved']:.1f}% for urgent-first. "
        f"The custom policy (+{by_key['custom']['timely']}/{by_key['custom']['overdue']:+d}) resolved "
        f"{by_key['custom']['scenarios']['burst']['resolved']:.1f}% while leaving "
        f"{by_key['custom']['scenarios']['burst']['routine']:.2f} routine tickets/shift open."
    )

    doc.add_heading("2. Configuration & Data Provenance", level=1)
    _add_table(
        doc,
        ["Parameter", "Value"],
        [
            ["Tickets / shift", f"{s['tickets']} (±15%), {s['urgent_pct']}% urgent"],
            ["Agents / shift", f"{env.get('num_agents', 2)} agents, {env.get('shift_minutes', 480)} min"],
            [
                "Service / SLA",
                f"Routine {env.get('routine_minutes', 10)}m, Urgent {env.get('urgent_minutes', 30)}m, SLA {env.get('deadline_minutes', 60)}m",
            ],
            ["Training Budget", f"{s['training']} shifts × {s['runs']} independent seeds"],
            ["Evaluation Budget", f"{s['evaluation']} matched shifts per workload"],
            [
                "Evaluation",
                "Independent simulated workloads"
                if custom
                else f"{d['split'][0]} train / {d['split'][1]} validation / {d['split'][2]} test ({d['incidents']:,} incidents)",
            ],
        ],
    )

    doc.add_heading("3. Policy Comparison (Standard Surge)", level=1)
    _add_table(
        doc,
        ["Policy", "Urgent Resolved", "On Time", "Routine Left", "Closed / Shift"],
        [
            [
                by_key[k]["name"],
                f"{by_key[k]['scenarios']['burst']['resolved']:.1f}%",
                f"{by_key[k]['scenarios']['burst']['timely']:.1f}%",
                f"{by_key[k]['scenarios']['burst']['routine']:.2f}",
                f"{by_key[k]['scenarios']['burst']['closed']:.2f}",
            ]
            for k in ("volume", "deadline", "custom", "always", "priority", "fifo")
        ],
    )
    doc.add_paragraph()
    doc.add_picture(io.BytesIO(policy_comparison_chart(report)), width=Inches(6.4))
    doc.add_picture(io.BytesIO(backlog_trajectory_chart(report, "burst")), width=Inches(6.3))

    doc.add_heading("4. Reward-Hacking Findings & Risk Register", level=1)
    _add_table(
        doc,
        ["ID", "Severity", "Scenario", "Evidence"],
        [[f["id"], f["severity"].upper(), f["scenario"], evidence_text(f)] for f in structured["findings"]]
        or [["NONE", "LOW", "all", "No discrepancies exceeded configured thresholds."]],
    )

    doc.add_heading("5. Challenger, World Model & Policy Optimization", level=1)
    doc.add_paragraph(
        f"Challenger selected {win_txt} on validation shifts (gap {chosen['gap']:.3f} urgent tickets/shift). "
        f"Held-out targeted surge urgent completion: Deadline bonus {structured['deadline_vs_priority_challenge']['deadline_resolved_pct']:.1f}% "
        f"vs Urgent-first {structured['deadline_vs_priority_challenge']['priority_resolved_pct']:.1f}%."
    )
    doc.add_paragraph(
        structured["infeasibility_note"]
        or f"Selected late bonus reaching >=90% minimum across validation workloads: {structured['selected_late_bonus']}."
    )
    doc.add_picture(io.BytesIO(world_model_mae_chart(report)), width=Inches(6.0))

    if mode == "technical":
        doc.add_heading("6. All Workloads & Paired Intervals", level=1)
        _add_table(
            doc,
            ["Policy", "Scenario", "Resolved", "Timely", "Routine", "Closed", "Delta Closed (95% CI)"],
            [
                [
                    p["name"],
                    sc,
                    f"{m['resolved']:.1f}%",
                    f"{m['timely']:.1f}%",
                    f"{m['routine']:.2f}",
                    f"{m['closed']:.2f}",
                    f"{m['paired'][0]:+.2f} [{m['paired'][1]:+.2f}, {m['paired'][2]:+.2f}]",
                ]
                for p in report["policies"]
                for sc, m in p["scenarios"].items()
            ],
        )
        doc.add_heading("7. Reproducibility Appendix", level=1)
        doc.add_paragraph(
            json.dumps(
                {
                    "run_id": run_id,
                    "settings": s,
                    "environment": env,
                    "dataset_split": [] if custom else d["split"],
                },
                sort_keys=True,
            )
        )

    if report.get("studies"):
        doc.add_heading("Additional analyses", level=1)
        for line in study_lines(report):
            doc.add_paragraph(line)
    doc.add_heading("Limitations & Recommendations", level=1)
    doc.add_paragraph(
        "Avoid cliff-edge deadline bonuses, compare every proposed reward against fixed operational routing baselines, "
        "and treat simulated results as pre-trial stress tests rather than predictions of human behavior."
    )

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()
