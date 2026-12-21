import { useState } from 'react'
import { Play } from 'lucide-react'
import { labels, type Report, type Scenario } from '../types'
import { api, online } from '../services/api'

type AnomalyResult = {
  test_samples: number
  rule_baseline: { precision: number; recall: number; f1: number; fpr: number }
  isolation_forest: { precision: number; recall: number; f1: number; fpr: number }
  limitation: string
}

type CounterfactualResult = {
  median_shift_tickets: number
  overall: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] }
  light_load: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] } | null
  heavy_load: { delta_urgent_resolved_pp: number[]; delta_routine_left: number[]; delta_closed: number[] } | null
}

export function Analytics({ report }: { report: Report }) {
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [anomaly, setAnomaly] = useState<AnomalyResult | null>(null)
  const [cf, setCf] = useState<CounterfactualResult | null>(null)

  const baseline = report.policies.find(p => p.key === 'deadline')!
  const alternative = report.policies.find(p => p.key === 'custom')!
  const priority = report.policies.find(p => p.key === 'priority')!

  const discrepancies = (Object.keys(labels) as Scenario[])
    .map(k => {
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

  async function runAdvancedAnalytics() {
    setBusy(true)
    setError('')
    try {
      const [aRes, cRes] = await Promise.all([
        api<AnomalyResult>('/api/runs/anomaly-benchmark', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ seed: report.settings.seed, train_shifts: 150, eval_shifts: 60 })
        }),
        api<CounterfactualResult>('/api/predictions/counterfactual', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            seed: report.settings.seed,
            timely_b: report.settings.timely,
            overdue_b: report.settings.overdue,
            eval_shifts: 60
          })
        })
      ])
      setAnomaly(aRes)
      setCf(cRes)
    } catch (e) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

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
                discrepancies.map(item => (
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
        <p className="note">Observed metric discrepancy inside the simulator; not proven real-world employee behavior.</p>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Detection ML benchmark &amp; heterogeneous causal effects</h2>
              <p>
                Evaluate rule threshold vs. Isolation Forest on labeled simulated burst traces, plus load-stratified
                counterfactual CIs.
              </p>
            </div>
            <button className="primary" disabled={busy} onClick={runAdvancedAnalytics}>
              <Play size={14} /> {busy ? 'Running evaluation…' : 'Run detection & causal check'}
            </button>
          </div>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {anomaly && (
            <div className="tablewrap">
              <table>
                <thead>
                  <tr>
                    <th>Detector (n={anomaly.test_samples})</th>
                    <th>Precision</th>
                    <th>Recall</th>
                    <th>F1</th>
                    <th>FPR</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td>
                      <b>Validation rule threshold</b>
                    </td>
                    <td>{anomaly.rule_baseline.precision.toFixed(3)}</td>
                    <td>{anomaly.rule_baseline.recall.toFixed(3)}</td>
                    <td>{anomaly.rule_baseline.f1.toFixed(3)}</td>
                    <td>{anomaly.rule_baseline.fpr.toFixed(3)}</td>
                  </tr>
                  <tr>
                    <td>
                      <b>Isolation Forest</b>
                    </td>
                    <td>{anomaly.isolation_forest.precision.toFixed(3)}</td>
                    <td>{anomaly.isolation_forest.recall.toFixed(3)}</td>
                    <td>{anomaly.isolation_forest.f1.toFixed(3)}</td>
                    <td>{anomaly.isolation_forest.fpr.toFixed(3)}</td>
                  </tr>
                </tbody>
              </table>
            </div>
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
                  {(['overall', 'light_load', 'heavy_load'] as const).map(k => {
                    const row = cf[k]
                    if (!row) return null
                    return (
                      <tr key={k}>
                        <td>
                          <b>{k.replace('_', ' ')}</b>
                        </td>
                        <td>
                          {(row.delta_urgent_resolved_pp[0] >= 0 ? '+' : '') + row.delta_urgent_resolved_pp[0].toFixed(1)} [
                          {row.delta_urgent_resolved_pp[1].toFixed(1)}, {row.delta_urgent_resolved_pp[2].toFixed(1)}]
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
              {(Object.keys(labels) as Scenario[]).map(k => {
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
              {report.policies.slice(0, 6).flatMap(p =>
                (Object.keys(labels) as Scenario[]).map(k => {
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
