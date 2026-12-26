import { PieChart } from 'lucide-react'
import { Bars } from '@/shared/components/bars'
import { SectionCard } from '@/shared/components/section-card'
import { formatDate, formatMoney } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { WalletPage } from '@/shared/types/planner'

interface MonthSummaryProps {
  data: WalletPage
  locale: string
}

const t = strings.wallet

export function MonthSummary({ data, locale }: MonthSummaryProps) {
  const money = (minor: number) => formatMoney(minor, data.currency, locale)
  const budget = data.monthly_budget_minor
  const parts = Object.entries(data.categories).sort((a, b) => b[1] - a[1])
  const total = data.month_spent_minor
  // Ring segments: each category takes its share of the budget (or of the spend).
  const whole = Math.max(budget ?? 0, total, 1)
  const circumference = 2 * Math.PI * 40
  const starts = parts.map((_, i) => parts.slice(0, i).reduce((sum, p) => sum + p[1], 0))
  const shade = (i: number) => `color-mix(in oklab, var(--primary) ${100 - i * 12}%, var(--card))`

  return (
    <SectionCard
      title={t.month}
      icon={PieChart}
      description={budget ? t.ofBudget(money(total), money(budget)) : t.noBudget}
    >
      {data.daily_budget_minor !== null && (
        <p className="text-sm">
          {t.leftToday(money(data.daily_budget_minor - data.today_spent_minor))}
        </p>
      )}
      <div className="flex items-center gap-4">
        <svg viewBox="0 0 100 100" className="size-32 shrink-0 -rotate-90" aria-hidden="true">
          <circle cx="50" cy="50" r="40" fill="none" strokeWidth="14" className="stroke-muted" />
          {parts.map(([name, value], i) => (
            <circle
              key={name}
              cx="50"
              cy="50"
              r="40"
              fill="none"
              strokeWidth="14"
              stroke={shade(i)}
              strokeDasharray={`${(value / whole) * circumference} ${circumference}`}
              strokeDashoffset={-(starts[i] / whole) * circumference}
            />
          ))}
        </svg>
        <ul aria-label={t.byCategory} className="min-w-0 flex-1 text-sm">
          {parts.map(([name, value], i) => (
            <li key={name} className="flex items-center gap-2">
              <span className="size-2 rounded-full" style={{ background: shade(i) }} />
              <span className="flex-1">{t.categories[name] ?? name}</span>
              <span className="tabular-nums">{money(value)}</span>
            </li>
          ))}
        </ul>
      </div>
      <Bars
        label={t.sixMonths}
        items={data.months.map((m) => ({
          key: m.month,
          label: formatDate(m.month, locale, { month: 'short' }),
          value: m.spent_minor,
          text: money(m.spent_minor),
        }))}
      />
    </SectionCard>
  )
}
