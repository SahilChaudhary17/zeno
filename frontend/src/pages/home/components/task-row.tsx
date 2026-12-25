import { Checkbox } from '@/shared/components/ui/checkbox'
import { cn } from '@/shared/lib/utils'
import type { Task } from '@/shared/types/api'

export function TaskRow({ task }: { task: Task }) {
  return (
    <li className="flex items-center gap-3 rounded-lg border p-2 text-sm">
      {/* Ticking a task goes through the tool executor, which isn't built yet. */}
      <Checkbox checked={task.done} disabled aria-label={task.title} />
      <span className={cn('min-w-0 flex-1', task.done && 'text-muted-foreground line-through')}>
        {task.title}
      </span>
    </li>
  )
}
