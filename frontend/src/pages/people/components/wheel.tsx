import { Dices } from 'lucide-react'
import { useState } from 'react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { strings } from '@/shared/lib/strings'
import type { PeoplePage } from '@/shared/types/planner'

interface WheelProps {
  data: PeoplePage
}

const t = strings.people

/** A spin-to-choose wheel. It only picks; it records nothing. */
export function Wheel({ data }: WheelProps) {
  const [turn, setTurn] = useState(0)
  const [picked, setPicked] = useState<string | null>(null)
  const names = data.people.map((p) => p.name)
  const slice = 360 / Math.max(1, names.length)

  const spin = () => {
    const winner = Math.floor(Math.random() * names.length)
    // The pointer is at the top: bring the middle of the winner's slice there.
    const target = 360 - (winner * slice + slice / 2)
    setTurn((angle) => angle - (angle % 360) + 1440 + target)
    setPicked(names[winner])
  }
  const stops = names
    .map(
      (_, i) =>
        `color-mix(in oklab, var(--chart-${(i % 5) + 1}) 40%, var(--card)) ${i * slice}deg ${(i + 1) * slice}deg`,
    )
    .join(', ')

  return (
    <SectionCard title={t.wheel} icon={Dices}>
      {names.length === 0 ? (
        <EmptyHint text={t.needPeople} />
      ) : (
        <div className="flex flex-col items-center gap-3">
          <span aria-hidden="true">▼</span>
          <div
            aria-hidden="true"
            className="relative size-40 rounded-full border transition-transform duration-[2000ms] ease-out motion-reduce:transition-none"
            style={{ background: `conic-gradient(${stops})`, transform: `rotate(${turn}deg)` }}
          >
            {names.map((name, i) => (
              <span
                key={name + i}
                className="absolute inset-0 flex justify-center pt-3 text-xs font-medium text-foreground"
                style={{ transform: `rotate(${i * slice + slice / 2}deg)` }}
              >
                {name}
              </span>
            ))}
          </div>
          <Button onClick={spin}>{t.spin}</Button>
          <p role="status" className="text-lg font-semibold">
            {picked && t.picked(picked)}
          </p>
        </div>
      )}
    </SectionCard>
  )
}
