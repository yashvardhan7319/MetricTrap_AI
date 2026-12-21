import { labels, type Scenario } from '../types'

export function Settings({
  value,
  change,
  online
}: {
  value: Scenario
  change: (v: Scenario) => void
  online: boolean
}) {
  return (
    <section className="panel copy">
      <h2>Preferences</h2>
      <label className="setting-label">
        Default workload
        <select value={value} onChange={e => change(e.target.value as Scenario)}>
          {Object.entries(labels).map(([key, label]) => (
            <option value={key} key={key}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <p className="note">Applied when the dashboard is opened. Stored in your browser when available.</p>
      <h3>Execution mode</h3>
      <p>
        {online
          ? 'Local application. Experiments run on the Python FastAPI backend with SQLite persistence.'
          : 'Offline report. Training and saved server experiments require the Python application.'}
      </p>
    </section>
  )
}
