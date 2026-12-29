import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import { CriteriaList, PasswordCriteria } from '@/shared/components/criteria-list'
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
import { strongPassword, validEmail } from '@/shared/lib/password'
import { strings } from '@/shared/lib/strings'

export function SignupForm() {
  const { signup } = useAuth()
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const ready = validEmail(email) && strongPassword(password) && password === repeat

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!ready) return // the lists under the fields say what is missing

    setError(null)
    setPending(true)
    try {
      await signup({
        email: email.trim(),
        password,
        timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
        // The notice under the buttons says what creating an account accepts.
        accept_terms: true,
        age_confirmed: true,
      })
    } catch (caught) {
      setError(errorMessage(caught))
      setPending(false)
    }
  }

  return (
    <form className="flex flex-col" onSubmit={handleSubmit}>
      <FieldGroup className="gap-3 *:data-[slot=field]:gap-1.5">
        <div className="flex flex-col items-center gap-1 text-center">
          <h1 className="text-2xl font-bold">{strings.signup.title}</h1>
          <p className="text-sm text-balance text-muted-foreground">{strings.signup.subtitle}</p>
        </div>
        <Field>
          {/* The email's check sits beside its label, so it adds no height. */}
          <div className="flex items-center justify-between gap-2">
            <FieldLabel htmlFor="email">{strings.fields.email}</FieldLabel>
            {email && (
              <CriteriaList
                idle={false}
                className="flex"
                items={[
                  { id: 'email', label: strings.passwordRules.email, met: validEmail(email) },
                ]}
              />
            )}
          </div>
          <Input
            id="email"
            name="email"
            type="email"
            autoComplete="email"
            placeholder={strings.fields.emailPlaceholder}
            pattern="[^@\s]+@[^@\s]+\.[^@\s]+"
            maxLength={254}
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={!!email && !validEmail(email)}
          />
        </Field>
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
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={!!password && !strongPassword(password)}
          />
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
            value={repeat}
            onChange={(e) => setRepeat(e.target.value)}
            aria-invalid={!!repeat && repeat !== password}
          />
          <PasswordCriteria password={password} repeat={repeat} />
        </Field>
        {error && <FieldError>{error}</FieldError>}
        <Field>
          <Button type="submit" disabled={pending || !ready}>
            {pending ? strings.signup.pending : strings.signup.submit}
          </Button>
          <p className="text-center text-xs text-balance text-muted-foreground">
            {strings.signup.acceptPrefix}{' '}
            <a href="/legal/terms" target="_blank" rel="noreferrer" className="underline">
              {strings.legal.terms}
            </a>{' '}
            {strings.signup.acceptAnd}{' '}
            <a href="/legal/privacy" target="_blank" rel="noreferrer" className="underline">
              {strings.legal.privacy}
            </a>{' '}
            {strings.signup.acceptAge}
          </p>
          <FieldDescription className="text-center">
            {strings.signup.hasAccount} <Link to="/login">{strings.signup.loginLink}</Link>
          </FieldDescription>
        </Field>
      </FieldGroup>
    </form>
  )
}
