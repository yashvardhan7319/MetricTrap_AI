import type { Policy } from '../../types'

export function PolicySelect({
  rows,
  selected,
  onChange,
  skip,
  title
}: {
  rows: Policy[]
  selected: string
  onChange: (v: string) => void
  skip?: string
  title: string
}) {
  return (
    <select value={selected} onChange={e => onChange(e.target.value)} aria-label={title}>
      {rows.map(p => (
        <option key={p.key} disabled={p.key === skip} value={p.key}>
          {p.name}
        </option>
      ))}
    </select>
  )
}
