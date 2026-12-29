import { Fragment, type ReactNode } from 'react'
import { Area, AreaChart, CartesianGrid, XAxis, YAxis } from 'recharts'
import { ChartContainer, ChartTooltip, ChartTooltipContent } from '@/shared/components/ui/chart'
import { strings } from '@/shared/lib/strings'
import type { Cohort, Count, DayCount } from '@/shared/types/admin'

const t = strings.admin
const INK = 'var(--primary-ink)'

const share = (part: number, whole: number) => (whole ? Math.round((100 * part) / whole) : 0)

/** A headline number, with its recent shape underneath when there is one. */
export function Tile(props: {
  label: string
  value: string | number
  hint?: string
  trend?: DayCount[]
}) {
  const { label, value, hint, trend } = props
  return (
    <div className="flex min-w-0 flex-col gap-1 overflow-hidden rounded-2xl border bg-card p-4">
      <dt className="text-xs text-muted-foreground">{label}</dt>
      <dd className="font-display text-4xl tabular-nums">{value}</dd>
      {hint && <dd className="text-xs text-muted-foreground">{hint}</dd>}
      {trend && (
        <dd aria-hidden="true" className="mt-auto">
          <ChartContainer config={{ count: { color: INK } }} className="h-10 w-full">
            <AreaChart data={trend} margin={{ top: 2, bottom: 0, left: 0, right: 0 }}>
              <Area
                dataKey="count"
                type="monotone"
                stroke={INK}
                strokeWidth={2}
                fill={INK}
                fillOpacity={0.15}
                isAnimationActive={false}
              />
            </AreaChart>
          </ChartContainer>
        </dd>
      )}
    </div>
  )
}

export function Tiles({ children }: { children: ReactNode }) {
  return <dl className="grid grid-cols-2 gap-3 lg:grid-cols-4">{children}</dl>
}

/** One count a day. */
export function Trend({ data, label }: { data: DayCount[]; label: string }) {
  return (
    <ChartContainer config={{ count: { label, color: INK } }} className="h-56 w-full">
      <AreaChart data={data} accessibilityLayer margin={{ left: -16, right: 8 }}>
        <CartesianGrid vertical={false} />
        <XAxis
          dataKey="date"
          tickFormatter={(d: string) => d.slice(5)}
          tickLine={false}
          axisLine={false}
          minTickGap={24}
          tick={{ fill: 'var(--muted-foreground)' }}
        />
        <YAxis
          tick={{ fill: 'var(--muted-foreground)' }}
          allowDecimals={false}
          tickLine={false}
          axisLine={false}
          width={48}
        />
        <ChartTooltip content={<ChartTooltipContent />} />
        <Area
          dataKey="count"
          type="monotone"
          stroke={INK}
          strokeWidth={2}
          fill={INK}
          fillOpacity={0.18}
          isAnimationActive={false}
        />
      </AreaChart>
    </ChartContainer>
  )
}

/** Names with their size, biggest first. Every value is written out. */
export function Ranked({ data, format }: { data: Count[]; format?: (n: number) => string }) {
  if (data.length === 0) return <p className="text-sm text-muted-foreground">{t.empty}</p>
  const most = Math.max(...data.map((d) => d.count), 1)
  return (
    <ul className="flex flex-col gap-2.5">
      {data.map((d) => (
        <li key={d.label} className="text-sm">
          <div className="flex justify-between gap-3">
            <span className="truncate">{d.label}</span>
            <span className="tabular-nums">{format ? format(d.count) : d.count}</span>
          </div>
          <div className="mt-1 h-2 rounded-full bg-muted">
            <div
              className="h-full rounded-full bg-primary-ink"
              style={{ width: `${(100 * d.count) / most}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  )
}

/** Each step as wide as its share of the first, with what carried over between them. */
export function Funnel({ steps }: { steps: Count[] }) {
  const top = steps[0]?.count ?? 0
  return (
    <ol className="flex flex-col items-center gap-1">
      {steps.map((step, i) => (
        <Fragment key={step.label}>
          {i > 0 && (
            <li aria-hidden="true" className="text-xs text-muted-foreground">
              ↓ {t.carried(share(step.count, steps[i - 1].count))}
            </li>
          )}
          <li className="flex w-full flex-col items-center gap-1">
            <span className="text-sm">
              <strong className="tabular-nums">{step.count}</strong> {step.label}
              <span className="text-muted-foreground"> · {share(step.count, top)}%</span>
            </span>
            <div
              className="h-7 rounded-lg bg-primary-ink"
              style={{ width: `${Math.max(share(step.count, top), 2)}%` }}
            />
          </li>
        </Fragment>
      ))}
    </ol>
  )
}

/** Signup weeks down, weeks since across: a darker cell means more of them came back. */
export function CohortGrid({ cohorts }: { cohorts: Cohort[] }) {
  if (cohorts.length === 0) return <p className="text-sm text-muted-foreground">{t.empty}</p>
  const columns = Math.max(...cohorts.map((c) => c.weeks.length))
  return (
    <div className="overflow-x-auto">
      <table className="w-full border-separate border-spacing-0.5 text-center text-xs tabular-nums">
        <thead className="text-muted-foreground">
          <tr>
            <th scope="col" className="text-left font-medium">
              {t.signupWeek}
            </th>
            <th scope="col" className="font-medium">
              {t.users}
            </th>
            {Array.from({ length: columns }, (_, n) => (
              <th key={n} scope="col" className="min-w-12 font-medium">
                {t.week(n)}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {cohorts.map((c) => (
            <tr key={c.week}>
              <th scope="row" className="text-left font-normal whitespace-nowrap">
                {c.week.slice(5)}
              </th>
              <td>{c.size}</td>
              {c.weeks.map((rate, n) => (
                <td
                  key={n}
                  className="rounded-md py-2"
                  style={{
                    background: `color-mix(in oklab, ${INK} ${Math.round((rate ?? 0) * 0.45)}%, var(--muted))`,
                  }}
                >
                  {Math.round(rate ?? 0)}%
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export function DataTable({ head, rows }: { head: string[]; rows: ReactNode[][] }) {
  if (rows.length === 0) return <p className="text-sm text-muted-foreground">{t.empty}</p>
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="text-xs text-muted-foreground">
          <tr>
            {head.map((h, i) => (
              <th key={i} scope="col" className="py-1 pr-4 font-medium whitespace-nowrap">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="tabular-nums">
          {rows.map((cells, i) => (
            <tr key={i} className="border-t">
              {cells.map((cell, j) => (
                <td key={j} className="py-2 pr-4 whitespace-nowrap">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
