import { EmptyHint } from '@/shared/components/empty-hint'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { formatDate } from '@/shared/lib/format'
import { MOOD_CLASS } from '@/shared/lib/mood'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { ReviewPage } from '@/shared/types/planner'

interface ReflectionProps {
  data: ReviewPage
  locale: string
  highlights: string[]
  onHighlights: (next: string[]) => void
  wentWell: string
  onWentWell: (next: string) => void
  change: string
  onChange: (next: string) => void
}

const t = strings.review

export function Reflection(props: ReflectionProps) {
  const { data, locale, highlights, onHighlights } = props
  return (
    <div className="flex flex-col gap-3">
      <ul className="flex gap-2">
        {data.days.map((day) => {
          const mood = data.moods[day]
          return (
            <li key={day} className="flex flex-col items-center gap-1 text-xs">
              <span
                title={mood ? strings.journal.moods[mood] : strings.journal.noMood}
                className={cn('size-6 rounded-full', mood ? MOOD_CLASS[mood] : 'bg-muted')}
              />
              {formatDate(day, locale, { weekday: 'narrow' })}
            </li>
          )
        })}
      </ul>
      <h3 className="text-sm font-medium">{t.highlights}</h3>
      {data.gratitude.length === 0 && <EmptyHint text={t.noGratitude} />}
      {[...new Set(data.gratitude)].map((line, i) => (
        <div key={line} className="flex items-center gap-2">
          <Checkbox
            id={`highlight-${i}`}
            checked={highlights.includes(line)}
            disabled={!highlights.includes(line) && highlights.length >= 5}
            onCheckedChange={(on) =>
              onHighlights(
                on === true ? [...highlights, line] : highlights.filter((h) => h !== line),
              )
            }
          />
          <Label htmlFor={`highlight-${i}`}>{line}</Label>
        </div>
      ))}
      <Label htmlFor="went-well">{t.wentWell}</Label>
      <Input
        id="went-well"
        maxLength={500}
        value={props.wentWell}
        onChange={(e) => props.onWentWell(e.target.value)}
      />
      <Label htmlFor="change">{t.change}</Label>
      <Input
        id="change"
        maxLength={500}
        value={props.change}
        onChange={(e) => props.onChange(e.target.value)}
      />
    </div>
  )
}
