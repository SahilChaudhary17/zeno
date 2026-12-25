import type { Answers } from '@/pages/onboarding/types/onboarding'
import { Field, FieldLabel } from '@/shared/components/ui/field'
import { Input } from '@/shared/components/ui/input'
import { minorDigits } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'

interface TargetsFieldsProps {
  answers: Answers
  currency: string
}

export function TargetsFields({ answers, currency }: TargetsFieldsProps) {
  const scale = 10 ** minorDigits(currency)
  const budget = answers.daily_budget_minor

  return (
    <>
      <div className="grid grid-cols-2 gap-3">
        <Field>
          <FieldLabel htmlFor="water">{strings.onboarding.water}</FieldLabel>
          <Input
            id="water"
            name="water"
            type="number"
            min={1}
            max={30}
            defaultValue={answers.water_glasses ?? 8}
            required
          />
        </Field>
        <Field>
          <FieldLabel htmlFor="steps">{strings.onboarding.steps}</FieldLabel>
          <Input
            id="steps"
            name="steps"
            type="number"
            min={0}
            max={100000}
            defaultValue={answers.steps ?? 8000}
            required
          />
        </Field>
      </div>
      <Field>
        <FieldLabel htmlFor="budget">{strings.onboarding.budget(currency)}</FieldLabel>
        <Input
          id="budget"
          name="budget"
          type="number"
          min={1 / scale}
          max={10_000_000 / scale}
          step={1 / scale}
          defaultValue={budget === undefined ? '' : budget / scale}
        />
      </Field>
      <div className="grid grid-cols-[1fr_6rem] items-end gap-3">
        <Field>
          <FieldLabel htmlFor="book">{strings.onboarding.bookTitle}</FieldLabel>
          <Input id="book" name="book" maxLength={120} defaultValue={answers.book?.title} />
        </Field>
        <Field>
          <FieldLabel htmlFor="pages">{strings.onboarding.bookPages}</FieldLabel>
          <Input
            id="pages"
            name="pages"
            type="number"
            min={1}
            max={5000}
            defaultValue={answers.book?.total_pages}
          />
        </Field>
      </div>
    </>
  )
}
