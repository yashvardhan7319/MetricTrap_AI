type Item = { name: string; value: number; color?: 'muted' | 'accent' | 'dark' }

export function PolicyBars({
  items,
  max,
  suffix = '',
  digits = 1
}: {
  items: Item[]
  max: number
  suffix?: string
  digits?: number
}) {
  const scale = Math.max(max, 0.01)
  return (
    <div className="bar-list">
      {items.map(item => (
        <div className="bar-row" key={item.name}>
          <div className="row">
            <span>{item.name}</span>
            <b>
              {item.value.toFixed(digits)}
              {suffix}
            </b>
          </div>
          <div className="bar-track">
            <div
              className={'bar-fill ' + (item.color ?? 'accent')}
              style={{ width: Math.min(100, Math.max(0, (item.value / scale) * 100)) + '%' }}
            />
          </div>
        </div>
      ))}
      <div className="row bar-axis">
        <span>0{suffix}</span>
        <span>
          {max.toLocaleString()}
          {suffix}
        </span>
      </div>
    </div>
  )
}
