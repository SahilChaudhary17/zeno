import { formatDuration, formatMoney } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ReviewPage, WeekStats } from '@/shared/types/planner'

interface NumbersProps {
  data: ReviewPage
  locale: string
}

const t = strings.review

export function Numbers({ data, locale }: NumbersProps) {
  const rows: [string, (s: WeekStats) => string][] = [
    [t.stats.tasks, (s) => `${s.tasks_done}/${s.tasks_total}`],
    [t.stats.focus, (s) => formatDuration(s.focus_minutes)],
    [t.stats.habits, (s) => `${s.habits_percent}%`],
    [t.stats.steps, (s) => s.avg_steps.toLocaleString(locale)],
    [t.stats.sleep, (s) => formatDuration(s.avg_sleep_minutes)],
    [t.stats.spent, (s) => formatMoney(s.spent_minor, data.currency, locale)],
  ]
  return (
    <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {rows.map(([label, show]) => (
        <div key={label} className="rounded-lg border p-3">
          <dt className="text-xs text-muted-foreground">{label}</dt>
          <dd className="text-xl font-semibold tabular-nums">{show(data.stats)}</dd>
          <dd className="text-xs text-muted-foreground">{t.versus(show(data.previous))}</dd>
        </div>
      ))}
    </dl>
  )
}
