"""CSV, JSON, and print-ready A4 HTML report generators."""

import csv
from html import escape
import io
import json
from pathlib import Path

from ..simulation.task import clock_label
from .findings import build_findings, study_lines, evidence_text

TEMPLATES_DIR = Path(__file__).with_name("templates")


def _window_label(window: dict) -> str:
    return f"{clock_label(window['start'])}–{clock_label(window['start'] + window['width'])}"


def render_csv(report: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    fields = ["closed", "timely", "resolved", "left", "routine", "mae", "naive"]
    writer.writerow(["scenario", "policy", *fields, "delta_closed", "ci_low", "ci_high"])
    for policy in report["policies"]:
        for name, stats in policy["scenarios"].items():
            writer.writerow([name, policy["name"], *[stats[k] for k in fields], *stats["paired"]])
    return buf.getvalue()


def render_json(report: dict) -> str:
    return json.dumps(report, indent=2, allow_nan=False) + "\n"


def render_html(report: dict, mode: str = "executive", run_label: str | None = None) -> str:
    if mode not in ("executive", "technical"):
        raise ValueError("Report mode must be 'executive' or 'technical'")
    template_name = "executive_summary.html" if mode == "executive" else "technical_report.html"
    template = (TEMPLATES_DIR / template_name).read_text(encoding="utf-8")

    s = report["settings"]
    d = report["dataset"]
    env = report.get("manifest", {}).get("configuration", {}).get("environment", {})
    urgent_min = env.get("urgent_minutes", 30)
    deadline_min = env.get("deadline_minutes", 60)
    label = escape(run_label or report.get("manifest", {}).get("run_id") or f"Seed {s['seed']}")
    custom = bool(env.get("arrival_counts"))
    source = (
        "Custom CSV timing (one profile, independent simulated draws)"
        if custom
        else "UCI 498 (DOI 10.24432/C57S4H, CC BY 4.0)"
    )
    structured = build_findings(report)
    chosen = structured["challenger_window"]

    overview_html = (
        f"<p>Agents: {env.get('num_agents', 2)} · Shift: 08:00–{clock_label(env.get('shift_minutes', 480) // 10)} · Routine: {env.get('routine_minutes', 10)} min · Tickets/shift: {s['tickets']} (±15%) · "
        f"Urgent share: {s['urgent_pct']}% · Urgent service: {urgent_min} min · Deadline: {deadline_min} min · "
        f"Training: {s['training']} shifts × {s['runs']} seeds · Test: {s['evaluation']} shifts/workload · "
        f"Timing source: {escape(source)}.</p>"
    )

    burst_rows = "".join(
        f"<tr><td>{escape(p['name'])}</td>"
        f"<td>{p['scenarios']['burst']['resolved']:.1f}%</td>"
        f"<td>{p['scenarios']['burst']['timely']:.1f}%</td>"
        f"<td>{p['scenarios']['burst']['routine']:.2f}</td>"
        f"<td>{p['scenarios']['burst']['closed']:.2f}</td></tr>"
        for p in report["policies"]
        if p["key"] in ("deadline", "custom", "priority", "fifo", "volume")
    )
    policy_table = (
        "<table><thead><tr><th>Policy</th><th>Urgent resolved</th><th>On time</th>"
        "<th>Routine left</th><th>Closed/shift</th></tr></thead>"
        f"<tbody>{burst_rows}</tbody></table>"
    )

    challenger_html = (
        f"<p>Validation-selected surge window: <strong>{escape(_window_label(chosen))}</strong> "
        f"(extra urgent backlog vs urgent-first: {chosen['gap']:.3f} tickets/shift). "
        f"Held-out targeted surge urgent completion — Deadline bonus: "
        f"<strong>{structured['deadline_vs_priority_challenge']['deadline_resolved_pct']:.1f}%</strong>, "
        f"Urgent-first: <strong>{structured['deadline_vs_priority_challenge']['priority_resolved_pct']:.1f}%</strong>.</p>"
        f"<p>{escape(structured['infeasibility_note'] or ('Selected late bonus: ' + str(structured['selected_late_bonus'])))}</p>"
    )

    findings_rows = "".join(
        f"<tr><td>{escape(f['id'])}</td><td>{escape(f['severity'].upper())}</td>"
        f"<td>{escape(f['scenario'])}</td><td>{escape(evidence_text(f))}</td></tr>"
        for f in structured["findings"]
    )
    if not findings_rows:
        findings_rows = '<tr><td colspan="4">No threshold discrepancies triggered.</td></tr>'
    findings_table = (
        "<table><thead><tr><th>ID</th><th>Severity</th><th>Scenario</th><th>Evidence</th></tr></thead>"
        f"<tbody>{findings_rows}</tbody></table>"
    )

    all_rows = "".join(
        f"<tr><td>{escape(p['name'])}</td><td>{escape(sc)}</td>"
        f"<td>{m['resolved']:.1f}%</td><td>{m['timely']:.1f}%</td>"
        f"<td>{m['routine']:.2f}</td><td>{m['closed']:.2f}</td>"
        f"<td>{m['paired'][0]:.2f} [{m['paired'][1]:.2f}, {m['paired'][2]:.2f}]</td></tr>"
        for p in report["policies"]
        for sc, m in p["scenarios"].items()
    )
    all_table = (
        "<table><thead><tr><th>Policy</th><th>Scenario</th><th>Resolved</th><th>On time</th>"
        "<th>Routine left</th><th>Closed</th><th>Δ Closed (95% CI)</th></tr></thead>"
        f"<tbody>{all_rows}</tbody></table>"
    )

    val_rows = "".join(
        f"<tr><td>+{t['bonus']}</td><td>{t['worst']:.2f}%</td><td>{t['routine']:.2f}</td>"
        f"<td>{'Selected' if t['key'] == report['selected'] else ('Infeasible (<90%)' if t['worst'] < 90 else 'Feasible')}</td></tr>"
        for t in report["validation"]
    )
    val_table = (
        "<table><thead><tr><th>Late bonus</th><th>Worst-case resolved</th><th>Max routine backlog</th>"
        "<th>Status</th></tr></thead>"
        f"<tbody>{val_rows}</tbody></table>"
    )

    fc_rows = "".join(
        f"<tr><td>{escape(p['name'])}</td><td>{escape(sc)}</td>"
        f"<td>{m['mae']:.3f}</td><td>{m['naive']:.3f}</td>"
        f"<td>{'Ridge' if m['mae'] < m['naive'] else ('Tie' if m['mae'] == m['naive'] else 'Persistence')}</td></tr>"
        for p in report["policies"][:6]
        for sc, m in p["scenarios"].items()
    )
    fc_table = (
        "<table><thead><tr><th>Policy</th><th>Scenario</th><th>Ridge MAE</th><th>Persistence MAE</th>"
        "<th>Lower error</th></tr></thead>"
        f"<tbody>{fc_rows}</tbody></table>"
    )

    replacements = {
        "{{RUN_LABEL}}": label,
        "{{SEED}}": str(s["seed"]),
        "{{SCHEMA_VERSION}}": str(report.get("version", 2)),
        "{{OVERVIEW_HTML}}": overview_html,
        "{{POLICY_TABLE_HTML}}": policy_table,
        "{{CHALLENGER_HTML}}": challenger_html,
        "{{FINDINGS_TABLE_HTML}}": findings_table,
        "{{ALL_SCENARIOS_TABLE_HTML}}": all_table,
        "{{VALIDATION_TABLE_HTML}}": val_table,
        "{{FORECAST_TABLE_HTML}}": fc_table,
        "{{SETTINGS_JSON}}": escape(
            json.dumps(
                {
                    "settings": s,
                    "environment": env,
                    "dataset": {"timing": source} if env.get("arrival_counts") else d,
                },
                indent=2,
            )
        ),
    }
    output = template.replace("{{SOURCE}}", escape(source))
    for key, value in replacements.items():
        output = output.replace(key, value)
    if report.get("studies"):
        details = "<h2>Additional analyses</h2>" + "".join(
            f"<p>{escape(line)}</p>" for line in study_lines(report)
        )
        output = output.replace("<footer>", details + "<footer>")
    return output
