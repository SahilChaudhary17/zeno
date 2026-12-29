import { Checkbox } from '@/shared/components/ui/checkbox'
import { Field, FieldLabel } from '@/shared/components/ui/field'
import { strings } from '@/shared/lib/strings'

interface ConsentFieldsProps {
  acceptTerms: boolean
  onAcceptTerms: (value: boolean) => void
  ageConfirmed: boolean
  onAgeConfirmed: (value: boolean) => void
}

/** The Terms and age checkboxes every new account needs, however it signs up. */
export function ConsentFields({
  acceptTerms,
  onAcceptTerms,
  ageConfirmed,
  onAgeConfirmed,
}: ConsentFieldsProps) {
  return (
    <>
      <Field orientation="horizontal">
        <Checkbox
          id="terms"
          checked={acceptTerms}
          onCheckedChange={(checked) => onAcceptTerms(checked === true)}
        />
        <FieldLabel htmlFor="terms" className="font-normal">
          <span>
            {strings.signup.acceptPrefix}{' '}
            <a href="/legal/terms" target="_blank" rel="noreferrer" className="underline">
              {strings.legal.terms}
            </a>{' '}
            {strings.signup.acceptAnd}{' '}
            <a href="/legal/privacy" target="_blank" rel="noreferrer" className="underline">
              {strings.legal.privacy}
            </a>
            .
          </span>
        </FieldLabel>
      </Field>
      <Field orientation="horizontal">
        <Checkbox
          id="age"
          checked={ageConfirmed}
          onCheckedChange={(checked) => onAgeConfirmed(checked === true)}
        />
        <FieldLabel htmlFor="age" className="font-normal">
          {strings.signup.age}
        </FieldLabel>
      </Field>
    </>
  )
}
