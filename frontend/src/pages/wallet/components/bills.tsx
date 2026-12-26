import { CalendarClock } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDate, formatMoney } from '@/shared/lib/format'
import { toMinor } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { WalletPage } from '@/shared/types/planner'

interface BillsProps {
  data: WalletPage
  locale: string
}

const t = strings.wallet

export function Bills({ data, locale }: BillsProps) {
  const { run, pending } = useTool()
  return (
    <SectionCard
      title={t.bills}
      icon={CalendarClock}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addBill}</Button>}
          title={t.addBill}
          fields={[
            { name: 'name', label: t.billName, type: 'text', required: true, maxLength: 60 },
            { name: 'amount', label: t.amount, type: 'number', required: true, step: 0.01, min: 0 },
            { name: 'due_date', label: t.due, type: 'date', required: true, initial: data.today },
            { name: 'repeats', label: t.repeats, type: 'checkbox' },
          ]}
          build={(v) => ({
            tool: 'bill.create',
            args: {
              name: v.name,
              amount_minor: toMinor(String(v.amount), data.currency),
              due_date: v.due_date,
              repeats_monthly: v.repeats === true,
            },
          })}
        />
      }
    >
      {data.bills.length === 0 && <EmptyHint text={t.noBills} />}
      <ul className="flex flex-col gap-2">
        {data.bills.map((bill) => (
          <li key={bill.id} className="flex items-center gap-2 text-sm">
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium">{bill.name}</p>
              <p
                className={
                  !bill.paid_at && bill.due_date < data.today
                    ? 'text-xs text-destructive'
                    : 'text-xs text-muted-foreground'
                }
              >
                {t.dueOn(formatDate(bill.due_date, locale, { month: 'short', day: 'numeric' }))}
                {bill.repeats_monthly && ` · ${t.monthly}`}
              </p>
            </div>
            <span className="tabular-nums">
              {formatMoney(bill.amount_minor, data.currency, locale)}
            </span>
            {bill.paid_at ? (
              <Badge variant="secondary">{t.paid}</Badge>
            ) : (
              <Button
                size="sm"
                variant="outline"
                disabled={pending}
                onClick={() => void run('bill.mark_paid', { bill_ref: bill.id })}
              >
                {t.markPaid}
              </Button>
            )}
            <DeleteButton name={bill.name} tool="bill.delete" args={{ bill_ref: bill.id }} />
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
