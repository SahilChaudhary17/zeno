import { Wind } from 'lucide-react'
import { useCallback, useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { useCountdownTimer } from '@/shared/hooks/use-countdown-timer'
import { useTool } from '@/shared/hooks/use-tool'
import { clock } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'

interface BreathingProps {
  today: string
}

const t = strings.yoga
const MINUTES: Record<string, number> = { calm: 3, focus: 5, sleep: 8 }
const CYCLE = 10 // 4 seconds in, 6 out

export function Breathing({ today }: BreathingProps) {
  const { run } = useTool()
  const [mode, setMode] = useState('calm')
  const seconds = MINUTES[mode] * 60
  const timer = useCountdownTimer(
    useCallback(
      () => void run('practice.log', { kind: 'breathing', minutes: MINUTES[mode], date: today }),
      [run, mode, today],
    ),
  )
  const inhaling = timer.running && (seconds - timer.left) % CYCLE < 4

  return (
    <SectionCard title={t.breathing} icon={Wind}>
      <div className="flex gap-2">
        {Object.entries(t.modes).map(([key, label]) => (
          <Button
            key={key}
            size="sm"
            variant={mode === key ? 'default' : 'outline'}
            disabled={timer.running}
            onClick={() => setMode(key)}
          >
            {label}
          </Button>
        ))}
      </div>
      <div className="flex h-36 items-center justify-center">
        <div
          aria-hidden="true"
          className={cn(
            'size-32 rounded-full bg-sky-400/40 transition-transform ease-in-out',
            inhaling ? 'scale-100 duration-[4000ms]' : 'scale-50 duration-[6000ms]',
          )}
        />
      </div>
      <p role="status" className="text-center font-medium">
        {timer.running ? (inhaling ? t.inhale : t.exhale) : t.minutes(MINUTES[mode])}
      </p>
      <Button
        className="self-center"
        onClick={() => (timer.running ? timer.stop() : timer.start(seconds))}
      >
        {timer.running ? `${t.stop} (${clock(timer.left)})` : t.start}
      </Button>
    </SectionCard>
  )
}
