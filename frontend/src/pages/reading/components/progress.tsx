import { TrendingUp } from 'lucide-react'
import { Bars } from '@/shared/components/bars'
import { SectionCard } from '@/shared/components/section-card'
import { Progress as Meter } from '@/shared/components/ui/progress'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ReadingPage } from '@/shared/types/planner'

interface ProgressProps {
  data: ReadingPage
  locale: string
}

const t = strings.reading

export function Progress({ data, locale }: ProgressProps) {
  const label = (date: string) => formatDate(date, locale, { day: 'numeric', month: 'short' })
  return (
    <SectionCard
      title={t.goal}
      icon={TrendingUp}
      description={t.books(data.finished_this_year, data.yearly_goal)}
    >
      {data.yearly_goal ? (
        <Meter value={Math.min(100, (data.finished_this_year / data.yearly_goal) * 100)} />
      ) : (
        <p className="text-xs text-muted-foreground">{t.setGoal}</p>
      )}
      <h3 className="text-sm font-medium">{t.fortnight}</h3>
      <Bars
        label={t.fortnight}
        items={data.heat.slice(-14).map((d) => ({
          key: d.date,
          label: String(Number(d.date.slice(8))),
          value: d.pages,
          text: t.pages(d.pages),
        }))}
      />
      <h3 className="text-sm font-medium">{t.heat}</h3>
      {/* One column per week, Monday at the top. */}
      <div className="grid grid-flow-col grid-rows-7 gap-1 self-start">
        {data.heat.map((d) => (
          <span
            key={d.date}
            title={`${label(d.date)}: ${t.pages(d.pages)}`}
            className="size-3 rounded-sm bg-muted"
            style={
              d.pages
                ? {
                    background: `color-mix(in oklab, var(--primary-ink) ${Math.min(25 + d.pages * 2, 100)}%, transparent)`,
                  }
                : undefined
            }
          />
        ))}
      </div>
    </SectionCard>
  )
}
