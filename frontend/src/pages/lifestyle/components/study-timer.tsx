import { Hourglass } from 'lucide-react'
import { useCallback, useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { useCountdownTimer } from '@/shared/hooks/use-countdown-timer'
import { useTool } from '@/shared/hooks/use-tool'
import { clock } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'

interface StudyTimerProps {
  today: string
}

const t = strings.student

export function StudyTimer({ today }: StudyTimerProps) {
  const { run } = useTool()
  const [minutes, setMinutes] = useState(25)
  const timer = useCountdownTimer(
    useCallback(
      () => void run('practice.log', { kind: 'study', minutes, date: today }),
      [run, minutes, today],
    ),
  )
  return (
    <SectionCard title={t.timer} icon={Hourglass}>
      <p role="timer" className="text-center text-4xl font-semibold tabular-nums">
        {clock(timer.running ? timer.left : minutes * 60)}
      </p>
      <div className="flex justify-center gap-2">
        {[15, 25, 45].map((m) => (
          <Button
            key={m}
            size="sm"
            variant={m === minutes ? 'default' : 'outline'}
            disabled={timer.running}
            onClick={() => setMinutes(m)}
          >
            {t.minutes(m)}
          </Button>
        ))}
      </div>
      <Button
        className="self-center"
        onClick={() => (timer.running ? timer.stop() : timer.start(minutes * 60))}
      >
        {timer.running ? t.stop : strings.yoga.start}
      </Button>
    </SectionCard>
  )
}
