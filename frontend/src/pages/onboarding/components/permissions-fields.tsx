import { useState } from 'react'
import type { Answers } from '@/pages/onboarding/types/onboarding'
import { Button } from '@/shared/components/ui/button'
import { Field, FieldContent, FieldDescription, FieldLabel } from '@/shared/components/ui/field'
import { Switch } from '@/shared/components/ui/switch'
import { strings } from '@/shared/lib/strings'

interface PermissionsFieldsProps {
  answers: Answers
}

export function PermissionsFields({ answers }: PermissionsFieldsProps) {
  const [mic, setMic] = useState<'unknown' | 'allowed' | 'denied'>('unknown')

  const [place, setPlace] = useState<'unknown' | 'allowed' | 'denied'>('unknown')

  // Permission only: the banners read the location themselves once it is granted.
  function askForLocation() {
    if (!navigator.geolocation) return setPlace('denied')
    navigator.geolocation.getCurrentPosition(
      () => setPlace('allowed'),
      (failure) => setPlace(failure.code === failure.PERMISSION_DENIED ? 'denied' : 'unknown'),
    )
  }

  async function askForMic() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      stream.getTracks().forEach((track) => track.stop()) // permission only, nothing recorded
      setMic('allowed')
    } catch {
      setMic('denied')
    }
  }

  return (
    <>
      <Field>
        <FieldDescription>{strings.onboarding.micExplainer}</FieldDescription>
        <Button type="button" variant="secondary" onClick={askForMic} disabled={mic === 'allowed'}>
          {mic === 'allowed' ? strings.onboarding.micAllowed : strings.onboarding.micAllow}
        </Button>
        {mic === 'denied' && (
          <FieldDescription role="alert">{strings.onboarding.micDenied}</FieldDescription>
        )}
      </Field>
      <Field>
        <FieldDescription>{strings.onboarding.locationExplainer}</FieldDescription>
        <Button
          type="button"
          variant="secondary"
          onClick={askForLocation}
          disabled={place === 'allowed'}
        >
          {place === 'allowed'
            ? strings.onboarding.locationAllowed
            : strings.onboarding.locationAllow}
        </Button>
        {place === 'denied' && (
          <FieldDescription role="alert">{strings.onboarding.locationDenied}</FieldDescription>
        )}
      </Field>
      <Field orientation="horizontal">
        <FieldContent>
          <FieldLabel htmlFor="wake">{strings.onboarding.wake}</FieldLabel>
          <FieldDescription>{strings.onboarding.wakeHint}</FieldDescription>
        </FieldContent>
        <Switch id="wake" name="wake" defaultChecked={answers.wake_word_enabled} />
      </Field>
      <Field orientation="horizontal">
        <FieldContent>
          <FieldLabel htmlFor="telemetry">{strings.onboarding.telemetry}</FieldLabel>
          <FieldDescription>{strings.onboarding.telemetryHint}</FieldDescription>
        </FieldContent>
        <Switch id="telemetry" name="telemetry" defaultChecked={answers.telemetry_consent} />
      </Field>
    </>
  )
}
