import { CalendarRange, ClipboardList, Shovel, Sprout } from 'lucide-react'
import { EmptyHint } from '@/shared/components/empty-hint'
import { SectionCard } from '@/shared/components/section-card'
import { ToolFormDialog } from '@/shared/components/tool-form-dialog'
import { Button } from '@/shared/components/ui/button'
import { Progress } from '@/shared/components/ui/progress'
import { useTool } from '@/shared/hooks/use-tool'
import { daysBetween, formatDate } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { LifestylePage, Plant } from '@/shared/types/planner'

interface GardenProps {
  data: LifestylePage
  locale: string
}

const t = strings.garden
// Watering interval and days to harvest: typical figures, sowing months 1-12.
const CROPS: Record<string, { every: number; harvest: number; sow: number[] }> = {
  Tomatoes: { every: 2, harvest: 80, sow: [3, 4] },
  Lettuce: { every: 1, harvest: 45, sow: [3, 4, 5, 6, 7, 8] },
  Carrots: { every: 3, harvest: 75, sow: [4, 5, 6, 7] },
  Radish: { every: 2, harvest: 30, sow: [3, 4, 5, 6, 7, 8, 9] },
  Beans: { every: 2, harvest: 60, sow: [5, 6, 7] },
  Spinach: { every: 2, harvest: 45, sow: [3, 4, 8, 9] },
  Courgette: { every: 2, harvest: 55, sow: [4, 5, 6] },
  Garlic: { every: 7, harvest: 240, sow: [10, 11, 12] },
}

export function Garden({ data, locale }: GardenProps) {
  const { run, pending } = useTool()
  const month = Number(data.today.slice(5, 7))
  const daysLeft = (bed: Plant) =>
    (bed.harvest_days ?? 0) - daysBetween(bed.planted_on ?? data.today, data.today)
  const jobs = data.beds.flatMap((bed) => [
    ...(bed.thirsty ? [t.waterJob(bed.name)] : []),
    ...(daysLeft(bed) <= 0 ? [t.pickJob(bed.name)] : []),
  ])

  return (
    <div className="grid items-start gap-4 lg:grid-cols-[2fr_1fr]">
      <SectionCard title={t.beds} icon={Sprout}>
        <div className="grid grid-cols-2 gap-2 md:grid-cols-4">
          {Array.from({ length: 8 }, (_, i) => i + 1).map((number) => {
            const bed = data.beds.find((b) => b.bed_no === number)
            if (!bed) {
              return (
                <ToolFormDialog
                  key={number}
                  trigger={
                    <Button variant="outline" className="h-full min-h-32 flex-col border-dashed">
                      <span className="text-xs">{t.empty(number)}</span>
                      {t.plantHere}
                    </Button>
                  }
                  title={t.empty(number)}
                  fields={[
                    {
                      name: 'crop',
                      label: t.crop,
                      type: 'select',
                      initial: 'Lettuce',
                      options: Object.entries(t.crops).map(([value, label]) => ({ value, label })),
                    },
                  ]}
                  build={(v) => {
                    const crop = CROPS[String(v.crop)]
                    return {
                      tool: 'plant.add',
                      args: {
                        kind: 'bed',
                        bed_no: number,
                        name: v.crop,
                        every_days: crop.every,
                        harvest_days: crop.harvest,
                      },
                    }
                  }}
                />
              )
            }
            const ready = daysLeft(bed) <= 0
            return (
              <article key={number} className="flex flex-col gap-1 rounded-lg border p-2 text-sm">
                <h3 className="font-medium">{bed.name}</h3>
                <Progress value={bed.growth ?? 0} />
                <p className="text-xs text-muted-foreground">
                  {ready ? t.ready : t.growth(bed.growth ?? 0)}
                </p>
                {bed.planted_on && (
                  <p className="text-xs text-muted-foreground">
                    {t.planted(
                      formatDate(bed.planted_on, locale, { day: 'numeric', month: 'short' }),
                    )}
                  </p>
                )}
                <div className="flex gap-1">
                  <Button
                    size="sm"
                    variant={bed.thirsty ? 'default' : 'outline'}
                    disabled={pending || bed.days_since === 0}
                    onClick={() => void run('plant.water', { plant_ref: bed.id })}
                  >
                    {t.water}
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    disabled={pending}
                    onClick={() => void run('plant.delete', { plant_ref: bed.id })}
                  >
                    {ready ? t.pick : t.clear}
                  </Button>
                </div>
              </article>
            )
          })}
        </div>
      </SectionCard>
      <div className="flex flex-col gap-4">
        <SectionCard title={t.jobs} icon={ClipboardList}>
          {jobs.length === 0 && <EmptyHint text={t.noJobs} />}
          {jobs.map((job) => (
            <div key={job} className="flex items-center gap-2 text-sm">
              <span className="flex-1">{job}</span>
              <Button
                size="sm"
                variant="outline"
                disabled={pending}
                onClick={() => void run('task.create', { title: job, category: 'home' })}
              >
                {t.putOnDay}
              </Button>
            </div>
          ))}
        </SectionCard>
        <SectionCard title={t.harvest} icon={Shovel}>
          <ol className="flex flex-col gap-1 text-sm">
            {[...data.beds]
              .sort((a, b) => daysLeft(a) - daysLeft(b))
              .map((bed) => (
                <li key={bed.id} className="flex justify-between">
                  <span>{bed.name}</span>
                  <span className="text-muted-foreground">{t.inDays(daysLeft(bed))}</span>
                </li>
              ))}
          </ol>
        </SectionCard>
        <SectionCard title={t.calendar} icon={CalendarRange}>
          <p className="text-sm">
            {Object.entries(CROPS)
              .filter(([, crop]) => crop.sow.includes(month))
              .map(([name]) => name)
              .join(', ') || t.noJobs}
          </p>
        </SectionCard>
      </div>
    </div>
  )
}
