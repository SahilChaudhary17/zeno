import type { CountryChoice } from '@/shared/hooks/use-country-choice'
import { Field, FieldDescription, FieldError, FieldLabel } from '@/shared/components/ui/field'
import { NativeSelect, NativeSelectOption } from '@/shared/components/ui/native-select'
import { strings } from '@/shared/lib/strings'

/** Country, which also sets the currency. */
export function CountryField({ choice }: { choice: CountryChoice }) {
  const { countries, error, country, currency, choose } = choice
  return (
    <Field>
      <FieldLabel htmlFor="country">{strings.fields.country}</FieldLabel>
      <NativeSelect
        id="country"
        name="country"
        className="w-full"
        autoComplete="country"
        value={country}
        onChange={(event) => choose(event.target.value)}
        required
      >
        <NativeSelectOption value="" disabled>
          {strings.signup.countryPlaceholder}
        </NativeSelectOption>
        {countries.map((c) => (
          <NativeSelectOption key={c.code} value={c.code}>
            {c.name}
          </NativeSelectOption>
        ))}
      </NativeSelect>
      {error ? (
        <FieldError>{error}</FieldError>
      ) : (
        <FieldDescription>
          {currency ? strings.signup.currencyHint(currency) : strings.signup.currencyHintEmpty}
        </FieldDescription>
      )}
    </Field>
  )
}
