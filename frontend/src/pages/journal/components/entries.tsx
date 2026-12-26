import { NotebookText } from 'lucide-react'
import { useState } from 'react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { JournalPage } from '@/shared/types/planner'

interface EntriesProps {
  data: JournalPage
  locale: string
}

const t = strings.journal

export function Entries({ data, locale }: EntriesProps) {
  const [query, setQuery] = useState('')
  const wanted = query.trim().toLowerCase()
  const shown = data.entries.filter((e) => e.text.toLowerCase().includes(wanted))
  const tags = [...new Set(data.entries.flatMap((e) => e.text.match(/#[\p{L}\p{N}_-]+/gu) ?? []))]

  return (
    <SectionCard title={t.entries} icon={NotebookText}>
      <Input
        type="search"
        aria-label={t.search}
        placeholder={t.search}
        value={query}
        onChange={(e) => setQuery(e.target.value)}
      />
      {tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {tags.map((tag) => (
            <Button key={tag} variant="secondary" size="sm" onClick={() => setQuery(tag)}>
              {tag}
            </Button>
          ))}
        </div>
      )}
      {shown.length === 0 && <EmptyHint text={t.noEntries} />}
      <ul className="flex max-h-96 flex-col gap-3 overflow-y-auto">
        {shown.map((entry) => (
          <li key={entry.id} className="text-sm">
            <p className="text-xs text-muted-foreground">
              {formatDate(entry.date, locale, { dateStyle: 'medium' })}
            </p>
            <p className="break-words whitespace-pre-wrap">{entry.text}</p>
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
