import { EmptyHint } from '@/shared/components/empty-hint'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { ReviewPage } from '@/shared/types/planner'

interface HabitsProps {
  data: ReviewPage
  locale: string
}

const t = strings.review

export function Habits({ data, locale }: HabitsProps) {
  const short = (d: string) => formatDate(d, locale, { weekday: 'short' })
  if (!data.habits.length) return <EmptyHint text={t.noHabits} />
  return (
    <ul className="flex flex-col gap-2">
      {data.habits.map((habit) => (
        <li key={habit.name} className="flex items-center gap-2 text-sm">
          <span className="min-w-0 flex-1 truncate">{habit.name}</span>
          {data.days.map((day) => {
            const done = habit.done.includes(day)
            const label = done ? t.done(short(day)) : t.missed(short(day))
            return (
              <span
                key={day}
                role="img"
                title={label}
                aria-label={label}
                className={cn('size-5 rounded', done ? 'bg-primary-ink' : 'bg-muted')}
              />
            )
          })}
        </li>
      ))}
    </ul>
  )
}
