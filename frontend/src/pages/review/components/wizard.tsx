import { ClipboardCheck } from 'lucide-react'
import { useState } from 'react'
import { Goals } from '@/pages/review/components/goals'
import { Habits } from '@/pages/review/components/habits'
import { Numbers } from '@/pages/review/components/numbers'
import { Reflection } from '@/pages/review/components/reflection'
import { QuickAdd } from '@/shared/components/quick-add'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { useTool } from '@/shared/hooks/use-tool'
import { addDays } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { ReviewPage } from '@/shared/types/planner'

interface WizardProps {
  data: ReviewPage
  locale: string
}

const t = strings.review

export function Wizard({ data, locale }: WizardProps) {
  const { run, pending } = useTool()
  const existing = data.saved.find((r) => r.week_start === data.week_start)
  const [step, setStep] = useState(0)
  const [wentWell, setWentWell] = useState(existing?.went_well ?? '')
  const [change, setChange] = useState(existing?.change_next ?? '')
  const [highlights, setHighlights] = useState<string[]>(existing?.highlights_json ?? [])

  const save = async () => {
    const saved = await run('review.save', {
      week_start: data.week_start,
      went_well: wentWell || null,
      change_next: change || null,
      highlights,
    })
    if (saved) setStep(0)
  }

  return (
    <SectionCard title={t.steps[step]} icon={ClipboardCheck} description={t.step(step + 1)}>
      {step === 0 && <Numbers data={data} locale={locale} />}
      {step === 1 && <Habits data={data} locale={locale} />}
      {step === 2 && (
        <Reflection
          data={data}
          locale={locale}
          highlights={highlights}
          onHighlights={setHighlights}
          wentWell={wentWell}
          onWentWell={setWentWell}
          change={change}
          onChange={setChange}
        />
      )}
      {step === 3 && <Goals data={data} />}
      {step === 4 && (
        <div className="flex flex-col gap-2">
          <p className="text-sm text-muted-foreground">{t.nextHint}</p>
          <QuickAdd
            label={t.addTask}
            tool="task.create"
            args={(title) => ({ title, date: addDays(data.week_start, 7) })}
          />
        </div>
      )}
      <div className="flex gap-2">
        <Button variant="outline" disabled={step === 0} onClick={() => setStep(step - 1)}>
          {t.back}
        </Button>
        {step < 4 ? (
          <Button onClick={() => setStep(step + 1)}>{t.next}</Button>
        ) : (
          <Button disabled={pending} onClick={() => void save()}>
            {t.save}
          </Button>
        )}
      </div>
    </SectionCard>
  )
}
