import { describe, type Policy, type Scenario } from '../../types'

export function PolicyTable({
  policies,
  scenario,
  selected
}: {
  policies: Policy[]
  scenario: Scenario
  selected?: string
}) {
  return (
    <div className="tablewrap">
      <table>
        <thead>
          <tr>
            <th>Policy</th>
            <th>Urgent resolved</th>
            <th>On time</th>
            <th>Routine left / shift</th>
            <th>Closed / shift</th>
          </tr>
        </thead>
        <tbody>
          {policies.map(policy => {
            const m = policy.scenarios[scenario]
            return (
              <tr key={policy.key} className={policy.key === selected ? 'selected' : ''}>
                <td>
                  <b>{policy.name}</b>
                  <small>{describe(policy)}</small>
                </td>
                <td>{m.resolved.toFixed(1)}%</td>
                <td>{m.timely.toFixed(1)}%</td>
                <td>{m.routine.toFixed(2)}</td>
                <td>{m.closed.toFixed(2)}</td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}
