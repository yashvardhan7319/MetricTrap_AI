import { useEffect, useState } from 'react'
import { api } from '../../services/api'
import type { RunRecord } from '../../types/config'

type Entry = Pick<RunRecord, 'status' | 'stage' | 'error'> & { recorded: string }

export function JobLog({ job }: { job: RunRecord }) {
  const [open, setOpen] = useState(false)
  const [entries, setEntries] = useState<Entry[]>([])
  const [error, setError] = useState('')
  useEffect(() => {
    if (!open) return
    const controller = new AbortController()
    const signal = controller.signal
    setError('')
    api<Entry[]>('/api/runs/' + job.id + '/events', { signal })
      .then((rows) => {
        if (!signal.aborted) setEntries(rows)
      })
      .catch((err) => {
        if (!signal.aborted) setError(String(err))
      })
    return () => controller.abort()
  }, [open, job.id, job.stage, job.status])
  return (
    <details className="job-log" onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary>Activity log</summary>
      {error && <p role="alert">{error}</p>}
      {open && !entries.length && !error && <span>Loading activity...</span>}
      <ol>
        {entries.map((entry, i) => (
          <li key={i}>
            <time dateTime={entry.recorded}>{new Date(entry.recorded).toLocaleTimeString()}</time> {entry.stage}{' '}
            {entry.error}
          </li>
        ))}
      </ol>
    </details>
  )
}
