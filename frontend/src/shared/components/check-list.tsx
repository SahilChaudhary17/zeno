import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { QuickAdd } from '@/shared/components/quick-add'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { useTool } from '@/shared/hooks/use-tool'
import { cn } from '@/shared/lib/utils'
import type { ListItem } from '@/shared/types/planner'

interface CheckListProps {
  /** Which list new items join, e.g. `{ list: 'packing', event_ref: 4 }`. */
  target: Record<string, unknown>
  items: ListItem[]
  addLabel: string
  empty: string
  note?: (item: ListItem) => string | undefined
}

export function CheckList({ target, items, addLabel, empty, note }: CheckListProps) {
  const { run, pending } = useTool()
  return (
    <div className="flex flex-col gap-2">
      {items.length === 0 && <EmptyHint text={empty} />}
      <ul className="flex flex-col gap-1">
        {items.map((item) => (
          <li key={item.id} className="flex items-center gap-2">
            <Checkbox
              aria-label={item.text}
              checked={item.done}
              disabled={pending}
              onCheckedChange={(checked) =>
                void run('list.set_done', { item_ref: item.id, done: checked === true }, true)
              }
            />
            <span
              className={cn(
                'min-w-0 flex-1 text-sm break-words',
                item.done && 'text-muted-foreground line-through',
              )}
            >
              {item.text}
              {note?.(item) && (
                <span className="ml-2 text-xs text-muted-foreground">{note(item)}</span>
              )}
            </span>
            <DeleteButton name={item.text} tool="list.delete" args={{ item_ref: item.id }} />
          </li>
        ))}
      </ul>
      <QuickAdd label={addLabel} tool="list.add" args={(text) => ({ ...target, text })} />
    </div>
  )
}
