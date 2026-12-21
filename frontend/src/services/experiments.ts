import { api } from './api'
import type { Configuration, RunDetail, RunRecord } from '../types/config'
import { validReport, type Report } from '../types'

function runPath(id: string) {
  return '/api/runs/' + encodeURIComponent(id)
}

export function submitExperiment(config: Configuration) {
  return api<RunDetail>('/api/runs', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ schema_version: 1, ...config })
  })
}

export function listExperiments(offset: number, signal?: AbortSignal) {
  return api<RunRecord[]>('/api/runs?limit=11&offset=' + offset, { signal })
}

export function getExperiment(id: string) {
  return api<RunDetail>(runPath(id))
}

export function cancelExperiment(id: string) {
  return api<RunDetail>(runPath(id) + '/cancel', { method: 'POST' })
}

export async function getReport(id: string): Promise<Report> {
  const data = await api<unknown>(runPath(id) + '/report')
  if (!validReport(data)) throw new Error('Saved report does not match the expected result schema.')
  return data
}

export function getModels(id: string) {
  return api<unknown>(runPath(id) + '/models')
}
