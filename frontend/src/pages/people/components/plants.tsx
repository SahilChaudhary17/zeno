import { Sprout } from 'lucide-react'
import { DeleteButton } from '@/shared/components/delete-button'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Badge } from '@/shared/components/ui/badge'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { strings } from '@/shared/lib/strings'
import type { PeoplePage } from '@/shared/types/planner'

interface PlantsProps {
  data: PeoplePage
}

const t = strings.people

export function Plants({ data }: PlantsProps) {
  const { run, pending } = useTool()
  return (
    <SectionCard
      title={t.plants}
      icon={Sprout}
      action={
        <ToolFormDialog
          trigger={<Button size="sm">{t.addPlant}</Button>}
          title={t.addPlant}
          fields={[
            { name: 'name', label: t.plant, type: 'text', required: true, maxLength: 60 },
            { name: 'every', label: t.every, type: 'number', initial: '3', min: 1, max: 60 },
          ]}
          build={(v) => ({
            tool: 'plant.add',
            args: { name: v.name, every_days: Number(v.every) },
          })}
        />
      }
    >
      {data.plants.length === 0 && <EmptyHint text={t.noPlants} />}
      <ul className="flex flex-col gap-2">
        {data.plants.map((plant) => (
          <li key={plant.id} className="flex items-center gap-2 text-sm">
            <div className="min-w-0 flex-1">
              <p className="font-medium">{plant.name}</p>
              <p className="text-xs text-muted-foreground">{t.watered(plant.days_since)}</p>
            </div>
            {plant.thirsty && <Badge variant="destructive">{t.thirsty}</Badge>}
            <Button
              size="sm"
              variant="outline"
              disabled={pending || plant.days_since === 0}
              onClick={() => void run('plant.water', { plant_ref: plant.id })}
            >
              {t.water}
            </Button>
            <DeleteButton name={plant.name} tool="plant.delete" args={{ plant_ref: plant.id }} />
          </li>
        ))}
      </ul>
    </SectionCard>
  )
}
