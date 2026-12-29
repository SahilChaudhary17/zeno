import { FocusTimer } from '@/pages/home/components/focus-timer'
import { HabitGrid } from '@/pages/home/components/habit-grid'
import { Hero } from '@/pages/home/components/hero'
import { MoodCard } from '@/pages/home/components/mood-card'
import { NeedsAttention } from '@/pages/home/components/needs-attention'
import { StatCards } from '@/pages/home/components/stat-cards'
import { Timeline } from '@/pages/home/components/timeline'
import { TodayList } from '@/pages/home/components/today-list'
import { WeekChart } from '@/pages/home/components/week-chart'
import { Button } from '@/shared/components/ui/button'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { useGoogleCalendarSync } from '@/shared/hooks/use-google-calendar-sync'
import { useNow } from '@/shared/hooks/use-now'
import { minutesIn } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { User } from '@/shared/types/api'

interface HomeContentProps {
  user: User
  now: number
}

function HomeContent({ user, now }: HomeContentProps) {
  const { day, error, refresh } = useDay()
  useGoogleCalendarSync()

  if (!day) {
    return (
      <main className="flex flex-col gap-4 p-4" aria-busy={!error}>
        {error ? (
          <div role="alert" className="flex flex-col items-start gap-2">
            <p>
              {strings.home.loadError} {error}
            </p>
            <Button onClick={refresh}>{strings.retry}</Button>
          </div>
        ) : (
          <>
            <p className="sr-only">{strings.loading}</p>
            <Skeleton className="h-72" />
            <Skeleton className="h-32" />
            <Skeleton className="h-64" />
          </>
        )}
      </main>
    )
  }

  return (
    <div className="flex items-start gap-4 p-3">
      <main className="flex min-w-0 flex-1 flex-col gap-4">
        <Hero day={day} user={user} now={now} />
        <StatCards day={day} user={user} />
        <div className="grid gap-4 lg:grid-cols-2">
          <MoodCard day={day} user={user} />
          <WeekChart day={day} user={user} />
          <Timeline day={day} user={user} now={now} />
          <TodayList day={day} />
          <FocusTimer day={day} />
          <NeedsAttention day={day} user={user} />
        </div>
        <HabitGrid day={day} user={user} />
      </main>
    </div>
  )
}

export default function HomePage() {
  const { user } = useAuth()
  const now = useNow(15_000)
  if (!user) return null // RequireAuth renders this page only when signed in

  return <HomeContent user={user} now={minutesIn(user.timezone, now)} />
}
