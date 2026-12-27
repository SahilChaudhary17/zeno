import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

interface EntryFormProps {
  date: string
  initial: string
}

const t = strings.journal

export function EntryForm({ date, initial }: EntryFormProps) {
  const { run, pending } = useTool()
  const [text, setText] = useState(initial)
  return (
    <form
      className="flex flex-col gap-2"
      onSubmit={(e) => {
        e.preventDefault()
        // The box holds the whole entry, so this is an edit of it, not an addition.
        void run('journal.write', { text, date, mode: 'replace' })
      }}
    >
      <label className="text-sm font-medium" htmlFor="entry">
        {t.entry}
      </label>
      <textarea
        id="entry"
        rows={6}
        maxLength={2000}
        placeholder={t.write}
        value={text}
        onChange={(e) => setText(e.target.value)}
        className="w-full rounded-md border bg-transparent p-2 text-sm"
      />
      <Button
        type="submit"
        className="self-start"
        disabled={pending || !text.trim() || text === initial}
      >
        {t.saveEntry}
      </Button>
    </form>
  )
}
