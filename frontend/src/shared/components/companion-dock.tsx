import { Loader2, Mic, Send, Sparkles, Square, Undo2, X } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { useCompanion } from '@/shared/hooks/use-companion'
import { useVoiceRecorder } from '@/shared/hooks/use-voice-recorder'
import { strings } from '@/shared/lib/strings'

const t = strings.companion

/** The floating companion: speak or type on any page. */
export function CompanionDock() {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const { response, error, busy, mock, sendText, sendAudio, undo, fail } = useCompanion()
  const { recording, start, stop } = useVoiceRecorder(sendAudio, fail)

  function submit(event: FormEvent) {
    event.preventDefault()
    const value = text.trim()
    if (!value || busy) return
    setText('')
    void sendText(value)
  }

  function talk() {
    setOpen(true)
    if (recording) stop()
    else void start()
  }

  return (
    <div className="fixed right-3 bottom-36 z-30 flex flex-col items-end gap-2 md:right-8 md:bottom-24">
      {open && (
        <section
          aria-label={t.title}
          className="w-[min(24rem,calc(100vw-1.5rem))] rounded-2xl border bg-card p-3 shadow-xl"
        >
          <header className="mb-2 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold">
              <Sparkles className="size-4 text-primary" aria-hidden="true" />
              {t.title}
            </h2>
            <Button variant="ghost" size="icon" aria-label={t.close} onClick={() => setOpen(false)}>
              <X />
            </Button>
          </header>

          {mock && <p className="mb-2 rounded-lg bg-muted p-2 text-xs">{t.mock}</p>}

          <div aria-live="polite" className="mb-3 space-y-2 text-sm">
            {recording && <p className="font-medium text-primary">{t.listening}</p>}
            {busy && (
              <p className="flex items-center gap-2 text-muted-foreground">
                <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                {t.thinking}
              </p>
            )}
            {error && <p className="text-destructive">{error}</p>}
            {!busy && !error && response ? (
              <>
                {response.transcript && (
                  <p className="text-muted-foreground">
                    {t.youSaid}: “{response.transcript}”
                  </p>
                )}
                {response.executed.length > 0 ? (
                  <ul className="space-y-1">
                    {response.executed.map((item) => (
                      <li key={item.execution_id} className="rounded-lg bg-muted px-2 py-1">
                        {item.summary}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="font-medium">{response.reply_text}</p>
                )}
                {response.executed.length > 0 &&
                  response.rejected.map((item, index) => (
                    <p key={index} className="text-destructive">
                      {item.reason}
                    </p>
                  ))}
                {response.batch_id && (
                  <Button
                    variant="outline"
                    size="sm"
                    onClick={() => void undo(response.batch_id as string)}
                  >
                    <Undo2 />
                    {t.undo}
                  </Button>
                )}
              </>
            ) : (
              !busy && !error && !recording && <p className="text-muted-foreground">{t.hint}</p>
            )}
          </div>

          <form onSubmit={submit} className="flex gap-2">
            <Input
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder={t.placeholder}
              aria-label={t.placeholder}
              maxLength={1000}
              autoFocus
            />
            <Button type="submit" size="icon" aria-label={t.send} disabled={busy || !text.trim()}>
              <Send />
            </Button>
          </form>
        </section>
      )}
      <div className="flex gap-2">
        {!open && (
          <Button
            variant="outline"
            size="icon"
            className="size-12 rounded-full bg-card shadow-lg"
            aria-label={t.open}
            onClick={() => setOpen(true)}
          >
            <Sparkles />
          </Button>
        )}
        <Button
          size="icon"
          variant={recording ? 'destructive' : 'default'}
          className="size-12 rounded-full shadow-lg"
          aria-label={recording ? t.stop : t.record}
          disabled={busy}
          onClick={talk}
        >
          {recording ? <Square /> : <Mic />}
        </Button>
      </div>
    </div>
  )
}
