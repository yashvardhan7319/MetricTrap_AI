import { useLayoutEffect, useRef, useState } from 'react'

type TrendProps = {
  first: number[]
  second: number[]
  firstName: string
  secondName: string
  burst: { start: number; width: number } | null
  position?: number
  interval?: number
}

export function Trend({ first, second, firstName, secondName, burst, position, interval = 1 }: TrendProps) {
  const host = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(820)
  const [hover, setHover] = useState<number | null>(null)
  useLayoutEffect(() => {
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(210, entry.contentRect.width)))
    observer.observe(host.current!)
    return () => observer.disconnect()
  }, [])
  const ceiling = Math.max(1, Math.ceil(Math.max(...first, ...second) * 1.09))
  const end = Math.max(1, first.length - 1)
  const slots = end * interval
  const height = 228
  const left = 32
  const right = 24
  const x = (i: number) => left + ((width - left - right) * i) / end
  const y = (n: number) => height - 27 - ((height - 44) * n) / ceiling
  const line = (series: number[]) => series.map((value, i) => (i ? 'L' : 'M') + x(i) + ' ' + y(value)).join(' ')
  const ticks = ceiling < 5 ? ceiling : 4
  const clock = (i: number) => {
    const minutes = Math.round(i * interval * 10) + 480
    return String(Math.floor(minutes / 60)).padStart(2, '0') + ':' + String(minutes % 60).padStart(2, '0')
  }
  const cursor = hover === null ? null : Math.min(hover, end)
  function navigate(clientX: number) {
    const px = clientX - host.current!.getBoundingClientRect().left - left
    setHover(Math.max(0, Math.min(end, Math.round((px * end) / (width - left - right)))))
  }
  return (
    <div className="trend" ref={host}>
      <svg
        width="100%"
        height={height}
        role="img"
        aria-label={
          'Open urgent tickets between 08:00 and ' +
          clock(end) +
          '. ' +
          firstName +
          ' peaks at ' +
          Math.max(...first).toFixed(1) +
          ', ' +
          secondName +
          ' peaks at ' +
          Math.max(...second).toFixed(1)
        }
        onPointerMove={(e) => navigate(e.clientX)}
        onPointerDown={(e) => navigate(e.clientX)}
        onPointerLeave={() => setHover(null)}
      >
        {burst && (
          <rect
            x={x((end * burst.start) / slots)}
            y={12}
            width={Math.max(0, x((end * burst.width) / slots) - left)}
            height={height - 39}
            fill="#eaf1fb"
          />
        )}
        {Array.from({ length: ticks + 1 }, (_, i) => {
          const v = (i * ceiling) / ticks
          return (
            <g key={i}>
              <line
                x1={left}
                x2={width - right}
                y1={y(v)}
                y2={y(v)}
                stroke="#dce2ea"
                strokeDasharray={i ? '3 4' : ''}
              />
              <text x={left - 7} y={y(v) + 4} textAnchor="end">
                {Number(v.toFixed(2))}
              </text>
            </g>
          )
        })}
        {Array.from({ length: Math.floor(slots / 6) + 1 }, (_, hour) => hour)
          .filter((n) => n % Math.max(1, Math.ceil((slots * 55) / (6 * width))) === 0)
          .map((h) => (
            <text key={h} x={x((h * 6) / interval)} y={height - 4} textAnchor="middle">
              {clock((h * 6) / interval)}
            </text>
          ))}
        {[first, second].map((values, i) => (
          <path
            key={i}
            d={line(values)}
            fill="none"
            stroke={i ? '#1d5fa7' : '#7b8794'}
            strokeWidth="2.5"
            strokeLinejoin="round"
            strokeLinecap="round"
            strokeDasharray={i ? '' : '6 4'}
          />
        ))}
        {typeof position === 'number' && position >= 0 && position <= end && (
          <g>
            <line x1={x(position)} x2={x(position)} y1={12} y2={y(0)} stroke="#16243d" strokeWidth="1.5" />
            {[first, second].map((values, i) => (
              <circle
                key={i}
                cx={x(position)}
                cy={y(values[position])}
                r={4.5}
                stroke="white"
                strokeWidth={2}
                fill={i ? '#1d5fa7' : '#7b8794'}
              />
            ))}
          </g>
        )}
        {cursor !== null && (
          <g>
            <line x1={x(cursor)} x2={x(cursor)} y1={12} y2={y(0)} stroke="#486581" />
            {[first, second].map((values, i) => (
              <circle
                key={i}
                cx={x(cursor)}
                cy={y(values[cursor])}
                r={4.5}
                stroke="white"
                strokeWidth={2}
                fill={i ? '#1d5fa7' : '#7b8794'}
              />
            ))}
          </g>
        )}
      </svg>
      {cursor !== null && (
        <div
          className="tip"
          style={{ left: Math.min(width - 197, Math.max(0, x(cursor) + (cursor > end / 2 ? -205 : 10))) }}
        >
          <strong>{clock(cursor)}</strong>
          <div>
            {firstName} <b>{first[cursor].toFixed(2)}</b>
          </div>
          <div>
            {secondName} <b>{second[cursor].toFixed(2)}</b>
          </div>
        </div>
      )}
    </div>
  )
}
