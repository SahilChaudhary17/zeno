import { ChevronLeft, ChevronRight, ClipboardCheck } from 'lucide-react'
import { useState } from 'react'
import { Link } from 'react-router'
import { DayDetail } from '@/pages/calendar/components/day-detail'
import { Grid } from '@/pages/calendar/components/grid'
import { Upcoming } from '@/pages/calendar/components/upcoming'
import { PageShell } from '@/shared/components/page-shell'
import { Button } from '@/shared/components/ui/button'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { useGoogleCalendarSync } from '@/shared/hooks/use-google-calendar-sync'
import { usePage } from '@/shared/hooks/use-page'
import { addDays, formatDate, mondayOf, todayIn } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { CalendarPage } from '@/shared/types/planner'

const t = strings.calendar

export default function CalendarPageView() {
  const { user } = useAuth()
  const { day } = useDay()
  useGoogleCalendarSync()
  const today = day?.date ?? todayIn(user?.timezone ?? 'UTC', new Date())
  const locale = user?.locale ?? 'en-US'
  const [view, setView] = useState<'month' | 'week'>('month')
  const [anchor, setAnchor] = useState(today)
  const [selected, setSelected] = useState(today)
  const [hidden, setHidden] = useState<string[]>([])

  const monthStart = `${anchor.slice(0, 7)}-01`
  const start = view === 'week' ? mondayOf(anchor) : mondayOf(monthStart)
  const end = addDays(start, view === 'week' ? 6 : 41)
  const { data, error, refresh } = usePage<CalendarPage>(
    `/pages/calendar?start=${start}&end=${end}`,
  )

  const move = (direction: 1 | -1) => {
    if (view === 'week') return setAnchor(addDays(anchor, 7 * direction))
    const [year, month] = anchor.split('-').map(Number)
    setAnchor(new Date(Date.UTC(year, month - 1 + direction, 1)).toISOString().slice(0, 10))
  }
  const events = data?.events.filter((e) => !e.category || !hidden.includes(e.category)) ?? []

  return (
    <PageShell
      scene="calendar"
      title={t.title}
      subtitle={t.subtitle}
      ready={!!data}
      error={error}
      onRetry={refresh}
      actions={
        <>
          <ToggleGroup
            type="single"
            variant="outline"
            value={view}
            onValueChange={(v) => v && setView(v as 'month' | 'week')}
          >
            <ToggleGroupItem value="month">{t.month}</ToggleGroupItem>
            <ToggleGroupItem value="week">{t.week}</ToggleGroupItem>
          </ToggleGroup>
          <Button variant="outline" asChild>
            <Link to="/review">
              <ClipboardCheck />
              {t.review}
            </Link>
          </Button>
        </>
      }
    >
      {() =>
        data && (
          <>
            <div className="flex flex-wrap items-center gap-2">
              <Button
                variant="outline"
                size="icon"
                aria-label={t.previous}
                onClick={() => move(-1)}
              >
                <ChevronLeft />
              </Button>
              <h2 className="min-w-40 text-center font-medium">
                {view === 'month'
                  ? formatDate(monthStart, locale, { month: 'long', year: 'numeric' })
                  : `${formatDate(start, locale, { day: 'numeric', month: 'short' })} – ${formatDate(end, locale, { day: 'numeric', month: 'short' })}`}
              </h2>
              <Button variant="outline" size="icon" aria-label={t.next} onClick={() => move(1)}>
                <ChevronRight />
              </Button>
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setAnchor(today)
                  setSelected(today)
                }}
              >
                {t.today}
              </Button>
              <ToggleGroup
                type="multiple"
                variant="outline"
                size="sm"
                className="ml-auto flex-wrap"
                aria-label={t.filters}
                value={Object.keys(t.categories).filter((c) => !hidden.includes(c))}
                onValueChange={(on) =>
                  setHidden(Object.keys(t.categories).filter((c) => !on.includes(c)))
                }
              >
                {Object.entries(t.categories).map(([value, label]) => (
                  <ToggleGroupItem key={value} value={value}>
                    {label}
                  </ToggleGroupItem>
                ))}
              </ToggleGroup>
            </div>
            <div className="grid items-start gap-4 lg:grid-cols-[1fr_20rem]">
              <Grid
                data={data}
                events={events}
                view={view}
                month={anchor.slice(0, 7)}
                selected={selected}
                onSelect={setSelected}
                locale={locale}
              />
              <div className="flex flex-col gap-4">
                <DayDetail data={data} events={events} date={selected} locale={locale} />
                <Upcoming data={data} locale={locale} />
              </div>
            </div>
          </>
        )
      }
    </PageShell>
  )
}
