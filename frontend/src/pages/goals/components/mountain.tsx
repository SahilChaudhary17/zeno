import { strings } from '@/shared/lib/strings'
import type { Goal } from '@/shared/types/planner'

interface MountainProps {
  goals: Goal[]
}

const t = strings.goals
// The climbing path from base camp (0%) to the summit (100%).
const BASE = { x: 40, y: 190 }
const PEAK = { x: 420, y: 30 }

/** One flag per goal, placed up the slope by its progress. */
export function Mountain({ goals }: MountainProps) {
  return (
    <svg
      viewBox="0 0 600 200"
      role="img"
      aria-label={`${t.mountain}: ${goals.map((g) => `${g.name} ${t.percent(g.percent)}`).join(', ')}`}
      className="w-full rounded-xl border bg-gradient-to-b from-sky-100 to-card dark:from-slate-800"
    >
      <path d="M0 200 L150 110 L230 140 L420 30 L600 200 Z" className="fill-primary/20" />
      <path d="M420 30 L385 62 L410 56 L425 68 L440 56 L458 66 Z" className="fill-card" />
      <path
        d={`M${BASE.x} ${BASE.y} L${PEAK.x} ${PEAK.y}`}
        strokeDasharray="4 6"
        className="stroke-primary/50"
        fill="none"
      />
      {goals.map((goal, i) => {
        const x = BASE.x + ((PEAK.x - BASE.x) * goal.percent) / 100
        const y = BASE.y + ((PEAK.y - BASE.y) * goal.percent) / 100
        return (
          <g key={goal.id} transform={`translate(${x} ${y})`}>
            <path d="M0 0 V-18" className="stroke-foreground" strokeWidth="1.5" />
            <path d="M0 -18 L12 -14 L0 -10 Z" className="fill-primary" />
            <text
              x={i % 2 ? -4 : 14}
              y={i % 2 ? -22 : -6}
              textAnchor={i % 2 ? 'end' : 'start'}
              className="fill-foreground text-[11px]"
            >
              {goal.name.slice(0, 22)}
            </text>
          </g>
        )
      })}
    </svg>
  )
}
