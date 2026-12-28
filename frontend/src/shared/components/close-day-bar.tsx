import { Check, ChevronRight, CornerUpRight, Trash2 } from 'lucide-react'
import { Button } from '@/shared/components/ui/button'
import type { Closing } from '@/shared/hooks/use-companion'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

const t = strings.closing

/** Under the question: buttons for those who would rather not talk or type. */
export function CloseDayBar({
  closing,
  busy,
  onSkip,
  onSettled,
}: {
  closing: Closing
  busy: boolean
  onSkip: () => void
  onSettled: (taskId: number) => void
}) {
  const { run, pending } = useTool()
  const leftovers = closing.step === 'leftovers' ? closing.leftovers : []

  async function settle(taskId: number, tool: string, args: Record<string, unknown> = {}) {
    if (await run(tool, { task_ref: taskId, ...args })) onSettled(taskId)
  }

  return (
    <div className="mb-2 flex flex-col gap-1.5">
      {leftovers.length > 0 && (
        <ul aria-label={t.open} className="flex max-h-40 flex-col gap-1 overflow-y-auto">
          {leftovers.map((task) => (
            <li key={task.id} className="flex items-center gap-1 rounded-lg border bg-card p-1.5">
              <span className="min-w-0 flex-1 truncate text-sm">{task.title}</span>
              <Button
                variant="outline"
                size="sm"
                disabled={pending || busy}
                aria-label={`${t.move}: ${task.title}`}
                onClick={() =>
                  void settle(task.id, 'task.update', { date: addDays(closing.date, 1) })
                }
              >
                <CornerUpRight />
                {t.move}
              </Button>
              <Button
                variant="ghost"
                size="icon"
                disabled={pending || busy}
                aria-label={`${t.done}: ${task.title}`}
                onClick={() => void settle(task.id, 'task.complete')}
              >
                <Check />
              </Button>
              <Button
                variant="ghost"
                size="icon"
                disabled={pending || busy}
                aria-label={`${t.drop}: ${task.title}`}
                onClick={() => void settle(task.id, 'task.delete')}
              >
                <Trash2 />
              </Button>
            </li>
          ))}
        </ul>
      )}
      <Button
        variant="outline"
        size="sm"
        className="self-end rounded-full"
        disabled={busy || pending}
        onClick={onSkip}
      >
        {closing.step === 'leftovers' && !leftovers.length ? t.next : t.skip}
        <ChevronRight />
      </Button>
    </div>
  )
}
