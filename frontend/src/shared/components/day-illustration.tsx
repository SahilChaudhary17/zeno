import { strings } from '@/shared/lib/strings'

// Hours on a 24h ring: [start, end, colour].
const BLOCKS: [number, number, string][] = [
  [6.5, 8, '#fde68a'],
  [9, 12.5, '#ffffff'],
  [13.5, 17, '#c7d2fe'],
  [18.5, 20, '#fbcfe8'],
]
const RADIUS = 90

export function DayIllustration() {
  return (
    <div className="relative hidden flex-col items-center justify-center gap-10 overflow-hidden bg-linear-to-br from-indigo-950 via-violet-800 to-orange-400 p-10 text-white lg:flex">
      <svg viewBox="0 0 240 240" className="w-full max-w-sm" aria-hidden="true">
        <circle
          cx="120"
          cy="120"
          r={RADIUS}
          fill="none"
          stroke="white"
          strokeOpacity="0.15"
          strokeWidth="18"
        />
        {BLOCKS.map(([start, end, colour]) => (
          <circle
            key={start}
            cx="120"
            cy="120"
            r={RADIUS}
            fill="none"
            stroke={colour}
            strokeWidth="18"
            strokeLinecap="round"
            pathLength={24}
            strokeDasharray={`${end - start - 0.7} 24`}
            strokeDashoffset={-start}
            transform="rotate(-90 120 120)"
          />
        ))}
        <circle cx="120" cy="120" r="34" fill="white" fillOpacity="0.12" />
        <circle cx="120" cy="120" r="10" fill="white" />
      </svg>
      <p className="max-w-sm text-center text-2xl font-semibold text-balance">{strings.tagline}</p>
    </div>
  )
}
