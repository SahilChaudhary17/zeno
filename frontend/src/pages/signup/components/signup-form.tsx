import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { ConsentFields } from '@/pages/signup/components/consent-fields'
import { CountryField } from '@/pages/signup/components/country-field'
import { useCountryChoice } from '@/pages/signup/hooks/use-country-choice'
import { GoogleButton } from '@/shared/components/google/google-button'
import { OrDivider } from '@/shared/components/google/or-divider'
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
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

export function SignupForm() {
  const { signup } = useAuth()
  const countryChoice = useCountryChoice()
  const [acceptTerms, setAcceptTerms] = useState(false)
  const [ageConfirmed, setAgeConfirmed] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const displayName = String(form.get('name')).trim()
    const password = String(form.get('password'))

    if (!displayName) return setError(strings.errors.nameRequired)
    if (password !== String(form.get('confirm-password'))) {
      return setError(strings.errors.passwordMismatch)
    }
    if (!acceptTerms || !ageConfirmed) return setError(strings.errors.mustAccept)

    setError(null)
    setPending(true)
    try {
      await signup({
        display_name: displayName,
        email: String(form.get('email')),
        password,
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
          <h1 className="text-2xl font-bold">{strings.signup.title}</h1>
          <p className="text-sm text-balance text-muted-foreground">{strings.signup.subtitle}</p>
        </div>
        <GoogleButton label={strings.google.signUp} />
        <OrDivider />
        <Field>
          <FieldLabel htmlFor="name">{strings.fields.name}</FieldLabel>
          <Input id="name" name="name" autoComplete="name" maxLength={80} required />
        </Field>
        <Field>
          <FieldLabel htmlFor="email">{strings.fields.email}</FieldLabel>
          <Input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            placeholder={strings.fields.emailPlaceholder}
            pattern="[^@\s]+@[^@\s]+\.[^@\s]+"
            maxLength={254}
            required
          />
        </Field>
        <CountryField choice={countryChoice} />
        <Field>
          <FieldLabel htmlFor="password">{strings.fields.password}</FieldLabel>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            maxLength={128}
            required
          />
          <FieldDescription>{strings.signup.passwordHint}</FieldDescription>
        </Field>
        <Field>
          <FieldLabel htmlFor="confirm-password">{strings.fields.confirmPassword}</FieldLabel>
          <Input
            id="confirm-password"
            name="confirm-password"
            type="password"
            autoComplete="new-password"
            maxLength={128}
            required
          />
        </Field>
        <ConsentFields
          acceptTerms={acceptTerms}
          onAcceptTerms={setAcceptTerms}
          ageConfirmed={ageConfirmed}
          onAgeConfirmed={setAgeConfirmed}
        />
        {error && <FieldError>{error}</FieldError>}
        <Field>
          <Button type="submit" disabled={pending}>
            {pending ? strings.signup.pending : strings.signup.submit}
          </Button>
          <FieldDescription className="text-center">
            {strings.signup.hasAccount} <Link to="/login">{strings.signup.loginLink}</Link>
          </FieldDescription>
        </Field>
      </FieldGroup>
    </form>
  )
}
