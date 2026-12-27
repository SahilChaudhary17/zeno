import { UtensilsCrossed } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { HealthPage } from '@/shared/types/planner'

interface MealsProps {
  data: HealthPage
  locale: string
}

const t = strings.health

export function Meals({ data, locale }: MealsProps) {
  const label = (date: string) => formatDate(date, locale, { weekday: 'short', day: 'numeric' })
  const days = Array.from({ length: 7 }, (_, i) => addDays(data.today, i))
  return (
    <SectionCard
      title={t.meals}
      icon={UtensilsCrossed}
      description={t.mealsHint}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.planMeal}</Button>}
          title={t.planMeal}
          fields={[
            {
              name: 'date',
              label: t.day,
              type: 'select',
              initial: data.today,
              options: days.map((d) => ({ value: d, label: label(d) })),
            },
            { name: 'title', label: t.meal, type: 'text', required: true, maxLength: 80 },
            { name: 'ingredients', label: t.ingredients, type: 'text', maxLength: 300 },
          ]}
          build={(v) => ({
            tool: 'meal.plan',
            args: {
              date: v.date,
              title: v.title,
              ingredients: String(v.ingredients)
                .split(',')
                .map((s) => s.trim())
                .filter(Boolean),
            },
          })}
        />
      }
    >
      {data.meals.length === 0 && <EmptyHint text={t.noMeals} />}
      <ul className="flex flex-col gap-1">
        {data.meals
          .filter((m) => m.date >= data.today)
          .map((meal) => (
            <li key={meal.id} className="flex items-center gap-2 text-sm">
              <span className="w-16 shrink-0 text-muted-foreground">{label(meal.date)}</span>
              <span className="flex-1">{meal.title}</span>
              <DeleteButton name={meal.title} tool="meal.delete" args={{ meal_ref: meal.id }} />
            </li>
          ))}
      </ul>
    </SectionCard>
  )
}
