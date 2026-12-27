import { Flame, MoonStar, Sun, Sunrise, Sunset, type LucideIcon } from 'lucide-react'
import { useState } from 'react'
import { CloseDayDialog } from '@/pages/home/components/close-day-dialog'
import { DayDial } from '@/pages/home/components/day-dial'
import { Landscape } from '@/pages/home/components/landscape'
import type { HomeData, Phase } from '@/pages/home/types/home'
import { Progress } from '@/shared/components/ui/progress'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

const PHASES: [Phase, LucideIcon][] = [
  ['dawn', Sunrise],
  ['day', Sun],
  ['dusk', Sunset],
  ['night', MoonStar],
]

function phaseAt(minutes: number): Phase {
  if (minutes >= 5 * 60 && minutes < 11 * 60) return 'dawn'
  if (minutes >= 11 * 60 && minutes < 17 * 60) return 'day'
  if (minutes >= 17 * 60 && minutes < 20 * 60) return 'dusk'
  return 'night'
}

function clock(minutes: number): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`
}

export function Hero({ day, user, now }: HomeData) {
  const [preview, setPreview] = useState<Phase | null>(null)
  const phase = preview ?? phaseAt(now)
  const topThree = day.tasks.filter((t) => t.top_three)
  const topLeft = topThree.filter((t) => !t.done).length
  const line = !topThree.length
    ? strings.home.lineNoTopThree
    : topLeft
      ? strings.home.lineLeft(topLeft)
      : strings.home.lineDone
  const habitsDone = day.habits.filter((h) => h.done_dates.includes(day.date)).length
  const counters = [
    {
      label: strings.home.left,
      value: day.tasks.filter((t) => !t.done).length,
      of: `/ ${day.tasks.length}`,
      share: day.tasks.length ? day.tasks.filter((t) => t.done).length / day.tasks.length : 0,
    },
    {
      label: strings.home.focus,
      value: day.focus.sessions,
      of: strings.home.sessions(day.focus.sessions),
      share: null, // no focus target is defined
    },
    {
      label: strings.home.habits,
      value: habitsDone,
      of: `/ ${day.habits.length}`,
      share: day.habits.length ? habitsDone / day.habits.length : 0,
    },
  ]

  return (
    <section className="relative isolate flex flex-col items-center gap-6 overflow-hidden rounded-2xl p-6 text-on-scene md:flex-row md:p-8">
      <Landscape phase={phase} />
      <div className="flex w-full min-w-0 flex-1 flex-col gap-4">
        <p className="text-xs font-semibold tracking-wide uppercase">
          {strings.home.live} ·{' '}
          {formatDate(day.date, user.locale, { weekday: 'short', day: 'numeric', month: 'short' })}{' '}
          · {clock(now)}
        </p>
        <h1 className="text-4xl font-semibold text-balance md:text-5xl">
          {strings.home.greeting[phaseAt(now)]}, {user.display_name}.
        </h1>
        <p>{line}</p>
        <dl className="grid max-w-md grid-cols-3 gap-2">
          {counters.map((counter) => (
            <div key={counter.label} className="rounded-xl border border-on-scene/20 bg-on-scene/10 p-3">
              <dt className="text-xs font-semibold uppercase">{counter.label}</dt>
              <dd className="flex items-baseline gap-1">
                <span className="text-2xl font-semibold">{counter.value}</span>
                <span className="text-xs">{counter.of}</span>
              </dd>
              {counter.share !== null && (
                <Progress
                  value={counter.share * 100}
                  aria-label={counter.label}
                  className="mt-2 h-1 bg-on-scene/20 *:bg-on-scene"
                />
              )}
            </div>
          ))}
        </dl>
        <div className="flex flex-wrap items-center gap-2">
          <CloseDayDialog day={day} locale={user.locale} />
          <span className="inline-flex items-center gap-1 rounded-full bg-on-scene/15 px-3 py-1.5 text-xs font-medium">
            <Flame className="size-3.5 text-highlight" />
            {day.streak.current}d streak · Score {day.score}
          </span>
          <ToggleGroup
            type="single"
            size="sm"
            value={phase}
            onValueChange={(value) => setPreview((value as Phase) || null)}
            aria-label={strings.home.phaseLabel}
            className="rounded-full bg-on-scene/10 p-0.5"
          >
            {PHASES.map(([name, Icon]) => (
              <ToggleGroupItem
                key={name}
                value={name}
                aria-label={strings.home.phase[name]}
                className="rounded-full! text-on-scene hover:bg-on-scene/20 hover:text-on-scene data-[state=on]:bg-on-scene data-[state=on]:text-scene-ink"
              >
                <Icon />
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </div>
      </div>
      <div className="w-full md:w-64">
        <DayDial day={day} now={now} />
      </div>
    </section>
  )
}
