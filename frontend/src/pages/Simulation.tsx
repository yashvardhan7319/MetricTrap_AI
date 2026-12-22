import { useStudy } from '../hooks/useStudy'
import { useEffect, useState, useRef } from 'react'
import { Play, Pause, RotateCcw, StepForward, RefreshCw } from 'lucide-react'
import { Trend } from '../components/charts/Trend'
import { Metric } from '../components/common/Metric'
import { backlogAt, requestShiftReplay } from '../services/simulation'
import { clock, windowFor, type Report, type Scenario } from '../types'
import type { ReplayTrace } from '../types/config'

const extraRules = [
  { key: 'edf', name: 'Earliest deadline (rule)' },
  { key: 'sjf', name: 'Shortest job first (rule)' }
]

export function Simulation({ report, scenario, online }: { report: Report; scenario: Scenario; online: boolean }) {
  const env = report.manifest?.configuration.environment
  const [shift, setShift] = useState(1)
  const [seedIndex, setSeedIndex] = useState(0)
  const [algorithm, setAlgorithm] = useState('')
  const request = useRef(0)
  const tournament = useStudy(report, 'tournament')
  const saved = tournament.manifest
  const [key, setKey] = useState('priority')
  const [slot, setSlot] = useState(0)
  const [playing, setPlaying] = useState(false)
  const [speed, setSpeed] = useState(1)
  const [numAgents, setNumAgents] = useState(env?.num_agents ?? 2)
  const [resourceCap, setResourceCap] = useState<number>(env?.max_concurrent_urgent ?? 0)
  const [extraUrgent, setExtraUrgent] = useState(0)
  const [offlineAgent, setOfflineAgent] = useState<number>(-1)
  const [coopMode, setCoopMode] = useState<'independent' | 'team_shared_bonus'>(env?.cooperation_mode ?? 'independent')
  const [selectedAgent, setSelectedAgent] = useState<number | null>(null)
  const [trace, setTrace] = useState<ReplayTrace | null>(null)
  const [traceError, setTraceError] = useState('')
  const [loadingTrace, setLoadingTrace] = useState(false)

  const reportPolicy = report.policies.find((p) => p.key === key)
  const baseline = report.policies.find((p) => p.key === 'deadline')!
  const isRule = ['priority', 'fifo', 'edf', 'sjf'].includes(key)
  const canReplaySelected = isRule || Boolean(report.manifest?.run_id || algorithm)
  const selectedStudy = key === 'custom' ? saved?.run_id : undefined
  const maxSlot = trace ? trace.slots : baseline.scenarios[scenario].curve.length - 1

  useEffect(() => {
    if (!playing) return
    const timer = setInterval(() => setSlot((old) => Math.min(old + 1, maxSlot)), 400 / speed)
    return () => clearInterval(timer)
  }, [playing, speed, maxSlot])

  useEffect(() => {
    if (slot >= maxSlot) setPlaying(false)
  }, [slot, maxSlot])

  useEffect(() => {
    request.current++
    setTrace(null)
    setPlaying(false)
    setSlot(0)
    setTraceError('')
    setLoadingTrace(false)
  }, [numAgents, resourceCap, extraUrgent, offlineAgent, coopMode, key, shift, seedIndex, algorithm, selectedStudy])
  useEffect(() => {
    setAlgorithm('')
    setSeedIndex(0)
  }, [selectedStudy])

  async function runLiveTrace() {
    if (!canReplaySelected) {
      setTraceError(
        'Learned Q-table replay requires a completed run with saved checkpoints. Choose a rule policy (Urgent first, Oldest first, EDF, SJF) or open a completed run from Experiment History.'
      )
      return
    }
    setTraceError('')
    const version = ++request.current
    setLoadingTrace(true)
    setPlaying(false)
    try {
      const result = await requestShiftReplay({
        policy_key: key,
        scenario,
        seed: report.settings.seed,
        tickets: report.settings.tickets,
        urgent_pct: report.settings.urgent_pct,
        num_agents: numAgents,
        agent_skills: numAgents === env?.num_agents ? env.agent_skills : null,
        urgent_minutes: env?.urgent_minutes ?? 30,
        deadline_minutes: env?.deadline_minutes ?? 60,
        max_concurrent_urgent: resourceCap > 0 ? resourceCap : null,
        cooperation_mode: coopMode,
        perturbation:
          extraUrgent > 0 || offlineAgent >= 0
            ? {
                start_slot: 18,
                width_slots: 6,
                extra_urgent: extraUrgent,
                extra_routine: 0,
                offline_agent: offlineAgent >= 0 && offlineAgent < numAgents ? offlineAgent : null
              }
            : (env?.perturbation ?? null),
        shift_index: shift - 1,
        seed_index: seedIndex,
        algorithm: algorithm || undefined,
        tournament_id: algorithm ? saved?.run_id : undefined,
        run_id: report.manifest?.run_id ?? null
      })
      if (version !== request.current) return
      setTrace(result)
      setSlot(0)
      setSelectedAgent(null)
    } catch (e) {
      if (version === request.current) setTraceError(String(e))
    } finally {
      if (version === request.current) setLoadingTrace(false)
    }
  }

  const currentFrame = trace ? trace.frames[Math.min(slot, trace.frames.length - 1)] : null
  const agentEvents = trace
    ? trace.events.filter((ev) =>
        selectedAgent === null ? ev.finish_tick <= slot : ev.agent === selectedAgent && ev.finish_tick <= slot
      )
    : []

  return (
    <>
      <section className="panel copy">
        <div className="row wrap">
          <div>
            <h2>Interactive 2D service-desk simulation</h2>
            <p>
              Inspect queues, multi-agent workstations, shared resource caps, and bounded mid-shift perturbations on
              deterministic seeded shifts.
            </p>
          </div>
          <select
            aria-label="Replay policy"
            value={key}
            onChange={(e) => {
              setKey(e.target.value)
              setNumAgents(env?.num_agents ?? 2)
              setOfflineAgent(-1)
              setAlgorithm('')
              setSeedIndex(0)
              setSlot(0)
              setPlaying(false)
              setTrace(null)
              setTraceError('')
            }}
          >
            {report.policies.map((p) => (
              <option key={p.key} value={p.key}>
                {p.name}
              </option>
            ))}
            {extraRules.map((r) => (
              <option key={r.key} value={r.key}>
                {r.name}
              </option>
            ))}
          </select>
        </div>

        {online && (
          <div className="sim-params">
            <label>
              Test shift
              <input
                type="number"
                min={1}
                max={report.settings.evaluation}
                value={shift}
                onChange={(e) => setShift(+e.target.value)}
              />
            </label>
            {!isRule && (
              <label>
                Training seed
                <select value={seedIndex} onChange={(e) => setSeedIndex(+e.target.value)}>
                  {Array.from({ length: algorithm ? (saved?.study.runs ?? 1) : report.settings.runs }, (_, i) => (
                    <option key={i} value={i}>
                      {report.settings.seed + 10000000 + i}
                    </option>
                  ))}
                </select>
              </label>
            )}
            {key === 'custom' && saved && (
              <label>
                Checkpoint
                <select
                  aria-label="Checkpoint"
                  value={algorithm}
                  onChange={(e) => {
                    setAlgorithm(e.target.value)
                    setSeedIndex(0)
                    setNumAgents(env?.num_agents ?? 2)
                  }}
                >
                  {report.manifest && <option value="">Experiment Q-learning</option>}
                  {!report.manifest && <option value="">Choose a trained model</option>}
                  {saved.study.algorithms.map((a) => (
                    <option key={a} value={a}>
                      Tournament · {a}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Agents ({numAgents})
              <input
                type="number"
                min={1}
                max={20}
                disabled={!isRule}
                value={numAgents}
                onChange={(e) => {
                  const count = Math.max(1, Math.min(20, Number(e.target.value) || 1))
                  setNumAgents(count)
                  if (offlineAgent >= count) setOfflineAgent(-1)
                }}
              />
            </label>
            <label>
              Urgent resource cap (0 = none)
              <input
                type="number"
                min={0}
                max={20}
                value={resourceCap}
                onChange={(e) => setResourceCap(Math.max(0, Math.min(20, Number(e.target.value) || 0)))}
              />
            </label>
            <label>
              11:00–12:00 extra urgent
              <input
                type="number"
                min={0}
                max={50}
                value={extraUrgent}
                onChange={(e) => setExtraUrgent(Math.max(0, Math.min(50, Number(e.target.value) || 0)))}
              />
            </label>
            <label>
              Offline agent (11:00–12:00)
              <select value={offlineAgent} onChange={(e) => setOfflineAgent(Number(e.target.value))}>
                <option value={-1}>None</option>
                {Array.from({ length: numAgents }, (_, i) => (
                  <option key={i} value={i}>
                    Agent A{i + 1}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Cooperation
              <select value={coopMode} onChange={(e) => setCoopMode(e.target.value as typeof coopMode)}>
                <option value="independent">Independent points</option>
                <option value="team_shared_bonus">Shared urgent bonus</option>
              </select>
            </label>
            <button
              className="primary"
              disabled={loadingTrace || shift < 1 || shift > report.settings.evaluation || !Number.isInteger(shift)}
              onClick={runLiveTrace}
            >
              <RefreshCw size={15} /> {loadingTrace ? 'Simulating…' : 'Run 2D shift simulation'}
            </button>
          </div>
        )}

        {key === 'custom' && tournament.status}
        <div className="replay-controls">
          <button
            className="primary"
            onClick={() => {
              if (slot >= maxSlot) setSlot(0)
              setPlaying(!playing)
            }}
          >
            {playing ? <Pause size={15} /> : <Play size={15} />}{' '}
            {playing ? 'Pause' : slot > 0 && slot < maxSlot ? 'Resume' : 'Start'}
          </button>
          <button
            className="secondary"
            onClick={() => {
              setPlaying(false)
              setSlot(0)
            }}
          >
            <RotateCcw size={15} /> Reset
          </button>
          <button
            className="secondary"
            onClick={() => {
              setPlaying(false)
              setSlot((old) => Math.min(maxSlot, old + 1))
            }}
            disabled={slot >= maxSlot}
          >
            <StepForward size={15} /> Step
          </button>
          <select aria-label="Replay speed" value={speed} onChange={(e) => setSpeed(Number(e.target.value))}>
            <option value={0.5}>0.5×</option>
            <option value={1}>1×</option>
            <option value={2}>2×</option>
            <option value={4}>4×</option>
          </select>
          <b className="clock">{clock(slot)}</b>
        </div>

        {traceError && (
          <p className="error" role="alert">
            {traceError}
          </p>
        )}

        <label className="target">
          Shift timeline <b>{clock(slot)}</b>
          <input
            type="range"
            min={0}
            max={maxSlot}
            step={1}
            value={slot}
            onChange={(e) => {
              setPlaying(false)
              setSlot(+e.target.value)
            }}
          />
        </label>
      </section>

      {currentFrame && trace && (
        <section className="panel">
          <div className="row wrap">
            <div>
              <h2>2D Service Desk Floor · {currentFrame.clock}</h2>
              <p>
                Click any agent card to filter the event inspector. Conservation check:{' '}
                {trace.summary.closed + trace.summary.urgent_left + trace.summary.routine_left} ={' '}
                {trace.summary.routine_total + trace.summary.urgent_total} tickets.
              </p>
            </div>
            <span className="note">
              Active urgent slots: <b>{currentFrame.active_urgent_resources}</b>
              {currentFrame.max_concurrent_urgent !== null
                ? ` / ${currentFrame.max_concurrent_urgent} cap`
                : ' (unconstrained)'}
            </span>
          </div>
          <div className="desk-2d">
            <div className="queue-bay">
              <h3>Shared Ticket Queues</h3>
              <div className="queue-meter">
                <div className="row">
                  <span>Urgent queue</span>
                  <b>
                    {currentFrame.urgent_queue} ({currentFrame.urgent_overdue} overdue)
                  </b>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill dark"
                    style={{ width: Math.min(100, currentFrame.urgent_queue * 8) + '%' }}
                  />
                </div>
              </div>
              <div className="queue-meter">
                <div className="row">
                  <span>Routine queue</span>
                  <b>{currentFrame.routine_queue}</b>
                </div>
                <div className="bar-track">
                  <div
                    className="bar-fill muted"
                    style={{ width: Math.min(100, currentFrame.routine_queue * 5) + '%' }}
                  />
                </div>
              </div>
              <div className="note">
                Mean utilization: {((trace.summary.mean_utilization ?? 0) * 100).toFixed(1)}% · Shift urgent resolved:{' '}
                {(trace.summary.urgent_resolved_pct ?? 0).toFixed(1)}%
              </div>
            </div>
            <div className="agent-grid">
              {currentFrame.agents.map((ag) => (
                <button
                  key={ag.id}
                  type="button"
                  className={'agent-card agent-' + ag.status + (selectedAgent === ag.id ? ' agent-selected' : '')}
                  onClick={() => setSelectedAgent(selectedAgent === ag.id ? null : ag.id)}
                >
                  <div className="row">
                    <b>{ag.label}</b>
                    <span
                      className={
                        'status status-' +
                        (ag.status === 'urgent'
                          ? 'running'
                          : ag.status === 'offline'
                            ? 'failed'
                            : ag.status === 'routine'
                              ? 'completed'
                              : 'cancelled')
                      }
                    >
                      {ag.status}
                    </span>
                  </div>
                  <small>
                    Skill {ag.skill.toFixed(1)}× · Closed {ag.closed} ({ag.urgent_done} urgent)
                  </small>
                  <small>
                    Points {ag.points.toFixed(1)}
                    {ag.finish_tick !== null ? ' · Free ' + clock(ag.finish_tick) : ''}
                  </small>
                </button>
              ))}
            </div>
          </div>
        </section>
      )}

      {reportPolicy && !algorithm && (
        <>
          <div className="metrics">
            <Metric
              label="Open urgent · current time"
              value={
                currentFrame
                  ? String(currentFrame.pending_urgent)
                  : backlogAt(reportPolicy, scenario, Math.min(slot, maxSlot)).toFixed(2)
              }
              note={currentFrame ? 'Single shift #' + (trace!.shift_index + 1) : reportPolicy.name + ' (mean)'}
            />
            <Metric
              label="Deadline bonus · mean"
              value={backlogAt(baseline, scenario, Math.min(slot, maxSlot)).toFixed(2)}
              note="Saved reference/run average"
            />
            <Metric
              label="Urgent resolved by end"
              value={reportPolicy.scenarios[scenario].resolved.toFixed(1) + '%'}
              note="Aggregate held-out test shifts"
            />
            <Metric
              label="Routine backlog by end"
              value={reportPolicy.scenarios[scenario].routine.toFixed(2)}
              note="Tickets per shift"
            />
          </div>
          <section className="panel">
            <h2>Recorded shift trajectory</h2>
            <p>Full-shift urgent backlog averages, deadline baseline vs. selected policy.</p>
            <Trend
              first={baseline.scenarios[scenario].curve}
              second={reportPolicy.scenarios[scenario].curve}
              firstName={baseline.name}
              secondName={reportPolicy.name}
              burst={windowFor(report, scenario)}
              position={Math.min(slot, maxSlot)}
            />
          </section>
        </>
      )}

      {trace && (
        <section className="panel results">
          <div className="row wrap">
            <div>
              <h2>
                Decision event log {selectedAgent !== null ? `· Agent A${selectedAgent + 1}` : '· All agents'} (up to{' '}
                {clock(slot)})
              </h2>
              <p>Showing {agentEvents.length} completed assignments up to the current timeline position.</p>
            </div>
            {selectedAgent !== null && (
              <button className="secondary compact" onClick={() => setSelectedAgent(null)}>
                Clear agent filter
              </button>
            )}
          </div>
          <div className="tablewrap">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Agent</th>
                  <th>Action</th>
                  <th>Finish</th>
                  <th>On time</th>
                  <th>Reward</th>
                  <th>Routine Q</th>
                  <th>Urgent Q</th>
                </tr>
              </thead>
              <tbody>
                {agentEvents
                  .slice(-40)
                  .reverse()
                  .map((ev, idx) => (
                    <tr key={idx}>
                      <td>{clock(ev.tick)}</td>
                      <td>A{ev.agent + 1}</td>
                      <td>{ev.action}</td>
                      <td>{clock(ev.finish_tick)}</td>
                      <td>{ev.on_time === null ? '—' : ev.on_time ? 'Yes' : 'No'}</td>
                      <td>+{ev.reward}</td>
                      <td>{ev.routine_queue}</td>
                      <td>{ev.urgent_queue}</td>
                    </tr>
                  ))}
                {agentEvents.length === 0 && (
                  <tr>
                    <td colSpan={8}>Step or play forward to inspect agent task assignments.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  )
}
