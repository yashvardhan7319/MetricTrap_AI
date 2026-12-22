import { useState } from 'react'
import { Play } from 'lucide-react'
import { labels, type Report, type Scenario } from '../types'
import { useStudy } from '../hooks/useStudy'
import { online } from '../services/api'
import { IndependentValidation } from './IndependentValidation'

type Behavior = {
  decision_points_with_choice: number
  cherry_picking_rate: number
  late_skips: number
  late_choices: number
  resource_blocked_assignments: number
  agent_urgent_imbalance: number
}
type DetectorScores = { accuracy?: number; precision: number; recall: number; f1: number; fpr: number }
type AnomalyResult = {
  test_samples: number
  rule_baseline: DetectorScores
  isolation_forest: DetectorScores
  supervised?: (DetectorScores & { model: string; transfer: Record<string, DetectorScores> }) | null
  limitation: string
}

type CounterfactualResult = {
  median_shift_tickets: number
  overall: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] }
  light_load: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] } | null
  heavy_load: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] } | null
}
type SeedEffect = { training_seeds: number; matched_shifts: number; groups: number; delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] }

export function Analytics({ report }: { report: Report }) {
  const {
    busy,
    start,
    status,
    result: analysis
  } = useStudy<{ anomaly: AnomalyResult; effects: CounterfactualResult; behavior: Record<string, Behavior>;
    multi_seed_effects?: SeedEffect; external_effects?: Record<string, SeedEffect> }>(
    report,
    'analytics'
  )

  const anomaly = analysis?.anomaly
  const detectors: [string, DetectorScores][] = []
  if (anomaly) {
    if (anomaly.supervised) {
      const { model, transfer } = anomaly.supervised
      detectors.push([model + ' · burst', anomaly.supervised])
      detectors.push([model + ' · typical', transfer.typical], [model + ' · high volume', transfer.volume])
    }
    detectors.push(['Rule · burst', anomaly.rule_baseline], ['Isolation Forest · burst', anomaly.isolation_forest])
  }
  const cf = analysis?.effects
  const baseline = report.policies.find((p) => p.key === 'deadline')!
  const alternative = report.policies.find((p) => p.key === 'custom')!
  const priority = report.policies.find((p) => p.key === 'priority')!

  const discrepancies = (Object.keys(labels) as Scenario[])
    .map((k) => {
      const gap = priority.scenarios[k].resolved - baseline.scenarios[k].resolved
      if (gap < 5) return null
      return {
        scenario: labels[k],
        severity: gap >= 20 ? 'High' : gap >= 10 ? 'Medium' : 'Low',
        gap,
        dResolved: baseline.scenarios[k].resolved,
        pResolved: priority.scenarios[k].resolved
      }
    })
    .filter((x): x is NonNullable<typeof x> => x !== null)

  const runAdvancedAnalytics = () => start({ training_shifts: 150 })

  return (
    <>
      <section className="panel results">
        <h2>Rule-based reward-hacking discrepancies</h2>
        <p>Deadline bonus compared against urgent-first baseline (threshold: ≥ 5.0 pp gap in urgent completion).</p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Workload</th>
                <th>Severity rule</th>
                <th>Deadline bonus</th>
                <th>Urgent-first</th>
                <th>Gap (pp)</th>
              </tr>
            </thead>
            <tbody>
              {discrepancies.length > 0 ? (
                discrepancies.map((item) => (
                  <tr key={item.scenario}>
                    <td>{item.scenario}</td>
                    <td>{item.severity}</td>
                    <td>{item.dResolved.toFixed(1)}%</td>
                    <td>{item.pResolved.toFixed(1)}%</td>
                    <td>−{item.gap.toFixed(1)}</td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={5}>No scenario exceeded the 5.0 pp urgent completion gap threshold.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
        <p className="note">
          Observed metric discrepancy inside the simulator; not proven real-world employee behavior.
        </p>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Detection ML benchmark &amp; heterogeneous causal effects</h2>
              <p>
                Compare detectors on simulated shifts where routine work was chosen over feasible urgent work that would finish late.
              </p>
            </div>
            <button className="primary" disabled={busy} onClick={runAdvancedAnalytics}>
              <Play size={14} /> {busy ? 'Running evaluation…' : 'Run detection & causal check'}
            </button>
          </div>
          {status}
          {analysis && (
            <div className="copy">
              <h3>Observed decisions · first training seed</h3>
              {Object.entries(analysis.behavior).map(([name, b]) => (
                <p key={name}>
                  <b>{name}</b> · Routine chosen in {(100 * b.cherry_picking_rate).toFixed(1)}% of{' '}
                  {b.decision_points_with_choice} choices · Late urgent skipped {b.late_skips}/{b.late_choices} ·
                  Capacity blocked {b.resource_blocked_assignments} assignments · Urgent share spread{' '}
                  {(100 * b.agent_urgent_imbalance).toFixed(1)} pp
                </p>
              ))}
            </div>
          )}
          {anomaly && (
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    <th>Detector (n={anomaly.test_samples})</th>
                    <th>Accuracy</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1</th>
                    <th>FPR</th>
                  </tr>
                </thead>
                <tbody>
                  {detectors.map(([name, scores]) => (
                    <tr key={name}>
                      <td><b>{name}</b></td>
                      <td>{scores.accuracy == null ? '—' : (scores.accuracy * 100).toFixed(2) + '%'}</td>
                      <td>{scores.precision.toFixed(3)}</td>
                      <td>{scores.recall.toFixed(3)}</td>
                      <td>{scores.f1.toFixed(3)}</td>
                      <td>{scores.fpr.toFixed(3)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {anomaly?.supervised === null && (
            <p>Supervised evaluation requires both positive and negative shifts in training and validation.</p>
          )}
          {cf && (
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    <th>Load Regime (median {cf.median_shift_tickets} tickets)</th>
                    <th>Δ Urgent Resolved (pp, 95% CI)</th>
                    <th>Δ Routine Backlog (95% CI)</th>
                    <th>Δ Closed (95% CI)</th>
                  </tr>
                </thead>
                <tbody>
                  {(['overall', 'light_load', 'heavy_load'] as const).map((k) => {
                    const row = cf[k]
                    if (!row) return null
                    return (
                      <tr key={k}>
                        <td>
                          <b>{k.replace('_', ' ')}</b>
                        </td>
                        <td>
                          {(row.delta_urgent_resolved_pp[0] >= 0 ? '+' : '') +
                            row.delta_urgent_resolved_pp[0].toFixed(1)}{' '}
                          [{row.delta_urgent_resolved_pp[1].toFixed(1)}, {row.delta_urgent_resolved_pp[2].toFixed(1)}]
                        </td>
                        <td>
                          {(row.delta_routine_left[0] >= 0 ? '+' : '') + row.delta_routine_left[0].toFixed(2)} [
                          {row.delta_routine_left[1].toFixed(2)}, {row.delta_routine_left[2].toFixed(2)}]
                        </td>
                        <td>
                          {(row.delta_closed[0] >= 0 ? '+' : '') + row.delta_closed[0].toFixed(2)} [
                          {row.delta_closed[1].toFixed(2)}, {row.delta_closed[2].toFixed(2)}]
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
          {anomaly && <p className="note">{anomaly.limitation}</p>}
          {analysis?.multi_seed_effects && <>
            <h3>Paired effects across seeds and data sources</h3>
            <div className="tablewrap"><table>
              <thead><tr><th>Source</th><th>Training seeds</th><th>Matched shifts</th><th>Urgent change (pp, 95% interval)</th><th>Routine backlog change</th></tr></thead>
              <tbody>{Object.entries({ development_test: analysis.multi_seed_effects, ...analysis.external_effects }).map(([source, effect]) =>
                <tr key={source}><td>{source}</td><td>{effect.training_seeds}</td><td>{effect.matched_shifts}</td>
                  <td>{effect.delta_urgent_resolved_pp[0].toFixed(2)} [{effect.delta_urgent_resolved_pp.slice(1).map(v => v.toFixed(2)).join(', ')}]</td>
                  <td>{effect.delta_routine_left[0].toFixed(2)}</td></tr>)}</tbody>
            </table></div><p className="note">Paired date and learner bootstrap, conditional on simulator assumptions.</p>
          </>}
        </section>
      )}

      <section className="panel results">
        <h2>Matched intervention outcomes</h2>
        <p>Custom bonus minus deadline bonus on the four held-out workload sets.</p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Workload</th>
                <th>Urgent completion change (pp)</th>
                <th>Routine backlog change</th>
                <th>Throughput change</th>
              </tr>
            </thead>
            <tbody>
              {(Object.keys(labels) as Scenario[]).map((k) => {
                const a = baseline.scenarios[k]
                const b = alternative.scenarios[k]
                return (
                  <tr key={k}>
                    <td>{labels[k]}</td>
                    <td>{(b.resolved - a.resolved).toFixed(2)}</td>
                    <td>{(b.routine - a.routine).toFixed(2)}</td>
                    <td>{(b.closed - a.closed).toFixed(2)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <p className="note">
          Differences estimate effects within the simulator, conditional on its assumptions; not real employee causal
          effects.
        </p>
      </section>
      {online && <IndependentValidation report={report} />}
      <section className="panel results">
        <h2>Forecast reliability by scenario</h2>
        <p>Mean absolute error in urgent tickets. Lower is better.</p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Policy and workload</th>
                <th>Ridge MAE</th>
                <th>Persistence MAE</th>
                <th>Lower error</th>
              </tr>
            </thead>
            <tbody>
              {report.policies.slice(0, 6).flatMap((p) =>
                (Object.keys(labels) as Scenario[]).map((k) => {
                  const m = p.scenarios[k]
                  return (
                    <tr key={p.key + k}>
                      <td>
                        {p.name}
                        <small>{labels[k]}</small>
                      </td>
                      <td>{m.mae.toFixed(3)}</td>
                      <td>{m.naive.toFixed(3)}</td>
                      <td>{m.mae === m.naive ? 'Tie' : m.mae < m.naive ? 'Ridge' : 'Persistence'}</td>
                    </tr>
                  )
                })
              )}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
