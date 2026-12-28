import { Heart, Sparkles } from 'lucide-react'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/shared/components/ui/dialog'
import { useAuth } from '@/shared/hooks/use-auth'
import { usePage } from '@/shared/hooks/use-page'
import { formatMoney } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { Postcard } from '@/shared/types/api'

const t = strings.postcard

/** The day in numbers, all worked out by the backend. */
function Card({ date }: { date: string }) {
  const { user } = useAuth()
  const { data, error } = usePage<Postcard>(`/close-day/${date}`)
  const locale = user?.locale ?? 'en-US'
  if (error) return <p className="text-sm text-destructive">{error}</p>
  if (!data) return <p className="text-sm text-muted-foreground">{t.loading}</p>

  const count = new Intl.NumberFormat(locale)
  const rows = [
    [t.score, String(data.score)],
    [t.streak, `${data.streak}d`],
    [t.tasks, `${data.tasks_done}/${data.tasks_total}`],
    [t.habits, `${data.habits_done}/${data.habits_total}`],
    [t.focus, `${data.focus_minutes}m`],
    [t.blocks, String(data.blocks)],
    [t.water, `${data.water}/${data.water_target}`],
    [t.steps, count.format(data.steps)],
    [t.pages, count.format(data.pages_read)],
    [t.spent, formatMoney(data.spent_minor, data.currency, locale)],
  ]
  return (
    <>
      <dl className="grid grid-cols-3 gap-2 text-center text-xs sm:grid-cols-5">
        {rows.map(([label, value]) => (
          <div key={label} className="rounded-lg border bg-muted/40 p-2">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="text-sm font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
      {data.gratitude.length > 0 && (
        <div className="rounded-lg border p-3">
          <p className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
            <Heart className="size-3.5 text-chart-4" />
            {t.grateful}
          </p>
          <ul className="flex flex-col gap-1 text-sm">
            {data.gratitude.map((item, index) => (
              <li key={index}>• {item}</li>
            ))}
          </ul>
        </div>
      )}
    </>
  )
}

export function PostcardDialog({ date, onClose }: { date: string | null; onClose: () => void }) {
  const { user } = useAuth()
  return (
    <Dialog open={!!date} onOpenChange={(open) => !open && onClose()}>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Sparkles className="size-4 text-primary-ink" />
            {t.title}
          </DialogTitle>
          <DialogDescription>
            {date &&
              new Date(`${date}T12:00:00`).toLocaleDateString(user?.locale ?? 'en-US', {
                weekday: 'long',
                day: 'numeric',
                month: 'long',
              })}
          </DialogDescription>
        </DialogHeader>
        {date && <Card date={date} />}
      </DialogContent>
    </Dialog>
  )
}
