import { Download, FileSpreadsheet, FileJson, FileText } from 'lucide-react'
import reference from '../../../artifacts/experiments/reference/report.json'
import { exportCsv, exportHtml, exportJson } from '../services/reports'
import type { Report } from '../types'

export function Reports({ report, name, online }: { report: Report; name: string; online: boolean }) {
  const server = online && (report.manifest?.run_id || report === reference)
  const targetId = report.manifest?.run_id ?? 'reference'
  const baseUrl = '/api/runs/' + encodeURIComponent(targetId) + '/export/'

  return (
    <section className="panel copy">
      <h2>Formal research reports · {name}</h2>
      <p>
        Every figure, chart, table, and risk classification is generated directly from the active validated experiment
        record (seed {report.settings.seed}). Reports include the latest completed analysis of each kind and forecast
        policy.
      </p>
      <div className="export-grid">
        <div className="export-card">
          <h3>A4 PDF</h3>
          <p>
            Cover page, numbered sections, embedded Matplotlib charts, risk register, running headers &amp; page
            numbers.
          </p>
          <div className="tools">
            {server ? (
              <>
                <a className="primary" download href={baseUrl + 'pdf-executive'}>
                  <Download size={14} /> Executive PDF
                </a>
                <a className="secondary" download href={baseUrl + 'pdf-technical'}>
                  <Download size={14} /> Technical PDF
                </a>
              </>
            ) : (
              <span className="note">Start the Python server to generate PDF files.</span>
            )}
          </div>
        </div>

        <div className="export-card">
          <h3>Editable A4 Word (.docx)</h3>
          <p>Structured Word document with styled tables, embedded high-DPI charts, and reproducibility appendix.</p>
          <div className="tools">
            {server ? (
              <>
                <a className="primary" download href={baseUrl + 'docx-executive'}>
                  <Download size={14} /> Executive DOCX
                </a>
                <a className="secondary" download href={baseUrl + 'docx-technical'}>
                  <Download size={14} /> Technical DOCX
                </a>
              </>
            ) : (
              <span className="note">Start the Python server to generate DOCX files.</span>
            )}
          </div>
        </div>

        <div className="export-card">
          <h3>Multi-sheet Excel (.xlsx) &amp; CSV</h3>
          <p>Workbook with policy metrics, risks and saved analyses. CSV contains policy results only.</p>
          <div className="tools">
            {server && (
              <a className="primary" download href={baseUrl + 'xlsx'}>
                <FileSpreadsheet size={14} /> Download XLSX
              </a>
            )}
            <button className="secondary" onClick={() => exportCsv(report)}>
              <FileSpreadsheet size={14} /> Export CSV
            </button>
          </div>
        </div>

        <div className="export-card">
          <h3>Standalone A4 HTML &amp; Structured JSON</h3>
          <p>Print-ready HTML reports plus complete validated JSON artifact for programmatic reproducibility.</p>
          <div className="tools">
            {server ? (
              <>
                <a className="secondary" download href={baseUrl + 'html-executive'}>
                  Executive HTML
                </a>
                <a className="secondary" download href={baseUrl + 'html-technical'}>
                  Technical HTML
                </a>
                <a className="secondary" download href={baseUrl + 'json'}>
                  JSON
                </a>
              </>
            ) : (
              <>
                <button className="secondary" onClick={() => exportHtml(report, name, 'executive')}>
                  <FileText size={14} /> Executive HTML
                </button>
                <button className="secondary" onClick={() => exportHtml(report, name, 'technical')}>
                  <FileText size={14} /> Technical HTML
                </button>
                <button className="secondary" onClick={() => exportJson(report)}>
                  <FileJson size={14} /> JSON
                </button>
              </>
            )}
          </div>
        </div>
      </div>
      <p className="note">
        Active source:{' '}
        {report.manifest?.run_id
          ? `Saved SQLite run (${report.manifest.run_id})`
          : server
            ? 'Verified saved seed-42 reference run'
            : name}
        .
      </p>
    </section>
  )
}
