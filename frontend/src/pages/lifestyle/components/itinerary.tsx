import { ArrowDown, ArrowUp, MapPinned, Route } from 'lucide-react'
import { useState, type MouseEvent } from 'react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Input } from '@/shared/components/ui/input'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { useTool } from '@/shared/hooks/use-tool'
import { formatDuration } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { Trip, TripStop } from '@/shared/types/planner'

interface ItineraryProps {
  trip: Trip
}

const t = strings.travel
const SIZE = 1000 // map units are hundredths of a km
// Minutes per km, and the wait before setting off.
const SPEED = { walk: [13, 0], transit: [4, 8], taxi: [2.5, 5] }

/** Distance is the straight line × 1.25; time adds the mode's wait. */
function leg(from: TripStop, to: TripStop) {
  const km = (Math.hypot(from.x - to.x, from.y - to.y) * 1.25) / 100
  const [perKm, wait] = SPEED[to.mode]
  return { km, minutes: Math.round(km * perKm + wait) }
}

export function Itinerary({ trip }: ItineraryProps) {
  const { run, pending } = useTool()
  const [day, setDay] = useState(1)
  const [name, setName] = useState('')
  const [mode, setMode] = useState<TripStop['mode']>('walk')
  const [spot, setSpot] = useState({ x: 500, y: 500 })
  const stops = trip.stops.filter((s) => s.day_no === day)
  const lastDay = Math.max(1, ...trip.stops.map((s) => s.day_no))
  const legs = stops.slice(1).map((s, i) => leg(stops[i], s))
  const km = legs.reduce((sum, l) => sum + l.km, 0)
  const minutes =
    legs.reduce((sum, l) => sum + l.minutes, 0) + stops.reduce((sum, s) => sum + s.stay_minutes, 0)
  const saving = trip.routes[day]?.save_km ?? 0

  const place = (event: MouseEvent<SVGSVGElement>) => {
    const box = event.currentTarget.getBoundingClientRect()
    const at = (offset: number, size: number) =>
      Math.round(Math.min(Math.max(offset / size, 0), 1) * SIZE)
    setSpot({
      x: at(event.clientX - box.left, box.width),
      y: at(event.clientY - box.top, box.height),
    })
  }

  return (
    <SectionCard title={trip.title} icon={MapPinned} description={t.map}>
      <div className="flex flex-wrap gap-1">
        {Array.from({ length: Math.min(lastDay + 1, 14) }, (_, i) => i + 1).map((n) => (
          <Button
            key={n}
            size="sm"
            variant={n === day ? 'default' : 'outline'}
            onClick={() => setDay(n)}
          >
            {t.day(n)}
          </Button>
        ))}
      </div>
      <svg
        viewBox={`0 0 ${SIZE} ${SIZE}`}
        role="img"
        aria-label={t.map}
        onClick={place}
        className="aspect-square w-full cursor-crosshair rounded-lg border bg-emerald-500/10"
      >
        {Array.from({ length: 9 }, (_, i) => (i + 1) * 100).map((v) => (
          <path key={v} d={`M${v} 0V${SIZE}M0 ${v}H${SIZE}`} className="stroke-border" />
        ))}
        <polyline
          points={stops.map((s) => `${s.x},${s.y}`).join(' ')}
          fill="none"
          strokeWidth="6"
          strokeDasharray="14 10"
          className="stroke-primary"
        />
        {stops.map((s, i) => (
          <g key={s.id}>
            <circle cx={s.x} cy={s.y} r="26" className="fill-primary" />
            <text
              x={s.x}
              y={s.y + 10}
              textAnchor="middle"
              fontSize="28"
              className="fill-primary-foreground"
            >
              {i + 1}
            </text>
          </g>
        ))}
        <circle
          cx={spot.x}
          cy={spot.y}
          r="18"
          fill="none"
          strokeWidth="6"
          className="stroke-destructive"
        />
      </svg>
      <form
        className="flex flex-wrap gap-2"
        onSubmit={async (e) => {
          e.preventDefault()
          const args = { event_ref: trip.id, day_no: day, name, mode, ...spot }
          if (await run('stop.add', args)) setName('')
        }}
      >
        <Input
          aria-label={t.stop}
          placeholder={t.stop}
          maxLength={80}
          className="min-w-32 flex-1"
          value={name}
          onChange={(e) => setName(e.target.value)}
        />
        <NativeSelect
          aria-label={t.mode}
          value={mode}
          onChange={(e) => setMode(e.target.value as TripStop['mode'])}
        >
          {Object.entries(t.modes).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </NativeSelect>
        <Button type="submit" disabled={pending || !name.trim()}>
          {t.addStop}
        </Button>
      </form>
      {stops.length === 0 && <EmptyHint text={t.noStops} />}
      <ol className="flex flex-col gap-1 text-sm">
        {stops.map((s, i) => (
          <li key={s.id} className="rounded-lg border p-2">
            {i > 0 && (
              <p className="text-xs text-muted-foreground">
                {t.modes[s.mode]}: {t.leg(legs[i - 1].km.toFixed(1), legs[i - 1].minutes)}
              </p>
            )}
            <div className="flex flex-wrap items-center gap-1">
              <span className="min-w-0 flex-1 font-medium">
                {i + 1}. {s.name}
              </span>
              <NativeSelect
                aria-label={`${t.stay}: ${s.name}`}
                className="h-8 text-xs"
                value={s.stay_minutes}
                onChange={(e) =>
                  void run('stop.update', { stop_ref: s.id, stay_minutes: Number(e.target.value) })
                }
              >
                {[...new Set([30, 60, 90, 120, 180, 240, s.stay_minutes])]
                  .sort((a, b) => a - b)
                  .map((m) => (
                    <option key={m} value={m}>
                      {formatDuration(m)}
                    </option>
                  ))}
              </NativeSelect>
              <Button
                size="icon-sm"
                variant="ghost"
                aria-label={strings.goals.up(s.name)}
                disabled={pending || i === 0}
                onClick={() => void run('stop.update', { stop_ref: s.id, direction: 'up' }, true)}
              >
                <ArrowUp />
              </Button>
              <Button
                size="icon-sm"
                variant="ghost"
                aria-label={strings.goals.down(s.name)}
                disabled={pending || i === stops.length - 1}
                onClick={() => void run('stop.update', { stop_ref: s.id, direction: 'down' }, true)}
              >
                <ArrowDown />
              </Button>
              <DeleteButton name={s.name} tool="stop.delete" args={{ stop_ref: s.id }} />
            </div>
          </li>
        ))}
      </ol>
      {stops.length > 0 && (
        <p className="text-sm font-medium">{t.total(km.toFixed(1), formatDuration(minutes))}</p>
      )}
      {saving >= 0.1 && (
        <Button
          variant="secondary"
          className="self-start"
          disabled={pending}
          onClick={() => void run('stop.optimize', { event_ref: trip.id, day_no: day })}
        >
          <Route />
          {t.shorten(saving.toFixed(1))}
        </Button>
      )}
    </SectionCard>
  )
}
