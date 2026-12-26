import { BookOpen, Footprints, GlassWater, Plane, Wallet } from 'lucide-react'
import { StatCard } from '@/pages/home/components/stat-card'
import type { HomeData } from '@/pages/home/types/home'
import { daysBetween, formatMoney, relativeDay } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

export function StatCards({ day, user }: Omit<HomeData, 'now'>) {
  const { water, steps, book, money, bills, events } = day
  const number = new Intl.NumberFormat(user.locale)
  const cash = (minor: number) => formatMoney(minor, money.currency, user.locale)
  const remaining = money.budget_minor === null ? null : money.budget_minor - money.spent_minor
  const [event, following] = events
  const [bill] = bills

  return (
    <div className="flex flex-wrap gap-3">
      <StatCard
        label={strings.home.water}
        icon={GlassWater}
        value={String(water.value)}
        detail={strings.home.glasses(water.target)}
        hint=""
        share={water.value / water.target}
        quickAdd="+1"
      />
      <StatCard
        label={strings.home.steps}
        icon={Footprints}
        value={number.format(steps.value)}
        detail={`/ ${number.format(steps.target)}`}
        hint={
          steps.value >= steps.target
            ? strings.home.goalMet
            : strings.home.toGoal(number.format(steps.target - steps.value))
        }
        share={steps.target ? steps.value / steps.target : 0}
      />
      <StatCard
        label={strings.home.reading}
        icon={BookOpen}
        value={book ? `${Math.round((book.current_page / book.total_pages) * 100)}%` : '–'}
        detail={book ? strings.home.page(book.current_page, book.total_pages) : ''}
        hint={book?.title ?? strings.home.noBook}
        share={book ? book.current_page / book.total_pages : 0}
        quickAdd={book ? '+10' : undefined}
      />
      <StatCard
        label={strings.home.leftToday}
        icon={Wallet}
        value={cash(remaining ?? money.spent_minor)}
        detail={
          money.budget_minor === null
            ? strings.home.spent
            : strings.home.ofBudget(cash(money.budget_minor))
        }
        hint={
          bill
            ? strings.home.billDue(bill.name, relativeDay(day.date, bill.due_date, user.locale))
            : strings.home.noBills
        }
        share={money.budget_minor ? Math.max(remaining ?? 0, 0) / money.budget_minor : 0}
      />
      <StatCard
        label={strings.home.comingUp}
        icon={Plane}
        value={event ? relativeDay(day.date, event.date, user.locale) : '–'}
        detail={event?.title ?? ''}
        hint={
          following
            ? `${following.title} · ${relativeDay(day.date, following.date, user.locale)}`
            : event
              ? ''
              : strings.home.noEvents
        }
        share={event ? 1 - Math.min(daysBetween(day.date, event.date), 30) / 30 : 0}
      />
    </div>
  )
}
