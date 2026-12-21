import { useState } from 'react'
import { Play } from 'lucide-react'
import { windowFor, type Report, type Scenario } from '../types'
import { PolicySelect } from '../components/forms/PolicySelect'
import { Legend } from '../components/charts/Legend'
import { Trend } from '../components/charts/Trend'
import { api, online } from '../services/api'

type WMBenchmark = {
  models: {
    model: string
    name: string
    train_seconds: number
    id_1step: { urgent_mae: number; urgent_rmse: number; routine_mae: number; throughput_mae: number }
    ood_1step: { urgent_mae: number; urgent_rmse: number }
    id_2step_urgent_mae: number
    coverage_90_id: { overall_coverage: number }
    coverage_90_ood: { overall_coverage: number }
  }[]
  note: string
}

export function WorldModel({ report, scenario }: { report: Report; scenario: Scenario }) {
  const [key, setKey] = useState('deadline')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [bench, setBench] = useState<WMBenchmark | null>(null)

  const m = report.policies.find(p => p.key === key)!.scenarios[scenario]
  const actual = m.curve.filter((_, i) => i % 6 === 0)

  async function runBenchmark() {
    setBusy(true)
    setError('')
    try {
      const data = await api<WMBenchmark>('/api/predictions/benchmark', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          policy_key: key === 'priority' ? 'priority' : 'deadline',
          seed: report.settings.seed,
          train_shifts: 80,
          eval_shifts: 40
        })
      })
      setBench(data)
    } catch (e) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <section className="panel">
        <div className="row wrap">
          <div>
            <h2>Urgent backlog one hour ahead</h2>
            <p>Average number of open urgent tickets</p>
          </div>
          <PolicySelect title="Forecast policy" selected={key} onChange={setKey} rows={report.policies} />
        </div>
        <div className="separate">
          <Legend a="Forecast" b="Simulator" />
        </div>
        <Trend
          first={[0, ...m.predicted]}
          second={actual}
          firstName="Forecast"
          secondName="Simulator"
          burst={windowFor(report, scenario)}
        />
        <div className="insight">
          Mean absolute error: {m.mae.toFixed(3)} tickets. Carrying the last observation forward: {m.naive.toFixed(3)}.{' '}
          {m.mae < m.naive
            ? 'The learned model was more accurate.'
            : m.mae === m.naive
              ? 'The two methods tied.'
              : 'The persistence baseline was more accurate.'}
        </div>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Multi-dimensional world model benchmark</h2>
              <p>
                Compare Persistence, Multi-output Ridge, Histogram GBDT, and Sequence GRU on 4-target state prediction,
                2-hour rollout error, OOD surge error, and 90% conformal uncertainty coverage.
              </p>
            </div>
            <button className="primary" disabled={busy} onClick={runBenchmark}>
              <Play size={14} /> {busy ? 'Benchmarking models…' : 'Run world model benchmark'}
            </button>
          </div>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {bench && (
            <>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>Model</th>
                      <th>ID Urgent MAE</th>
                      <th>ID 2-Step MAE</th>
                      <th>OOD Urgent MAE</th>
                      <th>ID 90% Cov.</th>
                      <th>OOD 90% Cov.</th>
                      <th>Train Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bench.models.map(row => (
                      <tr key={row.model}>
                        <td>
                          <b>{row.name}</b>
                        </td>
                        <td>{row.id_1step.urgent_mae.toFixed(3)}</td>
                        <td>{row.id_2step_urgent_mae.toFixed(3)}</td>
                        <td>{row.ood_1step.urgent_mae.toFixed(3)}</td>
                        <td>{(row.coverage_90_id.overall_coverage * 100).toFixed(1)}%</td>
                        <td>{(row.coverage_90_ood.overall_coverage * 100).toFixed(1)}%</td>
                        <td>{row.train_seconds.toFixed(2)}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="note">{bench.note}</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
