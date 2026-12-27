import { History } from 'lucide-react'
import { useState } from 'react'
import { Wizard } from '@/pages/review/components/wizard'
import { EmptyHint } from '@/shared/components/empty-hint'
import { PageShell } from '@/shared/components/page-shell'
import { SectionCard } from '@/shared/components/section-card'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { formatDate, formatDuration, formatMoney } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ReviewPage } from '@/shared/types/planner'

const t = strings.review

export default function ReviewPageView() {
  const { user } = useAuth()
  const [weeksBack, setWeeksBack] = useState('0')
  const { data, error, refresh } = usePage<ReviewPage>(`/pages/review?weeks_back=${weeksBack}`)
  const locale = user?.locale ?? 'en-US'
  const date = (d: string) => formatDate(d, locale, { day: 'numeric', month: 'short' })

  return (
    <PageShell
      scene="review"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
      actions={
        <ToggleGroup
          type="single"
          variant="outline"
          value={weeksBack}
          onValueChange={(v) => v && setWeeksBack(v)}
        >
          <ToggleGroupItem value="0">{t.thisWeek}</ToggleGroupItem>
          <ToggleGroupItem value="1">{t.lastWeek}</ToggleGroupItem>
        </ToggleGroup>
      }
    >
      {() =>
        data && (
          <>
            <Wizard key={data.week_start} data={data} locale={locale} />
            <SectionCard title={t.past} icon={History}>
              {data.saved.length === 0 && <EmptyHint text={t.none} />}
              {data.saved.map((r) => (
                <details key={r.id} className="rounded-lg border p-3 text-sm">
                  <summary className="cursor-pointer font-medium">
                    {t.weekOf(date(r.week_start))}
                  </summary>
                  <p className="mt-2 text-muted-foreground">
                    {t.stats.tasks}: {r.stats_json.tasks_done} · {t.stats.focus}:{' '}
                    {formatDuration(r.stats_json.focus_minutes)} · {t.stats.habits}:{' '}
                    {r.stats_json.habits_percent}% · {t.stats.spent}:{' '}
                    {formatMoney(r.stats_json.spent_minor, data.currency, locale)}
                  </p>
                  {r.went_well && (
                    <p>
                      <strong>{t.wentWell}:</strong> {r.went_well}
                    </p>
                  )}
                  {r.change_next && (
                    <p>
                      <strong>{t.change}:</strong> {r.change_next}
                    </p>
                  )}
                  <ul className="list-disc pl-5">
                    {r.highlights_json.map((h, i) => (
                      <li key={i}>{h}</li>
                    ))}
                  </ul>
                </details>
              ))}
            </SectionCard>
          </>
        )
      }
    </PageShell>
  )
}
