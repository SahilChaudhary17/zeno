import { BedDouble } from 'lucide-react'
import { Bars } from '@/shared/components/bars'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { formatDate, formatDuration, toMinutes } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { HealthPage } from '@/shared/types/planner'

interface SleepProps {
  data: HealthPage
  locale: string
}

const t = strings.health
const length = (bed: string, wake: string) => (toMinutes(wake) - toMinutes(bed) + 1440) % 1440

export function Sleep({ data, locale }: SleepProps) {
  const last = data.sleep.at(-1)
  return (
    <SectionCard
      title={t.sleep}
      icon={BedDouble}
      description={last ? t.slept(formatDuration(length(last.bed, last.wake))) : undefined}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.logSleep}</Button>}
          title={t.logSleep}
          fields={[
            {
              name: 'bed',
              label: t.bed,
              type: 'time',
              initial: last?.bed ?? '23:00',
              required: true,
            },
            {
              name: 'wake',
              label: t.wake,
              type: 'time',
              initial: last?.wake ?? '07:00',
              required: true,
            },
          ]}
          build={(v) => ({
            tool: 'sleep.log',
            args: { date: data.today, bed: v.bed, wake: v.wake },
          })}
        />
      }
    >
      {data.sleep.length === 0 ? (
        <EmptyHint text={t.noSleep} />
      ) : (
        <Bars
          label={t.lastWeek}
          items={data.sleep.map((n) => ({
            key: n.date,
            label: formatDate(n.date, locale, { weekday: 'short' }),
            value: length(n.bed, n.wake),
            text: `${formatDuration(length(n.bed, n.wake))} (${n.bed}–${n.wake})`,
          }))}
        />
      )}
    </SectionCard>
  )
}
