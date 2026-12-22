import { useState } from 'react'
import { NumberField } from '../components/forms/NumberField'
import { PolicySelect } from '../components/forms/PolicySelect'
import type { DraftProps } from './Environment'
import type { Report, Scenario, Settings } from '../types'

export function AgentLab({
  draft,
  update,
  next,
  report,
  scenario
}: DraftProps & { report: Report; scenario: Scenario }) {
  const [key, setKey] = useState('custom')
  const policy = report.policies.find((p) => p.key === key)!
  function change(k: keyof Settings, value: number) {
    update({ ...draft, settings: { ...draft.settings, [k]: value } })
  }
  return (
    <>
      <form
        className="panel copy"
        onSubmit={(e) => {
          e.preventDefault()
          next()
        }}
      >
        <h2>Training configuration</h2>
        <p>
          {draft.environment.num_agents ?? 2} tabular Q-learning agents. Fixed scheduling policies are evaluated without
          training.
        </p>
        <div className="fields">
          <NumberField
            label="Random seed"
            min={1}
            max={999999}
            value={draft.settings.seed}
            onChange={(v) => change('seed', v)}
          />
          <NumberField
            label="Training shifts per seed"
            min={100}
            max={5000}
            value={draft.settings.training}
            onChange={(v) => change('training', v)}
          />
          <NumberField
            label="Independent training seeds"
            min={1}
            max={5}
            value={draft.settings.runs}
            onChange={(v) => change('runs', v)}
          />
          <NumberField
            label="Test shifts per scenario"
            min={50}
            max={1000}
            value={draft.settings.evaluation}
            onChange={(v) => change('evaluation', v)}
          />
        </div>
        <button className="primary">Continue to reward designer</button>
      </form>
      <section className="panel results">
        <div className="row wrap">
          <div>
            <h2>Results by training seed</h2>
            <p>Active report, selected workload. Fixed rules have one evaluation.</p>
          </div>
          <PolicySelect rows={report.policies} selected={key} onChange={setKey} title="Agent policy" />
        </div>
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Evaluation</th>
                <th>Urgent resolved</th>
                <th>Urgent on time</th>
                <th>Routine left / shift</th>
                <th>Closed / shift</th>
              </tr>
            </thead>
            <tbody>
              {policy.scenarios[scenario].seedResults.map((m, i) => (
                <tr key={i}>
                  <td>
                    {policy.key === 'fifo' || policy.key === 'priority' ? 'Fixed rule' : 'Training seed ' + (i + 1)}
                  </td>
                  <td>{m.resolved.toFixed(1)}%</td>
                  <td>{m.timely.toFixed(1)}%</td>
                  <td>{m.routine.toFixed(2)}</td>
                  <td>{m.closed.toFixed(2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
