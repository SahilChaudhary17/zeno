import type { Answers } from '@/pages/onboarding/types/onboarding'
import { Field, FieldLabel } from '@/shared/components/ui/field'
import { Input } from '@/shared/components/ui/input'
import { strings } from '@/shared/lib/strings'

interface TimesFieldsProps {
  answers: Answers
}

export function TimesFields({ answers }: TimesFieldsProps) {
  return (
    <>
      <Field>
        <FieldLabel htmlFor="close">{strings.onboarding.closeDay}</FieldLabel>
        <Input
          id="close"
          name="close"
          type="time"
          defaultValue={answers.close_day_time ?? '21:00'}
          required
        />
      </Field>
      <div className="grid grid-cols-2 gap-3">
        <Field>
          <FieldLabel htmlFor="quiet-start">{strings.onboarding.quietStart}</FieldLabel>
          <Input
            id="quiet-start"
            name="quiet-start"
            type="time"
            defaultValue={answers.quiet_start ?? '22:00'}
            required
          />
        </Field>
        <Field>
          <FieldLabel htmlFor="quiet-end">{strings.onboarding.quietEnd}</FieldLabel>
          <Input
            id="quiet-end"
            name="quiet-end"
            type="time"
            defaultValue={answers.quiet_end ?? '07:00'}
            required
          />
        </Field>
      </div>
    </>
  )
}
