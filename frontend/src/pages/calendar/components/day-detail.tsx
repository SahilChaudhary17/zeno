import { CalendarDays, Wand2 } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { FromGoogle } from '@/shared/components/google/from-google'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { CalendarPage, PlanEvent } from '@/shared/types/planner'

interface DayDetailProps {
  data: CalendarPage
  events: PlanEvent[]
  date: string
  locale: string
}

const t = strings.calendar

export function DayDetail({ data, events, date, locale }: DayDetailProps) {
  const { run, pending } = useTool()
  const mine = events.filter((e) => e.date === date)
  const blocks = data.blocks.filter((b) => b.date === date)
  const tasks = data.tasks.filter((x) => x.date === date)
  const birthdays = data.birthdays.filter((b) => b.date === date)
  const bills = data.bills.filter((b) => b.due_date === date && !b.paid_at)
  const empty =
    !mine.length && !blocks.length && !tasks.length && !birthdays.length && !bills.length
  // The backend accepts tasks and plans from a week back to 30 days ahead.
  const plannable = date >= data.today && date <= addDays(data.today, 30)

  return (
    <SectionCard
      title={formatDate(date, locale, { weekday: 'long', day: 'numeric', month: 'short' })}
      icon={CalendarDays}
    >
      <div className="flex flex-wrap gap-2">
        <ToolFormDialog
          trigger={<Button size="sm">{t.addEvent}</Button>}
          title={t.addEvent}
          fields={[
            { name: 'title', label: t.what, type: 'text', required: true, maxLength: 80 },
            { name: 'date', label: t.date, type: 'date', required: true, initial: date },
            { name: 'start', label: t.start, type: 'time' },
            { name: 'end', label: t.end, type: 'time' },
            {
              name: 'category',
              label: t.category,
              type: 'select',
              initial: 'me',
              options: Object.entries(t.categories).map(([value, label]) => ({ value, label })),
            },
          ]}
          build={(v) => ({
            tool: 'event.create',
            args: {
              title: v.title,
              date: v.date,
              kind: v.category === 'trips' ? 'trip' : 'other',
              start: v.start || null,
              end: v.end || null,
              category: v.category,
            },
          })}
        />
        {plannable && (
          <>
            <ToolFormDialog
              trigger={
                <Button size="sm" variant="outline">
                  {t.addTask}
                </Button>
              }
              title={t.addTask}
              fields={[{ name: 'title', label: t.what, type: 'text', required: true }]}
              build={(v) => ({ tool: 'task.create', args: { title: v.title, date } })}
            />
            <Button
              size="sm"
              variant="outline"
              disabled={pending}
              onClick={() => void run('day.plan', { date })}
            >
              <Wand2 />
              {t.plan}
            </Button>
          </>
        )}
      </div>
      {empty && <EmptyHint text={t.nothing} />}
      <ul className="flex flex-col gap-1 text-sm">
        {birthdays.map((b) => (
          <li key={`b${b.person_id}`}>{t.birthday(b.name)}</li>
        ))}
        {bills.map((b) => (
          <li key={`bill${b.id}`}>{t.due(b.name)}</li>
        ))}
        {blocks.map((b) => (
          <li key={`k${b.id}`} className="flex items-center gap-2">
            <span className="text-muted-foreground tabular-nums">
              {b.start}–{b.end}
            </span>
            <span className="flex-1">{b.title}</span>
            <DeleteButton name={b.title} tool="block.delete" args={{ block_ref: b.id }} />
          </li>
        ))}
        {mine.map((e) => (
          <li key={`e${e.id}`} className="flex items-center gap-2">
            {e.start && <span className="text-muted-foreground tabular-nums">{e.start}</span>}
            <span className="flex-1">{e.title}</span>
            {e.source === 'google' && <FromGoogle />}
            <ToolFormDialog
              trigger={
                <Button size="sm" variant="ghost">
                  {t.move}
                </Button>
              }
              title={t.moveEvent}
              fields={[
                { name: 'date', label: t.date, type: 'date', required: true, initial: e.date },
                { name: 'start', label: t.start, type: 'time', initial: e.start ?? '' },
                { name: 'end', label: t.end, type: 'time', initial: e.end ?? '' },
              ]}
              build={(v) => ({
                tool: 'event.update',
                args: { event_ref: e.id, date: v.date, start: v.start || null, end: v.end || null },
              })}
            />
            <DeleteButton name={e.title} tool="event.delete" args={{ event_ref: e.id }} />
          </li>
        ))}
        {tasks.map((x) => (
          <li key={`t${x.id}`} className="flex items-center gap-2">
            <Checkbox
              aria-label={x.title}
              checked={x.done}
              disabled={pending}
              onCheckedChange={(on) =>
                void run(on === true ? 'task.complete' : 'task.uncomplete', { task_ref: x.id })
              }
            />
            <span className={cn('flex-1', x.done && 'text-muted-foreground line-through')}>
              {x.title}
            </span>
            <DeleteButton name={x.title} tool="task.delete" args={{ task_ref: x.id }} />
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
