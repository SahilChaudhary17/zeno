import { Cloud, CloudRain, CloudSnow, Flame, Sun } from 'lucide-react'
import { CloseDayButton } from '@/pages/home/components/close-day-button'
import { DayDial } from '@/pages/home/components/day-dial'
import type { HomeData } from '@/pages/home/types/home'
import { Scenery } from '@/shared/components/scenery/scenery'
import { SkyPicker } from '@/shared/components/sky-picker'
import { Progress } from '@/shared/components/ui/progress'
import { formatDate } from '@/shared/lib/format'
import { useSky } from '@/shared/hooks/use-sky'
import { phaseAt } from '@/shared/lib/sky'
import { strings } from '@/shared/lib/strings'

const WEATHER_ICONS = { clear: Sun, cloudy: Cloud, rain: CloudRain, snow: CloudSnow }

function clock(minutes: number): string {
  const pad = (n: number) => String(n).padStart(2, '0')
  return `${pad(Math.floor(minutes / 60))}:${pad(minutes % 60)}`
}

export function Hero({ day, user, now }: HomeData) {
  const { report, choice } = useSky()
  const phase = choice.phase ?? phaseAt(now, report?.sunrise, report?.sunset)
  const Weather = WEATHER_ICONS[report?.condition ?? 'clear']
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
    <section className="relative isolate flex flex-col items-center gap-6 overflow-hidden rounded-3xl p-6 pb-10 text-on-scene md:min-h-96 md:flex-row md:p-8">
      <Scenery
        scene="home"
        phase={phase}
        weather={choice.weather ?? report?.condition ?? 'clear'}
      />
      <SkyPicker className="self-end md:absolute md:top-4 md:right-4" />
      <div className="flex w-full min-w-0 flex-1 flex-col gap-4">
        <p className="text-xs font-semibold tracking-wide uppercase">
          {report && (
            <>
              {/* The link is the credit Open-Meteo's licence asks for next to its data. */}
              <a
                href="https://open-meteo.com/"
                target="_blank"
                rel="noreferrer"
                title={strings.sky.credit}
                className="hover:underline"
              >
                <Weather className="mr-1 inline size-3.5 align-[-2px]" />
                {Math.round(report.temperature_c)}°C {strings.sky.names[report.condition]}
              </a>
              {' · '}
            </>
          )}
          {formatDate(day.date, user.locale, { weekday: 'short', day: 'numeric', month: 'short' })}{' '}
          · {clock(now)}
        </p>
        <h1 className="font-display text-4xl text-balance drop-shadow-md md:text-6xl">
          {strings.home.greeting[phaseAt(now)]}, {user.nickname || user.display_name}.
        </h1>
        <p>{line}</p>
        <dl className="grid max-w-md grid-cols-3 gap-2">
          {counters.map((counter) => (
            <div key={counter.label} className="rounded-xl bg-on-scene/15 p-3 backdrop-blur-md">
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
          <CloseDayButton day={day} />
          <span className="inline-flex items-center gap-1 rounded-full bg-on-scene/15 px-3 py-1.5 text-xs font-medium">
            <Flame className="size-3.5 text-highlight" />
            {day.streak.current}d streak · Score {day.score}
          </span>
        </div>
      </div>
      <div className="w-full md:w-64">
        <DayDial day={day} now={now} />
      </div>
    </section>
  )
}
