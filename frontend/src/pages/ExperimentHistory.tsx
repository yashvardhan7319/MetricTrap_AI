import { JobLog } from '../components/common/JobLog'
import { useState } from 'react'
import { useExperimentHistory } from '../hooks/useExperimentHistory'
import { cancelExperiment, getExperiment, getModels, getReport } from '../services/experiments'
import type { Configuration, RunRecord } from '../types/config'
import type { Run } from '../types'
import { download } from '../utils/exports'

export function ExperimentHistory({
  open,
  retry
}: {
  open: (run: Run) => void
  retry: (config: Configuration) => void
}) {
  const [offset, setOffset] = useState(0)
  const { rows, setRows, loaded, connectionError } = useExperimentHistory(offset)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState<string | null>(null)
  async function action(row: RunRecord, kind: 'open' | 'cancel' | 'retry' | 'models') {
    setError('')
    setBusy(row.id)
    try {
      if (kind === 'open') open({ name: row.name, data: await getReport(row.id) })
      else if (kind === 'cancel') {
        const current = await cancelExperiment(row.id)
        setRows((old) => old.map((r) => (r.id === row.id ? current : r)))
      } else if (kind === 'models') {
        const data = await getModels(row.id)
        download('metrictrap-models-' + row.id + '.json', JSON.stringify(data, null, 2), 'application/json')
      } else retry((await getExperiment(row.id)).configuration)
    } catch (e) {
      setError(String(e))
    } finally {
      setBusy(null)
    }
  }
  return (
    <section className="panel results">
      <h2>Saved experiments</h2>
      <p>
        Live stage information from the local worker. Completed runs remain available after reopening the application.
      </p>
      {(error || connectionError) && (
        <p role="alert" className="error">
          {error || connectionError}
        </p>
      )}
      {!loaded && !connectionError && <p role="status">Loading runs…</p>}
      {loaded && !rows.length && <p>No saved runs. Choose New experiment to start a benchmark.</p>}
      {loaded && rows.length > 0 && (
        <div className="tablewrap">
          <table>
            <thead>
              <tr>
                <th>Experiment</th>
                <th>Submitted</th>
                <th>Status</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, 10).map((row) => (
                <tr key={row.id}>
                  <td>
                    <b>{row.name}</b>
                    <small>{row.id.slice(0, 8)}</small>
                  </td>
                  <td>{new Date(row.created).toLocaleString()}</td>
                  <td>
                    <span className={'status status-' + row.status}>{row.status}</span>
                    <small>{row.error || row.stage}</small>
                    <JobLog job={row} />
                  </td>
                  <td>
                    <div className="table-actions">
                      {row.status === 'completed' ? (
                        <>
                          <button
                            className="secondary compact"
                            disabled={busy !== null}
                            onClick={() => action(row, 'open')}
                          >
                            Open result
                          </button>
                          <button
                            className="secondary compact"
                            disabled={busy !== null}
                            onClick={() => action(row, 'models')}
                          >
                            Models
                          </button>
                        </>
                      ) : ['running', 'queued'].includes(row.status) ? (
                        <button
                          className="secondary compact"
                          disabled={busy !== null}
                          onClick={() => action(row, 'cancel')}
                        >
                          Cancel
                        </button>
                      ) : row.status === 'cancelling' ? (
                        'Cancellation pending'
                      ) : (
                        <button
                          className="secondary compact"
                          disabled={busy !== null}
                          onClick={() => action(row, 'retry')}
                        >
                          Retry
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <div className="tools">
        {offset > 0 && (
          <button className="secondary" onClick={() => setOffset(offset - 10)}>
            Previous page
          </button>
        )}
        {rows.length > 10 && (
          <button className="secondary" onClick={() => setOffset(offset + 10)}>
            Next page
          </button>
        )}
      </div>
    </section>
  )
}
