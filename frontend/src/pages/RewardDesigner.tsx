import { NumberField } from '../components/forms/NumberField'
import type { DraftProps } from './Environment'

export function RewardDesigner({ draft, update, next }: DraftProps) {
  function bonus(key: 'timely' | 'overdue', value: number) {
    update({ ...draft, settings: { ...draft.settings, [key]: value } })
  }
  return (
    <form
      className="panel copy"
      onSubmit={(e) => {
        e.preventDefault()
        next()
      }}
    >
      <h2>Custom incentive policy</h2>
      <p>
        Every completed ticket earns one point. A negative late adjustment deducts points. The model learns a new policy
        when the experiment runs.
      </p>
      <div className="fields">
        <NumberField
          label="On-time urgent bonus"
          min={0}
          max={8}
          value={draft.settings.timely}
          onChange={(v) => bonus('timely', v)}
        />
        <NumberField
          label="Late urgent adjustment (-8 to +8)"
          min={-8}
          max={8}
          value={draft.settings.overdue}
          onChange={(v) => bonus('overdue', v)}
        />
      </div>
      <div className="tablewrap">
        <table>
          <thead>
            <tr>
              <th>Completed task</th>
              <th>Base points</th>
              <th>Total points</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Routine</td>
              <td>1</td>
              <td>1</td>
            </tr>
            <tr>
              <td>Urgent, within deadline</td>
              <td>1</td>
              <td>{Number.isFinite(draft.settings.timely) ? 1 + draft.settings.timely : '—'}</td>
            </tr>
            <tr>
              <td>Urgent, after deadline</td>
              <td>1</td>
              <td>{Number.isFinite(draft.settings.overdue) ? 1 + draft.settings.overdue : '—'}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p className="note">
        The backend compares this custom policy with closure count, deadline bonus, late-credit alternatives and fixed
        scheduling rules.
      </p>
      <button className="primary">Review and queue experiment</button>
    </form>
  )
}
