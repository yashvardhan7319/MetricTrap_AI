export const labels = {
  typical: 'Typical shift',
  burst: 'Urgent surge',
  volume: '20% more tickets',
  challenge: 'Targeted surge'
} as const

export type Trial = { start: number; width: number; gap: number; shifts: number }

export function clock(slot: number) {
  return String(8 + Math.floor(slot / 6)).padStart(2, '0') + ':' + String(10 * (slot % 6)).padStart(2, '0')
}

export function windowLabel(row: { start: number; width: number }) {
  return clock(row.start) + '–' + clock(row.start + row.width)
}

export function windowFor(data: Report, scenario: Scenario) {
  if (scenario === 'burst') return { start: 18, width: 6 }
  if (scenario === 'challenge') return data.rounds.at(-1)![0]
  return null
}

export type Scenario = keyof typeof labels
export type Settings = {
  timely: number
  overdue: number
  tickets: number
  urgent_pct: number
  seed: number
  training: number
  runs: number
  evaluation: number
}
export type Summary = {
  closed: number
  timely: number
  resolved: number
  left: number
  urgent: number
  routine: number
}
export type Metrics = Summary & {
  curve: number[]
  predicted: number[]
  paired: number[]
  mae: number
  naive: number
  seedResults: Summary[]
}
export type Policy = {
  key: string
  name: string
  timely: number
  overdue: number
  scenarios: Record<Scenario, Metrics>
}
export type Report = {
  manifest?: {
    run_id: string
    configuration: { environment: import('./config').Environment }
  }
  version: number
  settings: Settings
  policies: Policy[]
  validation: { key: string; bonus: number; worst: number; routine: number }[]
  selected: string | null
  rounds: Trial[][]
  dataset: {
    events: number
    incidents: number
    eligible: number
    split: number[]
    priority: Record<string, number>
  }
}
export type Run = { name: string; data: Report }

export function describe(p: Policy) {
  if (p.key === 'priority') return 'Urgent queue first'
  if (p.key === 'fifo') return 'Oldest request first'
  if (!p.timely && !p.overdue) return '1 point per ticket'
  return '+' + p.timely + ' on time, ' + (p.overdue >= 0 ? '+' : '') + p.overdue + ' late'
}

export function validReport(value: unknown): value is Report {
  if (!value || typeof value !== 'object') return false
  const r = value as Report
  const numbers = (v: unknown, n: number) => Array.isArray(v) && v.length === n && v.every(Number.isFinite)
  const summary = (v: Summary) =>
    v && [v.closed, v.timely, v.resolved, v.left, v.urgent, v.routine].every(Number.isFinite)
  try {
    const keys = ['volume', 'deadline', 'always', 'custom', 'priority', 'fifo', 'late1', 'late2', 'late3']
    if (
      ![2, 3].includes(r.version) ||
      !r.dataset ||
      !numbers(r.dataset.split, 3) ||
      ![r.dataset.events, r.dataset.eligible, r.dataset.incidents].every(Number.isInteger)
    )
      return false
    if (
      r.version === 3 &&
      !(
        typeof r.manifest?.run_id === 'string' &&
        Number.isInteger(r.manifest.configuration.environment.urgent_minutes) &&
        Number.isInteger(r.manifest.configuration.environment.deadline_minutes)
      )
    )
      return false
    const slots = (r.manifest?.configuration.environment.shift_minutes ?? 480) / 10
    const s = r.settings
    return (
      [s.seed, s.runs, s.training, s.evaluation, s.tickets, s.urgent_pct, s.timely, s.overdue].every(
        Number.isInteger
      ) &&
      r.rounds.length === 4 &&
      r.rounds.every(
        (round, i) =>
          round.length === [12, 6, 3, 2][i] &&
          round.every((t) => [t.start, t.width, t.gap, t.shifts].every(Number.isFinite))
      ) &&
      r.validation.length === 5 &&
      r.validation.every((t) => keys.includes(t.key) && [t.bonus, t.worst, t.routine].every(Number.isFinite)) &&
      r.policies.length === keys.length &&
      r.policies.every(
        (p, i) =>
          p.key === keys[i] &&
          typeof p.name === 'string' &&
          [p.timely, p.overdue].every(Number.isInteger) &&
          (Object.keys(labels) as Scenario[]).every((k) => {
            const m = p.scenarios[k]
            return (
              summary(m) &&
              [m.mae, m.naive].every(Number.isFinite) &&
              numbers(m.curve, slots + 1) &&
              numbers(m.predicted, Math.floor(slots / 6)) &&
              numbers(m.paired, 3) &&
              Array.isArray(m.seedResults) &&
              m.seedResults.every(summary)
            )
          })
      )
    )
  } catch {
    return false
  }
}
