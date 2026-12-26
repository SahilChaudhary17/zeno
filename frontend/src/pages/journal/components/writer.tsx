import { ChevronLeft, ChevronRight, PenLine } from 'lucide-react'
import { useState } from 'react'
import { EntryForm } from '@/pages/journal/components/entry-form'
import { DeleteButton } from '@/shared/components/delete-button'
import { QuickAdd } from '@/shared/components/quick-add'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { JournalPage } from '@/shared/types/planner'

interface WriterProps {
  data: JournalPage
  locale: string
}

const t = strings.journal

export function Writer({ data, locale }: WriterProps) {
  const [back, setBack] = useState(0)
  const date = addDays(data.today, -back)
  const lines = data.gratitude.filter((g) => g.date === date)
  const entry = data.entries.find((e) => e.date === date)

  return (
    <SectionCard
      title={formatDate(date, locale, { weekday: 'long', day: 'numeric', month: 'short' })}
      icon={PenLine}
      action={
        <div className="flex gap-1">
          {/* The backend accepts writes up to 7 days back. */}
          <Button
            variant="outline"
            size="icon-sm"
            aria-label={t.earlier}
            disabled={back >= 7}
            onClick={() => setBack(back + 1)}
          >
            <ChevronLeft />
          </Button>
          <Button
            variant="outline"
            size="icon-sm"
            aria-label={t.later}
            disabled={back === 0}
            onClick={() => setBack(back - 1)}
          >
            <ChevronRight />
          </Button>
        </div>
      }
    >
      <div className="flex flex-col gap-2">
        <h3 className="text-sm font-medium">{t.grateful}</h3>
        <ol className="flex list-decimal flex-col gap-1 pl-5 text-sm">
          {lines.map((line) => (
            <li key={line.id}>
              <span className="flex items-center gap-2">
                <span className="flex-1 break-words">{line.text}</span>
                <DeleteButton
                  name={line.text}
                  tool="gratitude.delete"
                  args={{ gratitude_id: line.id }}
                />
              </span>
            </li>
          ))}
        </ol>
        {lines.length < 3 && (
          <QuickAdd
            label={t.gratefulAdd}
            tool="gratitude.add"
            maxLength={200}
            args={(text) => ({ text, date })}
          />
        )}
      </div>
      <EntryForm key={`${date}-${entry?.text ?? ''}`} date={date} initial={entry?.text ?? ''} />
    </SectionCard>
  )
}
