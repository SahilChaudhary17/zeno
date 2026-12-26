import { Telescope } from 'lucide-react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { CalendarPage } from '@/shared/types/planner'

interface UpcomingProps {
  data: CalendarPage
  locale: string
}

const t = strings.calendar

export function Upcoming({ data, locale }: UpcomingProps) {
  return (
    <SectionCard title={t.upcoming} icon={Telescope}>
      {data.upcoming.length === 0 && <EmptyHint text={t.noUpcoming} />}
      <ul className="flex max-h-60 flex-col gap-1 overflow-y-auto text-sm">
        {data.upcoming.map((u, i) => (
          <li key={i} className="flex gap-2">
            <span className="w-14 shrink-0 text-muted-foreground">
              {formatDate(u.date, locale, { day: 'numeric', month: 'short' })}
            </span>
            <span>
              {u.kind === 'birthday'
                ? t.birthday(u.title)
                : u.kind === 'bill'
                  ? t.due(u.title)
                  : u.title}
            </span>
          </li>
        ))}
      </ul>
      <h3 className="text-sm font-medium">{t.needsDate}</h3>
      {data.next_steps.length === 0 && <EmptyHint text={t.noNeeds} />}
      <ul className="flex flex-col gap-1 text-sm">
        {data.next_steps.map((step) => (
          <li key={step.goal} className="flex items-center gap-2">
            <span className="min-w-0 flex-1 truncate">
              {step.title}
              <span className="ml-2 text-xs text-muted-foreground">{step.goal}</span>
            </span>
            <ToolFormDialog
              trigger={
                <Button size="sm" variant="outline">
                  {t.pick}
                </Button>
              }
              title={step.title}
              fields={[
                { name: 'date', label: t.date, type: 'date', required: true, initial: data.today },
              ]}
              build={(v) => ({ tool: 'task.create', args: { title: step.title, date: v.date } })}
            />
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
