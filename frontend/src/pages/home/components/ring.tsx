interface RingProps {
  value: number
  max: number
  className?: string
}

export function Ring({ value, max, className }: RingProps) {
  const share = max > 0 ? Math.min(value / max, 1) : 0
  return (
    <svg viewBox="0 0 36 36" className={className} aria-hidden="true">
      <circle cx="18" cy="18" r="15" fill="none" strokeWidth="4" className="stroke-muted" />
      <circle
        cx="18"
        cy="18"
        r="15"
        fill="none"
        strokeWidth="4"
        strokeLinecap="round"
        pathLength={100}
        strokeDasharray={`${share * 100} 100`}
        transform="rotate(-90 18 18)"
        className="stroke-primary-ink"
        opacity={share ? 1 : 0}
      />
    </svg>
  )
}
