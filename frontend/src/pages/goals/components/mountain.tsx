import { Check, Trash2 } from 'lucide-react'
import '@/pages/goals/components/mountain.css'
import { type ReactNode, useState } from 'react'
import { GoalBody } from '@/pages/goals/components/goal-card'
import { placeMarkers, when } from '@/pages/goals/lib/markers'
import { centreLine, HEIGHT, PEAK, roadOutline, WIDTH } from '@/pages/goals/lib/road'
import { Button } from '@/shared/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/shared/components/ui/dialog'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { GoalsPage } from '@/shared/types/planner'

interface MountainBannerProps {
  title: string
  subtitle: string
  actions?: ReactNode
  /** Undefined while the page loads: the mountain shows, without markers. */
  data?: GoalsPage | null
  locale: string
}

const t = strings.goals

/**
 * The goals page banner: the page's title over the sky, and the goals as a climb. Each marker on
 * the road is a goal, with the day it was or is to be reached; a marker opens the goal. Same size
 * as every other page's banner.
 */
export function MountainBanner({ title, subtitle, actions, data, locale }: MountainBannerProps) {
  const [openId, setOpenId] = useState<number | null>(null)
  const { run, pending } = useTool()
  const goals = data?.goals ?? []
  const today = data?.today ?? ''
  const markers = placeMarkers(goals, (g) => when(g, today, locale))
  const selected = goals.find((g) => g.id === openId)
  const reached = goals.filter((g) => g.completed_on).length

  return (
    <header
      role="region"
      aria-label={t.mountain}
      className="climb climb-sky relative isolate flex min-h-60 flex-col overflow-hidden rounded-3xl p-6 md:min-h-64 md:p-8"
    >
      <Ridge />
      <div className="mountain @container absolute right-0 bottom-0 aspect-[1140/600] w-full md:h-full md:w-auto">
        <Scene />
        {data &&
          markers.map((m) => (
            <button
              key={m.goal.id}
              type="button"
              title={m.goal.name}
              aria-label={t.markerLabel(m.number, m.goal.name, when(m.goal, today, locale))}
              onClick={() => setOpenId(m.goal.id)}
              className="marker group absolute z-10 -translate-x-1/2 -translate-y-full rounded-full"
              style={{ left: `${(m.x / WIDTH) * 100}%`, top: `${(m.y / HEIGHT) * 100}%` }}
            >
              <Pin number={m.number} colour={m.colour} />
              {m.labelSide && (
                <span
                  className={cn(
                    'label pointer-events-none absolute top-[18%] hidden items-center gap-0.5 rounded-full px-[0.55em] py-[0.1em] text-[11px] font-medium whitespace-nowrap shadow-sm md:flex',
                    m.labelSide === 1 ? 'right-full mr-1' : 'left-full ml-1',
                  )}
                >
                  {m.goal.completed_on && <Check className="done size-[1.1em]" />}
                  {when(m.goal, today, locale)}
                </span>
              )}
            </button>
          ))}
      </div>
      <div className="relative max-w-[60%] md:max-w-[45%]">
        <h1 className="ink font-display text-5xl md:text-6xl">{title}</h1>
        <p className="ink-soft mt-2 text-sm font-medium">{subtitle}</p>
        {data && goals.length > 0 && (
          <p className="ink-soft mt-1 text-xs">{t.climbSummary(reached, goals.length)}</p>
        )}
      </div>
      {actions && (
        // Phones: top right, over the sky. Wider: bottom left, clear of the mountain.
        <div className="absolute top-6 right-6 z-20 flex flex-wrap gap-2 rounded-2xl bg-background/85 p-1.5 text-foreground backdrop-blur-md md:top-auto md:right-auto md:bottom-8 md:left-8">
          {actions}
        </div>
      )}
      <Dialog open={!!selected} onOpenChange={(open) => !open && setOpenId(null)}>
        {selected && data && (
          <DialogContent className="sm:max-w-lg">
            <DialogHeader>
              <DialogTitle className="pr-8">{selected.name}</DialogTitle>
              <DialogDescription>{selected.why ?? when(selected, today, locale)}</DialogDescription>
            </DialogHeader>
            <GoalBody goal={selected} data={data} locale={locale} />
            <Button
              variant="ghost"
              size="sm"
              className="justify-self-start text-destructive"
              disabled={pending}
              onClick={() => void run('goal.delete', { goal_ref: selected.id })}
            >
              <Trash2 />
              {t.delete}
            </Button>
          </DialogContent>
        )}
      </Dialog>
    </header>
  )
}

function Pin({ number, colour }: { number: string; colour: string }) {
  return (
    <svg
      viewBox="0 0 40 52"
      aria-hidden="true"
      className="w-[clamp(22px,6cqw,40px)] drop-shadow-md transition-transform group-hover:-translate-y-0.5 group-hover:scale-110"
    >
      <path
        d="M20 51C20 51 3 31.5 3 19.5a17 17 0 1 1 34 0C37 31.5 20 51 20 51Z"
        style={{ fill: colour }}
      />
      <circle cx="20" cy="19.5" r="11.5" className="pin-hole" />
      <text
        x="20"
        y="24"
        textAnchor="middle"
        fontSize="12.5"
        fontWeight="700"
        style={{ fill: colour }}
        fontFamily="ui-sans-serif, system-ui, sans-serif"
      >
        {number}
      </text>
    </svg>
  )
}

/** The far ridge along the whole banner, behind the mountain and under the title. */
function Ridge() {
  return (
    <svg
      viewBox="0 0 100 40"
      preserveAspectRatio="none"
      aria-hidden="true"
      className="absolute inset-x-0 bottom-0 h-[36%] w-full"
    >
      <path d="M0 8C18 3 36 5 55 8C72 11 86 7 100 6V40H0Z" className="ridge" />
    </svg>
  )
}

/** The mountain with its snow and flag, and the road. Colours: mountain.css. */
function Scene() {
  const { x, y } = PEAK
  return (
    <svg
      viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
      aria-hidden="true"
      className="absolute inset-0 size-full"
    >
      <defs>
        <linearGradient id="goals-rock" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" className="rock-1" />
          <stop offset="1" className="rock-2" />
        </linearGradient>
        <linearGradient id="goals-snow" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0" className="snow-1" />
          <stop offset="1" className="snow-2" />
        </linearGradient>
      </defs>
      <path
        d={`M470 600L560 380C600 350 640 320 680 290L720 280L760 290L${x} ${y}L990 210C1030 240 1080 255 1140 262V600Z`}
        fill="url(#goals-rock)"
      />
      <path
        d={`M${x} ${y}L760 290L720 280L680 290C640 320 600 350 560 380L520 600H700L820 420Z`}
        className="light"
      />
      <path
        d={`M${x} ${y}L990 210C1030 240 1080 255 1140 262V600H900L880 420Z`}
        className="shade"
      />
      <path
        d={`M${x} ${y}L838 201L858 212L872 200L886 222L900 204L918 218L936 200L968 190Z`}
        fill="url(#goals-snow)"
      />
      <line x1={x} y1={y} x2={x} y2={y - 55} className="pole" strokeWidth="2.5" />
      <path
        d={`M${x} ${y - 55}C${x + 12} ${y - 61} ${x + 24} ${y - 49} ${x + 40} ${y - 55}V${y - 33}C${x + 24} ${y - 27} ${x + 12} ${y - 39} ${x} ${y - 33}Z`}
        className="flag"
      />
      <polygon points={roadOutline(6, 10)} className="road-shadow" />
      <polygon points={roadOutline()} className="road" />
      <polyline
        points={centreLine()}
        fill="none"
        className="centre-line"
        strokeWidth="2.5"
        strokeDasharray="13 11"
        strokeLinecap="round"
      />
    </svg>
  )
}
