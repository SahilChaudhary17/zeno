import { History, PersonStanding } from 'lucide-react'
import { Breathing } from '@/pages/lifestyle/components/breathing'
import { FlowEditor } from '@/pages/lifestyle/components/flow-editor'
import { useCallback, useState } from 'react'
import { Bars } from '@/shared/components/bars'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useCountdownTimer } from '@/shared/hooks/use-countdown-timer'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate, toMinutes } from '@/shared/lib/format'
import { clock } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { LifestylePage } from '@/shared/types/planner'

interface YogaProps {
  data: LifestylePage
  locale: string
}

const t = strings.yoga
const POSE_SECONDS = 120

export function Yoga({ data, locale }: YogaProps) {
  const { run } = useTool()
  const [pose, setPose] = useState(0)
  const [resume, setResume] = useState(false)
  const flow = data.flow
  const current = Math.min(pose, flow.length - 1)
  const minutes = flow.length * 2

  // Moving past the last pose ends the flow and logs it once.
  const finish = useCallback(() => {
    void run('practice.log', { kind: 'yoga', minutes, date: data.today })
    setPose(0)
  }, [run, minutes, data.today])

  const timer = useCountdownTimer(
    useCallback(() => {
      if (current >= flow.length - 1) return finish()
      setPose(current + 1)
      setResume(true)
    }, [current, flow.length, finish]),
  )
  if (resume && !timer.running) {
    setResume(false)
    timer.start(POSE_SECONDS)
  }

  const next = () => {
    if (current >= flow.length - 1) {
      timer.stop()
      return finish()
    }
    setPose(current + 1)
    if (timer.running) timer.start(POSE_SECONDS)
  }
  const end = (start: string) => {
    const total = Math.min(toMinutes(start) + minutes, 1439)
    return `${String(Math.floor(total / 60)).padStart(2, '0')}:${String(total % 60).padStart(2, '0')}`
  }

  return (
    <div className="grid items-start gap-4 lg:grid-cols-2">
      <SectionCard
        title={t.flow}
        icon={PersonStanding}
        description={`${t.minutes(minutes)} · ${t.perPose}`}
        action={<FlowEditor key={flow.join()} flow={flow} />}
      >
        <p role="timer" className="text-center text-5xl font-semibold tabular-nums">
          {clock(timer.running ? timer.left : POSE_SECONDS)}
        </p>
        <p className="text-center text-lg">{t.poses[flow[current]]}</p>
        <div className="flex justify-center gap-2">
          <Button onClick={() => (timer.running ? timer.stop() : timer.start(POSE_SECONDS))}>
            {timer.running ? t.stop : t.start}
          </Button>
          <Button variant="outline" onClick={next}>
            {t.nextPose}
          </Button>
        </div>
        <ol className="flex flex-wrap gap-1">
          {flow.map((p, i) => (
            <li key={i}>
              <Button
                size="sm"
                variant={i === current ? 'default' : 'outline'}
                className={cn(i < current && 'opacity-60')}
                onClick={() => {
                  setPose(i)
                  if (timer.running) timer.start(POSE_SECONDS)
                }}
              >
                {t.poses[p]}
              </Button>
            </li>
          ))}
        </ol>
        <ToolFormDialog
          trigger={
            <Button variant="secondary" className="self-start">
              {t.putOnDay}
            </Button>
          }
          title={t.putOnDay}
          fields={[
            { name: 'start', label: t.time, type: 'time', initial: '07:00', required: true },
          ]}
          build={(v) => ({
            tool: 'block.create',
            args: {
              title: t.session,
              date: data.today,
              start: v.start,
              end: end(String(v.start)),
              kind: 'habit',
            },
          })}
        />
      </SectionCard>
      <div className="flex flex-col gap-4">
        <Breathing today={data.today} />
        <SectionCard title={t.history} icon={History}>
          <Bars
            label={t.history}
            items={Array.from({ length: 28 }, (_, i) => addDays(data.today, i - 27)).map((d) => {
              const total = data.practices
                .filter((p) => p.date === d && (p.kind === 'yoga' || p.kind === 'breathing'))
                .reduce((sum, p) => sum + p.minutes, 0)
              return {
                key: d,
                label: formatDate(d, locale, { weekday: 'narrow' }),
                value: total,
                text: t.minutes(total),
              }
            })}
          />
        </SectionCard>
      </div>
    </div>
  )
}
