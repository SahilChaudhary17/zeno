import { SlidersHorizontal } from 'lucide-react'
import { useTheme } from 'next-themes'
import { useState, type FormEvent } from 'react'
import { toast } from 'sonner'
import { SectionCard } from '@/shared/components/section-card'
import { Button } from '@/shared/components/ui/button'
import { Checkbox } from '@/shared/components/ui/checkbox'
import { Input } from '@/shared/components/ui/input'
import { Label } from '@/shared/components/ui/label'
import { NativeSelect } from '@/shared/components/ui/native-select'
import { useApi } from '@/shared/hooks/use-api'
import { useDay } from '@/shared/hooks/use-day'
import { errorMessage } from '@/shared/lib/error-message'
import { minorDigits } from '@/shared/lib/format'
import { toMinor } from '@/shared/lib/money'
import { strings } from '@/shared/lib/strings'
import type { MeResponse } from '@/shared/types/api'

interface PreferencesProps {
  me: MeResponse
}

const t = strings.settings

export function Preferences({ me }: PreferencesProps) {
  const api = useApi()
  const { refresh } = useDay()
  const { theme, setTheme } = useTheme()
  const { user, settings } = me
  const targets = settings.targets_json as Record<string, number | string | null>
  const unit = 10 ** minorDigits(user.currency)
  const major = (minor: unknown) => (typeof minor === 'number' ? String(minor / unit) : '')
  const [values, setValues] = useState({
    display_name: user.display_name,
    timezone: user.timezone,
    water_glasses: String(targets.water_glasses ?? 8),
    steps: String(targets.steps ?? 8000),
    daily: major(targets.daily_budget_minor),
    monthly: major(targets.monthly_budget_minor),
    books_per_year: String(targets.books_per_year ?? ''),
    day_start: String(targets.day_start ?? '08:00'),
    day_end: String(targets.day_end ?? '21:00'),
    close_day_time: settings.close_day_time,
    quiet_start: settings.quiet_start,
    quiet_end: settings.quiet_end,
  })
  const [telemetry, setTelemetry] = useState(user.telemetry_consent)
  const [pending, setPending] = useState(false)

  const fields: [keyof typeof values, string, string][] = [
    ['display_name', t.name, 'text'],
    ['timezone', t.timezone, 'text'],
    ['water_glasses', t.water, 'number'],
    ['steps', t.steps, 'number'],
    ['daily', t.dailyBudget(user.currency), 'number'],
    ['monthly', t.monthlyBudget(user.currency), 'number'],
    ['books_per_year', t.books, 'number'],
    ['day_start', t.dayStart, 'time'],
    ['day_end', t.dayEnd, 'time'],
    ['close_day_time', t.closeDay, 'time'],
    ['quiet_start', t.quietStart, 'time'],
    ['quiet_end', t.quietEnd, 'time'],
  ]

  const save = async (event: FormEvent) => {
    event.preventDefault()
    const { daily, monthly, books_per_year, water_glasses, steps, ...rest } = values
    setPending(true)
    try {
      await api('/me/settings', {
        method: 'PATCH',
        body: {
          ...rest,
          water_glasses: Number(water_glasses),
          steps: Number(steps),
          daily_budget_minor: toMinor(daily, user.currency) || null,
          monthly_budget_minor: toMinor(monthly, user.currency) || null,
          books_per_year: books_per_year ? Number(books_per_year) : null,
          telemetry_consent: telemetry,
        },
      })
      toast(t.saved)
      // The day is bucketed by timezone and targets, so reload it (and the signed-in user).
      if (values.timezone !== user.timezone || values.display_name !== user.display_name) {
        window.location.reload()
      } else refresh()
    } catch (caught) {
      toast.error(errorMessage(caught))
    } finally {
      setPending(false)
    }
  }

  return (
    <SectionCard title={t.targets} icon={SlidersHorizontal} description={user.email}>
      <div className="flex items-center gap-2">
        <Label htmlFor="theme" className="flex-1">
          {t.theme}
        </Label>
        <NativeSelect id="theme" value={theme} onChange={(e) => setTheme(e.target.value)}>
          {Object.entries(t.themes).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </NativeSelect>
      </div>
      <form onSubmit={save} className="flex flex-col gap-3">
        <div className="grid gap-3 sm:grid-cols-2">
          {fields.map(([key, label, type]) => (
            <div key={key} className="flex flex-col gap-1">
              <Label htmlFor={key}>{label}</Label>
              <Input
                id={key}
                type={type}
                min={type === 'number' ? 0 : undefined}
                step={key === 'daily' || key === 'monthly' ? 'any' : undefined}
                required={!['daily', 'monthly', 'books_per_year'].includes(key)}
                value={values[key]}
                onChange={(e) => setValues({ ...values, [key]: e.target.value })}
              />
            </div>
          ))}
        </div>
        <div className="flex items-center gap-2">
          <Checkbox
            id="telemetry"
            checked={telemetry}
            onCheckedChange={(on) => setTelemetry(on === true)}
          />
          <Label htmlFor="telemetry">{t.telemetry}</Label>
        </div>
        <Button type="submit" className="self-start" disabled={pending}>
          {strings.save}
        </Button>
      </form>
    </SectionCard>
  )
}
