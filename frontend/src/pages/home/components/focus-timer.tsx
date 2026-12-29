import { Minus, Pause, Play, Plus, RotateCcw, Square, Timer } from 'lucide-react'
import { useState } from 'react'
import { Ring } from '@/shared/components/ring'
import { SectionCard } from '@/shared/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useFocusTimer } from '@/shared/hooks/use-focus-timer'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

const t = strings.home
const MAX_MINUTES = 240 // the server's limit
const STEP = 5
const CUSTOM_KEY = 'zeno.focus.custom' // the last length typed, for next time

function savedCustom() {
  const saved = Number(localStorage.getItem(CUSTOM_KEY))
  return Number.isInteger(saved) && saved >= 1 && saved <= MAX_MINUTES ? String(saved) : '30'
}

/** A whole number of minutes the timer can run, or null. */
function validMinutes(text: string) {
  const value = Number(text)
  return Number.isInteger(value) && value >= 1 && value <= MAX_MINUTES ? value : null
}

const pad = (n: number) => String(n).padStart(2, '0')

/** The timer is kept by the server, so the companion can start, change or stop it too. */
export function FocusTimer({ day }: Pick<HomeData, 'day'>) {
  const { run, pending } = useTool()
  const { timer, left } = useFocusTimer()
  const [choice, setChoice] = useState('25')
  const [custom, setCustom] = useState(savedCustom)

  const planned = choice === 'custom' ? validMinutes(custom) : Number(choice)
  const total = (timer ? timer.minutes : (planned ?? 0)) * 60
  const shown = timer ? left : total
  const elapsed = total - shown
  const status = !timer ? t.ready : timer.running ? t.running : t.paused

  const change = (by: number) => void run('focus.update', { add_minutes: by }, true)

  return (
    <SectionCard
      title={t.timer}
      description={t.timerSummary(day.focus.sessions, day.focus.minutes)}
      icon={Timer}
    >
      {timer ? (
        <div className="flex items-center justify-center gap-2">
          <Button
            variant="outline"
            size="icon"
            aria-label={t.lessTime}
            disabled={pending || total - STEP * 60 <= elapsed || timer.minutes <= STEP}
            onClick={() => change(-STEP)}
          >
            <Minus />
          </Button>
          <span className="min-w-28 text-center text-sm font-medium tabular-nums">
            {t.length(timer.minutes)}
          </span>
          <Button
            variant="outline"
            size="icon"
            aria-label={t.moreTime}
            disabled={pending || timer.minutes + STEP > MAX_MINUTES}
            onClick={() => change(STEP)}
          >
            <Plus />
          </Button>
        </div>
      ) : (
        <>
          <ToggleGroup
            type="single"
            variant="outline"
            value={choice}
            onValueChange={(value) => value && setChoice(value)}
            aria-label={t.timer}
            className="w-full"
          >
            <ToggleGroupItem value="25" className="flex-1">
              {t.sprint}
            </ToggleGroupItem>
            <ToggleGroupItem value="50" className="flex-1">
              {t.deep}
            </ToggleGroupItem>
            <ToggleGroupItem value="custom" className="flex-1">
              {t.custom}
            </ToggleGroupItem>
          </ToggleGroup>
          {choice === 'custom' && (
            <div className="flex items-center justify-center gap-2">
              <Input
                type="number"
                inputMode="numeric"
                min={1}
                max={MAX_MINUTES}
                step={1}
                value={custom}
                aria-label={t.customMinutes}
                aria-invalid={planned === null}
                className="w-24 text-center"
                onChange={(event) => {
                  setCustom(event.target.value)
                  if (validMinutes(event.target.value)) {
                    localStorage.setItem(CUSTOM_KEY, event.target.value)
                  }
                }}
              />
              <span className="text-sm text-muted-foreground">{t.minutesShort}</span>
            </div>
          )}
        </>
      )}
      <div className="relative mx-auto size-40">
        <Ring value={elapsed} max={total || 1} className="size-full" />
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-muted-foreground uppercase" aria-live="polite">
            {status}
          </span>
          <span role="timer" className="text-3xl font-semibold tabular-nums">
            {pad(Math.floor(shown / 60))}:{pad(shown % 60)}
          </span>
        </div>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        {!timer && (
          <Button
            onClick={() => planned && void run('focus.start', { minutes: planned }, true)}
            disabled={pending || planned === null}
          >
            <Play />
            {t.start}
          </Button>
        )}
        {timer && (
          <>
            <Button
              onClick={() => void run(timer.running ? 'focus.pause' : 'focus.resume', {}, true)}
              disabled={pending}
            >
              {timer.running ? <Pause /> : <Play />}
              {timer.running ? t.pause : t.resume}
            </Button>
            <Button
              variant="secondary"
              onClick={() => void run('focus.stop', { save: true })}
              disabled={pending}
            >
              <Square />
              {t.stop}
            </Button>
            <Button
              variant="outline"
              onClick={() => void run('focus.stop', { save: false })}
              disabled={pending}
            >
              <RotateCcw />
              {t.reset}
            </Button>
          </>
        )}
      </div>
      <p className="text-center text-xs text-muted-foreground">{t.timerNote}</p>
    </SectionCard>
  )
}
