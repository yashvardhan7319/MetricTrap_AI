import { useState } from 'react'
import { Play } from 'lucide-react'
import { PolicyTable } from '../components/tables/PolicyTable'
import { api, online } from '../services/api'
import type { Report, Scenario } from '../types'

type Standing = {
  algorithm: string
  name: string
  kind: string
  train_seconds: number
  seeds: number
  scenarios: Record<
    'typical' | 'burst' | 'volume',
    { resolved: number; timely: number; routine: number; closed: number; resolved_std?: number }
  >
}

type TournamentResult = {
  standings: Standing[]
  summary_note: string
}

export function ModelTournament({ report, scenario }: { report: Report; scenario: Scenario }) {
  const [sort, setSort] = useState<'resolved' | 'timely' | 'routine' | 'closed'>('resolved')
  const [trainShifts, setTrainShifts] = useState(200)
  const [runs, setRuns] = useState(2)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<TournamentResult | null>(null)

  const sorted = [...report.policies].sort(
    (a, b) => (sort === 'routine' ? 1 : -1) * (a.scenarios[scenario][sort] - b.scenarios[scenario][sort])
  )

  async function runTournament() {
    setBusy(true)
    setError('')
    try {
      const data = await api<TournamentResult>('/api/training/tournament', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          timely_bonus: report.settings.timely,
          overdue_bonus: report.settings.overdue,
          tickets: report.settings.tickets,
          urgent_pct: report.settings.urgent_pct,
          seed: report.settings.seed,
          training_shifts: trainShifts,
          eval_shifts: 60,
          runs
        })
      })
      setResult(data)
    } catch (e) {
      setError(String(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <section className="panel results">
        <div className="row wrap">
          <div>
            <h2>Active report policy standings</h2>
            <p>Independent Q-learning reward variants and rule baselines from the loaded experiment.</p>
          </div>
          <select aria-label="Rank policies by" value={sort} onChange={e => setSort(e.target.value as typeof sort)}>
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
                matched workloads under reward +{report.settings.timely}/+{report.settings.overdue}.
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
                  onChange={e => setTrainShifts(Number(e.target.value) || 200)}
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
                  onChange={e => setRuns(Number(e.target.value) || 2)}
                  style={{ width: 64, marginLeft: 6 }}
                />
              </label>
              <button className="primary" disabled={busy} onClick={runTournament}>
                <Play size={14} /> {busy ? 'Training algorithms…' : 'Run RL tournament'}
              </button>
            </div>
          </div>
          {error && (
            <p className="error" role="alert">
              {error}
            </p>
          )}
          {result && (
            <>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>Algorithm</th>
                      <th>Type</th>
                      <th>Burst Urgent Resolved</th>
                      <th>Seed Std (pp)</th>
                      <th>Burst On Time</th>
                      <th>Burst Routine Left</th>
                      <th>Train Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.standings.map(row => (
                      <tr key={row.algorithm}>
                        <td>
                          <b>{row.name}</b>
                        </td>
                        <td>{row.kind === 'rule_baseline' ? 'Fixed rule' : 'RL (from scratch)'}</td>
                        <td>{row.scenarios.burst.resolved.toFixed(1)}%</td>
                        <td>{row.scenarios.burst.resolved_std !== undefined ? row.scenarios.burst.resolved_std.toFixed(2) : '—'}</td>
                        <td>{row.scenarios.burst.timely.toFixed(1)}%</td>
                        <td>{row.scenarios.burst.routine.toFixed(2)}</td>
                        <td>{row.train_seconds.toFixed(2)}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <p className="note">{result.summary_note}</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
