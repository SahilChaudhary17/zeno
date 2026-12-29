import { CalendarClock, ClockArrowDown, Plus, Trash2, Users } from 'lucide-react'
import { useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import type { HomeData } from '@/pages/home/types/home'
import { FromGoogle } from '@/shared/components/google/from-google'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { useDaySnapshot } from '@/shared/hooks/use-day-snapshot'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays, formatDate, formatDuration, mondayOf, toMinutes } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import { cn } from '@/shared/lib/utils'
import type { Block, Meeting } from '@/shared/types/api'

const FIRST_HOUR = 6
const HOUR_HEIGHT = 44 // px
const WAKING = 16 * 60 // 06:00 to 22:00
const KIND: Record<Block['kind'], string> = {
  focus: 'border-chart-1 bg-chart-1/10',
  habit: 'border-chart-3 bg-chart-3/15',
  free: 'border-chart-2 bg-chart-2/15',
  event: 'border-chart-4 bg-chart-4/10',
}

/** A block or a meeting, as one row of the timeline. */
type Item = {
  key: string
  id: number
  title: string
  start: string
  end: string
  kind: Block['kind']
  meeting: boolean
  google: boolean
}
type Placed = Item & { lane: number; lanes: number }

const LABEL_WIDTH = '3.5rem'

const fromBlock = (b: Block): Item => ({
  ...b,
  key: `block-${b.id}`,
  meeting: false,
  google: false,
})
const fromMeeting = (m: Meeting): Item => ({
  key: `meeting-${m.id}`,
  id: m.id,
  title: m.title,
  start: m.start,
  end: m.end,
  kind: 'event',
  meeting: true,
  google: m.source === 'google',
})

/** Minutes inside [from, to) that at least one item covers: time two items share counts once. */
function overlap(items: Item[], from: number, to: number) {
  const ranges = items
    .map((i) => [Math.max(from, toMinutes(i.start)), Math.min(to, toMinutes(i.end))])
    .filter(([a, b]) => b > a)
    .sort((x, y) => x[0] - y[0])
  let total = 0
  let reached = from
  for (const [a, b] of ranges) {
    if (b > reached) total += b - Math.max(a, reached)
    reached = Math.max(reached, b)
  }
  return total
}

/** Side-by-side lanes for items whose times overlap, so none hides another. */
function place(items: Item[]): Placed[] {
  const sorted = [...items].sort(
    (a, b) => toMinutes(a.start) - toMinutes(b.start) || toMinutes(a.end) - toMinutes(b.end),
  )
  const placed: Placed[] = []
  let group: Placed[] = []
  let laneEnds: number[] = []
  let groupEnd = -1
  const close = () => group.forEach((p) => (p.lanes = laneEnds.length))
  for (const item of sorted) {
    const start = toMinutes(item.start)
    const end = Math.max(toMinutes(item.end), start + 1)
    if (start >= groupEnd) {
      close()
      group = []
      laneEnds = []
    }
    let lane = laneEnds.findIndex((e) => e <= start)
    if (lane === -1) lane = laneEnds.push(end) - 1
    else laneEnds[lane] = end
    const row = { ...item, lane, lanes: 1 }
    group.push(row)
    placed.push(row)
    groupEnd = Math.max(groupEnd, end)
  }
  close()
  return placed
}

function nowHhmm(minutes: number): string {
  const clamped = Math.min(Math.max(minutes, 0), 23 * 60 + 59)
  return `${String(Math.floor(clamped / 60)).padStart(2, '0')}:${String(clamped % 60).padStart(2, '0')}`
}

export function Timeline({ day, user, now }: HomeData) {
  const { run, pending } = useTool()
  const [picked, setPicked] = useState<string | null>(null)
  const selected = picked ?? day.date
  const other = useDaySnapshot(selected)
  const shown = selected === day.date ? day : other.day?.date === selected ? other.day : null
  const blocks = shown?.blocks ?? []
  const meetings = shown?.meetings ?? []
  const items = [...blocks.map(fromBlock), ...meetings.map(fromMeeting)]
  const isToday = selected === day.date

  const first = Math.min(FIRST_HOUR, ...items.map((i) => Math.floor(toMinutes(i.start) / 60)))
  const hours = Array.from({ length: 24 - first }, (_, i) => first + i)
  const y = (minutes: number) => ((minutes - first * 60) / 60) * HOUR_HEIGHT
  const planned = overlap(items, 0, 24 * 60)
  const passed = selected < day.date ? 24 * 60 : isToday ? now : 0
  const week = Array.from({ length: 7 }, (_, i) => addDays(mondayOf(day.date), i))
  const stats = [
    [strings.home.planned, formatDuration(planned)],
    [strings.home.freeTime, formatDuration(WAKING - overlap(items, 6 * 60, 22 * 60))],
    [strings.home.doneSoFar, formatDuration(overlap(items, 0, passed))],
    [strings.home.blocksLeft, String(items.filter((i) => toMinutes(i.end) > passed).length)],
  ]

  return (
    <SectionCard
      title={strings.home.yourDay}
      description={strings.home.blocksSummary(
        blocks.length,
        formatDuration(planned),
        meetings.length,
      )}
      icon={CalendarClock}
      action={
        <div className="flex items-center gap-1.5">
          {isToday && blocks.length > 0 && (
            <ToolFormDialog
              title={strings.forms.runningLate}
              trigger={
                <Button size="sm" variant="ghost">
                  <ClockArrowDown className="size-4" />
                  <span className="hidden sm:inline">{strings.forms.runningLate}</span>
                </Button>
              }
              fields={[
                {
                  name: 'minutes',
                  label: strings.forms.lateBy,
                  type: 'number',
                  initial: '30',
                  min: 5,
                  max: 180,
                  required: true,
                },
              ]}
              build={(v) => ({
                tool: 'block.shift',
                args: {
                  date: selected,
                  minutes: Number(v.minutes),
                  from_time: nowHhmm(now),
                },
              })}
            />
          )}
          <ToolFormDialog
            title={strings.forms.addBlock}
            trigger={
              <Button size="sm" variant="outline">
                <Plus />
                {strings.home.add}
              </Button>
            }
            fields={[
              {
                name: 'title',
                label: strings.forms.blockTitle,
                type: 'text',
                maxLength: 80,
                required: true,
              },
              {
                name: 'start',
                label: strings.forms.start,
                type: 'time',
                initial: '10:00',
                required: true,
              },
              {
                name: 'end',
                label: strings.forms.end,
                type: 'time',
                initial: '11:00',
                required: true,
              },
              {
                name: 'kind',
                label: strings.forms.kind,
                type: 'select',
                initial: 'focus',
                options: Object.entries(strings.forms.blockKinds).map(([value, label]) => ({
                  value,
                  label,
                })),
              },
            ]}
            build={(v) => ({
              tool: 'block.create',
              args: {
                title: String(v.title),
                date: selected,
                start: String(v.start),
                end: String(v.end),
                kind: String(v.kind),
              },
            })}
          />
        </div>
      }
    >
      <div className="grid grid-cols-7 gap-1">
        {week.map((date) => (
          <Button
            key={date}
            variant={date === selected ? 'default' : date === day.date ? 'secondary' : 'ghost'}
            className="h-auto flex-col gap-0 px-1 py-1.5"
            aria-pressed={date === selected}
            onClick={() => setPicked(date === day.date ? null : date)}
          >
            <span className="text-xs">{formatDate(date, user.locale, { weekday: 'short' })}</span>
            <span>{formatDate(date, user.locale, { day: 'numeric' })}</span>
          </Button>
        ))}
      </div>
      {other.error && !isToday && (
        <p role="alert" className="text-sm text-destructive">
          {other.error}
        </p>
      )}
      <div className="max-h-96 overflow-y-auto">
        <div className="relative" style={{ height: hours.length * HOUR_HEIGHT }}>
          {hours.map((hour) => (
            <div
              key={hour}
              className="absolute inset-x-0 border-t text-xs text-muted-foreground"
              style={{ top: y(hour * 60) }}
            >
              {String(hour).padStart(2, '0')}:00
            </div>
          ))}
          {place(items).map((b) => (
            <div
              key={b.key}
              className={cn(
                'group absolute flex items-start justify-between gap-1 overflow-hidden rounded-md border-l-4 px-2 py-0.5 text-sm',
                KIND[b.kind],
              )}
              style={{
                top: y(toMinutes(b.start)),
                height: Math.max(y(toMinutes(b.end)) - y(toMinutes(b.start)), 24),
                left: `calc(${LABEL_WIDTH} + (100% - ${LABEL_WIDTH}) * ${b.lane / b.lanes})`,
                width: `calc((100% - ${LABEL_WIDTH}) / ${b.lanes})`,
              }}
            >
              <div className="min-w-0 truncate">
                {b.google && <FromGoogle className="mr-1 align-[-2px]" />}
                {b.meeting && (
                  <Users
                    className="mr-1 inline size-3.5 align-[-2px]"
                    aria-label={strings.home.meeting}
                  />
                )}
                <span className="font-medium">{b.title}</span>{' '}
                <span className="text-xs text-muted-foreground">
                  {b.start}–{b.end}
                </span>
              </div>
              <Button
                variant="ghost"
                size="icon-sm"
                className="size-5 shrink-0 opacity-0 group-hover:opacity-100 focus:opacity-100"
                disabled={pending}
                aria-label={`${b.meeting ? strings.forms.deleteMeeting : strings.forms.deleteBlock}: ${b.title}`}
                onClick={() =>
                  void (b.meeting
                    ? run('event.delete', { event_ref: b.id })
                    : run('block.delete', { block_ref: b.id }))
                }
              >
                <Trash2 className="size-3" />
              </Button>
            </div>
          ))}
          {isToday && now >= first * 60 && (
            <div
              className="absolute right-0 left-12 h-0.5 bg-destructive"
              style={{ top: y(now) }}
            />
          )}
        </div>
      </div>
      <div>
        <h3 className="mb-1 text-xs font-semibold text-muted-foreground uppercase">
          {strings.home.busyHours}
        </h3>
        <div className="flex h-10 items-end gap-0.5">
          {hours.map((hour) => {
            const busy = overlap(items, hour * 60, (hour + 1) * 60)
            return (
              <span
                key={hour}
                title={`${String(hour).padStart(2, '0')}:00 · ${formatDuration(busy)}`}
                className={cn('flex-1 rounded-sm', busy ? 'bg-primary-ink' : 'bg-muted')}
                style={{ height: `${Math.max((Math.min(busy, 60) / 60) * 100, 8)}%` }}
              />
            )
          })}
        </div>
      </div>
      <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {stats.map(([label, value]) => (
          <div key={label} className="rounded-lg bg-muted p-2">
            <dt className="text-xs text-muted-foreground">{label}</dt>
            <dd className="font-semibold">{value}</dd>
          </div>
        ))}
      </dl>
    </SectionCard>
  )
}
