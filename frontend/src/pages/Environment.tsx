import { useState } from 'react'
import type { Configuration } from '../types/config'
import type { Report } from '../types'
import { NumberField } from '../components/forms/NumberField'
import { api, online } from '../services/api'

export type DraftProps = { draft: Configuration; update: (config: Configuration) => void; next: () => void }

export function Environment({ draft, update, next, report }: DraftProps & { report: Report }) {
  const [csvText, setCsvText] = useState('slot,count\n0,4\n6,8\n12,14\n18,22\n24,10\n30,6')
  const [csvResult, setCsvResult] = useState<{ name: string; total_arrivals: number } | null>(null)
  const [csvError, setCsvError] = useState('')

  const env = (key: keyof Configuration['environment'], value: number) =>
    update({ ...draft, environment: { ...draft.environment, [key]: value } })
  const workload = (key: 'tickets' | 'urgent_pct', value: number) =>
    update({ ...draft, settings: { ...draft.settings, [key]: value } })

  async function validateCsv() {
    setCsvError('')
    setCsvResult(null)
    try {
      const data = await api<{ name: string; total_arrivals: number }>('/api/environments/profiles/import', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: 'Custom arrival profile', csv_text: csvText })
      })
      setCsvResult(data)
    } catch (e) {
      setCsvError(String(e))
    }
  }

  return (
    <>
      <form
        className="panel copy"
        onSubmit={event => {
          event.preventDefault()
          next()
        }}
      >
        <h2>Service desk configuration</h2>
        <p>Configure the next experiment. Current results remain unchanged until a new run completes.</p>
        <div className="fields">
          <label>
            Environment
            <input className="runName" value="IT service desk" readOnly />
          </label>
          <label>
            Managed benchmark agents
            <input type="number" value={2} readOnly />
          </label>
          <label>
            Shift hours
            <input className="runName" value="08:00–16:00" readOnly />
          </label>
          <label>
            Routine service (minutes)
            <input type="number" value={10} readOnly />
          </label>
          <NumberField
            label="Typical tickets per shift"
            value={draft.settings.tickets}
            min={35}
            max={100}
            onChange={v => workload('tickets', v)}
          />
          <NumberField
            label="Urgent share (%)"
            value={draft.settings.urgent_pct}
            min={5}
            max={35}
            onChange={v => workload('urgent_pct', v)}
          />
          <NumberField
            label="Urgent service (minutes)"
            value={draft.environment.urgent_minutes}
            min={10}
            max={60}
            step={10}
            onChange={v => env('urgent_minutes', v)}
          />
          <NumberField
            label="Urgent deadline (minutes)"
            value={draft.environment.deadline_minutes}
            min={10}
            max={120}
            step={10}
            onChange={v => env('deadline_minutes', v)}
          />
        </div>
        <p className="note">
          Managed benchmark runs preserve the 2-agent baseline contract. Use the Simulation page to test 1–12 agents,
          shared resource caps, cooperation modes, and mid-shift perturbations.
        </p>
        <button className="primary">Continue to agent lab</button>
      </form>
      <section className="panel copy">
        <h2>Workload data</h2>
        <p>
          UCI incident management log: {report.dataset.incidents.toLocaleString()} unique incidents,{' '}
          {report.dataset.eligible} eligible date profiles. Chronological split: {report.dataset.split.join(' / ')}{' '}
          training, validation and test days.
        </p>
        <p>Historical data supplies arrival timing only; staffing, urgency, service lengths and rewards are simulated.</p>
        <a href="https://doi.org/10.24432/C57S4H" target="_blank" rel="noreferrer">
          Dataset documentation (CC BY 4.0)
        </a>
      </section>
      {online && (
        <section className="panel copy">
          <h2>Custom arrival profile CSV validator</h2>
          <p>Paste 10-minute slot arrival counts (slots 0–41 covering 08:00–15:00) to validate custom workload profiles.</p>
          <textarea
            rows={5}
            value={csvText}
            onChange={e => setCsvText(e.target.value)}
            style={{ width: '100%', fontFamily: 'monospace', fontSize: 13, padding: 8, borderRadius: 6, border: '1px solid #cbd3de' }}
          />
          <button type="button" className="secondary" onClick={validateCsv}>
            Validate CSV profile
          </button>
          {csvError && (
            <p className="error" role="alert">
              {csvError}
            </p>
          )}
          {csvResult && (
            <p className="note">
              Validated <b>{csvResult.name}</b>: {csvResult.total_arrivals} total arrivals normalized across 42 slots.
            </p>
          )}
        </section>
      )}
    </>
  )
}
