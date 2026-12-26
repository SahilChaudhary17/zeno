import { useState } from 'react'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { GoalsPage } from '@/shared/types/planner'

interface WeekBoardProps {
  data: GoalsPage
  locale: string
}

const t = strings.goals

/** Seven columns. Drag a chip to another day, or use its day picker. */
export function WeekBoard({ data, locale }: WeekBoardProps) {
  const { run, pending } = useTool()
  const [dragging, setDragging] = useState<number | null>(null)
  const short = (date: string) => formatDate(date, locale, { weekday: 'short', day: 'numeric' })
  const move = (id: number, date: string) => {
    const task = data.tasks.find((x) => x.id === id)
    if (task && task.date !== date) void run('task.update', { task_ref: id, date })
  }

  return (
    <div className="grid gap-2 sm:grid-cols-4 xl:grid-cols-7">
      {data.week.map((date) => (
        <section
          key={date}
          aria-label={short(date)}
          onDragOver={(e) => e.preventDefault()}
          onDrop={() => dragging !== null && move(dragging, date)}
          className={cn(
            'flex min-h-40 flex-col gap-2 rounded-xl border bg-card p-2',
            date === data.today && 'ring-2 ring-primary',
          )}
        >
          <h2 className="text-sm font-medium">{short(date)}</h2>
          {data.tasks
            .filter((x) => x.date === date)
            .map((task) => (
              <div
                key={task.id}
                draggable
                onDragStart={() => setDragging(task.id)}
                className="cursor-grab rounded-lg bg-muted p-2 text-xs"
              >
                <p className={cn('break-words', task.done && 'line-through opacity-60')}>
                  {task.title}
                </p>
                <NativeSelect
                  aria-label={t.moveTo(task.title)}
                  className="mt-1 h-7 w-full text-xs"
                  disabled={pending}
                  value={task.date}
                  onChange={(e) => move(task.id, e.target.value)}
                >
                  {data.week.map((d) => (
                    <option key={d} value={d}>
                      {short(d)}
                    </option>
                  ))}
                </NativeSelect>
              </div>
            ))}
          <ToolFormDialog
            trigger={
              <Button variant="ghost" size="sm" className="mt-auto">
                {t.addPlan}
              </Button>
            }
            title={`${t.addPlan}: ${short(date)}`}
            fields={[{ name: 'title', label: strings.calendar.what, type: 'text', required: true }]}
            build={(v) => ({ tool: 'task.create', args: { title: v.title, date } })}
          />
        </section>
      ))}
    </div>
  )
}
