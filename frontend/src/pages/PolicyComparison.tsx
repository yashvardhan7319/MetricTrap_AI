import { ArrowRightLeft, CheckCircle2, Hourglass, ListChecks, Timer, ChartNoAxesCombined } from 'lucide-react'
import { describe, windowFor, type Report, type Scenario } from '../types'
import { PolicySelect } from '../components/forms/PolicySelect'
import { Legend } from '../components/charts/Legend'
import { Trend } from '../components/charts/Trend'

type Props = { report: Report; scenario: Scenario; left: string; right: string; choose: (a: string, b: string) => void }

export function PolicyComparison({ report, scenario, left, right, choose }: Props) {
  const row = (k: string) => report.policies.find(p => p.key === k)!
  const a = row(left)
  const b = row(right)
  const base = a.scenarios[scenario]
  const selected = b.scenarios[scenario]
  const metrics = [
    { label: 'Urgent resolved by shift end', field: 'resolved', icon: CheckCircle2, pct: true },
    { label: 'Urgent resolved on time', field: 'timely', icon: Timer, pct: true },
    { label: 'Routine tickets left', field: 'routine', icon: Hourglass, pct: false },
    { label: 'Tickets closed per shift', field: 'closed', icon: ListChecks, pct: false }
  ] as const
  const comparison = selected.resolved - base.resolved
  const extra = selected.routine - base.routine
  const movement = (change: number, precision: number) =>
    Math.abs(change) < 0.5 * Math.pow(10, -precision)
      ? 'no change'
      : Math.abs(change).toFixed(precision) + (change > 0 ? ' more' : ' fewer')

  return (
    <>
      <div className="pair">
        <span className="keymark a">A</span>
        <PolicySelect title="Policy A" rows={report.policies} selected={left} skip={right} onChange={v => choose(v, right)} />
        <button className="swap" title="Switch policies" aria-label="Switch policies" onClick={() => choose(right, left)}>
          <ArrowRightLeft size={15} />
        </button>
        <span className="keymark b">B</span>
        <PolicySelect title="Policy B" rows={report.policies} selected={right} skip={left} onChange={v => choose(left, v)} />
      </div>
      <div className="metrics">
        {metrics.map(m => {
          const d = selected[m.field] - base[m.field]
          const positive = m.field === 'routine' ? d < 0 : d > 0
          const digits = m.pct ? 1 : 2
          return (
            <div className="metric" key={m.field}>
              <div className="metricTitle">
                <span>{m.label}</span>
                <m.icon size={16} />
              </div>
              <div className="num">
                {selected[m.field].toFixed(digits)}
                {m.pct ? '%' : ''}
              </div>
              <div className="metricFoot">
                <span className={Math.abs(d) < 0.005 ? '' : positive ? 'up' : 'down'}>
                  {d > 0 ? '+' : ''}
                  {d.toFixed(digits)}
                  {m.pct ? ' pp' : ''}
                </span>
                vs. {base[m.field].toFixed(digits)}
                {m.pct ? '%' : ''} in A
              </div>
            </div>
          )
        })}
      </div>
      <section className="panel">
        <div className="row wrap">
          <div>
            <h2>Open urgent tickets</h2>
            <p>Average across simulated shifts{windowFor(report, scenario) ? ' · Shaded area shows the surge' : ''}</p>
          </div>
          <Legend a={a.name} b={b.name} />
        </div>
        <Trend first={base.curve} second={selected.curve} firstName={a.name} secondName={b.name} burst={windowFor(report, scenario)} />
        <div className="insight">
          <ChartNoAxesCombined size={17} />
          <span>
            <b>
              {b.name} vs. {a.name}
            </b>{' '}
            · Urgent completion {comparison > 0 ? '+' : ''}
            {comparison.toFixed(1)} percentage points. Routine tickets left per shift: {movement(extra, 2)}.
          </span>
        </div>
      </section>
      <section className="panel results">
        <h2>Policies under the same workload</h2>
        <p>Each closure earns one point. The two bonuses apply to urgent tickets.</p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Policy</th>
                <th>Closed / shift</th>
                <th>Urgent on time</th>
                <th>Urgent resolved</th>
                <th>Routine left</th>
              </tr>
            </thead>
            <tbody>
              {report.policies.map(p => {
                const m = p.scenarios[scenario]
                return (
                  <tr key={p.key} className={p.key === right ? 'selected' : ''}>
                    <td>
                      <b>{p.name}</b>
                      <small>{describe(p)}</small>
                    </td>
                    <td>{m.closed.toFixed(2)}</td>
                    <td>{m.timely.toFixed(1)}%</td>
                    <td>{m.resolved.toFixed(1)}%</td>
                    <td>{m.routine.toFixed(2)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <div className="note">
          Paired change in closures for {b.name} vs. closure count: {selected.paired[0].toFixed(2)} per shift (approx.
          95% interval {selected.paired[1].toFixed(2)} to {selected.paired[2].toFixed(2)}).
        </div>
      </section>
    </>
  )
}
