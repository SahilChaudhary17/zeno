import { Salad } from 'lucide-react'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { HealthPage } from '@/shared/types/planner'

interface PlateProps {
  data: HealthPage
}

const t = strings.health

export function Plate({ data }: PlateProps) {
  const { run, pending } = useTool()
  return (
    <SectionCard title={t.plate} icon={Salad} description={t.plateHint}>
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-5">
        {Object.entries(t.groups).map(([group, label]) => (
          <Button
            key={group}
            variant="outline"
            className="h-auto flex-col py-3"
            disabled={pending}
            onClick={() => void run('food.add', { group, date: data.today })}
          >
            <span className="text-xl font-semibold tabular-nums">{data.food[group] ?? 0}</span>
            <span className="text-xs">{label}</span>
          </Button>
        ))}
      </div>
    </SectionCard>
  )
}
