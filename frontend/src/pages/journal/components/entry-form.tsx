import { Mic, Square } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/shared/components/ui/button'
import { useDictation } from '@/shared/hooks/use-dictation'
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
  const dictation = useDictation((heard) =>
    setText((old) => (old ? `${old.trimEnd()}\n${heard}` : heard)),
  )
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
        maxLength={12_000}
        placeholder={t.write}
        value={text}
        onChange={(e) => setText(e.target.value)}
        className="w-full rounded-md border bg-transparent p-2 text-sm"
      />
      <div className="flex gap-2">
        <Button type="submit" disabled={pending || !text.trim() || text === initial}>
          {t.saveEntry}
        </Button>
        <Button
          type="button"
          variant="outline"
          disabled={dictation.transcribing}
          onClick={() => void (dictation.recording ? dictation.stop() : dictation.start())}
        >
          {dictation.recording ? <Square /> : <Mic />}
          {dictation.transcribing
            ? t.transcribing
            : dictation.recording
              ? t.stopDictating
              : t.dictate}
        </Button>
      </div>
    </form>
  )
}
