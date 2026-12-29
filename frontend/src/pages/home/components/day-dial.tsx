import type { HomeData } from '@/pages/home/types/home'
import { formatDuration, toMinutes } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

const RADIUS = 92
const HOURS = [0, 6, 12, 18]

/** 24 hour ring: midnight at the bottom, running clockwise. The centre shows the current or next block. */
export function DayDial({ day, now }: Pick<HomeData, 'day' | 'now'>) {
  const current = day.blocks.find((b) => toMinutes(b.start) <= now && now < toMinutes(b.end))
  const next = day.blocks.find((b) => toMinutes(b.start) > now)
  const block = current ?? next

  return (
    <div className="relative mx-auto aspect-square w-full max-w-64 shrink-0">
      <svg viewBox="0 0 240 240" role="img" aria-label={strings.home.dialLabel}>
        <circle
          cx="120"
          cy="120"
          r={RADIUS}
          fill="none"
          stroke="var(--on-scene)"
          strokeOpacity="0.18"
          strokeWidth="20"
        />
        {day.blocks.map((b) => {
          const start = toMinutes(b.start)
          const length = toMinutes(b.end) - start
          return (
            <circle
              key={b.id}
              cx="120"
              cy="120"
              r={RADIUS}
              fill="none"
              stroke={b.id === current?.id ? 'var(--highlight)' : 'var(--on-scene)'}
              strokeOpacity="0.85"
              strokeWidth="14"
              pathLength={1440}
              strokeDasharray={`${Math.max(length - 8, 4)} 1440`}
              strokeDashoffset={-(start + 4)}
              transform="rotate(90 120 120)"
            >
              <title>{`${b.start}–${b.end} ${b.title}`}</title>
            </circle>
          )
        })}
        <line
          x1="120"
          y1="14"
          x2="120"
          y2="42"
          stroke="var(--highlight)"
          strokeWidth="3"
          strokeLinecap="round"
          transform={`rotate(${180 + (now / 1440) * 360} 120 120)`}
        />
        {HOURS.map((hour) => {
          const angle = (hour / 24) * 2 * Math.PI + Math.PI
          return (
            <text
              key={hour}
              x={120 + 112 * Math.sin(angle)}
              y={120 - 112 * Math.cos(angle)}
              textAnchor="middle"
              dominantBaseline="central"
              fill="var(--on-scene)"
              fontSize="10"
            >
              {String(hour).padStart(2, '0')}
            </text>
          )
        })}
      </svg>
      <div className="absolute inset-[21%] flex flex-col items-center justify-center rounded-full bg-background/95 p-2 text-center text-foreground">
        {block ? (
          <>
            <span className="text-xs font-semibold text-muted-foreground uppercase">
              {current ? strings.home.now : strings.home.next}
            </span>
            <span className="line-clamp-2 text-sm font-medium">{block.title}</span>
            <span className="text-2xl font-semibold">
              {formatDuration(toMinutes(current ? block.end : block.start) - now)}
            </span>
            <span className="text-xs text-muted-foreground">
              {current ? strings.home.leftUntil(block.end) : strings.home.startsAt(block.start)}
            </span>
          </>
        ) : (
          <span className="text-sm text-muted-foreground">{strings.home.free}</span>
        )}
      </div>
    </div>
  )
}
