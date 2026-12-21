import type { Report } from '../types'
import { csv, download } from '../utils/exports'
import { createReportHtml, type ReportMode } from '../utils/report'

export { csv as exportCsv }

export function exportJson(report: Report) {
  download('metrictrap-' + report.settings.seed + '.json', JSON.stringify(report, null, 2), 'application/json')
}

export function exportHtml(report: Report, name: string, mode: ReportMode) {
  download('metrictrap-' + report.settings.seed + '-' + mode + '.html', createReportHtml(report, name, mode), 'text/html')
}
