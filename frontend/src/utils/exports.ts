import type { Report } from '../types'

export function csv(report: Report) {
  const fields = ['closed', 'timely', 'resolved', 'left', 'routine', 'mae', 'naive'] as const
  const settings = Object.entries({
    ...report.settings,
    ...report.manifest?.configuration.environment,
    ...(report.manifest ? { id: report.manifest.run_id } : {})
  })
  const data = [
    [
      'scenario',
      'policy',
      'on_time_bonus',
      'late_bonus',
      ...fields,
      'closed_vs_count',
      'ci_low',
      'ci_high',
      ...settings.map(([k]) => 'run_' + k)
    ].join(',')
  ]
  report.policies.forEach((p) => {
    for (const [scenario, stats] of Object.entries(p.scenarios)) {
      data.push(
        [
          scenario,
          p.name,
          p.timely,
          p.overdue,
          ...fields.map((k) => stats[k]),
          ...stats.paired,
          ...settings.map(([, v]) =>
            typeof v === 'object' && v !== null ? '"' + JSON.stringify(v).replaceAll('"', '""') + '"' : v
          )
        ].join(',')
      )
    }
  })
  download('metrictrap-' + report.settings.seed + '.csv', data.join('\n'), 'text/csv')
}

export function download(name: string, body: string, mime: string) {
  const link = document.createElement('a')
  link.href = URL.createObjectURL(new Blob([body], { type: mime }))
  link.download = name
  link.style.display = 'none'
  document.body.appendChild(link)
  link.click()
  // WebKit can consume a blob URL asynchronously after a download click.
  // Retain the connected link and its URL until the browser has begun reading it.
  setTimeout(() => {
    URL.revokeObjectURL(link.href)
    link.remove()
  }, 5000)
}
