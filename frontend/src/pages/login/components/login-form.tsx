import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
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
import { useGoogleResult } from '@/shared/hooks/use-google-result'
import { errorMessage } from '@/shared/lib/error-message'
import { strings } from '@/shared/lib/strings'

export function LoginForm() {
  const { login } = useAuth()
  const google = useGoogleResult()
  const [error, setError] = useState<string | null>(google.error)
  const [pending, setPending] = useState(false)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    setError(null)
    setPending(true)
    try {
      await login({ email: String(form.get('email')), password: String(form.get('password')) })
    } catch (caught) {
      setError(errorMessage(caught))
      setPending(false)
    }
  }

  return (
    <form className="flex flex-col gap-6" onSubmit={handleSubmit}>
      <FieldGroup>
        <div className="flex flex-col items-center gap-1 text-center">
          <h1 className="text-2xl font-bold">{strings.login.title}</h1>
          <p className="text-sm text-balance text-muted-foreground">{strings.login.subtitle}</p>
        </div>
        <GoogleButton label={strings.google.continue} />
        <OrDivider />
        <Field>
          <FieldLabel htmlFor="email">{strings.fields.email}</FieldLabel>
          <Input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            placeholder={strings.fields.emailPlaceholder}
            maxLength={254}
            required
          />
        </Field>
        <Field>
          <FieldLabel htmlFor="password">{strings.fields.password}</FieldLabel>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            maxLength={128}
            required
          />
        </Field>
        {error && <FieldError>{error}</FieldError>}
        <Field>
          <Button type="submit" disabled={pending}>
            {pending ? strings.login.pending : strings.login.submit}
          </Button>
          <FieldDescription className="text-center">
            {strings.login.noAccount} <Link to="/signup">{strings.login.signupLink}</Link>
          </FieldDescription>
        </Field>
      </FieldGroup>
    </form>
  )
}
