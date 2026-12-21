import { ArrowRight, AlertTriangle } from 'lucide-react'
import { Metric } from '../components/common/Metric'
import { PolicyBars } from '../components/charts/PolicyBars'
import { PolicyTable } from '../components/tables/PolicyTable'
import { windowLabel, type Report, type Scenario } from '../types'

export function Overview({
  report,
  scenario,
  compare,
  challenge
}: {
  report: Report
  scenario: Scenario
  compare: () => void
  challenge: () => void
}) {
  const rows = ['deadline', 'custom', 'priority'].map(key => report.policies.find(p => p.key === key)!)
  const custom = rows[1].scenarios[scenario]
  const base = rows[0].scenarios[scenario]
  const delta = custom.resolved - base.resolved
  const colors = ['muted', 'accent', 'dark'] as const
  const chosen = report.rounds.at(-1)![0]

  return (
    <>
      <div className="metrics">
        <Metric
          label="Urgent completion"
          value={custom.resolved.toFixed(1) + '%'}
          note={(delta >= 0 ? '+' : '') + delta.toFixed(1) + ' pp vs. deadline bonus'}
        />
        <Metric
          label="Routine backlog"
          value={custom.routine.toFixed(2)}
          note="Tickets per shift · custom policy"
        />
        <Metric
          label="Urgent completion · targeted surge"
          value={rows[1].scenarios.challenge.resolved.toFixed(1) + '%'}
          note="Custom policy"
        />
        <Metric
          label="Test shifts"
          value={report.settings.evaluation.toLocaleString()}
          note="Per workload scenario"
        />
      </div>
      <div className="overview-charts">
        <section className="panel">
          <div className="row wrap">
            <div>
              <h2>Policy comparison</h2>
              <p>Urgent tickets resolved by shift end</p>
            </div>
            <button className="secondary compact" onClick={compare}>
              Compare <ArrowRight size={14} />
            </button>
          </div>
          <PolicyBars
            items={rows.map((p, i) => ({
              name: p.name,
              value: p.scenarios[scenario].resolved,
              color: colors[i]
            }))}
            max={100}
            suffix="%"
          />
        </section>
        <section className="panel">
          <h2>Routine backlog trade-off</h2>
          <p>Average tickets left per shift</p>
          <PolicyBars
            items={rows.map((p, i) => ({
              name: p.name,
              value: p.scenarios[scenario].routine,
              color: colors[i]
            }))}
            max={Math.max(1, Math.ceil(Math.max(...rows.map(p => p.scenarios[scenario].routine))))}
            digits={2}
          />
        </section>
      </div>
      <div className="overview-charts">
        <section className="panel results">
          <h2>Policy results</h2>
          <PolicyTable policies={rows} scenario={scenario} selected="custom" />
          <p className="note">All three policies are evaluated using the same workload conditions.</p>
        </section>
        <section className="panel copy">
          <h2>Challenger finding</h2>
          <div className="warning">
            <AlertTriangle size={18} />
            <div>
              <strong>{windowLabel(chosen)}</strong>
              <p>Hardest retained surge window on validation data.</p>
            </div>
          </div>
          <p>
            Deadline bonus resolved {rows[0].scenarios.challenge.resolved.toFixed(1)}% of urgent tickets during the
            targeted surge, compared with {rows[2].scenarios.challenge.resolved.toFixed(1)}% for urgent-first.
          </p>
          <button className="secondary" onClick={challenge}>
            View stress test <ArrowRight size={14} />
          </button>
        </section>
      </div>
    </>
  )
}
