import { useState } from 'react'
import { Play } from 'lucide-react'
import { PolicyTable } from '../components/tables/PolicyTable'
import { useStudy } from '../hooks/useStudy'
import { online } from '../services/api'
import type { Report, Scenario } from '../types'

type Standing = {
  algorithm: string
  name: string
  kind: string
  learning_curve: { shift: number; mean_reward: number }[]
  train_seconds: number
  seeds: number
  scenarios: Record<
    string,
    { resolved: number; timely: number; routine: number; closed: number; resolved_std?: number; urgent_gap_vs_priority_ci95?: number[] }
  >
}

type TournamentResult = {
  standings: Standing[]
  summary_note: string
  external_sources?: Record<string, { date_count: number }>
}

export function ModelTournament({ report, scenario }: { report: Report; scenario: Scenario }) {
  const [sort, setSort] = useState<'resolved' | 'timely' | 'routine' | 'closed'>('resolved')
  const [trainShifts, setTrainShifts] = useState(200)
  const [runs, setRuns] = useState(2)
  const [algorithms, setAlgorithms] = useState(['q_learning', 'double_dqn', 'ppo', 'mappo'])
  const { busy, start, status, result: result } = useStudy<TournamentResult>(report, 'tournament')

  const sorted = [...report.policies].sort(
    (a, b) => (sort === 'routine' ? 1 : -1) * (a.scenarios[scenario][sort] - b.scenarios[scenario][sort])
  )

  const runTournament = () => start({ training_shifts: trainShifts, runs, algorithms })

  return (
    <>
      <section className="panel results">
        <div className="row wrap">
          <div>
            <h2>Active report policy standings</h2>
            <p>Independent Q-learning reward variants and rule baselines from the loaded experiment.</p>
          </div>
          <select aria-label="Rank policies by" value={sort} onChange={(e) => setSort(e.target.value as typeof sort)}>
            <option value="resolved">Urgent completion</option>
            <option value="timely">On-time completion</option>
            <option value="routine">Lowest routine backlog</option>
            <option value="closed">Total throughput</option>
          </select>
        </div>
        <PolicyTable policies={sorted} scenario={scenario} selected={sorted[0].key} />
        <p className="note">Ranking changes with the chosen metric. Simpler rules often outperform learned models.</p>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Live RL algorithm tournament (from scratch)</h2>
              <p>
                Compare FIFO, Urgent-first, EDF, SJF, Tabular Q-learning, Double DQN, Independent PPO, and MAPPO on
                matched workloads under reward +{report.settings.timely}/{report.settings.overdue >= 0 ? '+' : ''}
                {report.settings.overdue}.
              </p>
            </div>
            <div className="tools">
              <label>
                Shifts
                <input
                  type="number"
                  min={50}
                  max={1000}
                  step={50}
                  value={trainShifts}
                  onChange={(e) => setTrainShifts(Number(e.target.value) || 200)}
                  style={{ width: 84, marginLeft: 6 }}
                />
              </label>
              <label>
                Seeds
                <input
                  type="number"
                  min={1}
                  max={3}
                  value={runs}
                  onChange={(e) => setRuns(Number(e.target.value) || 2)}
                  style={{ width: 64, marginLeft: 6 }}
                />
              </label>
              <button className="primary" disabled={busy || !algorithms.length} onClick={runTournament}>
                <Play size={14} /> {busy ? 'Training algorithms…' : 'Run RL tournament'}
              </button>
            </div>
          </div>
          <div className="tools choices">
            {['q_learning', 'double_dqn', 'ppo', 'mappo'].map((id) => (
              <label key={id}>
                <input
                  type="checkbox"
                  checked={algorithms.includes(id)}
                  onChange={(e) =>
                    setAlgorithms(e.target.checked ? [...algorithms, id] : algorithms.filter((a) => a !== id))
                  }
                />
                {id.replace('_', ' ').toUpperCase()}
              </label>
            ))}
          </div>
          {status}
          {result && (
            <>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>Algorithm</th>
                      <th>Type</th>
                      <th>Burst Urgent Resolved</th>
                      <th>Stress Urgent Resolved</th>
                      <th>Seed Std (pp)</th>
                      <th>Burst On Time</th>
                      <th>Burst Routine Left</th>
                      <th>Train Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.standings.map((row) => (
                      <tr key={row.algorithm}>
                        <td>
                          <b>{row.name}</b>
                        </td>
                        <td>{row.kind === 'rule_baseline' ? 'Fixed rule' : 'RL (from scratch)'}</td>
                        <td>{row.scenarios.burst.resolved.toFixed(1)}%</td>
                        <td>{row.scenarios.stress ? row.scenarios.stress.resolved.toFixed(1) + '%' : '—'}</td>
                        <td>
                          {row.scenarios.burst.resolved_std !== undefined
                            ? row.scenarios.burst.resolved_std.toFixed(2)
                            : '—'}
                        </td>
                        <td>{row.scenarios.burst.timely.toFixed(1)}%</td>
                        <td>{row.scenarios.burst.routine.toFixed(2)}</td>
                        <td>{row.train_seconds.toFixed(2)}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {Object.keys(result.external_sources ?? {}).length > 0 && (
                <>
                  <h3>Independent historical timing</h3>
                  <div className="tablewrap"><table>
                    <thead><tr><th>Dataset</th><th>Policy</th><th>Urgent resolved</th><th>Routine left</th><th>95% gap vs urgent-first (pp)</th></tr></thead>
                    <tbody>{Object.keys(result.external_sources ?? {}).flatMap(source => result.standings.map(row => {
                      const m = row.scenarios[source]
                      return <tr key={source + row.algorithm}><td>{source}</td><td>{row.name}</td><td>{m.resolved.toFixed(2)}%</td><td>{m.routine.toFixed(2)}</td>
                        <td>{m.urgent_gap_vs_priority_ci95?.map(v => v.toFixed(2)).join(' to ') ?? '—'}</td></tr>
                    }))}</tbody>
                  </table></div>
                  <p className="note">Frozen policies on matched simulated shifts using external incident arrival timing.</p>
                </>
              )}
              {result.standings[0]?.scenarios.stress && (
                <p className="note">
                  Stress uses a separate two-wave arrival profile, a 30-minute outage for agent A1 and capacity for one
                  urgent task at a time. Seed deviation refers to burst results.
                </p>
              )}
              <details>
                <summary>Training curves · mean reward across seeds</summary>
                {result.standings
                  .filter((row) => row.learning_curve.length)
                  .map((row) => (
                    <div key={row.algorithm}>
                      <h3>{row.name}</h3>
                      <div className="tablewrap">
                        <table>
                          <thead>
                            <tr>
                              {row.learning_curve.map((p) => (
                                <th key={p.shift}>Shift {p.shift}</th>
                              ))}
                            </tr>
                          </thead>
                          <tbody>
                            <tr>
                              {row.learning_curve.map((p) => (
                                <td key={p.shift}>{p.mean_reward}</td>
                              ))}
                            </tr>
                          </tbody>
                        </table>
                      </div>
                    </div>
                  ))}
              </details>
              <p className="note">{result.summary_note}</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
