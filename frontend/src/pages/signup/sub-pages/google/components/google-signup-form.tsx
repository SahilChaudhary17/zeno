import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ConsentFields } from '@/pages/signup/components/consent-fields'
import { CountryField } from '@/pages/signup/components/country-field'
import { useCountryChoice } from '@/pages/signup/hooks/use-country-choice'
import { GoogleStepStatus } from '@/shared/components/google/google-step-status'
import { Button } from '@/shared/components/ui/button'
import {
  Field,
  FieldDescription,
  FieldError,
  FieldGroup,
  FieldLabel,
} from '@/shared/components/ui/field'
import { Input } from '@/shared/components/ui/input'
import { useAuth } from '@/shared/hooks/use-auth'
import { useGooglePending } from '@/shared/hooks/use-google-pending'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

const t = strings.google.finish

/** What a new account needs that Google doesn't give: country, the Terms and age. */
export function GoogleSignupForm() {
  const { googleSignup } = useAuth()
  const state = useGooglePending('signup')
  const countryChoice = useCountryChoice()
  const [name, setName] = useState<string | null>(null)
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [ageConfirmed, setAgeConfirmed] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  if (state.status !== 'ready') return <GoogleStepStatus status={state.status} />
  const displayName = name ?? state.pending.name ?? ''

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!displayName.trim()) return setError(strings.errors.nameRequired)
    if (!acceptTerms || !ageConfirmed) return setError(strings.errors.mustAccept)
    setError(null)
    setPending(true)
    try {
      await googleSignup({
        display_name: displayName.trim(),
        country: countryChoice.country,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        accept_terms: acceptTerms,
        age_confirmed: ageConfirmed,
      })
    } catch (caught) {
      setError(errorMessage(caught))
      setPending(false)
    }
  }

  return (
    <form className="flex flex-col gap-6" onSubmit={handleSubmit}>
      <FieldGroup className="gap-5">
        <div className="flex flex-col items-center gap-1 text-center">
          <h1 className="text-2xl font-bold">{t.title}</h1>
          <p className="text-sm text-balance text-muted-foreground">
            {t.subtitle(state.pending.email)}
          </p>
        </div>
        <Field>
          <FieldLabel htmlFor="name">{strings.fields.name}</FieldLabel>
          <Input
            id="name"
            name="name"
            autoComplete="name"
            maxLength={80}
            required
            value={displayName}
            onChange={(event) => setName(event.target.value)}
          />
        </Field>
        <CountryField choice={countryChoice} />
        <ConsentFields
          acceptTerms={acceptTerms}
          onAcceptTerms={setAcceptTerms}
          ageConfirmed={ageConfirmed}
          onAgeConfirmed={setAgeConfirmed}
        />
        {error && <FieldError>{error}</FieldError>}
        <Field>
          <Button type="submit" disabled={pending}>
            {pending ? t.pending : t.submit}
          </Button>
          <FieldDescription className="text-center">
            <Link to="/login">{strings.google.back}</Link>
          </FieldDescription>
        </Field>
      </FieldGroup>
    </form>
  )
}
