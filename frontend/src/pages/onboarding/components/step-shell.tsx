import type { FormEvent, ReactNode } from 'react'
import { Button } from '@/shared/components/ui/button'
import { CardContent, CardDescription, CardHeader, CardTitle } from '@/shared/components/ui/card'
import { FieldError, FieldGroup } from '@/shared/components/ui/field'
import { strings } from '@/shared/lib/strings'

interface StepShellProps {
  title: string
  subtitle: string
  children: ReactNode
  submitLabel: string
  pending: boolean
  error: string | null
  onSubmit: (form: FormData) => void
  onBack?: () => void
  onSkip?: () => void
}

export function StepShell(props: StepShellProps) {
  const { title, subtitle, children, submitLabel, pending, error, onSubmit, onBack, onSkip } = props

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    onSubmit(new FormData(event.currentTarget))
  }

  return (
    <form onSubmit={handleSubmit} className="flex flex-col gap-6">
      <CardHeader>
        <CardTitle className="text-xl">
          <h1>{title}</h1>
        </CardTitle>
        <CardDescription>{subtitle}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <FieldGroup className="gap-5">{children}</FieldGroup>
        {error && <FieldError>{error}</FieldError>}
        <div className="flex flex-wrap items-center gap-2">
          {onBack && (
            <Button type="button" variant="ghost" onClick={onBack} disabled={pending}>
              {strings.onboarding.back}
            </Button>
          )}
          <div className="ml-auto flex gap-2">
            {onSkip && (
              <Button type="button" variant="outline" onClick={onSkip} disabled={pending}>
                {strings.onboarding.skip}
              </Button>
            )}
            <Button type="submit" disabled={pending}>
              {pending ? strings.onboarding.saving : submitLabel}
            </Button>
          </div>
        </div>
      </CardContent>
    </form>
  )
}
