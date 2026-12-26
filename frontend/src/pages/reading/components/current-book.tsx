import { BookOpen } from 'lucide-react'
import { useState } from 'react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { ReadingPage, ShelfBook } from '@/shared/types/planner'

interface CurrentBookProps {
  data: ReadingPage
}

interface PageSliderProps {
  book: ShelfBook
}

const t = strings.reading

function PageSlider({ book }: PageSliderProps) {
  const { run, pending } = useTool()
  const [page, setPage] = useState(book.current_page)
  const commit = () => {
    if (page !== book.current_page) {
      void run('book.update', { book_ref: book.id, current_page: page })
    }
  }
  return (
    <label className="flex flex-col gap-1 text-sm">
      {t.page(page, book.total_pages)}
      <input
        type="range"
        aria-label={t.moveSlider}
        min={0}
        max={book.total_pages}
        value={page}
        disabled={pending}
        onChange={(e) => setPage(Number(e.target.value))}
        onPointerUp={commit}
        onKeyUp={commit}
      />
    </label>
  )
}

export function CurrentBook({ data }: CurrentBookProps) {
  const { run, pending } = useTool()
  const book = data.books.find((b) => b.is_current && b.status === 'reading')
  const left = book ? book.total_pages - book.current_page : 0

  return (
    <SectionCard title={t.current} icon={BookOpen} description={book?.title}>
      {!book ? (
        <EmptyHint text={t.none} />
      ) : (
        <>
          <Progress value={(book.current_page / book.total_pages) * 100} />
          <PageSlider key={`${book.id}-${book.current_page}`} book={book} />
          <div className="flex gap-2">
            {left > 0 && (
              <Button
                disabled={pending}
                onClick={() =>
                  void run('reading.log_pages', {
                    book_ref: book.id,
                    pages: Math.min(10, left),
                    date: data.today,
                  })
                }
              >
                {t.log(Math.min(10, left))}
              </Button>
            )}
            <Button
              variant="outline"
              disabled={pending}
              onClick={() => void run('book.update', { book_ref: book.id, status: 'read' })}
            >
              {t.finish}
            </Button>
          </div>
        </>
      )}
    </SectionCard>
  )
}
