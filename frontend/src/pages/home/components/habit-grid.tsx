import { Archive, Flame, Pencil, Plus, Repeat } from 'lucide-react'
import { SectionCard } from '@/shared/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import {
  ToolFormDialog,
  type FormField,
  type FormValues,
} from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate, mondayOf } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import { weekdayOf, type Weekday } from '@/shared/lib/weekdays'
import type { Habit } from '@/shared/types/api'

const under7 = (v: FormValues) => Number(v.target_per_week) < 7

function habitFields(name = '', perWeek = 5, days: Weekday[] = []): FormField[] {
  return [
    {
      name: 'name',
      label: strings.forms.habitName,
      type: 'text',
      initial: name,
      maxLength: 40,
      required: true,
    },
    {
      name: 'target_per_week',
      label: strings.forms.perWeek,
      type: 'number',
      initial: String(perWeek),
      min: 1,
      max: 7,
      required: true,
    },
    {
      name: 'weekdays',
      label: strings.forms.habitDays,
      type: 'weekdays',
      initial: days.join(','),
      hint: (v) => strings.forms.habitDaysHint(Number(v.target_per_week)),
      showIf: under7,
    },
  ]
}

/** The weekdays to send: only below seven a week, where they can narrow the days. */
function chosenDays(v: FormValues): Weekday[] {
  return under7(v) ? (String(v.weekdays).split(',').filter(Boolean) as Weekday[]) : []
}

function daysLabel(habit: Habit): string | null {
  return habit.weekdays.length
    ? habit.weekdays.map((d) => strings.weekdays.short[d]).join(' · ')
    : null
}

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
          fields={habitFields()}
          build={(v) => {
            const days = chosenDays(v)
            return {
              tool: 'habit.create',
              args: {
                name: String(v.name),
                target_per_week: Number(v.target_per_week),
                ...(days.length ? { weekdays: days } : {}),
              },
            }
          }}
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
                  {daysLabel(habit) && ` · ${daysLabel(habit)}`}
                </p>
              </div>
              <div className="flex items-center gap-0.5">
                {habit.streak > 0 && (
                  <span className="mr-1 flex items-center gap-0.5 text-xs font-medium text-warning">
                    <Flame className="size-3.5" />
                    {habit.streak}d
                  </span>
                )}
                <ToolFormDialog
                  title={strings.forms.editHabit}
                  trigger={
                    <Button
                      variant="ghost"
                      size="icon-sm"
                      disabled={pending}
                      aria-label={strings.forms.editHabitNamed(habit.name)}
                    >
                      <Pencil className="size-3.5" />
                    </Button>
                  }
                  fields={habitFields(habit.name, habit.target_per_week, habit.weekdays)}
                  build={(v) => ({
                    tool: 'habit.update',
                    // The whole form: the backend changes only what differs. [] = any days.
                    args: {
                      habit_ref: habit.id,
                      name: String(v.name),
                      target_per_week: Number(v.target_per_week),
                      weekdays: chosenDays(v),
                    },
                  })}
                />
                <Button
                  variant="ghost"
                  size="icon-sm"
                  disabled={pending}
                  aria-label={strings.forms.archiveHabit(habit.name)}
                  title={strings.forms.archiveHint}
                  onClick={() => void run('habit.archive', { habit_ref: habit.id })}
                >
                  <Archive className="size-3.5 text-muted-foreground" />
                </Button>
              </div>
            </div>
            <ol className="flex justify-between">
              {week.map((date) => {
                const done = habit.done_dates.includes(date)
                const ahead = date > day.date // a day to come can't be ticked yet
                // A day off can still be ticked; it is shown lighter.
                const off = habit.weekdays.length > 0 && !habit.weekdays.includes(weekdayOf(date))
                const label = `${habit.name}, ${formatDate(date, user.locale, { weekday: 'long' })}${off ? `, ${strings.forms.dayOff}` : ''}`
                return (
                  <li key={date}>
                    <button
                      type="button"
                      disabled={pending || (ahead && !done)}
                      aria-label={label}
                      aria-pressed={done}
                      title={formatDate(date, user.locale, { weekday: 'long' })}
                      data-done={done}
                      data-off={off}
                      onClick={() =>
                        void run(done ? 'habit.unlog' : 'habit.log', {
                          habit_ref: habit.id,
                          date,
                        })
                      }
                      className={cn(
                        'flex size-7 items-center justify-center rounded-full border text-xs transition-colors hover:bg-accent disabled:opacity-50 data-[done=true]:border-primary data-[done=true]:bg-primary data-[done=true]:text-primary-foreground data-[off=true]:border-dashed data-[off=true]:text-muted-foreground',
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
