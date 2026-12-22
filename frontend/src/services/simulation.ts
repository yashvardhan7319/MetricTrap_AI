import { api } from './api'
import type { Policy, Scenario } from '../types'
import type { ReplayTrace } from '../types/config'

export function backlogAt(policy: Policy, scenario: Scenario, slot: number) {
  const series = policy.scenarios[scenario].curve
  return series[Math.max(0, Math.min(series.length - 1, slot))]
}

export type ReplayPayload = {
  policy_key: string
  scenario: Scenario
  seed: number
  tickets: number
  urgent_pct: number
  num_agents?: number
  shift_minutes?: number
  routine_minutes?: number
  urgent_minutes: number
  deadline_minutes: number
  max_concurrent_urgent?: number | null
  cooperation_mode?: 'independent' | 'team_shared_bonus'
  service_variability?: 'deterministic' | 'bounded_stochastic'
  perturbation?: {
    start_slot: number
    width_slots: number
    extra_urgent: number
    extra_routine: number
    offline_agent: number | null
  } | null
  shift_index: number
  agent_skills?: number[] | null
  seed_index?: number
  tournament_id?: string
  algorithm?: string
  run_id?: string | null
}

export function requestShiftReplay(payload: ReplayPayload) {
  return api<ReplayTrace>('/api/simulation/replay', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
}
