import { useEffect, useRef, useState } from 'react'
import { DeskFields } from './DeskFields'
import { submitExperiment } from '../../services/experiments'
import type { Settings } from '../../types'
import type { Configuration } from '../../types/config'

const fields: [keyof Settings, string, number, number][] = [
  ['timely', 'On-time urgent bonus', 0, 8],
  ['overdue', 'Late urgent adjustment (-8 to +8)', -8, 8],
  ['tickets', 'Typical tickets per shift', 35, 500],
  ['urgent_pct', 'Urgent share (%)', 5, 35],
  ['seed', 'Random seed', 1, 999999],
  ['training', 'Training shifts per seed', 100, 5000],
  ['runs', 'Training seeds', 1, 5],
  ['evaluation', 'Test shifts per scenario', 50, 1000]
]

export function NewExperiment({
  initial,
  close,
  submitted
}: {
  initial: Configuration
  close: () => void
  submitted: () => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = dialog.current!
    el.showModal()
    return () => el.close()
  }, [])
  const [desk, setDesk] = useState(initial.environment)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const data = new FormData(event.currentTarget)
    const settings = Object.fromEntries(fields.map(([k]) => [k, Number(data.get(k))])) as Settings
    const environment = {
      ...desk,
      urgent_minutes: Number(data.get('urgent_minutes')),
      deadline_minutes: Number(data.get('deadline_minutes'))
    }
    setBusy(true)
    setError('')
    try {
      await submitExperiment({ name: String(data.get('name')), settings, environment })
      submitted()
    } catch (e) {
      setError(String(e))
      setBusy(false)
    }
  }
  return (
    <dialog
      ref={dialog}
      aria-labelledby="experiment-title"
      onCancel={(e) => {
        e.preventDefault()
        if (!busy) close()
      }}
    >
      <form onSubmit={submit} className="dialog copy">
        <div className="row">
          <h2 id="experiment-title">New experiment</h2>
          <button type="button" className="secondary compact" onClick={close} disabled={busy}>
            Close
          </button>
        </div>
        <div className="dialog-body">
          <label>
            Experiment name
            <input
              className="runName"
              name="name"
              required
              maxLength={80}
              pattern=".*\S.*"
              defaultValue={initial.name}
            />
          </label>
          <div className="fields">
            {fields.map(([key, label, min, max]) => (
              <label key={key}>
                {label}
                <input type="number" name={key} required min={min} max={max} defaultValue={initial.settings[key]} />
              </label>
            ))}
            <label>
              Urgent service (minutes)
              <input
                type="number"
                name="urgent_minutes"
                required
                min={10}
                max={60}
                step={10}
                defaultValue={initial.environment.urgent_minutes}
              />
            </label>
            <label>
              Urgent deadline (minutes)
              <input
                type="number"
                name="deadline_minutes"
                required
                min={10}
                max={120}
                step={10}
                defaultValue={initial.environment.deadline_minutes}
              />
            </label>
          </div>
          <DeskFields value={desk} update={setDesk} />
        </div>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        <button className="primary" disabled={busy}>
          {busy ? 'Submitting…' : 'Queue benchmark'}
        </button>
      </form>
    </dialog>
  )
}
