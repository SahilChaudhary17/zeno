import { useState } from 'react'
import { GoalCard } from '@/pages/goals/components/goal-card'
import { MountainBanner } from '@/pages/goals/components/mountain'
import { Trips } from '@/pages/goals/components/trips'
import { WeekBoard } from '@/pages/goals/components/week-board'
import { placeMarkers } from '@/pages/goals/lib/markers'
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
  // The number of each goal's marker on the banner, shown on its card too.
  const numbers = new Map(placeMarkers(data?.goals ?? []).map((m) => [m.goal.id, m.number]))
  const newGoal = (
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
  )

  return (
    <PageShell
      scene="goals"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
      banner={
        <MountainBanner
          title={t.title}
          subtitle={t.subtitle}
          actions={newGoal}
          data={data}
          locale={locale}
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
                {data.goals.length === 0 && <EmptyHint text={t.empty} />}
                {[
                  { label: t.climbing, goals: data.goals.filter((g) => !g.completed_on) },
                  { label: t.reached, goals: data.goals.filter((g) => g.completed_on) },
                ].map(
                  (group) =>
                    group.goals.length > 0 && (
                      <section
                        key={group.label}
                        aria-label={group.label}
                        className="flex flex-col gap-3"
                      >
                        <h2 className="text-sm font-medium text-muted-foreground">{group.label}</h2>
                        <div className="grid items-start gap-4 lg:grid-cols-2">
                          {group.goals.map((goal) => (
                            <GoalCard
                              key={goal.id}
                              goal={goal}
                              data={data}
                              locale={locale}
                              number={numbers.get(goal.id)}
                            />
                          ))}
                        </div>
                      </section>
                    ),
                )}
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
