import { ArrowDown, ArrowUp, Library } from 'lucide-react'
import { useState } from 'react'
import { BookRow } from '@/pages/reading/components/book-row'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { ReadingPage } from '@/shared/types/planner'

interface ShelfProps {
  data: ReadingPage
}

const t = strings.reading
type Filter = keyof typeof t.filters

export function Shelf({ data }: ShelfProps) {
  const { run, pending } = useTool()
  const [filter, setFilter] = useState<Filter>('all')
  const shown = data.books.filter((b) => filter === 'all' || b.status === filter)
  const queue = data.books.filter((b) => b.status === 'want')
  const move = (id: number, direction: 'up' | 'down') =>
    void run('book.move', { book_ref: id, direction }, true)

  return (
    <SectionCard
      title={t.shelf}
      icon={Library}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addBook}</Button>}
          title={t.addBook}
          fields={[
            { name: 'title', label: t.bookTitle, type: 'text', required: true, maxLength: 120 },
            {
              name: 'pages',
              label: t.totalPages,
              type: 'number',
              required: true,
              min: 1,
              max: 5000,
            },
            {
              name: 'status',
              label: t.status,
              type: 'select',
              initial: 'want',
              options: (['want', 'reading', 'read'] as const).map((value) => ({
                value,
                label: t.filters[value],
              })),
            },
          ]}
          build={(v) => ({
            tool: 'book.add',
            args: { title: v.title, total_pages: Number(v.pages), status: v.status },
          })}
        />
      }
    >
      <ToggleGroup
        type="single"
        variant="outline"
        size="sm"
        value={filter}
        onValueChange={(v) => v && setFilter(v as Filter)}
      >
        {Object.entries(t.filters).map(([value, label]) => (
          <ToggleGroupItem key={value} value={value}>
            {label}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      {shown.length === 0 && <EmptyHint text={t.emptyShelf} />}
      <ul className="flex flex-col gap-1">
        {shown.map((book) => (
          <BookRow key={book.id} book={book} />
        ))}
      </ul>
      <h3 className="text-sm font-medium">{t.queue}</h3>
      {queue.length === 0 && <EmptyHint text={t.queueEmpty} />}
      <ol className="flex flex-col gap-1">
        {queue.map((book, i) => (
          <li key={book.id} className="flex items-center gap-2 text-sm">
            <span className="w-5 text-muted-foreground">{i + 1}</span>
            <span className="min-w-0 flex-1 truncate">{book.title}</span>
            <Button
              size="sm"
              variant="outline"
              disabled={pending}
              onClick={() => void run('book.update', { book_ref: book.id, status: 'reading' })}
            >
              {t.start}
            </Button>
            <Button
              size="icon-sm"
              variant="ghost"
              aria-label={strings.goals.up(book.title)}
              disabled={pending || i === 0}
              onClick={() => move(book.id, 'up')}
            >
              <ArrowUp />
            </Button>
            <Button
              size="icon-sm"
              variant="ghost"
              aria-label={strings.goals.down(book.title)}
              disabled={pending || i === queue.length - 1}
              onClick={() => move(book.id, 'down')}
            >
              <ArrowDown />
            </Button>
          </li>
        ))}
      </ol>
    </SectionCard>
  )
}
