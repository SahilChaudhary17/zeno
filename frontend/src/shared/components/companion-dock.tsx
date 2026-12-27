import { Loader2, Mic, Send, Sparkles, Square, X } from 'lucide-react'
import { useEffect, useRef, useState, type FormEvent } from 'react'
import { CompanionChat } from '@/shared/components/companion-chat'
import { DayPanel, NoteForm } from '@/shared/components/day-panel'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/shared/components/ui/tooltip'
import { useAuth } from '@/shared/hooks/use-auth'
import { useCompanion } from '@/shared/hooks/use-companion'
import { useDay } from '@/shared/hooks/use-day'
import { useNow } from '@/shared/hooks/use-now'
import { useVoiceRecorder } from '@/shared/hooks/use-voice-recorder'
import { useSky } from '@/shared/hooks/use-sky'
import { minutesIn } from '@/shared/lib/format'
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
  const [tab, setTab] = useState<'chat' | 'notes'>('chat')
  const { user } = useAuth()
  const { day } = useDay()
  const now = useNow(15_000)
  const companion = useCompanion()
  const { thread, pending, transcribing, error, busy, mock, checkMode } = companion
  const { sendText, sendAudio, undo, end, fail } = companion
  const { recording, start, stop, cancel } = useVoiceRecorder(sendAudio, fail)
  const { locate } = useSky()
  const press = useRef<{ timer: number; long: boolean }>({ timer: 0, long: false })

  useEffect(() => {
    if (open) checkMode()
  }, [open, checkMode])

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

  function showChat() {
    setOpen(true)
    setTab('chat')
  }

  // The release is watched on the window: opening the panel moves the button under the pointer.
  function pressStart() {
    press.current.long = false
    if (recording || busy) return
    press.current.timer = window.setTimeout(() => {
      press.current.long = true
      showChat()
      setHeld(true)
      void start(true)
    }, LONG_PRESS_MS)
    const release = () => {
      window.removeEventListener('pointerup', release)
      window.removeEventListener('pointercancel', release)
      window.clearTimeout(press.current.timer)
      if (!press.current.long) return
      setHeld(false)
      stop()
      // After the click that may follow this release.
      window.setTimeout(() => (press.current.long = false))
    }
    window.addEventListener('pointerup', release)
    window.addEventListener('pointercancel', release)
  }

  /** The closed button only opens the panel: Zeno listens when the mic is tapped or held. */
  function tap() {
    if (press.current.long) return // the release of a long press
    // The first use asks for the location, for the banner weather.
    locate()
    if (recording) {
      showChat()
      return stop()
    }
    if (!open) return showChat()
    void start()
  }

  const mic = (
    <Tooltip>
      <TooltipTrigger asChild>
        <Button
          type="button"
          size="icon"
          variant={recording ? 'destructive' : 'default'}
          className={cn(
            'shrink-0 touch-none rounded-full select-none',
            open ? 'size-9' : 'size-14 shadow-lg',
            recording && 'ring-4 ring-destructive/30 motion-safe:animate-pulse',
          )}
          aria-label={recording ? t.stop : open ? t.talk : t.open}
          disabled={busy}
          onPointerDown={pressStart}
          onContextMenu={(event) => event.preventDefault()}
          onClick={tap}
        >
          {busy ? (
            <Loader2 className="animate-spin" />
          ) : recording ? (
            <Square />
          ) : open ? (
            <Mic />
          ) : (
            <Sparkles />
          )}
        </Button>
      </TooltipTrigger>
      <TooltipContent side="left">
        {recording ? t.stop : open ? t.holdHint : t.openHint}
      </TooltipContent>
    </Tooltip>
  )

  return (
    <div className="fixed right-3 bottom-20 z-30 flex flex-col items-end gap-2 md:right-6 md:bottom-6">
      {open && (
        <section
          aria-label={t.title}
          className="flex h-[calc(100svh-6rem)] w-[min(24rem,calc(100vw-1.5rem))] flex-col rounded-2xl bg-popover/95 p-4 shadow-xl backdrop-blur-xl md:h-[calc(100svh-3rem)]"
        >
          <header className="mb-2 flex items-center justify-between">
            <ToggleGroup
              type="single"
              size="sm"
              variant="outline"
              value={tab}
              onValueChange={(value) => {
                if (!value) return
                if (value === 'notes') cancel()
                setTab(value as 'chat' | 'notes')
              }}
              aria-label={t.title}
            >
              <ToggleGroupItem value="chat">{t.chat}</ToggleGroupItem>
              <ToggleGroupItem value="notes">{t.notes}</ToggleGroupItem>
            </ToggleGroup>
            <Button variant="ghost" size="icon" aria-label={t.close} onClick={close}>
              <X />
            </Button>
          </header>

          {tab === 'chat' ? (
            <>
              {mock && <p className="mb-2 rounded-lg bg-muted p-2 text-xs">{t.mock}</p>}

              <CompanionChat
                thread={thread}
                pending={pending}
                busy={busy}
                transcribing={transcribing && !pending}
                listening={recording ? (held ? t.holding : t.listening) : null}
                error={error}
                onPick={(suggestion) => {
                  cancel() // picked instead of talking
                  void sendText(suggestion)
                }}
                onUndo={(batchId) => void undo(batchId)}
              />

              <form onSubmit={submit} className="flex gap-2">
                <Input
                  value={text}
                  onChange={(event) => {
                    if (recording) cancel() // typing instead of talking
                    setText(event.target.value)
                  }}
                  placeholder={t.placeholder}
                  aria-label={t.placeholder}
                  maxLength={12_000}
                  autoFocus
                />
                <Button
                  type="submit"
                  size="icon"
                  aria-label={t.send}
                  disabled={busy || !text.trim()}
                >
                  <Send />
                </Button>
                {mic}
              </form>
            </>
          ) : (
            <>
              <div className="mb-3 min-h-0 flex-1 overflow-y-auto">
                {day && user ? (
                  <DayPanel day={day} user={user} now={minutesIn(user.timezone, now)} />
                ) : (
                  <p className="text-sm text-muted-foreground">{strings.loading}</p>
                )}
              </div>
              <NoteForm>{mic}</NoteForm>
            </>
          )}
        </section>
      )}
      {!open && (
        <div className="flex items-center gap-2">
          {(recording || busy) && (
            <p role="status" className="rounded-full border bg-card px-3 py-1 text-xs shadow-lg">
              {busy ? t.thinking : t.holding}
            </p>
          )}
          {mic}
        </div>
      )}
    </div>
  )
}
