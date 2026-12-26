import { Flower, Flower2 } from 'lucide-react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { JournalPage } from '@/shared/types/planner'

interface GardenProps {
  data: JournalPage
  locale: string
}

const t = strings.journal
const COLORS = ['text-rose-500', 'text-amber-500', 'text-violet-500', 'text-sky-500']

/** Longer sessions grow bigger flowers. */
export function Garden({ data, locale }: GardenProps) {
  return (
    <SectionCard title={t.garden} icon={Flower2} description={t.gardenHint}>
      {data.flowers.length === 0 && <EmptyHint text={t.gardenEmpty} />}
      <ul className="flex flex-wrap items-end gap-1 rounded-lg bg-emerald-500/10 p-3">
        {data.flowers.map((f, i) => {
          const Icon = i % 2 ? Flower : Flower2
          const label = t.flower(
            formatDate(f.date, locale, { day: 'numeric', month: 'short' }),
            f.minutes,
          )
          const size = Math.min(16 + f.minutes / 4, 40)
          return (
            <li key={i} title={label} aria-label={label}>
              <Icon className={COLORS[i % COLORS.length]} style={{ width: size, height: size }} />
            </li>
          )
        })}
      </ul>
    </SectionCard>
  )
}
