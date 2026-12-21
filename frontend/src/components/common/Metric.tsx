import type { ReactNode } from 'react'

export function Metric({ label, value, note }: { label: string; value: ReactNode; note?: ReactNode }) {
  return (
    <div className="metric">
      <div className="metricTitle">{label}</div>
      <div className="num">{value}</div>
      {note && <div className="metricFoot">{note}</div>}
    </div>
  )
}
