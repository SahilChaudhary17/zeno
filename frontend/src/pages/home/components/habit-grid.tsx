import { Flame, Plus, Repeat } from 'lucide-react'
import { SectionCard } from '@/pages/home/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate, mondayOf } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

export function HabitGrid({ day, user }: Omit<HomeData, 'now'>) {
  const { run, pending } = useTool()
  const week = Array.from({ length: 7 }, (_, i) => addDays(mondayOf(day.date), i))
  const doneToday = day.habits.filter((h) => h.done_dates.includes(day.date)).length

  return (
    <SectionCard
      title={strings.home.habits}
      description={strings.home.habitsSummary(doneToday, day.habits.length)}
      icon={Repeat}
      action={
        <ToolFormDialog
          title={strings.forms.newHabit}
          trigger={
            <Button size="sm" variant="outline">
              <Plus />
              {strings.home.add}
            </Button>
          }
          fields={[
            {
              name: 'name',
              label: strings.forms.habitName,
              type: 'text',
              maxLength: 40,
              required: true,
            },
            {
              name: 'target_per_week',
              label: strings.forms.perWeek,
              type: 'number',
              initial: '5',
              min: 1,
              max: 7,
              required: true,
            },
          ]}
          build={(v) => ({
            tool: 'habit.create',
            args: { name: String(v.name), target_per_week: Number(v.target_per_week) },
          })}
        />
      }
    >
      {!day.habits.length && (
        <p className="text-sm text-muted-foreground">{strings.home.noHabits}</p>
      )}
      <ul className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {day.habits.map((habit) => (
          <li key={habit.id} className="flex flex-col gap-2 rounded-lg border p-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <p className="text-sm font-medium">{habit.name}</p>
                <p className="text-xs text-muted-foreground">
                  {strings.home.perWeek(habit.done_dates.length, habit.target_per_week)}
                </p>
              </div>
              {habit.streak > 0 && (
                <span className="flex items-center gap-0.5 text-xs font-medium text-amber-600 dark:text-amber-400">
                  <Flame className="size-3.5" />
                  {habit.streak}d
                </span>
              )}
            </div>
            <ol className="flex justify-between">
              {week.map((date) => {
                const done = habit.done_dates.includes(date)
                const label = `${habit.name}, ${formatDate(date, user.locale, { weekday: 'long' })}`
                return (
                  <li key={date}>
                    <button
                      type="button"
                      disabled={pending}
                      aria-label={label}
                      aria-pressed={done}
                      title={formatDate(date, user.locale, { weekday: 'long' })}
                      data-done={done}
                      onClick={() =>
                        void run(done ? 'habit.unlog' : 'habit.log', {
                          habit_ref: habit.id,
                          date,
                        })
                      }
                      className={cn(
                        'flex size-7 items-center justify-center rounded-full border text-xs transition-colors hover:bg-accent disabled:opacity-50 data-[done=true]:border-primary data-[done=true]:bg-primary data-[done=true]:text-primary-foreground',
                        date === day.date && 'ring-2 ring-ring',
                      )}
                    >
                      {formatDate(date, user.locale, { weekday: 'narrow' })}
                    </button>
                  </li>
                )
              })}
            </ol>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
