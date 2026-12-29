import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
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

const t = strings.google.link

/** Google says this is the owner of an existing account's email: its password proves it. */
export function GoogleLinkForm() {
  const { googleLink } = useAuth()
  const state = useGooglePending('link')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  if (state.status !== 'ready') return <GoogleStepStatus status={state.status} />

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      await googleLink(password) // signed in: the guest route moves on
    } catch (caught) {
      setError(errorMessage(caught))
      setPassword('')
      setPending(false)
    }
  }

  return (
    <form className="flex flex-col gap-6" onSubmit={handleSubmit}>
      <FieldGroup>
        <div className="flex flex-col items-center gap-1 text-center">
          <h1 className="text-2xl font-bold">{t.title}</h1>
          <p className="text-sm text-balance text-muted-foreground">
            {t.subtitle(state.pending.email)}
          </p>
        </div>
        <Field>
          <FieldLabel htmlFor="password">{strings.fields.password}</FieldLabel>
          <Input
            id="password"
            name="password"
            type="password"
            autoComplete="current-password"
            maxLength={128}
            required
            autoFocus
            value={password}
            onChange={(event) => setPassword(event.target.value)}
          />
        </Field>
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
