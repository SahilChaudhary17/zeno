import { useState } from 'react'
import { CheckList } from '@/shared/components/check-list'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Card } from '@/shared/components/ui/card'
import { useTool } from '@/shared/hooks/use-tool'
import { daysBetween, formatDate, relativeDay } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { GoalsPage } from '@/shared/types/planner'

interface TripsProps {
  data: GoalsPage
  locale: string
}

const t = strings.goals
const c = strings.calendar

/** Trips as postcards: the back holds the packing list. */
export function Trips({ data, locale }: TripsProps) {
  const { run, pending } = useTool()
  const [flipped, setFlipped] = useState<number[]>([])
  const toggle = (id: number) =>
    setFlipped((ids) => (ids.includes(id) ? ids.filter((i) => i !== id) : [...ids, id]))

  return (
    <div className="flex flex-col gap-4">
      <ToolFormDialog
        trigger={<Button className="self-start">{t.addTrip}</Button>}
        title={t.addTrip}
        fields={[
          { name: 'title', label: c.what, type: 'text', required: true, maxLength: 80 },
          { name: 'date', label: c.date, type: 'date', required: true, initial: data.today },
        ]}
        build={(v) => ({
          tool: 'event.create',
          args: { title: v.title, date: v.date, kind: 'trip', category: 'trips' },
        })}
      />
      {data.trips.length === 0 && <EmptyHint text={t.noTrips} />}
      <div className="grid items-start gap-4 md:grid-cols-2">
        {data.trips.map((trip) => (
          <Card key={trip.id} className="gap-3 p-4">
            <div className="flex items-center gap-2">
              <h2 className="flex-1 font-semibold">{trip.title}</h2>
              <DeleteButton name={trip.title} tool="event.delete" args={{ event_ref: trip.id }} />
            </div>
            {flipped.includes(trip.id) ? (
              <CheckList
                target={{ list: 'packing', event_ref: trip.id }}
                items={trip.packing}
                addLabel={t.addPacking}
                empty={t.nothingPacked}
              />
            ) : (
              <div className="flex aspect-[5/3] flex-col items-center justify-center gap-1 rounded-lg bg-gradient-to-br from-highlight/40 to-primary/25 text-foreground">
                {trip.date >= data.today ? (
                  <span className="text-4xl font-bold">{daysBetween(data.today, trip.date)}</span>
                ) : (
                  <span className="text-lg font-semibold">
                    {t.tripOver(relativeDay(data.today, trip.date, locale))}
                  </span>
                )}
                {trip.date >= data.today && (
                  <span className="text-sm">{relativeDay(data.today, trip.date, locale)}</span>
                )}
                <span className="text-sm">
                  {formatDate(trip.date, locale, { day: 'numeric', month: 'long' })}
                </span>
              </div>
            )}
            <div className="flex flex-wrap gap-2">
              <Button
                variant="outline"
                size="sm"
                aria-pressed={flipped.includes(trip.id)}
                onClick={() => toggle(trip.id)}
              >
                {flipped.includes(trip.id) ? t.back : t.flip}
              </Button>
              {trip.date <= data.today && (
                <Button
                  size="sm"
                  disabled={pending}
                  onClick={() => void run('trip.complete', { event_ref: trip.id })}
                >
                  {t.completeTrip}
                </Button>
              )}
            </div>
          </Card>
        ))}
      </div>
      {data.completed_trips.length > 0 && (
        <section aria-label={t.completedTrips} className="flex flex-col gap-2">
          <h2 className="text-sm font-medium text-muted-foreground">{t.completedTrips}</h2>
          <ul className="flex flex-col divide-y rounded-xl border bg-card">
            {data.completed_trips.map((trip) => (
              <li key={trip.id} className="flex items-center gap-3 px-4 py-2 text-sm">
                <span className="flex-1 font-medium">{trip.title}</span>
                <span className="text-muted-foreground">
                  {t.completedOn(
                    formatDate(trip.completed_on!, locale, { day: 'numeric', month: 'long' }),
                  )}
                </span>
                <Button
                  variant="outline"
                  size="sm"
                  disabled={pending}
                  onClick={() => void run('trip.reopen', { event_ref: trip.id })}
                >
                  {t.reopen}
                </Button>
                <DeleteButton name={trip.title} tool="event.delete" args={{ event_ref: trip.id }} />
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
