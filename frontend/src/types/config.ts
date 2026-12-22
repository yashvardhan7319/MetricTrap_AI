import type { Settings } from './index'

export type Environment = {
  urgent_minutes: number
  deadline_minutes: number
  num_agents?: number
  shift_minutes?: number
  routine_minutes?: number
  agent_skills?: number[] | null
  max_concurrent_urgent?: number | null
  cooperation_mode?: 'independent' | 'team_shared_bonus'
  service_variability?: 'deterministic' | 'bounded_stochastic'
  arrival_counts?: number[] | null
  perturbation?: {
    start_slot: number
    width_slots: number
    extra_routine: number
    extra_urgent: number
    offline_agent: number | null
  } | null
}
export type Configuration = { name: string; settings: Settings; environment: Environment }

export type RunStatus = 'queued' | 'running' | 'cancelling' | 'completed' | 'cancelled' | 'failed' | 'interrupted'
export type RunRecord = {
  id: string
  name: string
  status: RunStatus
  stage: string
  created: string
  started: string | null
  finished: string | null
  error: string | null
}
export type RunDetail = RunRecord & { configuration: Configuration }

export type ReplayEvent = {
  tick: number
  agent: number
  action: 'urgent' | 'routine'
  arrived_slot: number
  finish_tick: number
  duration_slots: number
  on_time: boolean | null
  reward: number
  routine_queue: number
  urgent_queue: number
}

export type AgentFrame = {
  id: number
  label: string
  status: 'idle' | 'routine' | 'urgent' | 'offline'
  finish_tick: number | null
  skill: number
  closed: number
  urgent_done: number
  points: number
}

export type ShiftFrame = {
  slot: number
  clock: string
  routine_queue: number
  urgent_queue: number
  urgent_overdue: number
  pending_urgent: number
  active_urgent_resources: number
  max_concurrent_urgent: number | null
  agents: AgentFrame[]
}

export type ReplayTrace = {
  policy: { key: string; name: string; timely: number; overdue: number }
  scenario: string
  seed: number
  shift_index: number
  slots: number
  clock_labels: string[]
  arrivals_routine: number[]
  arrivals_urgent: number[]
  urgent_backlog: number[]
  summary: {
    closed: number
    timely: number
    urgent_total: number
    urgent_done: number
    urgent_left: number
    routine_total: number
    routine_left: number
    urgent_resolved_pct?: number
    timely_pct?: number
    total_reward?: number
    mean_utilization?: number
    agent_utilization?: number[]
    agent_points?: number[]
  }
  frames: ShiftFrame[]
  events: ReplayEvent[]
}
