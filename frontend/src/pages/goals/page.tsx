import { useState } from 'react'
import { GoalCard } from '@/pages/goals/components/goal-card'
import { Mountain } from '@/pages/goals/components/mountain'
import { Trips } from '@/pages/goals/components/trips'
import { WeekBoard } from '@/pages/goals/components/week-board'
import { EmptyHint } from '@/shared/components/empty-hint'
import { PageShell } from '@/shared/components/page-shell'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { strings } from '@/shared/lib/strings'
import type { GoalsPage } from '@/shared/types/planner'

const t = strings.goals
type Tab = keyof typeof t.tabs

export default function GoalsPageView() {
  const { user } = useAuth()
  const { data, error, refresh } = usePage<GoalsPage>('/pages/goals')
  const [tab, setTab] = useState<Tab>('goals')
  const locale = user?.locale ?? 'en-US'

  return (
    <PageShell
      scene="goals"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
      actions={
        <ToolFormDialog
          trigger={<Button>{t.add}</Button>}
          title={t.add}
          fields={[
            { name: 'name', label: t.name, type: 'text', required: true, maxLength: 80 },
            { name: 'why', label: t.why, type: 'text', maxLength: 300 },
            { name: 'target_date', label: t.target, type: 'date' },
            { name: 'first_step', label: t.firstStep, type: 'text', maxLength: 120 },
          ]}
          build={(v) => ({
            tool: 'goal.create',
            args: {
              name: v.name,
              why: v.why || null,
              target_date: v.target_date || null,
              first_step: v.first_step || null,
            },
          })}
        />
      }
    >
      {() =>
        data && (
          <>
            <ToggleGroup
              type="single"
              variant="outline"
              value={tab}
              onValueChange={(v) => v && setTab(v as Tab)}
            >
              {Object.entries(t.tabs).map(([value, label]) => (
                <ToggleGroupItem key={value} value={value}>
                  {label}
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            {tab === 'goals' && (
              <>
                {data.goals.length === 0 ? (
                  <EmptyHint text={t.empty} />
                ) : (
                  <Mountain goals={data.goals} />
                )}
                <div className="grid items-start gap-4 lg:grid-cols-2">
                  {data.goals.map((goal) => (
                    <GoalCard key={goal.id} goal={goal} data={data} />
                  ))}
                </div>
              </>
            )}
            {tab === 'trips' && <Trips data={data} locale={locale} />}
            {tab === 'week' && <WeekBoard data={data} locale={locale} />}
          </>
        )
      }
    </PageShell>
  )
}
