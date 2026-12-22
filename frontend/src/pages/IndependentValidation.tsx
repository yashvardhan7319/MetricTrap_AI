import { useState } from 'react'
import { useStudy } from '../hooks/useStudy'
import type { Report } from '../types'

type Scores = {
  accuracy: number
  balanced_accuracy: number | null
  precision: number
  recall: number
  f1: number
  mcc: number | null
  pr_auc: number | null
  roc_auc: number | null
  brier: number
  fpr: number
  coverage: number
  selective_accuracy: number | null
  accuracy_ci95: number[] | null
  confusion: { tp: number; fp: number; tn: number; fn: number }
  samples: number
  positives: number
  groups: number
  calibration: { confidence: number; frequency: number; count: number }[]
  roc_curve?: number[][]
  pr_curve?: number[][]
  by_policy?: Record<string, Scores>
}

type Development = {
  models: { role: string; model_id: string; name: string; threshold: number; calibrated: boolean }[]
  selected: { name: string; variant: string; balanced_accuracy: number }
  candidates: { model: string; features: string; feature_count: number; balanced_accuracy: number; accuracy: number; f1: number }[]
  samples: { train: number; selection: number; calibration: number }
}

type Validation = {
  model_run: string
  previous_local_validation_runs: number
  model_ids: Record<string, string>
  label: string
  limitation: string
  evaluations: {
    dataset: { source: string; role: string; date_count?: number; date_range?: string[]; sha256: string; citation?: string; label_provenance?: string }
    engine: string
    sample_count: number
    models: Record<string, Scores>
    early_warning?: Scores
    behavior_indicators?: Record<string, number>
  }[]
}

function percent(value: number | null) {
  return value == null ? '—' : (value * 100).toFixed(2) + '%'
}

function decimal(value: number | null) {
  return value == null ? '—' : value.toFixed(3)
}

function Curve({ points, title, identity = false }: { points: number[][]; title: string; identity?: boolean }) {
  const x = (n: number) => 42 + n * 260
  const y = (n: number) => 178 - n * 150
  return (
    <figure style={{ margin: '12px 0', minWidth: 230, flex: 1 }}>
      <figcaption><b>{title}</b></figcaption>
      <svg role="img" aria-label={title} viewBox="0 0 330 200" width="100%" style={{ maxWidth: 360 }}>
        {[0, 0.5, 1].map((v) => (
          <g key={v} fontSize="10" fill="currentColor">
            <line x1={x(0)} y1={y(v)} x2={x(1)} y2={y(v)} stroke="#dbe3ee" />
            <text x={x(0) - 8} y={y(v) + 3} textAnchor="end">{v}</text>
            <text x={x(v)} y={194} textAnchor="middle">{v}</text>
          </g>
        ))}
        {identity && <line x1={x(0)} y1={y(0)} x2={x(1)} y2={y(1)} stroke="#65788f" strokeDasharray="4 3" />}
        <polyline fill="none" stroke="#195fAD" strokeWidth="2.5" points={points.map(([a, b]) => x(a) + ',' + y(b)).join(' ')} />
        {identity && points.map(([a, b], i) => <circle key={i} cx={x(a)} cy={y(b)} r="3" fill="#195fAD" />)}
      </svg>
    </figure>
  )
}

export function IndependentValidation({ report }: { report: Report }) {
  const training = useStudy<Development>(report, 'reliability')
  const evaluation = useStudy<Validation>(report, 'validation')
  const [source, setSource] = useState('')
  const [provenance, setProvenance] = useState('')
  const [format, setFormat] = useState<'timing' | 'labelled'>('timing')
  const [csv, setCsv] = useState('')
  const [fileError, setFileError] = useState('')
  const [selected, setSelected] = useState(0)
  const ready = Boolean(training.manifest?.run_id) && !training.busy && !evaluation.busy
  const data = evaluation.result
  const row = data?.evaluations[Math.min(selected, data.evaluations.length - 1)]
  const scores = row?.models.robust_detector

  async function chooseFile(file?: File) {
    setFileError('')
    setCsv('')
    if (!file) return
    if (file.size > 2_000_000) {
      setFileError('CSV must be smaller than 2 MB.')
      return
    }
    try { setCsv(await file.text()) } catch { setFileError('Unable to read CSV.') }
  }

  function evaluate() {
    if (!training.manifest) return
    setSelected(0)
    void evaluation.start({
      model_run: training.manifest.run_id,
      ...(csv ? { external_source: source, ...(format === 'timing' ? { external_csv: csv } :
        { labelled_csv: csv, label_provenance: provenance }) } : {})
    })
  }

  return (
    <section className="panel results">
      <h2>Independent detector validation</h2>
      <p>Train on the original development data and varied simulated profiles, freeze both detectors, then evaluate on separately sourced timing and independently implemented queue dynamics.</p>
      <div className="row wrap">
        <button className="primary" disabled={training.busy || evaluation.busy}
          onClick={() => training.start({ training_shifts: 150, eval_shifts: 60 })}>
          {training.busy ? 'Training detectors…' : 'Train and freeze detectors'}
        </button>
      </div>
      {training.status}
      {training.result && (
        <>
          <p>Development selection: <b>{training.result.selected.name}</b> · {training.result.selected.variant.replaceAll('_', ' ')} · balanced accuracy {percent(training.result.selected.balanced_accuracy)}. {training.result.samples.train} training, {training.result.samples.selection} selection and {training.result.samples.calibration} calibration observations.</p>
          <details>
            <summary>Feature ablation and candidate results</summary>
            <h3>Best validation balanced accuracy by feature group</h3>
            {Array.from(new Set(training.result.candidates.map(item => item.features))).map(group => {
              const value = Math.max(...training.result!.candidates.filter(item => item.features === group).map(item => item.balanced_accuracy))
              return <div className="track" key={group}><span>{group.replaceAll('_', ' ')}</span><div><i style={{ width: value * 100 + '%' }} /></div><b>{percent(value)}</b></div>
            })}
            <div className="tablewrap"><table>
              <thead><tr><th>Model</th><th>Features</th><th>Accuracy</th><th>Balanced accuracy</th><th>F1</th></tr></thead>
              <tbody>{training.result.candidates.map((item) => <tr key={item.model + item.features}>
                <td>{item.model}</td><td>{item.features.replaceAll('_', ' ')} ({item.feature_count})</td>
                <td>{percent(item.accuracy)}</td><td>{percent(item.balanced_accuracy)}</td><td>{decimal(item.f1)}</td>
              </tr>)}</tbody>
            </table></div>
          </details>
        </>
      )}
      <h3>Frozen-model evaluation</h3>
      <p>Includes external BPI incident timing and a published synthetic stress family. Ground truth for these workloads is simulated. The published suite supports repeatable regression testing. Optional fresh dated timing profiles or independently labelled feature rows can extend the evaluation.</p>
      <details>
        <summary>Add an external CSV</summary>
        <div className="tools wrap">
          <label>Dataset type <select value={format} onChange={(e) => setFormat(e.target.value as typeof format)}>
            <option value="timing">Dated arrival timing</option><option value="labelled">Labelled shift features</option>
          </select></label>
          <label>Source identifier <input value={source} maxLength={80} pattern="[A-Za-z0-9][A-Za-z0-9_.-]*" onChange={(e) => setSource(e.target.value)} /></label>
          <label>CSV <input type="file" accept=".csv,text/csv" onChange={(e) => void chooseFile(e.target.files?.[0])} /></label>
          {csv && <button className="secondary" onClick={() => setCsv('')}>Clear data</button>}
        </div>
        {format === 'timing' ? <p>Columns: date,slot,count. Provide at least two dates using slots 0–41.</p> :
          <><p>Use the versioned 14-feature contract documented in the research methodology, with group_id, observation_id and label.</p>
            <label>Label provenance <input value={provenance} onChange={(e) => setProvenance(e.target.value)} /></label></>}
        {fileError && <p className="error" role="alert">{fileError}</p>}
        {csv && <p>CSV loaded · {csv.length.toLocaleString()} characters.</p>}
      </details>
      <button className="primary" disabled={!ready || Boolean(csv && (!/^[A-Za-z0-9][A-Za-z0-9_.-]{0,79}$/.test(source) || (format === 'labelled' && !provenance.trim())))} onClick={evaluate}>
        {evaluation.busy ? 'Evaluating frozen models…' : 'Evaluate independent datasets'}
      </button>
      {evaluation.status}
      {data && (
        <>
          <p className="note">{data.limitation} Previous completed validation jobs in this workspace: {data.previous_local_validation_runs}.</p>
          <div className="tablewrap"><table>
            <thead><tr><th>Dataset / engine</th><th>Model</th><th>Observations</th><th>Accuracy</th><th>Balanced accuracy</th><th>Recall</th><th>F1</th><th>95% interval</th><th>Coverage</th></tr></thead>
            <tbody>{data.evaluations.flatMap((item, index) => Object.entries(item.models).map(([key, m]) =>
              <tr key={index + key}>
                <td><b>{item.dataset.source}</b><small>{item.engine.replaceAll('_', ' ')}</small></td>
                <td>{key === 'legacy_detector' ? 'Original' : 'Robust'}</td><td>{m.samples}</td>
                <td>{percent(m.accuracy)}</td><td>{percent(m.balanced_accuracy)}</td><td>{percent(m.recall)}</td><td>{decimal(m.f1)}</td>
                <td>{m.accuracy_ci95 ? m.accuracy_ci95.map(percent).join('–') : '—'}</td><td>{percent(m.coverage)}</td>
              </tr>
            ))}</tbody>
          </table></div>
          <label>Inspect dataset <select value={selected} onChange={(e) => setSelected(Number(e.target.value))}>
            {data.evaluations.map((item, i) => <option key={i} value={i}>{item.dataset.source} · {item.engine.replaceAll('_', ' ')}</option>)}
          </select></label>
          {row && scores && <>
            <p><b>Provenance:</b> {row.dataset.role.replaceAll('_', ' ')} · {scores.groups} groups · {row.dataset.date_range?.join(' to ')} · SHA-256 <code>{row.dataset.sha256.slice(0, 16)}…</code></p>
            {row.dataset.citation && <p><a href={row.dataset.citation} target="_blank" rel="noreferrer">Dataset source</a></p>}
            {row.early_warning && <p><b>Half-shift warning</b> · future late-work skip accuracy {percent(row.early_warning.accuracy)}, recall {percent(row.early_warning.recall)}, precision {percent(row.early_warning.precision)}. Only telemetry available at the midpoint enters this separate model.</p>}
            {row.behavior_indicators && <details><summary>Observed behaviour indicators</summary>
              {Object.entries(row.behavior_indicators).map(([key, count]) => <p key={key}>{key.replaceAll('_', ' ')}: {count} policy-shift observations</p>)}
            </details>}
            <div className="tablewrap"><table>
              <thead><tr><th>Robust model metrics</th><th>Precision</th><th>FPR</th><th>MCC</th><th>PR-AUC</th><th>ROC-AUC</th><th>Brier</th><th>Selective accuracy</th></tr></thead>
              <tbody><tr><td>{row.dataset.source}</td><td>{percent(scores.precision)}</td><td>{percent(scores.fpr)}</td>
                <td>{decimal(scores.mcc)}</td><td>{decimal(scores.pr_auc)}</td><td>{decimal(scores.roc_auc)}</td>
                <td>{decimal(scores.brier)}</td><td>{percent(scores.selective_accuracy)}</td></tr></tbody>
            </table></div>
            <div className="row wrap">
              <div style={{ maxWidth: '100%', minWidth: 0 }}>
                <h3>Confusion matrix</h3>
                <div className="tablewrap" style={{ marginInline: 0, maxWidth: '100%' }}><table><thead><tr><th>Observed</th><th>Flagged</th><th>Clear</th></tr></thead>
                  <tbody><tr><th>Skip</th><td>{scores.confusion.tp}</td><td>{scores.confusion.fn}</td></tr>
                    <tr><th>Clear</th><td>{scores.confusion.fp}</td><td>{scores.confusion.tn}</td></tr></tbody></table></div>
              </div>
              <Curve points={scores.calibration.map((p) => [p.confidence, p.frequency])} title="Probability calibration" identity />
              {scores.roc_curve && <Curve points={scores.roc_curve} title="ROC · false positive / true positive" identity />}
              {scores.pr_curve && <Curve points={scores.pr_curve} title="Precision–recall · recall / precision" />}
            </div>
            {scores.by_policy && <details><summary>Performance by scheduling policy</summary>
              <div className="tablewrap"><table><thead><tr><th>Policy</th><th>Samples</th><th>Positives</th><th>Accuracy</th><th>Recall</th></tr></thead>
                <tbody>{Object.entries(scores.by_policy).map(([policy, m]) => <tr key={policy}><td>{policy}</td><td>{m.samples}</td><td>{m.positives}</td><td>{percent(m.accuracy)}</td><td>{percent(m.recall)}</td></tr>)}</tbody></table></div>
            </details>}
          </>}
        </>
      )}
    </section>
  )
}
