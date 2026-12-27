import { ChartColumn } from 'lucide-react'
import { Bar, BarChart, XAxis } from 'recharts'
import { SectionCard } from '@/shared/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { ChartContainer, ChartTooltip, ChartTooltipContent } from '@/shared/components/ui/chart'
import { addDays, formatDate, mondayOf } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

export function WeekChart({ day, user }: Omit<HomeData, 'now'>) {
  const monday = mondayOf(day.date)
  const data = Array.from({ length: 7 }, (_, i) => {
    const date = addDays(monday, i)
    return {
      label: formatDate(date, user.locale, { weekday: 'short' }),
      minutes: day.history.find((h) => h.date === date)?.focus_minutes ?? 0,
    }
  })
  const hours = data.reduce((sum, d) => sum + d.minutes, 0) / 60
  const number = new Intl.NumberFormat(user.locale, { maximumFractionDigits: 1 })

  return (
    <SectionCard
      title={strings.home.thisWeek}
      description={strings.home.weekSummary(number.format(hours))}
      icon={ChartColumn}
    >
      <ChartContainer
        config={{ minutes: { label: strings.home.focusMinutes, color: 'var(--primary-ink)' } }}
        className="h-44 w-full"
      >
        <BarChart data={data} accessibilityLayer>
          <XAxis
            dataKey="label"
            tickLine={false}
            axisLine={false}
            tick={{ fill: 'var(--muted-foreground)' }}
          />
          <ChartTooltip content={<ChartTooltipContent />} />
          <Bar dataKey="minutes" fill="var(--color-minutes)" radius={6} />
        </BarChart>
      </ChartContainer>
    </SectionCard>
  )
}
