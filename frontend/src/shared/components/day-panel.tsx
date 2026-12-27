import { ArrowUp } from 'lucide-react'
import { useState, type FormEvent, type ReactNode } from 'react'
import { Ring } from '@/shared/components/ring'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { useTool } from '@/shared/hooks/use-tool'
import { toMinutes } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { DaySnapshot, User } from '@/shared/types/api'

interface SectionProps {
  title: string
  children: ReactNode
}

function Section({ title, children }: SectionProps) {
  return (
    <section className="flex flex-col gap-2">
      <h3 className="text-xs font-semibold text-muted-foreground uppercase">{title}</h3>
      {children}
    </section>
  )
}

interface DayPanelProps {
  day: DaySnapshot
  user: User
  /** Minutes since midnight in the user's timezone. */
  now: number
}

export function DayPanel({ day, user, now }: DayPanelProps) {
  const next = day.blocks.find((b) => toMinutes(b.end) > now)
  const noteTime = new Intl.DateTimeFormat(user.locale, {
    timeZone: user.timezone,
    hour: '2-digit',
    minute: '2-digit',
  })
  const habitsDone = day.habits.filter((h) => h.done_dates.includes(day.date)).length
  const { water, steps, focus, habits } = day
  const compact = new Intl.NumberFormat(user.locale, { notation: 'compact' })
  const rings = [
    {
      label: strings.home.water,
      value: water.value,
      max: water.target,
      text: `${water.value}/${water.target}`,
    },
    {
      label: strings.home.steps,
      value: steps.value,
      max: steps.target,
      text: compact.format(steps.value),
    },
    {
      label: strings.home.focus,
      value: focus.sessions,
      max: 3,
      text: String(focus.sessions),
    },
    {
      label: strings.home.habits,
      value: habitsDone,
      max: habits.length,
      text: `${habitsDone}/${habits.length}`,
    },
  ]
  const muted = 'text-sm text-muted-foreground'

  return (
    <div className="flex flex-col gap-6">
      <Section title={strings.home.upNext}>
        {next ? (
          <p className="rounded-lg bg-muted p-3 text-sm">
            <span className="block font-medium">{next.title}</span>
            <span className="text-muted-foreground">
              {next.start}–{next.end}
            </span>
          </p>
        ) : (
          <p className={muted}>{strings.home.free}</p>
        )}
      </Section>
      <Section title={strings.home.notes}>
        {!day.notes.length && <p className={muted}>{strings.home.noNotes}</p>}
        <ul className="flex flex-col divide-y">
          {day.notes.map((note) => (
            <li key={note.id} className="flex gap-2 py-2 text-sm">
              <time className="shrink-0 text-muted-foreground" dateTime={note.created_at}>
                {noteTime.format(new Date(note.created_at))}
              </time>
              <span className="min-w-0">{note.text}</span>
            </li>
          ))}
        </ul>
      </Section>
      <Section title={strings.home.soFar}>
        <ul className="grid grid-cols-4 gap-2 text-center text-xs">
          {rings.map((ring) => (
            <li key={ring.label} className="flex flex-col items-center gap-1">
              <Ring value={ring.value} max={ring.max} className="size-11" />
              <span className="font-semibold">{ring.text}</span>
              <span className="text-muted-foreground">{ring.label}</span>
            </li>
          ))}
        </ul>
      </Section>
      <Section title={strings.home.tomorrow}>
        {!day.tomorrow.length && <p className={muted}>{strings.home.noTomorrow}</p>}
        <ul className="flex flex-col gap-2">
          {day.tomorrow.map((b) => (
            <li key={b.id} className="flex gap-3 text-sm">
              <span className="text-muted-foreground">{b.start}</span>
              {b.title}
            </li>
          ))}
        </ul>
      </Section>
    </div>
  )
}

/** The note box; `children` sits beside it. */
export function NoteForm({ children }: { children: ReactNode }) {
  const { run, pending } = useTool()
  const [text, setText] = useState('')

  async function submit(event: FormEvent) {
    event.preventDefault()
    const value = text.trim()
    if (value && (await run('note.add', { text: value }))) setText('')
  }

  return (
    <form onSubmit={submit} className="flex items-center gap-2">
      <Input
        placeholder={strings.home.jot}
        aria-label={strings.home.jot}
        value={text}
        onChange={(event) => setText(event.target.value)}
        maxLength={500}
        disabled={pending}
      />
      <Button
        type="submit"
        size="icon"
        aria-label={strings.home.add}
        disabled={pending || !text.trim()}
      >
        <ArrowUp />
      </Button>
      {children}
    </form>
  )
}
