import { useEffect, useState } from 'react'
import {
  Activity,
  BarChart3,
  Box,
  ChevronDown,
  Database,
  Download,
  FileText,
  FlaskConical,
  History,
  LayoutDashboard,
  PlayCircle,
  Plus,
  Scale,
  Settings as SettingsIcon,
  SlidersHorizontal,
  Trophy,
  Users,
  Wrench
} from 'lucide-react'
import sample from '../../artifacts/experiments/reference/report.json'
import { labels, type Report, type Run, type Scenario, validReport } from './types'
import type { Configuration } from './types/config'
import { api, online } from './services/api'
import { exportCsv } from './services/reports'
import { useDefaultScenario } from './hooks/usePreference'
import { NewExperiment } from './components/forms/NewExperiment'
import { Overview } from './pages/Overview'
import { Environment } from './pages/Environment'
import { AgentLab } from './pages/AgentLab'
import { RewardDesigner } from './pages/RewardDesigner'
import { Simulation } from './pages/Simulation'
import { PolicyComparison } from './pages/PolicyComparison'
import { WorldModel } from './pages/WorldModel'
import { Challenger } from './pages/Challenger'
import { Optimizer } from './pages/Optimizer'
import { ModelTournament } from './pages/ModelTournament'
import { Analytics } from './pages/Analytics'
import { Reports } from './pages/Reports'
import { ExperimentHistory } from './pages/ExperimentHistory'
import { Settings } from './pages/Settings'

const starter: Run = { name: 'Reference run', data: sample as Report }
const browserStorageKey = 'metrictrap.history.1'

function readBrowserRuns(): Run[] {
  try {
    const items = JSON.parse(localStorage.getItem(browserStorageKey) || '[]')
    return items.filter((run: Run) => run && typeof run.name === 'string' && validReport(run.data))
  } catch {
    return []
  }
}

const navItems = [
  { id: 'overview', label: 'Overview', icon: LayoutDashboard },
  { id: 'environment', label: 'Environment', icon: Wrench },
  { id: 'agents', label: 'Agent Lab', icon: Users },
  { id: 'rewards', label: 'Reward Designer', icon: SlidersHorizontal },
  { id: 'simulation', label: 'Simulation', icon: PlayCircle },
  { id: 'compare', label: 'Policy Comparison', icon: Scale },
  { id: 'world', label: 'World Model', icon: Box },
  { id: 'challenger', label: 'Challenger', icon: Activity },
  { id: 'optimizer', label: 'Optimizer', icon: SlidersHorizontal },
  { id: 'tournament', label: 'Model Tournament', icon: Trophy },
  { id: 'analytics', label: 'Analytics', icon: BarChart3 },
  { id: 'reports', label: 'Reports', icon: FileText },
  ...(online ? [{ id: 'history', label: 'Experiment History', icon: History }] : []),
  { id: 'settings', label: 'Settings', icon: SettingsIcon }
] as const

type ViewId = (typeof navItems)[number]['id']

const showScenarioPicker = new Set<ViewId>(['overview', 'agents', 'simulation', 'compare', 'world', 'tournament'])

function defaultConfig(report: Report): Configuration {
  return {
    name: 'Seed ' + report.settings.seed,
    settings: { ...report.settings },
    environment: {
      ...(report.manifest?.configuration.environment ?? { urgent_minutes: 30, deadline_minutes: 60 })
    }
  }
}

export function App() {
  const [server, setServer] = useState<{ studies?: boolean; database?: string }>()
  useEffect(() => {
    if (!online) return
    const controller = new AbortController()
    api<{ studies?: boolean; database?: string }>('/api/health', { signal: controller.signal })
      .then(setServer)
      .catch(() => {
        if (!controller.signal.aborted) setServer({})
      })
    return () => controller.abort()
  }, [])
  const [menuOpen, setMenuOpen] = useState(false)
  const [view, setView] = useState<ViewId>('overview')
  const [browserRuns] = useState<Run[]>(readBrowserRuns)
  const [active, setActive] = useState<Run>(starter)
  const [defaultScenario, setDefaultScenario] = useDefaultScenario()
  const [scenario, setScenario] = useState<Scenario>(defaultScenario)
  const [left, setLeft] = useState('deadline')
  const [right, setRight] = useState('custom')
  const [draft, setDraft] = useState<Configuration>(() => defaultConfig(starter.data))
  const [modal, setModal] = useState<Configuration | null>(null)

  const report = active.data
  const s = report.settings
  const env = report.manifest?.configuration.environment
  const choose = (a: string, b: string) => {
    setLeft(a)
    setRight(b)
  }

  function activate(run: Run) {
    setMenuOpen(false)
    setActive(run)
    setDraft(defaultConfig(run.data))
    setView('overview')
    choose('deadline', 'custom')
  }

  const currentNav = navItems.find((item) => item.id === view)!

  return (
    <div className="shell">
      <aside className={menuOpen ? 'expanded' : ''}>
        <div className="logo">
          <div className="brand">
            <Activity size={18} strokeWidth={2.5} />
          </div>
          MetricTrap AI
          <button
            className="menu-toggle"
            aria-expanded={menuOpen}
            aria-controls="navigation"
            onClick={() => setMenuOpen(!menuOpen)}
          >
            {menuOpen ? 'Close menu' : 'Menu'}
            <ChevronDown size={16} />
          </button>
        </div>
        <div className="navhead">Experiment lab</div>
        <nav id="navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              aria-current={view === item.id ? 'page' : undefined}
              className={view === item.id ? 'current' : ''}
              onClick={() => {
                setMenuOpen(false)
                setView(item.id)
                window.scrollTo(0, 0)
              }}
            >
              <item.icon size={16} />
              {item.label}
            </button>
          ))}
        </nav>
        <div className="runs">
          <div className="navhead">Loaded runs</div>
          {active !== starter && !browserRuns.includes(active) && (
            <button
              className="picked"
              onClick={() => {
                setMenuOpen(false)
                setView('overview')
              }}
            >
              <History size={14} />
              {active.name}
            </button>
          )}
          {[...browserRuns, starter].map((run, i) => (
            <button key={i} className={active === run ? 'picked' : ''} onClick={() => activate(run)}>
              <History size={14} />
              {run.name}
            </button>
          ))}
        </div>
        <div className="dataset">
          <Database size={16} />
          <div>
            <b>{env?.arrival_counts ? 'Custom CSV' : 'UCI incident log'}</b>
            <small>
              {env?.arrival_counts ? '42 timing weights' : report.dataset.incidents.toLocaleString() + ' incidents'}
            </small>
          </div>
        </div>
      </aside>
      <main>
        <div className="topbar">
          <div className="breadcrumb">
            <FlaskConical size={16} />
            Service desk <span>/</span> <b>{active.name}</b>
          </div>
          <div className="tools">
            <button className="secondary" onClick={() => exportCsv(report)}>
              <Download size={15} />
              Export CSV
            </button>
            {online ? (
              <button className="primary" onClick={() => setModal(draft)}>
                <Plus size={15} />
                New experiment
              </button>
            ) : (
              <button className="primary" onClick={() => setView(view === 'optimizer' ? 'compare' : 'optimizer')}>
                <SlidersHorizontal size={15} />
                {view === 'optimizer' ? 'Compare policies' : 'Explore bonuses'}
              </button>
            )}
          </div>
        </div>
        <div className="page">
          {server && !server.studies && (
            <div className="warning" role="alert">
              <p>
                This dashboard needs the updated local server. Restart MetricTrap AI before submitting experiments or
                analyses.
              </p>
            </div>
          )}
          {server?.database && server.database !== 'runs.sqlite3' && (
            <div className="insight">Separate experiment history · {server.database}</div>
          )}
          <div className="row wrap">
            <div>
              <h1>{currentNav.label}</h1>
              {view !== 'history' && (
                <p>
                  {env?.num_agents ?? 2} simulated agents · {s.evaluation} test shifts per scenario · {s.runs} training
                  seeds · seed {s.seed}
                </p>
              )}
            </div>
            {showScenarioPicker.has(view) && (
              <div className="scenario">
                <select
                  aria-label="Workload"
                  value={scenario}
                  onChange={(e) => setScenario(e.target.value as Scenario)}
                >
                  {Object.entries(labels).map(([key, label]) => (
                    <option key={key} value={key}>
                      {label}
                    </option>
                  ))}
                </select>
                <ChevronDown size={15} />
              </div>
            )}
          </div>

          {view === 'overview' && (
            <Overview
              report={report}
              scenario={scenario}
              compare={() => setView('compare')}
              challenge={() => setView('challenger')}
            />
          )}
          {view === 'environment' && (
            <Environment draft={draft} update={setDraft} next={() => setView('agents')} report={report} />
          )}
          {view === 'agents' && (
            <AgentLab
              draft={draft}
              update={setDraft}
              next={() => setView('rewards')}
              report={report}
              scenario={scenario}
            />
          )}
          {view === 'rewards' && (
            <RewardDesigner
              draft={draft}
              update={setDraft}
              next={() => (online ? setModal(draft) : setView('optimizer'))}
            />
          )}
          {view === 'simulation' && <Simulation key={scenario} report={report} scenario={scenario} online={online} />}
          {view === 'compare' && (
            <PolicyComparison report={report} scenario={scenario} left={left} right={right} choose={choose} />
          )}
          {view === 'world' && <WorldModel report={report} scenario={scenario} />}
          {view === 'challenger' && (
            <Challenger
              report={report}
              compare={() => {
                choose('deadline', 'priority')
                setScenario('challenge')
                setView('compare')
              }}
            />
          )}
          {view === 'optimizer' && (
            <Optimizer
              report={report}
              compare={(p) => {
                choose('volume', p)
                setView('compare')
              }}
            />
          )}
          {view === 'tournament' && <ModelTournament report={report} scenario={scenario} />}
          {view === 'analytics' && <Analytics report={report} />}
          {view === 'reports' && <Reports report={report} name={active.name} online={online} />}
          {view === 'history' && <ExperimentHistory open={activate} retry={(cfg) => setModal(cfg)} />}
          {view === 'settings' && (
            <Settings
              value={defaultScenario}
              change={(next) => {
                setDefaultScenario(next)
                setScenario(next)
              }}
              online={online}
            />
          )}

          <footer>
            {online ? 'Local simulator (FastAPI + SQLite)' : 'Offline reference view'} · Seed {s.seed} ·{' '}
            {env?.arrival_counts ? 'Custom arrival timing' : 'UCI 498 arrival timing'} with simulated rewards and
            service times
          </footer>
        </div>
      </main>
      {modal && (
        <NewExperiment
          initial={modal}
          close={() => setModal(null)}
          submitted={() => {
            setModal(null)
            setView('history')
          }}
        />
      )}
    </div>
  )
}
