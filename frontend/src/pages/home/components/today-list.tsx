import { ListTodo, Plus } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { TaskRow } from '@/pages/home/components/task-row'
import type { HomeData } from '@/pages/home/types/home'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { Progress } from '@/shared/components/ui/progress'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDuration } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

export function TodayList({ day }: Pick<HomeData, 'day'>) {
  const { run, pending } = useTool()
  const [quickTitle, setQuickTitle] = useState('')
  const done = day.tasks.filter((t) => t.done).length
  const remainingMinutes = day.tasks
    .filter((t) => !t.done && t.estimate_minutes)
    .reduce((sum, t) => sum + (t.estimate_minutes ?? 0), 0)
  const description =
    remainingMinutes > 0
      ? `${strings.home.tasksSummary(done, day.tasks.length)} · ${formatDuration(remainingMinutes)} left`
      : strings.home.tasksSummary(done, day.tasks.length)
  const groups = [
    [strings.home.topThree, day.tasks.filter((t) => t.top_three)],
    [strings.home.later, day.tasks.filter((t) => !t.top_three)],
  ] as const

  const onQuickAdd = async (event: FormEvent) => {
    event.preventDefault()
    const title = quickTitle.trim()
    if (!title) return
    if (await run('task.create', { title, date: day.date })) {
      setQuickTitle('')
    }
  }

  return (
    <SectionCard
      title={strings.home.today}
      description={description}
      icon={ListTodo}
      action={
        <ToolFormDialog
          title={strings.forms.addTask}
          trigger={
            <Button size="sm" variant="outline">
              <Plus />
              {strings.home.add}
            </Button>
          }
          fields={[
            {
              name: 'title',
              label: strings.forms.taskTitle,
              type: 'text',
              maxLength: 120,
              required: true,
            },
            {
              name: 'minutes',
              label: strings.forms.minutes,
              type: 'number',
              min: 5,
              max: 480,
            },
            {
              name: 'category',
              label: strings.forms.category,
              type: 'select',
              initial: '',
              options: [
                { value: '', label: strings.forms.noCategory },
                ...Object.entries(strings.forms.categories).map(([value, label]) => ({
                  value,
                  label,
                })),
              ],
            },
            { name: 'top_three', label: strings.forms.topThree, type: 'checkbox' },
          ]}
          build={(v) => ({
            tool: 'task.create',
            args: {
              title: String(v.title),
              date: day.date,
              top_three: v.top_three === true,
              ...(v.minutes ? { minutes: Number(v.minutes) } : {}),
              ...(v.category ? { category: String(v.category) } : {}),
            },
          })}
        />
      }
    >
      <Progress
        value={day.tasks.length ? (done / day.tasks.length) * 100 : 0}
        aria-label={strings.home.today}
        className="h-1.5"
      />
      <form onSubmit={onQuickAdd} className="flex gap-2">
        <Input
          placeholder="Add a task and press Enter…"
          value={quickTitle}
          onChange={(e) => setQuickTitle(e.target.value)}
          maxLength={120}
          disabled={pending}
          aria-label="Quick add task"
        />
        <Button
          type="submit"
          size="sm"
          variant="secondary"
          disabled={pending || !quickTitle.trim()}
        >
          {strings.home.add}
        </Button>
      </form>
      {!day.tasks.length && <p className="text-sm text-muted-foreground">{strings.home.noTasks}</p>}
      {groups.map(
        ([label, tasks]) =>
          tasks.length > 0 && (
            <div key={label} className="flex flex-col gap-2">
              <h3 className="text-xs font-semibold text-muted-foreground uppercase">{label}</h3>
              <ul className="flex flex-col gap-2">
                {tasks.map((task) => (
                  <TaskRow key={task.id} task={task} />
                ))}
              </ul>
            </div>
          ),
      )}
    </SectionCard>
  )
}
