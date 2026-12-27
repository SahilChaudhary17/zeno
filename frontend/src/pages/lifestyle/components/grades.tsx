import { Calculator } from 'lucide-react'
import { useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { strings } from '@/shared/lib/strings'

const t = strings.student

/** Exam mark needed = (target - mark so far × (1 - weight)) / weight. */
export function Grades() {
  const [values, setValues] = useState({ sofar: '65', weight: '40', target: '70' })
  const sofar = Number(values.sofar)
  const weight = Number(values.weight) / 100
  const target = Number(values.target)
  const need = weight > 0 ? (target - sofar * (1 - weight)) / weight : NaN

  return (
    <SectionCard title={t.grades} icon={Calculator}>
      {(['sofar', 'weight', 'target'] as const).map((key) => (
        <div key={key} className="flex items-center gap-2">
          <Label htmlFor={`grade-${key}`} className="flex-1">
            {t[key]}
          </Label>
          <Input
            id={`grade-${key}`}
            type="number"
            min={0}
            max={100}
            className="w-24"
            value={values[key]}
            onChange={(e) => setValues({ ...values, [key]: e.target.value })}
          />
        </div>
      ))}
      <p role="status" className="font-medium">
        {Number.isNaN(need)
          ? '–'
          : need <= 0
            ? t.secured
            : need > 100
              ? t.impossible(need.toFixed(1))
              : t.need(need.toFixed(1))}
      </p>
    </SectionCard>
  )
}
