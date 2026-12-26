import { BookOpen, Footprints, GlassWater, Pencil, Plane, Plus, Wallet } from 'lucide-react'
import { StatCard } from '@/pages/home/components/stat-card'
import type { HomeData } from '@/pages/home/types/home'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { daysBetween, formatMoney, minorDigits, relativeDay } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

export function StatCards({ day, user }: Omit<HomeData, 'now'>) {
  const { run, pending } = useTool()
  const { water, steps, book, money, bills, events } = day
  const number = new Intl.NumberFormat(user.locale)
  const cash = (minor: number) => formatMoney(minor, money.currency, user.locale)
  const remaining = money.budget_minor === null ? null : money.budget_minor - money.spent_minor
  const [event, following] = events
  const [bill] = bills
  const digits = minorDigits(money.currency)
  const pagesLeft = book ? book.total_pages - book.current_page : 0

  return (
    <div className="flex flex-wrap gap-3">
      <StatCard
        label={strings.home.water}
        icon={GlassWater}
        value={String(water.value)}
        detail={strings.home.glasses(water.target)}
        hint={
          water.value >= water.target
            ? strings.home.goalMet
            : `${water.target - water.value} more to go`
        }
        share={water.value / water.target}
        quickAdd="+1"
        quickAddDisabled={pending || water.value >= 30}
        onQuickAdd={() => void run('water.add', { glasses: 1 })}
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
        action={
          <ToolFormDialog
            title={strings.forms.logSteps}
            trigger={
              <Button variant="ghost" size="icon-sm" aria-label={strings.forms.logSteps}>
                <Pencil className="size-3.5" />
              </Button>
            }
            fields={[
              {
                name: 'count',
                label: strings.forms.stepsToday,
                type: 'number',
                initial: String(steps.value),
                min: 0,
                max: 100000,
                required: true,
              },
            ]}
            build={(v) => ({ tool: 'steps.set', args: { count: Number(v.count), date: day.date } })}
          />
        }
      />
      <StatCard
        label={strings.home.reading}
        icon={BookOpen}
        value={book ? `${Math.round((book.current_page / book.total_pages) * 100)}%` : '–'}
        detail={book ? strings.home.page(book.current_page, book.total_pages) : ''}
        hint={book?.title ?? strings.home.noBook}
        share={book ? book.current_page / book.total_pages : 0}
        quickAdd={book && pagesLeft > 0 ? '+10' : undefined}
        quickAddDisabled={pending}
        onQuickAdd={
          book
            ? () =>
                void run('reading.log_pages', {
                  book_ref: book.id,
                  pages: Math.min(10, pagesLeft),
                  date: day.date,
                })
            : undefined
        }
        action={
          <ToolFormDialog
            title={strings.forms.setBook}
            trigger={
              <Button variant="ghost" size="icon-sm" aria-label={strings.forms.setBook}>
                <Pencil className="size-3.5" />
              </Button>
            }
            fields={[
              {
                name: 'title',
                label: strings.forms.bookTitle,
                type: 'text',
                initial: book?.title ?? '',
                maxLength: 120,
                required: true,
              },
              {
                name: 'total_pages',
                label: strings.forms.totalPages,
                type: 'number',
                initial: book ? String(book.total_pages) : '',
                min: 1,
                max: 5000,
                required: true,
              },
              {
                name: 'current_page',
                label: strings.forms.currentPage,
                type: 'number',
                initial: book ? String(book.current_page) : '0',
                min: 0,
                max: 5000,
              },
            ]}
            build={(v) => ({
              tool: 'book.set_current',
              args: {
                title: String(v.title),
                total_pages: Number(v.total_pages),
                current_page: v.current_page === '' ? 0 : Number(v.current_page),
              },
            })}
          />
        }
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
        action={
          <ToolFormDialog
            title={strings.forms.logExpense}
            trigger={
              <Button variant="ghost" size="icon-sm" aria-label={strings.forms.logExpense}>
                <Plus className="size-3.5" />
              </Button>
            }
            fields={[
              {
                name: 'amount',
                label: `${strings.forms.amount} (${money.currency})`,
                type: 'number',
                step: digits === 0 ? 1 : 10 ** -digits,
                min: digits === 0 ? 1 : 0.01,
                required: true,
              },
              {
                name: 'label',
                label: strings.forms.label,
                type: 'text',
                maxLength: 60,
                required: true,
              },
              {
                name: 'category',
                label: strings.forms.expenseCategory,
                type: 'select',
                initial: 'food',
                options: Object.entries(strings.forms.expenseCategories).map(([value, label]) => ({
                  value,
                  label,
                })),
              },
            ]}
            build={(v) => ({
              tool: 'expense.add',
              args: {
                amount_minor: Math.round(Number(v.amount) * 10 ** digits),
                label: String(v.label),
                category: String(v.category),
                date: day.date,
              },
            })}
          />
        }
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
        action={
          <ToolFormDialog
            title={strings.forms.addEvent}
            trigger={
              <Button variant="ghost" size="icon-sm" aria-label={strings.forms.addEvent}>
                <Plus className="size-3.5" />
              </Button>
            }
            fields={[
              {
                name: 'title',
                label: strings.forms.eventTitle,
                type: 'text',
                maxLength: 80,
                required: true,
              },
              {
                name: 'date',
                label: strings.forms.date,
                type: 'date',
                initial: day.date,
                required: true,
              },
              {
                name: 'kind',
                label: strings.forms.kind,
                type: 'select',
                initial: 'other',
                options: Object.entries(strings.forms.kinds).map(([value, label]) => ({
                  value,
                  label,
                })),
              },
            ]}
            build={(v) => ({
              tool: 'event.create',
              args: { title: String(v.title), date: String(v.date), kind: String(v.kind) },
            })}
          />
        }
      />
    </div>
  )
}
