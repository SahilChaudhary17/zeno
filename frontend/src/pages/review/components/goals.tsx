import { EmptyHint } from '@/shared/components/empty-hint'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ReviewPage } from '@/shared/types/planner'

interface GoalsProps {
  data: ReviewPage
}

const t = strings.review

/** For each goal: tick off the next step, or put it on next week. */
export function Goals({ data }: GoalsProps) {
  const { run, pending } = useTool()
  if (!data.goals.length) return <EmptyHint text={t.noGoals} />
  return (
    <ul className="flex flex-col gap-2">
      {data.goals.map((goal) => (
        <li key={goal.id} className="flex flex-wrap items-center gap-2 text-sm">
          <div className="min-w-0 flex-1">
            <p className="font-medium">{goal.name}</p>
            <p className="text-xs text-muted-foreground">{goal.next_step ?? t.noStep}</p>
          </div>
          {goal.next_step_id && (
            <>
              <Button
                size="sm"
                disabled={pending}
                onClick={() =>
                  void run('milestone.set_done', { milestone_ref: goal.next_step_id, done: true })
                }
              >
                {t.doneIt}
              </Button>
              <Button
                size="sm"
                variant="outline"
                disabled={pending}
                onClick={() =>
                  void run('task.create', {
                    title: goal.next_step,
                    date: addDays(data.week_start, 7),
                  })
                }
              >
                {t.nextWeek}
              </Button>
            </>
          )}
        </li>
      ))}
    </ul>
  )
}
