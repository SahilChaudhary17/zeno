import { ArrowDown, ArrowUp, Flag } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { QuickAdd } from '@/shared/components/quick-add'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Progress } from '@/shared/components/ui/progress'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { Goal, GoalsPage } from '@/shared/types/planner'

interface GoalCardProps {
  goal: Goal
  data: GoalsPage
}

const t = strings.goals

export function GoalCard({ goal, data }: GoalCardProps) {
  const { run, pending } = useTool()
  const next = goal.milestones.find((m) => !m.done)
  const habit = data.habits.find((h) => h.id === goal.habit_id)
  const facts = [
    t.percent(goal.percent),
    goal.days_left !== null && t.daysLeft(goal.days_left),
    goal.pace_days !== null && t.pace(goal.pace_days),
    t.month(goal.done_this_month),
    habit?.name,
  ].filter(Boolean)
  const choices = (rows: { id: number; name: string }[]) => [
    { value: '', label: t.none },
    ...rows.map((r) => ({ value: String(r.id), label: r.name })),
  ]

  return (
    <SectionCard
      title={goal.name}
      icon={Flag}
      description={goal.why ?? undefined}
      action={<DeleteButton name={goal.name} tool="goal.delete" args={{ goal_ref: goal.id }} />}
    >
      <Progress value={goal.percent} />
      <p className="text-xs text-muted-foreground">{facts.join(' · ')}</p>
      {next && <p className="text-sm font-medium">{t.nextStep(next.title)}</p>}
      <ul className="flex flex-col gap-1">
        {goal.milestones.map((m, i) => (
          <li key={m.id} className="flex items-center gap-2 text-sm">
            <Checkbox
              aria-label={m.title}
              checked={m.done}
              disabled={pending}
              onCheckedChange={(on) =>
                void run('milestone.set_done', { milestone_ref: m.id, done: on === true }, true)
              }
            />
            <span className={cn('flex-1', m.done && 'text-muted-foreground line-through')}>
              {m.title}
            </span>
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label={t.up(m.title)}
              disabled={pending || i === 0}
              onClick={() =>
                void run('milestone.move', { milestone_ref: m.id, direction: 'up' }, true)
              }
            >
              <ArrowUp />
            </Button>
            <Button
              variant="ghost"
              size="icon-sm"
              aria-label={t.down(m.title)}
              disabled={pending || i === goal.milestones.length - 1}
              onClick={() =>
                void run('milestone.move', { milestone_ref: m.id, direction: 'down' }, true)
              }
            >
              <ArrowDown />
            </Button>
            <DeleteButton name={m.title} tool="milestone.delete" args={{ milestone_ref: m.id }} />
          </li>
        ))}
      </ul>
      <QuickAdd
        label={t.addStep}
        tool="milestone.add"
        args={(title) => ({ goal_ref: goal.id, title })}
      />
      {goal.notes && <p className="text-sm whitespace-pre-wrap">{goal.notes}</p>}
      <ToolFormDialog
        trigger={
          <Button variant="outline" size="sm" className="self-start">
            {t.edit}
          </Button>
        }
        title={t.edit}
        fields={[
          { name: 'name', label: t.name, type: 'text', initial: goal.name, maxLength: 80 },
          { name: 'why', label: t.why, type: 'text', initial: goal.why ?? '', maxLength: 300 },
          { name: 'target_date', label: t.target, type: 'date', initial: goal.target_date ?? '' },
          {
            name: 'notes',
            label: t.notes,
            type: 'text',
            initial: goal.notes ?? '',
            maxLength: 1000,
          },
          {
            name: 'jar',
            label: t.jar,
            type: 'select',
            initial: String(goal.jar_id ?? ''),
            options: choices(data.jars),
          },
          {
            name: 'habit',
            label: t.habit,
            type: 'select',
            initial: String(goal.habit_id ?? ''),
            options: choices(data.habits),
          },
        ]}
        build={(v) => ({
          tool: 'goal.update',
          args: {
            goal_ref: goal.id,
            name: v.name || null,
            why: v.why || null,
            target_date: v.target_date || null,
            notes: v.notes || null,
            jar_ref: v.jar ? Number(v.jar) : null,
            habit_ref: v.habit ? Number(v.habit) : null,
          },
        })}
      />
    </SectionCard>
  )
}
