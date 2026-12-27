import { Dumbbell } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { useCountdownTimer } from '@/shared/hooks/use-countdown-timer'
import { useTool } from '@/shared/hooks/use-tool'
import { clock } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { HealthPage } from '@/shared/types/planner'

interface WorkoutProps {
  data: HealthPage
}

const t = strings.health
const REST_SECONDS = 60

export function Workout({ data }: WorkoutProps) {
  const { run, pending } = useTool()
  const rest = useCountdownTimer()
  const exercises = [...new Set(data.sets.map((s) => s.exercise))]

  const tick = async (id: number, done: boolean) => {
    if ((await run('workout.set_done', { set_ref: id, done }, true)) && done) {
      rest.start(REST_SECONDS)
    }
  }

  return (
    <SectionCard
      title={t.workout}
      icon={Dumbbell}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addExercise}</Button>}
          title={t.addExercise}
          fields={[
            { name: 'exercise', label: t.exercise, type: 'text', required: true, maxLength: 60 },
            {
              name: 'muscle',
              label: t.muscle,
              type: 'select',
              initial: 'full',
              options: Object.entries(t.muscles).map(([value, label]) => ({ value, label })),
            },
            { name: 'sets', label: t.sets, type: 'number', initial: '3', min: 1, max: 10 },
            { name: 'reps', label: t.reps, type: 'number', initial: '10', min: 1, max: 100 },
          ]}
          build={(v) => ({
            tool: 'workout.add',
            args: {
              exercise: v.exercise,
              muscle: v.muscle,
              sets: Number(v.sets),
              reps: Number(v.reps),
              date: data.today,
            },
          })}
        />
      }
    >
      {rest.running && (
        <div role="timer" className="flex items-center justify-between rounded-lg bg-muted p-2">
          <span className="font-medium tabular-nums">{t.rest(clock(rest.left))}</span>
          <Button variant="ghost" size="sm" onClick={rest.stop}>
            {t.skipRest}
          </Button>
        </div>
      )}
      {exercises.length === 0 && <EmptyHint text={t.noSets} />}
      {exercises.map((exercise) => (
        <div key={exercise} className="flex flex-col gap-1">
          <h3 className="text-sm font-medium">{exercise}</h3>
          {data.sets
            .filter((s) => s.exercise === exercise)
            .map((set, i) => (
              <div key={set.id} className="flex items-center gap-2 text-sm">
                <Checkbox
                  aria-label={`${exercise}, ${t.set(i + 1, set.reps)}`}
                  checked={set.done}
                  disabled={pending}
                  onCheckedChange={(checked) => void tick(set.id, checked === true)}
                />
                <span className="flex-1">{t.set(i + 1, set.reps)}</span>
                <DeleteButton
                  name={t.set(i + 1, set.reps)}
                  tool="workout.delete"
                  args={{ set_ref: set.id }}
                />
              </div>
            ))}
        </div>
      ))}
      <div>
        <h3 className="mb-1 text-sm font-medium">{t.weekMuscles}</h3>
        <ul className="grid grid-cols-4 gap-1">
          {Object.entries(t.muscles).map(([key, label]) => {
            const count = data.muscles[key] ?? 0
            return (
              <li
                key={key}
                className="rounded-lg border p-2 text-center text-xs"
                style={{
                  background: count
                    ? `color-mix(in oklab, var(--primary-ink) ${Math.min(8 + count * 6, 40)}%, transparent)`
                    : undefined,
                }}
              >
                {label}
                <strong className="block text-sm">{count}</strong>
              </li>
            )
          })}
        </ul>
      </div>
    </SectionCard>
  )
}
