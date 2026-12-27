import { CheckCircle2, Heart, MoonStar, Sparkles } from 'lucide-react'
import { useState, type FormEvent } from 'react'
import { Button } from '@/shared/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/shared/components/ui/dialog'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatMoney } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { DaySnapshot } from '@/shared/types/api'

interface CloseDayDialogProps {
  day: DaySnapshot
  locale: string
}

export function CloseDayDialog({ day, locale }: CloseDayDialogProps) {
  const { run, pending } = useTool()
  const [open, setOpen] = useState(false)
  const [gratitude, setGratitude] = useState('')
  const [journal, setJournal] = useState('')
  const [tomorrowTask, setTomorrowTask] = useState('')

  const tasksDone = day.tasks.filter((t) => t.done).length
  const habitsDone = day.habits.filter((h) => h.done_dates.includes(day.date)).length
  const gratitudeSlotsLeft = Math.max(3 - day.gratitude.length, 0)

  const submit = async (event: FormEvent) => {
    event.preventDefault()
    // Each field is cleared once it is saved. A failure stops here, keeping the rest to retry.
    if (gratitude.trim() && gratitudeSlotsLeft > 0) {
      if (!(await run('gratitude.add', { text: gratitude.trim(), date: day.date }, true))) return
      setGratitude('')
    }
    if (journal.trim()) {
      // Appended: the box starts empty and must not replace what is already written.
      if (!(await run('journal.write', { text: journal.trim(), date: day.date }, true))) return
      setJournal('')
    }
    if (tomorrowTask.trim()) {
      const task = { title: tomorrowTask.trim(), date: addDays(day.date, 1), top_three: true }
      if (!(await run('task.create', task, true))) return
      setTomorrowTask('')
    }
    if (!day.closed && !(await run('day.close', { date: day.date }))) return
    setOpen(false)
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button variant="secondary" className="rounded-full">
          {day.closed ? <CheckCircle2 /> : <MoonStar />}
          {day.closed ? 'Day closed' : strings.home.closeDay}
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-lg">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Sparkles className="size-4 text-primary-ink" />
            {day.closed ? 'Your day postcard' : strings.home.closeDay}
          </DialogTitle>
          <DialogDescription>
            {day.closed
              ? 'You already closed today. Here is your summary.'
              : 'Wrap up today, jot a quick reflection, and pick one thing for tomorrow.'}
          </DialogDescription>
        </DialogHeader>

        <dl className="grid grid-cols-3 gap-2 text-center text-xs sm:grid-cols-4">
          {[
            ['Score', String(day.score)],
            ['Tasks', `${tasksDone}/${day.tasks.length}`],
            ['Habits', `${habitsDone}/${day.habits.length}`],
            ['Focus', `${day.focus.minutes}m`],
            ['Water', `${day.water.value}/${day.water.target}`],
            ['Steps', new Intl.NumberFormat(locale).format(day.steps.value)],
            ['Spent', formatMoney(day.money.spent_minor, day.money.currency, locale)],
            ['Grateful', `${day.gratitude.length}/3`],
          ].map(([label, value]) => (
            <div key={label} className="rounded-lg border bg-muted/40 p-2">
              <dt className="text-muted-foreground">{label}</dt>
              <dd className="text-sm font-semibold">{value}</dd>
            </div>
          ))}
        </dl>

        {day.gratitude.length > 0 && (
          <div className="rounded-lg border p-3">
            <p className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-muted-foreground">
              <Heart className="size-3.5 text-chart-4" />
              Grateful for today
            </p>
            <ul className="flex flex-col gap-1 text-sm">
              {day.gratitude.map((item) => (
                <li key={item.id}>• {item.text}</li>
              ))}
            </ul>
          </div>
        )}

        <form onSubmit={submit} className="flex flex-col gap-3">
          {gratitudeSlotsLeft > 0 && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="close-gratitude">
                One thing you&apos;re grateful for ({day.gratitude.length}/3)
              </Label>
              <Input
                id="close-gratitude"
                placeholder="A small win, a person, a moment…"
                maxLength={200}
                value={gratitude}
                onChange={(e) => setGratitude(e.target.value)}
              />
            </div>
          )}
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="close-journal">Short journal note</Label>
            <textarea
              id="close-journal"
              rows={3}
              maxLength={12_000}
              placeholder="What went well today? What got in the way?"
              value={journal}
              onChange={(e) => setJournal(e.target.value)}
              className="w-full rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-[3px] focus-visible:ring-ring/50"
            />
          </div>
          {!day.closed && (
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="close-tomorrow">One thing that matters tomorrow</Label>
              <Input
                id="close-tomorrow"
                placeholder="Added to tomorrow's top three…"
                maxLength={120}
                value={tomorrowTask}
                onChange={(e) => setTomorrowTask(e.target.value)}
              />
            </div>
          )}
          <DialogFooter>
            <Button type="button" variant="outline" onClick={() => setOpen(false)}>
              {day.closed ? 'Close' : 'Later'}
            </Button>
            {!day.closed && (
              <Button type="submit" disabled={pending}>
                <MoonStar />
                {strings.home.closeDay}
              </Button>
            )}
            {day.closed && (gratitude.trim() || journal.trim()) && (
              <Button type="submit" disabled={pending}>
                {strings.save}
              </Button>
            )}
          </DialogFooter>
        </form>
      </DialogContent>
    </Dialog>
  )
}
