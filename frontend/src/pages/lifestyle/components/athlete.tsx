import { Footprints, Timer } from 'lucide-react'
import { useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDate } from '@/shared/lib/format'
import { clock } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { LifestylePage } from '@/shared/types/planner'

interface AthleteProps {
  data: LifestylePage
  locale: string
}

const t = strings.athlete
const KM = { '5k': 5, '10k': 10, half: 21.0975, marathon: 42.195 }
const RANGE = { '5k': [15, 60], '10k': [30, 120], half: [60, 240], marathon: [150, 420] }
// Seconds per km relative to race pace, and distance as a share of the long run.
const RUNS: Record<string, { slower: number; share: number }> = {
  intervals: { slower: -15, share: 0.45 },
  easy: { slower: 75, share: 0.5 },
  tempo: { slower: 10, share: 0.55 },
  long: { slower: 60, share: 1 },
}
const LONG_KM = { '5k': 8, '10k': 12, half: 18, marathon: 28 }
const duration = (seconds: number) => {
  const h = Math.floor(seconds / 3600)
  return h ? `${h}:${clock(seconds % 3600).padStart(5, '0')}` : clock(seconds)
}

export function Athlete({ data, locale }: AthleteProps) {
  const { run, pending } = useTool()
  const [distance, setDistance] = useState(data.athlete.distance)
  const [minutes, setMinutes] = useState(data.athlete.minutes)
  const [dragging, setDragging] = useState<number | null>(null)
  const [low, high] = RANGE[distance]
  const goal = Math.min(Math.max(minutes, low), high)
  const km = KM[distance]
  const pace = Math.round((goal * 60) / km)
  const marks = km <= 10 ? Array.from({ length: km }, (_, i) => i + 1) : [5, 10, 15, 20, 30, 40]

  // 2024-01-01 was a Monday; only the weekday name is used.
  const weekday = (i: number) => formatDate(`2024-01-0${i + 1}`, locale, { weekday: 'short' })
  const todayIndex = (new Date(`${data.today}T00:00:00Z`).getUTCDay() + 6) % 7
  const savedPace = Math.round((data.athlete.minutes * 60) / KM[data.athlete.distance])
  const plan = (kind: string) => {
    const spec = RUNS[kind]
    if (!spec) return null
    const length = Math.round(LONG_KM[data.athlete.distance] * spec.share * 2) / 2
    const each = savedPace + spec.slower
    return { length, each, minutes: Math.round((length * each) / 60) }
  }
  const swap = (from: number, to: number) => {
    if (from !== to) void run('athlete.move_run', { from_day: from, to_day: to })
  }
  const today = plan(data.athlete.week[todayIndex])

  return (
    <div className="grid items-start gap-4 lg:grid-cols-2">
      <SectionCard title={t.race} icon={Timer} description={t.goalTime(duration(goal * 60))}>
        <div className="flex flex-wrap gap-2">
          {Object.entries(t.distances).map(([key, label]) => (
            <Button
              key={key}
              size="sm"
              variant={distance === key ? 'default' : 'outline'}
              onClick={() => setDistance(key as typeof distance)}
            >
              {label}
            </Button>
          ))}
        </div>
        <input
          type="range"
          aria-label={t.goalTime(duration(goal * 60))}
          min={low}
          max={high}
          value={goal}
          onChange={(e) => setMinutes(Number(e.target.value))}
        />
        <p className="text-2xl font-semibold">{t.pace(clock(pace))}</p>
        <ul aria-label={t.splits} className="grid grid-cols-3 gap-1 text-sm">
          {marks
            .filter((m) => m <= km)
            .map((m) => (
              <li key={m} className="rounded bg-muted px-2 py-1">
                {t.split(String(m), duration(m * pace))}
              </li>
            ))}
        </ul>
        <Button
          className="self-start"
          disabled={pending}
          onClick={() => void run('athlete.set_goal', { distance, minutes: goal })}
        >
          {t.saveGoal}
        </Button>
      </SectionCard>
      <SectionCard title={t.week} icon={Footprints} description={t.weekHint}>
        <ul className="flex flex-col gap-1">
          {data.athlete.week.map((kind, i) => {
            const detail = plan(kind)
            return (
              <li
                key={i}
                draggable
                onDragStart={() => setDragging(i)}
                onDragOver={(e) => e.preventDefault()}
                onDrop={() => dragging !== null && swap(dragging, i)}
                className={cn(
                  'flex cursor-grab items-center gap-2 rounded-lg border p-2 text-sm',
                  i === todayIndex && 'ring-2 ring-primary',
                )}
              >
                <span className="w-10 text-muted-foreground">{weekday(i)}</span>
                <span className="min-w-0 flex-1">
                  <strong>{t.runs[kind]}</strong>
                  {detail && (
                    <span className="block text-xs text-muted-foreground">
                      {t.kmPace(String(detail.length), clock(detail.each))}
                    </span>
                  )}
                </span>
                <NativeSelect
                  aria-label={t.swap(weekday(i))}
                  className="h-8 w-20 text-xs"
                  value={i}
                  onChange={(e) => swap(i, Number(e.target.value))}
                >
                  {data.athlete.week.map((_, d) => (
                    <option key={d} value={d}>
                      {weekday(d)}
                    </option>
                  ))}
                </NativeSelect>
              </li>
            )
          })}
        </ul>
        <p className="text-sm font-medium">
          {t.today}: {t.runs[data.athlete.week[todayIndex]]}
        </p>
        {today && (
          <Button
            variant="secondary"
            className="self-start"
            disabled={pending}
            onClick={() =>
              void run('practice.log', { kind: 'run', minutes: today.minutes, date: data.today })
            }
          >
            {t.logRun(today.minutes)}
          </Button>
        )}
      </SectionCard>
    </div>
  )
}
