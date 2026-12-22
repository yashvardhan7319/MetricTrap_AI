import { JobLog } from '../components/common/JobLog'
import { useEffect, useState } from 'react'
import reference from '../../../artifacts/experiments/reference/report.json'
import { api, online } from '../services/api'
import { cancelExperiment } from '../services/experiments'
import type { Report } from '../types'
import type { RunRecord } from '../types/config'

type StudyRow = RunRecord & { kind: string; policy_key: string }
type StudyResult<T> = {
  result: T
  manifest: {
    run_id: string
    study: { training_shifts: number; runs: number; eval_shifts: number; algorithms: string[] }
  }
}

export function useStudy<T>(report: Report, kind: string, policy = 'deadline') {
  const parent = report.manifest?.run_id ?? (report === reference ? 'reference' : '')
  const [job, setJob] = useState<StudyRow>()
  const [saved, setSaved] = useState<StudyResult<T>>()
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')
  const [loadError, setLoadError] = useState('')
  const [refresh, setRefresh] = useState(0)
  const [selection, setSelection] = useState('')
  const [history, setHistory] = useState<StudyRow[]>([])
  const identity = parent + '/' + kind + '/' + policy
  const [loaded, setLoaded] = useState('')
  const current =
    loaded === identity && (!selection || job?.id === selection || !history.some((r) => r.id === selection))
  const busy = submitting || (current && ['queued', 'running', 'cancelling'].includes(job?.status ?? ''))

  useEffect(() => {
    if (!online || !parent) return
    let timer: ReturnType<typeof setTimeout>
    let consecutiveFailures = 0
    const controller = new AbortController()
    const signal = controller.signal
    async function load() {
      try {
        const rows = await api<StudyRow[]>('/api/studies/' + encodeURIComponent(parent) + '?kind=' + kind, { signal })
        if (signal.aborted) return
        const matching = rows.filter((r) => r.policy_key === policy)
        const row = matching.find((r) => r.id === selection) ?? matching[0]
        setHistory(matching)
        setJob(row)
        setLoaded(identity)
        setSaved(undefined)
        if (row?.status === 'completed') {
          const data = await api<StudyResult<T>>('/api/runs/' + row.id + '/report', { signal })
          if (!signal.aborted) setSaved(data)
        } else if (row && ['running', 'queued', 'cancelling'].includes(row.status)) {
          timer = setTimeout(load, 1000)
        }
        if (!signal.aborted) {
          consecutiveFailures = 0
          setLoadError('')
        }
      } catch (err) {
        if (signal.aborted) return
        consecutiveFailures += 1
        setLoadError('Unable to refresh analysis. ' + String(err))
        // A brief connection failure should not abandon a saved background job.
        timer = setTimeout(load, Math.min(1000 * consecutiveFailures, 5000))
      }
    }
    void load()
    return () => {
      controller.abort()
      clearTimeout(timer)
    }
  }, [identity, kind, parent, policy, refresh, selection])
  async function start(options: object = {}) {
    if (!parent) {
      setError('Open a saved experiment or queue this legacy preview first.')
      return
    }
    setSubmitting(true)
    setError('')
    try {
      const created = await api<StudyRow>('/api/studies', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ parent, kind, policy_key: policy, ...options })
      })
      const row = { ...created, kind, policy_key: policy }
      setJob(row)
      setHistory((previous) => [row, ...previous.filter((item) => item.id !== row.id)])
      setSelection(created.id)
      setLoaded(identity)
      setSaved(undefined)
      setRefresh((n) => n + 1)
    } catch (err) {
      setError(String(err))
    } finally {
      setSubmitting(false)
    }
  }
  const status = (
    <>
      {current && job && (
        <div className="tools study" role="status">
          <select aria-label="Saved analysis" value={job.id} onChange={(e) => setSelection(e.target.value)}>
            {history.map((r) => (
              <option key={r.id} value={r.id}>
                {new Date(r.created).toLocaleString()} · {r.status}
              </option>
            ))}
          </select>
          <span>{job.error || job.stage}</span>
          <JobLog key={job.id} job={job} />
          {saved && !['reliability', 'validation'].includes(kind) && (
            <span>
              {saved.manifest.study.eval_shifts} test shifts per condition
              {['tournament', 'optimizer'].includes(kind) &&
                ' / ' +
                  saved.manifest.study.training_shifts +
                  ' training shifts per seed / ' +
                  saved.manifest.study.runs +
                  ' seeds'}
              {kind === 'forecast' &&
                ' / ' + saved.manifest.study.training_shifts + ' forecast training shifts per condition'}
            </span>
          )}
          {['cancelled', 'interrupted', 'failed'].includes(job.status) && (
            <button
              className="secondary"
              disabled={busy}
              onClick={async () => {
                try {
                  const previous = await api<{ configuration: object }>('/api/runs/' + job.id)
                  await start(previous.configuration)
                } catch (err) {
                  setError(String(err))
                }
              }}
            >
              Retry analysis
            </button>
          )}
          {['queued', 'running'].includes(job.status) && (
            <button
              className="secondary"
              onClick={() =>
                cancelExperiment(job.id)
                  .then(() => setRefresh((n) => n + 1))
                  .catch((e) => setError(String(e)))
              }
            >
              Cancel analysis
            </button>
          )}
          {saved && (
            <a className="secondary" download={kind + '-' + job.id + '.json'} href={'/api/runs/' + job.id + '/report'}>
              Analysis JSON
            </a>
          )}
          {saved && ['tournament', 'reliability', 'analytics'].includes(kind) && (
            <a className="secondary" download={'models-' + job.id + '.json'} href={'/api/runs/' + job.id + '/models'}>
              Checkpoints
            </a>
          )}
        </div>
      )}
      {(error || loadError) && (
        <p className="error" role="alert">
          {error || loadError}
        </p>
      )}
    </>
  )
  return {
    busy,
    start,
    status,
    result: current ? saved?.result : undefined,
    manifest: current ? saved?.manifest : undefined
  }
}
