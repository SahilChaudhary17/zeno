import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { CalendarPage, PlanEvent } from '@/shared/types/planner'

interface GridProps {
  data: CalendarPage
  events: PlanEvent[]
  view: 'month' | 'week'
  month: string
  selected: string
  onSelect: (date: string) => void
  locale: string
}

const t = strings.calendar

export function Grid({ data, events, view, month, selected, onSelect, locale }: GridProps) {
  const labels = (date: string) => [
    ...events.filter((e) => e.date === date).map((e) => e.title),
    ...data.birthdays.filter((b) => b.date === date).map((b) => t.birthday(b.name)),
    ...data.bills.filter((b) => b.due_date === date && !b.paid_at).map((b) => t.due(b.name)),
    ...(view === 'week'
      ? [
          ...data.blocks.filter((b) => b.date === date).map((b) => `${b.start} ${b.title}`),
          ...data.tasks.filter((x) => x.date === date && !x.done).map((x) => x.title),
        ]
      : []),
  ]
  const limit = view === 'week' ? 12 : 2

  return (
    <div className="grid grid-cols-7 gap-1">
      {data.days.slice(0, 7).map((d) => (
        <div key={d} aria-hidden="true" className="text-center text-xs text-muted-foreground">
          {formatDate(d, locale, { weekday: 'short' })}
        </div>
      ))}
      {data.days.map((date) => {
        const items = labels(date)
        return (
          <button
            key={date}
            type="button"
            aria-pressed={date === selected}
            aria-label={`${formatDate(date, locale, { dateStyle: 'full' })}, ${items.join(', ') || t.nothing}`}
            onClick={() => onSelect(date)}
            className={cn(
              'flex min-w-0 flex-col items-stretch gap-1 overflow-hidden rounded-lg border bg-card p-1 text-left',
              view === 'week' ? 'min-h-64' : 'min-h-20',
              view === 'month' && !date.startsWith(month) && 'opacity-45',
              date === selected && 'ring-2 ring-primary',
            )}
          >
            <span
              className={cn(
                'self-start rounded-full px-1.5 text-xs font-medium',
                date === data.today && 'bg-primary text-primary-foreground',
              )}
            >
              {Number(date.slice(8))}
            </span>
            {items.slice(0, limit).map((label, i) => (
              <span key={i} className="truncate rounded bg-muted px-1 text-[11px]">
                {label}
              </span>
            ))}
            {items.length > limit && (
              <span className="text-[11px] text-muted-foreground">
                {t.more(items.length - limit)}
              </span>
            )}
          </button>
        )
      })}
    </div>
  )
}
