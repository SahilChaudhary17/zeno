import { Link2 } from 'lucide-react'
import { useState } from 'react'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Field, FieldLabel } from '@/shared/components/ui/field'
import { Input } from '@/shared/components/ui/input'
import { strings } from '@/shared/lib/strings'

const t = strings.admin
const FIELDS = [
  ['source', t.source, 'linkedin'],
  ['medium', t.medium, 'social'],
  ['campaign', t.campaign, 'yearend_hackathon'],
] as const

/** Keeps tags consistent: lowercase, no spaces. */
const tag = (value: string) =>
  value
    .toLowerCase()
    .replace(/\s+/g, '_')
    .replace(/[^a-z0-9_.+-]/g, '')

export function LinkBuilder() {
  const [values, setValues] = useState({ source: '', medium: '', campaign: '' })
  const [copied, setCopied] = useState(false)
  const url = new URL(window.location.origin)
  for (const [name] of FIELDS) if (values[name]) url.searchParams.set(`utm_${name}`, values[name])
  const ready = FIELDS.every(([name]) => values[name])

  return (
    <SectionCard title={t.builder} description={t.builderHint} icon={Link2}>
      <div className="grid gap-3 sm:grid-cols-3">
        {FIELDS.map(([name, label, example]) => (
          <Field key={name}>
            <FieldLabel htmlFor={`utm-${name}`}>{label}</FieldLabel>
            <Input
              id={`utm-${name}`}
              placeholder={example}
              maxLength={64}
              value={values[name]}
              onChange={(e) => {
                setValues({ ...values, [name]: tag(e.target.value) })
                setCopied(false)
              }}
            />
          </Field>
        ))}
      </div>
      <output className="rounded-lg bg-muted px-3 py-2 text-xs break-all">{url.toString()}</output>
      <Button
        className="self-start"
        size="sm"
        disabled={!ready}
        onClick={() =>
          void navigator.clipboard.writeText(url.toString()).then(() => setCopied(true))
        }
      >
        {copied ? t.copied : t.copy}
      </Button>
    </SectionCard>
  )
}
