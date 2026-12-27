import { Droplets, Footprints } from 'lucide-react'
import { Meals } from '@/pages/health/components/meals'
import { Plate } from '@/pages/health/components/plate'
import { Sleep } from '@/pages/health/components/sleep'
import { Workout } from '@/pages/health/components/workout'
import { Bars } from '@/shared/components/bars'
import { PageShell } from '@/shared/components/page-shell'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { HealthPage } from '@/shared/types/planner'

const t = strings.health

export default function HealthPageView() {
  const { user } = useAuth()
  const { data, error, refresh } = usePage<HealthPage>('/pages/health')
  const { run, pending } = useTool()
  const locale = user?.locale ?? 'en-US'
  const weekday = (date: string) => formatDate(date, locale, { weekday: 'short' })

  return (
    <PageShell
      scene="health"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
    >
      {() =>
        data && (
          <div className="grid gap-4 lg:grid-cols-2">
            <SectionCard
              title={t.water}
              icon={Droplets}
              description={t.glasses(data.water.value, data.water.target)}
              action={
                <Button
                  size="sm"
                  disabled={pending}
                  onClick={() => void run('water.add', { glasses: 1 })}
                >
                  {t.addGlass}
                </Button>
              }
            >
              <Progress value={Math.min(100, (data.water.value / data.water.target) * 100)} />
              <Bars
                label={t.lastWeek}
                items={data.history.map((d) => ({
                  key: d.date,
                  label: weekday(d.date),
                  value: d.water,
                  text: String(d.water),
                }))}
              />
            </SectionCard>
            <SectionCard
              title={t.steps}
              icon={Footprints}
              description={t.stepsOf(data.steps.value, data.steps.target)}
              action={
                <Button
                  size="sm"
                  disabled={pending}
                  onClick={() => void run('steps.add', { count: 1000 })}
                >
                  {t.walk}
                </Button>
              }
            >
              <Progress
                value={Math.min(100, (data.steps.value / Math.max(1, data.steps.target)) * 100)}
              />
              <Bars
                label={t.lastWeek}
                items={data.history.map((d) => ({
                  key: d.date,
                  label: weekday(d.date),
                  value: d.steps,
                  text: d.steps.toLocaleString(locale),
                }))}
              />
            </SectionCard>
            <Workout data={data} />
            <Sleep data={data} locale={locale} />
            <Plate data={data} />
            <Meals data={data} locale={locale} />
          </div>
        )
      }
    </PageShell>
  )
}
