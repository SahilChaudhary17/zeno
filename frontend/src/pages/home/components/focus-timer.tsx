import { Check, Pause, Play, RotateCcw, Timer } from 'lucide-react'
import { Ring } from '@/pages/home/components/ring'
import { SectionCard } from '@/pages/home/components/section-card'
import { useCountdown } from '@/pages/home/hooks/use-countdown'
import type { HomeData } from '@/pages/home/types/home'
import { Button } from '@/shared/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'

export function FocusTimer({ day }: Pick<HomeData, 'day'>) {
  const { run, pending } = useTool()
  const { minutes, left, running, start, pause, reset } = useCountdown(25)
  const total = minutes * 60
  const elapsedMinutes = Math.floor((total - left) / 60)
  const canSave = !running && elapsedMinutes >= 5
  const status = running
    ? strings.home.running
    : left === 0
      ? strings.home.finished
      : strings.home.ready
  const pad = (n: number) => String(n).padStart(2, '0')

  const saveSession = async () => {
    const mins = Math.min(Math.max(elapsedMinutes, 5), 240)
    if (await run('focus.log', { minutes: mins, date: day.date })) {
      reset(minutes)
    }
  }

  return (
    <SectionCard
      title={strings.home.timer}
      description={strings.home.timerSummary(day.focus.sessions, day.focus.minutes)}
      icon={Timer}
    >
      <ToggleGroup
        type="single"
        variant="outline"
        value={String(minutes)}
        onValueChange={(value) => value && reset(Number(value))}
        aria-label={strings.home.timer}
        className="w-full"
      >
        <ToggleGroupItem value="25" className="flex-1">
          {strings.home.sprint}
        </ToggleGroupItem>
        <ToggleGroupItem value="50" className="flex-1">
          {strings.home.deep}
        </ToggleGroupItem>
      </ToggleGroup>
      <div className="relative mx-auto size-40">
        <Ring value={total - left} max={total} className="size-full" />
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-xs text-muted-foreground uppercase" aria-live="polite">
            {status}
          </span>
          <span className="text-3xl font-semibold tabular-nums">
            {pad(Math.floor(left / 60))}:{pad(left % 60)}
          </span>
        </div>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        <Button onClick={running ? pause : start} disabled={pending}>
          {running ? <Pause /> : <Play />}
          {running ? strings.home.pause : strings.home.start}
        </Button>
        <Button variant="outline" onClick={() => reset()} disabled={pending}>
          <RotateCcw />
          {strings.home.reset}
        </Button>
        {canSave && (
          <Button variant="secondary" onClick={() => void saveSession()} disabled={pending}>
            <Check />
            {strings.home.saveSession}
          </Button>
        )}
      </div>
      <p className="text-center text-xs text-muted-foreground">{strings.home.timerNote}</p>
    </SectionCard>
  )
}
