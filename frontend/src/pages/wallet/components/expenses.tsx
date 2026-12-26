import { Receipt } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { formatDate, formatMoney } from '@/shared/lib/format'
import { toMinor } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { WalletPage } from '@/shared/types/planner'

interface ExpensesProps {
  data: WalletPage
  locale: string
}

const t = strings.wallet

export function Expenses({ data, locale }: ExpensesProps) {
  return (
    <SectionCard
      title={t.spending}
      icon={Receipt}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addExpense}</Button>}
          title={t.addExpense}
          fields={[
            { name: 'amount', label: t.amount, type: 'number', required: true, step: 0.01, min: 0 },
            { name: 'label', label: t.label, type: 'text', required: true, maxLength: 60 },
            {
              name: 'category',
              label: t.category,
              type: 'select',
              initial: 'food',
              options: Object.entries(t.categories).map(([value, label]) => ({ value, label })),
            },
          ]}
          build={(v) => ({
            tool: 'expense.add',
            args: {
              amount_minor: toMinor(String(v.amount), data.currency),
              label: v.label,
              category: v.category,
              date: data.today,
            },
          })}
        />
      }
    >
      {data.expenses.length === 0 && <EmptyHint text={t.noExpenses} />}
      <ul className="flex max-h-80 flex-col gap-1 overflow-y-auto">
        {data.expenses.map((e) => (
          <li key={e.id} className="flex items-center gap-2 text-sm">
            <span className="w-14 shrink-0 text-muted-foreground">
              {formatDate(e.date, locale, { month: 'short', day: 'numeric' })}
            </span>
            <span className="min-w-0 flex-1 truncate">
              {e.label}
              <span className="ml-2 text-xs text-muted-foreground">{t.categories[e.category]}</span>
            </span>
            <span className="tabular-nums">
              {formatMoney(e.amount_minor, data.currency, locale)}
            </span>
            <DeleteButton name={e.label} tool="expense.delete" args={{ expense_ref: e.id }} />
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
