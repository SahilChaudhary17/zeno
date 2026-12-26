import { Languages, Luggage, Ticket, Wallet } from 'lucide-react'
import { useState } from 'react'
import { Itinerary } from '@/pages/lifestyle/components/itinerary'
import { CheckList } from '@/shared/components/check-list'
import { EmptyHint } from '@/shared/components/empty-hint'
import { FlipCards } from '@/shared/components/flip-cards'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { formatDate, formatMoney } from '@/shared/lib/format'
import { toMinor } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { LifestylePage } from '@/shared/types/planner'

interface TravelProps {
  data: LifestylePage
  locale: string
}

const t = strings.travel
const c = strings.calendar
const LANGUAGES = ['en-US', 'fr-FR', 'es-ES', 'it-IT', 'pt-PT', 'de-DE', 'ja-JP', 'hi-IN']

export function Travel({ data, locale }: TravelProps) {
  const [tripId, setTripId] = useState<number | null>(null)
  const [speak, setSpeak] = useState('pt-PT')
  const trip = data.trips.find((x) => x.id === tripId) ?? data.trips[0]

  return (
    <div className="flex flex-col gap-4">
      <div className="flex flex-wrap items-center gap-2">
        {data.trips.map((x) => (
          <Button
            key={x.id}
            variant={x.id === trip?.id ? 'default' : 'outline'}
            onClick={() => setTripId(x.id)}
          >
            {x.title} · {formatDate(x.date, locale, { day: 'numeric', month: 'short' })}
          </Button>
        ))}
        <ToolFormDialog
          trigger={<Button variant="secondary">{t.addTrip}</Button>}
          title={t.addTrip}
          fields={[
            { name: 'title', label: t.trip, type: 'text', required: true, maxLength: 80 },
            { name: 'date', label: c.date, type: 'date', required: true, initial: data.today },
          ]}
          build={(v) => ({
            tool: 'event.create',
            args: { title: v.title, date: v.date, kind: 'trip', category: 'trips' },
          })}
        />
      </div>
      {!trip && <EmptyHint text={t.noTrips} />}
      <div className="grid items-start gap-4 lg:grid-cols-2">
        {trip && (
          <>
            <Itinerary key={trip.id} trip={trip} />
            <div className="flex flex-col gap-4">
              <SectionCard
                title={t.budget}
                icon={Wallet}
                description={
                  trip.budget_minor
                    ? t.budgetOf(formatMoney(trip.budget_minor, data.currency, locale))
                    : undefined
                }
                action={
                  <ToolFormDialog
                    trigger={<Button size="sm">{t.setBudget}</Button>}
                    title={t.budget}
                    fields={[
                      { name: 'amount', label: t.budget, type: 'number', step: 0.01, min: 0 },
                    ]}
                    build={(v) => ({
                      tool: 'trip.set_budget',
                      args: {
                        event_ref: trip.id,
                        amount_minor: toMinor(String(v.amount), data.currency),
                      },
                    })}
                  />
                }
              >
                <span className="sr-only">{t.budget}</span>
              </SectionCard>
              <SectionCard title={t.bookings} icon={Ticket}>
                <CheckList
                  target={{ list: 'booking', event_ref: trip.id }}
                  items={trip.bookings}
                  addLabel={t.addBooking}
                  empty={t.noBookings}
                />
              </SectionCard>
              <SectionCard title={t.packing} icon={Luggage}>
                <CheckList
                  target={{ list: 'packing', event_ref: trip.id }}
                  items={trip.packing}
                  addLabel={strings.goals.addPacking}
                  empty={strings.goals.nothingPacked}
                />
              </SectionCard>
            </div>
          </>
        )}
        <SectionCard
          title={t.phrases}
          icon={Languages}
          action={
            <NativeSelect
              aria-label={t.language}
              value={speak}
              onChange={(e) => setSpeak(e.target.value)}
            >
              {LANGUAGES.map((code) => (
                <option key={code} value={code}>
                  {new Intl.DisplayNames([locale], { type: 'language' }).of(code)}
                </option>
              ))}
            </NativeSelect>
          }
        >
          <FlipCards cards={data.phrases} target={{ deck: 'phrase' }} speak={speak} />
        </SectionCard>
      </div>
    </div>
  )
}
