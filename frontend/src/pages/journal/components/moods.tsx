import { Smile } from 'lucide-react'
import { SectionCard } from '@/shared/components/section-card'
import { addDays, formatDate } from '@/shared/lib/format'
import { MOOD_CLASS, MOOD_LEVEL } from '@/shared/lib/mood'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { JournalPage } from '@/shared/types/planner'

interface MoodsProps {
  data: JournalPage
  locale: string
}

const t = strings.journal

export function Moods({ data, locale }: MoodsProps) {
  const byDate = new Map(data.moods.map((m) => [m.date, m.mood]))
  const span = (days: number) =>
    Array.from({ length: days }, (_, i) => addDays(data.today, i - days + 1))
  const label = (date: string) => {
    const mood = byDate.get(date)
    return `${formatDate(date, locale, { day: 'numeric', month: 'short' })}: ${mood ? t.moods[mood] : t.noMood}`
  }
  const month = span(30)
  const points = month.flatMap((date, i) => {
    const mood = byDate.get(date)
    return mood ? [`${(i / 29) * 300},${70 - MOOD_LEVEL[mood] * 15}`] : []
  })

  return (
    <SectionCard title={t.mood} icon={Smile}>
      <svg
        viewBox="-4 0 308 70"
        role="img"
        aria-label={`${t.mood}: ${month
          .filter((d) => byDate.has(d))
          .map(label)
          .join('; ')}`}
        className="h-20 w-full"
      >
        <polyline
          points={points.join(' ')}
          fill="none"
          className="stroke-primary-ink"
          strokeWidth="2"
        />
        {points.map((p) => (
          <circle
            key={p}
            cx={p.split(',')[0]}
            cy={p.split(',')[1]}
            r="3"
            className="fill-primary-ink"
          />
        ))}
      </svg>
      <h3 className="text-sm font-medium">{t.year}</h3>
      <div className="grid grid-flow-col grid-rows-7 gap-px overflow-x-auto">
        {span(364).map((date) => {
          const mood = byDate.get(date)
          return (
            <span
              key={date}
              title={label(date)}
              className={cn('size-2 rounded-[2px]', mood ? MOOD_CLASS[mood] : 'bg-muted')}
            />
          )
        })}
      </div>
      <ul className="flex flex-wrap gap-3 text-xs">
        {Object.entries(MOOD_CLASS).map(([mood, color]) => (
          <li key={mood} className="flex items-center gap-1">
            <span className={cn('size-2 rounded-full', color)} />
            {t.moods[mood]}
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
