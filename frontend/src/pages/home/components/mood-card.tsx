import { Smile } from 'lucide-react'
import { SectionCard } from '@/pages/home/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { ToggleGroup, ToggleGroupItem } from '@/shared/components/ui/toggle-group'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { Mood } from '@/shared/types/api'

const MOODS: Mood[] = ['rough', 'low', 'okay', 'good']
const SHADE: Record<Mood, string> = {
  rough: 'h-2 bg-rose-500',
  low: 'h-4 bg-amber-500',
  okay: 'h-6 bg-sky-500',
  good: 'h-8 bg-emerald-500',
}

export function MoodCard({ day, user }: Omit<HomeData, 'now'>) {
  const { run, pending } = useTool()
  const week = Array.from({ length: 7 }, (_, i) => addDays(day.date, i - 6))

  return (
    <SectionCard title={strings.home.mood} description={strings.home.moodHint} icon={Smile}>
      <ToggleGroup
        type="single"
        variant="outline"
        value={day.mood ?? ''}
        disabled={pending}
        aria-label={strings.home.mood}
        className="w-full"
        onValueChange={(value) => {
          if (value && value !== day.mood) {
            void run('mood.set', { value, date: day.date })
          }
        }}
      >
        {MOODS.map((mood) => (
          <ToggleGroupItem key={mood} value={mood} className="flex-1">
            {strings.home.moods[mood]}
          </ToggleGroupItem>
        ))}
      </ToggleGroup>
      <h3 className="text-xs font-semibold text-muted-foreground uppercase">
        {strings.home.lastSeven}
      </h3>
      <ul className="grid grid-cols-7 gap-1 text-center">
        {week.map((date) => {
          const mood = day.history.find((h) => h.date === date)?.mood
          return (
            <li key={date} title={mood ? strings.home.moods[mood] : undefined}>
              <div className="flex h-8 items-end justify-center">
                <span className={cn('w-3 rounded-full', mood ? SHADE[mood] : 'h-1 bg-muted')} />
              </div>
              <span className="text-xs text-muted-foreground">
                {formatDate(date, user.locale, { weekday: 'short' })}
              </span>
              {mood && <span className="sr-only">{strings.home.moods[mood]}</span>}
            </li>
          )
        })}
      </ul>
    </SectionCard>
  )
}
