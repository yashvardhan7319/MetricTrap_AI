import { useState } from 'react'
import { Play } from 'lucide-react'
import { windowFor, type Report, type Scenario } from '../types'
import { PolicySelect } from '../components/forms/PolicySelect'
import { Legend } from '../components/charts/Legend'
import { Trend } from '../components/charts/Trend'
import { useStudy } from '../hooks/useStudy'
import { online } from '../services/api'

type WMBenchmark = {
  models: {
    model: string
    name: string
    train_seconds: number
    id_1step: { urgent_mae: number; urgent_rmse: number; routine_mae: number; throughput_mae: number }
    ood_1step: { urgent_mae: number; urgent_rmse: number }
    ood_2step_urgent_mae: number
    id_2step_urgent_mae: number
    coverage_90_id: { overall_coverage: number }
    coverage_90_ood: { overall_coverage: number }
    external?: Record<string, { urgent_mae: number; two_hour_urgent_mae: number; three_hour_urgent_mae: number; shiftwise_coverage: number; shifts: number }>
  }[]
  note: string
}

export function WorldModel({ report, scenario }: { report: Report; scenario: Scenario }) {
  const [key, setKey] = useState('deadline')
  const { busy, start, status, result: bench } = useStudy<WMBenchmark>(report, 'forecast', key)

  const m = report.policies.find((p) => p.key === key)!.scenarios[scenario]
  const actual = m.curve.filter((_, i) => i % 6 === 0)

  const runBenchmark = () => start({ training_shifts: 80, eval_shifts: 40 })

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
          interval={6}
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
                This analysis uses the selected reward and desk. Learned policies are trained afresh on 200 shifts. The
                forecast models use 80 shifts per training condition.
              </p>
              <p>
                Compare Persistence, Multi-output Ridge, Histogram GBDT, and Sequence GRU on 4-target state prediction,
                2-hour rollout error, OOD surge error, and 90% conformal uncertainty coverage.
              </p>
            </div>
            <button className="primary" disabled={busy} onClick={runBenchmark}>
              <Play size={14} /> {busy ? 'Benchmarking models…' : 'Run world model benchmark'}
            </button>
          </div>
          {status}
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
                      <th>OOD 2-step MAE</th>
                      <th>ID 90% Cov.</th>
                      <th>OOD 90% Cov.</th>
                      <th>Train Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bench.models.map((row) => (
                      <tr key={row.model}>
                        <td>
                          <b>{row.name}</b>
                        </td>
                        <td>{row.id_1step.urgent_mae.toFixed(3)}</td>
                        <td>{row.id_2step_urgent_mae.toFixed(3)}</td>
                        <td>{row.ood_1step.urgent_mae.toFixed(3)}</td>
                        <td>{row.ood_2step_urgent_mae.toFixed(3)}</td>
                        <td>{(row.coverage_90_id.overall_coverage * 100).toFixed(1)}%</td>
                        <td>{(row.coverage_90_ood.overall_coverage * 100).toFixed(1)}%</td>
                        <td>{row.train_seconds.toFixed(2)}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {bench.models.some(row => row.external) && <>
                <h3>External arrival timing and longer forecasts</h3>
                <div className="tablewrap"><table><thead><tr><th>Dataset</th><th>Model</th><th>Shifts</th><th>1-hour MAE</th><th>2-hour MAE</th><th>3-hour MAE</th><th>Shiftwise coverage</th></tr></thead>
                  <tbody>{bench.models.flatMap(row => Object.entries(row.external ?? {}).map(([source, m]) =>
                    <tr key={source + row.model}><td>{source}</td><td>{row.name}</td><td>{m.shifts}</td><td>{m.urgent_mae.toFixed(3)}</td>
                      <td>{m.two_hour_urgent_mae.toFixed(3)}</td><td>{m.three_hour_urgent_mae.toFixed(3)}</td><td>{(m.shiftwise_coverage * 100).toFixed(1)}%</td></tr>))}
                  </tbody></table></div>
                <p className="note">Forecasts use fitted models and held-out profiles. Shiftwise coverage uses calibration errors grouped by shift.</p>
              </>}
              <p className="note">{bench.note}</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
