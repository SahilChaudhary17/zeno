import { BellRing } from 'lucide-react'
import { SectionCard } from '@/pages/home/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { daysBetween, formatMoney, relativeDay } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

const SOON_DAYS = 7

/** Late tasks, and bills and events in the next week. */
export function NeedsAttention({ day, user }: Omit<HomeData, 'now'>) {
  const { run, pending } = useTool()
  const soon = (date: string) => daysBetween(day.date, date) <= SOON_DAYS
  const when = (date: string) => relativeDay(day.date, date, user.locale)
  const items = [
    ...day.overdue_tasks.map((t) => ({
      key: `task-${t.id}`,
      title: t.title,
      date: t.date,
      action: strings.home.done,
      onAction: () => void run('task.complete', { task_ref: t.id }),
    })),
    ...day.bills
      .filter((b) => soon(b.due_date))
      .map((b) => ({
        key: `bill-${b.id}`,
        title: `${b.name} · ${formatMoney(b.amount_minor, b.currency, user.locale)}`,
        date: b.due_date,
        action: strings.home.markPaid,
        onAction: () => void run('bill.mark_paid', { bill_ref: b.id }),
      })),
    ...day.events
      .filter((e) => soon(e.date))
      .map((e) => ({
        key: `event-${e.id}`,
        title: e.title,
        date: e.date,
        action: null,
        onAction: null,
      })),
  ].sort((a, b) => a.date.localeCompare(b.date))

  return (
    <SectionCard
      title={strings.home.attention}
      description={
        items.length ? strings.home.attentionSummary(items.length) : strings.home.attentionEmpty
      }
      icon={BellRing}
    >
      <ul className="flex flex-col gap-2">
        {items.map((item) => (
          <li key={item.key} className="flex items-center gap-2 rounded-lg border p-2 text-sm">
            <span className="min-w-0 flex-1">{item.title}</span>
            <Badge variant={item.date < day.date ? 'destructive' : 'secondary'}>
              {when(item.date)}
            </Badge>
            {item.action && item.onAction && (
              <Button size="sm" variant="outline" disabled={pending} onClick={item.onAction}>
                {item.action}
              </Button>
            )}
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
