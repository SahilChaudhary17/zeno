import type { Answers } from '@/pages/onboarding/types/onboarding'
import { Field, FieldDescription, FieldLabel } from '@/shared/components/ui/field'
import { Input } from '@/shared/components/ui/input'
import { NativeSelect, NativeSelectOption } from '@/shared/components/ui/native-select'
import { strings } from '@/shared/lib/strings'

interface ProfileFieldsProps {
  answers: Answers
  currency: string
}

export function ProfileFields({ answers, currency }: ProfileFieldsProps) {
  const zones = Intl.supportedValuesOf('timeZone')
  const current = answers.timezone
  const options = current && !zones.includes(current) ? [current, ...zones] : zones

  return (
    <>
      <Field>
        <FieldLabel htmlFor="name">{strings.fields.name}</FieldLabel>
        <Input id="name" name="name" defaultValue={answers.display_name} maxLength={80} required />
      </Field>
      <Field>
        <FieldLabel htmlFor="timezone">{strings.onboarding.timezone}</FieldLabel>
        <NativeSelect id="timezone" name="timezone" className="w-full" defaultValue={current}>
          {options.map((zone) => (
            <NativeSelectOption key={zone} value={zone}>
              {zone.replaceAll('_', ' ')}
            </NativeSelectOption>
          ))}
        </NativeSelect>
        <FieldDescription>{strings.onboarding.currency(currency)}</FieldDescription>
      </Field>
    </>
  )
}
