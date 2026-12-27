import { useState } from 'react'
import { CheckList } from '@/shared/components/check-list'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Card } from '@/shared/components/ui/card'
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
                <span className="text-4xl font-bold">{daysBetween(data.today, trip.date)}</span>
                <span className="text-sm">{relativeDay(data.today, trip.date, locale)}</span>
                <span className="text-sm">
                  {formatDate(trip.date, locale, { day: 'numeric', month: 'long' })}
                </span>
              </div>
            )}
            <Button
              variant="outline"
              size="sm"
              className="self-start"
              aria-pressed={flipped.includes(trip.id)}
              onClick={() => toggle(trip.id)}
            >
              {flipped.includes(trip.id) ? t.back : t.flip}
            </Button>
          </Card>
        ))}
      </div>
    </div>
  )
}
