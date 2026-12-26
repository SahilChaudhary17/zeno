import { Repeat } from 'lucide-react'
import { SectionCard } from '@/pages/home/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { addDays, formatDate, mondayOf } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

export function HabitGrid({ day, user }: Omit<HomeData, 'now'>) {
  const week = Array.from({ length: 7 }, (_, i) => addDays(mondayOf(day.date), i))
  const doneToday = day.habits.filter((h) => h.done_dates.includes(day.date)).length

  return (
    <SectionCard
      title={strings.home.habits}
      description={strings.home.habitsSummary(doneToday, day.habits.length)}
      icon={Repeat}
    >
      {!day.habits.length && (
        <p className="text-sm text-muted-foreground">{strings.home.noHabits}</p>
      )}
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {day.habits.map((habit) => (
          <li key={habit.id} className="flex flex-col gap-2 rounded-lg border p-3">
            <div>
              <p className="text-sm font-medium">{habit.name}</p>
              <p className="text-xs text-muted-foreground">
                {strings.home.perWeek(habit.done_dates.length, habit.target_per_week)}
              </p>
            </div>
            <ol className="flex justify-between">
              {week.map((date) => (
                <li
                  key={date}
                  title={formatDate(date, user.locale, { weekday: 'long' })}
                  data-done={habit.done_dates.includes(date)}
                  className={cn(
                    'flex size-6 items-center justify-center rounded-full border text-xs data-[done=true]:border-primary data-[done=true]:bg-primary data-[done=true]:text-primary-foreground',
                    date === day.date && 'ring-2 ring-ring',
                  )}
                >
                  {formatDate(date, user.locale, { weekday: 'narrow' })}
                </li>
              ))}
            </ol>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
