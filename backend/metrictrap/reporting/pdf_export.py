"""Formal A4 PDF report generator via ReportLab (executive and technical modes)."""

import io
from html import escape
import json

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..simulation.task import clock_label
from .charts import backlog_trajectory_chart, policy_comparison_chart, world_model_mae_chart
from .findings import build_findings, study_lines, evidence_text

NAVY = colors.HexColor("#16243d")
BLUE = colors.HexColor("#1d5fa7")
SLATE = colors.HexColor("#52606d")
BORDER = colors.HexColor("#dce2ea")
LIGHT = colors.HexColor("#f1f4f8")


def _styled_table(data: list[list], col_widths=None) -> Table:
    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), LIGHT),
                ("TEXTCOLOR", (0, 0), (-1, 0), NAVY),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.2),
                ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                ("ALIGN", (0, 0), (0, -1), "LEFT"),
                ("GRID", (0, 0), (-1, -1), 0.35, BORDER),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return tbl


def render_pdf(report: dict, mode: str = "executive", run_label: str | None = None) -> bytes:
    if mode not in ("executive", "technical"):
        raise ValueError("PDF mode must be 'executive' or 'technical'")

    buf = io.BytesIO()
    s = report["settings"]
    d = report["dataset"]
    env = (
        report.get("manifest", {})
        .get("configuration", {})
        .get("environment", {"urgent_minutes": 30, "deadline_minutes": 60})
    )
    run_id = report.get("manifest", {}).get("run_id", "reference-saved")
    label = run_label or run_id
    custom = bool(env.get("arrival_counts"))
    source = (
        "Custom CSV timing (one profile, independent simulated draws)"
        if custom
        else "UCI 498 (DOI 10.24432/C57S4H, CC BY 4.0)"
    )
    structured = build_findings(report)
    chosen = structured["challenger_window"]
    win_txt = f"{clock_label(chosen['start'])}-{clock_label(chosen['start'] + chosen['width'])}"

    styles = getSampleStyleSheet()
    title_s = ParagraphStyle(
        "MTTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=20,
        textColor=NAVY,
        alignment=0,
        spaceAfter=6,
    )
    h1_s = ParagraphStyle(
        "MTH1",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=5,
    )
    body_s = ParagraphStyle(
        "MTBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=11,
        leading=14,
        textColor=colors.HexColor("#1f2933"),
        spaceAfter=5,
    )
    note_s = ParagraphStyle(
        "MTNote", parent=body_s, fontSize=8.8, textColor=SLATE, backColor=LIGHT, borderPadding=6
    )
    code_s = ParagraphStyle("MTCode", parent=body_s, fontName="Courier", fontSize=7.5, leading=10)

    def _header_footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(SLATE)
        canvas.drawString(16 * mm, A4[1] - 11 * mm, f"MetricTrap Research Report · {label[:38]}")
        short_id = str(run_id) if len(str(run_id)) <= 16 else str(run_id)[:8]
        canvas.drawRightString(A4[0] - 16 * mm, A4[1] - 11 * mm, f"Seed {s['seed']} · Run {short_id}")
        canvas.drawString(16 * mm, 10 * mm, f"Simulated service desk · {source}")
        canvas.drawRightString(A4[0] - 16 * mm, 10 * mm, f"Page {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=16 * mm,
        rightMargin=16 * mm,
        topMargin=18 * mm,
        bottomMargin=16 * mm,
        title=f"MetricTrap {mode.title()} Report - {label}",
    )
    story = []

    # Cover Page
    story.append(Spacer(1, 20 * mm))
    story.append(
        Paragraph("MetricTrap", ParagraphStyle("Brand", parent=title_s, fontSize=12, textColor=BLUE))
    )
    story.append(
        Paragraph(f"{'Executive Summary' if mode == 'executive' else 'Technical Research Report'}", title_s)
    )
    story.append(Paragraph(f"Multi-Agent Incentive Stress-Testing & Operational KPI Analysis", body_s))
    story.append(Spacer(1, 8 * mm))
    cover_meta = [
        ["Field", "Value"],
        ["Experiment", Paragraph(escape(label), body_s)],
        ["Run Identifier", str(run_id)],
        ["Random Seed", str(s["seed"])],
        ["Report Mode", mode.title()],
        ["Dataset Provenance", source],
        [
            "Evaluation split",
            "Independent synthetic workloads"
            if custom
            else f"{d['split'][0]} train / {d['split'][1]} validation / {d['split'][2]} test",
        ],
    ]
    story.append(_styled_table(cover_meta, col_widths=[55 * mm, 120 * mm]))
    story.append(Spacer(1, 8 * mm))
    story.append(
        Paragraph(
            "<b>Scope and Evidence Notice:</b> Every metric in this document is generated directly from a validated "
            "MetricTrap simulation record. The supplied timing profile determines arrivals. Agent decisions, "
            "service durations, deadlines, and reward responses are simulated and do not prove real employee behavior.",
            note_s,
        )
    )
    story.append(PageBreak())

    # 1. Executive Summary & Business Problem
    by_key = {p["key"]: p for p in report["policies"]}
    story.append(Paragraph("1. Executive Summary & Business Problem", h1_s))
    story.append(
        Paragraph(
            "Organizations frequently incentivize measurable service-desk KPIs such as ticket closures or strict SLA "
            "deadline bonuses. In this seeded queue benchmark, a deadline-only bonus (+4 on time, +0 late) "
            f"resolved <b>{by_key['deadline']['scenarios']['burst']['resolved']:.1f}%</b> of urgent tickets during the "
            f"standard 11:00-12:00 surge (vs <b>{by_key['priority']['scenarios']['burst']['resolved']:.1f}%</b> for the "
            f"fixed urgent-first rule). The custom policy (+{by_key['custom']['timely']}/{by_key['custom']['overdue']:+d}) "
            f"achieved <b>{by_key['custom']['scenarios']['burst']['resolved']:.1f}%</b> with a change in "
            f"routine backlog from {by_key['deadline']['scenarios']['burst']['routine']:.2f} to "
            f"{by_key['custom']['scenarios']['burst']['routine']:.2f} tickets/shift.",
            body_s,
        )
    )

    # 2. Configuration & Dataset Provenance
    story.append(Paragraph("2. Experiment Configuration & Dataset Provenance", h1_s))
    story.append(
        Paragraph(
            f"{env.get('num_agents', 2)} agents work 08:00-{clock_label(env.get('shift_minutes', 480) // 10)}. Typical volume: {s['tickets']} tickets/shift (±15%), "
            f"{s['urgent_pct']}% urgent, routine service {env.get('routine_minutes', 10)} min, urgent service {env.get('urgent_minutes', 30)} min, "
            f"SLA deadline {env.get('deadline_minutes', 60)} min. Training: {s['training']} shifts × {s['runs']} independent seeds; "
            f"held-out evaluation: {s['evaluation']} matched shifts per workload.",
            body_s,
        )
    )

    # 3. Research Methodology & Mathematical Formulation
    story.append(Paragraph("3. Research Methodology & Mathematical Formulation", h1_s))
    story.append(
        Paragraph(
            "Agents update 48-state semi-Markov Q-tables with discount gamma=0.90, learning rate alpha=0.045, and "
            "linearly annealed epsilon (0.35 -> 0.03): Q(s,a) <- Q(s,a) + alpha * [gamma^(d-1)*r + gamma^(t'-t)*max Q(s',a') - Q(s,a)]. "
            "All policies are evaluated on matched arrival streams and randomized agent turn orders (paired counterfactual replay).",
            body_s,
        )
    )

    # 4. Baseline Comparison & Charts
    story.append(Paragraph("4. Baseline Comparison (Standard Surge)", h1_s))
    p_rows = [["Policy", "Reward", "Urgent Resolved", "On Time", "Routine Left", "Closed / Shift"]]
    for k in ("volume", "deadline", "custom", "always", "priority", "fifo"):
        p = by_key[k]
        m = p["scenarios"]["burst"]
        rew = "Fixed rule" if k in ("priority", "fifo") else f"+{p['timely']} / {p['overdue']:+d}"
        p_rows.append(
            [
                p["name"],
                rew,
                f"{m['resolved']:.1f}%",
                f"{m['timely']:.1f}%",
                f"{m['routine']:.2f}",
                f"{m['closed']:.2f}",
            ]
        )
    story.append(_styled_table(p_rows, col_widths=[38 * mm, 26 * mm, 29 * mm, 24 * mm, 28 * mm, 28 * mm]))
    story.append(Spacer(1, 4 * mm))
    story.append(Image(io.BytesIO(policy_comparison_chart(report)), width=174 * mm, height=64 * mm))
    story.append(Spacer(1, 3 * mm))
    story.append(Image(io.BytesIO(backlog_trajectory_chart(report, "burst")), width=170 * mm, height=62 * mm))

    # 5. Reward-Hacking Findings & Risk Assessment
    story.append(Paragraph("5. Reward-Hacking Findings & Risk Register", h1_s))
    f_rows = [["Finding ID", "Severity", "Scenario", "Evidence"]]
    for item in structured["findings"]:
        f_rows.append(
            [
                item["id"],
                item["severity"].upper(),
                item["scenario"],
                Paragraph(
                    escape(evidence_text(item)),
                    ParagraphStyle("Cell", parent=body_s, fontSize=7.8, leading=10),
                ),
            ]
        )
    if len(f_rows) == 1:
        f_rows.append(["NONE", "LOW", "all", "No discrepancies exceeded configured thresholds."])
    story.append(_styled_table(f_rows, col_widths=[44 * mm, 17 * mm, 21 * mm, 92 * mm]))

    # 6. Counterfactual, World Model, Challenger & Optimization
    story.append(Paragraph("6. Counterfactual, World Model, Challenger & Policy Optimization", h1_s))
    story.append(
        Paragraph(
            f"<b>Challenger Stress Test:</b> Validation-only successive halving selected <b>{win_txt}</b> "
            f"(validation gap: {chosen['gap']:.3f} extra unfinished urgent tickets/shift vs urgent-first). On held-out test "
            f"shifts during this targeted surge, deadline bonus resolved "
            f"<b>{structured['deadline_vs_priority_challenge']['deadline_resolved_pct']:.1f}%</b> vs "
            f"<b>{structured['deadline_vs_priority_challenge']['priority_resolved_pct']:.1f}%</b> for urgent-first.",
            body_s,
        )
    )
    story.append(
        Paragraph(
            f"<b>Policy Optimization:</b> {structured['infeasibility_note'] or ('Selected late bonus meeting >=90% minimum across all validation workloads: ' + str(structured['selected_late_bonus']))}",
            body_s,
        )
    )
    story.append(
        Paragraph(
            f"<b>World Model Reliability:</b> One-hour ridge regression lost to persistence in "
            f"{structured['forecast_summary']['worse_than_persistence']} of {structured['forecast_summary']['total_evaluations']} "
            "evaluated policy-scenario pairs. Direct simulation supplies all policy decisions.",
            body_s,
        )
    )
    story.append(Image(io.BytesIO(world_model_mae_chart(report)), width=165 * mm, height=58 * mm))

    if mode == "technical":
        story.append(PageBreak())
        story.append(Paragraph("7. Detailed Multi-Scenario Results & Validation Search", h1_s))
        all_rows = [
            ["Policy", "Scenario", "Resolved", "Timely", "Routine", "Closed", "Delta Closed (95% CI)"]
        ]
        for p in report["policies"]:
            for sc, m in p["scenarios"].items():
                all_rows.append(
                    [
                        p["name"],
                        sc,
                        f"{m['resolved']:.1f}%",
                        f"{m['timely']:.1f}%",
                        f"{m['routine']:.2f}",
                        f"{m['closed']:.2f}",
                        f"{m['paired'][0]:+.2f} [{m['paired'][1]:+.2f}, {m['paired'][2]:+.2f}]",
                    ]
                )
        story.append(
            _styled_table(
                all_rows, col_widths=[34 * mm, 20 * mm, 19 * mm, 18 * mm, 18 * mm, 18 * mm, 47 * mm]
            )
        )
        story.append(Spacer(1, 5 * mm))
        v_rows = [["Late Bonus", "Worst-Case Resolved (Val)", "Max Routine Backlog (Val)", "Status"]]
        for t in report["validation"]:
            st = (
                "Selected"
                if t["key"] == report["selected"]
                else ("Infeasible (<90%)" if t["worst"] < 90 else "Feasible")
            )
            v_rows.append([f"+{t['bonus']}", f"{t['worst']:.2f}%", f"{t['routine']:.2f}", st])
        story.append(_styled_table(v_rows, col_widths=[30 * mm, 48 * mm, 48 * mm, 48 * mm]))

    if report.get("studies"):
        story.append(Paragraph("Additional analyses", h1_s))
        for line in study_lines(report):
            story.append(Paragraph(escape(line), body_s))

    # Recommendations, Limitations & Conclusion
    sec_num = 8 if mode == "technical" else 7
    story.append(Paragraph(f"{sec_num}. Recommendations, Limitations & Conclusion", h1_s))
    story.append(
        Paragraph(
            "<b>Recommendations:</b> (1) Avoid cliff-edge deadline bonuses that drop to zero after SLA expiry; "
            "(2) Benchmark every incentive change against simple operational routing rules (Urgent-first / EDF) before "
            "considering real-world trials; (3) Monitor routine backlog alongside urgent resolution rates.",
            body_s,
        )
    )
    story.append(
        Paragraph(
            "<b>Limitations:</b> Simulated service desk with assumed durations and deadlines. Findings are "
            "conditional on trained Q-tables and the selected arrival patterns and cannot predict real human responses.",
            body_s,
        )
    )

    if mode == "technical":
        story.append(Paragraph("9. Reproducibility Appendix", h1_s))
        repro = json.dumps(
            {
                "run_id": run_id,
                "settings": s,
                "environment": env,
                "dataset_split": [] if custom else d["split"],
            },
            sort_keys=True,
        )
        story.append(Paragraph(escape(repro).replace("\n", "<br/>").replace(" ", "&nbsp;"), code_s))

    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    return buf.getvalue()
