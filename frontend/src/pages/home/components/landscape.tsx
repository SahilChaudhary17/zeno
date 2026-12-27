import type { Phase } from '@/pages/home/types/home'
import { cn } from '@/shared/lib/utils'

const SKY: Record<Phase, string> = {
  dawn: 'from-dawn-from via-dawn-via to-dawn-to',
  day: 'from-day-from via-day-via to-day-to',
  dusk: 'from-dusk-from via-dusk-via to-dusk-to',
  night: 'from-night-from via-night-via to-night-to',
}
const STARS = [
  [40, 30],
  [120, 70],
  [210, 25],
  [330, 55],
  [420, 18],
  [520, 80],
  [610, 35],
  [700, 60],
  [760, 22],
]

/** Our own background: a sky gradient, sun or moon, stars at night and two hills. */
export function Landscape({ phase }: { phase: Phase }) {
  return (
    <div className={cn('absolute inset-0 -z-10 bg-linear-to-b', SKY[phase])} aria-hidden="true">
      <div
        className={cn(
          'absolute top-4 right-4 size-10 rounded-full opacity-90',
          phase === 'night' ? 'bg-moon' : 'bg-sun',
        )}
      />
      <svg viewBox="0 0 800 300" preserveAspectRatio="xMidYMax slice" className="size-full">
        {phase === 'night' &&
          STARS.map(([x, y]) => <circle key={x} cx={x} cy={y} r="1.5" className="fill-on-scene" />)}
        <path d="M0 230 Q180 160 400 225 T800 200 V300 H0Z" className="fill-scene-shade" opacity="0.2" />
        <path d="M0 270 Q220 215 460 265 T800 250 V300 H0Z" className="fill-scene-shade" opacity="0.3" />
      </svg>
    </div>
  )
}
