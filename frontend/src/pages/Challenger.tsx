import { useState } from 'react'
import { Play } from 'lucide-react'
import { clock, windowLabel, type Report } from '../types'
import { useStudy } from '../hooks/useStudy'
import { online } from '../services/api'

type ChallengerBench = {
  methods: {
    method: string
    name: string
    validation_budget: number
    best_scenario: {
      start_slot: number
      width_slots: number
      volume_scale: number
      urgent_slots: number
      absence: boolean
      resource_cap: number | null
    }
    validation_gap: number
    held_out_gap: number
    runtime_seconds: number
    external_gaps?: Record<string, number>
    repeated_search?: { seeds: number[]; mean_held_out_gap: number; range: number[] }
  }[]
  note: string
}

export function Challenger({ report, compare }: { report: Report; compare: () => void }) {
  const [index, setIndex] = useState(report.rounds.length - 1)
  const [budget, setBudget] = useState(144)
  const { busy, start, status, result: bench } = useStudy<ChallengerBench>(report, 'challenger')

  const chosen = report.rounds.at(-1)![0]
  const deadline = report.policies.find((p) => p.key === 'deadline')!.scenarios.challenge
  const priority = report.policies.find((p) => p.key === 'priority')!.scenarios.challenge
  const gap = deadline.left - priority.left

  const runComparison = () => start({ budget_evaluations: budget, eval_shifts: 40 })

  return (
    <>
      <section className="panel copy">
        <h2>Most challenging rush in validation · {windowLabel(chosen)}</h2>
        <p>
          The challenger redistributes urgent arrivals while keeping ticket counts, routine arrivals and staff order
          fixed. It searches for the biggest gap in unfinished urgent tickets between the deadline bonus and the
          urgent-first rule.
        </p>
        <p>
          Across held-out shifts, the deadline bonus left <b>{deadline.left.toFixed(2)}</b> urgent tickets open per
          shift. Urgent-first left <b>{priority.left.toFixed(2)}</b>. The difference was <b>{gap.toFixed(2)}</b>.
        </p>
        <button className="primary" onClick={compare}>
          Inspect the targeted surge
        </button>
      </section>
      <section className="panel results">
        <div className="row wrap">
          <h2>Challenger search</h2>
          <select aria-label="Search round" value={index} onChange={(e) => setIndex(+e.target.value)}>
            {report.rounds.map((r, i) => (
              <option key={i} value={i}>
                Round {i + 1} · {r.length} windows
              </option>
            ))}
          </select>
        </div>
        <p>Each round retains the half with the highest estimated cost and tests them on additional shifts.</p>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Surge window</th>
                <th>Shifts tested</th>
                <th>Extra urgent tickets left / shift</th>
              </tr>
            </thead>
            <tbody>
              {report.rounds[index].map((r, i) => (
                <tr key={i} className={i === 0 ? 'selected' : ''}>
                  <td>{windowLabel(r)}</td>
                  <td>{r.shifts}</td>
                  <td>{r.gap.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="note">
          The search uses validation shifts only. An early elimination can discard a harder window.
        </div>
      </section>

      {online && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>Equal-budget challenger method comparison</h2>
              <p>
                Compare Finite Grid, Random Search, and Adaptive Evolutionary Search across timing, volume, and urgent
                service-duration stressors under matched validation budgets.
              </p>
            </div>
            <label>
              Validation budget{' '}
              <input type="number" min={36} max={600} value={budget} onChange={(e) => setBudget(+e.target.value)} />
            </label>
            <button className="primary" disabled={busy || budget < 36 || budget > 600} onClick={runComparison}>
              <Play size={14} /> {busy ? 'Searching stressors…' : 'Compare challenger methods'}
            </button>
          </div>
          {status}
          {bench && (
            <>
              <div className="tablewrap">
                <table>
                  <thead>
                    <tr>
                      <th>Method</th>
                      <th>Val Budget</th>
                      <th>Discovered Stressor</th>
                      <th>Val Gap</th>
                      <th>Held-Out Gap</th>
                      <th>Time</th>
                    </tr>
                  </thead>
                  <tbody>
                    {bench.methods.map((m) => (
                      <tr key={m.method}>
                        <td>
                          <b>{m.name}</b>
                        </td>
                        <td>{m.validation_budget}</td>
                        <td>
                          {clock(m.best_scenario.start_slot)}–
                          {clock(m.best_scenario.start_slot + m.best_scenario.width_slots)} ·{' '}
                          {m.best_scenario.volume_scale}× urgent · {m.best_scenario.urgent_slots * 10}m
                          {m.best_scenario.absence && ' · A1 offline'}
                          {m.best_scenario.resource_cap && ' · cap 1'}
                        </td>
                        <td>{m.validation_gap.toFixed(3)}</td>
                        <td>{m.held_out_gap.toFixed(3)}</td>
                        <td>{m.runtime_seconds.toFixed(2)}s</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {bench.methods.some(method => method.repeated_search || method.external_gaps) && <>
                <h3>Search repeatability and external stress transfer</h3>
                <div className="tablewrap"><table><thead><tr><th>Method</th><th>Search seeds</th><th>Mean gap</th><th>Gap range</th><th>External gap (first seed)</th></tr></thead>
                  <tbody>{bench.methods.map(m => <tr key={m.method}><td>{m.name}</td>
                    <td>{m.repeated_search?.seeds.length ?? 1}</td><td>{(m.repeated_search?.mean_held_out_gap ?? m.held_out_gap).toFixed(3)}</td>
                    <td>{m.repeated_search?.range.map(x => x.toFixed(3)).join('–') ?? '—'}</td>
                    <td>{Object.entries(m.external_gaps ?? {}).map(([k, v]) => k + ' ' + v.toFixed(3)).join(' · ') || '—'}</td></tr>)}</tbody>
                </table></div>
              </>}
              <p className="note">{bench.note}</p>
            </>
          )}
        </section>
      )}
    </>
  )
}
