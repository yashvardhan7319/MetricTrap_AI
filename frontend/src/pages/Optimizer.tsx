import { useState } from 'react'
import { Play } from 'lucide-react'
import type { Report } from '../types'
import { useStudy } from '../hooks/useStudy'
import { online } from '../services/api'

type ParetoItem = {
  key: string
  timely_bonus: number
  overdue_bonus: number
  worst_urgent_resolved: number
  mean_timely_pct: number
  max_routine_backlog: number
  mean_closed: number
  feasible?: boolean
  feasible_on_test?: boolean
  robust_feasible?: boolean
  per_seed_feasible?: boolean[]
}

type OptResult = {
  constraints: { min_urgent_resolved_pct: number; max_routine_backlog: number; min_timely_pct: number }
  pareto_frontier: ParetoItem[]
  held_out_pareto: ParetoItem[]
  recommended: ParetoItem | null
  infeasibility_note: string | null
  runtime_seconds: number
  capacity_ceiling?: { validation: Record<string, number | null>; test: Record<string, number | null>; note: string }
}

export function Optimizer({ report, compare }: { report: Report; compare: (policy: string) => void }) {
  const [target, setTarget] = useState(90)
  const [maxRoutine, setMaxRoutine] = useState(3.0)
  const [minTimely, setMinTimely] = useState(50)
  const [extraTimely, setExtraTimely] = useState(8)
  const [extraLate, setExtraLate] = useState(3)
  const { busy, start, status, result: opt } = useStudy<OptResult>(report, 'optimizer')

  const chosen = report.validation.find((t) => t.worst >= target)
  const scores = report.policies.find((p) => p.key === chosen?.key)?.scenarios
  const worst = scores && Math.min(...Object.values(scores).map((s) => s.resolved))

  const runPareto = () =>
    start({
      min_urgent_resolved_pct: target,
      max_routine_backlog: maxRoutine,
      min_timely_pct: minTimely,
      eval_shifts: 40,
      extra_pairs: [[extraTimely, extraLate]]
    })

  return (
    <>
      <section className="panel copy">
        <h2>Find the smallest late bonus</h2>
        <p>
          Give four extra points for urgent work finished within{' '}
          {report.manifest?.configuration.environment.deadline_minutes ?? 60} minutes. How much should finishing a late
          ticket be worth?
        </p>
        <label className="target">
          Minimum urgent completion across all workloads <b>{target}%</b>
          <input type="range" min="0" max="100" value={target} onChange={(e) => setTarget(+e.target.value)} />
        </label>
        {report.validation.map((t) => (
          <div className="track" key={t.key}>
            <span>+{t.bonus} points</span>
            <div>
              <i style={{ width: t.worst + '%' }} className={chosen === t ? 'best' : ''} />
              <em style={{ left: target + '%' }} />
            </div>
            <b>{t.worst.toFixed(2)}%</b>
          </div>
        ))}
        <div className="note">
          Bars show the lowest completion rate across four validation workloads. The line marks the selected target.
        </div>
      </section>
      <section className="panel copy">
        {chosen && worst !== undefined ? (
          <>
            <h2>Selected late bonus: +{chosen.bonus}</h2>
            <p>
              Validation minimum: {chosen.worst.toFixed(2)}%. The lowest rate on held-out shifts was{' '}
              <b>{worst.toFixed(2)}%</b>. The policy {worst >= target ? 'met' : 'missed'} your target on the test set.
            </p>
            <p>
              The busiest validation workload by routine backlog left up to {chosen.routine.toFixed(2)} routine tickets
              per shift on average.
            </p>
            <button className="primary" onClick={() => compare(chosen.key)}>
              Compare against closure count
            </button>
          </>
        ) : (
          <>
            <h2>No tested bonus reaches {target}%</h2>
            <p>
              Each policy fell short on at least one validation workload. The best worst-case completion rate was{' '}
              {Math.max(...report.validation.map((t) => t.worst)).toFixed(2)}%.
            </p>
          </>
        )}
        <div className="note">
          The prespecified threshold is 90%. Any other threshold is an exploratory choice after seeing results.
        </div>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Multi-objective Pareto incentive optimizer</h2>
              <p>
                Search (on-time, late) bonus pairs on validation shifts with explicit constraints and verify Pareto
                candidates on held-out test shifts.
              </p>
            </div>
            <div className="tools">
              <label>
                Max routine
                <input
                  type="number"
                  min={0}
                  max={500}
                  step={0.5}
                  value={maxRoutine}
                  onChange={(e) => setMaxRoutine(Number(e.target.value))}
                  style={{ width: 72, marginLeft: 6 }}
                />
              </label>
              <label>
                Min timely %
                <input
                  type="number"
                  min={0}
                  max={100}
                  step={5}
                  value={minTimely}
                  onChange={(e) => setMinTimely(Number(e.target.value))}
                  style={{ width: 72, marginLeft: 6 }}
                />
              </label>
              <label>
                Extra on-time bonus
                <input
                  type="number"
                  min={0}
                  max={8}
                  value={extraTimely}
                  onChange={(e) => setExtraTimely(+e.target.value)}
                />
              </label>
              <label>
                Extra late adjustment
                <input
                  type="number"
                  min={-8}
                  max={8}
                  value={extraLate}
                  onChange={(e) => setExtraLate(+e.target.value)}
                />
              </label>
              <button className="primary" disabled={busy} onClick={runPareto}>
                <Play size={14} /> {busy ? 'Optimizing…' : 'Compute Pareto frontier'}
              </button>
            </div>
          </div>
          {status}
          {opt && (
            <>
              <p>
                Saved thresholds · Urgent ≥ {opt.constraints.min_urgent_resolved_pct}% · Routine ≤{' '}
                {opt.constraints.max_routine_backlog} · Timely ≥ {opt.constraints.min_timely_pct}%
              </p>
              {opt.infeasibility_note && <p className="error">{opt.infeasibility_note}</p>}
              {opt.capacity_ceiling && <details><summary>Optimistic capacity feasibility bounds</summary>
                <p>{opt.capacity_ceiling.note}</p>
                <div className="tablewrap"><table><thead><tr><th>Test workload</th><th>Upper ceiling</th><th>Requested target achievable by capacity bound</th></tr></thead>
                  <tbody>{Object.entries(opt.capacity_ceiling.test).map(([key, value]) => <tr key={key}><td>{key}</td>
                    <td>{value == null ? '—' : value.toFixed(2) + '%'}</td><td>{value == null ? '—' : value < opt.constraints.min_urgent_resolved_pct ? 'Below target' : 'Not ruled out'}</td></tr>)}</tbody>
                </table></div>
              </details>}
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>Bonus Pair</th>
                      <th>Val Worst Urgent</th>
                      <th>Test Worst Urgent</th>
                      <th>Test Mean Timely</th>
                      <th>Test Max Routine</th>
                      <th>Test Feasible</th>
                      <th>All seeds feasible</th>
                    </tr>
                  </thead>
                  <tbody>
                    {opt.pareto_frontier.map((v, i) => {
                      const t = opt.held_out_pareto[i]
                      return (
                        <tr key={v.key} className={opt.recommended?.key === v.key ? 'selected' : ''}>
                          <td>
                            <b>
                              +{v.timely_bonus} / {v.overdue_bonus >= 0 ? '+' : ''}
                              {v.overdue_bonus}
                            </b>
                          </td>
                          <td>{v.worst_urgent_resolved.toFixed(1)}%</td>
                          <td>{t.worst_urgent_resolved.toFixed(1)}%</td>
                          <td>{t.mean_timely_pct.toFixed(1)}%</td>
                          <td>{t.max_routine_backlog.toFixed(2)}</td>
                          <td>{t.feasible_on_test ? 'Yes' : 'No'}</td>
                          <td>{t.robust_feasible == null ? '—' : t.robust_feasible ? 'Yes' : 'No'}
                            {t.per_seed_feasible && <small>{t.per_seed_feasible.filter(Boolean).length}/{t.per_seed_feasible.length} seeds</small>}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
              <p className="note">
                Runtime: {opt.runtime_seconds.toFixed(2)}s. Selection uses validation workloads only.
              </p>
            </>
          )}
        </section>
      )}
    </>
  )
}
