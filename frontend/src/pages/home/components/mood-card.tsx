import { Smile } from 'lucide-react'
import { useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { Mood } from '@/shared/types/api'

const MOODS: Mood[] = ['rough', 'low', 'okay', 'good']
const SHADE: Record<Mood, string> = {
  rough: 'h-2 bg-destructive',
  low: 'h-4 bg-warning',
  okay: 'h-6 bg-info',
  good: 'h-8 bg-success',
}
const t = strings.home

export function MoodCard({ day, user }: Omit<HomeData, 'now'>) {
  const { run, pending } = useTool()
  const week = Array.from({ length: 7 }, (_, i) => addDays(day.date, i - 6))
  // The day being marked: today, or one of the last seven picked from the strip below.
  const [picked, setPicked] = useState(day.date)
  const [shownFor, setShownFor] = useState(day.date)
  if (shownFor !== day.date) {
    setShownFor(day.date) // a new day: start from today again
    setPicked(day.date)
  }
  const moodOn = (date: string): Mood | null =>
    date === day.date ? day.mood : (day.history.find((h) => h.date === date)?.mood ?? null)
  const current = moodOn(picked)
  const isToday = picked === day.date
  const weekday = (date: string) => formatDate(date, user.locale, { weekday: 'long' })

  return (
    <SectionCard
      title={isToday ? t.mood : t.moodOn(weekday(picked))}
      description={t.moodHint}
      icon={Smile}
    >
      <ToggleGroup
        type="single"
        variant="outline"
        value={current ?? ''}
        disabled={pending}
        aria-label={isToday ? t.mood : t.moodOn(weekday(picked))}
        className="w-full"
        onValueChange={(value) => {
          // Picking the chosen mood again lets it go: the day has no mood.
          if (!value) {
            if (current) void run('mood.clear', { date: picked })
          } else if (value !== current) {
            void run('mood.set', { value, date: picked })
          }
        }}
      >
        {MOODS.map((mood) => (
          <ToggleGroupItem key={mood} value={mood} className="flex-1">
            {t.moods[mood]}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      <h3 className="text-xs font-semibold text-muted-foreground uppercase">{t.lastSeven}</h3>
      <ul className="grid grid-cols-7 gap-1 text-center">
        {week.map((date) => {
          const mood = moodOn(date)
          const name = weekday(date)
          return (
            <li key={date}>
              <button
                type="button"
                aria-pressed={date === picked}
                aria-label={t.moodDay(name, mood ? t.moods[mood] : t.noMood)}
                title={mood ? t.moods[mood] : undefined}
                onClick={() => setPicked(date)}
                className={cn(
                  'flex w-full flex-col items-center rounded-md py-0.5 hover:bg-accent',
                  date === picked && 'bg-accent',
                )}
              >
                <span className="flex h-8 items-end justify-center">
                  <span className={cn('w-3 rounded-full', mood ? SHADE[mood] : 'h-1 bg-muted')} />
                </span>
                <span className="text-xs text-muted-foreground">
                  {formatDate(date, user.locale, { weekday: 'short' })}
                </span>
              </button>
            </li>
          )
        })}
      </ul>
      {!isToday && (
        <button
          type="button"
          className="self-start text-xs text-muted-foreground underline underline-offset-2"
          onClick={() => setPicked(day.date)}
        >
          {t.backToToday}
        </button>
      )}
    </SectionCard>
  )
}
