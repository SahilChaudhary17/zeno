import { Loader2, Mic, Send, Sparkles, Square, Undo2, X } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { useCompanion } from '@/shared/hooks/use-companion'
import { useVoiceRecorder } from '@/shared/hooks/use-voice-recorder'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

const t = strings.companion
const LONG_PRESS_MS = 400
// Space belongs to these; anywhere else it is push to talk.
const OWN_SPACE = 'input, textarea, select, button, a, [contenteditable], [role], summary'

/** The floating companion: speak or type on any page. */
export function CompanionDock() {
  const [open, setOpen] = useState(false)
  const [text, setText] = useState('')
  const [held, setHeld] = useState(false)
  const { thread, error, busy, mock, sendText, sendAudio, undo, end, fail } = useCompanion()
  const { recording, start, stop, cancel } = useVoiceRecorder(sendAudio, fail)
  const press = useRef<{ timer: number; long: boolean }>({ timer: 0, long: false })
  const bottom = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: 'nearest' })
  }, [thread, busy, open])

  useEffect(() => {
    const isTalkKey = (event: KeyboardEvent) =>
      event.code === 'Space' &&
      !(event.target instanceof Element && event.target.closest(OWN_SPACE))
    function down(event: KeyboardEvent) {
      if (!isTalkKey(event)) return
      event.preventDefault()
      if (event.repeat || busy) return
      setHeld(true)
      void start(true)
    }
    function up(event: KeyboardEvent) {
      if (event.code === 'Space' && held) {
        event.preventDefault()
        setHeld(false)
        stop()
      }
    }
    window.addEventListener('keydown', down)
    window.addEventListener('keyup', up)
    return () => {
      window.removeEventListener('keydown', down)
      window.removeEventListener('keyup', up)
    }
  }, [busy, held, start, stop])

  function submit(event: FormEvent) {
    event.preventDefault()
    const value = text.trim()
    if (!value || busy) return
    setText('')
    void sendText(value)
  }

  function close() {
    cancel()
    end()
    setOpen(false)
  }

  function pressStart() {
    press.current.long = false
    if (recording || busy) return
    press.current.timer = window.setTimeout(() => {
      press.current.long = true
      setOpen(true)
      setHeld(true)
      void start(true)
    }, LONG_PRESS_MS)
  }

  function pressEnd() {
    window.clearTimeout(press.current.timer)
    if (press.current.long && held) {
      setHeld(false)
      stop()
    }
  }

  function tap() {
    if (press.current.long) {
      press.current.long = false // the release of a long press
      return
    }
    setOpen(true)
    if (recording) stop()
    else void start()
  }

  return (
    <div className="fixed right-3 bottom-36 z-30 flex flex-col items-end gap-2 md:right-8 md:bottom-24">
      {open && (
        <section
          aria-label={t.title}
          className="w-[min(24rem,calc(100vw-1.5rem))] rounded-2xl bg-popover/95 p-3 shadow-xl backdrop-blur-xl"
        >
          <header className="mb-2 flex items-center justify-between">
            <h2 className="flex items-center gap-2 text-sm font-semibold">
              <Sparkles className="size-4 text-primary-ink" aria-hidden="true" />
              {t.title}
            </h2>
            <Button variant="ghost" size="icon" aria-label={t.close} onClick={close}>
              <X />
            </Button>
          </header>

          {mock && <p className="mb-2 rounded-lg bg-muted p-2 text-xs">{t.mock}</p>}

          <div aria-live="polite" className="mb-3 max-h-[45svh] space-y-3 overflow-y-auto text-sm">
            {!thread.length && !busy && !recording && !error && (
              <p className="text-muted-foreground">{t.hint}</p>
            )}
            {thread.map(({ response, undone }) => (
              <div key={response.request_id} className="space-y-1">
                {response.transcript && (
                  <p className="ml-8 w-fit justify-self-end rounded-xl bg-secondary px-3 py-1.5 text-secondary-foreground">
                    {response.transcript}
                  </p>
                )}
                {response.executed.length > 0 ? (
                  <ul className="space-y-1">
                    {response.executed.map((item) => (
                      <li
                        key={item.execution_id}
                        className={cn('rounded-lg bg-muted px-2 py-1', undone && 'line-through')}
                      >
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
                {response.batch_id &&
                  (undone ? (
                    <p className="text-muted-foreground">{t.undone}</p>
                  ) : (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={busy}
                      onClick={() => void undo(response.batch_id as string)}
                    >
                      <Undo2 />
                      {t.undo}
                    </Button>
                  ))}
              </div>
            ))}
            {recording && (
              <p className="font-medium text-primary-ink">{held ? t.holding : t.listening}</p>
            )}
            {busy && (
              <p className="flex items-center gap-2 text-muted-foreground">
                <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                {t.thinking}
              </p>
            )}
            {error && <p className="text-destructive">{error}</p>}
            <div ref={bottom} />
          </div>

          <form onSubmit={submit} className="flex gap-2">
            <Input
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder={t.placeholder}
              aria-label={t.placeholder}
              maxLength={4000}
              autoFocus
            />
            <Button type="submit" size="icon" aria-label={t.send} disabled={busy || !text.trim()}>
              <Send />
            </Button>
          </form>
        </section>
      )}
      <div className="flex items-center gap-2">
        {!open && (recording || busy) && (
          <p role="status" className="rounded-full border bg-card px-3 py-1 text-xs shadow-lg">
            {busy ? t.thinking : t.holding}
          </p>
        )}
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
          className={cn(
            'size-12 touch-none rounded-full shadow-lg select-none',
            recording && 'ring-4 ring-destructive/30 motion-safe:animate-pulse',
          )}
          aria-label={recording ? t.stop : t.record}
          title={t.holdHint}
          disabled={busy}
          onPointerDown={pressStart}
          onPointerUp={pressEnd}
          onPointerCancel={pressEnd}
          onPointerLeave={pressEnd}
          onContextMenu={(event) => event.preventDefault()}
          onClick={tap}
        >
          {busy ? <Loader2 className="animate-spin" /> : recording ? <Square /> : <Mic />}
        </Button>
      </div>
    </div>
  )
}
