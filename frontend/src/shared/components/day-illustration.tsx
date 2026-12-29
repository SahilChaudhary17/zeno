import { Scenery } from '@/shared/components/scenery/scenery'
import { phaseAt } from '@/shared/lib/sky'
import { strings } from '@/shared/lib/strings'

// Hours on a 24h ring: [start, end, colour].
const BLOCKS: [number, number, string][] = [
  [6.5, 8, 'var(--highlight)'],
  [9, 12.5, 'var(--on-scene)'],
  [13.5, 17, 'var(--chart-1)'],
  [18.5, 20, 'var(--chart-4)'],
]
const RADIUS = 90

export function DayIllustration() {
  const today = new Date()
  const phase = phaseAt(today.getHours() * 60 + today.getMinutes())
  return (
    <div className="relative hidden flex-col items-center justify-center gap-10 isolate overflow-hidden p-10 pb-56 text-on-scene lg:flex">
      <Scenery scene="home" phase={phase} weather="clear" />
      <svg
        viewBox="0 0 240 240"
        className="max-h-[42svh] w-full max-w-sm shrink"
        aria-hidden="true"
      >
        <circle
          cx="120"
          cy="120"
          r={RADIUS}
          fill="none"
          stroke="var(--on-scene)"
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
        <circle cx="120" cy="120" r="34" fill="var(--on-scene)" fillOpacity="0.12" />
        <circle cx="120" cy="120" r="10" fill="var(--on-scene)" />
      </svg>
      <p className="max-w-sm text-center text-2xl font-semibold text-balance">{strings.tagline}</p>
    </div>
  )
}
