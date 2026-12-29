import { Pencil, Star, Trash2 } from 'lucide-react'
import { taskFields, taskUpdateArgs } from '@/pages/home/lib/task-form'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDuration } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { Task } from '@/shared/types/api'

export function TaskRow({ task }: { task: Task }) {
  const { run, pending } = useTool()

  return (
    <li className="flex items-center gap-2 rounded-lg border p-2 text-sm">
      <Checkbox
        checked={task.done}
        disabled={pending}
        aria-label={task.title}
        onCheckedChange={(checked) =>
          void run(checked === true ? 'task.complete' : 'task.uncomplete', { task_ref: task.id })
        }
      />
      <div className="min-w-0 flex-1">
        <span className={cn('block truncate', task.done && 'text-muted-foreground line-through')}>
          {task.title}
        </span>
        {(task.category || task.estimate_minutes) && (
          <div className="mt-0.5 flex flex-wrap items-center gap-1.5">
            {task.category && (
              <Badge variant="secondary" className="text-[10px]">
                {strings.forms.categories[task.category]}
              </Badge>
            )}
            {task.estimate_minutes && (
              <span className="text-xs text-muted-foreground">
                {formatDuration(task.estimate_minutes)}
              </span>
            )}
          </div>
        )}
      </div>
      <ToolFormDialog
        title={strings.forms.editTask}
        trigger={
          <Button
            variant="ghost"
            size="icon-sm"
            disabled={pending}
            aria-label={strings.forms.editTaskNamed(task.title)}
          >
            <Pencil className="size-3.5 text-muted-foreground" />
          </Button>
        }
        fields={taskFields(task)}
        build={(v) => ({ tool: 'task.update', args: taskUpdateArgs(task, v) })}
      />
      <Button
        variant="ghost"
        size="icon-sm"
        disabled={pending}
        aria-label={task.top_three ? strings.forms.dropTop : strings.forms.makeTop}
        onClick={() => void run('task.update', { task_ref: task.id, top_three: !task.top_three })}
      >
        <Star className={cn('size-3.5', task.top_three && 'fill-highlight text-highlight')} />
      </Button>
      <Button
        variant="ghost"
        size="icon-sm"
        disabled={pending}
        aria-label={strings.forms.deleteTask}
        onClick={() => void run('task.delete', { task_ref: task.id })}
      >
        <Trash2 className="size-3.5 text-muted-foreground" />
      </Button>
    </li>
  )
}
