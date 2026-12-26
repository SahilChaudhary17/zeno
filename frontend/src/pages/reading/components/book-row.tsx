import { DeleteButton } from '@/shared/components/delete-button'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Badge } from '@/shared/components/ui/badge'
import { strings } from '@/shared/lib/strings'
import type { ShelfBook } from '@/shared/types/planner'

interface BookRowProps {
  book: ShelfBook
}

const t = strings.reading

export function BookRow({ book }: BookRowProps) {
  return (
    <li className="flex items-center gap-2 text-sm">
      <ToolFormDialog
        trigger={
          <button
            type="button"
            aria-label={t.open(book.title)}
            className="min-w-0 flex-1 truncate rounded text-left hover:underline"
          >
            {book.title}
            {book.rating && <span className="ml-2 text-amber-500">{'★'.repeat(book.rating)}</span>}
          </button>
        }
        title={book.title}
        description={book.notes ?? t.page(book.current_page, book.total_pages)}
        fields={[
          {
            name: 'status',
            label: t.status,
            type: 'select',
            initial: book.status,
            options: (['want', 'reading', 'read'] as const).map((value) => ({
              value,
              label: t.filters[value],
            })),
          },
          {
            name: 'page',
            label: t.currentPage,
            type: 'number',
            initial: String(book.current_page),
            min: 0,
            max: book.total_pages,
          },
          {
            name: 'rating',
            label: t.rating,
            type: 'number',
            initial: String(book.rating ?? ''),
            min: 1,
            max: 5,
          },
          {
            name: 'notes',
            label: t.notes,
            type: 'text',
            initial: book.notes ?? '',
            maxLength: 1000,
          },
        ]}
        build={(v) => ({
          tool: 'book.update',
          args: {
            book_ref: book.id,
            // Only send a status that changed: "read" would overwrite the page.
            status: v.status === book.status ? null : v.status,
            current_page: Number(v.page),
            rating: v.rating ? Number(v.rating) : null,
            notes: v.notes || null,
          },
        })}
      />
      <Badge variant="secondary">{t.filters[book.status]}</Badge>
      <DeleteButton name={book.title} tool="book.delete" args={{ book_ref: book.id }} />
    </li>
  )
}
