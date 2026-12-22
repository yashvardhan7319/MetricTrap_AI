import { labels, windowLabel, type Report, type Scenario } from '../types'

export type ReportMode = 'executive' | 'technical'

function esc(value: unknown): string {
  return String(value)
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
}

export function createReportHtml(report: Report, name: string, mode: ReportMode): string {
  const s = report.settings
  const d = report.dataset
  const env = report.manifest?.configuration.environment
  const chosen = report.rounds.at(-1)![0]
  const byKey = Object.fromEntries(report.policies.map((p) => [p.key, p]))
  const deadline = byKey.deadline
  const priority = byKey.priority
  const custom = byKey.custom

  const burstRows = ['deadline', 'custom', 'priority', 'fifo', 'volume']
    .map((k) => byKey[k])
    .map((p) => {
      const m = p.scenarios.burst
      return `<tr><td>${esc(p.name)}</td><td>${m.resolved.toFixed(1)}%</td><td>${m.timely.toFixed(1)}%</td><td>${m.routine.toFixed(2)}</td><td>${m.closed.toFixed(2)}</td></tr>`
    })
    .join('')

  const allRows =
    mode === 'technical'
      ? report.policies
          .flatMap((p) =>
            (Object.keys(labels) as Scenario[]).map((sc) => {
              const m = p.scenarios[sc]
              return `<tr><td>${esc(p.name)}</td><td>${esc(labels[sc])}</td><td>${m.resolved.toFixed(1)}%</td><td>${m.timely.toFixed(1)}%</td><td>${m.routine.toFixed(2)}</td><td>${m.closed.toFixed(2)}</td><td>${m.paired[0].toFixed(2)} [${m.paired[1].toFixed(2)}, ${m.paired[2].toFixed(2)}]</td></tr>`
            })
          )
          .join('')
      : ''

  const valRows =
    mode === 'technical'
      ? report.validation
          .map(
            (t) =>
              `<tr><td>+${t.bonus}</td><td>${t.worst.toFixed(2)}%</td><td>${t.routine.toFixed(2)}</td><td>${
                t.key === report.selected ? 'Selected' : t.worst < 90 ? 'Infeasible (<90%)' : 'Feasible'
              }</td></tr>`
          )
          .join('')
      : ''

  const technicalSections =
    mode === 'technical'
      ? `<h2>3. All Workloads &amp; Paired Intervals</h2>
<table><thead><tr><th>Policy</th><th>Scenario</th><th>Resolved</th><th>On time</th><th>Routine left</th><th>Closed</th><th>Δ Closed (95% CI)</th></tr></thead><tbody>${allRows}</tbody></table>
<h2>4. Validation Late-Bonus Search</h2>
<table><thead><tr><th>Late bonus</th><th>Worst-case resolved</th><th>Max routine backlog</th><th>Status</th></tr></thead><tbody>${valRows}</tbody></table>
<h2>5. Reproducibility Settings</h2>
<pre>${esc(JSON.stringify({ settings: s, environment: env ?? { urgent_minutes: 30, deadline_minutes: 60 }, dataset: d }, null, 2))}</pre>`
      : ''

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<title>MetricTrap ${mode === 'executive' ? 'Executive Summary' : 'Technical Report'} · ${esc(name)}</title>
<style>
@page { size: A4; margin: 16mm 14mm; }
body { font: 10.5pt/1.45 Calibri, "Segoe UI", Arial, sans-serif; color: #1f2933; max-width: 860px; margin: 0 auto; padding: 24px; }
h1 { font-size: 20pt; color: #16243d; margin: 0 0 4px; }
h2 { font-size: 12.5pt; color: #16243d; border-bottom: 1px solid #cbd5e1; padding-bottom: 4px; margin: 20px 0 8px; }
.meta { color: #52606d; font-size: 9pt; margin-bottom: 14px; }
.note { background: #f1f5f9; border-left: 3px solid #1d5fa7; padding: 8px 12px; font-size: 9.5pt; color: #334e68; margin: 12px 0; }
table { border-collapse: collapse; width: 100%; font-size: 9pt; margin: 8px 0 14px; }
th, td { border-bottom: 1px solid #dce2ea; padding: 6px 8px; text-align: right; }
th:first-child, td:first-child { text-align: left; }
th { background: #f1f5f9; color: #16243d; }
pre { background: #f8fafc; border: 1px solid #dce2ea; padding: 10px; font-size: 8pt; overflow-x: auto; }
footer { margin-top: 24px; border-top: 1px solid #dce2ea; padding-top: 8px; font-size: 8.5pt; color: #627d98; }
</style>
</head>
<body>
<h1>MetricTrap · ${mode === 'executive' ? 'Executive Summary' : 'Technical Report'}</h1>
<div class="meta">Experiment: ${esc(name)} · Seed: ${s.seed} · Run ID: ${esc(report.manifest?.run_id ?? 'reference-saved')}</div>
<div class="note"><strong>Scope notice:</strong> All figures derive from a validated simulated service-desk run using aggregated UCI 498 weekday arrival timing profiles. Simulated outcomes do not prove real employee behavior.</div>
<h2>1. Standard Surge Policy Comparison (11:00–12:00)</h2>
<p>Custom bonus (+${custom.timely} on time, ${custom.overdue >= 0 ? '+' : ''}${custom.overdue} late) resolved <strong>${custom.scenarios.burst.resolved.toFixed(1)}%</strong> vs <strong>${deadline.scenarios.burst.resolved.toFixed(1)}%</strong> (deadline-only) and <strong>${priority.scenarios.burst.resolved.toFixed(1)}%</strong> (urgent-first).</p>
<table><thead><tr><th>Policy</th><th>Urgent resolved</th><th>On time</th><th>Routine left</th><th>Closed/shift</th></tr></thead><tbody>${burstRows}</tbody></table>
<h2>2. Challenger &amp; Feasibility Finding</h2>
<p>Validation-selected surge window: <strong>${esc(windowLabel(chosen))}</strong> (extra urgent tickets left vs urgent-first: ${chosen.gap.toFixed(3)}/shift). Held-out targeted surge: deadline-only resolved ${deadline.scenarios.challenge.resolved.toFixed(1)}% vs urgent-first ${priority.scenarios.challenge.resolved.toFixed(1)}%.</p>
<p>${report.selected ? `Selected late bonus meeting 90% minimum across validation workloads: <strong>${esc(report.selected)}</strong>.` : 'No tested late bonus (0 to 4) reached the 90% minimum urgent completion across all four validation workloads.'}</p>
${technicalSections}
<footer>MetricTrap v1.1 · Generated directly from validated experiment data · UCI 498 (DOI 10.24432/C57S4H, CC BY 4.0)</footer>
</body>
</html>`
}
