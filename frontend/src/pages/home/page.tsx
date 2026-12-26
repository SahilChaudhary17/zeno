import { NotebookPen } from 'lucide-react'
import { DayPanel } from '@/pages/home/components/day-panel'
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
import { Card } from '@/shared/components/ui/card'
import {
  Sheet,
  SheetContent,
  SheetDescription,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from '@/shared/components/ui/sheet'
import { Skeleton } from '@/shared/components/ui/skeleton'
import { DayProvider } from '@/shared/contexts/day-context'
import { useAuth } from '@/shared/hooks/use-auth'
import { useDay } from '@/shared/hooks/use-day'
import { useNow } from '@/shared/hooks/use-now'
import { minutesIn, todayIn } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { User } from '@/shared/types/api'

interface HomeContentProps {
  user: User
  now: number
}

function HomeContent({ user, now }: HomeContentProps) {
  const { day, error, refresh } = useDay()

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
        <p className="text-sm text-muted-foreground">{strings.home.readOnly}</p>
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

      <Card className="sticky top-3 hidden h-[calc(100svh-1.5rem)] w-80 shrink-0 gap-4 p-4 xl:flex">
        <h2 className="font-semibold">{strings.home.panel}</h2>
        <div className="min-h-0 flex-1">
          <DayPanel day={day} user={user} now={now} />
        </div>
      </Card>

      <Sheet>
        <SheetTrigger asChild>
          <Button className="fixed right-4 bottom-20 z-10 rounded-full shadow-lg md:bottom-4 xl:hidden">
            <NotebookPen />
            {strings.home.openPanel}
          </Button>
        </SheetTrigger>
        <SheetContent>
          <SheetHeader>
            <SheetTitle>{strings.home.panel}</SheetTitle>
            <SheetDescription className="sr-only">{strings.home.upNext}</SheetDescription>
          </SheetHeader>
          <div className="min-h-0 flex-1 px-4 pb-4">
            <DayPanel day={day} user={user} now={now} />
          </div>
        </SheetContent>
      </Sheet>
    </div>
  )
}

export default function HomePage() {
  const { user } = useAuth()
  const now = useNow(15_000)
  if (!user) return null // RequireAuth renders this page only when signed in

  return (
    <DayProvider date={todayIn(user.timezone, now)}>
      <HomeContent user={user} now={minutesIn(user.timezone, now)} />
    </DayProvider>
  )
}
