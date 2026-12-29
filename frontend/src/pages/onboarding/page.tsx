import { useState } from 'react'
import { Navigate } from 'react-router'
import { PermissionsFields } from '@/pages/onboarding/components/permissions-fields'
import { ProfileFields } from '@/pages/onboarding/components/profile-fields'
import { StepShell } from '@/pages/onboarding/components/step-shell'
import { TargetsFields } from '@/pages/onboarding/components/targets-fields'
import { TimesFields } from '@/pages/onboarding/components/times-fields'
import type { Answers } from '@/pages/onboarding/types/onboarding'
import { Card } from '@/shared/components/ui/card'
import { Progress } from '@/shared/components/ui/progress'
import { useAuth } from '@/shared/hooks/use-auth'
import { useCountries } from '@/shared/hooks/use-countries'
import { errorMessage } from '@/shared/lib/error-message'
import { minorDigits } from '@/shared/lib/format'
import { strings } from '@/shared/lib/strings'
import type { User } from '@/shared/types/api'

const STEPS = ['profile', 'targets', 'times', 'permissions'] as const
const STEP_KEYS: Record<(typeof STEPS)[number], (keyof Answers)[]> = {
  profile: [],
  targets: ['water_glasses', 'steps', 'daily_budget_minor', 'book'],
  times: ['close_day_time', 'quiet_start', 'quiet_end'],
  permissions: ['wake_word_enabled', 'telemetry_consent'],
}

/** Turns one step's form into answers, or returns a message to show. */
function readStep(step: number, form: FormData, currency: string): Answers | string {
  const text = (name: string) => String(form.get(name) ?? '').trim()

  switch (STEPS[step]) {
    case 'profile':
      if (!text('name')) return strings.errors.nameRequired
      return {
        display_name: text('name'),
        country: text('country') || undefined,
        timezone: text('timezone'),
      }
    case 'targets': {
      const budget = text('budget')
      const title = text('book')
      const pages = Number(text('pages'))
      if (title && !pages) return strings.onboarding.bookPagesRequired
      return {
        water_glasses: Number(text('water')),
        steps: Number(text('steps')),
        daily_budget_minor: budget
          ? Math.round(Number(budget) * 10 ** minorDigits(currency))
          : undefined,
        book: title ? { title, total_pages: pages } : undefined,
      }
    }
    case 'times':
      return {
        close_day_time: text('close'),
        quiet_start: text('quiet-start'),
        quiet_end: text('quiet-end'),
      }
    case 'permissions':
      return {
        wake_word_enabled: form.has('wake'),
        telemetry_consent: form.has('telemetry'),
      }
  }
}

function OnboardingSteps({ user }: { user: User }) {
  const { completeOnboarding } = useAuth()
  const [step, setStep] = useState(0)
  const [answers, setAnswers] = useState<Answers>({
    display_name: user.display_name,
    country: user.country,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone || user.timezone,
  })
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const last = step === STEPS.length - 1
  const name = STEPS[step]
  const { countries } = useCountries()
  const currency = countries.find((c) => c.code === answers.country)?.currency ?? user.currency

  async function advance(next: Answers) {
    setAnswers(next)
    setError(null)
    if (!last) return setStep(step + 1)
    setPending(true)
    try {
      const { display_name = user.display_name, timezone = user.timezone } = next
      await completeOnboarding({ ...next, display_name, timezone })
    } catch (caught) {
      setError(errorMessage(caught))
      setPending(false)
    }
  }

  function submit(form: FormData) {
    const result = readStep(step, form, currency)
    if (typeof result === 'string') return setError(result)
    void advance({ ...answers, ...result })
  }

  function skip() {
    const next = { ...answers }
    for (const key of STEP_KEYS[name]) delete next[key]
    void advance(next)
  }

  function back() {
    setError(null)
    setStep(step - 1)
  }

  return (
    <main className="flex min-h-svh flex-col items-center justify-center gap-4 bg-muted/40 p-4">
      <div className="flex w-full max-w-md flex-col gap-2">
        <p className="text-sm text-muted-foreground" aria-live="polite">
          {strings.onboarding.stepOf(step + 1, STEPS.length)}
        </p>
        <Progress
          value={((step + 1) / STEPS.length) * 100}
          aria-label={strings.onboarding.stepOf(step + 1, STEPS.length)}
        />
      </div>
      <Card className="w-full max-w-md">
        <StepShell
          key={name}
          {...strings.onboarding[name]}
          submitLabel={last ? strings.onboarding.finish : strings.onboarding.next}
          pending={pending}
          error={error}
          onSubmit={submit}
          onBack={step > 0 ? back : undefined}
          onSkip={step > 0 ? skip : undefined}
        >
          {name === 'profile' && <ProfileFields answers={answers} />}
          {name === 'targets' && <TargetsFields answers={answers} currency={currency} />}
          {name === 'times' && <TimesFields answers={answers} />}
          {name === 'permissions' && <PermissionsFields answers={answers} />}
        </StepShell>
      </Card>
    </main>
  )
}

export default function OnboardingPage() {
  const { user } = useAuth()
  if (!user || user.onboarded) return <Navigate to="/" replace />
  return <OnboardingSteps user={user} />
}
