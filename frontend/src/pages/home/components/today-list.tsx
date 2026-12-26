import { ListTodo, Plus } from 'lucide-react'
import { SectionCard } from '@/pages/home/components/section-card'
import { TaskRow } from '@/pages/home/components/task-row'
import type { HomeData } from '@/pages/home/types/home'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { strings } from '@/shared/lib/strings'

export function TodayList({ day }: Pick<HomeData, 'day'>) {
  const done = day.tasks.filter((t) => t.done).length
  const groups = [
    [strings.home.topThree, day.tasks.filter((t) => t.top_three)],
    [strings.home.later, day.tasks.filter((t) => !t.top_three)],
  ] as const

  return (
    <SectionCard
      title={strings.home.today}
      description={strings.home.tasksSummary(done, day.tasks.length)}
      icon={ListTodo}
      action={
        <span title={strings.home.soon}>
          <Button size="sm" variant="outline" disabled>
            <Plus />
            {strings.home.add}
          </Button>
        </span>
      }
    >
      <Progress
        value={day.tasks.length ? (done / day.tasks.length) * 100 : 0}
        aria-label={strings.home.today}
        className="h-1.5"
      />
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
