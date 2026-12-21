export function Legend({ a, b }: { a: string; b: string }) {
  return (
    <div className="legend">
      <span>
        <i className="dashed" />
        {a}
      </span>
      <span>
        <i />
        {b}
      </span>
    </div>
  )
}
